#!/usr/bin/env python3
"""
ChurnSense V4.5 — FINAL: dept-review shows result INLINE (no redirect)
Every test proves /prediction-result/16 returns 200 with a full 59KB page,
yet the browser keeps landing on the dashboard. The culprit is the redirect
hop from /dept-review -> /prediction-result interacting with the browser
session. We remove the redirect entirely: when the review is locked,
dept_review_page builds the result context itself and RENDERS
prediction_result.html directly (HTTP 200, no hop, no session round-trip).
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  dept-review: inline result render (no redirect) - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_inline_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

OLD = """    # Read-only guard: once the case has advanced past the HoD review stage,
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

NEW = """    # Read-only guard: once the case has advanced past the HoD review stage,
    # render the comprehensive RESULT page INLINE (no redirect hop — avoids
    # any session/redirect interaction that was bouncing users to dashboard).
    _ws = (assessment.get('workflow_status') or '')
    _locked_states = ('predicted', 'officer_review_pending', 'hr_head_pending',
                      'decision_sent', 'implemented', 'closed')
    if _ws in _locked_states and role == 'dept_head':
        _mgr360 = safe_query(
            "SELECT * FROM manager_360_inputs WHERE assessment_id=%s ORDER BY id DESC LIMIT 1",
            (assessment_id,), one=True, default={}) or {}
        _pred = safe_query(
            "SELECT p.* FROM predictions p JOIN employee_self_assessments esa "
            "ON esa.prediction_id = p.id WHERE esa.id = %s LIMIT 1",
            (assessment_id,), one=True, default={}) or {}
        _ml = {}
        try:
            _raw = assessment.get('prediction_inputs_json')
            if _raw:
                _ml = _json_str.loads(_raw) if isinstance(_raw, str) else _raw
        except Exception:
            _ml = {}
        _churn_pct = int(round(float(_ml.get('churn_probability') or _pred.get('probability') or 0) * 100))
        _risk = _ml.get('risk_level') or _pred.get('risk_level') or 'medium'
        _drivers = _ml.get('top_drivers') or []
        _dims = []
        for d in DIMENSION_MAP:
            _sv = assessment.get(d['staff_col'])
            _mv = _mgr360.get(d['mgr_col'])
            _dims.append({'label': d['label'], 'icon': d['icon'],
                          'staff': (round(float(_sv), 1) if _sv is not None else None),
                          'mgr': (_mv if _mv is not None else None)})
        _officers = safe_query(
            "SELECT wa.* FROM workflow_assignments wa WHERE wa.assessment_id=%s ORDER BY wa.id ASC",
            (assessment_id,), default=[]) or []
        return render_template('staff/prediction_result.html',
                               assessment=assessment, mgr360=_mgr360, pred=_pred,
                               churn_pct=_churn_pct, risk_level=_risk,
                               top_drivers=_drivers, dims=_dims, officers=_officers,
                               manager_recommendation=_mgr360.get('manager_recommendation'))

    return render_template('staff/dept_review.html',
                          assessment=assessment, employee=employee, dimensions=dimensions)"""

if OLD in c:
    c = c.replace(OLD, NEW)
    print("  ✅ dept-review now RENDERS the result inline (no redirect)")
else:
    print("  ⚠️  guard block not matched")
    raise SystemExit("Aborted — block not found; send sed -n '14894,14912p' app.py")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_inline_{TS}", APP)
    raise SystemExit("Aborted — restored")

with open(APP,'r') as f: v = f.read()
_ok = "dept-review now" not in v and "render_template('staff/prediction_result.html'" in v
print(f"  {'✅' if 'top_drivers=_drivers' in v else '❌'} inline render present")
try:
    ast.parse(v); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  ✅ DONE. Restart Flask:
     lsof -ti:5002 | xargs kill -9 ; sleep 2 ; python3 app.py

  Then: Dashboard → View on Sultan (or open /dept-review/16).
  It now shows the FULL RESULT page directly — staff vs HoD, ML churn,
  drivers, routed officers — with NO redirect, NO dashboard bounce.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
