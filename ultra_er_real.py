#!/usr/bin/env python3
"""
ChurnSense V4.5 - EMPLOYEE RELATIONS REAL SYSTEM (ALL-IN-ONE)
1. er_investigations route → fetch investigation cases from er_cases (was hardcoded)
2. er_investigations template → show cases table + actions
3. er_grievances route → read from er_cases WHERE case_type='grievance' (was reading wrong table)
4. er_cases route → pass employees for dropdown
5. New Case modal → employee dropdown (all ER pages share it)
6. Add status update action (open → investigating → resolved)
"""
import os, shutil, re, ast
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  ER REAL SYSTEM (ALL-IN-ONE) - {TS}")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_erreal_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

# ═══════════════════════════════════════════════════════
# FIX 1: er_investigations — fetch from er_cases
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 1: er_investigations fetch real cases")
OLD_INV = '''def er_investigations():
    return render_template('hr_types/er_investigations.html')'''
NEW_INV = '''def er_investigations():
    iid = session.get('institution_id')
    investigations = safe_query("""
        SELECT ec.*, u.full_name AS employee_name, u.department
        FROM er_cases ec LEFT JOIN users u ON u.id = ec.employee_id
        WHERE ec.institution_id=%s AND ec.case_type IN ('investigation','harassment','disciplinary')
        AND ec.status NOT IN ('resolved','closed')
        ORDER BY FIELD(ec.priority,'urgent','high','medium','low'), ec.opened_at DESC LIMIT 50
    """, (iid,), default=[])
    employees = safe_query("""SELECT id, full_name, department FROM users
        WHERE institution_id=%s AND role='staff_member' AND is_active=1 ORDER BY full_name LIMIT 100""", (iid,), default=[])
    stats = {
        'total': len(investigations),
        'urgent': sum(1 for i in investigations if i.get('priority')=='urgent'),
        'investigating': sum(1 for i in investigations if i.get('status')=='investigating'),
    }
    return render_template('hr_types/er_investigations.html',
        investigations=investigations, employees=employees, stats=stats)'''
if OLD_INV in content:
    content = content.replace(OLD_INV, NEW_INV)
    print("  ✅ er_investigations fetches investigation/harassment/disciplinary cases")

# ═══════════════════════════════════════════════════════
# FIX 2: er_grievances — read from er_cases (correct table)
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 2: er_grievances read er_cases")
OLD_GRV = '''    grievances = safe_query("""
        SELECT u.full_name, u.department, a.open_feedback, a.risk_level, a.created_at
        FROM employee_self_assessments a
        LEFT JOIN users u ON u.id = a.user_id
        WHERE a.institution_id=%s AND a.open_feedback IS NOT NULL AND LENGTH(a.open_feedback) > 5
        ORDER BY a.created_at DESC LIMIT 30
    """, (iid,), default=[])
    return render_template('hr_types/er_grievances.html', grievances=grievances)'''
NEW_GRV = '''    grievances = safe_query("""
        SELECT ec.*, u.full_name AS employee_name, u.department
        FROM er_cases ec LEFT JOIN users u ON u.id = ec.employee_id
        WHERE ec.institution_id=%s AND ec.case_type IN ('grievance','complaint','conflict')
        ORDER BY FIELD(ec.status,'open','investigating','escalated','resolved','closed'), ec.opened_at DESC LIMIT 50
    """, (iid,), default=[])
    employees = safe_query("""SELECT id, full_name, department FROM users
        WHERE institution_id=%s AND role='staff_member' AND is_active=1 ORDER BY full_name LIMIT 100""", (iid,), default=[])
    return render_template('hr_types/er_grievances.html', grievances=grievances, employees=employees)'''
if OLD_GRV in content:
    content = content.replace(OLD_GRV, NEW_GRV)
    print("  ✅ er_grievances now reads er_cases (grievance/complaint/conflict)")

# ═══════════════════════════════════════════════════════
# FIX 3: er_cases route — add employees for dropdown
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 3: er_cases pass employees")
# Find er_cases render and add employees if not there
m = re.search(r"(def er_cases\(\):.*?return render_template\('hr_types/er_cases\.html'[^)]*)\)", content, re.DOTALL)
if m and 'employees=' not in m.group(1):
    block = m.group(1)
    # Add employees query before return
    new_block = block.replace(
        "    return render_template('hr_types/er_cases.html'",
        """    employees = safe_query(\"\"\"SELECT id, full_name, department FROM users
        WHERE institution_id=%s AND role='staff_member' AND is_active=1 ORDER BY full_name LIMIT 100\"\"\", (iid,), default=[])
    return render_template('hr_types/er_cases.html'"""
    )
    new_block = new_block.rstrip() + ", employees=employees)"
    content = content.replace(m.group(0), new_block)
    print("  ✅ er_cases passes employees")
