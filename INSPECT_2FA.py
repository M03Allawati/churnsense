"""
═══════════════════════════════════════════════════════════════
INSPECT 2FA + DISABLE FOR TEST USER
═══════════════════════════════════════════════════════════════
"""
import os, subprocess, re

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")

print("="*70)
print("🔍 2FA INSPECTOR")
print("="*70)

# Step 1: Check users table for 2FA-related columns
print("\n[1/3] Checking users table schema for 2FA columns ...")
result = subprocess.run([
    "docker", "exec", "churn_mysql_v2",
    "mysql", "-uroot", "-proot1234", "churn_db_v2",
    "-e", "DESCRIBE users;"
], capture_output=True, text=True)

twofa_cols = []
for line in result.stdout.split('\n'):
    line_lower = line.lower()
    if any(kw in line_lower for kw in ['2fa', 'otp', 'two_factor', 'twofactor', 'verify', 'mfa']):
        print(f"   Found: {line.strip()}")
        col = line.split('\t')[0] if '\t' in line else line.split()[0]
        twofa_cols.append(col)

if not twofa_cols:
    print("   No obvious 2FA columns found")

# Step 2: Check app.py for verify-otp route logic
print("\n[2/3] Searching app.py for OTP/2FA logic ...")
with open('app.py') as f: code = f.read()

# Find verify-otp route
otp_route = re.search(r"@app\.route\(['\"](/verify-otp)['\"].*?\n(.*?)(?=\n@app\.route|\Z)", code, re.DOTALL)
if otp_route:
    body = otp_route.group(2)[:800]
    print(f"   Found /verify-otp route")
    print(f"   Body preview:")
    for line in body.split('\n')[:30]:
        print(f"      {line}")

# Find login route to understand condition
login_route = re.search(r"@app\.route\(['\"](/login)['\"].*?\n(.*?)(?=\n@app\.route|\Z)", code, re.DOTALL)
if login_route:
    body = login_route.group(2)
    print(f"\n   Found /login route — checking 2FA logic ...")
    if 'verify-otp' in body or 'pending_2fa' in body:
        # Extract the relevant condition
        for line in body.split('\n'):
            if 'verify' in line.lower() or '2fa' in line.lower() or 'otp' in line.lower():
                print(f"      {line.strip()}")

# Step 3: Check institution settings
print("\n[3/3] Checking institutions table for 2FA setting ...")
result = subprocess.run([
    "docker", "exec", "churn_mysql_v2",
    "mysql", "-uroot", "-proot1234", "churn_db_v2",
    "-e", "DESCRIBE institutions;"
], capture_output=True, text=True)

for line in result.stdout.split('\n'):
    if '2fa' in line.lower() or 'mfa' in line.lower() or 'two_factor' in line.lower():
        print(f"   Found: {line.strip()}")

# Look for global 2FA flag
print("\n[Search] Looking for 2FA enable/disable logic in code ...")
patterns = [
    r"require_2fa",
    r"two_factor_enabled",
    r"otp_enabled",
    r"is_2fa_enabled",
    r"pending_2fa",
    r"force_2fa",
]
for p in patterns:
    matches = re.findall(p, code, re.IGNORECASE)
    if matches:
        print(f"   '{p}' found {len(matches)} times")

print("\n" + "="*70)
print("RECOMMENDED FIX:")
print("="*70)
print("""
Based on the 'pending_2fa_user_id' in session, the system stores 2FA state
in session BUT it must be configurable per user or institution.

Try these SQL fixes in order:

# Try 1: Check for 2fa column and disable
docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e \\
  "SHOW COLUMNS FROM users LIKE '%2fa%'; SHOW COLUMNS FROM users LIKE '%otp%';"

# Try 2: If column exists, disable it
docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e \\
  "UPDATE users SET two_factor_enabled=0 WHERE email='flowerallawati3@gmail.com';"
""")
