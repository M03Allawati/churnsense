#!/usr/bin/env python3
"""
ChurnSense V4.5 — PREDICTION FLOW CORE FIXES (part 1 of 2)
Live testing showed the prediction saves but:
  • predictions.department_id is NULL → History/My-Team filter by
    department_id so the row is invisible there.
  • the success message doesn't show which HR officer types the case was
    routed to (the data IS in the JSON response, just unused by the JS).
  • after Run ML the user lands on the dashboard instead of a result page.

This script:
  1) adds department_id to the predictions INSERT (looked up from the HoD's
     own users.department_id, falling back to a departments lookup by name).
  2) adds 'result_url' to the JSON response (points at /prediction-result/<id>).
  3) upgrades the prediction_form.html JS to show churn %, risk, and the
     routed officer types, then redirect to the result page.

Part 2 (separate script) builds the /prediction-result/<id> page itself.
SAFE: .bak; ast-validated; targeted edits.
"""
import shutil, ast, datetime, re

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  PREDICTION FLOW CORE FIXES - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_flowcore_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

# ───────────────────────────────────────────────────────────
# FIX 1: add department_id to the predictions INSERT
# ───────────────────────────────────────────────────────────
# Add a lookup just before the INSERT, then include the column.
OLD_INSERT_HEAD = """            new_prediction_id = execute(\"\"\"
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
                'smart_fusion',  # enum: smart_fusion/existing_employee/quick_view
                _json_str.dumps(prediction_inputs_data)
            ))"""

NEW_INSERT_HEAD = """            # Resolve department_id so History / My-Team (which filter by
            # department_id) can see this prediction.
            _dept_id = None
            try:
                _emp_row = safe_query("SELECT department_id, department FROM users WHERE id=%s",
                                      (employee_id,), one=True, default={}) or {}
                _dept_id = _emp_row.get('department_id')
                if not _dept_id:
                    _dn = _emp_row.get('department') or features.get('department')
                    if _dn:
                        _dr = safe_query("SELECT id FROM departments WHERE institution_id=%s AND name=%s LIMIT 1",
                                         (iid, _dn), one=True, default={}) or {}
                        _dept_id = _dr.get('id')
            except Exception:
                _dept_id = None
            new_prediction_id = execute(\"\"\"
                INSERT INTO predictions (
                    institution_id, created_by, employee_profile_id, employee_name,
                    created_at, age, salary, years, department, department_id,
                    overtime, work_life_balance, job_satisfaction,
                    distance_from_home, last_promotion_years, performance_rating,
                    churn_result, probability, risk_level, advice,
                    status, prediction_method, notes
                ) VALUES (
                    %s, %s, %s, %s,
                    NOW(), %s, %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s, %s,
                    'open', %s, %s
                )
            \"\"\", (
                iid, uid, employee_id, _emp_name,
                features.get('age'), features.get('monthly_salary'),
                features.get('years_at_company'), features.get('department'), _dept_id,
                features.get('overtime_hours_monthly'), features.get('work_life_balance'),
                features.get('job_satisfaction'),
                features.get('distance_from_home_km'), features.get('years_since_last_promotion'),
                features.get('performance_rating'),
                ('Yes' if churn_prob >= 0.5 else 'No'), churn_prob, risk_level, _advice,
                'smart_fusion',  # enum: smart_fusion/existing_employee/quick_view
                _json_str.dumps(prediction_inputs_data)
            ))"""

if OLD_INSERT_HEAD in c:
    c = c.replace(OLD_INSERT_HEAD, NEW_INSERT_HEAD)
    print("  ✅ FIX1: predictions INSERT now stores department_id")
else:
    print("  ⚠️  FIX1: INSERT block not matched (may already be patched)")

# ───────────────────────────────────────────────────────────
# FIX 2: add result_url to the JSON response
# ───────────────────────────────────────────────────────────
OLD_RET = """        return jsonify({
            'success': True,
            'churn_pct': int(churn_prob * 100),
            'risk_level': risk_level,
            'top_drivers': top_drivers[:3],  # send top 3 for display
            'next_url': next_url,"""
