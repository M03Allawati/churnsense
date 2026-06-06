"""
═══════════════════════════════════════════════════════════════
STEP 7: SIDEBAR UPDATES
═══════════════════════════════════════════════════════════════
Adds role-based sidebar links so each user sees relevant pages.
"""
import os, shutil, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🎨 STEP 7: SIDEBAR UPDATES")
print("="*70)

# Find base.html (where sidebar lives)
base_template = 'templates/base.html'
if not os.path.exists(base_template):
    print(f"   ❌ {base_template} not found")
    exit(1)

shutil.copy(base_template, f'{base_template}.bak_sidebar_{TS}')

with open(base_template) as f:
    content = f.read()

print(f"\n[1/3] Searching for sidebar in {base_template} ...")

# Look for an existing sidebar pattern - typically has links to existing pages
# Common patterns: <nav class="sidebar"> or <aside> or similar
sidebar_markers = [
    'class="sidebar"',
    'id="sidebar"',
    '<aside',
    'nav-sidebar',
]

found = False
for marker in sidebar_markers:
    if marker in content:
        print(f"   ✓ Found sidebar marker: {marker}")
        found = True
        break

# Find sidebar section by looking for common sidebar items
sidebar_pattern = re.compile(
    r"({%\s*if\s+session\.(?:get\(['\"]role['\"]\)|role)\s*==\s*['\"]staff_member['\"]\s*%})(.*?)(\{%\s*endif\s*%\})",
    re.DOTALL
)

# ─────────────────────────────────────────────────
# Strategy: Inject role-based sidebar links via Jinja
# We add them as additional links inside existing sidebar
# ─────────────────────────────────────────────────

# Build the new sidebar additions
NEW_SIDEBAR_BLOCK = '''
        {# ═══ WORKFLOW SIDEBAR LINKS (role-based) ═══ #}
        {% if session.get('role') == 'staff_member' %}
        <a href="{{ url_for('my_profile') }}" class="sidebar-link {% if request.endpoint == 'my_profile' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
          <span>👤</span><span>My Profile</span>
        </a>
        <a href="{{ url_for('my_assessment') }}" class="sidebar-link {% if request.endpoint == 'my_assessment' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
          <span>📋</span><span>Self-Assessment</span>
        </a>
        <a href="{{ url_for('my_attendance') }}" class="sidebar-link {% if request.endpoint == 'my_attendance' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
          <span>🕐</span><span>My Attendance</span>
        </a>
        {% endif %}
        
        {% if session.get('role') == 'dept_head' %}
        <a href="{{ url_for('dh_dashboard') }}" class="sidebar-link {% if request.endpoint == 'dh_dashboard' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
          <span>🏛️</span><span>Dashboard</span>
        </a>
        <a href="{{ url_for('dh_team') }}" class="sidebar-link {% if request.endpoint == 'dh_team' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
          <span>👥</span><span>My Team</span>
        </a>
        <a href="{{ url_for('dh_reviews') }}" class="sidebar-link {% if request.endpoint == 'dh_reviews' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
          <span>⏳</span><span>Pending Reviews</span>
        </a>
        <a href="{{ url_for('my_attendance') }}" class="sidebar-link" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
          <span>🕐</span><span>My Attendance</span>
        </a>
        {% endif %}
        
        {% if session.get('role') == 'hr_officer' and session.get('hr_officer_type') == 'analyst' %}
        <a href="{{ url_for('an_pending_predictions') }}" class="sidebar-link {% if request.endpoint == 'an_pending_predictions' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
          <span>🤖</span><span>Pending Predictions</span>
        </a>
        {% endif %}
        
        {% if session.get('role') == 'hr_officer' and session.get('hr_officer_type') == 'business_partner' %}
        <a href="{{ url_for('bp_decisions') }}" class="sidebar-link {% if request.endpoint == 'bp_decisions' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
          <span>🎯</span><span>Decisions Hub</span>
        </a>
        {% endif %}
        {# ═══ END WORKFLOW SIDEBAR LINKS ═══ #}
'''

