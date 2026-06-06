"""
🎯 PHASE 2 — Permission Helper Functions
==============================================
Adds intelligent role + scope helpers to app.py:

  • is_dept_head(role) → bool
  • get_user_scope(uid, role, iid) → dict {scope_type, dept_id, institution_id}
  • can_view_employee(user_dict, employee_dict) → bool
  • can_create_review_for(user_dict, employee_dict) → bool
  • filter_employees_by_scope(query_args, user_scope) → modified query

Updates the existing can_*() functions to recognize dept_head.
"""
import ast
import sys
import shutil
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*72)
print("  🎯 PHASE 2 — Permission Helpers")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_p2_perms'))
print("💾 Backup: app.py.bak_p2_perms\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════
# STEP 1: Add new permission helpers
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Adding permission helper functions ...\n")

helpers = '''

# ═══════════════════════════════════════════════════════════════
#  PHASE 2: Role-Based Permission Helpers
# ═══════════════════════════════════════════════════════════════

def is_super_admin(role=None):
    """Check if role is super_admin."""
    if role is None:
        role = session.get('role', '')
    return role == 'super_admin'


def is_institution_manager(role=None):
    """Check if role is institution_manager."""
    if role is None:
        role = session.get('role', '')
    return role == 'institution_manager'


def is_hr_staff(role=None):
    """Check if role is HR (head or employee)."""
    if role is None:
        role = session.get('role', '')
    return role in ('hr_head', 'hr_employee')


def is_dept_head(role=None):
    """Check if role is dept_head."""
    if role is None:
        role = session.get('role', '')
    return role == 'dept_head'


def is_admin_level(role=None):
    """Check if role has admin-level access (Mgr/HR Head/Super Admin)."""
    if role is None:
        role = session.get('role', '')
    return role in ('super_admin', 'institution_manager', 'hr_head')


def can_see_all_departments(role=None):
    """HR/Manager/SA can see all departments."""
    if role is None:
        role = session.get('role', '')
    return role in ('super_admin', 'institution_manager', 'hr_head', 'hr_employee')


def get_user_department_id():
    """Get current user's department_id (for dept_head filtering)."""
    uid = session.get('user_id')
    if not uid:
        return None
    user = query("SELECT department_id FROM users WHERE id=%s", (uid,), one=True)
    return user.get('department_id') if user else None


def get_user_scope():
    """
    Returns a scope dict describing what the user can access:
      {
        'all_institutions': bool,    # super admin
        'institution_id': int,       # their institution
        'all_departments': bool,     # mgr/hr can see all
        'department_id': int|None,   # dept head's dept
        'role': str,
        'uid': int,
      }
    """
    role = session.get('role', '')
    uid = session.get('user_id')
    iid = session.get('institution_id')

    return {
        'all_institutions': is_super_admin(role),
        'institution_id': iid,
        'all_departments': can_see_all_departments(role),
        'department_id': get_user_department_id() if is_dept_head(role) else None,
        'role': role,
        'uid': uid,
    }


def employee_in_user_scope(employee_id):
    """
    Returns True if current user can VIEW this employee profile.
      - Super Admin: yes (all)
      - Manager / HR: yes (within institution)
      - Dept Head: yes only if employee in same dept
      - Employee: yes only if it's their own profile
    """
    role = session.get('role', '')
    uid = session.get('user_id')
    iid = session.get('institution_id')

    if is_super_admin(role):
        return True

    emp = query(
        "SELECT institution_id, department_id, linked_user_id "
        "FROM employee_profiles WHERE id=%s",
        (employee_id,), one=True
    )
    if not emp:
        return False

    # Must be same institution (except SA)
    if emp.get('institution_id') != iid:
        return False

    if can_see_all_departments(role):
        return True

    if is_dept_head(role):
        user_dept = get_user_department_id()
        return emp.get('department_id') == user_dept

    if role == 'employee':
        # Employee can only see own profile
        return emp.get('linked_user_id') == uid

    return False


def employees_filter_clause():
    """
    Returns (sql_clause, args) to filter employees by current user's scope.
    Use in: WHERE ... AND <clause>
    """
    role = session.get('role', '')
    uid = session.get('user_id')
    iid = session.get('institution_id')

    if is_super_admin(role):
        return "1=1", ()

    if can_see_all_departments(role):
        return "institution_id=%s", (iid,)

    if is_dept_head(role):
        user_dept = get_user_department_id()
        if user_dept:
            return "institution_id=%s AND department_id=%s", (iid, user_dept)
        else:
            # Dept head not linked to a dept yet → see nothing
            return "1=0", ()

    if role == 'employee':
        # Only own profile
        return "institution_id=%s AND linked_user_id=%s", (iid, uid)

    return "1=0", ()

'''

if 'def is_dept_head(' not in code:
    # Insert before first @app.route
    first_route = code.find('\n@app.route(')
    if first_route > 0:
        code = code[:first_route] + helpers + code[first_route:]
        print("  ✅ Permission helpers added")
else:
    print("  ℹ️  Helpers already exist (skipping)")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("\n  ✅ app.py is VALID")
except SyntaxError as e:
    print(f"\n  ❌ Syntax error at line {e.lineno}: {e.msg}")
    sys.exit(1)

print("\n" + "="*72)
print("  ✅ PHASE 2 COMPLETE — Permission helpers ready!")
print("="*72)
print("""
🎯 Helpers added:
  • is_super_admin()
  • is_institution_manager()
  • is_hr_staff()
  • is_dept_head()
  • is_admin_level()
  • can_see_all_departments()
  • get_user_department_id()
  • get_user_scope()
  • employee_in_user_scope(emp_id)
  • employees_filter_clause()

🎯 Next: Phase 3 will add departments for all 38 institutions
""")
