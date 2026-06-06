"""
🎯 FIX — Restore from backup and reapply cleanly
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*70)
print("  🎯 FIX SYNTAX — Restore from backup")
print("="*70 + "\n")

# Find the backup BEFORE the super_admin script ran
backups = sorted(SCRIPT_DIR.glob('app.py.bak*'))
print(f"  Available backups:")
for b in backups:
    print(f"    • {b.name}")

# Restore from bak_sa_inst (which was the state BEFORE the buggy SA script)
sa_backup = SCRIPT_DIR / 'app.py.bak_sa_inst'
if not sa_backup.exists():
    print(f"\n  ❌ Backup {sa_backup.name} not found!")
    sys.exit(1)

shutil.copy(sa_backup, APP_PY)
print(f"\n  ✅ Restored app.py from {sa_backup.name}\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# Verify it parses now
import ast
try:
    ast.parse(code)
    print("  ✅ Restored app.py is syntactically valid\n")
except SyntaxError as e:
    print(f"  ⚠️  Even backup has syntax issue at line {e.lineno}: {e.msg}")
    # Try older backup
    for b in reversed(backups):
        if b.name != 'app.py.bak_sa_inst':
            shutil.copy(b, APP_PY)
            with open(APP_PY) as f:
                test = f.read()
            try:
                ast.parse(test)
                print(f"  ✅ Restored from older: {b.name}")
                code = test
                break
            except SyntaxError:
                continue

# ═══════════════════════════════════════════════════════════════
# Now reapply Super Admin changes CAREFULLY
# ═══════════════════════════════════════════════════════════════
print("🔨 Reapplying Super Admin changes carefully ...\n")

# Find the predict() function and the iid lines
# We need to make targeted, minimal edits

# 1) Add is_super_admin and all_institutions after `uid = session.get('user_id')`
old_uid_line = "    uid = session.get('user_id')"
new_uid_line = """    uid = session.get('user_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')
    all_institutions = []
    if is_super_admin:
        all_institutions = query("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY name") or []
    selected_iid = iid"""

if old_uid_line in code and 'is_super_admin' not in code:
    code = code.replace(old_uid_line, new_uid_line, 1)
    print("  ✅ Added is_super_admin + all_institutions block")

# 2) Update the `if iid and uid:` condition to use selected_iid for hr_recipients
# Find the original block and replace
hr_query_pattern = re.compile(
    r'    if iid and uid:\s*\n'
    r'        hr_recipients = query\(\s*\n'
    r'            "SELECT[^"]+",\s*\n'
    r'            \(iid, uid\)\s*\n'
    r'        \)',
    re.DOTALL
)
m = hr_query_pattern.search(code)
if m:
    new_hr_block = '''    # For Super Admin: use the institution selected in the form (POST) or none (GET)
    if is_super_admin and request.method == 'POST':
        sel = request.form.get('target_institution_id', '').strip()
        if sel.isdigit():
            selected_iid = int(sel)
    if selected_iid and uid:
        hr_recipients = query(
            "SELECT full_name, email, role FROM users WHERE institution_id=%s AND role IN ('hr_head','institution_manager') AND is_active=1 AND id != %s",
            (selected_iid, uid)
        ) or []'''
    code = code.replace(m.group(0), new_hr_block, 1)
    print("  ✅ Replaced hr_recipients query to use selected_iid")
elif 'selected_iid and uid' not in code:
    print("  ⚠️  Original hr_recipients block not found — trying alternative pattern")
    # Try simpler match
    simple_pattern = re.compile(
        r'    if iid and uid:\s*\n'
        r'        hr_recipients = query\([^)]+\)',
        re.DOTALL
    )
    m2 = simple_pattern.search(code)
    if m2:
        new_block = '''    # Super Admin: use selected institution
    if is_super_admin and request.method == 'POST':
        sel = request.form.get('target_institution_id', '').strip()
        if sel.isdigit():
            selected_iid = int(sel)
    if selected_iid and uid:
        hr_recipients = query(
            "SELECT full_name, email, role FROM users WHERE institution_id=%s AND role IN ('hr_head','institution_manager') AND is_active=1 AND id != %s",
            (selected_iid, uid)
        ) or []'''
        code = code.replace(m2.group(0), new_block, 1)
        print("  ✅ Replaced (alternate pattern) hr_recipients block")

# 3) Add iid override at start of POST handler
post_start_pattern = re.compile(
    r"    if request\.method == 'POST':\s*\n"
    r"        form = request\.form\.to_dict\(\)\s*\n"
)
m = post_start_pattern.search(code)
if m and 'is_super_admin and selected_iid' not in code:
    new_post_start = '''    if request.method == 'POST':
        form = request.form.to_dict()
        if is_super_admin and selected_iid:
            iid = selected_iid
'''
    code = code.replace(m.group(0), new_post_start, 1)
    print("  ✅ Added iid override at POST start")

# 4) Add all_institutions + is_super_admin to render_template
render_pattern = re.compile(
    r"return render_template\('index\.html',\s*result=result"
    r"((?:[^()]|\([^)]*\))*?)\)",
    re.DOTALL
)
matches = list(render_pattern.finditer(code))
for m in matches:
    full = m.group(0)
    if 'all_institutions=' not in full:
        new_call = full.rstrip(')').rstrip().rstrip(',') + ', all_institutions=all_institutions, is_super_admin=is_super_admin)'
        code = code.replace(full, new_call, 1)
        print(f"  ✅ Added all_institutions + is_super_admin to render_template")

# Same for the error render
err_render = re.compile(
    r"return render_template\('index\.html',\s*error=error,\s*form=form,\s*\n\s*"
    r"result=None,\s*hr_recipients=hr_recipients,\s*email_sent=False"
    r"((?:[^()]|\([^)]*\))*?)\)",
    re.DOTALL
)
m = err_render.search(code)
if m:
    full = m.group(0)
    if 'all_institutions=' not in full:
        new_call = full.rstrip(')').rstrip().rstrip(',') + ', all_institutions=all_institutions, is_super_admin=is_super_admin)'
        code = code.replace(full, new_call, 1)
        print("  ✅ Added all_institutions + is_super_admin to error render")

# Validate
try:
    ast.parse(code)
    print("\n  ✅ Final code is syntactically valid")
    with open(APP_PY, 'w') as f:
        f.write(code)
except SyntaxError as e:
    print(f"\n  ❌ Syntax error at line {e.lineno}: {e.msg}")
    print(f"  Reverting and saving backup state...")
    # Show the problematic line
    lines = code.split('\n')
    if e.lineno and e.lineno <= len(lines):
        for i in range(max(0, e.lineno - 3), min(len(lines), e.lineno + 2)):
            marker = ">>>" if i + 1 == e.lineno else "   "
            print(f"    {marker} {i+1}: {lines[i]}")
    sys.exit(1)

print("\n" + "="*70)
print("  ✅ FIX APPLIED — app.py is now valid Python")
print("="*70)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Login as Super Admin
   2. Go to /predict
   3. Should see institution dropdown at top
   4. Select institution, fill form, predict, send email!
""")
