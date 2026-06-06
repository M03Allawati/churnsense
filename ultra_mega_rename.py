#!/usr/bin/env python3
"""
ChurnSense V4.5 - ULTRA MEGA Script
PHASE 1: Rename "Employee" → "Staff" (UI strings only, safe)
PHASE 2: Onboarding fixes (modal, restrict, department display)

SAFE RULES:
  ✅ Replace in HTML templates: visible text only
  ✅ Replace in app.py: flash messages, render_template_string, comments
  ❌ DO NOT touch: function names, route URLs, DB tables/columns, variable names
"""
import os, shutil, re, ast
from datetime import datetime
from pathlib import Path

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  ChurnSense V4.5 ULTRA MEGA SCRIPT")
print(f"  Phase 1: Employee → Staff (UI only)")
print(f"  Phase 2: Onboarding fixes")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

# ═══════════════════════════════════════════════════════
# PHASE 1: HTML TEMPLATE RENAMES
# ═══════════════════════════════════════════════════════
print(f"\n📝 PHASE 1: Renaming UI strings in templates")

# Patterns to replace (order matters - longest first)
# Format: (pattern, replacement, description)
TEMPLATE_REPLACEMENTS = [
    # Plural variations (do these FIRST)
    (r'\bEmployees\b', 'Staff', 'Employees → Staff'),
    (r'\bEMPLOYEES\b', 'STAFF', 'EMPLOYEES → STAFF'),
    (r'\bemployees\b(?!_)', 'staff', 'employees → staff'),  # avoid employees_table etc
    
    # Singular variations
    (r'\bEmployee\b', 'Staff', 'Employee → Staff'),
    (r'\bEMPLOYEE\b', 'STAFF', 'EMPLOYEE → STAFF'),
    
    # Common phrases
    (r'an employee', 'a staff member', 'an employee → a staff member'),
    (r'An employee', 'A staff member', 'An employee → A staff member'),
]

# DON'T replace these patterns (Jinja/code contexts that would break)
SKIP_PATTERNS = [
    r'employees_filter_clause',
    r'employees_list',
    r'employee_view',
    r'employee_edit',
    r'employee_new',
    r'employee_profile',
    r'employee_code',
    r'employee_id',
    r'employee_name',
    r'employee_profile_id',
    r'employee_health',
    r'employee_in_user_scope',
    r'url_for\([\'\"]employee',
    r'url_for\([\'\"]employees',
    r'\.employee_',
    r'employee_\w+',  # any employee_ snake_case identifier
]

SKIP_REGEX = re.compile('|'.join(SKIP_PATTERNS))

def safe_replace_in_html(content):
    """Replace UI strings while protecting code/Jinja expressions"""
    # Strategy: process line by line, skip lines with code patterns
    lines = content.split('\n')
    changes = 0
    
    for i, line in enumerate(lines):
        original = line
        
        # Skip if line has dangerous patterns
        if SKIP_REGEX.search(line):
            # Still allow replacing in pure text parts (between {{ }} and outside Jinja)
            # For safety, skip whole line if it contains identifiers
            continue
        
        # Skip Jinja expression lines (between {% %} or in {{ }})
        if re.search(r'\{\%[^%]*employee[^%]*\%\}', line):
            continue
        if re.search(r'\{\{[^}]*employee[^}]*\}\}', line):
            continue
        
        # Skip url_for() calls
        if 'url_for(' in line and 'employee' in line:
            continue
        
        # Apply replacements
        for pattern, replacement, _ in TEMPLATE_REPLACEMENTS:
            line = re.sub(pattern, replacement, line)
        
        if line != original:
            lines[i] = line
            changes += 1
    
    return '\n'.join(lines), changes


# Walk templates directory
templates_dir = Path("templates")
files_changed = 0
total_changes = 0
files_processed = 0

# Skip backup files and certain critical files
SKIP_FILES = {
    'base.html',  # Has too much Jinja - manual review needed
}

