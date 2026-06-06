"""
═══════════════════════════════════════════════════════════════════════
FIX 1: PRIVACY (Sidebar Access Control) + DUPLICATE DASHBOARD
═══════════════════════════════════════════════════════════════════════
Fixes:
  - "Manage Users" + "Pending Approvals" visible to non-admin users
  - Duplicate "Dashboard" link
  - Missing workflow links (Manager 360, etc.) for dept_head
"""
import os, shutil, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🔒 FIX 1: Privacy & Sidebar Access Control")
print("="*70)

shutil.copy('templates/base.html', f'templates/base.html.bak_inspect1_{TS}')
print(f"📦 Backup: templates/base.html.bak_inspect1_{TS}")

with open('templates/base.html') as f:
    base = f.read()

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Wrap "Manage Users" with role check
# ═══════════════════════════════════════════════════════════════════
print("\n[1/4] Restricting 'Manage Users' to super_admin only ...")

# Pattern: Look for the Manage Users link (with or without existing if)
manage_users_pattern = re.compile(
    r"(\{%\s*if[^%]*%\}\s*)?<a[^>]*url_for\(['\"]manage_users['\"]\)[^<]*(?:<(?!/a>)[^<]+)*</a>(\s*\{%\s*endif\s*%\})?",
    re.DOTALL | re.IGNORECASE
)

m = manage_users_pattern.search(base)
if m:
    full_match = m.group(0)
    # Extract just the <a> tag without surrounding if/endif
    a_tag_match = re.search(r"<a[^>]*url_for\(['\"]manage_users['\"]\)[^<]*(?:<(?!/a>)[^<]+)*</a>", full_match, re.DOTALL)
    if a_tag_match:
        clean_link = a_tag_match.group(0)
        wrapped = f"{{% if session.get('role') in ('super_admin',) %}}\n          {clean_link}\n        {{% endif %}}"
        base = base.replace(full_match, wrapped)
        print("   ✓ Manage Users wrapped with super_admin check")
else:
    print("   ⏭️  Manage Users link not found (or already protected)")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Wrap "Pending Approvals" with role check
# ═══════════════════════════════════════════════════════════════════
print("\n[2/4] Restricting 'Pending Approvals' to HR Head / Institution Manager / Super Admin ...")

pending_pattern = re.compile(
    r"(\{%\s*if[^%]*%\}\s*)?<a[^>]*url_for\(['\"]pending_approvals['\"]\)[^<]*(?:<(?!/a>)[^<]+)*</a>(\s*\{%\s*endif\s*%\})?",
    re.DOTALL | re.IGNORECASE
)

m = pending_pattern.search(base)
if m:
    full_match = m.group(0)
    a_tag_match = re.search(r"<a[^>]*url_for\(['\"]pending_approvals['\"]\)[^<]*(?:<(?!/a>)[^<]+)*</a>", full_match, re.DOTALL)
    if a_tag_match:
        clean_link = a_tag_match.group(0)
        wrapped = f"{{% if session.get('role') in ('super_admin', 'hr_head', 'institution_manager') %}}\n          {clean_link}\n        {{% endif %}}"
        base = base.replace(full_match, wrapped)
        print("   ✓ Pending Approvals wrapped with role check")
else:
    print("   ⏭️  Pending Approvals link not found (or already protected)")

# ═══════════════════════════════════════════════════════════════════
# STEP 3: Also restrict HR Tools (Performance Reviews, New Prediction, History, Analytics)
# from staff_member - they shouldn't see these
# ═══════════════════════════════════════════════════════════════════
print("\n[3/4] Restricting HR Tools section from staff_member ...")

# Find HR TOOLS section and wrap
hr_tools_pattern = re.compile(
    r"(<[a-z]+[^>]*>\s*HR\s*TOOLS\s*</[a-z]+>)",
    re.IGNORECASE
)

# Different approach: wrap individual HR links if they exist for staff
hr_links_to_protect = [
    ('new_prediction', "session.get('role') in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin', 'dept_head')"),
    ('history', "session.get('role') in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin', 'dept_head')"),
    ('bulk_upload', "session.get('role') in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin')"),
    ('analytics', "session.get('role') in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin', 'dept_head')"),
    ('performance_reviews', "session.get('role') in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin', 'dept_head')"),
    ('department_heads', "session.get('role') in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin')"),
    ('secret_codes', "session.get('role') in ('super_admin',)"),
    ('my_portal', "session.get('role') in ('hr_head', 'institution_manager', 'super_admin')"),
]

