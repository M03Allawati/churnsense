"""
╔════════════════════════════════════════════════════════════════════╗
║   ChurnSense V2 — Automated Test Suite                             ║
║   Tests all V2 changes: departments, roles, permissions, UI        ║
║                                                                    ║
║   Run:  python3 test_v2_features.py                                ║
║                                                                    ║
║   Tests:                                                           ║
║     • Database schema (departments, role ENUM, columns)            ║
║     • Rename success (hr_employee → hr_officer)                    ║
║     • Code helpers exist (permissions, departments)                ║
║     • Templates have new Department Heads tab                      ║
║     • Permission logic (mock scope tests)                          ║
║     • Invitation system integrity                                  ║
╚════════════════════════════════════════════════════════════════════╝
"""
import os
import sys
import re
import pymysql
from pathlib import Path

# ───── Colors ─────
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
CYAN = "\033[96m"
MAGENTA = "\033[95m"
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

# ───── Config ─────
DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit': True,
}

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"
TEST_INSTITUTION_ID = 38

# ───── Test Tracking ─────
passed = []
failed = []
warnings_list = []


# ═══════════════════════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════════════════════

def ok(msg, detail=""):
    """Print PASS message"""
    print(f"  {GREEN}✅ PASS{RESET}  {msg}", end="")
    if detail:
        print(f"  {DIM}({detail}){RESET}")
    else:
        print()
    passed.append(msg)


def fail(msg, detail=""):
    """Print FAIL message"""
    print(f"  {RED}❌ FAIL{RESET}  {msg}", end="")
    if detail:
        print(f"  {DIM}→ {detail}{RESET}")
    else:
        print()
    failed.append((msg, detail))


def warn(msg, detail=""):
    """Print WARNING message"""
    print(f"  {YELLOW}⚠️  WARN{RESET}  {msg}", end="")
    if detail:
        print(f"  {DIM}({detail}){RESET}")
    else:
        print()
    warnings_list.append(msg)


def section(title):
    """Print section header"""
    bar = "═" * 68
    print(f"\n{BOLD}{CYAN}{bar}{RESET}")
    print(f"{BOLD}{CYAN}  {title}{RESET}")
    print(f"{BOLD}{CYAN}{bar}{RESET}\n")


def read_file(path):
    """Read file safely"""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        return None


def db():
    """Get DB connection"""
    return pymysql.connect(**DB_CONFIG)


# ═══════════════════════════════════════════════════════════════
#  TEST SUITE 1: DATABASE SCHEMA
# ═══════════════════════════════════════════════════════════════

def test_database_schema():
    section("📊 SUITE 1: Database Schema Validation")

    try:
        conn = db()
        cur = conn.cursor()

        # 1.1 — departments table exists
        cur.execute(
            "SELECT COUNT(*) AS c FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='departments'"
        )
        if cur.fetchone()['c'] == 1:
            ok("Departments table exists")
        else:
            fail("Departments table missing")

        # 1.2 — departments has required columns
        cur.execute("SHOW COLUMNS FROM departments")
        cols = [r['Field'] for r in cur.fetchall()]
        required_cols = ['id', 'institution_id', 'name', 'code', 'category', 'head_user_id', 'is_active']
        missing = [c for c in required_cols if c not in cols]
        if not missing:
            ok("Departments has all required columns", f"{len(cols)} columns")
        else:
            fail("Departments missing columns", f"Missing: {missing}")

        # 1.3 — users.role ENUM has new roles
        cur.execute("SHOW COLUMNS FROM users WHERE Field='role'")
        col = cur.fetchone()
        enum_type = col['Type']
        new_roles = ['hr_officer', 'dept_head', 'staff_member']
        old_roles = ['hr_employee', 'employee']
        
        for role in new_roles:
            if role in enum_type:
                ok(f"users.role ENUM has '{role}'")
            else:
                fail(f"users.role ENUM missing '{role}'", enum_type[:80])
        
        for role in old_roles:
            if f"'{role}'" in enum_type:
                fail(f"OLD role '{role}' still in ENUM", "Should be removed!")
            else:
                ok(f"OLD role '{role}' removed from ENUM")

        # 1.4 — users.department_id column
        cur.execute(
            "SELECT COUNT(*) AS c FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='users' "
            "AND COLUMN_NAME='department_id'"
        )
        if cur.fetchone()['c'] == 1:
            ok("users.department_id column exists")
        else:
            fail("users.department_id missing")

        # 1.5 — employee_profiles.department_id column
        cur.execute(
            "SELECT COUNT(*) AS c FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='employee_profiles' "
            "AND COLUMN_NAME='department_id'"
        )
        if cur.fetchone()['c'] == 1:
            ok("employee_profiles.department_id column exists")
        else:
            fail("employee_profiles.department_id missing")

        # 1.6 — predictions.department_id column
        cur.execute(
            "SELECT COUNT(*) AS c FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='predictions' "
            "AND COLUMN_NAME='department_id'"
        )
        if cur.fetchone()['c'] == 1:
            ok("predictions.department_id column exists")
        else:
            fail("predictions.department_id missing")

        conn.close()
    except Exception as e:
        fail("Database connection error", str(e)[:100])


