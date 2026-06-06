"""
═══════════════════════════════════════════════════════════════
DEBUG: Find where bypass is + why it's not running
═══════════════════════════════════════════════════════════════
"""
import os, re

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")

with open('app.py') as f: code = f.read()

print("="*70)
print("🔍 DEBUGGING 2FA BYPASS")
print("="*70)

# Find all occurrences of is_test_account in code
print("\n[1] Locations of 'is_test_account' check:")
for i, m in enumerate(re.finditer(r"if user\.get\(['\"]is_test_account['\"]\)", code)):
    # Find line number
    line_num = code[:m.start()].count('\n') + 1
    # Get surrounding context (10 lines before, 15 after)
    lines = code.split('\n')
    start = max(0, line_num - 5)
    end = min(len(lines), line_num + 15)
    print(f"\n   Occurrence {i+1} at LINE {line_num}:")
    print("   " + "─"*60)
    for ln in range(start, end):
        marker = " >>> " if ln == line_num - 1 else "     "
        print(f"   {marker}L{ln+1}: {lines[ln]}")
    print("   " + "─"*60)

# Find the actual login function and trace through it
print("\n[2] Tracing through login function flow:")
login_match = re.search(r"@app\.route\(['\"](/login)['\"].*?\ndef login\(\):(.*?)(?=\n@app\.route|\nif __name__)", code, re.DOTALL)
if login_match:
    body = login_match.group(2)
    body_start_line = code[:login_match.start(2)].count('\n') + 1
    
    # Look for the flow: where does the request lead?
    important_lines = []
    for ln, line in enumerate(body.split('\n'), start=body_start_line):
        stripped = line.strip()
        # Highlight key flow control
        if any(kw in stripped for kw in [
            'if request.method', 'if user', 'is_test_account',
            'pending_2fa_user_id', 'send_otp_email', 'random.randint',
            'INSERT INTO otp_codes', 'verify-otp', 'return redirect',
            'session[', 'email ='
        ]):
            important_lines.append((ln, stripped[:100]))
    
    print(f"\n   Login function starts at line {body_start_line}")
    print(f"   Total lines: {body.count(chr(10))}")
    print("\n   Key control flow lines:")
    for ln, content in important_lines[:40]:
        print(f"   L{ln}: {content}")

# Check: is user.get returning is_test_account properly?
print("\n[3] Checking get_user_by_email function:")
gub_match = re.search(r"def get_user_by_email.*?(?=\ndef )", code, re.DOTALL)
if gub_match:
    print("   Function content:")
    for line in gub_match.group(0).split('\n')[:15]:
        print(f"      {line}")
else:
    # Try other names
    for fname in ['get_user', 'find_user', 'authenticate']:
        gub = re.search(rf"def {fname}.*?(?=\ndef )", code, re.DOTALL)
        if gub:
            print(f"   Found function '{fname}':")
            for line in gub.group(0).split('\n')[:10]:
                print(f"      {line}")
            break

# Check if is_test_account is in the SELECT
print("\n[4] Checking what user data is fetched in login:")
# Look for SELECT in login route specifically
login_section = code[login_match.start():login_match.start()+5000] if login_match else ""
selects = re.findall(r"SELECT.*?FROM\s+users.*?(?=WHERE|LIMIT|\")", login_section, re.IGNORECASE | re.DOTALL)
for s in selects[:3]:
    print(f"   {s[:200]}")

print("\n" + "="*70)
print("INSTRUCTIONS:")
print("="*70)
print("""
Look at the output above:
1. If 'is_test_account' check is AFTER 'send_otp_email' → bypass too late
2. If user query doesn't include is_test_account → user.get returns None
3. If the check uses wrong key → won't match
""")