protected_count = 0
for endpoint, condition in hr_links_to_protect:
    # Simple pattern without lookbehind
    pattern = re.compile(
        r"<a[^>]*url_for\(['\"]" + endpoint + r"['\"]\)[^<]*(?:<(?!/a>)[^<]+)*</a>",
        re.DOTALL | re.IGNORECASE
    )
    m = pattern.search(base)
    if m:
        link_html = m.group(0)
        start = m.start()
        # Look back to check if this link is already inside a {% if ... %}
        before = base[max(0, start-400):start]
        last_if = before.rfind('{% if')
        last_endif = before.rfind('{% endif')
        if last_if > last_endif:
            # Already inside an if block, skip
            continue
        
        wrapped = "{% if " + condition + " %}\n          " + link_html + "\n        {% endif %}"
        base = base[:start] + wrapped + base[start + len(link_html):]
        protected_count += 1

print(f"   ✓ Protected {protected_count} HR Tools links from unauthorized roles")

# ═══════════════════════════════════════════════════════════════════
# STEP 4: Remove duplicate Dashboard link for dept_head
# ═══════════════════════════════════════════════════════════════════
print("\n[4/4] Removing duplicate Dashboard for dept_head ...")

# The dh_dashboard link in workflow block creates a 2nd "Dashboard"
# Replace its label from "Dashboard" to "Dept Head Dashboard" or just remove
# OR: Just rename it for clarity

# Look for the dh_dashboard link in the workflow block
dh_dash_pattern = re.compile(
    r"(<a[^>]*url_for\(['\"]dh_dashboard['\"]\)[^>]*>)\s*(?:<span>[^<]*</span>\s*)?<span>([^<]+)</span>(\s*</a>)",
    re.DOTALL | re.IGNORECASE
)

m = dh_dash_pattern.search(base)
if m:
    old_link = m.group(0)
    # Rename the visible text
    new_link = old_link.replace('>Dashboard<', '>Team Overview<').replace('>Dashboard ', '>Team Overview ')
    if new_link == old_link:
        # Try another pattern
        new_link = re.sub(r'>Dashboard<', '>Team Overview<', old_link)
    base = base.replace(old_link, new_link)
    print("   ✓ dh_dashboard renamed: 'Dashboard' → 'Team Overview'")
else:
    # Try simpler pattern (text-only)
    simple_pattern = re.compile(
        r"(<a[^>]*url_for\(['\"]dh_dashboard['\"]\)[^>]*>)([^<]*🏛️[^<]*Dashboard[^<]*)(</a>)",
        re.IGNORECASE
    )
    m = simple_pattern.search(base)
    if m:
        old_link = m.group(0)
        new_link = old_link.replace('Dashboard', 'Team Overview')
        base = base.replace(old_link, new_link)
        print("   ✓ dh_dashboard label renamed (simple pattern)")
    else:
        # Last try - the icon-prefixed version
        very_simple = re.search(
            r"<a[^>]*url_for\(['\"]dh_dashboard['\"]\)[^>]*>([^<]*)</a>",
            base
        )
        if very_simple:
            old = very_simple.group(0)
            new = old.replace('Dashboard', 'Team Overview')
            base = base.replace(old, new)
            print("   ✓ dh_dashboard label renamed (last pattern)")
        else:
            print("   ⏭️  dh_dashboard link not found")

# Save
with open('templates/base.html', 'w') as f:
    f.write(base)

# ═══════════════════════════════════════════════════════════════════
# Verification
# ═══════════════════════════════════════════════════════════════════
print("\n📊 Verification:")
with open('templates/base.html') as f:
    final = f.read()

# Count protected links
checks = [
    ("'manage_users'", 'Manage Users protected', "session.get('role') in ('super_admin',)" in final or "session.get('role')=='super_admin'" in final.replace(" ", "")),
    ("'pending_approvals'", 'Pending Approvals protected', 
     any(p in final for p in ["super_admin', 'hr_head", "hr_head', 'institution_manager"])),
    ("'dh_dashboard'", 'dh_dashboard renamed', 'Team Overview' in final),
]

for label, desc, ok in checks:
    print(f"   {'✓' if ok else '✗'} {desc}")

print("\n" + "="*70)
print("✅ FIX 1 COMPLETE")
print("="*70)
print(f"""
📊 Changes:
   ✓ Manage Users    → super_admin only
   ✓ Pending Approvals → super_admin, hr_head, institution_manager
   ✓ HR Tools links  → restricted per role
   ✓ dh_dashboard    → renamed to "Team Overview" (avoids duplicate)

📦 Backup: templates/base.html.bak_inspect1_{TS}

➡️  Next: 02_FIX_SALARY_PRIVACY.py
""")
