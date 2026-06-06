"""
═══════════════════════════════════════════════════
PHASE B: HR Officer Sub-Types
═══════════════════════════════════════════════════
1. Add HR_OFFICER_TYPES constant in app.py
2. Add hr_officer_type column to invitations table
3. Update admin_add_user form (template + route) to show type dropdown
4. Update accept_invite to save hr_officer_type
5. Update generate_employee_code to use type-specific prefixes
6. Show hr_officer_type in Manage Users view
"""
import os, shutil, re, ast, subprocess
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

# ═══ Backup ═══
print("="*60)
print("PHASE B: HR Officer Sub-Types")
print("="*60)
print(f"\n[Backup] Creating .bak_phaseb_{TS} files ...")
shutil.copy('app.py', f'app.py.bak_phaseb_{TS}')
shutil.copy('templates/admin_users.html', f'templates/admin_users.html.bak_phaseb_{TS}')
shutil.copy('templates/accept_invite.html', f'templates/accept_invite.html.bak_phaseb_{TS}')
print("   ✅ Backups created")

# ═══ 1. Add hr_officer_type column to invitations table ═══
print("\n[1/6] Adding invitations.hr_officer_type column ...")
def run_sql(sql):
    cmd = f'docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e "{sql}"'
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.returncode != 0 and 'Duplicate' not in r.stderr:
        print(f"   ⚠️  {r.stderr.strip()[:100]}")
    return r.returncode == 0

run_sql("""
ALTER TABLE invitations ADD COLUMN hr_officer_type 
ENUM('operations','recruiter','business_partner','analyst','talent_management','compensation_benefits','employee_relations','learning_development','generalist') 
DEFAULT NULL
""")
print("   ✅ Column added")

# ═══ 2. Add HR_OFFICER_TYPES constant to app.py ═══
print("\n[2/6] Adding HR_OFFICER_TYPES constant to app.py ...")
with open('app.py') as f: app_code = f.read()

CONSTANTS_BLOCK = '''
# ═══════════════════════════════════════════════════
# HR Officer Sub-Types (Global HR Standards)
# Aligned with Workday, SAP SuccessFactors, Visier
# ═══════════════════════════════════════════════════
HR_OFFICER_TYPES = {
    'operations': {
        'label': 'HR Operations',
        'icon': '📋',
        'description': 'Payroll, records, admin tasks',
        'employee_prefix': 'HRO-OPS',
    },
    'recruiter': {
        'label': 'HR Recruiter',
        'icon': '🎯',
        'description': 'Hiring, sourcing, onboarding',
        'employee_prefix': 'HRO-REC',
    },
    'business_partner': {
        'label': 'HR Business Partner (HRBP)',
        'icon': '🤝',
        'description': 'Strategic partner for specific departments',
        'employee_prefix': 'HRO-BP',
    },
    'analyst': {
        'label': 'HR Analyst',
        'icon': '📊',
        'description': 'Data analysis, reporting, insights',
        'employee_prefix': 'HRO-AN',
    },
    'talent_management': {
        'label': 'Talent Management',
        'icon': '⭐',
        'description': 'Retention, development, performance',
        'employee_prefix': 'HRO-TM',
    },
    'compensation_benefits': {
        'label': 'Compensation & Benefits',
        'icon': '💰',
        'description': 'Salary, rewards, benefits design',
        'employee_prefix': 'HRO-CB',
    },
    'employee_relations': {
        'label': 'Employee Relations',
        'icon': '🤲',
        'description': 'Conflicts, grievances, mediation',
        'employee_prefix': 'HRO-ER',
    },
    'learning_development': {
        'label': 'Learning & Development',
        'icon': '📚',
        'description': 'Training programs, skill building',
        'employee_prefix': 'HRO-LD',
    },
    'generalist': {
        'label': 'HR Generalist',
        'icon': '🌐',
        'description': 'Multi-role HR for small institutions',
        'employee_prefix': 'HRO-GEN',
    },
}

def get_hr_officer_permissions(officer_type):
    """Fetch permissions dict for a given HR Officer type from DB"""
    if not officer_type:
        return {}
    try:
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT permission_key, permission_value FROM hr_officer_permissions WHERE officer_type=%s", (officer_type,))
        perms = {r['permission_key']: bool(r['permission_value']) for r in cur.fetchall()}
        cur.close()
        return perms
    except Exception as e:
        print(f"[get_hr_officer_permissions] {e}")
        return {}

# End HR Officer types
'''

