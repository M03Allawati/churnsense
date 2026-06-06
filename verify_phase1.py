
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
