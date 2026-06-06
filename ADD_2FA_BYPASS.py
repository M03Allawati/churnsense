"""
═══════════════════════════════════════════════════════════════
ADD 2FA BYPASS — For E2E testing only
═══════════════════════════════════════════════════════════════
Adds a configurable flag in app.py to skip 2FA for marked test users.
Adds 'is_test_account' column to users.
"""
import os, shutil, ast, re, subprocess
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy('app.py', f'app.py.bak_2fabypass_{TS}')

print("="*70)
print("🔧 ADD 2FA BYPASS FOR TEST USERS")
print("="*70)

# Step 1: Add column to users table
print("\n[1/3] Adding is_test_account column to users ...")
result = subprocess.run([
    "docker", "exec", "churn_mysql_v2", "mysql",
    "-uroot", "-proot1234", "churn_db_v2", "-e",
    """
    ALTER TABLE users ADD COLUMN IF NOT EXISTS is_test_account BOOLEAN DEFAULT FALSE;
    UPDATE users SET is_test_account=TRUE WHERE email='flowerallawati3@gmail.com';
    SELECT id, email, is_test_account FROM users WHERE is_test_account=1;
    """
], capture_output=True, text=True, timeout=15)
print(result.stdout)
if result.stderr and 'Warning' not in result.stderr:
    print(f"   ⚠️ {result.stderr}")

# Step 2: Modify login route to skip 2FA for test accounts
print("\n[2/3] Patching login route in app.py ...")

with open('app.py') as f: code = f.read()

# Find the login route and the OTP block
# Pattern: looking for where session['pending_2fa_user_id'] is set
old_block = '''session['pending_2fa_user_id'] = user['id']
        return redirect(url_for('verify_otp'))'''

# We need a more flexible match — the OTP block has many lines before this
# Let's search for the exact pattern
import re

# Find this specific assignment then check if test account before it
pattern = re.compile(
    r"(\s+)session\['pending_2fa_user_id'\]\s*=\s*user\['id'\]\s*\n\s+return\s+redirect\(url_for\('verify_otp'\)\)",
    re.MULTILINE
)

match = pattern.search(code)
if match:
    indent = match.group(1)
    # Build replacement that checks is_test_account first
    replacement = f'''{indent}# ── 2FA BYPASS for test accounts ──
{indent}if user.get('is_test_account'):
{indent}    session['user_id'] = user['id']
{indent}    session['institution_id'] = user.get('institution_id')
{indent}    session['role'] = user.get('role')
{indent}    session['full_name'] = user.get('full_name')
{indent}    session.permanent = True
{indent}    return redirect(url_for('dashboard'))
{indent}session['pending_2fa_user_id'] = user['id']
{indent}return redirect(url_for('verify_otp'))'''
    
    new_code = pattern.sub(replacement, code, count=1)
    
    if new_code != code:
        # Validate
        try:
            ast.parse(new_code)
            with open('app.py', 'w') as f: f.write(new_code)
            print("   ✅ Login route patched with 2FA bypass")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_2fabypass_{TS}', 'app.py')
            exit(1)
    else:
        print("   ⚠️ Pattern matched but no change made")
else:
    print("   ⚠️ Could not find pending_2fa pattern - trying alternative ...")
    
    # Alternative: look for the OTP send block
    alt_pattern = re.compile(
        r"(\s+# ── أرسل OTP للإيميل ──\s*\n\s+email_sent\s*=\s*es\.send_otp_email)",
        re.MULTILINE
    )
    
    alt_match = alt_pattern.search(code)
    if alt_match:
        indent = re.match(r'(\s*)', alt_match.group(0)).group(1)
        bypass_code = f'''{indent}# ── 2FA BYPASS for test accounts ──
{indent}if user.get('is_test_account'):
{indent}    session['user_id'] = user['id']
{indent}    session['institution_id'] = user.get('institution_id')
{indent}    session['role'] = user.get('role')
{indent}    session['full_name'] = user.get('full_name')
{indent}    session.permanent = True
{indent}    return redirect(url_for('dashboard'))
'''
        # Insert before "# ── أرسل OTP للإيميل ──"
        new_code = code.replace(alt_match.group(0), bypass_code + alt_match.group(0))
        try:
            ast.parse(new_code)
            with open('app.py', 'w') as f: f.write(new_code)
            print("   ✅ Bypass added before OTP email send")
        except SyntaxError as e:
            print(f"   ❌ {e}")
            shutil.copy(f'app.py.bak_2fabypass_{TS}', 'app.py')
            exit(1)
    else:
        print("   ❌ Could not patch login - manual edit needed")
        exit(1)

# Step 3: Update get_user_by_id to include is_test_account
print("\n[3/3] Verifying get_user_by_id returns is_test_account ...")
with open('app.py') as f: code2 = f.read()

# get_user_by_id usually does SELECT * which is fine
# But let's verify
gub_match = re.search(r"def get_user_by_id.*?(?=\ndef )", code2, re.DOTALL)
if gub_match:
    if 'SELECT *' in gub_match.group(0) or 'is_test_account' in gub_match.group(0):
        print("   ✅ get_user_by_id should return is_test_account (uses SELECT *)")
    else:
        print("   ⚠️ get_user_by_id may not return is_test_account - check manually")

print("\n" + "="*70)
print("✅ 2FA BYPASS INSTALLED")
print("="*70)
print(f"""
🚀 NEXT STEPS:

1. Restart Flask:
   lsof -ti:5002 | xargs kill -9 2>/dev/null
   sleep 1
   python3 app.py &

2. Wait 2 seconds, then run E2E test:
   python3 E2E_TEST_V2.py

🔄 TO RE-ENABLE 2FA AFTER TESTING:
   docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e \\
     "UPDATE users SET is_test_account=FALSE WHERE email='flowerallawati3@gmail.com';"

↩️ TO ROLLBACK app.py changes:
   cp app.py.bak_2fabypass_{TS} app.py
""")
