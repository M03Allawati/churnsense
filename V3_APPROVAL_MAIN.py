"""
╔════════════════════════════════════════════════════════════════════╗
║   V3 APPROVAL SYSTEM — Phase A→E Implementation                    ║
║                                                                    ║
║   Adds:                                                            ║
║     • Generation Code (security layer)                             ║
║     • Auto Employee ID                                             ║
║     • Approval Workflow                                            ║
║     • Sidebar visibility per role                                  ║
║     • Hierarchical permissions                                     ║
╚════════════════════════════════════════════════════════════════════╝

Run from: /Users/mohsinallawati/Documents/CHURN copy 3/web/
"""
import os
import pymysql
import sys
import ast
import re
import shutil
from pathlib import Path

# ─── Config ───
DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit': False,
}

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

# ─── Colors ───
G = "\033[92m"; R = "\033[91m"; Y = "\033[93m"
B = "\033[94m"; C = "\033[96m"; W = "\033[0m"; BOLD = "\033[1m"


def step(num, title):
    print(f"\n{BOLD}{C}{'='*68}{W}")
    print(f"{BOLD}{C}  {num}: {title}{W}")
    print(f"{BOLD}{C}{'='*68}{W}\n")


def ok(msg):
    print(f"  {G}✅ {msg}{W}")


def warn(msg):
    print(f"  {Y}⚠️  {msg}{W}")


def err(msg):
    print(f"  {R}❌ {msg}{W}")


# ════════════════════════════════════════════════════════════════════
#  PHASE B + C: Database Schema Changes
# ════════════════════════════════════════════════════════════════════
def phase_b_c_database():
    step("PHASE B + C", "Database Schema Updates")

    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:

            # B.1 — Add employee_code to users
            cur.execute(
                "SELECT COUNT(*) AS c FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='users' "
                "AND COLUMN_NAME='employee_code'"
            )
            if cur.fetchone()['c'] == 0:
                cur.execute("""
                    ALTER TABLE users
                    ADD COLUMN employee_code VARCHAR(50) NULL UNIQUE
                    AFTER full_name,
                    ADD INDEX idx_users_emp_code (employee_code)
                """)
                ok("Added users.employee_code (UNIQUE)")
            else:
                warn("users.employee_code already exists")

            # B.2 — Add approved_by + approved_at + rejected_reason
            for col_def, name in [
                ("ADD COLUMN approved_by INT NULL AFTER status", "approved_by"),
                ("ADD COLUMN approved_at DATETIME NULL AFTER approved_by", "approved_at"),
                ("ADD COLUMN rejected_reason TEXT NULL AFTER approved_at", "rejected_reason"),
            ]:
                cur.execute(
                    "SELECT COUNT(*) AS c FROM information_schema.COLUMNS "
                    "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='users' "
                    "AND COLUMN_NAME=%s",
                    (name,)
                )
                if cur.fetchone()['c'] == 0:
                    cur.execute(f"ALTER TABLE users {col_def}")
                    ok(f"Added users.{name}")
                else:
                    warn(f"users.{name} already exists")

            # C.1 — Add generation_code to invitations
            cur.execute(
                "SELECT COUNT(*) AS c FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='invitations' "
                "AND COLUMN_NAME='generation_code'"
            )
            if cur.fetchone()['c'] == 0:
                cur.execute("""
                    ALTER TABLE invitations
                    ADD COLUMN generation_code VARCHAR(20) NULL
                    AFTER token,
                    ADD INDEX idx_inv_gen_code (generation_code)
                """)
                ok("Added invitations.generation_code")
            else:
                warn("invitations.generation_code already exists")

            # C.2 — Track who needs to approve (for routing)
            cur.execute(
                "SELECT COUNT(*) AS c FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='users' "
                "AND COLUMN_NAME='approver_role'"
            )
            if cur.fetchone()['c'] == 0:
                cur.execute("""
                    ALTER TABLE users
                    ADD COLUMN approver_role VARCHAR(50) NULL
                    AFTER rejected_reason
                """)
                ok("Added users.approver_role (who approves this user)")
            else:
                warn("users.approver_role already exists")

            conn.commit()
            ok("All schema changes committed")
    finally:
        conn.close()


