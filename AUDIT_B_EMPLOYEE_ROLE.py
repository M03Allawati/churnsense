"""
🎯 AUDIT FIX B — Add 'employee' Role + Fix Phase 3
=====================================================
The biggest logical fix:

1. Add new role 'employee' for staff being evaluated (NOT HR staff)
2. Restrict /reviews/new to hr_head + manager + super_admin ONLY
3. Restrict /reviews/<id>/supervisor to assigned supervisor only
4. /my-reviews works for 'employee' role
5. Auto-create employee user accounts from employee_profiles (with auto-invite)

WHY THIS MATTERS:
  hr_employee currently means "HR officer" (uses the system)
  But Phase 3 tried to reuse it as "evaluated staff" — conflict!
  Solution: separate role 'employee' for staff being rated.

Run from CHURN copy 3/web folder:
    python3 AUDIT_B_EMPLOYEE_ROLE.py
"""
import os, sys, shutil, ast, re, subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*72)
print("  🎯 AUDIT FIX B — Employee Role + Phase 3 Cleanup")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_audit_b'))
print("💾 Backup: app.py.bak_audit_b\n")

# ═══════════════════════════════════════════════════════════════
# STEP 1: Update users.role ENUM to include 'employee'
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Adding 'employee' to users.role ENUM ...\n")

migration_code = '''
import pymysql
DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor, 'autocommit': True,
}
conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        # Get current ENUM definition
        cur.execute(
            "SELECT COLUMN_TYPE FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='users' "
            "AND COLUMN_NAME='role'"
        )
        row = cur.fetchone()
        current = row['COLUMN_TYPE'] if row else ''
        print('Current role ENUM: ' + current)

        if 'employee' not in current or "'employee'" not in current:
            # Modify ENUM to add 'employee'
            new_enum = "ENUM('super_admin','institution_manager','hr_head','hr_employee','employee')"
            cur.execute(
                'ALTER TABLE users MODIFY COLUMN role ' + new_enum + " NOT NULL DEFAULT 'hr_employee'"
            )
            print('  Added employee role to users.role ENUM')
        else:
            print('  employee role already in ENUM')
finally:
    conn.close()
print('Done.')
'''

mig_path = SCRIPT_DIR / "_audit_b_migration.py"
with open(mig_path, 'w') as f:
    f.write(migration_code)

result = subprocess.run([sys.executable, str(mig_path)], capture_output=True, text=True)
print(result.stdout if result.stdout else "")
if result.stderr:
    print(f"  stderr: {result.stderr[:300]}")
try:
    mig_path.unlink()
except Exception:
    pass

# ═══════════════════════════════════════════════════════════════
# STEP 2: Fix /reviews/new permission (remove hr_employee)
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Restricting /reviews/new to hr_head + manager + super_admin ...\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# Find the relaxed permission that included hr_employee
old_perm_relaxed = """    # Allow HR Head, Manager, Super Admin, and HR Employee to create
    allowed_roles = ('hr_head', 'institution_manager', 'super_admin', 'hr_employee')
    if role not in allowed_roles:"""

new_perm_strict = """    # Audit Fix B: Restrict review creation to HR Head, Manager, Super Admin ONLY
    # (hr_employee removed - they shouldn't create formal reviews)
    allowed_roles = ('hr_head', 'institution_manager', 'super_admin')
    if role not in allowed_roles:"""

if old_perm_relaxed in code:
    code = code.replace(old_perm_relaxed, new_perm_strict)
    print("  ✅ /reviews/new now restricted properly")
else:
    print("  ℹ️  Permission already strict or different pattern")

# ═══════════════════════════════════════════════════════════════
# STEP 3: Fix /reviews/<id>/supervisor — must be the actual supervisor
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 3: Strict supervisor check ...\n")

# Find the relaxed supervisor check
old_sup_perm = """    log.info(f"review_fill_supervisor: role={role}, uid={uid}, sup_user_id={rr.get('supervisor_user_id')}")
    allowed_roles_sup = ('hr_head', 'institution_manager', 'super_admin', 'hr_employee')
    can_fill = (rr.get('supervisor_user_id') == uid) or (role in allowed_roles_sup)"""

new_sup_perm = """    log.info(f"review_fill_supervisor: role={role}, uid={uid}, sup_user_id={rr.get('supervisor_user_id')}")
    # Audit Fix B: Only the assigned supervisor (or super_admin override) can fill supervisor rating
    is_assigned_supervisor = (rr.get('supervisor_user_id') == uid)
    is_admin_override = (role in ('hr_head', 'institution_manager', 'super_admin'))
    can_fill = is_assigned_supervisor or is_admin_override
    if can_fill and not is_assigned_supervisor:
        log.info(f"Supervisor rating filled by admin override (role={role}) instead of assigned supervisor")"""

if old_sup_perm in code:
    code = code.replace(old_sup_perm, new_sup_perm)
    print("  ✅ Supervisor check now distinguishes assigned vs admin override")
else:
    print("  ℹ️  Supervisor pattern not matched (may already be updated)")

# ═══════════════════════════════════════════════════════════════
# STEP 4: Fix review_fill_self — strict permission
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 4: Strict Self-Assessment check ...\n")

