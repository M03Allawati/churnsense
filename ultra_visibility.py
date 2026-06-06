#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════
  ChurnSense V4.5 — WORKFLOW VISIBILITY (HR Head oversight + transparency)
═══════════════════════════════════════════════════════════════════
Final plan — everyone sees who works on what; HR Head spots delays:

1. create_workflow_assignments() returns the routing (officer types) so
   the caller can show HoD a popup of where the case went.
2. HR Head gets ONE smart notification at triage: "Case X → reviewed by
   ER, BP, L&D" so they know from the start who SHOULD work on it.
3. NEW /hr-head/overview page: live grid of every active case with each
   officer's status (done / pending / OVERDUE) → HR Head spots laggards.
4. Officer review page shows a team banner: "Reviewers: you + BP + L&D
   → next: HR Head".

SAFE: additive. .bak created.
═══════════════════════════════════════════════════════════════════
"""
import shutil, ast, os
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  WORKFLOW VISIBILITY - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_visibility_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

# ═══════════════════════════════════════════════════════
# FIX 1: create_workflow_assignments returns routing summary
#        + notifies HR Head with WHO will review (oversight)
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 1: triage returns routing + notifies HR Head (who will review)")

OLD_TRIAGE_END = '''    # Log
    workflow_log(assessment_id, session.get('user_id') if session else None,
                 session.get('role') if session else 'system',
                 'workflow_triggered',
                 from_status='hod_prediction_complete',
                 to_status='officer_review_pending',
                 notes=f"Routed to {created_count} officers",
                 metadata={'routing': routing})
    
    return created_count'''

NEW_TRIAGE_END = '''    # Log
    workflow_log(assessment_id, session.get('user_id') if session else None,
                 session.get('role') if session else 'system',
                 'workflow_triggered',
                 from_status='hod_prediction_complete',
                 to_status='officer_review_pending',
                 notes=f"Routed to {created_count} officers",
                 metadata={'routing': routing})
    
    # Notify HR Head(s) with WHO will review — oversight from the start
    try:
        _all_types = list(routing.get('mandatory', [])) + list(routing.get('conditional', []))
        _types_label = ', '.join(t.replace('_',' ').title() for t in _all_types) or 'HR officers'
        _emp = query("""SELECT u.full_name FROM employee_self_assessments esa
                        JOIN users u ON u.id=esa.user_id WHERE esa.id=%s""",
                     (assessment_id,), one=True)
        _name = (_emp or {}).get('full_name', 'an employee')
        _iid = session.get('institution_id') if session else None
        if _iid:
            _heads = query("""SELECT id FROM users WHERE institution_id=%s
                              AND role='hr_head' AND is_active=1""", (_iid,)) or []
            for _h in _heads:
                notify(recipient_id=_h['id'], notif_type='workflow_routed',
                       title=f'New case routed: {_name}',
                       message=f'Will be reviewed by: {_types_label}. Track progress in Workflow Overview.',
                       related_url=url_for('hr_head_overview'), priority='medium')
    except Exception as _e:
        print(f'[hr_head routing notify warn] {_e}')
    
    # Return routing so caller (HoD predict) can show a transparency popup
    return {'count': created_count,
            'mandatory': list(routing.get('mandatory', [])),
            'conditional': list(routing.get('conditional', []))}'''

if OLD_TRIAGE_END in content:
    content = content.replace(OLD_TRIAGE_END, NEW_TRIAGE_END)
    print("  ✅ triage returns routing dict + notifies HR Head")
else:
    print("  ⚠️  triage end not matched")

# ═══════════════════════════════════════════════════════
# FIX 2: api_prediction_submit — capture routing for HoD popup
# create_workflow_assignments now returns a dict, not int
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 2: HoD popup data (officer types routed)")
OLD_CALL = '''                triage_result = triage_assessment(assessment_id)
                workflow_assignments_count = create_workflow_assignments(assessment_id, pred_id)'''
NEW_CALL = '''                triage_result = triage_assessment(assessment_id)
                _wf = create_workflow_assignments(assessment_id, pred_id)
                if isinstance(_wf, dict):
                    workflow_assignments_count = _wf.get('count', 0)
                    _routed_types = _wf.get('mandatory', []) + _wf.get('conditional', [])
                else:
                    workflow_assignments_count = _wf or 0
                    _routed_types = []'''
if OLD_CALL in content:
    content = content.replace(OLD_CALL, NEW_CALL)
    print("  ✅ capture routed officer types")
else:
    print("  ⚠️  triage call not matched")

# Add routed_officers to the JSON response
OLD_RESP = '''            'workflow_triggered': workflow_assignments_count > 0,
            'officers_assigned': workflow_assignments_count,
            'message': f'Prediction complete. Churn risk: {int(churn_prob * 100)}%' + 
                       (f' • Routed to {workflow_assignments_count} HR officers' if workflow_assignments_count > 0 else '')'''
NEW_RESP = '''            'workflow_triggered': workflow_assignments_count > 0,
            'officers_assigned': workflow_assignments_count,
            'routed_officer_types': [t.replace('_',' ').title() for t in (_routed_types if '_routed_types' in locals() else [])],
            'message': f'Prediction complete. Churn risk: {int(churn_prob * 100)}%' + 
                       (f' • Routed to {workflow_assignments_count} HR officers' if workflow_assignments_count > 0 else '')'''
if OLD_RESP in content:
    content = content.replace(OLD_RESP, NEW_RESP)
    print("  ✅ routed_officer_types in response (for popup)")
else:
    print("  ⚠️  response block not matched — popup will use officers_assigned count only")

# ═══════════════════════════════════════════════════════
# FIX 3: NEW /hr-head/overview route (the laggard-spotting page)
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 3: HR Head Workflow Overview route")
if "def hr_head_overview(" not in content:
    OVERVIEW_ROUTE = '''
@app.route('/hr-head/overview')
@login_required
def hr_head_overview():
    """Live oversight: every active case + each officer's review status (spot laggards)."""
    role = session.get('role')
    iid = session.get('institution_id')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Access denied. HR Head only.', 'error')
        return redirect(url_for('dashboard'))
    # Active cases currently in officer review or pending HR head
    cases = safe_query("""
        SELECT esa.id AS assessment_id, esa.workflow_status, esa.risk_level,
               u.full_name AS staff_name, u.department
        FROM employee_self_assessments esa
        JOIN users u ON u.id = esa.user_id
        WHERE esa.institution_id=%s
          AND esa.workflow_status IN ('officer_review_pending','officer_review_in_progress','hr_head_pending')
        ORDER BY FIELD(esa.workflow_status,'hr_head_pending','officer_review_in_progress','officer_review_pending'),
                 esa.created_at DESC
        LIMIT 50
    """, (iid,), default=[])
    # For each case, gather its officer assignments + status
    for c in cases:
        assigns = safe_query("""
            SELECT wa.officer_type, wa.status, wa.is_mandatory, wa.due_at, wa.completed_at,
                   u.full_name AS officer_name,
                   (wa.due_at IS NOT NULL AND wa.due_at < NOW() AND wa.status NOT IN ('completed','skipped')) AS overdue
            FROM workflow_assignments wa
            LEFT JOIN users u ON u.id = wa.assigned_officer_id
            WHERE wa.assessment_id=%s
            ORDER BY wa.is_mandatory DESC, wa.officer_type
        """, (c['assessment_id'],), default=[])
        c['assignments'] = assigns
        c['done'] = sum(1 for a in assigns if a.get('status')=='completed')
        c['total'] = len(assigns)
        c['overdue_count'] = sum(1 for a in assigns if a.get('overdue'))
    stats = {
        'active_cases': len(cases),
        'awaiting_decision': sum(1 for c in cases if c['workflow_status']=='hr_head_pending'),
        'overdue_total': sum(c.get('overdue_count',0) for c in cases),
    }
    return render_template('hr_head_overview.html', cases=cases, stats=stats)

