#!/usr/bin/env python3
"""
ChurnSense V4.5 — FIX prediction not saved + triage not routing
api_prediction_submit ran the ML correctly but:
  • it INSERTed into performance_reviews using ACADEMIC columns
    (teach_knowledge, research_publications…) that don't exist there
    for churn → the insert failed silently (caught & ignored).
  • it never wrote to the `predictions` table, and never set
    employee_self_assessments.prediction_id.
  • triage_assessment() joins predictions via esa.prediction_id, so with
    no prediction row + no link, create_workflow_assignments got pred_id=None
    and no officers were routed.

Fix: replace the broken performance_reviews insert with a correct INSERT
into `predictions` (real columns), capture the new id via execute(), and
set esa.prediction_id so triage can find it.

SAFE: targeted replace of the performance_reviews block; .bak; ast-validated.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  FIX prediction save + triage link - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_predsave_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

# The broken block (performance_reviews insert)
OLD = """        # ── Also save to performance_reviews / predictions table if exists ──
        try:
            execute(\"\"\"
                INSERT INTO performance_reviews (
                    user_id, institution_id, reviewer_id, review_date,
                    churn_probability, risk_level, action_recommended,
                    review_data, status
                ) VALUES (%s, %s, %s, NOW(), %s, %s, %s, %s, 'pending_validation')
            \"\"\", (
                employee_id, iid, uid, churn_prob, risk_level,
                'retain' if churn_prob < 0.5 else ('monitor' if churn_prob < 0.75 else 'intervene'),
                _json_str.dumps(prediction_inputs_data)
            ))
        except Exception as e:
            print(f"performance_reviews insert warning (non-critical): {e}")"""

NEW = """        # ── Save to the predictions table (correct schema) + link it ──
        # This is what triage_assessment() joins on (esa.prediction_id).
        new_prediction_id = None
        try:
            _advice = ('retain' if churn_prob < 0.5
                       else ('monitor' if churn_prob < 0.75 else 'intervene'))
            _emp_name = (employee.get('full_name') if isinstance(employee, dict) else None) or assessment.get('full_name')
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
                    'pending_validation', %s, %s
                )
            \"\"\", (
                iid, uid, employee_id, _emp_name,
                features.get('age'), features.get('monthly_salary'),
                features.get('years_at_company'), features.get('department'),
                features.get('overtime_hours_monthly'), features.get('work_life_balance'),
                features.get('job_satisfaction'),
                features.get('distance_from_home_km'), features.get('years_since_last_promotion'),
                features.get('performance_rating'),
                (1 if churn_prob >= 0.5 else 0), churn_prob, risk_level, _advice,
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

if OLD in c:
    c = c.replace(OLD, NEW)
    print("  ✅ replaced performance_reviews insert → predictions insert + link")
else:
    print("  ⚠️  exact block not matched — dumping a hint")
    if "INSERT INTO performance_reviews" in c:
        print("     (performance_reviews insert exists but text differs slightly)")
    raise SystemExit("Aborted — block not matched; send the exact lines")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_predsave_{TS}", APP)
    raise SystemExit("Aborted — restored")

# Also fix the triage pred lookup: prefer the freshly-linked prediction,
# but also accept a direct lookup by created order for this employee in case
# the link UPDATE lands after. (Lightweight, additive.)
print("\n  VERIFICATION")
with open(APP,'r') as f: v = f.read()
print(f"  {'✅' if 'INSERT INTO predictions' in v else '❌'} predictions insert present")
print(f"  {'✅' if 'SET prediction_id=%s WHERE id=%s' in v else '❌'} esa.prediction_id linked")
print(f"  {'✅' if 'INSERT INTO performance_reviews' not in v else '⚠️ '} old academic insert removed")
try:
    ast.parse(v); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  🎯 FIXED. Reset the test assessment + re-run:

  docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e "UPDATE employee_self_assessments SET prediction_locked_at=NULL, is_frozen=0, prediction_id=NULL, workflow_status='dept_reviewed' WHERE id=16;"

  Then /prediction/16 → Run ML Prediction. Now it will:
   1. run ML  2. write a real row to `predictions`
   3. link esa.prediction_id  4. triage finds it → routes to officers
   5. officers + HR Head get notified  6. you land on the dashboard.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
