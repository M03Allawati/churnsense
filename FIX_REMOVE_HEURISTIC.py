"""
🎯 FIX — Remove leftover apply_job_category_adjustment() call
=================================================================
The V2 update removed the function definition but forgot to remove
the call inside the /predict route. This script removes the orphan call.

Run from CHURN copy 3/web folder:
    python3 FIX_REMOVE_HEURISTIC.py
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

if not APP_PY.exists():
    print(f"❌ app.py not found")
    sys.exit(1)

print("="*65)
print("  🎯 FIX — Remove orphan apply_job_category_adjustment call")
print("="*65 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_orphan'))
print("💾 Backup: app.py.bak_orphan\n")

with open(APP_PY, 'r', encoding='utf-8') as f:
    code = f.read()

# Pattern 1: Remove the call line and the comment above it
patterns_to_remove = [
    # The full block with comment
    r'\n\s*#\s*──\s*PHASE 4:\s*Apply job category adjustment\s*──\s*\n\s*prob,\s*job_multiplier\s*=\s*apply_job_category_adjustment\([^)]+\)\s*\n',
    # Just the assignment line (fallback)
    r'\n\s*prob,\s*job_multiplier\s*=\s*apply_job_category_adjustment\([^)]+\)\s*\n',
    # Just the function call alone (another fallback)
    r'\s*apply_job_category_adjustment\([^)]+\)\s*\n',
]

removed = 0
for pat in patterns_to_remove:
    matches = re.findall(pat, code)
    for m in matches:
        code = code.replace(m, '\n', 1)
        removed += 1
        print(f"  ✅ Removed orphan call")

# Also: any references to job_multiplier variable that are now undefined
# Replace them with safe defaults
if 'job_multiplier' in code:
    code = re.sub(
        r'\bjob_multiplier\b(?!\s*=)',
        '1.0',
        code
    )
    print("  ✅ Replaced job_multiplier references with 1.0")

# Also remove any leftover heuristic function definitions if they exist
heuristic_funcs = [
    (r'def apply_job_category_adjustment\([^)]*\):.*?(?=\ndef |\nclass |\n@app\.route)', 'apply_job_category_adjustment'),
    (r'def calculate_risk_adjustment\([^)]*\):.*?(?=\ndef |\nclass |\n@app\.route)', 'calculate_risk_adjustment'),
]
for pat, name in heuristic_funcs:
    matches = re.findall(pat, code, re.DOTALL)
    for m in matches:
        code = code.replace(m, '', 1)
        print(f"  ⚠️  Removed leftover function: {name}")

with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(code)

print(f"\n  ✅ {removed} orphan call(s) removed")
print("\n" + "="*65)
print("  ✅ FIX APPLIED!")
print("="*65)
print("""
📋 What was fixed:
  ✅ Removed orphan apply_job_category_adjustment() call
  ✅ Replaced job_multiplier references with 1.0
  ✅ Cleaned up any leftover heuristic functions

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

The V2 ML model already learned Job Category patterns from the training
data, so applying a manual multiplier on top is incorrect — the V2 model
returns the final probability directly.
""")