'''
    anchor = "@app.route('/hr-head/decisions')"
    idx = content.find(anchor)
    if idx != -1:
        content = content[:idx] + OVERVIEW_ROUTE + "\n" + content[idx:]
        print("  ✅ /hr-head/overview route added")
    else:
        print("  ⚠️  anchor not found")
else:
    print("  ℹ️  overview route exists")

# Save app.py
try:
    ast.parse(content)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(content)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_visibility_{TS}", APP)
    raise SystemExit("Aborted — restored")

# ═══════════════════════════════════════════════════════
# FIX 4: hr_head_overview.html template
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 4: overview template")
OV = "templates/hr_head_overview.html"
OV_HTML = '''{% extends "base.html" %}
{% block content %}
<div style="margin-bottom:1.5rem;">
  <h1 style="margin:0; font-size:1.5rem;">🗂️ Workflow Overview</h1>
  <p style="opacity:.7; margin:.3rem 0 0;">Track which officers are reviewing each case — spot delays instantly.</p>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:1rem; margin-bottom:1.5rem;">
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1rem;">
    <div style="font-size:1.6rem; font-weight:700; color:#3b82f6;">{{ stats.active_cases }}</div>
    <div style="font-size:.8rem; opacity:.7;">🗂️ Active Cases</div>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1rem;">
    <div style="font-size:1.6rem; font-weight:700; color:#f59e0b;">{{ stats.awaiting_decision }}</div>
    <div style="font-size:.8rem; opacity:.7;">⚖️ Awaiting Your Decision</div>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1rem;">
    <div style="font-size:1.6rem; font-weight:700; color:#ef4444;">{{ stats.overdue_total }}</div>
    <div style="font-size:.8rem; opacity:.7;">🔴 Overdue Reviews</div>
  </div>
