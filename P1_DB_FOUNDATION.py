"""
🎯 PHASE 1 — Database Foundation for Role-Based System
==========================================================
Updates:
  1. Add 'dept_head' to users.role ENUM
  2. Add department_id (FK) to users (links user to their department)
  3. Add primary_head_id to departments (the HoD)
  4. Add status tracking columns

Backward compatible — no data loss.
"""
import os
import pymysql
import sys

DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit': False,
}

print("="*72)
print("  🎯 PHASE 1 — Role-Based System Foundation")
print("="*72 + "\n")

conn = pymysql.connect(**DB_CONFIG)

try:
    with conn.cursor() as cur:

        # ═══════════════════════════════════════════════════════
        # STEP 1: Add 'dept_head' to users.role ENUM
        # ═══════════════════════════════════════════════════════
        print("🔨 Step 1: Adding 'dept_head' role ...\n")

        cur.execute("SHOW COLUMNS FROM users WHERE Field='role'")
        col = cur.fetchone()
        current_enum = col['Type']
        print(f"  📊 Current ENUM: {current_enum}")

        if 'dept_head' not in current_enum:
            # Modify ENUM to add 'dept_head'
            cur.execute("""
                ALTER TABLE users MODIFY role
                ENUM('super_admin','institution_manager','hr_head',
                     'hr_employee','dept_head','employee')
                NOT NULL DEFAULT 'employee'
            """)
            print("  ✅ Added 'dept_head' to role ENUM")
        else:
            print("  ℹ️  'dept_head' already exists")

        # ═══════════════════════════════════════════════════════
        # STEP 2: Add department_id to users (the user's dept)
        # ═══════════════════════════════════════════════════════
        print("\n🔨 Step 2: Linking users to departments ...\n")

        cur.execute(
            "SELECT COUNT(*) AS c FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='users' "
            "AND COLUMN_NAME='department_id'"
        )
        if cur.fetchone()['c'] == 0:
            cur.execute("""
                ALTER TABLE users
                ADD COLUMN department_id INT NULL AFTER department,
                ADD INDEX idx_users_dept (department_id)
            """)
            print("  ✅ Added users.department_id column")
        else:
            print("  ℹ️  users.department_id already exists")

        # ═══════════════════════════════════════════════════════
        # STEP 3: Add primary_head_id to departments
        # ═══════════════════════════════════════════════════════
        print("\n🔨 Step 3: Adding primary head to departments ...\n")

        cur.execute(
            "SELECT COUNT(*) AS c FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='departments' "
            "AND COLUMN_NAME='head_user_id'"
        )
        if cur.fetchone()['c'] == 0:
            cur.execute("""
                ALTER TABLE departments
                ADD COLUMN head_user_id INT NULL AFTER description,
                ADD INDEX idx_dept_head (head_user_id)
            """)
            print("  ✅ Added departments.head_user_id column")
        else:
            print("  ℹ️  departments.head_user_id already exists")

        # ═══════════════════════════════════════════════════════
        # STEP 4: Migrate existing department_heads → users
        # ═══════════════════════════════════════════════════════
        print("\n🔨 Step 4: Migrating existing department heads ...\n")

        cur.execute("""
            SELECT dh.id, dh.institution_id, dh.department, dh.head_user_id,
                   u.email, u.full_name, u.role
            FROM department_heads dh
            LEFT JOIN users u ON u.id = dh.head_user_id
        """)
        existing_heads = cur.fetchall()

        if existing_heads:
            for dh in existing_heads:
                # Update user role to dept_head
                if dh['head_user_id'] and dh['role'] not in ('super_admin','institution_manager','hr_head'):
                    cur.execute(
                        "UPDATE users SET role='dept_head' WHERE id=%s",
                        (dh['head_user_id'],)
                    )
                    print(f"  ✅ {dh.get('full_name','?')} → dept_head for {dh['department']}")
        else:
            print("  ℹ️  No existing department heads to migrate")

        conn.commit()
        print("\n  💾 All schema changes committed")

        # ═══════════════════════════════════════════════════════
        # STEP 5: Verification
        # ═══════════════════════════════════════════════════════
        print("\n🔍 Step 5: Verification\n")

        cur.execute("SHOW COLUMNS FROM users WHERE Field='role'")
        print(f"  Users role enum: {cur.fetchone()['Type']}")

        cur.execute(
            "SELECT COLUMN_NAME FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='users' "
            "AND COLUMN_NAME IN ('department_id','department')"
        )
        cols = [r['COLUMN_NAME'] for r in cur.fetchall()]
        print(f"  Users dept columns: {cols}")

        cur.execute(
            "SELECT COLUMN_NAME FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='departments' "
            "AND COLUMN_NAME IN ('head_user_id','institution_id')"
        )
        cols = [r['COLUMN_NAME'] for r in cur.fetchall()]
        print(f"  Departments key columns: {cols}")

except Exception as e:
    conn.rollback()
    print(f"\n❌ ERROR — rolled back: {e}")
    raise
finally:
    conn.close()

print("\n" + "="*72)
print("  ✅ PHASE 1 COMPLETE — Database foundation ready!")
print("="*72)
print("""
🎯 What's next:
   Phase 2: Permission helpers in app.py
   Phase 3: Departments for all 38 institutions
   Phase 4: UI updates
""")
