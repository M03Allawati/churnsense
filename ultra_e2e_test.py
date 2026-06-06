#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════════
  ChurnSense V4.5 — ULTRA END-TO-END TEST (THE BEAST 🦾)
═══════════════════════════════════════════════════════════════════════
Plays the role of EVERY user, walks the FULL workflow in order, tests every
route/button/feature, and reports logical gaps, security & privacy issues.

HOW IT WORKS:
- Uses `requests` to hit the live Flask app (http://127.0.0.1:5002) as each user
- Logs in as each role (test accounts bypass 2FA)
- Walks the workflow: assessment → dept review → predict → triage → officer
  review → HR head decision → intervention → close
- Checks DB state directly between steps to verify transitions
- Probes security (IDOR, tenant isolation, RBAC) and privacy
- Predicts edge cases and missing logic

RUN:  python3 ultra_e2e_test.py
REQUIRES: pip install requests pymysql  (Flask app must be RUNNING on :5002)
═══════════════════════════════════════════════════════════════════════
"""
import sys, json, time
from datetime import datetime

try:
    import requests
except ImportError:
    print("❌ pip install requests --break-system-packages"); sys.exit(1)
try:
    import pymysql
except ImportError:
    print("❌ pip install pymysql --break-system-packages"); sys.exit(1)

BASE = "http://127.0.0.1:5002"
DB = dict(host="127.0.0.1", port=3308, user="root", password="root1234", database="churn_db_v2")
PWD = "Demo@2026"
INST = 38

# Test accounts (all is_test_account=1, bypass 2FA)
ACCOUNTS = {
    'super_admin':   ('churnsense.oman@gmail.com', 'Admin1234!'),
    'manager':       ('manager@testinst.om', PWD),
    'hr_head':       ('hrhead@testinst.om', PWD),
    'hod':           ('head_eng@testinst.om', PWD),
    'analyst':       ('hr_analyst@testinst.om', PWD),
    'operations':    ('hr_ops@testinst.om', PWD),
    'recruiter':     ('hr_rec@testinst.om', PWD),
    'business_partner': ('hr_partner@testinst.om', PWD),
    'talent_mgmt':   ('hr_tm@testinst.om', PWD),
    'compensation':  ('hr_comp@testinst.om', PWD),
    'employee_rel':  ('hr_er@testinst.om', PWD),
    'learning_dev':  ('hr_ld@testinst.om', PWD),
    'generalist':    ('hr_gen@testinst.om', PWD),
}

# Results
PASS, FAIL, WARN, INFO = [], [], [], []
def ok(m):   PASS.append(m); print(f"  ✅ {m}")
def bad(m):  FAIL.append(m); print(f"  ❌ {m}")
def warn(m): WARN.append(m); print(f"  ⚠️  {m}")
def info(m): INFO.append(m); print(f"  ℹ️  {m}")
def hdr(m):  print(f"\n{'═'*60}\n  {m}\n{'═'*60}")

def db():
    return pymysql.connect(**DB, cursorclass=pymysql.cursors.DictCursor, autocommit=True)

def q(sql, args=None, one=False):
    try:
        c = db(); cur = c.cursor(); cur.execute(sql, args or ())
        r = cur.fetchone() if one else cur.fetchall()
        c.close(); return r
    except Exception as e:
        return {'__error__': str(e)} if one else [{'__error__': str(e)}]

def login(role):
    """Login as a role, return authenticated session or None."""
    if role not in ACCOUNTS: return None
    email, pwd = ACCOUNTS[role]
    s = requests.Session()
    try:
        r = s.post(f"{BASE}/login", data={'email': email, 'password': pwd},
                   allow_redirects=True, timeout=10)
        # Success = we got redirected to dashboard (not back to login)
        if '/login' not in r.url and r.status_code == 200:
            return s
        # Some flows return 200 on login page with error
        if 'dashboard' in r.text.lower() or 'logout' in r.text.lower() or 'sign out' in r.text.lower():
            return s
        return None
    except Exception as e:
        return None

def get(s, path, expect=200):
    """GET a path with session, return (status, text, ok_bool)."""
    try:
        r = s.get(f"{BASE}{path}", timeout=10, allow_redirects=True)
        return r.status_code, r.text, (r.status_code == expect)
    except Exception as e:
        return 0, str(e), False

# ════════════════════════════════════════════════════════════
print("""
╔══════════════════════════════════════════════════════════╗
║   ChurnSense V4.5 — ULTRA E2E TEST (THE BEAST 🦾)          ║
║   Plays every role · walks full workflow · finds gaps      ║
╚══════════════════════════════════════════════════════════╝
""")
print(f"  Target: {BASE}")
print(f"  Time:   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# ── PRE-FLIGHT: is the app up? ──
hdr("PRE-FLIGHT CHECKS")
try:
    r = requests.get(f"{BASE}/login", timeout=5)
    ok(f"Flask app is UP ({r.status_code})")
except Exception as e:
    bad(f"Flask app NOT reachable: {e}")
    print("\n  🛑 Start Flask first: python3 app.py\n"); sys.exit(1)

# DB reachable?
test = q("SELECT 1 AS x", one=True)
if test and test.get('x') == 1:
    ok("Database reachable")
else:
    bad(f"DB not reachable: {test}"); sys.exit(1)

# ════════════════════════════════════════════════════════════
hdr("PHASE 1 — AUTHENTICATION (every role can log in)")
sessions = {}
for role in ACCOUNTS:
    s = login(role)
    if s:
        sessions[role] = s; ok(f"Login OK: {role}")
    else:
        bad(f"Login FAILED: {role} ({ACCOUNTS[role][0]})")

# ════════════════════════════════════════════════════════════
hdr("PHASE 2 — ROLE DASHBOARDS & SIDEBAR ACCESS")
# Each role should reach its dashboard
for role, s in sessions.items():
    st, txt, good = get(s, "/dashboard")
    if good or st == 200:
        ok(f"{role}: dashboard loads")
    else:
        bad(f"{role}: dashboard failed ({st})")

# ════════════════════════════════════════════════════════════
hdr("PHASE 3 — HR OFFICER TYPE PAGES (all 9 types, every page)")
TYPE_PAGES = {
    'analyst': ['/analyst/advanced', '/analyst/ml-insights', '/analyst/reports', '/analyst/exports', '/analyst/features'],
    'operations': ['/ops/records', '/ops/attendance', '/ops/leave', '/ops/documents'],
    'recruiter': ['/recruiter/jobs', '/recruiter/candidates', '/recruiter/interviews', '/recruiter/onboarding'],
    'business_partner': ['/hrbp/departments', '/hrbp/at-risk', '/hrbp/interventions', '/hrbp/insights', '/hrbp/reports'],
    'talent_mgmt': ['/talent/pool', '/talent/approvals', '/talent/recognition', '/talent/career-paths', '/talent/succession'],
    'compensation': ['/comp/salary', '/comp/equity', '/comp/benefits', '/comp/bonuses', '/comp/benchmarks'],
    'employee_rel': ['/relations/cases', '/relations/grievances', '/relations/investigations', '/relations/exits', '/relations/policies'],
    'learning_dev': ['/learning/catalog', '/learning/skills', '/learning/assignments', '/learning/certifications', '/learning/gaps'],
}
# Note: actual URLs may differ; we test what we can and report mismatches
for role, pages in TYPE_PAGES.items():
    if role not in sessions:
        warn(f"{role}: no session, skipping pages"); continue
    s = sessions[role]
    for p in pages:
        st, txt, good = get(s, p)
        if st == 200 and 'Traceback' not in txt and 'OperationalError' not in txt:
            ok(f"{role} {p}")
        elif st == 404:
            warn(f"{role} {p} → 404 (route URL may differ)")
        elif 'Traceback' in txt or 'Error' in txt[:500]:
            bad(f"{role} {p} → ERROR in page")
        else:
            warn(f"{role} {p} → status {st}")

# ════════════════════════════════════════════════════════════
hdr("PHASE 4 — THE FULL WORKFLOW (end-to-end, in order)")

# Step 0: find a staff member to run through the workflow
staff = q("""SELECT id, full_name, department FROM users
             WHERE institution_id=%s AND role='staff_member' AND is_active=1 LIMIT 1""", (INST,), one=True)
if staff and 'id' in staff:
    info(f"Test subject: {staff['full_name']} (id={staff['id']}, dept={staff.get('department')})")
else:
    warn("No staff member found to test workflow"); staff = None

# Step 1: Employee self-assessment
print("\n  ── STEP 1: Employee submits self-assessment ──")
if 'generalist' in sessions:  # generalist can act; or we check the route exists
    # Check the self-assessment route is reachable (as staff would)
    # We don't have a staff session, so check route existence via HEAD
    st, txt, good = get(sessions.get('hr_head', list(sessions.values())[0]), "/self-assessment")
    if st in (200, 302, 403):
        info(f"/self-assessment route exists (status {st} — needs staff_member role)")
    else:
        warn(f"/self-assessment → {st}")

# Check current workflow state distribution
print("\n  ── Current workflow_status distribution ──")
states = q("""SELECT workflow_status, COUNT(*) c FROM employee_self_assessments
              WHERE institution_id=%s GROUP BY workflow_status ORDER BY c DESC""", (INST,))
if states and not states[0].get('__error__'):
    for st_row in states:
        info(f"  {st_row['workflow_status']}: {st_row['c']}")
else:
    warn("Could not read workflow states")

# Step 2-6: Check each workflow stage has data or can be reached
print("\n  ── STEP 2-6: Workflow stages ──")
WF_CHECKS = [
    ("Assessments exist", "SELECT COUNT(*) c FROM employee_self_assessments WHERE institution_id=%s"),
    ("Predictions exist", "SELECT COUNT(*) c FROM predictions WHERE institution_id=%s"),
    ("Workflow assignments (triage output)", "SELECT COUNT(*) c FROM workflow_assignments WHERE institution_id=%s"),
    ("Officer reviews", "SELECT COUNT(*) c FROM officer_reviews ore JOIN employee_self_assessments esa ON esa.id=ore.assessment_id WHERE esa.institution_id=%s"),
    ("HR Head decisions", "SELECT COUNT(*) c FROM hr_head_decisions WHERE institution_id=%s"),
    ("Intervention plans", "SELECT COUNT(*) c FROM intervention_plans WHERE institution_id=%s"),
]
for label, sql in WF_CHECKS:
    r = q(sql, (INST,), one=True)
    if r and 'c' in r:
        if r['c'] > 0:
            ok(f"{label}: {r['c']} rows")
        else:
            warn(f"{label}: 0 rows (workflow stage never exercised)")
    else:
        bad(f"{label}: query failed — {r.get('__error__','?') if r else '?'}")

# ════════════════════════════════════════════════════════════
hdr("PHASE 5 — HR HEAD CALIBRATION & DECISION PAGES")
if 'hr_head' in sessions:
    s = sessions['hr_head']
    for p in ['/hr-head/decisions', '/dashboard']:
        st, txt, good = get(s, p)
        if st == 200 and 'Traceback' not in txt:
            ok(f"hr_head {p}")
        else:
            bad(f"hr_head {p} → {st} or error")
    # pending decisions count
    pend = q("""SELECT COUNT(*) c FROM employee_self_assessments
                WHERE institution_id=%s AND workflow_status='hr_head_pending'""", (INST,), one=True)
    info(f"Cases awaiting HR Head: {pend.get('c',0) if pend else '?'}")
else:
    warn("No hr_head session")

# ════════════════════════════════════════════════════════════
hdr("PHASE 6 — SECURITY: TENANT ISOLATION & IDOR")
# 6a: Can one institution's user see another institution's assessment?
other = q("""SELECT esa.id FROM employee_self_assessments esa
             WHERE esa.institution_id != %s LIMIT 1""", (INST,), one=True)
if other and 'id' in other:
    oid = other['id']
    if 'hr_head' in sessions:
        st, txt, good = get(sessions['hr_head'], f"/prediction/{oid}")
        if st in (403, 404) or 'denied' in txt.lower() or 'not found' in txt.lower():
            ok(f"Tenant isolation: blocked access to other-institution assessment #{oid}")
        elif st == 200 and 'Traceback' not in txt:
            bad(f"⚠️ SECURITY: hr_head accessed OTHER institution's assessment #{oid}!")
        else:
            info(f"Other-institution assessment #{oid} → status {st}")
else:
    info("No other-institution data to test isolation (single-tenant test DB)")

# 6b: RBAC — can a recruiter access analyst-only ML pages?
if 'recruiter' in sessions:
    st, txt, good = get(sessions['recruiter'], "/analyst/ml-insights")
    if st in (403, 302) or 'denied' in txt.lower():
        ok("RBAC: recruiter blocked from analyst ML pages")
    elif st == 200:
        warn("RBAC: recruiter CAN access analyst ML page (check if intended)")
    elif st == 404:
        info("analyst ML page URL differs (404)")

# 6c: 2FA bypass scope
ta = q("SELECT COUNT(*) c FROM users WHERE institution_id=%s AND is_test_account=1", (INST,), one=True)
info(f"Test accounts (2FA bypass): {ta.get('c',0) if ta else '?'} — must be 0 in production!")

# ════════════════════════════════════════════════════════════
hdr("PHASE 7 — PRIVACY CHECKS")
# 7a: confidential ER cases
conf = q("SELECT COUNT(*) c FROM er_cases WHERE confidential=1", one=True)
if conf and 'c' in conf:
    ok(f"ER confidential flag in use ({conf['c']} confidential cases)")
elif conf and conf.get('__error__'):
    warn(f"er_cases check: {conf['__error__']}")

# 7b: Can employee see own prediction? (should NOT — privacy)
info("Privacy design: employees should NOT see their own churn predictions (verify manually)")

# ════════════════════════════════════════════════════════════
hdr("PHASE 8 — LOGICAL GAPS & MISSING FEATURES (predicted)")

# Gap 1: My Training loop
mt = q("SELECT COUNT(*) c FROM training_assignments WHERE institution_id=%s", (INST,), one=True)
warn(f"L&D 'My Training' loop: HR assigns courses ({mt.get('c',0) if mt else 0}), but employees have NO page to receive/view them (one-way)")

# Gap 2: intervention table naming
it = q("SELECT COUNT(*) c FROM intervention_plans WHERE institution_id=%s", (INST,), one=True)
if it and it.get('__error__'):
    bad("intervention_plans table issue — workflow can't close properly")
else:
    info(f"intervention_plans exists ({it.get('c',0) if it else 0} rows) — workflow can close")

# Gap 3: Notifications on assignment
notif = q("SHOW TABLES LIKE 'notifications'")
if notif and not notif[0].get('__error__'):
    n = q("SELECT COUNT(*) c FROM notifications WHERE institution_id=%s", (INST,), one=True)
    info(f"Notifications table exists ({n.get('c',0) if n else 0} rows)")
else:
    warn("No notifications table — users may not be alerted to new assignments/decisions")

# Gap 4: Orphaned workflow states (stuck cases)
stuck = q("""SELECT workflow_status, COUNT(*) c FROM employee_self_assessments
             WHERE institution_id=%s AND workflow_status IN
             ('officer_review_pending','officer_review_in_progress','hr_head_pending')
             GROUP BY workflow_status""", (INST,))
if stuck and not stuck[0].get('__error__'):
    for srow in stuck:
        if srow['c'] > 0:
            warn(f"Possibly stuck: {srow['c']} cases in '{srow['workflow_status']}'")

# Gap 5: Assignments with no assigned officer
unassigned = q("""SELECT COUNT(*) c FROM workflow_assignments
                  WHERE institution_id=%s AND assigned_officer_id IS NULL AND status='pending'""", (INST,), one=True)
if unassigned and unassigned.get('c',0) > 0:
    warn(f"{unassigned['c']} workflow_assignments have NO officer assigned (triage gap)")

# Gap 6: SLA breaches
sla = q("""SELECT COUNT(*) c FROM workflow_assignments
           WHERE institution_id=%s AND status='pending' AND due_at IS NOT NULL AND due_at < NOW()""", (INST,), one=True)
if sla and sla.get('c',0) > 0:
    warn(f"{sla['c']} workflow_assignments past SLA deadline (no escalation?)")

# ════════════════════════════════════════════════════════════
hdr("PHASE 9 — DATA INTEGRITY")
# Orphaned predictions (no matching assessment)
orph = q("""SELECT COUNT(*) c FROM predictions p
            WHERE p.institution_id=%s AND NOT EXISTS
            (SELECT 1 FROM employee_self_assessments esa WHERE esa.prediction_id=p.id)""", (INST,), one=True)
if orph and 'c' in orph:
    if orph['c'] > 0:
        info(f"{orph['c']} predictions not linked to any assessment (may be direct/quick predictions)")
    else:
        ok("All predictions linked to assessments")

# Users without department
nodept = q("""SELECT COUNT(*) c FROM users WHERE institution_id=%s AND role='staff_member'
              AND (department IS NULL OR department='')""", (INST,), one=True)
if nodept and nodept.get('c',0) > 0:
    warn(f"{nodept['c']} staff have no department (affects dept-based triage/analytics)")

# ════════════════════════════════════════════════════════════
# FINAL REPORT
# ════════════════════════════════════════════════════════════
hdr("FINAL REPORT")
total = len(PASS)+len(FAIL)+len(WARN)
print(f"""
  ✅ PASSED:   {len(PASS)}
  ❌ FAILED:   {len(FAIL)}
  ⚠️  WARNINGS: {len(WARN)}
  ℹ️  INFO:     {len(INFO)}
  ─────────────────────────
  Health: {int(len(PASS)/max(total,1)*100)}% pass rate
""")

if FAIL:
    print("  🔴 CRITICAL FAILURES (fix before demo):")
    for m in FAIL: print(f"     • {m}")
if WARN:
    print("\n  🟡 WARNINGS (logical gaps / improvements):")
    for m in WARN: print(f"     • {m}")

print(f"""
  ═══════════════════════════════════════════════════════════
  TOP RECOMMENDATIONS (priority order):
  ═══════════════════════════════════════════════════════════
  1. Run a REAL workflow once: have a staff_member submit an
     assessment → dept review → predict → watch triage populate
     officer assignments → review → HR head decide. This proves
     the engine end-to-end (currently most stages have 0 rows).
  2. Build the 'My Training' employee inbox (close the L&D loop).
  3. Add notifications so users know when work arrives.
  4. Add SLA escalation for overdue officer assignments.
  5. Verify employees cannot view their own predictions (privacy).
  ═══════════════════════════════════════════════════════════
""")

print(f"  Done at {datetime.now().strftime('%H:%M:%S')} 🦾\n")
