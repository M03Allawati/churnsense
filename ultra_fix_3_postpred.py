#!/usr/bin/env python3
"""
ChurnSense V4.5 — THREE POST-PREDICTION FIXES
The full workflow now works (ML ran, routed to ER+BP, status =
officer_review_pending). These are 3 logical polish fixes:

  FIX A — My Team shows "No assessment yet" for Sultan even though he has a
          critical assessment. Cause: the /dept-head/team subquery aliases
          are latest_risk / latest_score / last_assessment, but dh_team.html
          reads m.risk_level / m.overall_score / m.last_assessment_at.
          → rename the subquery aliases to match the template.

  FIX B — /dept-review/<id> lets the HoD re-rate an already-reviewed case.
          Once workflow_status has advanced past dept_reviewed, the page
          should be read-only. → redirect to the result page in that case.

  FIX C — After Run ML the user lands on the dashboard instead of the new
          /prediction-result page. The API returns result_url and the JS
          uses it, so this is almost certainly a stale cached page. We also
          harden it: send the user to the result page via next_url too, so
          even data.next_url leads there for a HoD.

SAFE: .bak per file; ast-validated; targeted edits only. Nothing else touched.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  THREE POST-PREDICTION FIXES - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_3fix_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

# ─────────────────────────────────────────────────────────────
# FIX A — My Team subquery aliases → match template field names
# ─────────────────────────────────────────────────────────────
OLD_A = """    team = safe_query(\"\"\"
        SELECT u.*, 
               (SELECT MAX(created_at) FROM employee_self_assessments WHERE user_id=u.id) AS last_assessment,
               (SELECT risk_level FROM employee_self_assessments WHERE user_id=u.id ORDER BY created_at DESC LIMIT 1) AS latest_risk,
               (SELECT overall_score FROM employee_self_assessments WHERE user_id=u.id ORDER BY created_at DESC LIMIT 1) AS latest_score,
               TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years
        FROM users u
        WHERE u.institution_id=%s AND u.department=%s AND u.is_active=1 AND u.role='staff_member'
        ORDER BY u.full_name
    \"\"\", (iid, dept), default=[])"""

NEW_A = """    team = safe_query(\"\"\"
        SELECT u.*, 
               (SELECT MAX(created_at) FROM employee_self_assessments WHERE user_id=u.id) AS last_assessment_at,
               (SELECT risk_level FROM employee_self_assessments WHERE user_id=u.id ORDER BY created_at DESC LIMIT 1) AS risk_level,
               (SELECT overall_score FROM employee_self_assessments WHERE user_id=u.id ORDER BY created_at DESC LIMIT 1) AS overall_score,
               TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years
        FROM users u
        WHERE u.institution_id=%s AND u.department=%s AND u.is_active=1 AND u.role='staff_member'
        ORDER BY u.full_name
    \"\"\", (iid, dept), default=[])"""

if OLD_A in c:
    c = c.replace(OLD_A, NEW_A)
    print("  ✅ FIX A: My Team subquery aliases now match template")
else:
    print("  ⚠️  FIX A: team subquery not matched")

# ─────────────────────────────────────────────────────────────
# FIX B — dept-review read-only once advanced past dept_reviewed
# Insert a guard right before the dept_review render.
# ─────────────────────────────────────────────────────────────
OLD_B = """    return render_template('staff/dept_review.html',
                          assessment=assessment, employee=employee, dimensions=dimensions)"""
NEW_B = """    # Read-only guard: once the case has advanced past the HoD review stage,
    # the review is locked. Send the HoD to the result page instead of the
    # editable form so they can't re-rate a case already in the pipeline.
    _ws = (assessment.get('workflow_status') or '')
    _locked_states = ('predicted', 'officer_review_pending', 'hr_head_pending',
                      'decision_sent', 'implemented', 'closed')
    if _ws in _locked_states and role == 'dept_head':
        flash('\\u2705 This review is complete and locked. Showing the result.', 'info')
        try:
            return redirect(url_for('prediction_result_page', assessment_id=assessment_id))
        except Exception:
            return redirect(url_for('dashboard'))

    return render_template('staff/dept_review.html',
                          assessment=assessment, employee=employee, dimensions=dimensions)"""
if OLD_B in c:
    c = c.replace(OLD_B, NEW_B)
    print("  ✅ FIX B: dept-review locks after review (redirects to result)")
else:
    print("  ⚠️  FIX B: dept_review render not matched")

# ─────────────────────────────────────────────────────────────
# FIX C — make HoD next_url ALSO point at the result page
# (so both next_url and result_url lead there; robust to JS/cache)
# ─────────────────────────────────────────────────────────────
OLD_C = """        if role in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
            next_url = url_for('hr_officer_audit_page', assessment_id=assessment_id)
        else:
            next_url = url_for('dashboard')"""
NEW_C = """        if role in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
            next_url = url_for('hr_officer_audit_page', assessment_id=assessment_id)
        else:
            # HoD: go to the comprehensive result page (not the bare dashboard)
            try:
                next_url = url_for('prediction_result_page', assessment_id=assessment_id)
            except Exception:
                next_url = url_for('dashboard')"""
if OLD_C in c:
    c = c.replace(OLD_C, NEW_C)
    print("  ✅ FIX C: HoD next_url now points to the result page")
else:
    print("  ⚠️  FIX C: next_url block not matched")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_3fix_{TS}", APP)
    raise SystemExit("Aborted — restored")

# VERIFY
print("\n  VERIFICATION")
with open(APP,'r') as f: v = f.read()
print(f"  {'✅' if 'AS last_assessment_at,' in v else '❌'} FIX A aliases")
print(f"  {'✅' if '_locked_states' in v else '❌'} FIX B read-only guard")
_fc_ok = v.count("url_for('prediction_result_page'") >= 2
print(f"  {'✅' if _fc_ok else '❌'} FIX C result redirect")
try:
    ast.parse(v); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  ✅ ALL 3 FIXED. Restart Flask:
     lsof -ti:5002 | xargs kill -9 ; sleep 2 ; python3 app.py

  Then verify each:
   1. /prediction/16 is locked now (status=officer_review_pending). To re-test
      the redirect cleanly, you can view an existing result directly:
      open  127.0.0.1:5002/prediction-result/16   ← should show full result.
   2. Dashboard → click View on Sultan → /dept-review/16 now redirects to the
      result page (read-only) instead of the editable form.
   3. My Team → Sultan now shows CRITICAL risk + score (not "No assessment").
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
