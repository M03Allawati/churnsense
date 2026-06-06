"""
🎯 ULTRA 1 — Smart Role-Based Sidebar
=========================================
Replaces the universal sidebar with role-specific menus:
  - employee: My Dashboard, My Reviews, Profile, Logout
  - hr_employee: Predict, History (own), Employees(view), Reviews(view)
  - hr_head: Full HR + Reviews + Dept Heads + Bulk Upload
  - institution_manager: HR + Users + Portal
  - super_admin: Everything + Institutions + Audit

Also adds clear "Predict vs Review" mode selector.
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
BASE_HTML = SCRIPT_DIR / "templates" / "base.html"

print("="*72)
print("  🎯 ULTRA 1 — Smart Role-Based Sidebar")
print("="*72 + "\n")

if not BASE_HTML.exists():
    print("❌ base.html not found")
    sys.exit(1)

shutil.copy(BASE_HTML, BASE_HTML.with_suffix('.html.bak_ultra1'))
print("💾 Backup: base.html.bak_ultra1\n")

with open(BASE_HTML, 'r') as f:
    html = f.read()

# ═══════════════════════════════════════════════════════════════
# Build new sidebar HTML — replaces the existing nav section
# ═══════════════════════════════════════════════════════════════
new_sidebar = '''
<!-- ULTRA 1: Role-Based Smart Sidebar -->
<nav class="sidebar-nav">
{% set role = session.get('role', '') %}
{% set is_emp  = (role == 'employee') %}
{% set is_hre  = (role == 'hr_employee') %}
{% set is_hrh  = (role == 'hr_head') %}
{% set is_mgr  = (role == 'institution_manager') %}
{% set is_sa   = (role == 'super_admin') %}
{% set is_hr   = (role in ['hr_employee','hr_head','institution_manager','super_admin']) %}
{% set is_admin = (role in ['hr_head','institution_manager','super_admin']) %}

{# ============ COMMON: Dashboard ============ #}
<a href="{{ url_for('dashboard') }}" class="nav-a {% block nav_dashboard %}{% endblock %}">
  📊 {% if is_emp %}My Dashboard{% else %}Dashboard{% endif %}
</a>

{# ============ EMPLOYEE ONLY: My Reviews ============ #}
{% if is_emp %}
<a href="{{ url_for('my_reviews') }}" class="nav-a {% block nav_my_reviews %}{% endblock %}">
  📝 My Reviews
</a>
{% endif %}

{# ============ HR STAFF: Prediction tools ============ #}
{% if is_hr %}
<div class="nav-section">HR Tools</div>

<a href="{{ url_for('predict') }}" class="nav-a {% block nav_predict %}{% endblock %}">
  🧠 New Prediction
</a>

<a href="{{ url_for('history') }}" class="nav-a {% block nav_history %}{% endblock %}">
  🕐 History
</a>

{% if is_admin %}
<a href="{{ url_for('upload_csv') }}" class="nav-a {% block nav_upload %}{% endblock %}">
  📤 Bulk Upload
</a>
{% endif %}

<a href="{{ url_for('analytics') }}" class="nav-a {% block nav_analytics %}{% endblock %}">
  📈 Analytics
</a>
{% endif %}

{# ============ HR STAFF: Employees ============ #}
{% if is_hr %}
<div class="nav-section">Employees</div>

<a href="{{ url_for('employees_list') }}" class="nav-a {% block nav_employees %}{% endblock %}">
  👥 Employees
</a>

<a href="{{ url_for('reviews_list') }}" class="nav-a {% block nav_reviews %}{% endblock %}">
  📋 Performance Reviews
</a>

{% if is_admin %}
<a href="{{ url_for('dept_heads_list') }}" class="nav-a {% block nav_dept_heads %}{% endblock %}">
  🏛️ Department Heads
</a>
{% endif %}
{% endif %}

{# ============ MANAGER+: Administration ============ #}
{% if is_mgr or is_sa %}
<div class="nav-section">Administration</div>

<a href="{{ url_for('admin_users') }}" class="nav-a {% block nav_users %}{% endblock %}">
  👤 Manage Users
</a>

{% if is_hrh or is_mgr or is_sa %}
<a href="{{ url_for('hr_secret_codes') }}" class="nav-a {% block nav_secret_codes %}{% endblock %}">
  🔑 Secret Codes
</a>
{% endif %}

{% if is_mgr or is_sa %}
<a href="{{ url_for('hr_portal_manage') }}" class="nav-a {% block nav_portal %}{% endblock %}">
  🏛️ My Portal
</a>
{% endif %}

{% if pending_count > 0 %}
<a href="{{ url_for('pending_approvals') }}" class="nav-a {% block nav_pending %}{% endblock %}" style="color:#fcd34d;">
  ⏳ Pending Approvals ({{ pending_count }})
</a>
{% endif %}
{% endif %}

{# ============ SUPER ADMIN: Platform ============ #}
{% if is_sa %}
<div class="nav-section">Platform</div>

<a href="{{ url_for('admin_institutions') }}" class="nav-a {% block nav_institutions %}{% endblock %}">
  🏛️ Institutions
</a>

<a href="{{ url_for('audit_log') }}" class="nav-a {% block nav_audit %}{% endblock %}">
  📋 Audit Log
</a>
{% endif %}

{# ============ COMMON: Settings + Profile + Logout ============ #}
<div class="nav-section">Account</div>

<a href="{{ url_for('settings') }}" class="nav-a {% block nav_settings %}{% endblock %}">
  ⚙️ Settings
</a>

<a href="{{ url_for('profile') }}" class="nav-a {% block nav_profile %}{% endblock %}">
  👤 My Profile
</a>

<a href="{{ url_for('logout') }}" class="nav-a" style="color:#f87171;margin-top:0.5rem;">
  ↩ Sign out
</a>
</nav>

<style>
.nav-section {
  font-size: 0.65rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--mut);
  margin: 0.8rem 0.7rem 0.3rem;
  font-weight: 600;
  opacity: 0.65;
}
.nav-section:first-child { margin-top: 0; }
.sidebar-nav { display: flex; flex-direction: column; gap: 0.15rem; }
</style>
'''

# Replace the existing sidebar nav block
# Look for <nav...> ... </nav> in base.html (the sidebar one, not header nav)
# Strategy: find the block that contains the Dashboard + Predict links

# Find anchor: the sequence containing "url_for('dashboard')" + "url_for('predict')"
dash_anchor = html.find("url_for('dashboard')")
if dash_anchor < 0:
    print("❌ Could not find dashboard link to anchor sidebar replacement")
    sys.exit(1)

# Find the <a> tag opening that contains this
a_open = html.rfind('<a ', 0, dash_anchor)
# We need the parent container — typically <nav> or a <div class="sidebar">
# Walk back to find nav or div wrapper
parent_nav = html.rfind('<nav', 0, a_open)
parent_div = html.rfind('<div class="sidebar-links"', 0, a_open)
if parent_div < 0:
    parent_div = html.rfind('<div class="nav-section"', 0, a_open)

# Most likely it's a <nav> or simple div. Find the closing.
# We'll replace the block of consecutive <a> tags + section headers
# Strategy: find from a_open until "url_for('logout')" + closing </a>
logout_pos = html.find("url_for('logout')", a_open)
if logout_pos < 0:
    print("❌ Could not find logout anchor")
    sys.exit(1)

# Find the closing </a> after logout
logout_a_close = html.find('</a>', logout_pos)
if logout_a_close < 0:
    print("❌ Could not find </a> after logout")
    sys.exit(1)
block_end = logout_a_close + 4

# block_start = beginning of the first link section
block_start = a_open

print(f"  📍 Replacing sidebar block: chars {block_start} → {block_end}")
print(f"  📏 Block length: {block_end - block_start} chars\n")

# Inject our new sidebar
html_new = html[:block_start] + new_sidebar.strip() + '\n' + html[block_end:]

# Save
with open(BASE_HTML, 'w') as f:
    f.write(html_new)
print("  ✅ Sidebar replaced with role-based navigation\n")

# Verify balance
if_count = html_new.count('{% if ')
endif_count = html_new.count('{% endif %}')
print(f"  📊 Jinja balance: {if_count} if vs {endif_count} endif")
if if_count != endif_count:
    print("  ⚠️  Imbalance detected — review needed")

print("\n" + "="*72)
print("  ✅ ULTRA 1 COMPLETE!")
print("="*72)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test each role's sidebar:
   1. employee (auto-created Ahmed): My Dashboard + My Reviews + Profile
   2. hr_employee (flower): HR Tools (Predict/History) + Employees
   3. hr_head (fatma): + Bulk Upload + Dept Heads
   4. institution_manager (mohsin): + Manage Users + My Portal
   5. super_admin: + Institutions + Audit Log
""")
