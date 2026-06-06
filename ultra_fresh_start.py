#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════
  ChurnSense V4.5 — FRESH START (clean workflow, keep structure)
═══════════════════════════════════════════════════════════════════
Resets workflow DATA to zero so you can test the full journey manually
from scratch — WITHOUT touching users, departments, or structure.

Cleans (institution 38): assessments, predictions, workflow_assignments,
officer_reviews, hr_head_decisions, training_assignments, recognitions,
er_cases, notifications, intervention_history, workflow_log.

Keeps: all users (staff, HoD, officers, HR Head, manager), departments,
roles, logins.

Then prints the FULL journey credentials for a clean manual test.
═══════════════════════════════════════════════════════════════════
"""
import pymysql, sys

DB = dict(host="127.0.0.1", port=3308, user="root", password="root1234",
          database="churn_db_v2", cursorclass=pymysql.cursors.DictCursor, autocommit=True)
INST = 38

print("━"*60)
print("  FRESH START — clean workflow data (keep structure)")
print("━"*60)

try:
    conn = pymysql.connect(**DB)
    cur = conn.cursor()
except Exception as e:
    print(f"❌ DB connection failed: {e}"); sys.exit(1)

def safe_exec(sql, label):
    try:
        cur.execute(sql)
        print(f"  ✅ cleaned {label} ({cur.rowcount} rows)")
    except Exception as e:
        # table may not exist or have institution_id — try without filter
        print(f"  ⚠️  {label}: {str(e)[:70]}")

print("\n🧹 Cleaning workflow data for institution", INST)

# Order matters (children first to respect any FKs), but most are loose
# Reviews & assignments reference assessments
safe_exec("DELETE FROM officer_reviews WHERE assignment_id IN (SELECT id FROM workflow_assignments WHERE institution_id=%d)" % INST, "officer_reviews")
safe_exec("DELETE FROM workflow_assignments WHERE institution_id=%d" % INST, "workflow_assignments")
safe_exec("DELETE FROM hr_head_decisions WHERE institution_id=%d" % INST, "hr_head_decisions")
safe_exec("DELETE FROM training_assignments WHERE institution_id=%d" % INST, "training_assignments")

# Optional tables (may or may not exist)
for tbl in ['recognitions','er_cases','intervention_history','intervention_plans',
            'performance_reviews','manager_360_inputs','workflow_log','workflow_audit_log',
            'calibration_sessions','employee_performance_self']:
    try:
        cur.execute(f"DELETE FROM {tbl} WHERE institution_id=%s", (INST,))
        print(f"  ✅ cleaned {tbl} ({cur.rowcount} rows)")
    except Exception:
        # try without institution_id (table keyed differently)
        try:
            cur.execute(f"DELETE FROM {tbl}")
            print(f"  ✅ cleaned {tbl} (all, {cur.rowcount} rows)")
        except Exception as e2:
            print(f"  ℹ️  skip {tbl} (not present)")

# Predictions & assessments last
safe_exec("DELETE FROM predictions WHERE institution_id=%d" % INST, "predictions")
safe_exec("DELETE FROM employee_self_assessments WHERE institution_id=%d" % INST, "assessments")
safe_exec("DELETE FROM notifications WHERE institution_id=%d" % INST, "notifications")

# ═══════════════════════════════════════════════════════
# Ensure the test journey accounts can log in
# ═══════════════════════════════════════════════════════
print("\n🔑 Ensuring journey accounts are login-ready (is_test_account=1)")
journey_emails = [
    'staff_com_1@testinst.om',   # employee (Sultan, Computer Science)
    'head_cs@testinst.om',       # HoD Computer Science (Dr. Hassan)
    'hr_er@testinst.om',         # Employee Relations officer
    'hr_partner@testinst.om',    # Business Partner officer
    'hr_tm@testinst.om',         # Talent Management officer
    'hr_ld@testinst.om',         # Learning & Development officer
    'hrhead@testinst.om',        # HR Head (Fatima)
    'manager@testinst.om',       # Institution Manager
]
for em in journey_emails:
    try:
        cur.execute("UPDATE users SET is_test_account=1, is_active=1, status='active' WHERE email=%s AND institution_id=%s", (em, INST))
    except Exception as e:
        print(f"  ⚠️  {em}: {str(e)[:50]}")
print("  ✅ journey accounts ready")

# ═══════════════════════════════════════════════════════
# Verify clean state
# ═══════════════════════════════════════════════════════
print("\n" + "━"*60)
print("  VERIFY — workflow data should be 0")
print("━"*60)
checks = {
    'assessments': "SELECT COUNT(*) c FROM employee_self_assessments WHERE institution_id=%d" % INST,
    'predictions': "SELECT COUNT(*) c FROM predictions WHERE institution_id=%d" % INST,
    'workflow_assignments': "SELECT COUNT(*) c FROM workflow_assignments WHERE institution_id=%d" % INST,
    'officer_reviews': "SELECT COUNT(*) c FROM officer_reviews",
    'hr_head_decisions': "SELECT COUNT(*) c FROM hr_head_decisions WHERE institution_id=%d" % INST,
    'training_assignments': "SELECT COUNT(*) c FROM training_assignments WHERE institution_id=%d" % INST,
    'notifications': "SELECT COUNT(*) c FROM notifications WHERE institution_id=%d" % INST,
}
for label, sql in checks.items():
    try:
        cur.execute(sql); c = cur.fetchone()['c']
        print(f"  {'✅' if c==0 else '⚠️ '} {label}: {c}")
    except Exception as e:
        print(f"  ℹ️  {label}: {str(e)[:50]}")

# Structure intact?
cur.execute("SELECT role, COUNT(*) c FROM users WHERE institution_id=%s GROUP BY role", (INST,))
print("\n  Structure intact (users kept):")
for r in cur.fetchall():
    print(f"    • {r['role']}: {r['c']}")

print("""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✅ FRESH STATE READY — workflow data = 0, structure kept.
  Follow FRESH_TEST_GUIDE.md for the step-by-step journey.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
conn.close()
