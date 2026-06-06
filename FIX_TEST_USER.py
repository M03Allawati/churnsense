"""
═══════════════════════════════════════════════════════════════
FIX TEST USER — Reset password + activate + verify login
═══════════════════════════════════════════════════════════════
"""
import os, subprocess
os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")

import sys
sys.path.insert(0, '.')

print("="*70)
print("🔧 FIX TEST USER + Verify Login")
print("="*70)

# Import app context to use werkzeug hash
from werkzeug.security import generate_password_hash
import subprocess

TEST_EMAIL = 'flowerallawati3@gmail.com'
TEST_PASS = 'Demo@2026'

# Generate proper hash
print(f"\n[1/4] Generating password hash for '{TEST_PASS}' ...")
new_hash = generate_password_hash(TEST_PASS)
print(f"   ✓ Hash: {new_hash[:50]}...")

# Update DB
print(f"\n[2/4] Updating test user in DB ...")
sql = f"""
UPDATE users 
SET password_hash='{new_hash}',
    is_active=1,
    status='active',
    hr_officer_type='operations'
WHERE email='{TEST_EMAIL}';
SELECT id, email, is_active, status, hr_officer_type FROM users WHERE email='{TEST_EMAIL}';
"""

result = subprocess.run([
    "docker", "exec", "-i", "churn_mysql_v2",
    "mysql", "-uroot", "-proot1234", "churn_db_v2"
], input=sql, capture_output=True, text=True, timeout=10)

print(result.stdout)
if result.stderr and 'Warning' not in result.stderr:
    print(f"   ⚠️ {result.stderr}")

# Verify with login attempt
print(f"\n[3/4] Testing login via requests ...")
import requests
session = requests.Session()
session.get("http://127.0.0.1:5002/login")
r = session.post("http://127.0.0.1:5002/login", data={
    'email': TEST_EMAIL,
    'password': TEST_PASS
}, allow_redirects=False)

print(f"   Login POST status: {r.status_code}")
print(f"   Location header: {r.headers.get('Location', 'none')}")
print(f"   Cookies: {dict(session.cookies)}")

if r.status_code in [302, 303]:
    print(f"   ✅ LOGIN SUCCESS - Got redirect")
elif r.status_code == 200:
    # Check if still on login page
    if 'Sign In' in r.text or 'login' in r.text.lower():
        print(f"   ❌ Still on login page - login failed")
        # Try to extract error message
        import re
        errors = re.findall(r'(error|invalid|failed|wrong)', r.text.lower())
        if errors:
            print(f"   Possible errors detected: {set(errors)}")
    else:
        print(f"   ✓ Got logged in (200 OK)")

# Visit protected page
print(f"\n[4/4] Testing protected page access ...")
r2 = session.get("http://127.0.0.1:5002/operations/records", allow_redirects=False)
print(f"   /operations/records status: {r2.status_code}")
if r2.status_code == 302:
    print(f"   Redirected to: {r2.headers.get('Location')}")
    print(f"   ❌ Not logged in (redirected to login)")
elif r2.status_code == 200:
    if 'Sign In' in r2.text:
        print(f"   ❌ Got login page despite 200")
    elif 'Employee Records' in r2.text or 'churn' in r2.text.lower():
        print(f"   ✅ Got protected page - LOGIN WORKS!")
    else:
        print(f"   ⚠️ Got something unexpected")
        print(f"   Title: {re.search(r'<title>(.*?)</title>', r2.text).group(1) if re.search(r'<title>(.*?)</title>', r2.text) else 'no title'}")

print("\n" + "="*70)
print("Done. If login now works, re-run E2E_TEST.py")
print("="*70)
