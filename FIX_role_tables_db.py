"""
🎯 FIX Part 2: Create hr_employees table + backfill all existing users
========================================================================
1. Creates `hr_employees` table if missing
2. Backfills institution_managers from users (role='institution_manager')
3. Backfills hr_heads from users (role='hr_head')
4. Backfills hr_employees from users (role='hr_employee')
"""
import os
import sys
import pymysql
import pymysql.cursors

DB_CONFIG = {
    'host'       : '127.0.0.1',
    'port'       : 3307,
    'user'       : 'churn_user',
    'password'   : os.getenv('DB_PASS',''),
    'db'         : 'churn_db',
    'charset'    : 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit' : True,
}

print("\n" + "="*65)
print("  🎯 CHURNSENSE — ROLE TABLES SETUP + BACKFILL")
print("="*65 + "\n")

try:
    conn = pymysql.connect(**DB_CONFIG)
    cur = conn.cursor()

    # ══════════════════════════════════════════════
    # STEP 1: Create hr_employees table if missing
    # ══════════════════════════════════════════════
    print("🔨 Step 1: Creating hr_employees table ...")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS hr_employees (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            user_id         INT NOT NULL,
            institution_id  INT NOT NULL,
            full_name       VARCHAR(255) NOT NULL,
            email           VARCHAR(255) NOT NULL,
            department      VARCHAR(100) DEFAULT '',
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uk_user (user_id),
            UNIQUE KEY uk_email (email),
            INDEX idx_institution (institution_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (institution_id) REFERENCES institutions(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)
    print("  ✅ hr_employees table ready")

    # ══════════════════════════════════════════════
    # STEP 2: Backfill institution_managers
    # ══════════════════════════════════════════════
    print("\n📋 Step 2: Backfilling institution_managers ...")
    cur.execute("""
        INSERT IGNORE INTO institution_managers (user_id, institution_id, full_name, email)
        SELECT id, institution_id, full_name, email
        FROM users
        WHERE role = 'institution_manager' AND is_active = 1
    """)
    print(f"  ✅ institution_managers: inserted {cur.rowcount} record(s)")

    # ══════════════════════════════════════════════
    # STEP 3: Backfill hr_heads
    # ══════════════════════════════════════════════
    print("\n📋 Step 3: Backfilling hr_heads ...")
    cur.execute("""
        INSERT IGNORE INTO hr_heads (user_id, institution_id, full_name, email, department)
        SELECT id, institution_id, full_name, email, COALESCE(department, '')
        FROM users
        WHERE role = 'hr_head' AND is_active = 1
    """)
    print(f"  ✅ hr_heads: inserted {cur.rowcount} record(s)")

    # ══════════════════════════════════════════════
    # STEP 4: Backfill hr_employees
    # ══════════════════════════════════════════════
    print("\n📋 Step 4: Backfilling hr_employees ...")
    cur.execute("""
        INSERT IGNORE INTO hr_employees (user_id, institution_id, full_name, email, department)
        SELECT id, institution_id, full_name, email, COALESCE(department, '')
        FROM users
        WHERE role = 'hr_employee' AND is_active = 1
    """)
    print(f"  ✅ hr_employees: inserted {cur.rowcount} record(s)")

    # ══════════════════════════════════════════════
    # STEP 5: Verify counts
    # ══════════════════════════════════════════════
    print("\n📊 Step 5: Verification ...")

    cur.execute("SELECT COUNT(*) AS c FROM users WHERE role='institution_manager' AND is_active=1")
    um = cur.fetchone()['c']
    cur.execute("SELECT COUNT(*) AS c FROM institution_managers")
    im = cur.fetchone()['c']
    print(f"  institution_manager users (active): {um}")
    print(f"  institution_managers table rows:    {im}")

    cur.execute("SELECT COUNT(*) AS c FROM users WHERE role='hr_head' AND is_active=1")
    uh = cur.fetchone()['c']
    cur.execute("SELECT COUNT(*) AS c FROM hr_heads")
    hh = cur.fetchone()['c']
    print(f"  hr_head users (active):             {uh}")
    print(f"  hr_heads table rows:                {hh}")

    cur.execute("SELECT COUNT(*) AS c FROM users WHERE role='hr_employee' AND is_active=1")
    ue = cur.fetchone()['c']
    cur.execute("SELECT COUNT(*) AS c FROM hr_employees")
    he = cur.fetchone()['c']
    print(f"  hr_employee users (active):         {ue}")
    print(f"  hr_employees table rows:            {he}")

    cur.close()
    conn.close()

    print("\n" + "="*65)
    print("  ✅ DONE — All users synced to their role tables")
    print("="*65 + "\n")
    print("From now on, every new user will be saved in BOTH:")
    print("  • users table (central RBAC)")
    print("  • Their role-specific table (institution_managers/hr_heads/hr_employees)")
    print()

except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