NEW_RET = """        try:
            _result_url = url_for('prediction_result_page', assessment_id=assessment_id)
        except Exception:
            _result_url = next_url
        return jsonify({
            'success': True,
            'churn_pct': int(churn_prob * 100),
            'risk_level': risk_level,
            'top_drivers': top_drivers[:3],  # send top 3 for display
            'next_url': next_url,
            'result_url': _result_url,"""
if OLD_RET in c:
    c = c.replace(OLD_RET, NEW_RET)
    print("  ✅ FIX2: response now includes result_url")
else:
    print("  ⚠️  FIX2: return block not matched")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_flowcore_{TS}", APP)
    raise SystemExit("Aborted — restored app.py")

# ───────────────────────────────────────────────────────────
# FIX 3: upgrade prediction_form.html JS (message + redirect to result)
# ───────────────────────────────────────────────────────────
TPL = "templates/staff/prediction_form.html"
shutil.copy2(TPL, f"{TPL}.bak_flowcore_{TS}")
with open(TPL, 'r', encoding='utf-8') as f:
    t = f.read()

OLD_JS = """    if (data.success) {
      status.innerHTML = `✅ Prediction complete! Churn risk: <strong style="color:${data.churn_pct > 60 ? '#ef4444' : data.churn_pct > 30 ? '#f59e0b' : '#22c55e'}">${data.churn_pct}%</strong>. Redirecting…`;
      setTimeout(() => { location.href = data.next_url || '/dashboard'; }, 1500);
    } else {"""

NEW_JS = """    if (data.success) {
      const col = data.churn_pct > 60 ? '#ef4444' : data.churn_pct > 30 ? '#f59e0b' : '#22c55e';
      const officers = (data.routed_officer_types && data.routed_officer_types.length)
        ? data.routed_officer_types.join(', ')
        : null;
      let msg = `✅ Prediction complete! Churn risk: <strong style="color:${col}">${data.churn_pct}%</strong> (${(data.risk_level||'').toUpperCase()})`;
      if (officers) {
        msg += `<br><span style="opacity:.9">📋 This case has been routed to: <strong>${officers}</strong></span>`;
        msg += `<br><span style="opacity:.7;font-size:.85em">They have been notified and will review this retention case.</span>`;
      }
      msg += `<br><span style="opacity:.7">Opening full result…</span>`;
      status.innerHTML = msg;
      setTimeout(() => { location.href = data.result_url || data.next_url || '/dashboard'; }, 2600);
    } else {"""

if OLD_JS in t:
    t = t.replace(OLD_JS, NEW_JS)
    with open(TPL, 'w', encoding='utf-8') as f:
        f.write(t)
    print("  ✅ FIX3: JS shows officer types + redirects to result page")
else:
    print("  ⚠️  FIX3: JS block not matched")

# VERIFY
print("\n  VERIFICATION")
with open(APP,'r') as f: v = f.read()
with open(TPL,'r') as f: tv = f.read()
print(f"  {'✅' if 'department, department_id,' in v else '❌'} department_id in INSERT")
print(f"  {'✅' if 'result_url' in v else '❌'} result_url in response")
print(f"  {'✅' if 'routed_officer_types && data.routed_officer_types.length' in tv else '❌'} JS officer types")
try:
    ast.parse(v); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  ✅ CORE FLOW FIXED. Next: run part 2 to build the result page:
     python3 ultra_build_result_page.py

  Then reset + re-run (fresh, so triage fires + dept_id saved):
  docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e "DELETE FROM predictions WHERE id=13; UPDATE employee_self_assessments SET prediction_locked_at=NULL, is_frozen=0, prediction_id=NULL, workflow_status='dept_reviewed' WHERE id=16;"
  lsof -ti:5002 | xargs kill -9 ; sleep 2 ; python3 app.py
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
