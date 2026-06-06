"""
🎯 PHASE 1 FULL SETUP — All-in-one (logical, automatic)
=========================================================================
This script does EVERYTHING needed for Phase 1 in one run:

1. Applies Phase 1 code changes (routes + templates + sidebar)
2. Runs DB migration (creates employee_profiles table)
3. Seeds sample employees (so you can test immediately)
4. Verifies everything is in place
5. Prints a ready-to-use test plan

After running this ONCE, just restart Flask and start testing.

Run from CHURN copy 3/web folder:
    python3 PHASE1_FULL_SETUP.py
"""
import os, sys, shutil, ast, re, subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*72)
print("  🎯 PHASE 1 FULL SETUP — Automatic and logical")
print("="*72)
print()

if not APP_PY.exists():
    print("❌ app.py not found! Run from web/ folder")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# Run the original PHASE1_EMPLOYEE_PROFILE.py if it exists
# Otherwise, do everything inline
# ═══════════════════════════════════════════════════════════════

phase1_script = SCRIPT_DIR / "PHASE1_EMPLOYEE_PROFILE.py"

print("STEP 1: Apply Phase 1 code changes")
print("─" * 72)

if phase1_script.exists():
    print(f"  Found {phase1_script.name} — executing it ...")
    result = subprocess.run([sys.executable, str(phase1_script)], capture_output=True, text=True)
    print(result.stdout[-1500:] if result.stdout else "")
    if result.returncode != 0:
        print(f"  ❌ Phase 1 script failed: {result.stderr[:500]}")
        sys.exit(1)
else:
    print(f"  ❌ {phase1_script.name} not found in this folder!")
    print(f"     Please download PHASE1_EMPLOYEE_PROFILE.py first.")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# STEP 2: Run migration
# ═══════════════════════════════════════════════════════════════
print()
print("STEP 2: Run DB migration")
print("─" * 72)

migration_script = SCRIPT_DIR / "run_migration_phase1.py"
if migration_script.exists():
    result = subprocess.run([sys.executable, str(migration_script)], capture_output=True, text=True)
    print(result.stdout if result.stdout else "")
    if result.returncode != 0:
        print(f"  ⚠️  Migration: {result.stderr[:300]}")
else:
    print(f"  ⚠️  {migration_script.name} not found — Phase 1 may not have run")

# ═══════════════════════════════════════════════════════════════
# STEP 3: Seed sample employees
# ═══════════════════════════════════════════════════════════════
print()
print("STEP 3: Seed sample employees (3 test records)")
print("─" * 72)

