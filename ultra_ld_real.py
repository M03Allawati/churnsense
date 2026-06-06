#!/usr/bin/env python3
"""
ChurnSense V4.5 - LEARNING & DEVELOPMENT REAL SYSTEM (ALL-IN-ONE)
Makes LD fully functional & connected:
1. ld_assignments route → fetch from DB + employees + catalog (not hardcoded)
2. ld_assignments template → show assignments table + Complete/Cancel actions
3. Assign modal → employee DROPDOWN (not manual ID) + course dropdown from catalog
4. ld_catalog route → pass shared CATALOG list (single source of truth)
5. Complete/Cancel APIs (cancel added)
6. Skill Gaps already queries DB — verify connection
7. Auto-overdue: mark assignments past deadline
"""
import os, shutil, re, ast
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  LD REAL SYSTEM (ALL-IN-ONE) - {TS}")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_ldreal_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

# ═══════════════════════════════════════════════════════
# FIX 1: Shared CATALOG constant + ld_catalog route
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 1: Shared catalog + ld_catalog/ld_assignments routes")

# Add CATALOG constant before the LD section
CATALOG_CONST = '''# ─── LD COURSE CATALOG (single source of truth) ───
LD_CATALOG = [
    {'icon': '💻', 'name': 'Python Advanced', 'category': 'technical', 'hours': 40},
    {'icon': '🗣️', 'name': 'Effective Communication', 'category': 'soft_skills', 'hours': 16},
    {'icon': '👔', 'name': 'Leadership Foundations', 'category': 'leadership', 'hours': 24},
    {'icon': '🛡️', 'name': 'Cybersecurity Awareness', 'category': 'compliance', 'hours': 8},
    {'icon': '📊', 'name': 'Data Analysis with Excel', 'category': 'technical', 'hours': 20},
    {'icon': '🎯', 'name': 'Time Management', 'category': 'soft_skills', 'hours': 12},
    {'icon': '🤝', 'name': 'Conflict Resolution', 'category': 'leadership', 'hours': 16},
    {'icon': '💼', 'name': 'Project Management (PMP Prep)', 'category': 'certification', 'hours': 60},
    {'icon': '🌐', 'name': 'Customer Service Excellence', 'category': 'soft_skills', 'hours': 14},
    {'icon': '🔐', 'name': 'GDPR & Data Privacy', 'category': 'compliance', 'hours': 6},
]

# ─── LEARNING & DEVELOPMENT (5 pages) ────────────────────────────────'''

OLD_LD_MARKER = "# ─── LEARNING & DEVELOPMENT (5 pages) ────────────────────────────────"
if "LD_CATALOG = [" not in content:
    content = content.replace(OLD_LD_MARKER, CATALOG_CONST, 1)
    print("  ✅ LD_CATALOG constant added")

# Replace ld_catalog route to pass catalog
OLD_CATALOG = '''def ld_catalog():
    return render_template('hr_types/ld_catalog.html')'''
NEW_CATALOG = '''def ld_catalog():
    return render_template('hr_types/ld_catalog.html', catalog=LD_CATALOG)'''
if OLD_CATALOG in content:
    content = content.replace(OLD_CATALOG, NEW_CATALOG)
    print("  ✅ ld_catalog passes catalog")

# Replace ld_assignments route to fetch real data
OLD_ASSIGN = '''def ld_assignments():
    return render_template('hr_types/ld_assignments.html')'''
NEW_ASSIGN = '''def ld_assignments():
    iid = session.get('institution_id')
    # Auto-mark overdue (deadline passed, not completed)
    execute("""UPDATE training_assignments SET status='overdue'
               WHERE institution_id=%s AND status IN ('assigned','in_progress')
               AND deadline IS NOT NULL AND deadline < CURDATE()""", (iid,))
    assignments = safe_query("""
        SELECT ta.*, u.full_name AS employee_name, u.department
        FROM training_assignments ta
        LEFT JOIN users u ON u.id = ta.employee_id
        WHERE ta.institution_id=%s AND ta.status != 'cancelled'
        ORDER BY ta.assigned_at DESC LIMIT 100
    """, (iid,), default=[])
    employees = safe_query("""SELECT id, full_name, department FROM users
        WHERE institution_id=%s AND role='staff_member' AND is_active=1
        ORDER BY full_name LIMIT 100""", (iid,), default=[])
    stats = {
        'total': len(assignments),
        'completed': sum(1 for a in assignments if a.get('status')=='completed'),
        'in_progress': sum(1 for a in assignments if a.get('status') in ('assigned','in_progress')),
        'overdue': sum(1 for a in assignments if a.get('status')=='overdue'),
    }
    return render_template('hr_types/ld_assignments.html',
        assignments=assignments, employees=employees, catalog=LD_CATALOG, stats=stats)'''
if OLD_ASSIGN in content:
    content = content.replace(OLD_ASSIGN, NEW_ASSIGN)
    print("  ✅ ld_assignments fetches real data + employees + auto-overdue")

