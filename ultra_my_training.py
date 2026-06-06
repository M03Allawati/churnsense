#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════
  ChurnSense V4.5 — MY TRAINING (close the L&D loop, bidirectional)
═══════════════════════════════════════════════════════════════════
THE MISSING LINK: HR (L&D) assigns courses, but employees had no way to
SEE or ACT on them. This makes it two-way:

  L&D assigns course → 🔔 employee notified → employee opens "My Training"
  → sees courses → updates progress / marks complete → L&D sees the update

Adds:
1. /my-training route (staff_member) — lists their assigned courses
2. my_training.html — progress bars, "Update Progress", "Mark Complete"
3. /api/my-training/<id>/progress — employee updates own progress
4. notify() on assignment (L&D assign → employee gets a bell alert)
5. Sidebar link "My Training" for staff
═══════════════════════════════════════════════════════════════════
"""
import shutil, ast, re
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  MY TRAINING (close L&D loop) - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_mytraining_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

# ═══════════════════════════════════════════════════════
# FIX 1: Add /my-training route + progress API
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 1: /my-training route + progress API")
if "def my_training(" not in content:
    NEW_ROUTES = '''
@app.route('/my-training')
@login_required
def my_training():
    """Employee view of their assigned training courses."""
    if session.get('role') != 'staff_member':
        flash('This page is for employees.', 'error')
        return redirect(url_for('dashboard'))
    uid = session.get('user_id')
    iid = session.get('institution_id')
    # Auto-mark overdue
    execute("""UPDATE training_assignments SET status='overdue'
               WHERE employee_id=%s AND status IN ('assigned','in_progress')
               AND deadline IS NOT NULL AND deadline < CURDATE()""", (uid,))
    courses = safe_query("""
        SELECT ta.*, u.full_name AS assigned_by_name
        FROM training_assignments ta
        LEFT JOIN users u ON u.id = ta.assigned_by
        WHERE ta.employee_id=%s AND ta.status != 'cancelled'
        ORDER BY FIELD(ta.status,'overdue','in_progress','assigned','completed'), ta.deadline ASC
    """, (uid,), default=[])
    stats = {
        'total': len(courses),
        'completed': sum(1 for c in courses if c.get('status')=='completed'),
        'in_progress': sum(1 for c in courses if c.get('status')=='in_progress'),
        'pending': sum(1 for c in courses if c.get('status') in ('assigned','overdue')),
    }
    return render_template('staff/my_training.html', courses=courses, stats=stats)


@app.route('/api/my-training/<int:assign_id>/progress', methods=['POST'])
@login_required
def api_my_training_progress(assign_id):
    """Employee updates their own course progress."""
    if session.get('role') != 'staff_member':
        return jsonify({'success': False, 'message': 'Employees only'}), 403
    uid = session.get('user_id')
    try:
        # Verify ownership
        owned = query("SELECT id FROM training_assignments WHERE id=%s AND employee_id=%s", (assign_id, uid), one=True)
        if not owned:
            return jsonify({'success': False, 'message': 'Course not found'}), 404
        progress = int(request.form.get('progress', 0))
        progress = max(0, min(100, progress))
        if progress >= 100:
            execute("""UPDATE training_assignments SET progress_pct=100, status='completed',
                       completed_at=NOW() WHERE id=%s AND employee_id=%s""", (assign_id, uid))
            msg = 'Course completed! 🎉'
        else:
            new_status = 'in_progress' if progress > 0 else 'assigned'
            execute("""UPDATE training_assignments SET progress_pct=%s, status=%s
                       WHERE id=%s AND employee_id=%s""", (progress, new_status, assign_id, uid))
            msg = f'Progress updated to {progress}%'
        return jsonify({'success': True, 'message': msg})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

'''
    # Insert before the my_leaves route (a known staff route anchor)
    anchor = "@app.route('/my-leaves')"
    idx = content.find(anchor)
    if idx != -1:
        content = content[:idx] + NEW_ROUTES + "\n" + content[idx:]
        print("  ✅ /my-training + progress API added")
    else:
        print("  ⚠️  anchor not found, appending at end")
        content += "\n" + NEW_ROUTES
else:
    print("  ℹ️  my_training already exists")

# ═══════════════════════════════════════════════════════
# FIX 2: notify employee when L&D assigns a course
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 2: notify employee on course assignment")
OLD_ASSIGN = '''        execute("""
            INSERT INTO training_assignments (institution_id, employee_id, course_name, course_category, assigned_by, deadline)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (iid, emp_id, course, category, uid, deadline))
        return jsonify({'success': True, 'message': 'Training assigned'})'''
NEW_ASSIGN = '''        execute("""
            INSERT INTO training_assignments (institution_id, employee_id, course_name, course_category, assigned_by, deadline)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (iid, emp_id, course, category, uid, deadline))
        # Notify the employee they have a new course (closes the L&D loop)
        try:
            notify(recipient_id=int(emp_id), notif_type='training_assigned',
                   title='New training assigned',
                   message=f'You have been assigned: {course}. Open My Training to start.',
                   related_url=url_for('my_training'), priority='medium')
        except Exception as _e:
            print(f"[training notify warning] {_e}")
        return jsonify({'success': True, 'message': 'Training assigned'})'''
if OLD_ASSIGN in content:
    content = content.replace(OLD_ASSIGN, NEW_ASSIGN)
    print("  ✅ employee notified on assignment")
else:
    print("  ⚠️  assign API block not matched")

# Save app.py
try:
    ast.parse(content)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(content)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_mytraining_{TS}", APP)
    raise SystemExit("Aborted — restored")

# ═══════════════════════════════════════════════════════
# FIX 3: Create my_training.html template
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 3: my_training.html template")
TMPL = "templates/staff/my_training.html"
TMPL_CONTENT = '''{% extends "base.html" %}
{% block content %}
<div style="margin-bottom:1.5rem;">
  <h1 style="margin:0; font-size:1.5rem;">📚 My Training</h1>
  <p style="opacity:.7; margin:.3rem 0 0 0;">Courses assigned to you for growth & development.</p>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:1rem; margin-bottom:1.5rem;">
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1rem;">
    <div style="font-size:1.6rem; font-weight:700; color:#06b6d4;">{{ stats.total }}</div>
    <div style="font-size:.8rem; opacity:.7;">📚 Total Courses</div>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1rem;">
    <div style="font-size:1.6rem; font-weight:700; color:#3b82f6;">{{ stats.in_progress }}</div>
    <div style="font-size:.8rem; opacity:.7;">⏳ In Progress</div>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1rem;">
    <div style="font-size:1.6rem; font-weight:700; color:#22c55e;">{{ stats.completed }}</div>
    <div style="font-size:.8rem; opacity:.7;">✅ Completed</div>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1rem;">
    <div style="font-size:1.6rem; font-weight:700; color:#f59e0b;">{{ stats.pending }}</div>
    <div style="font-size:.8rem; opacity:.7;">📋 To Start</div>
  </div>
</div>

{% if courses %}
<div style="display:grid; gap:1rem;">
  {% for c in courses %}
  {% set sc = {'completed':'#22c55e','overdue':'#ef4444','in_progress':'#3b82f6','assigned':'#06b6d4'} %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-left:4px solid {{ sc.get(c.status,'#94a3b8') }}; border-radius:12px; padding:1.2rem;">
    <div style="display:flex; justify-content:space-between; align-items:start; flex-wrap:wrap; gap:.5rem;">
      <div style="flex:1; min-width:200px;">
        <h3 style="margin:0; font-size:1.05rem;">{{ c.course_name }}</h3>
        <div style="font-size:.8rem; opacity:.7; margin-top:.25rem;">
          {{ c.course_category.replace('_',' ').title() }}
          {% if c.assigned_by_name %} • assigned by {{ c.assigned_by_name }}{% endif %}
          {% if c.deadline %} • due {{ c.deadline.strftime('%Y-%m-%d') }}{% endif %}
        </div>
      </div>
      <span style="padding:.25rem .7rem; border-radius:20px; font-size:.72rem; font-weight:700; text-transform:uppercase; background:{{ sc.get(c.status,'#94a3b8') }}20; color:{{ sc.get(c.status,'#94a3b8') }}; white-space:nowrap;">{{ c.status.replace('_',' ') }}</span>
    </div>

    <!-- Progress bar -->
    <div style="margin-top:.9rem;">
      <div style="display:flex; justify-content:space-between; font-size:.75rem; opacity:.7; margin-bottom:.3rem;">
        <span>Progress</span><span id="pct-{{ c.id }}">{{ c.progress_pct or 0 }}%</span>
      </div>
      <div style="background:var(--bd); border-radius:99px; height:8px; overflow:hidden;">
        <div id="bar-{{ c.id }}" style="background:{{ sc.get(c.status,'#06b6d4') }}; height:100%; width:{{ c.progress_pct or 0 }}%; transition:width .3s;"></div>
      </div>
    </div>

    {% if c.status != 'completed' %}
    <div style="margin-top:1rem; display:flex; gap:.5rem; align-items:center; flex-wrap:wrap;">
      <input type="range" min="0" max="100" value="{{ c.progress_pct or 0 }}" step="10"
             id="range-{{ c.id }}" oninput="document.getElementById('pct-{{ c.id }}').textContent=this.value+'%'; document.getElementById('bar-{{ c.id }}').style.width=this.value+'%';"
             style="flex:1; min-width:140px;">
      <button onclick="saveProgress({{ c.id }})"
              style="background:#3b82f6; color:#fff; border:none; padding:.5rem 1rem; border-radius:8px; cursor:pointer; font-size:.85rem;">💾 Save</button>
      <button onclick="completeCourse({{ c.id }})"
              style="background:#22c55e; color:#fff; border:none; padding:.5rem 1rem; border-radius:8px; cursor:pointer; font-size:.85rem;">✅ Mark Complete</button>
    </div>
    {% else %}
    <div style="margin-top:.8rem; font-size:.82rem; color:#22c55e;">
      ✅ Completed{% if c.completed_at %} on {{ c.completed_at.strftime('%Y-%m-%d') }}{% endif %}
    </div>
    {% endif %}
  </div>
  {% endfor %}
</div>
{% else %}
<div style="text-align:center; padding:3rem 1rem; opacity:.6;">
  <div style="font-size:3rem;">📚</div>
  <h3 style="margin:.5rem 0;">No training assigned yet</h3>
  <p style="font-size:.9rem;">When HR assigns you a course, it will appear here.</p>
</div>
{% endif %}

<script>
async function saveProgress(id) {
  const val = document.getElementById('range-'+id).value;
  const fd = new FormData(); fd.append('progress', val);
  try {
    const r = await fetch('/api/my-training/'+id+'/progress', {method:'POST', body:fd});
    const d = await r.json();
    if (d.success) { location.reload(); }
    else alert(d.message || 'Error');
  } catch(e) { alert('Network error'); }
}
async function completeCourse(id) {
  if (!confirm('Mark this course as completed?')) return;
  const fd = new FormData(); fd.append('progress', '100');
  try {
    const r = await fetch('/api/my-training/'+id+'/progress', {method:'POST', body:fd});
    const d = await r.json();
    if (d.success) { location.reload(); }
    else alert(d.message || 'Error');
  } catch(e) { alert('Network error'); }
}
</script>
{% endblock %}'''

import os
os.makedirs("templates/staff", exist_ok=True)
with open(TMPL, 'w', encoding='utf-8') as f:
    f.write(TMPL_CONTENT)
print("  ✅ my_training.html created (progress bars + complete buttons)")

# ═══════════════════════════════════════════════════════
# FIX 4: Add sidebar link for staff
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 4: sidebar 'My Training' link")
BASE = "templates/base.html"
shutil.copy2(BASE, f"{BASE}.bak_mytraining_{TS}")
with open(BASE, 'r', encoding='utf-8') as f:
    base = f.read()

# Insert after the my_profile staff link
OLD_NAV = '''        {% if session.get('role') == 'staff_member' %}
          <a href="{{ url_for('my_profile') }}" class="nav-a {% if request.endpoint == 'my_profile' %}active{% endif %}">'''
NEW_NAV = '''        {% if session.get('role') == 'staff_member' %}
          <a href="{{ url_for('my_training') }}" class="nav-a {% if request.endpoint == 'my_training' %}active{% endif %}">
            📚 My Training
          </a>
          <a href="{{ url_for('my_profile') }}" class="nav-a {% if request.endpoint == 'my_profile' %}active{% endif %}">'''
if OLD_NAV in base:
    base = base.replace(OLD_NAV, NEW_NAV)
    print("  ✅ sidebar link added")
else:
    print("  ⚠️  staff nav anchor not matched — link may need manual add")

with open(BASE, 'w', encoding='utf-8') as f:
    f.write(base)

# ═══════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════
print("\n" + "━"*60)
print("  VERIFICATION")
print("━"*60)
with open(APP, 'r') as f:
    c = f.read()
print(f"  {'✅' if 'def my_training(' in c else '❌'} /my-training route")
print(f"  {'✅' if 'def api_my_training_progress(' in c else '❌'} progress API")
print(f"  {'✅' if 'training_assigned' in c else '❌'} assign notification")
print(f"  {'✅' if os.path.exists(TMPL) else '❌'} my_training.html")
with open(BASE,'r') as f: b=f.read()
print(f"  {'✅' if 'My Training' in b else '❌'} sidebar link")
try:
    ast.parse(c); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  🎯 L&D LOOP CLOSED — RESTART Flask, test:
  1. Login as L&D (hr_ld@testinst.om) → assign a course to an employee
  2. That employee now gets a 🔔 notification
  3. Login as that staff_member → sidebar "📚 My Training"
     → sees the course → drag progress / Mark Complete
  4. Login back as L&D → /learning/assignments → sees updated status
  → Fully bidirectional: HR ↔ Employee

  TEST EMPLOYEE: Sultan Al-Harthi (id=146) already has 3 courses assigned!
  Find his login email in users table to test immediately.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