# ════════════════════════════════════════════════════════════════════
#  PHASE B: Auto Employee ID Generator (in app.py)
# ════════════════════════════════════════════════════════════════════
def phase_b_helper_in_appy():
    step("PHASE B", "Adding Employee ID Generator to app.py")

    with open(APP_PY, 'r') as f:
        code = f.read()

    if 'def generate_employee_code(' in code:
        warn("Helper already exists")
        return

    helper = '''

# ════════════════════════════════════════════════════════════════════
#  V3: Employee Code + Generation Code Helpers
# ════════════════════════════════════════════════════════════════════

def generate_employee_code(role, institution_id, department_id=None):
    """
    Generates a unique employee code based on role + institution + department.

    Format: ROLE_PREFIX-INST_CODE-YEAR-NUM
    Examples:
      MGR-TEST-2026-001    (Institution Manager)
      HRH-TEST-2026-001    (HR Head)
      HRO-TEST-2026-001    (HR Officer)
      HOD-CS-2026-001      (Dept Head Computer Science)
      EMP-CS-2026-001      (Staff in Computer Science)
    """
    from datetime import datetime

    # Role prefix
    role_prefix = {
        'super_admin':          'SA',
        'institution_manager':  'MGR',
        'hr_head':              'HRH',
        'hr_officer':           'HRO',
        'dept_head':            'HOD',
        'staff_member':         'EMP',
    }.get(role, 'USR')

    # Institution code (use short name or "INS" + id)
    inst = query(
        "SELECT short_name, name FROM institutions WHERE id=%s",
        (institution_id,), one=True
    ) if institution_id else None
    if inst and inst.get('short_name'):
        inst_code = re.sub(r'[^A-Z0-9]', '', inst['short_name'].upper())[:6]
    elif inst:
        # Use first letter of each word
        words = re.findall(r'[A-Z][a-z]*|[A-Z]+', inst['name'])
        inst_code = ''.join(w[0] for w in words[:4]).upper()
    else:
        inst_code = f"I{institution_id}"

    # Add dept code if dept_head or staff
    if role in ('dept_head', 'staff_member') and department_id:
        dept = query(
            "SELECT code FROM departments WHERE id=%s",
            (department_id,), one=True
        )
        if dept and dept.get('code'):
            inst_code = dept['code']

    year = datetime.now().year

    # Find next number for this prefix+year
    pattern = f"{role_prefix}-{inst_code}-{year}-%"
    existing = query(
        "SELECT employee_code FROM users WHERE employee_code LIKE %s "
        "ORDER BY employee_code DESC LIMIT 1",
        (pattern,), one=True
    )
    if existing and existing.get('employee_code'):
        # Extract number suffix
        m = re.search(r'-(\\d+)$', existing['employee_code'])
        next_num = int(m.group(1)) + 1 if m else 1
    else:
        next_num = 1

    return f"{role_prefix}-{inst_code}-{year}-{next_num:03d}"


def generate_invitation_code():
    """
    Generates a memorable invitation code:
    Format: XXX-CHURN-YYYY (e.g. K7P-CHURN-9X2A)
    """
    import secrets
    import string
    chars = string.ascii_uppercase + string.digits
    part1 = ''.join(secrets.choice(chars) for _ in range(3))
    part2 = ''.join(secrets.choice(chars) for _ in range(4))
    return f"{part1}-CHURN-{part2}"


def get_approver_role_for(role):
    """
    Returns which role should approve this new user:
      super_admin       → NO ONE (system created)
      institution_manager → super_admin
      hr_head            → institution_manager
      hr_officer         → hr_head
      dept_head          → institution_manager
      staff_member       → hr_head OR dept_head
    """
    approver_map = {
        'institution_manager': 'super_admin',
        'hr_head':             'institution_manager',
        'hr_officer':          'hr_head',
        'dept_head':           'institution_manager',
        'staff_member':        'hr_head',  # or dept_head if in dept
    }
    return approver_map.get(role)


def get_pending_approvals_count():
    """Count users pending approval that current user can approve."""
    role = session.get('role', '')
    iid = session.get('institution_id')

    if role == 'super_admin':
        result = query(
            "SELECT COUNT(*) AS c FROM users "
            "WHERE status='pending' AND approver_role='super_admin'",
            one=True
        )
    elif role == 'institution_manager':
        result = query(
            "SELECT COUNT(*) AS c FROM users "
            "WHERE status='pending' AND institution_id=%s "
            "AND approver_role='institution_manager'",
            (iid,), one=True
        )
    elif role == 'hr_head':
        result = query(
            "SELECT COUNT(*) AS c FROM users "
            "WHERE status='pending' AND institution_id=%s "
            "AND approver_role='hr_head'",
            (iid,), one=True
        )
    elif role == 'dept_head':
        user_dept = get_user_department_id()
        result = query(
            "SELECT COUNT(*) AS c FROM users "
            "WHERE status='pending' AND institution_id=%s "
            "AND department_id=%s",
            (iid, user_dept), one=True
        )
    else:
        return 0

    return result['c'] if result else 0


def can_approve_user(approver_id, approver_role, target_user):
    """
    Determines if approver can approve this target user.
    Hierarchical permission check.
    """
    if not target_user or target_user.get('status') != 'pending':
        return False

    target_role = target_user.get('role')

    # Super Admin approves Managers
    if approver_role == 'super_admin' and target_role == 'institution_manager':
        return True

    # Manager approves HR Head + Dept Head in same institution
    approver = query("SELECT institution_id FROM users WHERE id=%s",
                     (approver_id,), one=True)
    if not approver:
        return False
    same_inst = approver['institution_id'] == target_user.get('institution_id')

    if approver_role == 'institution_manager' and target_role in ('hr_head', 'dept_head'):
        return same_inst

    # HR Head approves HR Officer + Staff in same institution
    if approver_role == 'hr_head' and target_role in ('hr_officer', 'staff_member'):
        return same_inst

    # Dept Head approves Staff in their department
    if approver_role == 'dept_head' and target_role == 'staff_member':
        if not same_inst:
            return False
        approver_full = query("SELECT department_id FROM users WHERE id=%s",
                              (approver_id,), one=True)
        return (approver_full
                and approver_full.get('department_id') == target_user.get('department_id'))

    return False

'''

    # Insert before first @app.route
    pos = code.find('\n@app.route(')
    if pos > 0:
        code = code[:pos] + helper + code[pos:]
        # Validate
        try:
            ast.parse(code)
            with open(APP_PY, 'w') as f:
                f.write(code)
            ok("Helper functions added to app.py")
        except SyntaxError as e:
            err(f"Syntax error: {e.msg}")
            sys.exit(1)
    else:
        err("No @app.route found in app.py")