seed_runner = '''
import os, sys
import pymysql

DB_CONFIG = {
    'host'       : os.environ.get('DB_HOST', '127.0.0.1'),
    'port'       : int(os.environ.get('DB_PORT', 3308)),
    'user'       : os.environ.get('DB_USER', 'churn_user'),
    'password'   : os.environ.get('DB_PASS', os.getenv('DB_PASS','')),
    'db'         : os.environ.get('DB_NAME', 'churn_db_v2'),
    'charset'    : 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit' : True,
}

conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        # Check if table exists
        cur.execute("SHOW TABLES LIKE 'employee_profiles'")
        if not cur.fetchone():
            print("  ❌ employee_profiles table does not exist! Migration failed.")
            sys.exit(1)

        # Find institution 38 (where test users live)
        cur.execute("SELECT id, name FROM institutions WHERE id = 38 OR is_active = 1 ORDER BY id LIMIT 1")
        inst = cur.fetchone()
        if not inst:
            print("  ❌ No institutions in DB. Cannot seed employees.")
            sys.exit(1)
        iid = inst["id"]
        print(f"  Using institution: {inst['name']} (id={iid})")

        # Find a manager/head as supervisor
        cur.execute("""
            SELECT id, full_name FROM users
            WHERE institution_id = %s AND role IN ('institution_manager','hr_head')
            AND is_active = 1 LIMIT 1
        """, (iid,))
        sup = cur.fetchone()
        sup_id = sup["id"] if sup else None
        if sup:
            print(f"  Using supervisor: {sup['full_name']} (id={sup_id})")
        else:
            print(f"  No supervisor found - leaving NULL")

        # Find created_by (super_admin or any user)
        cur.execute("SELECT id FROM users WHERE role = 'super_admin' LIMIT 1")
        sa = cur.fetchone()
        created_by = sa["id"] if sa else None

        # Sample employees
        samples = [
            {
                "code": "EMP-001", "name": "Ahmed Al-Balushi",
                "email": "ahmed@squ.edu.om", "phone": "+96891234567",
                "dept": "Computing", "cat": "academic", "subtype": "Lecturer",
                "doe": "2020-09-01", "years": 5, "salary": 8500.00, "age": 35,
            },
            {
                "code": "EMP-002", "name": "Fatma Al-Riyami",
                "email": "fatma@squ.edu.om", "phone": "+96891234568",
                "dept": "Computing", "cat": "academic", "subtype": "Senior Lecturer",
                "doe": "2015-09-01", "years": 10, "salary": 12500.00, "age": 42,
            },
            {
                "code": "ADM-001", "name": "Said Al-Habsi",
                "email": "said@squ.edu.om", "phone": "+96891234569",
                "dept": "HR", "cat": "administrative", "subtype": "HR Officer",
                "doe": "2022-01-15", "years": 3, "salary": 5500.00, "age": 30,
            },
            {
                "code": "SUP-001", "name": "Maryam Al-Kindi",
                "email": "maryam@squ.edu.om", "phone": "+96891234570",
                "dept": "IT", "cat": "support", "subtype": "IT Technician",
                "doe": "2023-06-01", "years": 2, "salary": 3800.00, "age": 26,
            },
        ]

        for s in samples:
            # Check if already exists
            cur.execute(
                "SELECT id FROM employee_profiles WHERE institution_id=%s AND employee_code=%s",
                (iid, s["code"])
            )
            if cur.fetchone():
                print(f"  ℹ️  {s['code']} already exists, skipping")
                continue

            cur.execute("""
                INSERT INTO employee_profiles
                (institution_id, employee_code, full_name, email, phone,
                 department, job_category, job_subtype,
                 date_of_employment, years_at_company, salary, age,
                 supervisor_id, created_by)
                VALUES (%s,%s,%s,%s,%s, %s,%s,%s, %s,%s,%s,%s, %s,%s)
            """, (iid, s["code"], s["name"], s["email"], s["phone"],
                  s["dept"], s["cat"], s["subtype"],
                  s["doe"], s["years"], s["salary"], s["age"],
                  sup_id, created_by))
            print(f"  ✅ Added: {s['code']} - {s['name']} ({s['cat']})")
finally:
    conn.close()

print()
print("Seed complete!")
'''

seed_path = SCRIPT_DIR / "seed_employees_phase1.py"
with open(seed_path, 'w') as f:
    f.write(seed_runner)

result = subprocess.run([sys.executable, str(seed_path)], capture_output=True, text=True)
print(result.stdout if result.stdout else "")
if result.stderr:
    print(f"  stderr: {result.stderr[:500]}")

# ═══════════════════════════════════════════════════════════════
# STEP 4: Verify everything
# ═══════════════════════════════════════════════════════════════
print()
print("STEP 4: Verify setup")
print("─" * 72)

verify_runner = '''
import os, pymysql
DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
}
conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        # Check table exists
        cur.execute("SHOW TABLES LIKE 'employee_profiles'")
        table_ok = cur.fetchone() is not None
        # Check column on predictions
        cur.execute("""SELECT COUNT(*) AS cnt FROM information_schema.COLUMNS
                       WHERE TABLE_SCHEMA = 'churn_db_v2'
                       AND TABLE_NAME = 'predictions'
                       AND COLUMN_NAME = 'employee_profile_id'""")
        col_ok = cur.fetchone()["cnt"] == 1
        # Count employees
        cur.execute("SELECT COUNT(*) AS cnt FROM employee_profiles WHERE is_active = 1")
        emp_count = cur.fetchone()["cnt"]

        print(f"  Table employee_profiles exists:           {'OK' if table_ok else 'MISSING'}")
        print(f"  Column predictions.employee_profile_id:   {'OK' if col_ok else 'MISSING'}")
        print(f"  Active employee profiles:                 {emp_count}")
finally:
    conn.close()
'''