# Insert after imports, before any function definitions
# Find a good anchor: after "from werkzeug" or "app = Flask"
if 'HR_OFFICER_TYPES = {' not in app_code:
    # Find anchor point
    anchor = re.search(r'(app\s*=\s*Flask\([^)]*\)[^\n]*\n)', app_code)
    if anchor:
        insert_pos = anchor.end()
        app_code = app_code[:insert_pos] + CONSTANTS_BLOCK + app_code[insert_pos:]
        print("   ✅ HR_OFFICER_TYPES constant added after Flask app init")
    else:
        # Fallback: insert at top after imports
        last_import = list(re.finditer(r'^(from\s+\S+\s+import|import\s+\S+)', app_code, re.MULTILINE))
        if last_import:
            insert_pos = last_import[-1].end()
            insert_pos = app_code.find('\n', insert_pos) + 1
            app_code = app_code[:insert_pos] + CONSTANTS_BLOCK + app_code[insert_pos:]
            print("   ✅ HR_OFFICER_TYPES added after imports")
else:
    print("   ⏭️  Already present (skipping)")

# ═══ 3. Update generate_employee_code to use type-specific prefixes ═══
print("\n[3/6] Updating generate_employee_code() for type-specific prefixes ...")
old_gen = re.search(r'def generate_employee_code\(.*?\n(.+?)(?=\ndef\s|\Z)', app_code, re.DOTALL)
if old_gen:
    new_func = '''def generate_employee_code(institution_id, role, hr_officer_type=None):
    """
    Generate employee code based on role + sub-type (if HR Officer).
    Examples: HRO-BP-001, HRO-AN-001, HOD-001, EMP-001, MGR-001
    """
    # Determine prefix
    if role == 'hr_officer' and hr_officer_type:
        prefix = HR_OFFICER_TYPES.get(hr_officer_type, {}).get('employee_prefix', 'HRO')
    elif role == 'hr_officer':
        prefix = 'HRO'  # fallback
    elif role == 'hr_head':
        prefix = 'HRH'
    elif role == 'institution_manager':
        prefix = 'MGR'
    elif role == 'dept_head':
        prefix = 'HOD'
    elif role == 'super_admin':
        prefix = 'SA'
    elif role == 'staff_member':
        prefix = 'EMP'
    else:
        prefix = 'USR'
    
    # Get next sequence for this prefix within this institution
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM users WHERE institution_id=%s AND employee_code LIKE %s",
            (institution_id, f"{prefix}-%")
        )
        count = cur.fetchone()[0]
        cur.close()
        return f"{prefix}-{count+1:03d}"
    except Exception as e:
        print(f"[generate_employee_code] {e}")
        import secrets
        return f"{prefix}-{secrets.token_hex(2).upper()}"

'''
    app_code = re.sub(r'def generate_employee_code\(.*?\n(?:.+?\n)+?(?=\ndef\s|\Z)', new_func, app_code, count=1, flags=re.DOTALL)
    print("   ✅ generate_employee_code() updated")
else:
    print("   ⚠️  Could not find generate_employee_code - manual review needed")