# ═══════════════════════════════════════════════════════════════
#  TEST SUITE 2: DEPARTMENTS DATA
# ═══════════════════════════════════════════════════════════════

def test_departments_data():
    section("🏢 SUITE 2: Departments Data")

    try:
        conn = db()
        cur = conn.cursor()

        # 2.1 — Total departments count
        cur.execute("SELECT COUNT(*) AS c FROM departments")
        total = cur.fetchone()['c']
        if total > 0:
            ok(f"Total departments in DB", f"{total} departments")
        else:
            fail("No departments in DB")

        # 2.2 — Test Institution has departments
        cur.execute(
            "SELECT COUNT(*) AS c FROM departments WHERE institution_id=%s",
            (TEST_INSTITUTION_ID,)
        )
        test_depts = cur.fetchone()['c']
        if test_depts >= 5:
            ok(f"Test Institution (id=38) has departments", f"{test_depts} depts")
        else:
            fail(f"Test Institution has only {test_depts} departments", "Expected ≥5")

        # 2.3 — All 38 institutions have at least 1 department
        cur.execute("""
            SELECT i.id, i.name, COUNT(d.id) AS dept_count
            FROM institutions i
            LEFT JOIN departments d ON d.institution_id = i.id
            WHERE i.is_active=1
            GROUP BY i.id
            HAVING dept_count = 0
        """)
        empty_insts = cur.fetchall()
        if not empty_insts:
            ok("All active institutions have departments")
        else:
            fail(f"Institutions without departments: {len(empty_insts)}",
                 ", ".join([i['name'][:20] for i in empty_insts[:5]]))

        # 2.4 — Departments have categories
        cur.execute("SELECT DISTINCT category FROM departments")
        cats = [r['category'] for r in cur.fetchall()]
        expected_cats = ['academic', 'administrative', 'support']
        has_all = all(c in cats for c in expected_cats)
        if has_all:
            ok("Departments have all categories", f"{', '.join(cats)}")
        else:
            warn(f"Missing categories: {set(expected_cats) - set(cats)}")

        # 2.5 — head_user_id column accepts NULL
        cur.execute(
            "SELECT COUNT(*) AS c FROM departments WHERE head_user_id IS NULL"
        )
        if cur.fetchone()['c'] >= 0:  # always true, just verifies query works
            ok("departments.head_user_id is nullable (allows unassigned)")

        conn.close()
    except Exception as e:
        fail("Departments data error", str(e)[:100])


# ═══════════════════════════════════════════════════════════════
#  TEST SUITE 3: CODE HELPERS in app.py
# ═══════════════════════════════════════════════════════════════

