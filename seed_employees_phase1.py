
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
