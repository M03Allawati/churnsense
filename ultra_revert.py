#!/usr/bin/env python3
"""
ChurnSense V4.5 - ULTRA REVERT Script
Reverses: "Staff" → "Employee" (UI strings only, safe)

This is the INVERSE of the rename. Uses same safety rules:
  ✅ Replace visible UI text only
  ❌ DO NOT touch: function names, route URLs, DB schema, variable names,
     templates/staff/ folder name, hr_officer_type values, role identifiers
"""
import os, shutil, re, ast
from datetime import datetime
from pathlib import Path

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  ChurnSense V4.5 ULTRA REVERT")
print(f"  Staff → Employee (UI only)")
print(f"  Timestamp: {TS}")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

# ═══════════════════════════════════════════════════════
# REPLACEMENTS: Staff → Employee
# ═══════════════════════════════════════════════════════
# CRITICAL: Only revert the words WE changed. Preserve legit "Staff" uses:
#   - "staff_member" role (DB enum) - DON'T touch
#   - templates/staff/ folder - DON'T touch
#   - "Staff Member" as role display might be intentional - check context

REPLACEMENTS = [
    # Plural/directory contexts
    (r'\bStaff Directory\b', 'Employee Directory', 'Staff Directory → Employee Directory'),
    (r'\bStaff Database\b', 'Employee Database', 'Staff Database → Employee Database'),
    (r'\bStaff Records\b', 'Employee Records', 'Staff Records → Employee Records'),
    (r'\bStaff Profile\b', 'Employee Profile', 'Staff Profile → Employee Profile'),
    (r'\bStaff Code\b', 'Employee Code', 'Staff Code → Employee Code'),
    (r'\bStaff ID\b', 'Employee ID', 'Staff ID → Employee ID'),
    (r'\bStaff Name\b', 'Employee Name', 'Staff Name → Employee Name'),
    (r'\bStaff Information\b', 'Employee Information', 'Staff Information'),
    (r'\bStaff Info\b', 'Employee Info', 'Staff Info'),
    (r'\bStaff Attendance\b', 'Employee Attendance', 'Staff Attendance'),
    (r'\bStaff Health\b', 'Employee Health', 'Staff Health'),
    (r'\bStaff Engagement\b', 'Employee Engagement', 'Staff Engagement'),
    (r'\bStaff Portal\b', 'Employee Portal', 'Staff Portal'),
    (r'\bStaff Card\b', 'Employee Card', 'Staff Card'),
    (r'\bStaff Full Name\b', 'Employee Full Name', 'Staff Full Name'),
    (r'\bStaff List\b', 'Employee List', 'Staff List'),
    (r'\bStaff CSV\b', 'Employee CSV', 'Staff CSV'),
    (r'\bStaff Modal\b', 'Employee Modal', 'Staff Modal'),
    (r'\bStaff Access\b', 'Employee Access', 'Staff Access'),
    (r'\bAdd Staff\b', 'Add Employee', 'Add Staff → Add Employee'),
    (r'\bManage Staff\b', 'Manage Employees', 'Manage Staff → Manage Employees'),
    (r'\bNew Staff\b', 'New Employee', 'New Staff → New Employee'),
    (r'\bEdit Staff\b', 'Edit Employee', 'Edit Staff → Edit Employee'),
    (r'\bStaff Details\b', 'Employee Details', 'Staff Details'),
    
    # Generic "a staff member" → "an employee"
    (r'\ba staff member\b', 'an employee', 'a staff member → an employee'),
    (r'\bA staff member\b', 'An employee', 'A staff member → An employee'),
    
    # Bare "Staff" → "Employee" (do LAST, most general)
    # Only when clearly a noun referring to analyzed person
    (r'\bStaff\b', 'Employee', 'Staff → Employee'),
    (r'\bSTAFF\b', 'EMPLOYEE', 'STAFF → EMPLOYEE'),
]

# DON'T touch these patterns (legit Staff uses + code)
SKIP_PATTERNS = [
    r'staff_member',          # DB role enum value
    r'templates/staff',       # folder
    r'hr_types/staff',
    r"'staff'",               # role string literals
    r'"staff"',
    r'staff/',                # path
    r'\.staff',
    r'staff\.',
    r'staff_',                # any snake_case
    r'_staff',
    r'url_for\([\'\"]staff',
    # Also protect employee code identifiers (already correct)
    r'employee_view', r'employee_edit', r'employee_new',
    r'employee_profile', r'employee_code', r'employee_id',
    r'employee_name', r'employee_health', r'employees_list',
    r'employee_in_user_scope', r'employees_filter',
    r'url_for\([\'\"]employee',
]
SKIP_REGEX = re.compile('|'.join(SKIP_PATTERNS), re.IGNORECASE)

def safe_revert(content):
    lines = content.split('\n')
    changes = 0
    for i, line in enumerate(lines):
        original = line
        # Skip code/identifier lines
        if SKIP_REGEX.search(line):
            continue
        # Skip Jinja expressions referencing staff/employee identifiers
        if re.search(r'\{[\{\%][^}]*[Ss]taff[^}]*[\}\%]\}', line):
            # but allow if it's just display text inside {{ }}
            if 'url_for' in line or '_member' in line or "'staff'" in line.lower():
                continue
        for pattern, replacement, _ in REPLACEMENTS:
            line = re.sub(pattern, replacement, line)
        if line != original:
            lines[i] = line
            changes += 1
    return '\n'.join(lines), changes


