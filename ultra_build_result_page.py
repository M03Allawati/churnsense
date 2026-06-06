#!/usr/bin/env python3
"""
ChurnSense V4.5 — BUILD prediction result page (part 2 of 2)
Adds GET /prediction-result/<assessment_id> -> a comprehensive page showing:
  • employee identity
  • staff self-assessment (7 dimension scores)
  • HoD 360 ratings (7 dimensions) + manager recommendation
  • ML prediction result (churn %, risk, top drivers) from prediction_inputs_json
  • the HR officer types this case was routed to + their statuses

Route appended via heredoc at end of app.py; template created fresh.
SAFE: .bak; ast-validated.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  BUILD prediction result page - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_resultpage_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

if "def prediction_result_page" in c:
    print("  ⚠️  prediction_result_page already exists — skipping route add")
else:
    ROUTE = '''

@app.route('/prediction-result/<int:assessment_id>')
@login_required
def prediction_result_page(assessment_id):
    """Comprehensive post-prediction result: staff answers + HoD ratings +
    ML result + routed officers. Visible to HoD/HR/manager/super_admin."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        flash('\\u26d4 Permission denied', 'error')
        return redirect(url_for('dashboard'))

    assessment = safe_query("""
        SELECT a.*, u.full_name, u.email, u.department, u.employee_code,
               u.institution_id AS emp_inst_id
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        WHERE a.id = %s
    """, (assessment_id,), one=True, default=None)
    if not assessment:
        flash('Assessment not found', 'error')
        return redirect(url_for('dashboard'))

    mgr360 = safe_query("""
        SELECT * FROM manager_360_inputs
        WHERE assessment_id=%s ORDER BY id DESC LIMIT 1
    """, (assessment_id,), one=True, default={}) or {}

    pred = safe_query("""
        SELECT p.* FROM predictions p
        JOIN employee_self_assessments esa ON esa.prediction_id = p.id
        WHERE esa.id = %s LIMIT 1
    """, (assessment_id,), one=True, default={}) or {}

    # Parse the ML JSON for drivers / probability
    ml = {}
    try:
        raw = assessment.get('prediction_inputs_json')
        if raw:
            ml = _json_str.loads(raw) if isinstance(raw, str) else raw
    except Exception:
        ml = {}

    churn_pct = int(round(float(ml.get('churn_probability') or pred.get('probability') or 0) * 100))
    risk_level = ml.get('risk_level') or pred.get('risk_level') or 'medium'
    top_drivers = ml.get('top_drivers') or []

    # Build the 7-dimension comparison (staff vs HoD)
    dims = []
    for d in DIMENSION_MAP:
        staff_v = assessment.get(d['staff_col'])
        mgr_v = mgr360.get(d['mgr_col'])
        dims.append({
            'label': d['label'], 'icon': d['icon'],
            'staff': (round(float(staff_v), 1) if staff_v is not None else None),
            'mgr': (mgr_v if mgr_v is not None else None),
        })

    # Routed officers
    officers = safe_query("""
        SELECT wa.* FROM workflow_assignments wa
        WHERE wa.assessment_id=%s
        ORDER BY wa.id ASC
    """, (assessment_id,), default=[]) or []

    return render_template('staff/prediction_result.html',
                           assessment=assessment, mgr360=mgr360, pred=pred,
                           churn_pct=churn_pct, risk_level=risk_level,
                           top_drivers=top_drivers, dims=dims, officers=officers,
                           manager_recommendation=mgr360.get('manager_recommendation'))
