#!/usr/bin/env python3
"""
ChurnSense V4.5 — FINAL FIX: predictions INSERT failing silently
Two confirmed bugs in the INSERT added earlier:
  1) it referenced `employee` and `assessment` — variables that DON'T exist
     in api_prediction_submit (they live in prediction_form_page). →NameError
  2) status='pending_validation' is invalid; the column is
     enum('open','in_review','resolved','closed'). → Data truncated.

This rewrites the INSERT to use variables that DO exist in the API scope
(assess dict from the verification query, employee_id, features) and a valid
status ('open'). Now the row saves, esa.prediction_id links, triage routes.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  FINAL FIX predictions INSERT - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_predfinal_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

# Match the previously-inserted (buggy) block and replace it wholesale.
OLD = """        # ── Save to the predictions table (correct schema) + link it ──
        # This is what triage_assessment() joins on (esa.prediction_id).
        new_prediction_id = None
        try:
            _advice = ('retain' if churn_prob < 0.5
                       else ('monitor' if churn_prob < 0.75 else 'intervene'))
            _emp_name = (employee.get('full_name') if isinstance(employee, dict) else None) or assessment.get('full_name')
            new_prediction_id = execute(\"\"\""""

# We'll replace from the marker down to the link-update block end.
START_MARKER = "        # ── Save to the predictions table (correct schema) + link it ──"
END_MARKER = """            except Exception as e:
                print(f"link prediction_id warning: {e}")"""

si = c.find(START_MARKER)
ei = c.find(END_MARKER)
if si == -1 or ei == -1:
    print("  ❌ could not locate the previously-inserted block")
    print(f"     start found: {si != -1}, end found: {ei != -1}")
    raise SystemExit("Aborted — block markers not found")
ei_full = ei + len(END_MARKER)

NEW_BLOCK = """        # ── Save to the predictions table (correct schema) + link it ──
        # This is what triage_assessment() joins on (esa.prediction_id).
        # NOTE: uses only vars that exist in THIS function scope (assess,
        # employee_id, features). status enum = open/in_review/resolved/closed.
        new_prediction_id = None
        try:
            _advice = ('retain' if churn_prob < 0.5
                       else ('monitor' if churn_prob < 0.75 else 'intervene'))
            _emp_name = (assess.get('full_name') if isinstance(assess, dict) else None) \\
                        or safe_query("SELECT full_name FROM users WHERE id=%s",
                                      (employee_id,), one=True, default={}).get('full_name') \\
                        or 'Employee'
            new_prediction_id = execute(\"\"\"
                INSERT INTO predictions (
                    institution_id, created_by, employee_profile_id, employee_name,
                    created_at, age, salary, years, department,
                    overtime, work_life_balance, job_satisfaction,
                    distance_from_home, last_promotion_years, performance_rating,
                    churn_result, probability, risk_level, advice,
                    status, prediction_method, notes
                ) VALUES (
                    %s, %s, %s, %s,
                    NOW(), %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s, %s,
                    'open', %s, %s
                )
            \"\"\", (
                iid, uid, employee_id, _emp_name,
                features.get('age'), features.get('monthly_salary'),
                features.get('years_at_company'), features.get('department'),
                features.get('overtime_hours_monthly'), features.get('work_life_balance'),
                features.get('job_satisfaction'),
                features.get('distance_from_home_km'), features.get('years_since_last_promotion'),
                features.get('performance_rating'),
                ('Yes' if churn_prob >= 0.5 else 'No'), churn_prob, risk_level, _advice,
                ('ensemble_rf_nn' if not ml_error else 'fallback_heuristic'),
                _json_str.dumps(prediction_inputs_data)
            ))
        except Exception as e:
            import traceback as _tb; _tb.print_exc()
            print(f"predictions insert warning: {e}")

        # Link the prediction to the assessment so triage can find it
        if new_prediction_id:
            try:
                execute("UPDATE employee_self_assessments SET prediction_id=%s WHERE id=%s",
                        (new_prediction_id, assessment_id))
            except Exception as e:
                print(f"link prediction_id warning: {e}")"""

c = c[:si] + NEW_BLOCK + c[ei_full:]
print("  ✅ INSERT rewritten: real vars (assess/employee_id/features), status='open'")
print("     churn_result → 'Yes'/'No' (varchar), name fallback via users lookup")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_predfinal_{TS}", APP)
    raise SystemExit("Aborted — restored")

# VERIFY
print("\n  VERIFICATION")
with open(APP,'r') as f: v = f.read()
_status_ok = "'open', %s, %s" in v
print(f"  {'✅' if _status_ok else '❌'} status='open' literal in INSERT")
print(f"  {'✅' if 'employee.get(' not in v.split('def api_prediction_submit')[1][:6000] else '⚠️ '} no stray employee.get in API scope")
print(f"  {'✅' if 'assess.get(' in v else '❌'} uses assess dict")
try:
    ast.parse(v); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  🎯 FIXED. Reset + re-run:
  docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e "UPDATE employee_self_assessments SET prediction_locked_at=NULL, is_frozen=0, prediction_id=NULL, workflow_status='dept_reviewed' WHERE id=16;"

  Restart Flask (Address-in-use means an old one is running):
  lsof -ti:5002 | xargs kill -9 ; sleep 2 ; python3 app.py

  Then /prediction/16 → Run ML Prediction → should now SUCCEED:
  saves predictions row → links esa.prediction_id → triage routes officers.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