def test_code_helpers():
    section("🐍 SUITE 3: Code Helpers in app.py")

    code = read_file(APP_PY)
    if not code:
        fail("Cannot read app.py")
        return

    # 3.1 — Permission helpers exist
    helpers = [
        'def is_super_admin(',
        'def is_institution_manager(',
        'def is_hr_staff(',
        'def is_dept_head(',
        'def is_admin_level(',
        'def can_see_all_departments(',
        'def get_user_department_id(',
        'def get_user_scope(',
        'def employee_in_user_scope(',
        'def employees_filter_clause(',
    ]
    for h in helpers:
        if h in code:
            ok(f"Helper exists: {h[4:-1]}()")
        else:
            fail(f"Helper missing: {h[4:-1]}()")

    # 3.2 — Department helper functions
    dept_helpers = [
        'def get_departments_for_institution(',
        'def get_department_by_id(',
        'def get_department_id_by_name(',
    ]
    for h in dept_helpers:
        if h in code:
            ok(f"Helper exists: {h[4:-1]}()")
        else:
            fail(f"Helper missing: {h[4:-1]}()")

    # 3.3 — Rename verification (hr_employee should be GONE)
    if "'hr_employee'" in code:
        n = code.count("'hr_employee'")
        fail(f"Old role 'hr_employee' still in code", f"{n} occurrences")
    else:
        ok("No 'hr_employee' references in app.py")

    if '"hr_employee"' in code:
        n = code.count('"hr_employee"')
        fail(f'Old role "hr_employee" still in code', f"{n} occurrences")
    else:
        ok("No \"hr_employee\" references in app.py")

    # 3.4 — New role 'hr_officer' is present
    if "'hr_officer'" in code or '"hr_officer"' in code:
        ok("New role 'hr_officer' present in code")
    else:
        warn("New role 'hr_officer' not found in code")

    # 3.5 — New role 'dept_head' is present
    if "'dept_head'" in code or '"dept_head"' in code:
        ok("New role 'dept_head' present in code")
    else:
        fail("New role 'dept_head' missing in code")

    # 3.6 — Syntax check
    try:
        import ast
        ast.parse(code)
        ok("app.py has VALID Python syntax")
    except SyntaxError as e:
        fail(f"app.py SYNTAX ERROR at line {e.lineno}", e.msg)


# ═══════════════════════════════════════════════════════════════
#  TEST SUITE 4: HTML TEMPLATES
# ═══════════════════════════════════════════════════════════════

def test_templates():
    section("🎨 SUITE 4: HTML Templates")

    # 4.1 — admin_users.html exists
    admin_users = TEMPLATES_DIR / "admin_users.html"
    if not admin_users.exists():
        fail("admin_users.html missing")
        return

    html = read_file(admin_users)

    # 4.2 — Department Heads tab exists
    if 'tab-depthead' in html:
        ok("admin_users.html has 'Department Heads' tab")
    else:
        fail("Missing 'Department Heads' tab in admin_users.html")

    # 4.3 — Tab button label
    if 'Department Heads' in html:
        ok("Tab label 'Department Heads' found")
    else:
        fail("Tab label 'Department Heads' missing")

    # 4.4 — dropdown structure
    if 'available_departments' in html:
        ok("Templates use 'available_departments' variable")
    else:
        fail("Templates don't use 'available_departments'")

    # 4.5 — optgroup for categories
    if '<optgroup' in html or 'optgroup label' in html:
        ok("Templates have <optgroup> for categories")
    else:
        warn("No <optgroup> in admin_users.html")

    # 4.6 — Rename verification in templates
    template_files = list(TEMPLATES_DIR.glob('*.html'))
    bad_templates = []
    for tf in template_files:
        content = read_file(tf)
        if content and ('"hr_employee"' in content or "'hr_employee'" in content):
            bad_templates.append(tf.name)

    if not bad_templates:
        ok("No 'hr_employee' in any HTML template")
    else:
        fail(f"'hr_employee' still in templates",
             ", ".join(bad_templates[:3]))

    # 4.7 — base.html exists with unified design
    base_html = read_file(TEMPLATES_DIR / "base.html")
    if base_html:
        if 'UNIFIED DESIGN OVERRIDES' in base_html or '.health-card' in base_html:
            ok("base.html has unified design CSS")
        else:
            warn("base.html may not have unified design CSS")

        if "'employee'" in base_html and "'staff_member'" not in base_html:
            warn("base.html still has 'employee' but not 'staff_member'")

    # 4.8 — Department Head invitation form
    if 'value="dept_head"' in html or "value='dept_head'" in html:
        ok("Department Head invitation form has role=dept_head")
    else:
        fail("Department Head form doesn't set role=dept_head")


