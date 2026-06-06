"""
🎯 MOVE EMPLOYEES — Move sample employees from inst 1 to inst 38
=================================================================
Simple, standalone script. No nested strings, no escape issues.

Run from CHURN copy 3/web folder:
    python3 MOVE_EMPLOYEES.py
"""
import os
import pymysql

DB_CONFIG = {
    "host":        "127.0.0.1",
    "port":        3308,
    "user":        "churn_user",
    "password":    os.getenv('DB_PASS',''),
    "db":          "churn_db_v2",
    "charset":     "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
    "autocommit":  True,
}

print("=" * 70)
print("  MOVE EMPLOYEES from inst 1 to inst 38")
print("=" * 70)
print()

conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        # Verify institution 38 exists
        cur.execute("SELECT id, name FROM institutions WHERE id = 38")
        target = cur.fetchone()

        if not target:
            print("  WARNING: Institution 38 not found.")
            print("  Available institutions:")
            cur.execute("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY id")
            for row in cur.fetchall():
                print("    id=" + str(row["id"]) + " : " + str(row["name"]))
            print()
            print("  ABORTED. Tell me which institution to use.")
            exit(1)

        print("  Target institution 38: " + str(target["name"]))
        print()

        # Count BEFORE
        cur.execute("SELECT COUNT(*) AS cnt FROM employee_profiles WHERE institution_id = 1")
        c1 = cur.fetchone()["cnt"]
        cur.execute("SELECT COUNT(*) AS cnt FROM employee_profiles WHERE institution_id = 38")
        c38 = cur.fetchone()["cnt"]
        print("  BEFORE: inst 1 has " + str(c1) + " employees, inst 38 has " + str(c38))

        # Find a supervisor in institution 38
        cur.execute(
            "SELECT id, full_name FROM users "
            "WHERE institution_id = 38 "
            "AND role IN ('institution_manager','hr_head') "
            "AND is_active = 1 LIMIT 1"
        )
        sup = cur.fetchone()
        sup_id = sup["id"] if sup else None
        if sup:
            print("  Supervisor in inst 38: " + sup["full_name"] + " (id=" + str(sup_id) + ")")

        # Move employees
        if sup_id:
            cur.execute(
                "UPDATE employee_profiles "
                "SET institution_id = 38, supervisor_id = %s "
                "WHERE institution_id = 1",
                (sup_id,)
            )
        else:
            cur.execute(
                "UPDATE employee_profiles "
                "SET institution_id = 38 "
                "WHERE institution_id = 1"
            )
        moved = cur.rowcount
        print("  MOVED " + str(moved) + " employees.")

        # Count AFTER
        cur.execute("SELECT COUNT(*) AS cnt FROM employee_profiles WHERE institution_id = 38")
        c38b = cur.fetchone()["cnt"]
        print("  AFTER:  inst 38 has " + str(c38b) + " employees.")
        print()
        print("  Employee list in inst 38:")
        cur.execute(
            "SELECT employee_code, full_name, department, job_category "
            "FROM employee_profiles WHERE institution_id = 38 ORDER BY id"
        )
        for r in cur.fetchall():
            line = "    " + r["employee_code"] + "  " + r["full_name"]
            line += "  [" + r["department"] + " / " + r["job_category"] + "]"
            print(line)

finally:
    conn.close()

print()
print("=" * 70)
print("  DONE!")
print("=" * 70)
print()
print("Test: login as Institution Manager (mo7sin2003@gmail.com)")
print("      and visit /employees - you should see the 4 sample employees.")