verify_path = SCRIPT_DIR / "verify_phase1.py"
with open(verify_path, 'w') as f:
    f.write(verify_runner)

result = subprocess.run([sys.executable, str(verify_path)], capture_output=True, text=True)
print(result.stdout if result.stdout else "")

# Verify code-side
with open(APP_PY) as f:
    code_content = f.read()

checks_code = [
    ("/employees route", "@app.route('/employees')" in code_content),
    ("/employees/new route", "/employees/new" in code_content),
    ("/api/employees/search", "/api/employees/search" in code_content),
    ("employee_profiles INSERT", "INSERT INTO employee_profiles" in code_content),
]
for label, ok in checks_code:
    print(f"  app.py: {label:<35s} {'OK' if ok else 'MISSING'}")

# Verify templates
for fname in ["employees.html", "employee_new.html", "employee_view.html"]:
    exists = (TEMPLATES_DIR / fname).exists()
    print(f"  template: {fname:<30s} {'OK' if exists else 'MISSING'}")

# Verify sidebar
base_html = TEMPLATES_DIR / "base.html"
if base_html.exists():
    with open(base_html) as f:
        base_content = f.read()
    sidebar_ok = "employees_list" in base_content or "/employees" in base_content
    print(f"  base.html sidebar link:                     {'OK' if sidebar_ok else 'MISSING - will be added now'}")

    # If missing, add it now manually
    if not sidebar_ok:
        # Find Predict link
        predict_pattern = re.search(
            r"(<a[^>]+href=\"\{\{\s*url_for\('predict'\)\s*\}\}\"[^>]*>.*?</a>)",
            base_content, re.DOTALL
        )
        if predict_pattern:
            predict_link = predict_pattern.group(0)
            # Build employees link by copy + modify
            emp_link = re.sub(r"url_for\('predict'\)", "url_for('employees_list')", predict_link)
            # Replace inner text/icon
            emp_link = re.sub(r'>[^<]*<', '><span style="font-size:1.1em;">👥</span> Employees<', emp_link, count=1)
            # Insert after predict link
            insert_at = predict_pattern.end()
            new_base = base_content[:insert_at] + "\n        " + emp_link + base_content[insert_at:]
            with open(base_html, 'w') as f:
                f.write(new_base)
            print(f"  ✅ Sidebar link added manually")

print()
print("="*72)
print("  🎯 PHASE 1 SETUP COMPLETE!")
print("="*72)
print("""
📋 TEST PLAN — Login and try in this order:

  LOGIN AS SUPER ADMIN (sees everything):
  ───────────────────────────────────────
    URL:      http://192.168.0.121:5002/login
    Email:    churnsense.oman@gmail.com
    Password: Admin1234!
    OTP:      check your email

  TEST 1: Verify existing /predict still works
  ────────────────────────────────────────────
    → Go to /predict
    → Should see Target Institution dropdown
    → Fill the form, click Analyse
    → Cause analysis cards should appear

  TEST 2: Visit /employees
  ─────────────────────────
    → Click "👥 Employees" in sidebar
    → If link is missing, go to: /employees directly
    → Should see 4 seeded employees:
      - EMP-001 Ahmed Al-Balushi (Academic / Lecturer)
      - EMP-002 Fatma Al-Riyami (Academic / Senior Lecturer)
      - ADM-001 Said Al-Habsi (Administrative / HR Officer)
      - SUP-001 Maryam Al-Kindi (Support / IT Technician)

  TEST 3: View an employee
  ─────────────────────────
    → Click "View" beside Ahmed
    → Profile + Prediction History (0) shown

  TEST 4: Add a new employee
  ───────────────────────────
    → /employees/new
    → Fill form, save

  TEST 5: Test AJAX API (for Phase 2)
  ────────────────────────────────────
    → Open: http://192.168.0.121:5002/api/employees/search?q=ahmed
    → Should return JSON with Ahmed's profile

🚀 Restart Flask now:
   lsof -ti:5002 | xargs kill -9 2>/dev/null; python3 app.py
""")