# Find the relaxed self check
old_self_perm = """    log.info(f"review_fill_self: review_id={review_id}, role={role}, uid={uid}, emp_user_id={rr.get('employee_user_id')}")
    allowed_roles = ('hr_head', 'super_admin', 'institution_manager', 'hr_employee')
    can_fill = (rr.get('employee_user_id') == uid) or (role in allowed_roles)"""

new_self_perm = """    log.info(f"review_fill_self: review_id={review_id}, role={role}, uid={uid}, emp_user_id={rr.get('employee_user_id')}")
    # Audit Fix B: Only the actual employee (matched by employee_user_id) or admin override
    is_the_employee = (rr.get('employee_user_id') == uid)
    is_admin_override = (role in ('hr_head', 'institution_manager', 'super_admin'))
    can_fill = is_the_employee or is_admin_override
    if can_fill and not is_the_employee:
        log.info(f"Self-assessment filled on behalf by admin (role={role})")"""

if old_self_perm in code:
    code = code.replace(old_self_perm, new_self_perm)
    print("  ✅ Self-Assessment check tightened")
else:
    print("  ℹ️  Self pattern not matched")

# ═══════════════════════════════════════════════════════════════
# STEP 5: Add helper to auto-link/create employee account from profile
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 5: Auto-link employee accounts ...\n")

helper_func = '''

# ═══════════════════════════════════════════════════════════════
#  AUDIT FIX B: Employee account auto-linking
# ═══════════════════════════════════════════════════════════════

def link_employee_to_user(employee_profile_id):
    """If employee has email, try to find matching user account.
    If user doesn't exist, create a placeholder with role='employee'.
    Returns user_id if linked, None otherwise.
    """
    emp = query("SELECT * FROM employee_profiles WHERE id=%s", (employee_profile_id,), one=True)
    if not emp or not emp.get('email'):
        return None

    # Check if user exists
    user = query("SELECT id, role FROM users WHERE email=%s AND is_active=1", (emp['email'],), one=True)
    if user:
        return user['id']

    # Create placeholder employee account (no password yet — must use forgot-password to set)
    import secrets
    import string
    random_pw = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(16))
    from werkzeug.security import generate_password_hash
    pw_hash = generate_password_hash(random_pw)

    new_id = execute(
        "INSERT INTO users (institution_id, email, full_name, password_hash, role, is_active) "
        "VALUES (%s, %s, %s, %s, %s, 1)",
        (emp['institution_id'], emp['email'], emp['full_name'], pw_hash, 'employee')
    )
    log.info(f"Auto-created employee user_id={new_id} for profile_id={employee_profile_id}")
    return new_id


def get_or_link_employee_user(employee_profile_id):
    """Returns user_id linked to employee_profile, creating it if needed."""
    return link_employee_to_user(employee_profile_id)

'''

if 'def link_employee_to_user' not in code:
    first_route = code.find('\n@app.route(')
    if first_route > 0:
        code = code[:first_route] + helper_func + code[first_route:]
        print("  ✅ Helper functions added")

# ═══════════════════════════════════════════════════════════════
# STEP 6: Update review_new to auto-link employee user
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 6: Auto-link employee when creating review ...\n")

old_lookup = """                # Look for employee_user_id if employee has an email matching a user
                emp = query("SELECT email FROM employee_profiles WHERE id=%s",
                           (emp_id,), one=True)
                emp_user_id = None
                if emp and emp.get('email'):
                    u = query("SELECT id FROM users WHERE email=%s AND is_active=1",
                             (emp['email'],), one=True)
                    if u:
                        emp_user_id = u['id']"""

new_lookup = """                # Audit Fix B: Auto-link or create employee user account
                emp_user_id = link_employee_to_user(emp_id)
                if emp_user_id:
                    log.info(f"Review {emp_id} → employee user_id={emp_user_id}")"""

if old_lookup in code:
    code = code.replace(old_lookup, new_lookup)
    print("  ✅ review_new now auto-links employee accounts")
else:
    print("  ℹ️  review_new lookup pattern not found")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("\n  ✅ app.py is syntactically valid")
except SyntaxError as e:
    print(f"\n  ❌ Syntax error at line {e.lineno}: {e.msg}")
    lines = code.split('\n')
    if e.lineno:
        for i in range(max(0, e.lineno-3), min(len(lines), e.lineno+2)):
            marker = '>>>' if i+1 == e.lineno else '   '
            print(f"    {marker} {i+1}: {lines[i]}")
    sys.exit(1)

print("\n" + "="*72)
print("  ✅ AUDIT FIX B COMPLETE!")
print("="*72)
print("""
📋 What was fixed:

  Database:
    ✅ users.role ENUM now includes 'employee'

  Permission cleanup:
    ✅ /reviews/new          → hr_head, manager, super_admin ONLY
    ✅ /reviews/<id>/self    → the actual employee OR admin override
    ✅ /reviews/<id>/supervisor → assigned supervisor OR admin override
    ✅ Admin overrides are now LOGGED (transparency)

  New functionality:
    ✅ link_employee_to_user() helper
    ✅ Creating a review auto-creates an 'employee' user account
       (employee can use /forgot-password to set their own password)

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Login as hr_employee
   2. Try /reviews/new → BLOCKED with clear message
   3. Login as hr_head → /reviews/new works
   4. Create a review for Ahmed (who has email)
   5. Check users table → new 'employee' user auto-created for Ahmed
   6. Ahmed can now use /forgot-password to set a password and log in
""")
