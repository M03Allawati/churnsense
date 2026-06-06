"""
🎯 FIX FLASH IMPORT — Add 'flash' to Flask imports
====================================================
Phase 3 routes use flash() but it wasn't imported. Quick fix.
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*70)
print("  🎯 FIX FLASH IMPORT")
print("="*70 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_flash'))
print("💾 Backup: app.py.bak_flash\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# Find the Flask import line
flask_import_pat = re.compile(
    r'from flask import\s+([^)\n]+(?:\n\s+[^)\n]+)*)',
    re.MULTILINE
)
m = flask_import_pat.search(code)

if not m:
    print("❌ Could not find 'from flask import' line")
    sys.exit(1)

imports_block = m.group(1)
print(f"Current imports: {imports_block[:200]}...")

if 'flash' in imports_block:
    print("\n  ℹ️  'flash' is already in imports!")
    print("  Checking if it's being used correctly...")
else:
    # Add flash to imports
    # Find where the imports end (closing paren or newline without comma)
    # Simple approach: add flash to the comma-separated list
    new_imports = imports_block.rstrip(' \n\t,')
    new_imports = new_imports + ', flash'
    new_line = f'from flask import {new_imports}'
    old_line = f'from flask import {imports_block}'
    code = code.replace(old_line, new_line, 1)
    print(f"\n  ✅ Added 'flash' to Flask imports")

# Also check that get_user_by_id exists (used in my_reviews)
if 'def get_user_by_id' not in code:
    print("\n  ⚠️  get_user_by_id() function is missing — adding it")
    # Insert near the top, after other helper functions
    helper = '''

def get_user_by_id(user_id):
    """Fetch a user by ID."""
    return query("SELECT * FROM users WHERE id=%s", (user_id,), one=True)
'''
    # Find first @app.route to insert before
    first_route = code.find('\n@app.route(')
    if first_route > 0:
        code = code[:first_route] + helper + code[first_route:]
        print("  ✅ Added get_user_by_id() helper")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("\n  ✅ app.py is syntactically valid")
except SyntaxError as e:
    print(f"\n  ❌ Syntax error at line {e.lineno}: {e.msg}")
    sys.exit(1)

print("\n" + "="*70)
print("  ✅ FIX APPLIED!")
print("="*70)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Then test /reviews again
""")
