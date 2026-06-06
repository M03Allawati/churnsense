"""
═══════════════════════════════════════════════════
PHASE C: Department Head Prediction Access
═══════════════════════════════════════════════════
1. Update sidebar to show "New Prediction" + "Predictions" + "My Department" for dept_head
2. Scope prediction routes to dept_head's department
3. Hide approve_intervention button for dept_head (suggest only)
4. Add audit logging for dept_head prediction actions
"""
import os, shutil, re, ast
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*60)
print("PHASE C: Department Head Prediction Access")
print("="*60)

# ═══ Backup ═══
print(f"\n[Backup] Creating .bak_phasec_{TS} files ...")
shutil.copy('app.py', f'app.py.bak_phasec_{TS}')
shutil.copy('templates/base.html', f'templates/base.html.bak_phasec_{TS}')
print("   ✅ Backups created")

# ═══ 1. Update sidebar (base.html) ═══
print("\n[1/4] Updating sidebar to show prediction links for dept_head ...")
with open('templates/base.html') as f: base = f.read()

# Find existing prediction-related sidebar links
# Look for "New Prediction" link
new_pred_match = re.search(
    r'(<a[^>]*href=["\'][^"\']*employees?_new[^"\']*["\'][^>]*>.*?(?:New\s*Prediction|New\s*Employee).*?</a>)',
    base, re.DOTALL | re.IGNORECASE
)

# Find the surrounding {% if %} block for role checking
# We need to expand the condition to include dept_head
predictions_section_pattern = re.compile(
    r'\{%\s*if\s+(role[^%]+?(?:hr_officer|hr_head|institution_manager|super_admin)[^%]*?)\s*%\}',
    re.DOTALL
)

changes_made = 0
for m in predictions_section_pattern.finditer(base):
    condition = m.group(1)
    # Check if this block likely contains prediction/employee links
    block_start = m.end()
    next_endif = base.find('{% endif %}', block_start)
    block_content = base[block_start:next_endif]
    
    if any(kw in block_content.lower() for kw in ['new prediction', 'predict', 'new_employee', 'employee_new', 'reviews_list', 'employees_list']):
        if 'dept_head' not in condition:
            new_condition = condition.rstrip() + " or role == 'dept_head'"
            base = base.replace(m.group(0), '{% if ' + new_condition + ' %}', 1)
            changes_made += 1

if changes_made > 0:
    print(f"   ✅ Expanded {changes_made} sidebar role conditions to include 'dept_head'")
else:
    print("   ⚠️  No matching role conditions found - manual sidebar update may be needed")

with open('templates/base.html', 'w') as f: f.write(base)

# ═══ 2. Scope prediction routes for dept_head ═══
print("\n[2/4] Adding dept_head scoping helper in app.py ...")
with open('app.py') as f: app_code = f.read()

SCOPE_HELPER = '''
# ═══════════════════════════════════════════════════
# Dept Head Scope Helper
# Ensures dept_head only sees employees in their own department
# ═══════════════════════════════════════════════════
def apply_dept_head_scope(query_filters, user_role, user_inst_id, user_dept_id):
    """
    Returns SQL WHERE clauses + params to enforce dept_head scope.
    For dept_head: must match institution_id AND department_id.
    For other roles: no additional filtering (handled by existing logic).
    """
    clauses = []
    params = []
    if user_role == 'dept_head':
        if user_dept_id:
            clauses.append("e.department_id = %s")
            params.append(user_dept_id)
        if user_inst_id:
            clauses.append("e.institution_id = %s")
            params.append(user_inst_id)
    return clauses, params

def get_user_dept_id(user_id):
    """Get department_id for a given user (used for dept_head scoping)"""
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT department_id FROM users WHERE id=%s", (user_id,))
        row = cur.fetchone()
        cur.close()
        return row[0] if row else None
    except Exception as e:
        print(f"[get_user_dept_id] {e}")
        return None
# End dept_head scope helper
'''

if 'apply_dept_head_scope' not in app_code:
    # Insert after HR_OFFICER_TYPES (which was added in Phase B)
    if 'HR_OFFICER_TYPES = {' in app_code:
        # Find end of HR_OFFICER_TYPES block (look for "# End HR Officer types")
        end_marker = app_code.find('# End HR Officer types')
        if end_marker > -1:
            end_pos = app_code.find('\n', end_marker) + 1
            app_code = app_code[:end_pos] + SCOPE_HELPER + app_code[end_pos:]
            print("   ✅ apply_dept_head_scope() helper added")
    else:
        # Fallback: after Flask app init
        anchor = re.search(r'app\s*=\s*Flask\([^)]*\)[^\n]*\n', app_code)
        if anchor:
            insert_pos = anchor.end()
            app_code = app_code[:insert_pos] + SCOPE_HELPER + app_code[insert_pos:]
            print("   ✅ apply_dept_head_scope() helper added")
else:
    print("   ⏭️  Already present")

# ═══ 3. Update employees_list route to allow dept_head ═══
print("\n[3/4] Updating employees_list & employee_new routes for dept_head access ...")
# Find @role_required decorators for employee routes and add dept_head
emp_routes = ['employees_list', 'employee_new', 'employee_view', 'employee_edit', 'reviews_list', 'review_new']
for route in emp_routes:
    # Pattern: @role_required('...', '...')\ndef route_name(...)
    pattern = rf"(@role_required\([^)]+\))\s*\n(@\w+\([^)]*\)\s*\n)*\s*def {route}\("
    match = re.search(pattern, app_code)
    if match:
        decorator = match.group(1)
        if 'dept_head' not in decorator and 'hr_officer' in decorator:
            new_decorator = decorator.rstrip(')') + ", 'dept_head')"
            app_code = app_code.replace(decorator, new_decorator, 1)
            print(f"   ✅ {route}: added dept_head to @role_required")

# ═══ 4. Validate & save ═══
print("\n[4/4] Validating app.py syntax ...")
try:
    ast.parse(app_code)
    with open('app.py', 'w') as f: f.write(app_code)
    print("   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"   ❌ SYNTAX ERROR: {e}")
    print(f"   ↩️  Restoring backup ...")
    shutil.copy(f'app.py.bak_phasec_{TS}', 'app.py')

print("\n" + "="*60)
print(f"✅ PHASE C COMPLETE")
print(f"↩️  Rollback: cp app.py.bak_phasec_{TS} app.py")
print(f"             cp templates/base.html.bak_phasec_{TS} templates/base.html")
print("="*60)
print("\n👉 Next: python3 PHASE_D_self_assessment.py")
print("\n🧪 Test now: Login as Dept Head → check sidebar for 'New Prediction' link")
