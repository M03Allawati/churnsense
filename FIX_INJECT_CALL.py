"""
🎯 FIX — Inject analyze_churn_causes() call into /predict route
=====================================================================
The function exists but isn't being called. This script:
1. Finds the render_template call after a successful prediction
2. Inserts emp_data dict + analyze_churn_causes() call right before it
3. Adds churn_causes=churn_causes to the render_template arguments

Run from CHURN copy 3/web folder:
    python3 FIX_INJECT_CALL.py
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

if not APP_PY.exists():
    print("❌ app.py not found")
    sys.exit(1)

print("="*70)
print("  🎯 FIX — Inject analyze_churn_causes() call into /predict")
print("="*70 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_inject_call'))
print("💾 Backup: app.py.bak_inject_call\n")

with open(APP_PY, 'r', encoding='utf-8') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════
# Find render_template('index.html', ...) inside /predict
# We need the one that renders AFTER prediction (with risk= or prob=)
# ═══════════════════════════════════════════════════════════════
print("🔍 Searching for prediction render_template calls...\n")

# Find all render_template('index.html', ...) calls
render_pattern = re.compile(
    r"return\s+render_template\(\s*['\"]index\.html['\"]\s*,\s*"
    r"((?:[^()]|\([^)]*\))*?)"
    r"\)",
    re.DOTALL
)

matches = list(render_pattern.finditer(code))
print(f"  Found {len(matches)} render_template('index.html') call(s)\n")

target_match = None
for i, m in enumerate(matches):
    inner = m.group(1)
    has_risk = 'risk=' in inner
    has_prob = 'prob=' in inner or 'probability=' in inner
    has_causes = 'churn_causes' in inner
    print(f"  Call #{i+1}: risk={has_risk} prob={has_prob} churn_causes={has_causes}")
    if (has_risk or has_prob) and not has_causes:
        target_match = m
        target_idx = i

if not target_match:
    print("\n  ⚠️  No suitable render_template found.")
    print("  Either churn_causes is already wired up, or pattern is unusual.")
    sys.exit(0)

print(f"\n  ✅ Will modify call #{target_idx+1}\n")

# ═══════════════════════════════════════════════════════════════
# Build the injection (employee_data dict + analyzer call)
# ═══════════════════════════════════════════════════════════════
emp_data_block = '''
        # ── Build employee data for cause analysis ──
        try:
            emp_data_for_analysis = {
                'age':                   age,
                'salary':                sal,
                'years':                 yrs,
                'work_life_balance':     bal,
                'job_satisfaction':      job_sat,
                'overtime':              'Yes' if overtime == 1 else 'No',
                'monthly_overtime':      monthly_ot,
                'distance_from_home':    distance,
                'last_promotion_years':  last_promo,
                'performance_rating':    performance,
                'task_completion_rate':  completion_rate if 'completion_rate' in dir() else None,
                'certifications_count':  certs_count    if 'certs_count'    in dir() else None,
                'courses_completed':     courses_count  if 'courses_count'  in dir() else None,
                'training_hours':        training_hrs   if 'training_hrs'   in dir() else None,
            }
            churn_causes = analyze_churn_causes(emp_data_for_analysis, iid if 'iid' in dir() else None)
        except Exception as _ce:
            log.warning(f"churn cause analysis failed: {_ce}")
            churn_causes = None

'''

# Find the line containing the target render_template
render_start = target_match.start()
# Find the start of that line (last newline before render_start)
line_start = code.rfind('\n', 0, render_start) + 1

# Insert emp_data_block just before this line
old_render = target_match.group(0)
# Add churn_causes=churn_causes to the render arguments (before closing paren)
# We need to handle multiline render carefully

# Strip the trailing close paren and any whitespace
new_render = old_render.rstrip()
if new_render.endswith(')'):
    # Remove trailing ) and any trailing comma/whitespace before it
    inner_end = new_render.rfind(')')
    inner = new_render[:inner_end].rstrip()
    if inner.endswith(','):
        inner = inner.rstrip(',').rstrip()
    new_render = inner + ',\n            churn_causes=churn_causes)'

# Apply the replacement
before = code[:line_start]
after  = code[target_match.end():]
new_code = before + emp_data_block + '        ' + new_render + after

# Verify
if 'churn_causes=churn_causes' in new_code and 'emp_data_for_analysis' in new_code:
    print("  ✅ Injection successful")
else:
    print("  ⚠️  Injection may have failed — please review manually")

with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(new_code)

print("\n" + "="*70)
print("  ✅ FIX APPLIED!")
print("="*70)
print("""
📋 What was injected:
  • emp_data_for_analysis dict (uses already-defined variables)
  • churn_causes = analyze_churn_causes(emp_data, iid)
  • churn_causes=churn_causes added to render_template args

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Then test:
  1. Open http://192.168.0.121:5002/predict
  2. Fill ALL required fields
  3. Click 'Analyse Churn Risk'
  4. The cards should now appear below the prediction!

🔍 To verify it worked:
   grep -c "churn_causes" app.py
   → should be at least 4 (function def + dict + call + render arg)
""")