else:
    print("  ⚠️  er_cases already has employees or pattern not matched")

# Add status update API
print("\n🔧 FIX 4: status update API")
if "def api_er_case_status" not in content:
    STATUS_API = '''
@app.route('/api/er-case/<int:case_id>/status', methods=['POST'])
@login_required
def api_er_case_status(case_id):
    iid = session.get('institution_id')
    new_status = request.form.get('status', 'investigating')
    try:
        execute("UPDATE er_cases SET status=%s WHERE id=%s AND institution_id=%s", (new_status, case_id, iid))
        return jsonify({'success': True, 'message': f'Status updated to {new_status}'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400
'''
    anchor = "@app.route('/api/er-case/<int:case_id>/resolve', methods=['POST'])"
    idx = content.find(anchor)
    if idx != -1:
        next_route = content.find("\n@app.route", idx + 10)
        if next_route != -1:
            content = content[:next_route] + "\n" + STATUS_API + content[next_route:]
            print("  ✅ status update API added")

# Save
try:
    ast.parse(content)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(content)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_erreal_{TS}", APP)
    raise SystemExit("Aborted")

# ═══════════════════════════════════════════════════════
# FIX 5: er_investigations.html — show real cases table
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 5: er_investigations template")
INV = "templates/hr_types/er_investigations.html"
shutil.copy2(INV, f"{INV}.bak_real_{TS}")

NEW_INV_TMPL = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import hr_page_header, kpi_card, badge, empty_state %}
{% block content %}
{{ hr_page_header('🔍', 'Investigations', 'Formal investigations of policy violations and incidents.', '#ec4899') }}
{% include 'hr_types/_ultra_helpers.html' %}

<div style="display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('Open Investigations', stats.total, 'Active cases', '#ec4899', '🔍') }}
  {{ kpi_card('Urgent', stats.urgent, 'Immediate action', '#ef4444', '🚨') }}
  {{ kpi_card('In Progress', stats.investigating, 'Being investigated', '#f59e0b', '⏳') }}
</div>

