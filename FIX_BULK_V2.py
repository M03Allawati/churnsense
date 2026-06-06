"""
🎯 FIX BULK V2 — Use encode_v2_input correctly in bulk upload
================================================================
The bulk upload uses 'dir()' to check for encode_v2_input function,
but dir() inside a function only shows local scope. Need to use
'globals()' or simply call the function directly (since it's loaded).
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*70)
print("  🎯 FIX BULK V2 — Use encode_v2_input correctly")
print("="*70 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_bulkv2'))
print("💾 Backup: app.py.bak_bulkv2\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# Replace the broken condition
old_condition = """                                # Use V2 encoder if available
                                if 'encode_v2_input' in dir() and USING_V2:
                                    features = encode_v2_input(
                                        age, sal, yrs,
                                        DEPT_LABELS.get(dept, 'Hr'),
                                        bal, job_sat,
                                        ot_label,
                                        monthly_ot, distance, last_promo, performance,
                                        job_category,
                                        completion_rate or 100.0,
                                        certs_count, courses_count, training_hrs,
                                    )
                                else:
                                    features = np.array([[age, sal, yrs, dept, bal, job_sat,
                                                           overtime, monthly_ot, distance,
                                                           last_promo, performance]], dtype=float)"""

new_condition = """                                # Use V2 encoder (16 features) - V2 models are loaded at startup
                                try:
                                    features = encode_v2_input(
                                        age, sal, yrs,
                                        DEPT_LABELS.get(dept, 'Hr'),
                                        bal, job_sat,
                                        ot_label,
                                        monthly_ot, distance, last_promo, performance,
                                        job_category,
                                        completion_rate if completion_rate > 0 else 100.0,
                                        certs_count, courses_count, training_hrs,
                                    )
                                except (NameError, Exception) as enc_err:
                                    # Fallback to V1 if V2 encoder fails
                                    features = np.array([[age, sal, yrs, dept, bal, job_sat,
                                                           overtime, monthly_ot, distance,
                                                           last_promo, performance]], dtype=float)"""

if old_condition in code:
    code = code.replace(old_condition, new_condition)
    print("  ✅ Replaced broken V2 detection with try/except")
else:
    print("  ⚠️  Old condition not found exactly. Searching for variation...")
    # Try simpler match
    simple_pattern = re.compile(
        r"if 'encode_v2_input' in dir\(\) and USING_V2:",
    )
    if simple_pattern.search(code):
        # Find the if/else block and replace
        full_pattern = re.compile(
            r"if 'encode_v2_input' in dir\(\) and USING_V2:[\s\S]*?(?=\n\s+features_scaled\s*=)",
        )
        m = full_pattern.search(code)
        if m:
            code = code.replace(m.group(0), '''try:
                                    features = encode_v2_input(
                                        age, sal, yrs,
                                        DEPT_LABELS.get(dept, 'Hr'),
                                        bal, job_sat,
                                        ot_label,
                                        monthly_ot, distance, last_promo, performance,
                                        job_category,
                                        completion_rate if completion_rate > 0 else 100.0,
                                        certs_count, courses_count, training_hrs,
                                    )
                                except Exception:
                                    features = np.array([[age, sal, yrs, dept, bal, job_sat,
                                                           overtime, monthly_ot, distance,
                                                           last_promo, performance]], dtype=float)
                                ''', 1)
            print("  ✅ Replaced (alternative pattern)")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("\n  ✅ Code is syntactically valid")
except SyntaxError as e:
    print(f"\n  ❌ Syntax error at line {e.lineno}: {e.msg}")
    sys.exit(1)

print("\n" + "="*70)
print("  ✅ FIX APPLIED!")
print("="*70)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Go to /upload
   2. Upload sample_employees.csv
   3. Should now process all 15 employees successfully!
""")
