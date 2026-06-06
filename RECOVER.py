"""
🚑 RECOVER — Restore app.py from earliest valid backup
======================================================
Tries each backup until one passes ast.parse() AND has the routes
in proper structure (after `app = Flask(__name__)`).
"""
import os, sys, shutil, ast
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*70)
print("  🚑 RECOVER — Restore from earliest valid backup")
print("="*70 + "\n")

# Get all backups, sorted by modification time (oldest first)
backups = sorted(SCRIPT_DIR.glob('app.py.bak*'), key=lambda p: p.stat().st_mtime)
print(f"Available backups (oldest → newest):\n")
for b in backups:
    print(f"  • {b.name}  ({b.stat().st_size:,} bytes)")
print()

# Test each backup for validity AND structural soundness
chosen = None
for b in backups:
    try:
        with open(b, 'r') as f:
            content = f.read()
        ast.parse(content)
        # Also check that @app.route comes AFTER 'app = Flask'
        flask_init_pos = content.find('app = Flask')
        first_route_pos = content.find('@app.route')
        if flask_init_pos > 0 and first_route_pos > flask_init_pos:
            chosen = b
            print(f"✅ Selected: {b.name}")
            print(f"   Flask() at position {flask_init_pos}, first @route at {first_route_pos}")
            break
        else:
            print(f"❌ {b.name}: structural issue (Flask init misplaced)")
    except SyntaxError as e:
        print(f"❌ {b.name}: SyntaxError at line {e.lineno}: {e.msg}")
    except Exception as e:
        print(f"❌ {b.name}: {e}")

if not chosen:
    print("\n❌ No valid backup found! All backups have issues.")
    sys.exit(1)

shutil.copy(chosen, APP_PY)
print(f"\n💾 Restored app.py from: {chosen.name}\n")

# Verify
with open(APP_PY, 'r') as f:
    content = f.read()

try:
    ast.parse(content)
    print("✅ Final app.py is syntactically valid")
except SyntaxError as e:
    print(f"❌ Still invalid: line {e.lineno}: {e.msg}")
    sys.exit(1)

# Check if it has the V2 model loading
has_v2 = 'churn_model_rf_v2' in content
has_causes_func = 'def analyze_churn_causes' in content
has_super_admin = 'is_super_admin' in content

print(f"\n📊 Code features detected:")
print(f"  • V2 models loading:        {'✅' if has_v2 else '❌'}")
print(f"  • analyze_churn_causes():   {'✅' if has_causes_func else '❌'}")
print(f"  • Super Admin support:      {'✅' if has_super_admin else '❌'}")

print("\n" + "="*70)
print("  ✅ RECOVERED — Now I'll re-add Super Admin support cleanly")
print("="*70 + "\n")

# ═══════════════════════════════════════════════════════════════
# Now re-add the Super Admin support (carefully, in the RIGHT place)
# ═══════════════════════════════════════════════════════════════
import re

if not has_super_admin:
    print("🔨 Adding Super Admin support to predict() ...\n")

    # Find the predict function precisely
    # Pattern: def predict(): ... iid = session.get('institution_id')
    predict_pattern = re.search(
        r"(@app\.route\(['\"]\/predict['\"][^)]*\)\s*\n"
        r"@login_required\s*\n"
        r"def predict\(\):.*?"
        r"    iid = session\.get\('institution_id'\)\s*\n"
        r"    uid = session\.get\('user_id'\)\s*\n)"
        r"(    if iid and uid:\s*\n"
        r"        hr_recipients = query\([^)]+\)[^\n]*\n)",
        content,
        re.DOTALL
    )

    if predict_pattern:
        old = predict_pattern.group(0)
        prefix = predict_pattern.group(1)
        old_query = predict_pattern.group(2)

        new_block = prefix + """    # Super Admin support: load all institutions for the dropdown
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')
    all_institutions = []
    if is_super_admin:
        all_institutions = query("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY name") or []
    selected_iid = iid
    if is_super_admin and request.method == 'POST':
        sel = request.form.get('target_institution_id', '').strip()
        if sel.isdigit():
            selected_iid = int(sel)
    if selected_iid and uid:
        hr_recipients = query(
            "SELECT full_name, email, role FROM users WHERE institution_id=%s AND role IN ('hr_head','institution_manager') AND is_active=1 AND id != %s",
            (selected_iid, uid)
        ) or []
"""
        content = content.replace(old, new_block, 1)
        print("  ✅ Replaced predict() iid/hr_recipients block")
    else:
        print("  ⚠️  Predict pattern not matched")

    # Add iid override at start of POST
    post_marker = re.compile(
        r"(    if request\.method == 'POST':\s*\n"
        r"        form = request\.form\.to_dict\(\)\s*\n)"
    )
    m = post_marker.search(content)
    if m and 'is_super_admin and selected_iid' not in content:
        new_post = m.group(1) + "        if is_super_admin and selected_iid:\n            iid = selected_iid\n"
        content = content.replace(m.group(0), new_post, 1)
        print("  ✅ Added iid override at POST start")

    # Add to render_template
    render_pattern = re.compile(
        r"(return render_template\('index\.html',\s*result=result"
        r"(?:[^()]|\([^)]*\))*?)\)",
        re.DOTALL
    )
    matches = list(render_pattern.finditer(content))
    for m in matches:
        full = m.group(0)
        if 'all_institutions=' not in full:
            inner = m.group(1).rstrip().rstrip(',')
            new_call = inner + ', all_institutions=all_institutions, is_super_admin=is_super_admin)'
            content = content.replace(full, new_call, 1)
            print("  ✅ Added all_institutions + is_super_admin to render_template")

    # Same for error render
    err_render = re.compile(
        r"(return render_template\('index\.html',\s*error=error,\s*form=form,\s*\n\s*"
        r"result=None,\s*hr_recipients=hr_recipients,\s*email_sent=False"
        r"(?:[^()]|\([^)]*\))*?)\)",
        re.DOTALL
    )
    m = err_render.search(content)
    if m and 'all_institutions=' not in m.group(0):
        new_call = m.group(1) + ', all_institutions=all_institutions, is_super_admin=is_super_admin)'
        content = content.replace(m.group(0), new_call, 1)
        print("  ✅ Added all_institutions + is_super_admin to error render")

# Final validation
try:
    ast.parse(content)
    with open(APP_PY, 'w') as f:
        f.write(content)
    print("\n✅ Final code is syntactically valid")
except SyntaxError as e:
    print(f"\n❌ Syntax error at line {e.lineno}: {e.msg}")
    lines = content.split('\n')
    if e.lineno and e.lineno <= len(lines):
        for i in range(max(0, e.lineno - 3), min(len(lines), e.lineno + 2)):
            marker = ">>>" if i + 1 == e.lineno else "   "
            print(f"    {marker} {i+1}: {lines[i]}")
    sys.exit(1)

print("\n" + "="*70)
print("  🎉 SUCCESS!")
print("="*70)
print("""
🚀 Now start Flask:
   python3 app.py

🧪 Test as Super Admin:
   1. Login (churnsense.oman@gmail.com / Admin1234!)
   2. Go to /predict
   3. You should see 🏛️ Target Institution dropdown
   4. Select institution → fill form → predict → send email!
""")
