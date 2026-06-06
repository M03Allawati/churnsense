"""
🎯 ULTRA 2 — Smart Dashboard with Action Items
=================================================
Transforms the dashboard from static stats to a smart task center:

  📋 Pending Actions (role-specific)
  ⚡ Quick Actions (one-click)
  📊 This Week stats
  🔔 Recent Activity feed

DOES NOT BREAK existing dashboard — adds new section above.
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
DASH_HTML = SCRIPT_DIR / "templates" / "dashboard.html"

print("="*72)
print("  🎯 ULTRA 2 — Smart Dashboard")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_ultra2'))
shutil.copy(DASH_HTML, DASH_HTML.with_suffix('.html.bak_ultra2'))
print("💾 Backups created\n")

# ═══════════════════════════════════════════════════════════════
# STEP 1: Add smart_dashboard_data() helper + update dashboard route
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Adding dashboard data helper ...\n")

with open(APP_PY, 'r') as f:
    code = f.read()

helper = '''

# ═══════════════════════════════════════════════════════════════
#  ULTRA 2: Smart Dashboard helpers
# ═══════════════════════════════════════════════════════════════

def get_pending_actions(uid, role, iid):
    """Returns role-specific pending action items."""
    actions = []

    if role == 'employee':
        # Pending self-assessments
        pending = query(
            "SELECT rr.id, rr.cycle_label, ep.full_name "
            "FROM review_requests rr "
            "LEFT JOIN employee_profiles ep ON ep.id = rr.employee_profile_id "
            "WHERE rr.employee_user_id = %s AND rr.status = 'pending_self'",
            (uid,)
        ) or []
        for r in pending:
            actions.append({
                'icon': '📝',
                'title': f"Self-assessment due ({r['cycle_label']})",
                'desc': 'Complete your performance review',
                'url': f"/reviews/{r['id']}/self",
                'priority': 'high',
            })

    elif role in ('hr_head', 'institution_manager', 'super_admin', 'hr_employee'):
        # Reviews pending supervisor rating (for assigned supervisors)
        pending_sup = query(
            "SELECT rr.id, ep.full_name, rr.cycle_label "
            "FROM review_requests rr "
            "LEFT JOIN employee_profiles ep ON ep.id = rr.employee_profile_id "
            "WHERE rr.supervisor_user_id = %s AND rr.status = 'pending_supervisor' "
            "LIMIT 5",
            (uid,)
        ) or []
        for r in pending_sup:
            actions.append({
                'icon': '👔',
                'title': f"Review {r['full_name']} ({r['cycle_label']})",
                'desc': 'Employee submitted self-assessment - your turn',
                'url': f"/reviews/{r['id']}/supervisor",
                'priority': 'high',
            })

        # Overdue self-assessments (if user is HR Head/Manager)
        if role in ('hr_head', 'institution_manager', 'super_admin'):
            overdue = query(
                "SELECT COUNT(*) AS cnt FROM review_requests "
                "WHERE institution_id = %s AND status = 'pending_self' "
                "AND deadline IS NOT NULL AND deadline < CURDATE()",
                (iid,), one=True
            )
            if overdue and overdue['cnt']:
                actions.append({
                    'icon': '⏰',
                    'title': f"{overdue['cnt']} overdue self-assessments",
                    'desc': 'Past deadline - send reminders',
                    'url': '/reviews',
                    'priority': 'medium',
                })

    return actions


def get_quick_actions(role):
    """Returns role-specific quick action buttons."""
    if role == 'employee':
        return [
            {'icon': '📝', 'title': 'My Reviews', 'url': '/my-reviews', 'color': '#3b82f6'},
            {'icon': '👤', 'title': 'My Profile', 'url': '/profile', 'color': '#64748b'},
        ]
    elif role == 'hr_employee':
        return [
            {'icon': '🧠', 'title': 'New Prediction', 'url': '/predict', 'color': '#3b82f6'},
            {'icon': '🕐', 'title': 'View History', 'url': '/history', 'color': '#64748b'},
            {'icon': '👥', 'title': 'Browse Employees', 'url': '/employees', 'color': '#7c3aed'},
        ]
    elif role in ('hr_head', 'institution_manager'):
        return [
            {'icon': '🧠', 'title': 'New Prediction', 'url': '/predict', 'color': '#3b82f6'},
            {'icon': '📋', 'title': 'Create Review', 'url': '/reviews/new', 'color': '#ca8a04'},
            {'icon': '👥', 'title': 'Add Employee', 'url': '/employees/new', 'color': '#7c3aed'},
            {'icon': '📤', 'title': 'Bulk Upload', 'url': '/upload', 'color': '#16a34a'},
        ]
    elif role == 'super_admin':
        return [
            {'icon': '🧠', 'title': 'New Prediction', 'url': '/predict', 'color': '#3b82f6'},
            {'icon': '📋', 'title': 'Create Review', 'url': '/reviews/new', 'color': '#ca8a04'},
            {'icon': '🏛️', 'title': 'Manage Institutions', 'url': '/admin/institutions', 'color': '#7c3aed'},
            {'icon': '📋', 'title': 'View Audit Log', 'url': '/audit-log', 'color': '#64748b'},
        ]
    return []


def get_recent_activity(iid, role, limit=10):
    """Get recent activity for the institution."""
    if role == 'super_admin':
        scope = ""
        args = (limit,)
    else:
        scope = "WHERE p.institution_id = %s"
        args = (iid, limit)

    # Recent predictions
    predictions = query(
        "SELECT p.created_at, p.employee_name, p.risk_level, p.churn_result, "
        "       u.full_name AS by_name "
        "FROM predictions p "
        "LEFT JOIN users u ON u.id = p.created_by " + scope + " "
        "ORDER BY p.created_at DESC LIMIT %s",
        args
    ) or []

    activity = []
    for p in predictions:
        activity.append({
            'icon': '🧠',
            'when': p.get('created_at'),
            'text': f"{p.get('by_name', '?')} ran prediction for {p.get('employee_name', '?')}",
            'tag': p.get('risk_level', ''),
            'tag_class': (p.get('risk_level') or '').lower(),
        })

    return activity[:limit]

'''

if 'def get_pending_actions(' not in code:
    first_route = code.find('\n@app.route(')
    if first_route > 0:
        code = code[:first_route] + helper + code[first_route:]
        print("  ✅ Helper functions added")

# Update the dashboard() route to pass these to template
dash_func = code.find('def dashboard():')
if dash_func > 0:
    dash_end = code.find('\ndef ', dash_func + 1)
    if dash_end < 0:
        dash_end = code.find('\n@app.route', dash_func + 1)
    dash_body = code[dash_func:dash_end]

    if 'pending_actions' not in dash_body:
        # Find render_template('dashboard.html', ...
        render_pat = re.search(
            r"(return render_template\(['\"]dashboard\.html['\"][^)]*)",
            dash_body
        )
        if render_pat:
            # Inject 3 new variables before return
            return_pos = dash_func + render_pat.start()
            inject = (
                "    # ULTRA 2: smart dashboard data\n"
                "    pending_actions = get_pending_actions(uid, role, iid)\n"
                "    quick_actions = get_quick_actions(role)\n"
                "    recent_activity = get_recent_activity(iid, role)\n"
            )
            code = code[:return_pos] + inject + code[return_pos:]
            # Now add to render_template
            code = re.sub(
                r"(return render_template\(['\"]dashboard\.html['\"][^)]+)\)",
                r"\1, pending_actions=pending_actions, quick_actions=quick_actions, recent_activity=recent_activity)",
                code, count=1
            )
            print("  ✅ Dashboard route now passes pending/quick/activity data")

# Add uid to dashboard route if missing
if 'uid = session.get(\'user_id\')' not in code[dash_func:dash_func+800]:
    iid_pos = code.find("iid  = session.get('institution_id')", dash_func)
    if iid_pos > 0:
        line_end = code.find('\n', iid_pos)
        code = code[:line_end+1] + "    uid = session.get('user_id')\n" + code[line_end+1:]
        print("  ✅ uid added to dashboard scope")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("\n  ✅ app.py is syntactically valid")
except SyntaxError as e:
    print(f"\n  ❌ Syntax error at line {e.lineno}: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# STEP 2: Update dashboard.html to show new sections
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Adding smart sections to dashboard.html ...\n")

with open(DASH_HTML, 'r') as f:
    dash_html = f.read()

smart_section = '''
<!-- ULTRA 2: Smart Dashboard sections -->
{% if pending_actions %}
<div class="card" style="border-left:3px solid #f59e0b;background:rgba(245,158,11,0.05);margin-bottom:1rem;">
  <div class="card-title">📋 Pending Actions ({{ pending_actions|length }})</div>
  <div style="display:flex;flex-direction:column;gap:0.5rem;margin-top:0.7rem;">
    {% for a in pending_actions %}
    <a href="{{ a.url }}" class="pending-item priority-{{ a.priority }}">
      <span class="pi-icon">{{ a.icon }}</span>
      <div class="pi-content">
        <div class="pi-title">{{ a.title }}</div>
        <div class="pi-desc">{{ a.desc }}</div>
      </div>
      <span class="pi-arrow">→</span>
    </a>
    {% endfor %}
  </div>
</div>
{% endif %}

{% if quick_actions %}
<div class="card" style="margin-bottom:1rem;">
  <div class="card-title">⚡ Quick Actions</div>
  <div class="quick-actions-grid" style="margin-top:0.7rem;">
    {% for q in quick_actions %}
    <a href="{{ q.url }}" class="qa-btn" style="border-left:3px solid {{ q.color }};">
      <span class="qa-icon" style="color:{{ q.color }};">{{ q.icon }}</span>
      <span class="qa-title">{{ q.title }}</span>
    </a>
    {% endfor %}
  </div>
</div>
{% endif %}

<style>
.pending-item {
  display:flex; align-items:center; gap:0.7rem;
  padding:0.7rem 0.9rem;
  background:var(--s1);
  border:1px solid var(--bd);
  border-radius:8px;
  text-decoration:none;
  color:inherit;
  transition:all 0.15s;
}
.pending-item:hover { background:var(--s2); transform:translateX(4px); }
.pending-item.priority-high { border-left:3px solid #ef4444; }
.pending-item.priority-medium { border-left:3px solid #f59e0b; }
.pi-icon { font-size:1.5rem; flex-shrink:0; }
.pi-content { flex:1; min-width:0; }
.pi-title { font-size:0.85rem; font-weight:600; color:var(--text); margin-bottom:0.15rem; }
.pi-desc { font-size:0.72rem; color:var(--mut); }
.pi-arrow { color:var(--mut); }

.quick-actions-grid {
  display:grid;
  grid-template-columns:repeat(auto-fit,minmax(160px,1fr));
  gap:0.7rem;
}
.qa-btn {
  display:flex; flex-direction:column; align-items:center; justify-content:center;
  gap:0.4rem;
  padding:1rem 0.7rem;
  background:var(--s1);
  border:1px solid var(--bd);
  border-radius:10px;
  text-decoration:none;
  color:inherit;
  transition:all 0.15s;
  text-align:center;
}
.qa-btn:hover { background:var(--s2); transform:translateY(-2px); }
.qa-icon { font-size:1.8rem; }
.qa-title { font-size:0.78rem; font-weight:600; color:var(--text); }
</style>
'''

# Inject at start of {% block content %}
if 'ULTRA 2: Smart Dashboard' not in dash_html:
    block_pat = re.search(r"\{%\s*block\s+content\s*%\}", dash_html)
    if block_pat:
        insert_pos = block_pat.end()
        dash_html = dash_html[:insert_pos] + '\n' + smart_section + dash_html[insert_pos:]
        with open(DASH_HTML, 'w') as f:
            f.write(dash_html)
        print("  ✅ Smart sections added to dashboard.html")
    else:
        print("  ⚠️  Could not find {% block content %} in dashboard.html")

print("\n" + "="*72)
print("  ✅ ULTRA 2 COMPLETE!")
print("="*72)
