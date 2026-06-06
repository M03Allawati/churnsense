"""
🚨 EMERGENCY SUPER ADMIN LOGIN
================================
Use this when you cannot receive OTP emails.

What it does:
1. Resets the Super Admin password to 'Admin1234!'
2. Generates a fresh OTP and prints it to console
3. Activates the Super Admin account

USAGE:
    cd "/Users/mohsinallawati/Documents/CHURN copy 2/web"
    python3 emergency_superadmin_login.py
"""
import os
import sys
import random
from datetime import datetime, timedelta

# Change to web directory if needed
os.chdir(os.path.dirname(os.path.abspath(__file__)))

import pymysql
import pymysql.cursors
from werkzeug.security import generate_password_hash

DB_CONFIG = {
    'host'       : os.environ.get('DB_HOST', '127.0.0.1'),
    'port'       : int(os.environ.get('DB_PORT', 3307)),
    'user'       : os.environ.get('DB_USER', 'churn_user'),
    'password'   : os.environ.get('DB_PASS', os.getenv('DB_PASS','')),
    'db'         : os.environ.get('DB_NAME', 'churn_db'),
    'charset'    : 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit' : True,
}

SUPER_ADMIN_EMAIL = 'churnsense.oman@gmail.com'
NEW_PASSWORD = 'Admin1234!'

print("\n" + "="*65)
print("  🚨 CHURNSENSE — EMERGENCY SUPER ADMIN RECOVERY")
print("="*65 + "\n")

try:
    conn = pymysql.connect(**DB_CONFIG)
    cur = conn.cursor()

    # 1. Check if super admin exists
    cur.execute("SELECT * FROM users WHERE email=%s", (SUPER_ADMIN_EMAIL,))
    user = cur.fetchone()

    if not user:
        print(f"⚠️  Super Admin not found — creating new account ...")
        pwd_hash = generate_password_hash(NEW_PASSWORD)
        cur.execute(
            """INSERT INTO users (email, password_hash, full_name, role, is_active)
               VALUES (%s, %s, 'Super Admin', 'super_admin', 1)""",
            (SUPER_ADMIN_EMAIL, pwd_hash)
        )
        cur.execute("SELECT * FROM users WHERE email=%s", (SUPER_ADMIN_EMAIL,))
        user = cur.fetchone()
        print(f"✅ Created Super Admin account")
    else:
        # 2. Reset password & activate
        pwd_hash = generate_password_hash(NEW_PASSWORD)
        cur.execute(
            "UPDATE users SET password_hash=%s, is_active=1 WHERE email=%s",
            (pwd_hash, SUPER_ADMIN_EMAIL)
        )
        print(f"✅ Super Admin password reset & account activated")

    # 3. Clear old OTPs
    cur.execute("DELETE FROM otp_codes WHERE user_id=%s", (user['id'],))
    print(f"✅ Cleared old OTP codes")

    # 4. Generate fresh OTP and insert
    otp_code = str(random.randint(100000, 999999))
    expires_at = datetime.now() + timedelta(minutes=30)  # extended to 30 min for recovery
    cur.execute(
        """INSERT INTO otp_codes (user_id, email, code, purpose, expires_at)
           VALUES (%s, %s, %s, 'login', %s)""",
        (user['id'], SUPER_ADMIN_EMAIL, otp_code, expires_at)
    )
    print(f"✅ Fresh OTP generated")

    print("\n" + "="*65)
    print("  ✅ RECOVERY SUCCESSFUL — USE THESE CREDENTIALS:")
    print("="*65)
    print(f"\n  📧 Email:    {SUPER_ADMIN_EMAIL}")
    print(f"  🔑 Password: {NEW_PASSWORD}")
    print(f"  🔐 OTP Code: {otp_code}   (valid for 30 minutes)")
    print(f"\n  ⏰ Expires:  {expires_at.strftime('%Y-%m-%d %H:%M:%S')}")
    print("\n" + "="*65)
    print("\n  📝 STEPS:")
    print("  1. Go to http://127.0.0.1:5001/login")
    print(f"  2. Enter email: {SUPER_ADMIN_EMAIL}")
    print(f"  3. Enter password: {NEW_PASSWORD}")
    print(f"  4. When asked for OTP, enter: {otp_code}")
    print("  5. You're in!\n")

    cur.close()
    conn.close()

except Exception as e:
    print(f"\n❌ ERROR: {e}")
    print("\nPossible causes:")
    print("  • Docker MySQL not running — run: docker start churn_mysql")
    print("  • Wrong DB credentials — check DB_CONFIG at the top of this file")
    sys.exit(1)