# ═══════════════════════════════════════════════════════
# FIX 2: Add cancel API
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 2: Cancel training API")
if "def api_training_cancel" not in content:
    CANCEL_API = '''
@app.route('/api/training/<int:assign_id>/cancel', methods=['POST'])
@login_required
def api_training_cancel(assign_id):
    iid = session.get('institution_id')
    try:
        execute("UPDATE training_assignments SET status='cancelled' WHERE id=%s AND institution_id=%s", (assign_id, iid))
        return jsonify({'success': True, 'message': 'Assignment cancelled'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400
'''
    anchor = "@app.route('/api/training/<int:assign_id>/complete', methods=['POST'])"
    idx = content.find(anchor)
    if idx != -1:
        next_route = content.find("\n@app.route", idx + 10)
        if next_route != -1:
            content = content[:next_route] + "\n" + CANCEL_API + content[next_route:]
            print("  ✅ cancel API added")

# Save app.py
try:
    ast.parse(content)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(content)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_ldreal_{TS}", APP)
    raise SystemExit("Aborted")

# ═══════════════════════════════════════════════════════
# FIX 3: ld_assignments.html — full rewrite (table + actions + dropdowns)
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 3: ld_assignments template rewrite")
LDA = "templates/hr_types/ld_assignments.html"
shutil.copy2(LDA, f"{LDA}.bak_real_{TS}")

NEW_LDA = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import hr_page_header, kpi_card, badge, empty_state %}
{% block content %}
{{ hr_page_header('📝', 'Training Assignments', 'Assign and track employee training.', '#06b6d4') }}
{% include 'hr_types/_ultra_helpers.html' %}

<div style="display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('Total', stats.total, 'All assignments', '#06b6d4', '📚') }}
  {{ kpi_card('In Progress', stats.in_progress, 'Active courses', '#3b82f6', '⏳') }}
  {{ kpi_card('Completed', stats.completed, 'Finished', '#22c55e', '✅') }}
  {{ kpi_card('Overdue', stats.overdue, 'Past deadline', '#ef4444', '⚠️') }}
</div>