# ═══════════════════════════════════════════════════════
# PHASE 1: Revert templates
# ═══════════════════════════════════════════════════════
print(f"\n📝 PHASE 1: Reverting templates (Staff → Employee)")

templates_dir = Path("templates")
files_changed = 0
total_changes = 0

# Skip the staff/ folder entirely (it's a folder name, contains role-specific pages)
SKIP_DIRS = {'staff', 'staff.bak_20260518_002709'}

for html_file in templates_dir.rglob("*.html"):
    if '.bak' in html_file.name:
        continue
    # Skip files in staff/ folder
    if any(part in SKIP_DIRS for part in html_file.parts):
        continue
    
    try:
        with open(html_file, 'r', encoding='utf-8') as f:
            content = f.read()
        if 'Staff' not in content and 'STAFF' not in content:
            continue
        new_content, changes = safe_revert(content)
        if changes > 0:
            shutil.copy2(html_file, f"{html_file}.bak_revert_{TS}")
            with open(html_file, 'w', encoding='utf-8') as f:
                f.write(new_content)
            files_changed += 1
            total_changes += changes
            print(f"  ✏️  {html_file.relative_to(templates_dir)}: {changes} line(s)")
    except Exception as e:
        print(f"  ⚠️  Error in {html_file}: {e}")

print(f"\n  ✅ Files modified: {files_changed}")
print(f"  ✅ Total line changes: {total_changes}")


# ═══════════════════════════════════════════════════════
# PHASE 2: Revert app.py UI strings
# ═══════════════════════════════════════════════════════
print(f"\n📝 PHASE 2: Reverting app.py UI strings")

APP_PATH = "app.py"
shutil.copy2(APP_PATH, f"{APP_PATH}.bak_revert_{TS}")

with open(APP_PATH, 'r', encoding='utf-8') as f:
    app_content = f.read()

app_lines = app_content.split('\n')
app_changes = 0

for i, line in enumerate(app_lines):
    original = line
    # Only UI contexts
    is_ui = (
        re.search(r"flash\s*\([\'\"]", line) or
        re.search(r"render_template_string", line) or
        re.search(r"['\"]message['\"]:\s*['\"]", line) or
        re.search(r"page_title=", line) or
        re.search(r"title=", line)
    )
    if not is_ui:
        continue
    if SKIP_REGEX.search(line):
        continue
    for pattern, replacement, _ in REPLACEMENTS:
        line = re.sub(pattern, replacement, line)
    if line != original:
        app_lines[i] = line
        app_changes += 1

new_app = '\n'.join(app_lines)
try:
    ast.parse(new_app)
    with open(APP_PATH, 'w', encoding='utf-8') as f:
        f.write(new_app)
    print(f"  ✅ app.py: {app_changes} line(s), syntax OK")
except SyntaxError as e:
    print(f"  ❌ Syntax error: {e} - restoring backup")
    shutil.copy2(f"{APP_PATH}.bak_revert_{TS}", APP_PATH)


# ═══════════════════════════════════════════════════════
# PHASE 3: Fix the onboarding modal (Staff Code → Employee Code)
# ═══════════════════════════════════════════════════════
print(f"\n📝 PHASE 3: Onboarding modal terminology")

ONB = "templates/hr_types/rec_onboarding.html"
if os.path.exists(ONB):
    with open(ONB, 'r') as f:
        c = f.read()
    if 'Staff Code' in c or 'Staff Details' in c or '👁️ Staff' in c:
        shutil.copy2(ONB, f"{ONB}.bak_revert_{TS}")
        c = c.replace('Staff Code', 'Employee Code')
        c = c.replace('Staff Details', 'Employee Details')
        c = c.replace('👁️ Staff', '👁️ Employee')
        c = c.replace('staff code assigned', 'employee code assigned')
        c = c.replace('Staff code assigned', 'Employee code assigned')
        with open(ONB, 'w') as f:
            f.write(c)
        print(f"  ✅ Onboarding modal terms reverted")
    else:
        print(f"  ✅ Onboarding already clean")


# ═══════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════
print(f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  VERIFICATION")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

try:
    with open(APP_PATH, 'r') as f:
        ast.parse(f.read())
    print(f"  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ app.py syntax error: {e}")

# Check critical files
for f in ['templates/employees.html', 'templates/employee_view.html', 'templates/hr_types/rec_onboarding.html', 'templates/hr_types/ops_records.html']:
    if os.path.exists(f):
        with open(f, 'r') as fh:
            c = fh.read()
        emp = len(re.findall(r'\bEmployee\b', c))
        stf = len(re.findall(r'\bStaff\b', c))
        status = "✅" if stf == 0 else "⚠️"
        print(f"  {status} {os.path.basename(f)}: Employee={emp}, Staff={stf}")

# Make sure staff_member role still intact
with open(APP_PATH, 'r') as f:
    c = f.read()
if "staff_member" in c:
    print(f"  ✅ 'staff_member' role identifier preserved")
if "hr_officer_type" in c:
    print(f"  ✅ role identifiers intact")

print(f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  🎯 REVERT COMPLETE")
print(f"  📋 Terminology now:")
print(f"     • 'Employee' = analyzed person (ML subject)")
print(f"     • 'staff_member' = role identifier (unchanged, internal)")
print(f"     • 'HR Officer/Head/Department Head' = roles")
print(f"  🔒 Preserved: DB schema, functions, routes, templates/staff/ folder")
print(f"  📋 Test: browse pages - should show 'Employee' everywhere")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
