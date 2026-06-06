"""
🎯 FIX — Move is_super_admin outside the 'if iid and uid' block
================================================================
The variables is_super_admin, all_institutions, selected_iid are defined
inside `if iid and uid:` which fails for Super Admin (no institution_id).

Solution: Define them BEFORE the `if iid and uid:` check, unconditionally.
"""
import os, sys, shutil, re, ast
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*70)
print("  🎯 FIX — Move is_super_admin outside conditional block")
print("="*70 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_define_sa'))
print("💾 Backup: app.py.bak_define_sa\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# Find the predict() function block
predict_match = re.search(
    r'(def predict\(\):\s*\n'
    r'(?:.*?\n)+?'  # any lines
    r'    iid = session\.get\(\'institution_id\'\)\s*\n'
    r'    uid = session\.get\(\'user_id\'\)\s*\n)',
    code
)

if not predict_match:
    print("❌ Could not find predict() iid/uid pattern")
    sys.exit(1)

# Extract: everything up to and including `uid = session.get('user_id')`
prefix = predict_match.group(0)
suffix = code[predict_match.end():]

# Remove any existing is_super_admin/all_institutions/selected_iid definitions
# from the suffix (they may be misplaced)
suffix = re.sub(
    r'    user_role = session\.get\(\'role\', \'\'\)\s*\n',
    '', suffix
)
suffix = re.sub(
    r'    is_super_admin = \(user_role == \'super_admin\'\)\s*\n',
    '', suffix
)
suffix = re.sub(
    r'    all_institutions = \[\]\s*\n',
    '', suffix
)
suffix = re.sub(
    r'    if is_super_admin:\s*\n        all_institutions = query\([^\n]+\) or \[\]\s*\n',
    '', suffix
)
suffix = re.sub(
    r'    selected_iid = iid\s*\n',
    '', suffix
)

# Now build the new block to insert after `uid = session.get('user_id')`
new_block = """    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')
    all_institutions = []
    if is_super_admin:
        all_institutions = query("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY name") or []
    selected_iid = iid
"""

# Combine
code = prefix + new_block + suffix

# ═══════════════════════════════════════════════════════════════
# Validate
# ═══════════════════════════════════════════════════════════════
try:
    ast.parse(code)
    print("  ✅ Code is syntactically valid\n")
except SyntaxError as e:
    print(f"  ❌ Syntax error at line {e.lineno}: {e.msg}")
    lines = code.split('\n')
    if e.lineno and e.lineno <= len(lines):
        for i in range(max(0, e.lineno - 4), min(len(lines), e.lineno + 3)):
            marker = ">>>" if i + 1 == e.lineno else "   "
            print(f"    {marker} {i+1}: {lines[i]}")
    sys.exit(1)

with open(APP_PY, 'w') as f:
    f.write(code)

# Verify the variables are at top level (not inside if iid and uid)
predict_function_match = re.search(
    r'def predict\(\):.*?(?=\ndef |\nclass |\n@app\.route)',
    code,
    re.DOTALL
)
if predict_function_match:
    func_body = predict_function_match.group(0)
    # Count occurrences before "if iid and uid"
    if_iid_pos = func_body.find('if iid and uid')
    if if_iid_pos > 0:
        before = func_body[:if_iid_pos]
        if 'is_super_admin' in before:
            print("  ✅ is_super_admin defined BEFORE 'if iid and uid' check\n")
        else:
            print("  ⚠️  is_super_admin not found before 'if iid and uid'\n")

print("="*70)
print("  ✅ FIX APPLIED!")
print("="*70)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Login as Super Admin
   2. Go to /predict
   3. Should see institution dropdown 🏛️
   4. Select institution, fill form, predict
""")
