"""
🎯 STAGE 8 — Intervention Tracking & Impact Measurement
==========================================================
Logs every HR intervention + measures its impact on the employee.

Adds:
  1. /employees/<id>/log-intervention — log an action that was applied
  2. /employees/<id>/interventions — view history with impact
  3. Auto-measures health score delta after intervention
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*72)
print("  🎯 STAGE 8 — Intervention Tracking")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_stage8'))
print("💾 Backup\n")

with open(APP_PY, 'r') as f:
    code = f.read()

print("🔨 Adding intervention tracking routes ...\n")

routes = '''

# ═══════════════════════════════════════════════════════════════
#  STAGE 8: Intervention Tracking
# ═══════════════════════════════════════════════════════════════

@app.route('/employees/<int:emp_id>/log-intervention', methods=['GET', 'POST'])
@login_required
def log_intervention(emp_id):
    """Log an HR intervention applied to an employee."""
    role = session.get('role', '')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Only HR Head / Manager / Super Admin can log interventions.', 'error')
        return redirect(url_for('employee_view', emp_id=emp_id))

    iid = session.get('institution_id')
    uid = session.get('user_id')

    emp = query("SELECT * FROM employee_profiles WHERE id=%s", (emp_id,), one=True)
    if not emp:
        flash('Employee not found.', 'error')
        return redirect(url_for('employees_list'))

    error = None
    if request.method == 'POST':
        try:
            i_type = request.form.get('intervention_type', '').strip()
            desc = request.form.get('description', '').strip()
            cost = request.form.get('cost_estimate', '').strip()
            expected = request.form.get('expected_impact', '').strip()
            notes = request.form.get('notes', '').strip()

            cost_val = float(cost) if cost else None

            # Snapshot current health score
            current_health = compute_employee_health(emp_id)
            score_before = current_health['score'] if current_health else None

            new_id = execute(
                "INSERT INTO intervention_history "
                "(institution_id, employee_profile_id, intervention_type, "
                " description, cost_estimate, applied_by, expected_impact, "
                " health_score_before, notes) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (emp['institution_id'], emp_id, i_type, desc, cost_val,
                 uid, expected, score_before, notes)
            )
            log_audit(f'Logged intervention #{new_id} for emp {emp["full_name"]}')
            flash(f'Intervention logged. Health score will be measured in 30 days.', 'success')
            return redirect(url_for('employee_view', emp_id=emp_id))
        except Exception as e:
            error = f'Error: {e}'
            log.error(f'log_intervention: {e}')

    return render_template('log_intervention.html', emp=emp, error=error)


@app.route('/employees/<int:emp_id>/interventions')
@login_required
def employee_interventions(emp_id):
    """View intervention history with measured impact."""
    iid = session.get('institution_id')

    emp = query("SELECT * FROM employee_profiles WHERE id=%s", (emp_id,), one=True)
    if not emp:
        flash('Not found.', 'error')
        return redirect(url_for('employees_list'))

    interventions = query(
        "SELECT i.*, u.full_name AS applied_by_name "
        "FROM intervention_history i "
        "LEFT JOIN users u ON u.id = i.applied_by "
        "WHERE i.employee_profile_id=%s "
        "ORDER BY i.applied_at DESC",
        (emp_id,)
    ) or []

    # For each intervention without after-score, compute impact if 30+ days old
    from datetime import datetime, timedelta
    now = datetime.now()
    for i in interventions:
        if i.get('health_score_after') is None and i.get('applied_at'):
            applied = i['applied_at']
            if isinstance(applied, str):
                continue
            days_since = (now - applied).days
            if days_since >= 30:
                # Compute current score and update
                current = compute_employee_health(emp_id)
                if current:
                    score_after = current['score']
                    delta = score_after - (i.get('health_score_before') or 60)
                    execute(
                        "UPDATE intervention_history SET health_score_after=%s, impact_delta=%s WHERE id=%s",
                        (score_after, delta, i['id'])
                    )
                    i['health_score_after'] = score_after
                    i['impact_delta'] = delta

    return render_template('interventions_history.html', emp=emp, interventions=interventions)

'''

if 'def log_intervention(' not in code:
    main_pos = code.find('\nif __name__ ==')
    if main_pos > 0:
        code = code[:main_pos] + routes + code[main_pos:]
    else:
        code += routes
    print("  ✅ Intervention routes added")

try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("  ✅ app.py valid\n")
except SyntaxError as e:
    print(f"  ❌ Syntax: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# Templates
# ═══════════════════════════════════════════════════════════════
print("🔨 Creating templates ...\n")

log_html = '''{% extends 'base.html' %}
{% block title %}Log Intervention · ChurnSense{% endblock %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">📋 Log HR Intervention</h1>
  <a href="{{ url_for('employee_view', emp_id=emp.id) }}" class="btn btn-sm">← Back to {{ emp.full_name }}</a>
</div>

{% if error %}<div class="error-banner">⚠️ {{ error }}</div>{% endif %}

<div class="card">
  <p style="color:var(--mut);font-size:0.85rem;margin-bottom:1rem;">
    Log an HR action applied to <strong>{{ emp.full_name }}</strong>.
    The system will measure impact on health score after 30 days.
  </p>

  <form method="POST" class="form-grid">
    <div class="fg">
      <label>Intervention Type *</label>
      <select name="intervention_type" required>
        <option value="" disabled selected>— Select —</option>
        <option value="promotion">🎯 Promotion</option>
        <option value="salary_increase">💰 Salary Increase</option>
        <option value="training">🎓 Training / Course</option>
        <option value="team_change">👥 Team / Manager Change</option>
        <option value="sabbatical">🏖️ Sabbatical / Leave</option>
        <option value="one_on_one">💬 1-on-1 Conversation</option>
        <option value="mentorship">🤝 Mentorship Assignment</option>
        <option value="workload_adjustment">⚖️ Workload Adjustment</option>
        <option value="other">📌 Other</option>
      </select>
    </div>

    <div class="fg">
      <label>Cost Estimate (OMR)</label>
      <input type="number" name="cost_estimate" step="0.01" min="0" placeholder="optional">
    </div>

    <div class="fg full">
      <label>Description *</label>
      <textarea name="description" rows="3" required placeholder="e.g. Promoted to Senior Lecturer effective Jan 2025"></textarea>
    </div>

    <div class="fg full">
      <label>Expected Impact</label>
      <input type="text" name="expected_impact" placeholder="e.g. Increase satisfaction, retain for 2+ more years">
    </div>

    <div class="fg full">
      <label>Notes</label>
      <textarea name="notes" rows="2" placeholder="optional"></textarea>
    </div>

    <div class="form-actions full">
      <button type="submit" class="btn btn-primary">💾 Log Intervention</button>
      <a href="{{ url_for('employee_view', emp_id=emp.id) }}" class="btn">Cancel</a>
    </div>
  </form>
</div>
{% endblock %}
'''

with open(TEMPLATES_DIR / "log_intervention.html", 'w') as f:
    f.write(log_html)
print("  ✅ log_intervention.html")

history_html = '''{% extends 'base.html' %}
{% block title %}Interventions · {{ emp.full_name }}{% endblock %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">📋 Intervention History — {{ emp.full_name }}</h1>
  <div>
    <a href="{{ url_for('employee_view', emp_id=emp.id) }}" class="btn btn-sm">← Profile</a>
    <a href="{{ url_for('log_intervention', emp_id=emp.id) }}" class="btn btn-primary">➕ Log New</a>
  </div>
</div>

<div class="card">
  {% if interventions %}
  <div class="tw">
    <table>
      <thead>
        <tr>
          <th>Date</th><th>Type</th><th>Description</th>
          <th>Before</th><th>After</th><th>Impact</th><th>By</th>
        </tr>
      </thead>
      <tbody>
        {% for i in interventions %}
        <tr>
          <td><small>{{ i.applied_at.strftime('%d %b %Y') if i.applied_at else '—' }}</small></td>
          <td><strong>{{ i.intervention_type|replace('_',' ')|title }}</strong></td>
          <td><small>{{ i.description[:60] }}{% if i.description|length > 60 %}…{% endif %}</small></td>
          <td>{% if i.health_score_before is not none %}{{ i.health_score_before }}{% else %}—{% endif %}</td>
          <td>{% if i.health_score_after is not none %}{{ i.health_score_after }}{% else %}<small style="color:var(--mut);">measuring…</small>{% endif %}</td>
          <td>
            {% if i.impact_delta is not none %}
              {% if i.impact_delta > 0 %}
                <span style="color:#86efac;">+{{ i.impact_delta }} ✅</span>
              {% elif i.impact_delta < 0 %}
                <span style="color:#fca5a5;">{{ i.impact_delta }} ⚠️</span>
              {% else %}
                <span>0</span>
              {% endif %}
            {% else %}—{% endif %}
          </td>
          <td><small>{{ i.applied_by_name or '—' }}</small></td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
  {% else %}
  <div class="empty-state">
    <div class="empty-icon">📋</div>
    <div class="empty-title">No interventions logged yet</div>
    <div class="empty-sub">Track HR actions to measure what works.</div>
    <a href="{{ url_for('log_intervention', emp_id=emp.id) }}" class="btn btn-primary" style="margin-top:1rem;">➕ Log First Intervention</a>
  </div>
  {% endif %}
</div>

<style>
.empty-state { text-align:center; padding:3rem 1rem; }
.empty-icon { font-size:3rem; opacity:0.3; margin-bottom:1rem; }
.empty-title { font-size:1.05rem; font-weight:600; }
.empty-sub { font-size:0.85rem; color:var(--mut); }
.page-head { display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem; flex-wrap:wrap; gap:1rem; }
</style>
{% endblock %}
'''

with open(TEMPLATES_DIR / "interventions_history.html", 'w') as f:
    f.write(history_html)
print("  ✅ interventions_history.html")

# Add buttons to employee_view
print("\n🔨 Adding interventions button to employee_view ...\n")

EMP_VIEW = TEMPLATES_DIR / "employee_view.html"
if EMP_VIEW.exists():
    with open(EMP_VIEW, 'r') as f:
        html = f.read()

    if 'log-intervention' not in html and 'log_intervention' not in html:
        # Find the actions block
        edit_btn = "url_for('employee_edit'"
        pos = html.find(edit_btn)
        if pos > 0:
            # Find the closing </a> of that button
            a_close = html.find('</a>', pos)
            if a_close > 0:
                insert_pos = a_close + 4
                new_buttons = (
                    '\n  <a href="{{ url_for(\'log_intervention\', emp_id=emp.id) }}" class="btn" '
                    'style="background:rgba(34,197,94,0.1);color:#86efac;border:1px solid rgba(34,197,94,0.3);">📋 Log Intervention</a>'
                    '\n  <a href="{{ url_for(\'employee_interventions\', emp_id=emp.id) }}" class="btn">📊 View History</a>'
                )
                html = html[:insert_pos] + new_buttons + html[insert_pos:]
                with open(EMP_VIEW, 'w') as f:
                    f.write(html)
                print("  ✅ Intervention buttons added to profile")

print("\n" + "="*72)
print("  ✅ STAGE 8 COMPLETE — Intervention tracking live!")
print("="*72)
