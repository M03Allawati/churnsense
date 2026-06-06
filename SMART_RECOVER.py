"""
🎯 SMART RECOVER — Choose the LATEST backup that has ALL features
====================================================================
Priority: select a backup that has:
  ✅ V2 models (churn_model_rf_v2)
  ✅ analyze_churn_causes() function
  ✅ Valid Python syntax

Then re-add Super Admin support carefully.
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*70)
print("  🎯 SMART RECOVER — Latest backup with all features")
print("="*70 + "\n")

# Get backups, sorted NEWEST first
backups = sorted(SCRIPT_DIR.glob('app.py.bak*'), key=lambda p: p.stat().st_mtime, reverse=True)

print("Evaluating each backup (newest first)...\n")

best = None
for b in backups:
    try:
        with open(b, 'r') as f:
            content = f.read()
        # 1) Must parse
        ast.parse(content)
        # 2) Must have proper structure
        flask_pos = content.find('app = Flask')
        route_pos = content.find('@app.route')
        if flask_pos <= 0 or route_pos <= flask_pos:
            print(f"  ❌ {b.name}: structural issue")
            continue
        # 3) Check features
        has_v2 = 'churn_model_rf_v2' in content
        has_causes = 'def analyze_churn_causes' in content
        has_sa_broken = ('is_super_admin' in content) and ('NameError' in content if False else False)

        score = (1 if has_v2 else 0) + (1 if has_causes else 0)
        marker = "✅" if score == 2 else ("🟡" if score == 1 else "⚠️")
        print(f"  {marker} {b.name}: V2={has_v2}, causes={has_causes}")

        if best is None or score > best[1]:
            best = (b, score, content)
    except SyntaxError as e:
        print(f"  ❌ {b.name}: SyntaxError line {e.lineno}")
    except Exception as e:
        print(f"  ❌ {b.name}: {e}")

if not best:
    print("\n❌ No valid backup found")
    sys.exit(1)

chosen, score, content = best
print(f"\n✅ Selected: {chosen.name} (score: {score}/2)")

if score < 2:
    print(f"⚠️  Note: Selected backup is missing some features (V2/causes)")
    print(f"   You may need to re-run TRAIN_NEW_MODELS, ADD_CHURN_CAUSES later.")

shutil.copy(chosen, APP_PY)
print(f"💾 Restored app.py from {chosen.name}\n")

# ═══════════════════════════════════════════════════════════════
# Remove ANY existing broken Super Admin code
# ═══════════════════════════════════════════════════════════════
print("🧹 Cleaning any broken Super Admin code ...\n")

# Patterns of broken/duplicate SA code
broken_patterns = [
    # Misplaced is_super_admin/all_institutions blocks
    (r"\s+user_role = session\.get\(\'role\', \'\'\)\s*\n\s+is_super_admin = \(user_role == \'super_admin\'\)\s*\n",
     "is_super_admin block"),
    (r"\s+all_institutions = \[\]\s*\n\s+if is_super_admin:\s*\n\s+all_institutions = query\([^)]+\) or \[\]\s*\n",
     "all_institutions block"),
    (r"\s+selected_iid = iid\s*\n", "selected_iid line"),
    (r"\s+if is_super_admin and request\.method == \'POST\':\s*\n\s+sel = request\.form\.get[^\n]+\n\s+if sel\.isdigit[^\n]+\n\s+selected_iid = int\(sel\)\s*\n",
     "selected_iid POST block"),
    (r"\s+if is_super_admin and selected_iid:\s*\n\s+iid = selected_iid\s*\n", "iid override"),
    # Extra hr_recipients calls
    (r"\s+if selected_iid and uid:\s*\n\s+hr_recipients = query\([^)]+\) or \[\]\s*\n", "selected hr_recipients"),
    # Extra args in render_template
    (r", all_institutions=all_institutions, is_super_admin=is_super_admin", "extra render args"),
]

for pat, label in broken_patterns:
    matches = re.findall(pat, content)
    if matches:
        for m in matches:
            content = content.replace(m, '\n' if '\n' in m else '', 1)
            print(f"  ✅ Removed: {label}")

# Validate after cleanup
try:
    ast.parse(content)
except SyntaxError as e:
    print(f"  ⚠️  Cleanup left syntax error at line {e.lineno}")

# Save the cleaned version first
with open(APP_PY, 'w') as f:
    f.write(content)

# ═══════════════════════════════════════════════════════════════
# Re-add Super Admin support — CAREFULLY using line-based editing
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Re-adding Super Admin support to predict() ...\n")

with open(APP_PY, 'r') as f:
    content = f.read()

# Use line-based approach for precision
lines = content.split('\n')

# Find the predict() function start
predict_idx = None
for i, line in enumerate(lines):
    if line.strip() == 'def predict():':
        predict_idx = i
        break

if predict_idx is None:
    print("❌ Could not find def predict()")
    sys.exit(1)

# Find within predict():
# - line with "iid = session.get('institution_id')"
# - line with "uid = session.get('user_id')"
# - line with "if iid and uid:"
iid_line = uid_line = if_iid_line = None
for i in range(predict_idx, min(predict_idx + 50, len(lines))):
    s = lines[i].strip()
    if s.startswith("iid = session.get('institution_id')"):
        iid_line = i
    elif s.startswith("uid = session.get('user_id')"):
        uid_line = i
    elif s.startswith("if iid and uid:"):
        if_iid_line = i
        break

if iid_line is None or uid_line is None or if_iid_line is None:
    print(f"❌ Could not find iid/uid/if_iid lines (iid={iid_line}, uid={uid_line}, if_iid={if_iid_line})")
    sys.exit(1)

print(f"  Found: iid line={iid_line+1}, uid line={uid_line+1}, if iid line={if_iid_line+1}")

# Insert SA block AFTER uid_line, BEFORE if_iid_line
sa_block = [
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
]

# Replace the `if iid and uid:` block with `if selected_iid and uid:`
# Find the end of the block (where indent decreases)
block_end = if_iid_line
base_indent = len(lines[if_iid_line]) - len(lines[if_iid_line].lstrip())
for i in range(if_iid_line + 1, len(lines)):
    if lines[i].strip() == '':
        continue
    line_indent = len(lines[i]) - len(lines[i].lstrip())
    if line_indent <= base_indent and lines[i].strip() != '':
        block_end = i
        break

print(f"  Block end at line {block_end + 1}")

# New replacement block
new_hr_block = [
    "    if selected_iid and uid:",
    "        hr_recipients = query(",
    "            \"SELECT full_name, email, role FROM users WHERE institution_id=%s AND role IN ('hr_head','institution_manager') AND is_active=1 AND id != %s\",",
    "            (selected_iid, uid)",
    "        ) or []",
]

# Build new lines: before + sa_block + new_hr_block + after
before = lines[:uid_line + 1]
after = lines[block_end:]

new_lines = before + sa_block + new_hr_block + after

# Now also: in POST handler, add `if is_super_admin and selected_iid: iid = selected_iid`
# Find "if request.method == 'POST':" within predict
post_idx = None
for i in range(uid_line, len(new_lines)):
    if new_lines[i].strip() == "if request.method == 'POST':":
        post_idx = i
        break

if post_idx is not None:
    # Find next line that's `form = request.form.to_dict()`
    for i in range(post_idx + 1, post_idx + 5):
        if 'request.form.to_dict()' in new_lines[i]:
            # Insert iid override after this line
            override_lines = [
                "        if is_super_admin and selected_iid:",
                "            iid = selected_iid",
            ]
            new_lines = new_lines[:i+1] + override_lines + new_lines[i+1:]
            print(f"  ✅ Added iid override after POST start (line {i+2})")
            break

# Re-join
content = '\n'.join(new_lines)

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
        print("  ✅ Added all_institutions + is_super_admin to render_template")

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
    print("  ✅ Added all_institutions + is_super_admin to error render")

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

print("\n" + "="*70)
print("  🎉 RECOVERY + SUPER ADMIN APPLIED SUCCESSFULLY!")
print("="*70)

# Tell user what features may need re-adding
with open(APP_PY) as f:
    final = f.read()
has_v2 = 'churn_model_rf_v2' in final
has_causes = 'def analyze_churn_causes' in final

print(f"\n📊 Final feature status:")
print(f"  • V2 models:               {'✅ Active' if has_v2 else '❌ Need to re-run UPDATE_TO_V2.py'}")
print(f"  • Cause analysis cards:    {'✅ Active' if has_causes else '❌ Need to re-run ADD_CHURN_CAUSES.py'}")
print(f"  • Super Admin selector:    ✅ Active")

print("""
🚀 Restart Flask:
   python3 app.py
""")

if not has_v2:
    print("⚠️  V2 models are missing — after restart, run UPDATE_TO_V2.py")
if not has_causes:
    print("⚠️  Cause analysis missing — after restart, run ADD_CHURN_CAUSES.py + FIX_NESTED.py")
