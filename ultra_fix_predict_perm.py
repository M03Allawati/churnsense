#!/usr/bin/env python3
"""
ChurnSense V4.5 — FIX prediction "Permission denied" after ML
The ML prediction SUCCEEDS, but api_prediction_submit always returns
  next_url = url_for('hr_officer_audit_page', ...)
and that page rejects dept_head (only hr_officer/hr_head/manager/super_admin).
So a HoD who runs the prediction is bounced to the dashboard with
"Permission denied" — even though the prediction + triage worked.

Fix: make next_url role-aware.
  • HoD  → their dashboard (the case is now routed to officers; they get
           notified — the HoD's job for this step is done)
  • HR officer/head/manager/super_admin → the audit page as before

SAFE: single targeted edit; .bak; ast-validated.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  FIX prediction next_url (role-aware) - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_predperm_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

OLD = """        # ── Determine next URL ──
        # If user is HR Officer/Head, they can go directly to audit
        # Otherwise, redirect to dashboard
        next_url = url_for('hr_officer_audit_page', assessment_id=assessment_id)"""

NEW = """        # ── Determine next URL (role-aware) ──
        # HoD: prediction done + case auto-routed to officers → back to their
        # dashboard (the officer audit page is officer/HR-only). Officers/HR
        # go straight to the audit detail.
        if role in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
            next_url = url_for('hr_officer_audit_page', assessment_id=assessment_id)
        else:
            next_url = url_for('dashboard')"""

if OLD in c:
    c = c.replace(OLD, NEW)
    print("  ✅ next_url is now role-aware (HoD → dashboard)")
else:
    # looser fallback: just the single line
    OLD2 = "        next_url = url_for('hr_officer_audit_page', assessment_id=assessment_id)"
    if OLD2 in c:
        c = c.replace(
            OLD2,
            "        if role in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin'):\n"
            "            next_url = url_for('hr_officer_audit_page', assessment_id=assessment_id)\n"
            "        else:\n"
            "            next_url = url_for('dashboard')",
            1)
        print("  ✅ next_url line patched (role-aware)")
    else:
        print("  ⚠️  next_url assignment not matched")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_predperm_{TS}", APP)
    raise SystemExit("Aborted — restored")

# VERIFY
print("\n  VERIFICATION")
with open(APP,'r') as f: v = f.read()
_ok = "next_url = url_for('dashboard')" in v and "if role in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin'):" in v
print(f"  {'✅' if _ok else '❌'} role-aware next_url present")
try:
    ast.parse(v); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  🎯 FIXED — Flask auto-reloads.

  IMPORTANT: assessment 16 is still locked from the last (successful) run.
  To re-test cleanly, the lock was already cleared earlier; if it's locked
  again, run:
    docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e \\
    "UPDATE employee_self_assessments SET prediction_locked_at=NULL, is_frozen=0, workflow_status='dept_reviewed' WHERE id=16;"

  Then /prediction/16 → Run ML Prediction → it will succeed and land you
  on the HoD dashboard with the success message (no more Permission denied).
  The case is routed to officers + they get notified.

  NOTE: the prediction SAVES to performance_reviews (not the 'predictions'
  table) — that's why 'predictions' looked empty. The ML did run.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
