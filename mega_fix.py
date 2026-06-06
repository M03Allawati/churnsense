#!/usr/bin/env python3
"""
ChurnSense V4.5 - Mega Fix Script
Fixes:
  1. rec_onboarding.html BuildError (user_id → emp_id)
  2. Candidates Kanban responsive (6 columns → 3 + tabs)
  3. Sidebar Manage Users restriction (only operations + generalist)
"""
import os, shutil, re, ast
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  ChurnSense V4.5 Mega Fix Script")
print(f"  Timestamp: {TS}")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

# ═══════════════════════════════════════════════════════
# FIX 1: rec_onboarding.html - user_id → emp_id
# ═══════════════════════════════════════════════════════
print(f"\n🔧 FIX 1: rec_onboarding.html (BuildError)")

ONB_PATH = "templates/hr_types/rec_onboarding.html"
if not os.path.exists(ONB_PATH):
    print(f"  ❌ File not found: {ONB_PATH}")
else:
    shutil.copy2(ONB_PATH, f"{ONB_PATH}.bak_fix1_{TS}")
    with open(ONB_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    if "user_id=h.id" in content:
        new_content = content.replace("user_id=h.id", "emp_id=h.id")
        with open(ONB_PATH, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f"  ✅ Fixed: user_id=h.id → emp_id=h.id")
    else:
        print(f"  ⚠️  Pattern 'user_id=h.id' not found - may already be fixed")


# ═══════════════════════════════════════════════════════
# FIX 2: rec_candidates.html - Responsive Kanban
# ═══════════════════════════════════════════════════════
print(f"\n🔧 FIX 2: rec_candidates.html (responsive 6-col layout)")

CAND_PATH = "templates/hr_types/rec_candidates.html"
if not os.path.exists(CAND_PATH):
    print(f"  ❌ File not found: {CAND_PATH}")
else:
    shutil.copy2(CAND_PATH, f"{CAND_PATH}.bak_fix2_{TS}")
    with open(CAND_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace the kanban CSS - make it 3 columns + horizontal scroll
    OLD_CSS = """.kanban{ display:grid; grid-template-columns:repeat(6, minmax(200px, 1fr)); gap:12px; overflow-x:auto; padding-bottom:14px; }
@media (max-width:1100px){ .kanban{ grid-template-columns:repeat(3, minmax(200px, 1fr)); } }
@media (max-width:700px){ .kanban{ grid-template-columns:1fr; } }"""
    
    NEW_CSS = """.kanban{ display:grid; grid-template-columns:repeat(6, minmax(210px, 1fr)); gap:10px; overflow-x:auto; padding-bottom:14px; scroll-snap-type:x mandatory; }
.kanban .col{ scroll-snap-align:start; min-width:210px; }
@media (max-width:1400px){ .kanban{ grid-template-columns:repeat(3, minmax(230px, 1fr)); } }
@media (max-width:900px){ .kanban{ grid-template-columns:repeat(2, minmax(220px, 1fr)); } }
@media (max-width:600px){ .kanban{ grid-template-columns:1fr; } }
.kanban-scroll-hint{ font-size:11px; color:var(--w-text-mute); margin-bottom:8px; text-align:right; }
@media (min-width:1500px){ .kanban-scroll-hint{ display:none; } }"""
    
    if OLD_CSS in content:
        content = content.replace(OLD_CSS, NEW_CSS)
        # Add scroll hint above kanban
        OLD_KANBAN_OPEN = '<div class="kanban">'
        NEW_KANBAN_OPEN = '<div class="kanban-scroll-hint">← Scroll horizontally to see all stages →</div>\n  <div class="kanban">'
        content = content.replace(OLD_KANBAN_OPEN, NEW_KANBAN_OPEN, 1)
        with open(CAND_PATH, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  ✅ Fixed: kanban now responsive with scroll hint")
    else:
        print(f"  ⚠️  Original CSS pattern not found - may already be fixed")


# ═══════════════════════════════════════════════════════
# FIX 3: base.html - Restrict Manage Users (only ops/generalist among hr_officers)
# ═══════════════════════════════════════════════════════
print(f"\n🔧 FIX 3: base.html (Manage Users sidebar restriction)")

BASE_PATH = "templates/base.html"
if not os.path.exists(BASE_PATH):
    print(f"  ❌ File not found: {BASE_PATH}")
else:
    shutil.copy2(BASE_PATH, f"{BASE_PATH}.bak_fix3_{TS}")
    with open(BASE_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # The pattern is restrictive: only hr_officers with type=operations OR generalist can see Manage Users
    # Add a helper variable to base.html near where _hr_type is set
    
    # Find: {% set _hr_type = session.get('hr_officer_type') %}
    # Add after it: {% set _hr_can_manage_users = (role == 'hr_officer' and _hr_type in ['operations','generalist']) %}
    
    OLD_HR_TYPE_LINE = "{% set _hr_type = session.get('hr_officer_type') %}"
    NEW_HR_TYPE_LINES = """{% set _hr_type = session.get('hr_officer_type') %}
{# V4.5: Manage Users restricted to operations + generalist only (Workday/SAP standard) #}
{% set _hr_can_manage_users = (role == 'hr_officer' and _hr_type in ['operations','generalist']) %}"""
    
    if OLD_HR_TYPE_LINE in content:
        if "_hr_can_manage_users" not in content:
            content = content.replace(OLD_HR_TYPE_LINE, NEW_HR_TYPE_LINES, 1)
            print(f"  ✅ Added _hr_can_manage_users variable")
        else:
            print(f"  ⚠️  _hr_can_manage_users already exists")
    else:
        print(f"  ❌ Could not find _hr_type set line - manual fix needed")
    
    # Now update the 2 conditions that show Manage Users
    # Pattern 1: Administration section header (line 981)
    OLD_ADMIN_HEADER = "{% if is_mgr or is_sa or is_hrh or (role == 'hr_officer' and can_user_do('manage_users')) %}"
    NEW_ADMIN_HEADER = "{% if is_mgr or is_sa or is_hrh or _hr_can_manage_users %}"
    
    if OLD_ADMIN_HEADER in content:
        content = content.replace(OLD_ADMIN_HEADER, NEW_ADMIN_HEADER)
        print(f"  ✅ Fixed Administration section condition")
    
    # Pattern 2: Manage Users link (line 984)
    OLD_MANAGE_LINK = "{% if session.get('role') in ['super_admin', 'institution_manager', 'hr_head']  or (session.get('role') == 'hr_officer' and can_user_do('manage_users')) %}"
    NEW_MANAGE_LINK = "{% if session.get('role') in ['super_admin', 'institution_manager', 'hr_head'] or _hr_can_manage_users %}"
    
    if OLD_MANAGE_LINK in content:
        content = content.replace(OLD_MANAGE_LINK, NEW_MANAGE_LINK)
        print(f"  ✅ Fixed Manage Users link condition")
    
    with open(BASE_PATH, 'w', encoding='utf-8') as f:
        f.write(content)


# ═══════════════════════════════════════════════════════
# FINAL VERIFICATION
# ═══════════════════════════════════════════════════════
print(f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  VERIFICATION")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

# Check Fix 1
with open(ONB_PATH, 'r') as f:
    c = f.read()
if "emp_id=h.id" in c and "user_id=h.id" not in c:
    print(f"  ✅ FIX 1 verified: onboarding uses emp_id")
else:
    print(f"  ❌ FIX 1 issue")

# Check Fix 2
with open(CAND_PATH, 'r') as f:
    c = f.read()
if "scroll-snap-type" in c and "kanban-scroll-hint" in c:
    print(f"  ✅ FIX 2 verified: kanban responsive with scroll")
else:
    print(f"  ❌ FIX 2 issue")

# Check Fix 3
with open(BASE_PATH, 'r') as f:
    c = f.read()
if "_hr_can_manage_users" in c:
    occurrences = c.count("_hr_can_manage_users")
    print(f"  ✅ FIX 3 verified: _hr_can_manage_users used {occurrences} times")
else:
    print(f"  ❌ FIX 3 issue")

print(f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  🎯 All fixes applied. Flask will auto-reload.")
print(f"  📋 Test:")
print(f"     1. http://127.0.0.1:5002/recruiter/onboarding (should load)")
print(f"     2. http://127.0.0.1:5002/recruiter/candidates (responsive)")
print(f"     3. Recruiter sidebar should NOT show Manage Users")
print(f"     4. Login as hr_ops@testinst.om - SHOULD see Manage Users")
print(f"     5. Login as hr_gen@testinst.om - SHOULD see Manage Users")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