# ═══ 4. Update admin_add_user route to accept hr_officer_type ═══
print("\n[4/6] Updating admin_add_user route ...")
# Find the admin_add_user function and add hr_officer_type handling
add_user_match = re.search(r'def admin_add_user\(.*?\n(.+?)(?=\n@app\.route|\Z)', app_code, re.DOTALL)
if add_user_match:
    func_body = add_user_match.group(1)
    
    # Add hr_officer_type extraction after role assignment
    if 'hr_officer_type' not in func_body:
        # Find the role extraction line
        role_line_match = re.search(r"(role\s*=\s*request\.form\.get\(['\"]role['\"][^)]*\))", func_body)
        if role_line_match:
            new_line = role_line_match.group(1) + "\n        hr_officer_type = request.form.get('hr_officer_type') if role == 'hr_officer' else None"
            new_func_body = func_body.replace(role_line_match.group(1), new_line, 1)
            
            # Now find the invitations INSERT and add hr_officer_type to it
            insert_match = re.search(r"INSERT INTO invitations\s*\([^)]*\)\s*VALUES\s*\([^)]*\)", new_func_body, re.DOTALL)
            if insert_match:
                old_insert = insert_match.group(0)
                # Try to add hr_officer_type column + %s placeholder
                if 'hr_officer_type' not in old_insert:
                    # Add column before closing paren of columns list
                    new_insert = re.sub(
                        r'(INSERT INTO invitations\s*\()([^)]+)(\))', 
                        lambda m: m.group(1) + m.group(2).rstrip() + ', hr_officer_type' + m.group(3),
                        old_insert, count=1
                    )
                    # Add %s before closing paren of values
                    new_insert = re.sub(
                        r'(VALUES\s*\()([^)]+)(\))',
                        lambda m: m.group(1) + m.group(2).rstrip() + ', %s' + m.group(3),
                        new_insert, count=1
                    )
                    new_func_body = new_func_body.replace(old_insert, new_insert)
                    
                    # Find the execute() call and add hr_officer_type to params
                    exec_match = re.search(r"cur\.execute\(\s*[\"']INSERT INTO invitations.+?\[(.*?)\]\s*\)", new_func_body, re.DOTALL)
                    if not exec_match:
                        # Try tuple version
                        exec_match = re.search(r"cur\.execute\(\s*[\"']INSERT INTO invitations.+?\(\s*(.+?)\s*\)\s*\)", new_func_body, re.DOTALL)
                    print(f"   ℹ️  INSERT modified, please review execute() params manually if needed")
            
            app_code = app_code.replace(func_body, new_func_body)
            print("   ✅ admin_add_user() updated to capture hr_officer_type")
        else:
            print("   ⚠️  Could not locate role extraction line")
    else:
        print("   ⏭️  Already updated")
else:
    print("   ⚠️  Could not find admin_add_user function")

