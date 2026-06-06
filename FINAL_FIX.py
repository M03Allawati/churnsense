"""
🎯 FINAL FIX — Inject Super Admin support after uid line (no if-iid dependency)
================================================================================
The cleanup removed the `if iid and uid:` block. So we just need to add
the Super Admin block directly after `uid = session.get('user_id')`.

This script does ONLY one thing: insert clean Super Admin code right after uid.
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*70)
print("  🎯 FINAL FIX — Add SA block + restore hr_recipients query")
print("="*70 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_final'))
print("💾 Backup: app.py.bak_final\n")

with open(APP_PY, 'r') as f:
    content = f.read()

lines = content.split('\n')

# Find predict() function
predict_idx = None
for i, line in enumerate(lines):
    if line.strip() == 'def predict():':
        predict_idx = i
        break

if predict_idx is None:
    print("❌ Could not find def predict()")
    sys.exit(1)

print(f"  Found def predict() at line {predict_idx+1}")

# Find the uid line within predict()
uid_idx = None
for i in range(predict_idx, min(predict_idx + 30, len(lines))):
    if "uid = session.get('user_id')" in lines[i]:
        uid_idx = i
        break

if uid_idx is None:
    print("❌ Could not find uid line")
    sys.exit(1)

print(f"  Found uid line at line {uid_idx+1}")

# Check what's right after uid (might be missing the hr_recipients block)
# Print a few lines after uid to inspect
print(f"\n  Lines {uid_idx+1} to {uid_idx+10}:")
for i in range(uid_idx, min(uid_idx + 10, len(lines))):
    print(f"    {i+1}: {lines[i]}")

# Build the complete SA + hr_recipients block to insert after uid
sa_block_lines = [
    "    user_role = session.get('role', '')",
    "    is_super_admin = (user_role == 'super_admin')",
    "    all_institutions = []",
    "    if is_super_admin:",
    "        all_institutions = query(\"SELECT id, name FROM institutions WHERE is_active=1 ORDER BY name\") or []",
    "    selected_iid = iid",
    "    if is_super_admin and request.method == 'POST':",
    "        sel = request.form.get('target_institution_id', '').strip()",
    "        if sel.isdigit():",
    "            selected_iid = int(sel)",
    "    if selected_iid and uid:",
    "        hr_recipients = query(",
    "            \"SELECT full_name, email, role FROM users WHERE institution_id=%s AND role IN ('hr_head','institution_manager') AND is_active=1 AND id != %s\",",
    "            (selected_iid, uid)",
    "        ) or []",
]

# Check what's already after uid_idx — we may need to remove leftover broken code
# Find where the next meaningful block starts (likely "if request.method == 'POST'")
next_meaningful = None
for i in range(uid_idx + 1, len(lines)):
    s = lines[i].strip()
    if s == "" or s.startswith('#'):
        continue
    next_meaningful = i
    break

print(f"\n  Next meaningful line after uid: line {next_meaningful+1}: '{lines[next_meaningful].strip()[:80]}'")

# Detect what's between uid_idx and next_meaningful (any broken hr_recipients?)
# If there's `if iid and uid:` or partial query between, we'll skip those lines
# We want clean injection, so we'll detect and replace any broken block

# Check if there's a partial/orphan block we need to remove
remove_until = uid_idx  # Default: don't remove anything, just insert
in_broken = False
for i in range(uid_idx + 1, next_meaningful + 1):
    s = lines[i].strip()
    if s.startswith('if iid and uid:') or s.startswith('hr_recipients = query'):
        in_broken = True
        remove_until = i
    elif in_broken and (s.startswith('"SELECT') or s.startswith('(iid, uid)') or s == ')' or s.startswith('"') or s.startswith('(')):
        remove_until = i
    elif in_broken and s and not s.startswith('"') and not s.startswith('(') and not s.startswith(')'):
        # End of broken block
        break

if remove_until > uid_idx:
    print(f"  ⚠️  Detected broken block from line {uid_idx+2} to {remove_until+1}, will remove")

# Also check if next meaningful line is `if request.method == 'POST':`
# We want to insert right before it

# Build new lines
before = lines[:uid_idx + 1]
after = lines[remove_until + 1:] if remove_until > uid_idx else lines[uid_idx + 1:]

new_lines = before + [''] + sa_block_lines + [''] + after

content = '\n'.join(new_lines)

# Now also: in POST handler, add `if is_super_admin and selected_iid: iid = selected_iid`
post_pat = re.compile(
    r"(    if request\.method == 'POST':\s*\n"
    r"        form = request\.form\.to_dict\(\)\s*\n)"
)
m = post_pat.search(content)
if m and 'is_super_admin and selected_iid' not in content:
    new_post = m.group(1) + "        if is_super_admin and selected_iid:\n            iid = selected_iid\n"
    content = content.replace(m.group(0), new_post, 1)
    print("  ✅ Added iid override at POST start")

# Add to render_template
render_pat = re.compile(
    r"(return render_template\('index\.html',\s*result=result"
    r"(?:[^()]|\([^)]*\))*?)\)",
    re.DOTALL
)
matches = list(render_pat.finditer(content))
for m in matches:
    full = m.group(0)
    if 'all_institutions=' not in full:
        inner = m.group(1).rstrip().rstrip(',')
        new_call = inner + ', all_institutions=all_institutions, is_super_admin=is_super_admin)'
        content = content.replace(full, new_call, 1)
        print("  ✅ Added all_institutions to render_template")

# Same for error render
err_pat = re.compile(
    r"(return render_template\('index\.html',\s*error=error,\s*form=form,\s*\n\s*"
    r"result=None,\s*hr_recipients=hr_recipients,\s*email_sent=False"
    r"(?:[^()]|\([^)]*\))*?)\)",
    re.DOTALL
)
m = err_pat.search(content)
if m and 'all_institutions=' not in m.group(0):
    new_call = m.group(1) + ', all_institutions=all_institutions, is_super_admin=is_super_admin)'
    content = content.replace(m.group(0), new_call, 1)
    print("  ✅ Added all_institutions to error render")

# Validate
try:
    ast.parse(content)
    with open(APP_PY, 'w') as f:
        f.write(content)
    print("\n  ✅ Final code is syntactically valid")
except SyntaxError as e:
    print(f"\n  ❌ Syntax error at line {e.lineno}: {e.msg}")
    final_lines = content.split('\n')
    for i in range(max(0, e.lineno - 4), min(len(final_lines), e.lineno + 3)):
        marker = ">>>" if i + 1 == e.lineno else "   "
        print(f"    {marker} {i+1}: {final_lines[i]}")
    sys.exit(1)

# Final feature check
with open(APP_PY) as f:
    final = f.read()

print("\n" + "="*70)
print("  ✅ FINAL FIX APPLIED!")
print("="*70)
print(f"""
📊 Feature status:
  • V2 models:               {'✅' if 'churn_model_rf_v2' in final else '❌'}
  • Cause analysis:          {'✅' if 'def analyze_churn_causes' in final else '❌'}
  • Super Admin selector:    {'✅' if 'is_super_admin' in final else '❌'}
  • selected_iid logic:      {'✅' if 'selected_iid' in final else '❌'}
  • all_institutions query:  {'✅' if 'all_institutions = query' in final else '❌'}

🚀 Restart Flask:
   python3 app.py

🧪 Test as Super Admin:
   1. Login (churnsense.oman@gmail.com / Admin1234!)
   2. Go to /predict
   3. See 🏛️ Target Institution dropdown
   4. Select institution → fill form → predict → email!
""")