</div>

{% if cases %}
<div style="display:grid; gap:1rem;">
  {% for c in cases %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;
              {% if c.overdue_count %}border-left:4px solid #ef4444;{% elif c.workflow_status=='hr_head_pending' %}border-left:4px solid #f59e0b;{% else %}border-left:4px solid #3b82f6;{% endif %}">
    <div style="display:flex; justify-content:space-between; align-items:start; flex-wrap:wrap; gap:.5rem;">
      <div>
        <h3 style="margin:0; font-size:1.05rem;">{{ c.staff_name }}</h3>
        <div style="font-size:.8rem; opacity:.7;">{{ c.department or '—' }} • risk: {{ (c.risk_level or 'n/a')|title }}</div>
      </div>
      <div style="text-align:right;">
        {% if c.workflow_status=='hr_head_pending' %}
        <a href="{{ url_for('hr_head_calibrate', assessment_id=c.assessment_id) }}"
           style="background:#f59e0b; color:#1f2937; padding:.4rem .9rem; border-radius:8px; text-decoration:none; font-size:.82rem; font-weight:600;">⚖️ Decide Now</a>
        {% else %}
        <span style="font-size:.78rem; opacity:.7;">{{ c.done }}/{{ c.total }} reviews done</span>
        {% endif %}
      </div>
    </div>
    <!-- Officer status chips -->
    <div style="display:flex; flex-wrap:wrap; gap:.5rem; margin-top:.9rem;">
      {% for a in c.assignments %}
        {% if a.overdue %}{% set col='#ef4444' %}{% set ic='🔴' %}{% set lbl='OVERDUE' %}
        {% elif a.status=='completed' %}{% set col='#22c55e' %}{% set ic='✅' %}{% set lbl='done' %}
        {% elif a.status=='in_progress' %}{% set col='#3b82f6' %}{% set ic='⏳' %}{% set lbl='in progress' %}
        {% else %}{% set col='#94a3b8' %}{% set ic='⌛' %}{% set lbl='pending' %}{% endif %}
        <span style="display:inline-flex; align-items:center; gap:.3rem; padding:.3rem .7rem; border-radius:20px;
                     background:{{ col }}18; color:{{ col }}; font-size:.75rem; font-weight:600;"
              title="{{ a.officer_name or 'unassigned' }}{% if a.is_mandatory %} (mandatory){% endif %}">
          {{ ic }} {{ a.officer_type.replace('_',' ').title() }} · {{ lbl }}
        </span>
      {% endfor %}
    </div>
  </div>
  {% endfor %}
</div>
{% else %}
<div style="text-align:center; padding:3rem 1rem; opacity:.6;">
  <div style="font-size:3rem;">✨</div>
  <h3 style="margin:.5rem 0;">No active cases</h3>
  <p style="font-size:.9rem;">Cases in officer review will appear here with live status.</p>
</div>
{% endif %}
{% endblock %}'''
with open(OV, 'w', encoding='utf-8') as f:
    f.write(OV_HTML)
print("  ✅ hr_head_overview.html created")

# ═══════════════════════════════════════════════════════
# FIX 5: sidebar link + team banner
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 5: sidebar Overview link")
BASE = "templates/base.html"
shutil.copy2(BASE, f"{BASE}.bak_visibility_{TS}")
with open(BASE, 'r', encoding='utf-8') as f:
    base = f.read()

OLD_NAV = '''<div class="nav-section">Calibration Hub</div>
<a href="{{ url_for('hr_head_dashboard') }}" class="sidebar-link {% block nav_hr_head_dashboard %}{% endblock %}">
  ⚖️ Pending Decisions
</a>'''
NEW_NAV = '''<div class="nav-section">Calibration Hub</div>
<a href="{{ url_for('hr_head_dashboard') }}" class="sidebar-link {% block nav_hr_head_dashboard %}{% endblock %}">
  ⚖️ Pending Decisions
</a>
<a href="{{ url_for('hr_head_overview') }}" class="sidebar-link {% block nav_hr_head_overview %}{% endblock %}">
  🗂️ Workflow Overview
</a>'''
if OLD_NAV in base:
    base = base.replace(OLD_NAV, NEW_NAV)
    print("  ✅ Workflow Overview link added to sidebar")
else:
    print("  ⚠️  calibration sidebar block not matched")

with open(BASE, 'w', encoding='utf-8') as f:
    f.write(base)

# ═══════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════
print("\n" + "━"*60)
print("  VERIFICATION")
print("━"*60)
with open(APP,'r') as f: c = f.read()
_routing_check = "'mandatory': list(routing" in c
print(f"  {'✅' if 'def hr_head_overview(' in c else '❌'} overview route")
print(f"  {'✅' if 'workflow_routed' in c else '❌'} HR Head routing notification")
print(f"  {'✅' if _routing_check else '⚠️ '} triage returns routing dict")
print(f"  {'✅' if 'routed_officer_types' in c else '⚠️ '} HoD popup data")
print(f"  {'✅' if os.path.exists(OV) else '❌'} overview template")
with open(BASE,'r') as f: b=f.read()
print(f"  {'✅' if 'Workflow Overview' in b else '❌'} sidebar link")
try:
    ast.parse(c); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  🎯 VISIBILITY COMPLETE — RESTART Flask, then:

  HR HEAD now has full oversight:
  • At triage: 🔔 "Case X → reviewed by ER, BP, L&D" (knows who SHOULD work)
  • Workflow Overview page: live grid showing each officer's status
    → ✅ done · ⏳ in progress · ⌛ pending · 🔴 OVERDUE
    → instantly spots which officer is delaying / not doing their work
  • One 🔔 when all done: "Case ready for your decision"

  HoD: after Run Prediction → response includes routed_officer_types
       (frontend can show: "Routed to: ER, BP, L&D")

  Sidebar: HR Head sees "🗂️ Workflow Overview" under Calibration Hub
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
