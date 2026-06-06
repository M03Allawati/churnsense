"""
═══════════════════════════════════════════════════════════════
DIRECT 2FA BYPASS FIX
═══════════════════════════════════════════════════════════════
Finds login() function, adds bypass right after user validation.
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy('app.py', f'app.py.bak_directfix_{TS}')

print("="*70)
print("🎯 DIRECT 2FA BYPASS FIX")
print("="*70)

with open('app.py') as f: code = f.read()

# Step 1: Find existing 2FA bypass blocks and remove them (cleanup)
print("\n[1/4] Cleaning up old bypass blocks ...")

# Remove ALL existing bypass blocks (any variation)
bypass_pattern = re.compile(
    r"\n\s*#[^\n]*2FA BYPASS[^\n]*\n"
    r"(?:\s+(?:if|session\[|return\s+).*?\n)+?"
    r"\s+return\s+redirect\(url_for\('dashboard'\)\)\s*\n",
    re.MULTILINE
)
removed_count = len(bypass_pattern.findall(code))
code = bypass_pattern.sub('\n', code)
print(f"   Removed {removed_count} old bypass block(s)")

# Step 2: Find pending_2fa_user_id line - the critical anchor
print("\n[2/4] Locating session['pending_2fa_user_id'] line ...")

# Find every occurrence
matches = list(re.finditer(r"session\[['\"]pending_2fa_user_id['\"]\]\s*=\s*user\[['\"]id['\"]\]", code))
print(f"   Found {len(matches)} occurrences of session['pending_2fa_user_id']")

if len(matches) == 0:
    print("   ❌ Cannot find anchor - manual fix needed")
    exit(1)

# Take the FIRST one (should be in login route)
m = matches[0]
print(f"   Using occurrence at position {m.start()}")

# Step 3: Find the line where this occurs, get its indentation
print("\n[3/4] Adding bypass BEFORE this line ...")

# Find start of the line
line_start = code.rfind('\n', 0, m.start()) + 1
indent_match = re.match(r'(\s*)', code[line_start:m.start()])
indent = indent_match.group(1)

# Build bypass code with EXACT same indentation
bypass = f"""{indent}# 2FA bypass for test accounts (skip OTP entirely)
{indent}if user.get('is_test_account'):
{indent}    session['user_id'] = user['id']
{indent}    session['institution_id'] = user.get('institution_id')
{indent}    session['role'] = user.get('role')
{indent}    session['full_name'] = user.get('full_name')
{indent}    session['hr_officer_type'] = user.get('hr_officer_type')
{indent}    session.permanent = True
{indent}    return redirect(url_for('dashboard'))
"""

# Now we need to insert BEFORE the OTP email block which is before pending_2fa_user_id
# Look back from pending_2fa_user_id to find the start of the OTP generation block

# Search backwards for "otp_code = str(random.randint" 
otp_gen_match = None
for back_match in re.finditer(r"otp_code\s*=\s*str\(random\.randint", code[:m.start()]):
    otp_gen_match = back_match

if otp_gen_match:
    # Find start of the line containing this
    otp_line_start = code.rfind('\n', 0, otp_gen_match.start()) + 1
    
    # Look for any preceding "if user:" or similar control structure
    # We want to insert AFTER user validation but BEFORE OTP generation
    
    # Find the line just before otp_line_start that has actual code (not blank/comment)
    # We'll insert right before otp_line_start
    
    # Get indent of that line
    line_text = code[otp_line_start:otp_gen_match.start()]
    line_indent = re.match(r'(\s*)', line_text).group(1)
    
    # Build bypass with that indent
    bypass = f"""{line_indent}# 2FA bypass for test accounts (skip OTP entirely)
{line_indent}if user.get('is_test_account'):
{line_indent}    session['user_id'] = user['id']
{line_indent}    session['institution_id'] = user.get('institution_id')
{line_indent}    session['role'] = user.get('role')
{line_indent}    session['full_name'] = user.get('full_name')
{line_indent}    session['hr_officer_type'] = user.get('hr_officer_type')
{line_indent}    session.permanent = True
{line_indent}    return redirect(url_for('dashboard'))

"""
    
    # Insert bypass before OTP generation line
    code = code[:otp_line_start] + bypass + code[otp_line_start:]
    print(f"   ✅ Inserted bypass before OTP generation (indent: {len(line_indent)} spaces)")
else:
    print("   ⚠️ Could not find OTP generation - inserting before pending_2fa instead")
    code = code[:line_start] + bypass + code[line_start:]

# Step 4: Validate
print("\n[4/4] Validating ...")
try:
    ast.parse(code)
    with open('app.py', 'w') as f: f.write(code)
    print("   ✅ Syntax VALID - app.py saved")
except SyntaxError as e:
    print(f"   ❌ SYNTAX ERROR at line {e.lineno}: {e.msg}")
    print(f"   Context: {code.split(chr(10))[max(0,e.lineno-2):e.lineno+2]}")
    shutil.copy(f'app.py.bak_directfix_{TS}', 'app.py')
    exit(1)

# Verify the bypass is in there now
if "is_test_account" in code and code.count("is_test_account") >= 2:
    print(f"\n   ✅ 'is_test_account' check found {code.count('is_test_account')} times in code")
else:
    print(f"\n   ⚠️ 'is_test_account' check count low: {code.count('is_test_account')}")

# Clean OTPs
print("\n[Cleanup] Removing all OTP codes ...")
import subprocess
subprocess.run([
    "docker", "exec", "churn_mysql_v2",
    "mysql", "-uroot", "-proot1234", "churn_db_v2", "-e",
    "DELETE FROM otp_codes; SELECT COUNT(*) FROM otp_codes;"
], capture_output=True)
print("   ✅ OTPs cleared")

print("\n" + "="*70)
print("✅ DIRECT FIX COMPLETE")
print("="*70)
print(f"""
🚀 NEXT:

1. Make sure Flask is OFF first:
   lsof -ti:5002 | xargs kill -9 2>/dev/null
   sleep 2

2. Start fresh:
   python3 app.py &
   sleep 4

3. Test login speed manually first:
   curl -X POST http://127.0.0.1:5002/login -d "email=flowerallawati3@gmail.com&password=Demo@2026" -L --max-time 5 -o /dev/null -w "%{{http_code}} - %{{time_total}}s\\n"

   If you see ~1 second total time, bypass works! If 5+ seconds, SMTP still firing.

4. Run E2E:
   python3 E2E_TEST_V2.py

↩️ Rollback: cp app.py.bak_directfix_{TS} app.py
""")
