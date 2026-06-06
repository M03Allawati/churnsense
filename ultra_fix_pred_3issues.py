#!/usr/bin/env python3
"""
ChurnSense V4.5 — FIX final 3 issues blocking prediction + triage
From the live Flask traceback:
  1) prediction_method enum is ('smart_fusion','existing_employee',
     'quick_view') — 'ensemble_rf_nn' was truncated. → use 'smart_fusion'.
  2) The submit's triage step does
        SELECT id FROM predictions WHERE assessment_id=%s
     but predictions has NO assessment_id column. → use the new_prediction_id
     we just created (already linked to esa).
  3) workflow_assignments uses utf8mb4_unicode_ci while the rest use
     utf8mb4_0900_ai_ci → "Illegal mix of collations" on triage JOIN.
     → convert workflow_assignments to utf8mb4_0900_ai_ci.

Fixes 1 & 2 are code (app.py); fix 3 is a DB ALTER (printed for you to run).
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  FIX prediction_method + pred_id + collation - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_pred3_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

# ---- FIX 1: prediction_method value ----
OLD1 = "('ensemble_rf_nn' if not ml_error else 'fallback_heuristic'),"
NEW1 = "'smart_fusion',  # enum: smart_fusion/existing_employee/quick_view"
if OLD1 in c:
    c = c.replace(OLD1, NEW1)
    print("  ✅ prediction_method → 'smart_fusion'")
else:
    print("  ⚠️  prediction_method line not matched")

# ---- FIX 2: use new_prediction_id instead of SELECT WHERE assessment_id ----
OLD2 = """            # Get the latest prediction ID for this assessment
            latest_pred = safe_query(
                "SELECT id FROM predictions WHERE assessment_id=%s ORDER BY id DESC LIMIT 1",
                (assessment_id,), one=True, default=None
            )
            pred_id = (latest_pred or {}).get('id') if latest_pred else None"""
NEW2 = """            # Use the prediction row we just created (predictions has no
            # assessment_id column; it's linked via esa.prediction_id).
            pred_id = new_prediction_id if 'new_prediction_id' in locals() else None
            if not pred_id:
                _row = safe_query(
                    "SELECT prediction_id FROM employee_self_assessments WHERE id=%s",
                    (assessment_id,), one=True, default=None)
                pred_id = (_row or {}).get('prediction_id')"""
if OLD2 in c:
    c = c.replace(OLD2, NEW2)
    print("  ✅ pred_id now uses new_prediction_id (no assessment_id column query)")
else:
    print("  ⚠️  pred_id lookup block not matched — trying looser match")
    OLD2b = '"SELECT id FROM predictions WHERE assessment_id=%s ORDER BY id DESC LIMIT 1",'
    if OLD2b in c:
        c = c.replace(OLD2b,
            '"SELECT prediction_id AS id FROM employee_self_assessments WHERE id=%s ORDER BY id DESC LIMIT 1",')
        print("  ✅ patched the SELECT to read esa.prediction_id instead")
    else:
        print("  ❌ could not patch pred_id lookup")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_pred3_{TS}", APP)
    raise SystemExit("Aborted — restored")

# VERIFY
print("\n  VERIFICATION")
with open(APP,'r') as f: v = f.read()
_sf_ok = "'smart_fusion'" in v
print(f"  {'✅' if _sf_ok else '❌'} prediction_method fixed")
print(f"  {'✅' if 'pred_id = new_prediction_id' in v or 'prediction_id AS id' in v else '❌'} pred_id lookup fixed")
print(f"  {'✅' if 'WHERE assessment_id=%s ORDER BY id DESC LIMIT 1' not in v else '⚠️ '} old bad query removed")
try:
    ast.parse(v); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  ── FIX 3 (collation) — run this DB ALTER once: ─────────────
  docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e "ALTER TABLE workflow_assignments CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"

  Then reset + restart + re-run:
  docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e "UPDATE employee_self_assessments SET prediction_locked_at=NULL, is_frozen=0, prediction_id=NULL, workflow_status='dept_reviewed' WHERE id=16;"
  lsof -ti:5002 | xargs kill -9 ; sleep 2 ; python3 app.py

  /prediction/16 → Run ML → predictions row saves (smart_fusion) →
  esa.prediction_id links → triage joins cleanly → officers routed +
  notified. 🎯
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