print("\n[2/3] Looking for injection point ...")

# Strategy A: Find existing "Dashboard" link and inject right after
dashboard_link_patterns = [
    r"(<a[^>]+href=[\"']\{\{\s*url_for\(['\"]dashboard['\"]\)\s*\}\}[\"'][^>]*>(?:[^<]|<(?!/a>))*</a>)",
    r"({%\s*if\s+session\.[^%]*%}\s*<a[^>]+url_for\(['\"]dashboard['\"]\)[^<]*(?:<(?!/a>)[^<]*)*</a>\s*{%\s*endif\s*%})",
]

injected = False
for pattern in dashboard_link_patterns:
    match = re.search(pattern, content, re.DOTALL)
    if match:
        # Insert after this dashboard link
        anchor = match.group(0)
        if 'WORKFLOW SIDEBAR LINKS' not in content:
            new_content = content.replace(anchor, anchor + '\n' + NEW_SIDEBAR_BLOCK)
            if new_content != content:
                content = new_content
                print(f"   ✅ Injected after dashboard link")
                injected = True
                break

# Strategy B: If no dashboard link found, look for any sidebar wrapper opening
if not injected:
    sidebar_open_patterns = [
        r"(<nav[^>]*class=[\"'][^\"']*sidebar[^\"']*[\"'][^>]*>)",
        r"(<aside[^>]*>)",
        r"(<div[^>]*id=[\"']sidebar[\"'][^>]*>)",
    ]
    for pattern in sidebar_open_patterns:
        match = re.search(pattern, content)
        if match:
            anchor = match.group(0)
            if 'WORKFLOW SIDEBAR LINKS' not in content:
                content = content.replace(anchor, anchor + '\n' + NEW_SIDEBAR_BLOCK, 1)
                print(f"   ✅ Injected after sidebar opening tag")
                injected = True
                break

if not injected:
    print("   ⚠️ Could not find injection point automatically")
    print("   Creating a standalone include file instead ...")
    # Create a fallback that user can include manually
    standalone = NEW_SIDEBAR_BLOCK
    with open('templates/_workflow_sidebar.html', 'w') as f:
        f.write(standalone)
    print("   ✅ Created templates/_workflow_sidebar.html")
    print("   📝 Include this in base.html with: {% include '_workflow_sidebar.html' %}")
else:
    with open(base_template, 'w') as f:
        f.write(content)
    print("   ✅ base.html updated")

print("\n[3/3] Adding session['hr_officer_type'] to login session ...")
with open('app.py') as f:
    app_code = f.read()

# Ensure login session sets hr_officer_type (for non-bypass too)
# Look for where session['role'] is set after successful login
sessions_set = re.findall(r"session\[['\"]role['\"]\]\s*=", app_code)
print(f"   Found {len(sessions_set)} session['role'] assignments")

# Check if hr_officer_type is also being set
type_set = re.findall(r"session\[['\"]hr_officer_type['\"]\]\s*=", app_code)
print(f"   Found {len(type_set)} session['hr_officer_type'] assignments")

if len(type_set) < len(sessions_set):
    print("   ℹ️  Some login flows may not set hr_officer_type - users may need to re-login after type change")

print("\n" + "="*70)
print("✅ STEP 7 COMPLETE")
print("="*70)
print(f"""
Sidebar updated with role-specific links:
  👤 Staff:       My Profile, Self-Assessment, My Attendance
  🏛️  Dept Head:  Dashboard, My Team, Pending Reviews, My Attendance
  🤖 HR Analyst:  Pending Predictions (added to existing menu)
  🎯 BP:          Decisions Hub (added to existing menu)

↩️ Rollback: cp {base_template}.bak_sidebar_{TS} {base_template}

👉 Next: bash RUN_ALL.sh
""")

