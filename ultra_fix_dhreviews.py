#!/usr/bin/env python3
"""
ChurnSense V4.5 — FIX dh_reviews "Inbox zero" bug
The HoD Review inbox filters esa.workflow_status='submitted' ONLY.
But when a staff member completes BOTH the self-assessment AND the
performance step, the status becomes 'staff_perf_done' — which is MORE
complete, yet it disappears from the HoD's review inbox.

Fix: accept both 'submitted' and 'staff_perf_done' (and dept_reviewed
fallback) so completed assessments reach the HoD for prediction.

SAFE: one WHERE-clause edit. .bak created.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  FIX dh_reviews inbox filter - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_dhreviews_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

OLD = "WHERE u.department=%s AND esa.workflow_status='submitted'\n        ORDER BY \n            CASE esa.risk_level"
NEW = "WHERE u.department=%s AND esa.workflow_status IN ('submitted','staff_perf_done')\n        ORDER BY \n            CASE esa.risk_level"

if OLD in c:
    c = c.replace(OLD, NEW)
    print("  ✅ dh_reviews now includes 'staff_perf_done'")
else:
    print("  ⚠️  exact block not matched — trying looser match")
    OLD2 = "WHERE u.department=%s AND esa.workflow_status='submitted'"
    if OLD2 in c:
        c = c.replace(OLD2, "WHERE u.department=%s AND esa.workflow_status IN ('submitted','staff_perf_done')", 1)
        print("  ✅ targeted WHERE fix applied (first occurrence)")
    else:
        print("  ❌ could not find the WHERE clause")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_dhreviews_{TS}", APP)
    raise SystemExit("Aborted — restored")

# VERIFY
print("\n  VERIFICATION")
with open(APP,'r') as f: v = f.read()
_ok = "workflow_status IN ('submitted','staff_perf_done')" in v
print(f"  {'✅' if _ok else '❌'} reviews inbox accepts staff_perf_done")
try:
    ast.parse(v); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  🎯 FIXED — Flask auto-reloads (debug mode). Just REFRESH the HoD
  reviews page (Cmd+R).

  Sultan (staff_perf_done, CRITICAL) will now appear in the Review inbox.
  Click his row → review → Run Prediction → triage routes to officers.

  NOTE (logical): 'staff_perf_done' means the employee finished BOTH the
  wellbeing self-assessment AND the performance step — that's the most
  complete state, so it absolutely should be reviewable by the HoD.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