<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
  <h3 style="margin:0; color:#06b6d4;">📚 Active Training Assignments</h3>
  <button class="ultra-btn ultra-btn-primary" style="background:#06b6d4;" onclick="openModal('assignTrainingModal')">+ Assign Course</button>
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  {% if assignments %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem; min-width:780px;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">EMPLOYEE</th>
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">COURSE</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">CATEGORY</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">DEADLINE</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">STATUS</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">ACTIONS</th>
    </tr></thead>
    <tbody>
    {% for a in assignments %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.6rem;"><strong>{{ a.employee_name or 'Employee #' ~ a.employee_id }}</strong><br><small style="opacity:.6;">{{ a.department or '' }}</small></td>
      <td style="padding:.6rem;">{{ a.course_name }}</td>
      <td style="padding:.6rem; text-align:center; font-size:.78rem;">{{ a.course_category.replace('_',' ').title() }}</td>
      <td style="padding:.6rem; text-align:center; font-size:.8rem; opacity:.8;">{{ a.deadline.strftime('%Y-%m-%d') if a.deadline else '—' }}</td>
      <td style="padding:.6rem; text-align:center;">
        {% set sc = {'completed':'#22c55e','overdue':'#ef4444','in_progress':'#3b82f6','assigned':'#06b6d4','cancelled':'#94a3b8'} %}
        <span style="padding:.2rem .6rem; border-radius:20px; font-size:.7rem; font-weight:700; text-transform:uppercase; background:{{ sc.get(a.status,'#94a3b8') }}20; color:{{ sc.get(a.status,'#94a3b8') }};">{{ a.status.replace('_',' ') }}</span>
      </td>
      <td style="padding:.6rem; text-align:center; white-space:nowrap;">
        {% if a.status not in ('completed','cancelled') %}
        <button class="ultra-btn ultra-btn-sm" style="background:#22c55e; color:#fff;" title="Mark complete"
          onclick="completeTraining({{ a.id }}, '{{ a.course_name|e }}')">✅</button>
        <button class="ultra-btn ultra-btn-sm ultra-btn-danger" title="Cancel"
          onclick="cancelTraining({{ a.id }}, '{{ a.course_name|e }}')">🗑️</button>
        {% else %}
        <span style="opacity:.4; font-size:.78rem;">{% if a.status=='completed' %}Done {{ a.completed_at.strftime('%b %d') if a.completed_at else '' }}{% else %}—{% endif %}</span>
        {% endif %}
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}
  {{ empty_state('📝', 'No active assignments', 'Click "+ Assign Course" to start.') }}
  {% endif %}
</div>

<!-- Assign Modal -->
<div id="assignTrainingModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header"><h2 style="color:#06b6d4;">📚 Assign Course</h2><button class="ultra-modal-close" onclick="closeModal('assignTrainingModal')">×</button></div>
    <form onsubmit="event.preventDefault(); ajaxForm(this);" action="/api/training/assign">
      <div class="ultra-form-group"><label>Employee *</label>
        <select name="employee_id" class="ultra-form-control" required>
          <option value="">-- Select Employee --</option>
          {% for e in employees %}<option value="{{ e.id }}">{{ e.full_name }}{% if e.department %} ({{ e.department }}){% endif %}</option>{% endfor %}
        </select>
      </div>
      <div class="ultra-form-group"><label>Course *</label>
        <select name="course_name" id="courseSelect" class="ultra-form-control" required onchange="autoCategory()">
          <option value="">-- Select Course --</option>
          {% for c in catalog %}<option value="{{ c.name }}" data-cat="{{ c.category }}">{{ c.icon }} {{ c.name }} ({{ c.hours }}h)</option>{% endfor %}
          <option value="__custom__">➕ Other (custom)...</option>
        </select>
      </div>
      <div class="ultra-form-group" id="customCourseGroup" style="display:none;">
        <label>Custom Course Name</label>
        <input type="text" id="customCourse" class="ultra-form-control" placeholder="Enter course name">
      </div>
      <div class="ultra-form-group"><label>Category</label>
        <select name="course_category" id="catSelect" class="ultra-form-control">
          <option value="technical">💻 Technical</option>
          <option value="soft_skills">🗣️ Soft Skills</option>
          <option value="leadership">👔 Leadership</option>
          <option value="compliance">🛡️ Compliance</option>
          <option value="certification">🎓 Certification</option>
          <option value="other">Other</option>
        </select>
      </div>
      <div class="ultra-form-group"><label>Deadline</label><input type="date" name="deadline" class="ultra-form-control"></div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('assignTrainingModal')">Cancel</button>
        <button type="submit" class="ultra-btn ultra-btn-primary" style="background:#06b6d4;">📚 Assign</button>
      </div>
    </form>
  </div>
</div>
<script>
function autoCategory() {
  const sel = document.getElementById('courseSelect');
  const opt = sel.options[sel.selectedIndex];
  const custom = document.getElementById('customCourseGroup');
  if (sel.value === '__custom__') {
    custom.style.display = 'block';
    document.getElementById('customCourse').oninput = function(){ sel.dataset.customName = this.value; };
  } else {
    custom.style.display = 'none';
    const cat = opt.getAttribute('data-cat');
    if (cat) document.getElementById('catSelect').value = cat;
  }
}
function completeTraining(id, course) {
  if (!confirm('Mark "' + course + '" as completed?')) return;
  quickAction('/api/training/' + id + '/complete');
}
function cancelTraining(id, course) {
  if (!confirm('Cancel assignment "' + course + '"?')) return;
  quickAction('/api/training/' + id + '/cancel');
}
// Handle custom course name submission
document.querySelector('#assignTrainingModal form').addEventListener('submit', function(e){
  const sel = document.getElementById('courseSelect');
  if (sel.value === '__custom__') {
    const custom = document.getElementById('customCourse').value.trim();
    if (custom) { sel.insertAdjacentHTML('beforeend', '<option value="'+custom+'" selected></option>'); }
  }
});
</script>
{% endblock %}'''

with open(LDA, 'w', encoding='utf-8') as f:
    f.write(NEW_LDA)
print("  ✅ ld_assignments: real table + Complete/Cancel + employee/course dropdowns")

# ═══════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════
print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  VERIFICATION")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
with open(APP, 'r') as f:
    c = f.read()
print(f"  {'✅' if 'LD_CATALOG = [' in c else '❌'} LD_CATALOG constant")
print(f"  {'✅' if 'assignments=assignments, employees=employees' in c else '❌'} ld_assignments fetches data")
print(f"  {'✅' if 'def api_training_cancel' in c else '❌'} cancel API")
_overdue_check = "status='overdue'" in c
print(f"  {'✅' if _overdue_check else '❌'} auto-overdue logic")
with open(LDA, 'r') as f:
    t = f.read()
print(f"  {'✅' if 'completeTraining(' in t and 'cancelTraining(' in t else '❌'} complete/cancel buttons")
print(f"  {'✅' if 'Select Employee' in t else '❌'} employee dropdown")
print(f"  {'✅' if 'autoCategory' in t else '❌'} course dropdown + auto-category")
try:
    ast.parse(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")

print("\n  🎯 LD REAL SYSTEM DONE — RESTART Flask, test:")
print("     1. /learning/assignments → + Assign Course")
print("        → Employee DROPDOWN + Course DROPDOWN (auto-fills category)")
print("     2. Assign → appears in table with status")
print("     3. ✅ Complete → status=completed | 🗑️ Cancel → removed")
print("     4. Past-deadline assignments auto-flip to OVERDUE")
print("     5. /learning/gaps → shows overdue (now connected)")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