'''
    with open(APP, 'a', encoding='utf-8') as f:
        f.write(ROUTE)
    print("  ✅ appended prediction_result_page route")

# validate app.py
with open(APP,'r') as f: v = f.read()
try:
    ast.parse(v); print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_resultpage_{TS}", APP)
    raise SystemExit("Aborted — restored")

# ── Template ──
TPL = "templates/staff/prediction_result.html"
TEMPLATE = '''{% extends "base.html" %}
{% block title %}Prediction Result — ChurnSense{% endblock %}
{% block content %}
<style>
  .pr-wrap{max-width:1000px;margin:0 auto;padding:8px 4px 48px}
  .pr-hero{background:linear-gradient(135deg,#1e293b,#0f172a);border:1px solid #334155;border-radius:18px;padding:26px 28px;margin-bottom:22px}
  .pr-hero h1{margin:0 0 4px;font-size:1.5rem;color:#f1f5f9}
  .pr-hero .sub{color:#94a3b8;font-size:.92rem}
  .pr-emp{display:flex;align-items:center;gap:14px;margin-top:14px}
  .pr-emp .av{width:52px;height:52px;border-radius:50%;background:#3b82f6;display:flex;align-items:center;justify-content:center;font-size:1.3rem;font-weight:700;color:#fff}
  .pr-grid{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-bottom:22px}
  @media(max-width:760px){.pr-grid{grid-template-columns:1fr}}
  .pr-card{background:#0f172a;border:1px solid #1e293b;border-radius:16px;padding:22px}
  .pr-card h3{margin:0 0 16px;font-size:1.05rem;color:#e2e8f0;display:flex;align-items:center;gap:8px}
  .pr-risk{text-align:center;padding:30px 22px}
  .pr-risk .pct{font-size:3.4rem;font-weight:800;line-height:1}
  .pr-risk .lvl{margin-top:8px;font-size:1.05rem;font-weight:700;letter-spacing:.04em;text-transform:uppercase}
  .pr-dim{display:flex;align-items:center;justify-content:space-between;padding:9px 0;border-bottom:1px solid #1e293b}
  .pr-dim:last-child{border-bottom:none}
  .pr-dim .nm{color:#cbd5e1;font-size:.92rem}
  .pr-dim .vals{display:flex;gap:14px;align-items:center}
  .pr-pill{font-size:.78rem;padding:3px 10px;border-radius:20px;font-weight:600}
  .pr-pill.s{background:#1e3a8a33;color:#93c5fd}
  .pr-pill.m{background:#78350f33;color:#fbbf24}
  .pr-driver{display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #1e293b;font-size:.9rem;color:#cbd5e1}
  .pr-driver:last-child{border-bottom:none}
  .pr-off{display:flex;align-items:center;justify-content:space-between;padding:11px 14px;background:#1e293b55;border:1px solid #334155;border-radius:10px;margin-bottom:9px}
  .pr-off .ot{color:#e2e8f0;font-weight:600;font-size:.93rem}
  .pr-off .st{font-size:.75rem;padding:3px 10px;border-radius:20px;background:#334155;color:#cbd5e1;text-transform:capitalize}
  .pr-off .st.pending{background:#78350f44;color:#fbbf24}
  .pr-rec{margin-top:14px;padding:12px 14px;background:#064e3b33;border:1px solid #065f4644;border-radius:10px;color:#6ee7b7;font-size:.9rem}
  .pr-back{display:inline-block;margin-bottom:14px;color:#60a5fa;text-decoration:none;font-size:.9rem}
  .pr-empty{color:#64748b;font-size:.88rem;text-align:center;padding:14px}
</style>
<div class="pr-wrap">
  <a href="{{ url_for('dashboard') }}" class="pr-back">&larr; Back to dashboard</a>

  <div class="pr-hero">
    <h1>\\ud83e\\udde0 Prediction Result</h1>
    <div class="sub">ML retention analysis &middot; assessment #{{ assessment.id }}</div>
    <div class="pr-emp">
      <div class="av">{{ (assessment.full_name or 'E')[0]|upper }}</div>
      <div>
        <div style="color:#f1f5f9;font-weight:700">{{ assessment.full_name }}</div>
        <div style="color:#94a3b8;font-size:.85rem">{{ assessment.department }}{% if assessment.employee_code %} &middot; {{ assessment.employee_code }}{% endif %}</div>
      </div>
    </div>
  </div>

  <div class="pr-grid">
    <!-- ML risk -->
    <div class="pr-card pr-risk">
      <h3 style="justify-content:center">\\ud83c\\udfaf Churn Risk</h3>
      {% set col = '#ef4444' if churn_pct > 60 else ('#f59e0b' if churn_pct > 30 else '#22c55e') %}
      <div class="pct" style="color:{{ col }}">{{ churn_pct }}%</div>
      <div class="lvl" style="color:{{ col }}">{{ risk_level }}</div>
    </div>

    <!-- Top drivers -->
    <div class="pr-card">
      <h3>\\ud83d\\udcca Top Drivers</h3>
      {% if top_drivers %}
        {% for d in top_drivers %}
        <div class="pr-driver"><span>{{ d.feature|replace('_',' ')|title }}</span><span style="color:#94a3b8">{{ '%.0f'|format((d.importance or 0)*100) }}%</span></div>
        {% endfor %}
      {% else %}
        <div class="pr-empty">No driver breakdown available.</div>
      {% endif %}
    </div>
  </div>

  <!-- Staff vs HoD dimensions -->
  <div class="pr-card" style="margin-bottom:22px">
    <h3>\\ud83d\\udccb Self-Assessment vs HoD Review</h3>
    {% for d in dims %}
    <div class="pr-dim">
      <span class="nm">{{ d.icon }} {{ d.label }}</span>
      <span class="vals">
        <span class="pr-pill s">Staff: {{ d.staff if d.staff is not none else '\\u2014' }}</span>
        <span class="pr-pill m">HoD: {{ d.mgr if d.mgr is not none else '\\u2014' }}</span>
      </span>
    </div>
    {% endfor %}
    {% if manager_recommendation %}
    <div class="pr-rec">\\ud83d\\udcdd HoD recommendation: <strong>{{ manager_recommendation|replace('_',' ')|title }}</strong></div>
    {% endif %}
  </div>

  <!-- Routed officers -->
  <div class="pr-card">
    <h3>\\ud83d\\udce4 Routed to HR Officers</h3>
    {% if officers %}
      {% for o in officers %}
      <div class="pr-off">
        <span class="ot">{{ o.officer_type|replace('_',' ')|title }}{% if o.assignment_type %} <span style="opacity:.6;font-size:.8em">({{ o.assignment_type }})</span>{% endif %}</span>
        <span class="st {{ o.status }}">{{ o.status|replace('_',' ') }}</span>
      </div>
      {% endfor %}
    {% else %}
      <div class="pr-empty">No officers routed yet \\u2014 the workflow trigger may still be processing.</div>
    {% endif %}
  </div>
</div>
{% endblock %}
'''
with open(TPL, 'w', encoding='utf-8') as f:
    f.write(TEMPLATE)
print(f"  ✅ created {TPL}")

# jinja balance sanity
_open = TEMPLATE.count('{% for'); _close = TEMPLATE.count('{% endfor')
print(f"  {'✅' if _open == _close else '⚠️ '} jinja for/endfor balanced ({_open}/{_close})")

print("""
  ✅ RESULT PAGE BUILT.

  Now do a clean run so triage fires, dept_id saves, and you land on the page:
  docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e "DELETE FROM predictions WHERE employee_profile_id=146; DELETE FROM workflow_assignments WHERE assessment_id=16; UPDATE employee_self_assessments SET prediction_locked_at=NULL, is_frozen=0, prediction_id=NULL, workflow_status='dept_reviewed' WHERE id=16;"
  lsof -ti:5002 | xargs kill -9 ; sleep 2 ; python3 app.py

  Then /prediction/16 -> Run ML Prediction. You'll see the officer types in
  the message, then the full result page. History + My Team will show it too.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