for html_file in templates_dir.rglob("*.html"):
    if '.bak' in html_file.name:
        continue
    if html_file.name in SKIP_FILES:
        continue
    
    files_processed += 1
    
    try:
        with open(html_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        if 'employee' not in content.lower():
            continue
        
        new_content, changes = safe_replace_in_html(content)
        
        if changes > 0:
            # Backup
            bak = f"{html_file}.bak_emprename_{TS}"
            shutil.copy2(html_file, bak)
            
            with open(html_file, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            files_changed += 1
            total_changes += changes
            print(f"  ✏️  {html_file.relative_to(templates_dir)}: {changes} line(s)")
    except Exception as e:
        print(f"  ⚠️  Error in {html_file}: {e}")

print(f"\n  ✅ Templates processed: {files_processed}")
print(f"  ✅ Files modified: {files_changed}")
print(f"  ✅ Total line changes: {total_changes}")


# ═══════════════════════════════════════════════════════
# PHASE 1B: app.py UI strings (flash messages, render_template_string)
# ═══════════════════════════════════════════════════════
print(f"\n📝 PHASE 1B: Renaming UI strings in app.py (flash/render_template_string only)")

APP_PATH = "app.py"
shutil.copy2(APP_PATH, f"{APP_PATH}.bak_emprename_{TS}")

with open(APP_PATH, 'r', encoding='utf-8') as f:
    app_content = f.read()

# Only replace inside flash() calls and render_template_string strings
# Pattern: flash("...Employee...", ...) or flash('...Employee...')
app_changes = 0
app_lines = app_content.split('\n')

for i, line in enumerate(app_lines):
    original = line
    
    # Only process lines with flash() or render_template_string or jsonify(... 'message':)
    is_ui_line = (
        re.search(r"flash\s*\([\'\"]", line) or
        re.search(r"render_template_string", line) or
        re.search(r"['\"]message['\"]:\s*['\"]", line) or
        # Page titles in render_template
        re.search(r"page_title=", line) or
        re.search(r"title=", line)
    )
    
    if not is_ui_line:
        continue
    
    # Skip if line has code identifiers
    if SKIP_REGEX.search(line):
        continue
    
    for pattern, replacement, _ in TEMPLATE_REPLACEMENTS:
        line = re.sub(pattern, replacement, line)
    
    if line != original:
        app_lines[i] = line
        app_changes += 1

new_app_content = '\n'.join(app_lines)

# Validate Python syntax before saving
try:
    ast.parse(new_app_content)
    with open(APP_PATH, 'w', encoding='utf-8') as f:
        f.write(new_app_content)
    print(f"  ✅ app.py: {app_changes} line(s) changed, syntax OK")
except SyntaxError as e:
    print(f"  ❌ Syntax error after replacement: {e}")
    print(f"     app.py NOT modified - restoring backup")
    shutil.copy2(f"{APP_PATH}.bak_emprename_{TS}", APP_PATH)


# ═══════════════════════════════════════════════════════
# PHASE 2: ONBOARDING FIXES
# ═══════════════════════════════════════════════════════
print(f"\n🔧 PHASE 2: Onboarding fixes")

# 2A: Replace View Profile button with Modal in rec_onboarding.html
ONB_PATH = "templates/hr_types/rec_onboarding.html"
shutil.copy2(ONB_PATH, f"{ONB_PATH}.bak_onbfix_{TS}")

with open(ONB_PATH, 'r', encoding='utf-8') as f:
    onb_content = f.read()

# Replace the old button block
OLD_BUTTONS = '''<div style="display:flex; gap:6px; margin-top:12px;">
        <button class="btn-sm btn-sm-success" onclick="postAction('/api/onboarding/{{ h.id }}/welcome', null)">Mark Welcome</button>
        <a href="{{ url_for('employee_view', emp_id=h.id) }}" class="btn-sm btn-sm-info" style="text-decoration:none; display:inline-flex; align-items:center;">View Profile</a>
      </div>'''

NEW_BUTTONS = '''<div style="display:flex; gap:6px; margin-top:12px;">
        <button class="btn-sm btn-sm-success" onclick="postAction('/api/onboarding/{{ h.id }}/welcome', null)">Mark Welcome</button>
        <button class="btn-sm btn-sm-info" onclick='viewHireDetails({{ h.id }}, {{ {"name": h.full_name, "email": h.email, "code": h.employee_code or "—", "dept": h.department or "—", "role": (h.role or "")|replace("_"," ")|title, "hire_date": (h.hire_date.strftime("%b %d, %Y") if h.hire_date else "—")} | tojson }})'>View Details</button>
      </div>'''

if OLD_BUTTONS in onb_content:
    onb_content = onb_content.replace(OLD_BUTTONS, NEW_BUTTONS)
    print(f"  ✅ Replaced View Profile button with View Details modal")
else:
    # Try alternative without exact spacing
    if "url_for('employee_view'" in onb_content:
        # Simpler replacement
        onb_content = re.sub(
            r'<a href="\{\{ url_for\(\'employee_view\'.*?</a>',
            '''<button class="btn-sm btn-sm-info" onclick='viewHireDetails({{ h.id }}, {{ {"name": h.full_name, "email": h.email, "code": h.employee_code or "—", "dept": h.department or "—", "role": (h.role or "")|replace("_"," ")|title, "hire_date": (h.hire_date.strftime("%b %d, %Y") if h.hire_date else "—")} | tojson }})'>View Details</button>''',
            onb_content, count=1, flags=re.DOTALL
        )
        print(f"  ✅ Replaced View Profile via regex")
    else:
        print(f"  ⚠️  View Profile pattern not found - may already be fixed")

# Add modal HTML and JS at the end (before {% endblock %})
MODAL_INJECTION = '''
<!-- View Hire Details Modal -->
<div id="hireDetailsModal" class="modal-overlay" style="display:none;">
  <div class="modal-box">
    <div class="modal-head">
      <h2 id="hireDetailsTitle">👁️ Staff Details</h2>
      <button class="modal-close" onclick="closeModal('hireDetailsModal')">×</button>
    </div>
    <div class="modal-body" id="hireDetailsBody">
      <div style="padding:20px; text-align:center;">Loading…</div>
    </div>
  </div>
</div>

<style>
.modal-overlay{ position:fixed; inset:0; background:rgba(0,0,0,.7); backdrop-filter:blur(4px); align-items:center; justify-content:center; z-index:9999; }
.modal-overlay.show{ display:flex !important; }
.modal-box{ background:var(--w-panel); border:1px solid var(--w-border-hi); border-radius:16px; width:min(560px, 92vw); max-height:88vh; overflow-y:auto; }
.modal-head{ padding:18px 24px; border-bottom:1px solid var(--w-border); display:flex; justify-content:space-between; align-items:center; }
.modal-head h2{ margin:0; font-size:18px; color:var(--w-accent-2); }
.modal-close{ background:transparent; border:none; color:var(--w-text-dim); font-size:24px; cursor:pointer; }
.modal-body{ padding:22px 24px; }
.detail-row{ display:flex; justify-content:space-between; padding:10px 0; border-bottom:1px solid var(--w-border); font-size:13px; }
.detail-row:last-child{ border-bottom:none; }
.detail-label{ color:var(--w-text-dim); font-size:11px; text-transform:uppercase; letter-spacing:.06em; font-weight:600; }
.detail-value{ color:var(--w-text); font-weight:500; }
</style>

<script>
function closeModal(id){ document.getElementById(id).classList.remove('show'); }
document.querySelectorAll('.modal-overlay').forEach(function(m){
  m.addEventListener('click', function(e){ if(e.target===m) m.classList.remove('show'); });
});
function viewHireDetails(hireId, data){
  document.getElementById('hireDetailsTitle').innerHTML = '👁️ ' + (data.name || 'Staff');
  document.getElementById('hireDetailsBody').innerHTML =
    '<div class="detail-row"><span class="detail-label">Employee Code</span><span class="detail-value" style="font-family:monospace;">' + data.code + '</span></div>' +
    '<div class="detail-row"><span class="detail-label">Email</span><span class="detail-value">' + (data.email || '—') + '</span></div>' +
    '<div class="detail-row"><span class="detail-label">Department</span><span class="detail-value">' + data.dept + '</span></div>' +
    '<div class="detail-row"><span class="detail-label">Role</span><span class="detail-value">' + data.role + '</span></div>' +
    '<div class="detail-row"><span class="detail-label">Hire Date</span><span class="detail-value">' + data.hire_date + '</span></div>' +
    '<div class="detail-row"><span class="detail-label">Status</span><span class="detail-value" style="color:#86efac;">🟢 Active — In Onboarding</span></div>' +
    '<div style="margin-top:20px; padding-top:16px; border-top:1px solid var(--w-border);">' +
    '<div style="font-size:11px; color:var(--w-text-dim); text-transform:uppercase; letter-spacing:.06em; font-weight:600; margin-bottom:10px;">📋 Onboarding Progress (2/5)</div>' +
    '<div style="font-size:12px; color:#86efac; padding:4px 0;">✓ Welcome email sent</div>' +
    '<div style="font-size:12px; color:#86efac; padding:4px 0;">✓ Employee code assigned</div>' +
    '<div style="font-size:12px; color:var(--w-text-mute); padding:4px 0;">○ System access setup</div>' +
    '<div style="font-size:12px; color:var(--w-text-mute); padding:4px 0;">○ Department orientation</div>' +
    '<div style="font-size:12px; color:var(--w-text-mute); padding:4px 0;">○ 30-day check-in</div>' +
    '</div>';
  document.getElementById('hireDetailsModal').classList.add('show');
}
</script>
'''

# Inject before {% endblock %}
if 'viewHireDetails' not in onb_content:
    onb_content = onb_content.replace('{% endblock %}', MODAL_INJECTION + '\n{% endblock %}', 1)
    print(f"  ✅ Injected View Details modal + JS")
else:
    print(f"  ⚠️  Modal already exists")

with open(ONB_PATH, 'w', encoding='utf-8') as f:
    f.write(onb_content)


# 2B: Hide "Add Staff" button for HR types that shouldn't add staff
print(f"\n🔧 PHASE 2B: Hide Add Staff button from non-authorized HR types")

EMP_LIST = "templates/employees.html"
if os.path.exists(EMP_LIST):
    shutil.copy2(EMP_LIST, f"{EMP_LIST}.bak_addstaff_{TS}")
    
    with open(EMP_LIST, 'r', encoding='utf-8') as f:
        emp_content = f.read()
    
    # Find "Add Staff" button (could be "Add Employee" still or already renamed)
    # Wrap it in a conditional that allows only super_admin/manager/hr_head/operations/generalist
    patterns_to_wrap = [
        r'(<a[^>]*>[\s\n]*\+?\s*Add\s+Staff[\s\S]*?</a>)',
        r'(<button[^>]*>[\s\n]*\+?\s*Add\s+Staff[\s\S]*?</button>)',
        r'(<a[^>]*>[\s\n]*\+?\s*Add\s+Employee[\s\S]*?</a>)',
    ]
    
    for pat in patterns_to_wrap:
        m = re.search(pat, emp_content)
        if m:
            old_btn = m.group(1)
            # Check if already wrapped
            preceding = emp_content[max(0,m.start()-80):m.start()]
            if "_hr_can_manage_users" in preceding or "{% if " in preceding[-20:]:
                continue
            
            new_btn = f"""{{% if role in ['super_admin','institution_manager','hr_head','dept_head'] or (role == 'hr_officer' and session.get('hr_officer_type') in ['operations','generalist']) %}}
{old_btn}
{{% endif %}}"""
            emp_content = emp_content.replace(old_btn, new_btn, 1)
            print(f"  ✅ Wrapped Add Staff button with permission check")
            break
    else:
        print(f"  ⚠️  Add Staff button not found in employees.html")
    
    with open(EMP_LIST, 'w', encoding='utf-8') as f:
        f.write(emp_content)


# ═══════════════════════════════════════════════════════
# FINAL VERIFICATION
# ═══════════════════════════════════════════════════════
print(f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  VERIFICATION")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

# Verify app.py syntax
try:
    with open(APP_PATH, 'r') as f:
        ast.parse(f.read())
    print(f"  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ app.py syntax error: {e}")

# Verify onboarding has modal
with open(ONB_PATH, 'r') as f:
    c = f.read()
if "viewHireDetails" in c and "hireDetailsModal" in c:
    print(f"  ✅ Onboarding modal present")

# Count remaining Employee/employees in critical templates
critical = ['templates/employees.html', 'templates/hr_types/rec_onboarding.html', 'templates/employee_view.html']
for f in critical:
    if os.path.exists(f):
        with open(f, 'r') as fh:
            c = fh.read()
        emp_count = len(re.findall(r'\bEmployee\b', c))
        staff_count = len(re.findall(r'\bStaff\b', c))
        print(f"  📊 {f}: Employee={emp_count}, Staff={staff_count}")

print(f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  🎯 ULTRA MEGA SCRIPT DONE")
print(f"  📋 Test:")
print(f"     1. /recruiter/onboarding → click 'View Details' → modal opens")
print(f"     2. /employees → 'Add Staff' button hidden for Recruiter")
print(f"     3. Browse all pages - 'Employee' replaced with 'Staff'")
print(f"  🔒 Safety:")
print(f"     - DB schema untouched")
print(f"     - Function names untouched")
print(f"     - URL routes untouched (still work)")
print(f"     - All .bak backups saved with TS={TS}")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
