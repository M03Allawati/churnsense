"""
🎯 FIX — UnboundLocalError: churn_causes not defined on GET requests
=====================================================================
The variable churn_causes is only defined inside `if request.method == 'POST':`
but it's referenced in render_template that runs for both GET and POST.

Solution: Initialize churn_causes = None at the top of predict() function.
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*70)
print("  🎯 FIX — Initialize churn_causes for GET requests")
print("="*70 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_unbound'))
print("💾 Backup: app.py.bak_unbound\n")

with open(APP_PY, 'r', encoding='utf-8') as f:
    code = f.read()

# Find the predict() function
predict_match = re.search(r'def predict\(\):\s*\n', code)
if not predict_match:
    print("❌ Could not find predict() function")
    sys.exit(1)

# Find where the initial variables are declared
# Pattern: result = None ... error = None ... etc
# We want to add churn_causes = None right after the first batch of variable inits

# Look for the existing init pattern
init_pattern = re.compile(
    r'(def predict\(\):\s*\n'
    r'(\s+)result\s*=\s*None\s*\n)',
)
m = init_pattern.search(code)
if m:
    indent = m.group(2)
    # Check if churn_causes is already initialized at the top
    func_body_start = m.end()
    # Look in next 30 lines to see if churn_causes = is already there before request.method check
    next_chunk = code[func_body_start:func_body_start + 2000]
    if re.search(r'churn_causes\s*=\s*None', next_chunk[:next_chunk.find("if request.method")]):
        print("  ℹ️  churn_causes already initialized at top — skipping")
    else:
        # Insert churn_causes = None right after result = None
        new_init = m.group(0) + indent + 'churn_causes  = None\n'
        code = code.replace(m.group(0), new_init, 1)
        print("  ✅ Added 'churn_causes = None' at top of predict()")
else:
    # Fallback: find first line of predict and add
    print("  ⚠️  Could not match standard init pattern, trying fallback")
    fallback = re.search(r'(def predict\(\):\s*\n\s+)', code)
    if fallback:
        new = fallback.group(0) + '    churn_causes = None\n    '
        # Just find first line and prepend
        lines_after = code[fallback.end():].split('\n', 1)
        if lines_after:
            indent_match = re.match(r'(\s+)', lines_after[0])
            indent = indent_match.group(1) if indent_match else '    '
            insertion = f'{indent}churn_causes = None\n'
            code = code[:fallback.end()] + insertion + code[fallback.end():]
            print("  ✅ Added 'churn_causes = None' (fallback method)")

with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(code)

# Verify
with open(APP_PY, 'r', encoding='utf-8') as f:
    final = f.read()

count = final.count('churn_causes')
print(f"\n  📊 'churn_causes' appears {count} times in app.py")

print("\n" + "="*70)
print("  ✅ FIX APPLIED!")
print("="*70)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Open http://192.168.0.121:5002/predict (GET)
      → Should load without error
   2. Fill form and click 'Analyse Churn Risk' (POST)
      → Should show prediction + cards
""")
