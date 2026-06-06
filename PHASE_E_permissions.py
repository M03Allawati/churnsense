"""
═══════════════════════════════════════════════════
PHASE E: Permissions Engine
═══════════════════════════════════════════════════
1. Add can_user_do(user, action) helper
2. Add @require_permission(action) decorator
3. Document the permission checks (no automatic application - too risky)
"""
import os, shutil, re, ast
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*60)
print("PHASE E: Permissions Engine")
print("="*60)

# ═══ Backup ═══
shutil.copy('app.py', f'app.py.bak_phasee_{TS}')
print(f"\n✅ Backup: app.py.bak_phasee_{TS}")

with open('app.py') as f: app_code = f.read()

# ═══ Permissions helper + decorator ═══
PERMISSIONS_CODE = '''
# ═══════════════════════════════════════════════════
# PERMISSIONS ENGINE (Phase E)
# Role-based + HR Officer type-based permissions
# ═══════════════════════════════════════════════════
from functools import wraps

# Base permissions matrix per role (without HR Officer sub-typing)
ROLE_PERMISSIONS = {
    'super_admin': {
        'view_predictions': True, 'create_predictions': True, 'export_data': True,
        'view_salary': True, 'approve_interventions': True, 'suggest_interventions': True,
        'view_assessments': True, 'manage_users': True, 'manage_institutions': True,
    },
    'institution_manager': {
        'view_predictions': True, 'create_predictions': True, 'export_data': True,
        'view_salary': True, 'approve_interventions': True, 'suggest_interventions': True,
        'view_assessments': True, 'manage_users': True, 'manage_institutions': False,
    },
    'hr_head': {
        'view_predictions': True, 'create_predictions': True, 'export_data': True,
        'view_salary': True, 'approve_interventions': True, 'suggest_interventions': True,
        'view_assessments': True, 'manage_users': True, 'manage_institutions': False,
    },
    'hr_officer': {
        # Defaults - overridden by HR Officer type permissions (Phase B)
        'view_predictions': False, 'create_predictions': False, 'export_data': False,
        'view_salary': False, 'approve_interventions': False, 'suggest_interventions': False,
        'view_assessments': False, 'manage_users': False, 'manage_institutions': False,
    },
    'dept_head': {
        'view_predictions': True, 'create_predictions': True, 'export_data': False,
        'view_salary': False, 'approve_interventions': False, 'suggest_interventions': True,
        'view_assessments': True, 'manage_users': False, 'manage_institutions': False,
    },
    'staff_member': {
        'view_predictions': False, 'create_predictions': False, 'export_data': False,
        'view_salary': False, 'approve_interventions': False, 'suggest_interventions': False,
        'view_assessments': False, 'manage_users': False, 'manage_institutions': False,
    },
}

def can_user_do(action, user_role=None, user_id=None):
    """
    Check if a user can perform an action.
    For hr_officer, checks the type-specific permissions from DB.
    For other roles, uses ROLE_PERMISSIONS matrix.
    """
    if not user_role:
        user_role = session.get('role')
    if not user_id:
        user_id = session.get('user_id')
    
    if not user_role:
        return False
    
    # HR Officer: use type-specific permissions from DB
    if user_role == 'hr_officer' and user_id:
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT hr_officer_type FROM users WHERE id=%s", (user_id,))
            row = cur.fetchone()
            cur.close()
            if row and row[0]:
                officer_type = row[0]
                perms = get_hr_officer_permissions(officer_type) if 'get_hr_officer_permissions' in globals() else {}
                if action in perms:
                    return perms[action]
        except Exception as e:
            print(f"[can_user_do hr_officer] {e}")
    
    # Fall back to role-based matrix
    role_perms = ROLE_PERMISSIONS.get(user_role, {})
    return role_perms.get(action, False)


def require_permission(action):
    """Decorator: require a specific permission. Redirects to dashboard if denied."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not can_user_do(action):
                flash(f'⛔ You do not have permission to {action.replace("_", " ")}.', 'error')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return wrapper
    return decorator


# Make can_user_do available in templates
@app.context_processor
def inject_permissions():
    return {'can_user_do': can_user_do}

# End Permissions Engine
'''

if 'def can_user_do(' not in app_code:
    # Insert after HR_OFFICER_TYPES block (Phase B)
    anchor = app_code.find('# End HR Officer types')
    if anchor > -1:
        # Find next \n after marker
        insert_pos = app_code.find('\n', anchor) + 1
        # Also skip dept_head scope helper if present
        if '# End dept_head scope helper' in app_code:
            anchor2 = app_code.find('# End dept_head scope helper')
            insert_pos = app_code.find('\n', anchor2) + 1
        app_code = app_code[:insert_pos] + PERMISSIONS_CODE + app_code[insert_pos:]
        print("✅ Permissions engine added after HR Officer types block")
    else:
        # Fallback: insert after Flask app init
        anchor = re.search(r'app\s*=\s*Flask\([^)]*\)[^\n]*\n', app_code)
        if anchor:
            app_code = app_code[:anchor.end()] + PERMISSIONS_CODE + app_code[anchor.end():]
            print("✅ Permissions engine added after Flask app init")
else:
    print("⏭️  Already present")

# Validate
try:
    ast.parse(app_code)
    with open('app.py', 'w') as f: f.write(app_code)
    print("✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"❌ SYNTAX ERROR: {e}")
    shutil.copy(f'app.py.bak_phasee_{TS}', 'app.py')

print("\n" + "="*60)
print(f"✅ PHASE E COMPLETE")
print(f"↩️  Rollback: cp app.py.bak_phasee_{TS} app.py")
print("="*60)

print("""
📖 USAGE GUIDE:

In app.py routes, use the decorator:
    
    @app.route('/predict-employee/<int:eid>')
    @login_required
    @require_permission('create_predictions')
    def predict(eid):
        ...

In templates, check permissions:
    
    {% if can_user_do('view_salary') %}
        <td>{{ employee.salary }}</td>
    {% endif %}
    
    {% if can_user_do('approve_interventions') %}
        <button>Approve</button>
    {% endif %}

⚠️  IMPORTANT: 
- This phase ONLY adds the engine. 
- Applying @require_permission to existing routes should be done MANUALLY
  to avoid breaking production routes. Test each route before adding.

🧪 Test in Flask shell:
    >>> from app import can_user_do
    >>> can_user_do('view_predictions', 'hr_officer', user_id=5)
""")

print("\n" + "="*60)
print("🎉 ALL PHASES COMPLETE!")
print("="*60)
print("""
Final test checklist:
1. Restart Flask:  pkill -f 'flask run' && flask run --port=5002 --debug
2. Login as super_admin → check Manage Users → invite HR Officer → see type dropdown
3. Login as new HR Officer → verify sidebar matches type permissions
4. Login as Dept Head → verify "New Prediction" appears in sidebar
5. Login as Staff → verify "My Self-Assessment" appears → complete one
6. Check DB: SELECT COUNT(*) FROM employee_self_assessments;

Rollback all:
    cp app.py.bak_phasea_<TS> app.py  # Restores everything before Phase A
    docker exec -i churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 < /tmp/churn_db_backup_before_phases_*.sql
""")
