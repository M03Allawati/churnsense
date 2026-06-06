"""
═══════════════════════════════════════════════════════════════════════
HOTFIX: Move Cheat Detection Engine to top of app.py
═══════════════════════════════════════════════════════════════════════
Problem: require_role_strict used by routes BEFORE it's defined.
Solution: Move the entire engine block to right after the imports/helpers.
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🔧 HOTFIX: Reorder Cheat Detection Engine")
print("="*70)

shutil.copy('app.py', f'app.py.bak_hotfix_{TS}')
print(f"📦 Backup: app.py.bak_hotfix_{TS}")

with open('app.py') as f:
    code = f.read()

# ─── Extract the engine block ───
print("\n[1/3] Extracting engine block ...")

# The engine starts with "# 🛡️ ULTRA STRICT WORKFLOW - Cheat Detection Engine (Phase 2)"
# and ends with "# END Cheat Detection Engine"
engine_pattern = re.compile(
    r"\n\n# ═══════════════════════════════════════════════════════════════════\n"
    r"# 🛡️ ULTRA STRICT WORKFLOW - Cheat Detection Engine \(Phase 2\)\n"
    r"# ═══════════════════════════════════════════════════════════════════\n"
    r".*?"
    r"# END Cheat Detection Engine\n"
    r"# ═══════════════════════════════════════════════════════════════════\n",
    re.DOTALL
)

m = engine_pattern.search(code)
if not m:
    print("❌ Could not find engine block!")
    print("   Trying alternative search ...")
    # Alternative: find by function name
    start_idx = code.find("def compute_content_hash(data):")
    if start_idx == -1:
        print("❌ Engine functions not found either. Aborting.")
        exit(1)
    # Find the start of comment block
    start_idx = code.rfind("# ═", 0, start_idx)
    end_idx = code.find("# END Cheat Detection Engine", start_idx)
    if end_idx == -1:
        end_idx = code.find("\n\n@app.route", start_idx)
    if end_idx == -1:
        print("❌ Could not find engine end. Aborting.")
        exit(1)
    # Find next ═ line after END
    end_idx = code.find("\n\n", end_idx)
    engine_block = code[start_idx:end_idx]
    code_without_engine = code[:start_idx] + code[end_idx:]
    print(f"   ✓ Engine extracted ({len(engine_block)} chars, alternative method)")
else:
    engine_block = m.group(0)
    code_without_engine = code[:m.start()] + code[m.end():]
    print(f"   ✓ Engine extracted ({len(engine_block)} chars)")

# ─── Find insertion point: after `def execute` or `def safe_query` ───
print("\n[2/3] Finding insertion point ...")

# Look for the end of execute() or safe_query() helpers (these exist early in app.py)
# We want to insert right after these helpers, before any @app.route

# Strategy: find the FIRST @app.route or @login_required and insert engine just before it
first_route_match = re.search(r"\n@app\.route\(", code_without_engine)
if not first_route_match:
    print("❌ Could not find first @app.route")
    exit(1)

insert_pos = first_route_match.start()

# Find the start of the line (so we insert cleanly before any preceding comments)
# Go back to the last \n\n before insert_pos
back_pos = code_without_engine.rfind("\n\n", 0, insert_pos)
if back_pos > 0:
    insert_pos = back_pos + 2  # after the double newline

print(f"   ✓ Will insert engine at position {insert_pos} (before first @app.route)")

# ─── Insert engine at top ───
print("\n[3/3] Reordering ...")

new_code = code_without_engine[:insert_pos] + engine_block + "\n\n" + code_without_engine[insert_pos:]

# Validate syntax
try:
    ast.parse(new_code)
    with open('app.py', 'w') as f:
        f.write(new_code)
    print("   ✓ Engine moved to top, syntax valid")
except SyntaxError as e:
    print(f"   ❌ Syntax error after reorder: {e}")
    print(f"   Restoring backup ...")
    shutil.copy(f'app.py.bak_hotfix_{TS}', 'app.py')
    exit(1)

print("\n" + "="*70)
print("✅ HOTFIX COMPLETE")
print("="*70)
print(f"""
📦 Backup: app.py.bak_hotfix_{TS}

🚀 Now restart Flask:
   lsof -ti:5002 | xargs kill -9 2>/dev/null
   nohup python3 app.py > /tmp/flask_strict.log 2>&1 < /dev/null & disown
   sleep 3 && lsof -ti:5002 && echo "Flask is running ✓" || tail -30 /tmp/flask_strict.log
""")