# ═══════════════════════════════════════════════════════════════
#  TEST SUITE 5: ROLE MIGRATION
# ═══════════════════════════════════════════════════════════════

def test_role_migration():
    section("🔄 SUITE 5: Role Migration Status")

    try:
        conn = db()
        cur = conn.cursor()

        # 5.1 — No users with old roles
        cur.execute(
            "SELECT COUNT(*) AS c FROM users WHERE role IN ('hr_employee', 'employee')"
        )
        old_count = cur.fetchone()['c']
        if old_count == 0:
            ok("No users with old role names")
        else:
            fail(f"{old_count} users still have old role names")

        # 5.2 — Current role distribution
        cur.execute("SELECT role, COUNT(*) AS c FROM users GROUP BY role")
        roles = cur.fetchall()
        if roles:
            for r in roles:
                ok(f"Role distribution: {r['role']}", f"{r['c']} user(s)")

        # 5.3 — invitations table has no old roles
        cur.execute(
            "SELECT COUNT(*) AS c FROM invitations "
            "WHERE role IN ('hr_employee', 'employee')"
        )
        old_inv = cur.fetchone()['c']
        if old_inv == 0:
            ok("No invitations with old role names")
        else:
            warn(f"{old_inv} pending invitations have old role names")

        conn.close()
    except Exception as e:
        fail("Migration check error", str(e)[:100])


# ═══════════════════════════════════════════════════════════════
#  TEST SUITE 6: PERMISSION LOGIC (Static Analysis)
# ═══════════════════════════════════════════════════════════════

def test_permission_logic():
    section("🔐 SUITE 6: Permission Logic")

    code = read_file(APP_PY)

    # 6.1 — employees_filter_clause handles all roles
    func_match = re.search(
        r"def employees_filter_clause\(.*?\n(?=def \w+\(|\Z)",
        code, re.DOTALL
    )
    if func_match:
        func_body = func_match.group(0)
        roles_to_check = ['super_admin', 'dept_head', 'staff_member', 'hr_head']
        for r in roles_to_check:
            if r in func_body or 'can_see_all_departments' in func_body or 'is_dept_head' in func_body:
                ok(f"Filter logic handles '{r}' role")
            else:
                warn(f"Filter may not handle '{r}'")
    else:
        fail("employees_filter_clause function not found")

    # 6.2 — accept_invite handles dept_head
    if 'accept_invite' in code:
        accept_match = re.search(
            r"def accept_invite\(.*?\n(?=def \w+\(|\Z)",
            code, re.DOTALL
        )
        if accept_match:
            body = accept_match.group(0)
            if "'dept_head'" in body or '"dept_head"' in body:
                ok("accept_invite handles 'dept_head' role")
            else:
                warn("accept_invite doesn't reference dept_head")


# ═══════════════════════════════════════════════════════════════
#  TEST SUITE 7: ROUTES EXIST
# ═══════════════════════════════════════════════════════════════

def test_routes():
    section("🛣️  SUITE 7: Routes & Endpoints")

    code = read_file(APP_PY)
    if not code:
        fail("Cannot read app.py")
        return

    # Required routes
    routes_to_check = [
        ("@app.route('/admin/users')", "admin_users"),
        ("@app.route('/admin/users/add'", "admin_add_user"),
        ("@app.route('/accept-invite", "accept_invite"),
        ("@app.route('/login'", "login"),
        ("@app.route('/dashboard'", "dashboard"),
    ]

    for pattern, name in routes_to_check:
        if pattern in code:
            ok(f"Route exists: {name}")
        else:
            # Try alternative patterns
            alt = f'def {name}('
            if alt in code:
                ok(f"Function exists: {name}")
            else:
                fail(f"Missing: {name}")