# ════════════════════════════════════════════════════════════════════
#  MAIN
# ════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print(f"\n{BOLD}{B}{'═'*68}{W}")
    print(f"{BOLD}{B}  🚀 V3 APPROVAL SYSTEM — Database + Helpers{W}")
    print(f"{BOLD}{B}{'═'*68}{W}")

    # Backup app.py
    if APP_PY.exists():
        shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_v3'))
        print(f"\n{Y}💾 Backup: app.py.bak_v3{W}")

    phase_b_c_database()
    phase_b_helper_in_appy()

    print(f"\n{BOLD}{G}{'='*68}{W}")
    print(f"{BOLD}{G}  ✅ V3 INSTALLED — Database + Helpers READY!{W}")
    print(f"{BOLD}{G}{'='*68}{W}")
    print(f"""
🎯 What's installed:
   ✅ Database: 5 new columns
   ✅ Helpers: 5 new functions in app.py:
       • generate_employee_code()
       • generate_invitation_code()
       • get_approver_role_for()
       • get_pending_approvals_count()
       • can_approve_user()

🔜 Next steps (separate scripts):
   • V3_PHASE_A_SIDEBAR.py  — Sidebar visibility per role
   • V3_PHASE_D_ROUTES.py   — Approval routes + endpoints
   • V3_PHASE_E_INVITE.py   — Update invitation flow
   • V3_PHASE_F_TEMPLATE.py — pending_approvals.html + accept_invite

After all V3 scripts run, restart Flask and test!
""")
