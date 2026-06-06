"""
🧹 CLEANUP ORPHAN RECORDS
==========================
Removes leftover records that prevent re-registration with deleted emails.

If you have a deleted user but the email still shows "already registered",
run this script to clean up the orphan records.

USAGE:
    cd "/Users/mohsinallawati/Documents/CHURN copy 2/web"
    python3 cleanup_orphan_records.py

Or with a specific email to clean only that one:
    python3 cleanup_orphan_records.py user@example.com
"""
import os
import sys
import pymysql
import pymysql.cursors

os.chdir(os.path.dirname(os.path.abspath(__file__)))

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
print("  🧹 CHURNSENSE — ORPHAN RECORDS CLEANUP")
print("="*65 + "\n")

try:
    conn = pymysql.connect(**DB_CONFIG)
    cur = conn.cursor()

    # Determine target
    target_email = sys.argv[1].strip().lower() if len(sys.argv) > 1 else None

    if target_email:
        print(f"🎯 Targeting email: {target_email}\n")

        # Get all user_ids that match this email (shouldn't exist but check anyway)
        cur.execute("SELECT id FROM users WHERE email=%s", (target_email,))
        users = cur.fetchall()
        if users:
            print(f"⚠️  User still exists in users table — will NOT delete.")
            print(f"   Use the Admin panel to delete the user first, OR set is_active=0:")
            resp = input(f"\n   Do you want to FORCE delete user {target_email}? (yes/no): ")
            if resp.lower() == 'yes':
                for u in users:
                    cur.execute("DELETE FROM users WHERE id=%s", (u['id'],))
                print(f"✅ Deleted {len(users)} user(s)")
            else:
                print(f"   Skipped user deletion. Will clean orphan records only.")

        # Clean orphan records for this email
        queries = [
            ("registration_requests", "DELETE FROM registration_requests WHERE email=%s"),
            ("personal_secret_codes", "DELETE FROM personal_secret_codes WHERE email=%s"),
            ("otp_codes",             "DELETE FROM otp_codes WHERE email=%s"),
            ("institution_managers",  "DELETE FROM institution_managers WHERE email=%s"),
            ("hr_heads",              "DELETE FROM hr_heads WHERE email=%s"),
        ]
        total = 0
        for table, sql in queries:
            cur.execute(sql, (target_email,))
            n = cur.rowcount
            if n > 0:
                print(f"  ✅ {table}: removed {n} record(s)")
                total += n

        print(f"\n✅ Cleanup complete — removed {total} orphan records for {target_email}")
    else:
        # Clean ALL orphan records (records not linked to any active user)
        print("🧹 Cleaning ALL orphan records across the system ...\n")

        # 1. registration_requests where user already exists as active or doesn't exist at all
        cur.execute("""
            DELETE rr FROM registration_requests rr
            LEFT JOIN users u ON u.email = rr.email AND u.is_active = 1
            WHERE rr.status IN ('rejected') OR u.id IS NULL
        """)
        print(f"  ✅ registration_requests (rejected/orphan): {cur.rowcount}")

        # 2. OTP codes with no linked user
        cur.execute("""
            DELETE oc FROM otp_codes oc
            LEFT JOIN users u ON u.id = oc.user_id
            WHERE u.id IS NULL OR oc.expires_at < NOW()
        """)
        print(f"  ✅ otp_codes (expired/orphan): {cur.rowcount}")

        # 3. personal_secret_codes that are revoked/used/expired
        cur.execute("""
            DELETE FROM personal_secret_codes
            WHERE revoked=1 OR used=1 OR expires_at < NOW()
        """)
        print(f"  ✅ personal_secret_codes (used/expired): {cur.rowcount}")

        # 4. institution_managers not linked to an active user
        cur.execute("""
            DELETE im FROM institution_managers im
            LEFT JOIN users u ON u.email = im.email AND u.is_active = 1
            WHERE u.id IS NULL
        """)
        print(f"  ✅ institution_managers (orphan): {cur.rowcount}")

        # 5. hr_heads not linked to an active user
        cur.execute("""
            DELETE hh FROM hr_heads hh
            LEFT JOIN users u ON u.email = hh.email AND u.is_active = 1
            WHERE u.id IS NULL
        """)
        print(f"  ✅ hr_heads (orphan): {cur.rowcount}")

        print(f"\n✅ Full cleanup complete")

    cur.close()
    conn.close()

    print("\n" + "="*65)
    print("  ✅ DONE — You can now re-register with previously-deleted emails")
    print("="*65 + "\n")

except Exception as e:
    print(f"\n❌ ERROR: {e}")
    print("\nIs Docker MySQL running?")
    print("  → docker start churn_mysql")
    sys.exit(1)