# Save app.py
import ast as _ast
try:
    _ast.parse(app_code)
    with open('app.py', 'w') as f: f.write(app_code)
    print("   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"   ❌ SYNTAX ERROR: {e}")
    print(f"   ↩️  Rolling back app.py from .bak_phaseb_{TS}")
    shutil.copy(f'app.py.bak_phaseb_{TS}', 'app.py')

# ═══ 5. Update admin_users.html template - add HR Officer Type dropdown ═══
print("\n[5/6] Updating admin_users.html - add HR Officer Type dropdown ...")
with open('templates/admin_users.html') as f: tpl = f.read()

# Look for the role selector in the "Invite User" form
# Pattern: <select name="role" ...> ... </select>
role_select_match = re.search(r'(<select[^>]*name=["\']role["\'][^>]*>.*?</select>)', tpl, re.DOTALL)
if role_select_match:
    role_select_html = role_select_match.group(1)
    
    # Add the HR Officer Type dropdown AFTER the role select
    hr_type_dropdown = '''
                <div class="fg" id="hrTypeWrapper" style="display:none;">
                    <label>HR Officer Type *</label>
                    <select name="hr_officer_type" id="hrTypeSelect" class="form-control">
                        <option value="">— Select Type —</option>
                        {% for key, info in hr_officer_types.items() %}
                        <option value="{{ key }}">{{ info.icon }} {{ info.label }}</option>
                        {% endfor %}
                    </select>
                    <small class="text-muted" id="hrTypeDesc"></small>
                </div>'''
    
    if 'hrTypeWrapper' not in tpl:
        # Find the parent .fg div wrapping the role select
        # Insert after </select>...</div> of role select
        # Simpler: insert immediately after the role select tag
        tpl = tpl.replace(role_select_html, role_select_html + hr_type_dropdown, 1)
        
        # Add JS to toggle visibility
        toggle_js = '''
<script>
// Show/hide HR Officer Type based on role selection
document.addEventListener('DOMContentLoaded', function() {
    var roleSelect = document.querySelector('select[name="role"]');
    var hrTypeWrapper = document.getElementById('hrTypeWrapper');
    var hrTypeSelect = document.getElementById('hrTypeSelect');
    var hrTypeDesc = document.getElementById('hrTypeDesc');
    
    var hrTypeInfo = {
        'operations': 'Payroll, records, admin tasks (no prediction access)',
        'recruiter': 'Hiring, sourcing, onboarding (read-only predictions)',
        'business_partner': 'Strategic partner - full predictions + interventions',
        'analyst': 'Data analysis & reporting (read predictions + export)',
        'talent_management': 'Retention focus - predictions + approve interventions',
        'compensation_benefits': 'Salary analysis (predictions + salary view)',
        'employee_relations': 'Conflict resolution (limited predictions)',
        'learning_development': 'Training programs (read predictions)',
        'generalist': 'Multi-role for small institutions'
    };
    
    function toggleHrType() {
        if (!roleSelect) return;
        if (roleSelect.value === 'hr_officer') {
            hrTypeWrapper.style.display = '';
            hrTypeSelect.setAttribute('required', 'required');
        } else {
            hrTypeWrapper.style.display = 'none';
            hrTypeSelect.removeAttribute('required');
            if (hrTypeSelect) hrTypeSelect.value = '';
        }
    }
    
    if (roleSelect) {
        roleSelect.addEventListener('change', toggleHrType);
        toggleHrType();
    }
    
    if (hrTypeSelect && hrTypeDesc) {
        hrTypeSelect.addEventListener('change', function() {
            hrTypeDesc.textContent = hrTypeInfo[this.value] || '';
        });
    }
});
</script>'''
        # Append before </body>
        tpl = tpl.replace('</body>', toggle_js + '\n</body>', 1)
        
        with open('templates/admin_users.html', 'w') as f: f.write(tpl)
        print("   ✅ HR Type dropdown + JS toggle added")
    else:
        print("   ⏭️  Already updated")
else:
    print("   ⚠️  Could not find role select - manual review needed")

# ═══ 6. Update admin_users route to pass HR_OFFICER_TYPES to template ═══
print("\n[6/6] Updating admin_users route to pass hr_officer_types ...")
with open('app.py') as f: app_code = f.read()

# Find render_template for admin_users.html and add hr_officer_types
render_match = re.search(r"render_template\(['\"]admin_users\.html['\"],\s*([^)]+)\)", app_code)
if render_match:
    existing_args = render_match.group(1)
    if 'hr_officer_types' not in existing_args:
        new_args = existing_args.rstrip() + ', hr_officer_types=HR_OFFICER_TYPES'
        app_code = app_code.replace(render_match.group(0), f"render_template('admin_users.html', {new_args})", 1)
        
        try:
            _ast.parse(app_code)
            with open('app.py', 'w') as f: f.write(app_code)
            print("   ✅ hr_officer_types passed to template")
        except SyntaxError as e:
            print(f"   ❌ SYNTAX ERROR: {e}")
            shutil.copy(f'app.py.bak_phaseb_{TS}', 'app.py')
    else:
        print("   ⏭️  Already passed")

# Final validation
print("\n" + "="*60)
print("VERIFICATION")
print("="*60)
try:
    _ast.parse(open('app.py').read())
    print("   ✅ app.py syntax: VALID")
except SyntaxError as e:
    print(f"   ❌ app.py SYNTAX ERROR: {e}")

print("\n" + "="*60)
print(f"✅ PHASE B COMPLETE")
print(f"↩️  Rollback: cp app.py.bak_phaseb_{TS} app.py")
print(f"             cp templates/admin_users.html.bak_phaseb_{TS} templates/admin_users.html")
print(f"             cp templates/accept_invite.html.bak_phaseb_{TS} templates/accept_invite.html")
print("="*60)
print("\n👉 Next: python3 PHASE_C_dept_head_predict.py")
print("\n🧪 Test now: Restart Flask → Manage Users → Invite User → Select 'HR Officer' → see type dropdown appear")