<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
  <h3 style="margin:0; color:#ec4899;">🔍 Open Investigations</h3>
  <button class="ultra-btn ultra-btn-primary" style="background:#ec4899;" onclick="openModal('newCaseModal')">+ New Case</button>
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  {% if investigations %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem; min-width:760px;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">EMPLOYEE</th>
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">SUBJECT</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">TYPE</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">PRIORITY</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">STATUS</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">ACTIONS</th>
    </tr></thead>
    <tbody>
    {% for c in investigations %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.6rem;"><strong>{{ c.employee_name or 'Employee #' ~ c.employee_id }}</strong><br><small style="opacity:.6;">{{ c.department or '' }}</small></td>
      <td style="padding:.6rem;">{{ c.subject }}</td>
      <td style="padding:.6rem; text-align:center; font-size:.78rem;">{{ c.case_type.replace('_',' ').title() }}</td>
      <td style="padding:.6rem; text-align:center;">
        {% set pc = {'urgent':'#ef4444','high':'#fb923c','medium':'#3b82f6','low':'#94a3b8'} %}
        <span style="padding:.2rem .6rem; border-radius:20px; font-size:.7rem; font-weight:700; text-transform:uppercase; background:{{ pc.get(c.priority,'#94a3b8') }}20; color:{{ pc.get(c.priority,'#94a3b8') }};">{{ c.priority }}</span>
      </td>
      <td style="padding:.6rem; text-align:center;">
        {% set sc = {'open':'#ec4899','investigating':'#f59e0b','escalated':'#ef4444','resolved':'#22c55e','closed':'#94a3b8'} %}
        <span style="padding:.2rem .6rem; border-radius:20px; font-size:.7rem; font-weight:700; background:{{ sc.get(c.status,'#94a3b8') }}20; color:{{ sc.get(c.status,'#94a3b8') }};">{{ c.status }}</span>
      </td>
      <td style="padding:.6rem; text-align:center; white-space:nowrap;">
        {% if c.status == 'open' %}
        <button class="ultra-btn ultra-btn-sm" style="background:#f59e0b; color:#fff;" title="Start investigating"
          onclick="quickAction('/api/er-case/{{ c.id }}/status', 'Start investigating this case?', {status:'investigating'})">🔍 Investigate</button>
        {% endif %}
        <button class="ultra-btn ultra-btn-sm ultra-btn-success" title="Resolve"
          onclick="quickAction('/api/er-case/{{ c.id }}/resolve', 'Mark this case as resolved?')">✓ Resolve</button>
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}
  {{ empty_state('🔍', 'No active investigations', 'Open cases will be tracked here with timeline and resolution.') }}
  {% endif %}
</div>

<div style="margin-top:1.5rem; padding:1.2rem; background:linear-gradient(135deg,#ec489915,transparent); border:1px solid #ec489940; border-radius:12px;">
  <h4 style="margin:0 0 .6rem 0; color:#ec4899;">📋 Investigation Process:</h4>
  <ol style="margin:0; padding-left:1.3rem; font-size:.85rem; line-height:1.9; opacity:.85;">
    <li>Receive complaint or report</li>
    <li>Initial assessment within 48 hours</li>
    <li>Gather evidence and statements</li>
    <li>Interview involved parties</li>
    <li>Document findings and recommendations</li>
    <li>Close case with action plan</li>
  </ol>
</div>

<!-- New Case Modal -->
<div id="newCaseModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header"><h2 style="color:#ec4899;">🔍 Open New Case</h2><button class="ultra-modal-close" onclick="closeModal('newCaseModal')">×</button></div>
    <form onsubmit="event.preventDefault(); ajaxForm(this);" action="/api/er-case/create">
      <div class="ultra-form-group"><label>Employee *</label>
        <select name="employee_id" class="ultra-form-control" required>
          <option value="">-- Select Employee --</option>
          {% for e in employees %}<option value="{{ e.id }}">{{ e.full_name }}{% if e.department %} ({{ e.department }}){% endif %}</option>{% endfor %}
        </select>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:.7rem;">
        <div class="ultra-form-group"><label>Case Type *</label>
          <select name="case_type" class="ultra-form-control" required>
            <option value="investigation">🔍 Investigation</option>
            <option value="harassment">⚠️ Harassment</option>
            <option value="disciplinary">📋 Disciplinary</option>
            <option value="grievance">💬 Grievance</option>
            <option value="conflict">🤝 Conflict</option>
            <option value="complaint">📣 Complaint</option>
            <option value="other">Other</option>
          </select>
        </div>
        <div class="ultra-form-group"><label>Priority *</label>
          <select name="priority" class="ultra-form-control" required>
            <option value="urgent">🚨 Urgent</option>
            <option value="high">🔴 High</option>
            <option value="medium" selected>🟡 Medium</option>
            <option value="low">🟢 Low</option>
          </select>
        </div>
      </div>
      <div class="ultra-form-group"><label>Subject *</label><input type="text" name="subject" class="ultra-form-control" placeholder="Brief case title" required></div>
      <div class="ultra-form-group"><label>Description</label><textarea name="description" class="ultra-form-control" rows="3" placeholder="Details of the case..."></textarea></div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('newCaseModal')">Cancel</button>
        <button type="submit" class="ultra-btn ultra-btn-primary" style="background:#ec4899;">🔍 Open Case</button>
      </div>
    </form>
  </div>
</div>
{% endblock %}'''

with open(INV, 'w', encoding='utf-8') as f:
    f.write(NEW_INV_TMPL)
print("  ✅ er_investigations: real table + Investigate/Resolve + employee dropdown")

# ═══════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════
print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  VERIFICATION")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
with open(APP, 'r') as f:
    c = f.read()
_grv_check = "case_type IN ('grievance','complaint','conflict')" in c
print(f"  {'✅' if 'investigations=investigations, employees' in c else '❌'} er_investigations fetches data")
print(f"  {'✅' if _grv_check else '❌'} er_grievances reads er_cases")
print(f"  {'✅' if 'def api_er_case_status' in c else '❌'} status update API")
with open(INV, 'r') as f:
    t = f.read()
print(f"  {'✅' if 'Select Employee' in t else '❌'} employee dropdown")
print(f"  {'✅' if 'Investigate' in t else '❌'} investigate action")
try:
    ast.parse(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")

print("\n  🎯 ER REAL SYSTEM DONE — RESTART Flask, test:")
print("     1. /relations/cases → + New Case (employee dropdown)")
print("     2. /relations/investigations → shows investigation-type cases + Investigate/Resolve")
print("     3. /relations/grievances → now reads er_cases (grievance type)")
print("     4. Workflow: open → 🔍 investigate → ✓ resolve")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