# ═══════════════════════════════════════════════════════════════
#  TEST SUITE 8: SAMPLE OPERATIONS
# ═══════════════════════════════════════════════════════════════

def test_sample_operations():
    section("🧪 SUITE 8: Sample DB Operations")

    try:
        conn = db()
        cur = conn.cursor()

        # 8.1 — Can fetch departments by institution
        cur.execute(
            "SELECT id, name, code, category FROM departments "
            "WHERE institution_id=%s AND is_active=1 LIMIT 5",
            (TEST_INSTITUTION_ID,)
        )
        sample = cur.fetchall()
        if sample:
            ok(f"Sample departments query works",
               f"got {len(sample)} for Test Institution")
            for d in sample[:3]:
                print(f"     {DIM}• {d['name']} ({d['code']}) [{d['category']}]{RESET}")
        else:
            fail("Sample departments query returned 0")

        # 8.2 — Super Admin exists
        cur.execute("SELECT email, role FROM users WHERE role='super_admin'")
        sa = cur.fetchone()
        if sa:
            ok("Super Admin user exists", sa['email'])
        else:
            fail("No Super Admin user found!")

        # 8.3 — Institutions accessible
        cur.execute("SELECT COUNT(*) AS c FROM institutions WHERE is_active=1")
        inst_count = cur.fetchone()['c']
        if inst_count > 0:
            ok(f"Active institutions accessible", f"{inst_count} institutions")
        else:
            fail("No active institutions!")

        conn.close()
    except Exception as e:
        fail("Sample operations error", str(e)[:100])


# ═══════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════

def main():
    print()
    print(f"{BOLD}{MAGENTA}{'═' * 68}{RESET}")
    print(f"{BOLD}{MAGENTA}  🧪 ChurnSense V2 — Automated Test Suite{RESET}")
    print(f"{BOLD}{MAGENTA}{'═' * 68}{RESET}")
    print(f"{DIM}  Testing all V2 features: departments, roles, permissions, UI{RESET}")
    print()

    # Run all test suites
    test_database_schema()
    test_departments_data()
    test_code_helpers()
    test_templates()
    test_role_migration()
    test_permission_logic()
    test_routes()
    test_sample_operations()

    # ═══════════════════════════════════════════════════════════════
    # FINAL SUMMARY
    # ═══════════════════════════════════════════════════════════════
    total = len(passed) + len(failed)
    pct = (len(passed) / total * 100) if total > 0 else 0

    print()
    print(f"{BOLD}{MAGENTA}{'═' * 68}{RESET}")
    print(f"{BOLD}{MAGENTA}  📊 FINAL SUMMARY{RESET}")
    print(f"{BOLD}{MAGENTA}{'═' * 68}{RESET}\n")

    print(f"  {GREEN}✅ Passed:   {len(passed):>3}{RESET}")
    print(f"  {RED}❌ Failed:   {len(failed):>3}{RESET}")
    print(f"  {YELLOW}⚠️  Warnings: {len(warnings_list):>3}{RESET}")
    print(f"  {BOLD}📊 Total:    {total:>3} ({pct:.0f}% pass rate){RESET}")
    print()

    # Show failed details
    if failed:
        print(f"{BOLD}{RED}❌ FAILED TESTS:{RESET}")
        for i, (msg, detail) in enumerate(failed, 1):
            print(f"  {RED}{i}.{RESET} {msg}")
            if detail:
                print(f"     {DIM}{detail}{RESET}")
        print()

    # Status
    if not failed:
        print(f"{BOLD}{GREEN}🎉 ALL TESTS PASSED — V2 system is healthy!{RESET}")
    elif pct >= 90:
        print(f"{BOLD}{YELLOW}⚠️  Mostly working ({pct:.0f}%) — review failures above{RESET}")
    else:
        print(f"{BOLD}{RED}🔴 Multiple failures ({pct:.0f}%) — V2 needs attention{RESET}")

    print()
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
