"""
🎯 FIX — Direct injection (precise, targeted)
=================================================================
The predict() function uses these exact variable names:
  age, sal, yrs, dept, bal, job_sat, overtime, monthly_ot,
  distance, last_promo, performance, iid

This script does TWO precise edits:
  1. Insert the analyzer call right BEFORE 'result = {' line
  2. Add 'churn_causes=churn_causes' to the render_template call

Run from CHURN copy 3/web folder:
    python3 FIX_DIRECT.py
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*70)
print("  🎯 FIX — Direct Targeted Injection")
print("="*70 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_direct'))
print("💾 Backup: app.py.bak_direct\n")

with open(APP_PY, 'r', encoding='utf-8') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════
# EDIT 1: Insert analyzer call before 'result = {'
# ═══════════════════════════════════════════════════════════════
print("🔨 Edit 1: Inserting analyzer call ...\n")

# Look for the exact pattern: indentation + result = {
result_dict_pattern = re.compile(
    r'(\n\s+)(result\s*=\s*\{[\s\S]*?\}\s*\n)',
    re.MULTILINE
)

matches = list(result_dict_pattern.finditer(code))
if not matches:
    print("  ❌ Could not find 'result = {' pattern")
    sys.exit(1)

# Find the one in predict() function - it's the one before "return render_template('index.html', result=result"
target = None
for m in matches:
    after = code[m.end():m.end()+500]
    if "render_template('index.html', result=result" in after:
        target = m
        break

if not target:
    # Fallback: take the last one (most likely to be predict)
    target = matches[-1]

indent = target.group(1).lstrip('\n').rstrip(' ')[0:8] if target.group(1) else '        '
# Match the indent from existing code
existing_indent_match = re.match(r'\n(\s*)result', target.group(0))
if existing_indent_match:
    indent = existing_indent_match.group(1)

print(f"  Detected indentation: {len(indent)} spaces")

analyzer_block = f"""
{indent}# ── Build employee data for cause analysis ──
{indent}try:
{indent}    emp_data_for_analysis = {{
{indent}        'age':                   age,
{indent}        'salary':                sal,
{indent}        'years':                 yrs,
{indent}        'work_life_balance':     bal,
{indent}        'job_satisfaction':      job_sat,
{indent}        'overtime':              'Yes' if overtime == 1 else 'No',
{indent}        'monthly_overtime':      monthly_ot,
{indent}        'distance_from_home':    distance,
{indent}        'last_promotion_years':  last_promo,
{indent}        'performance_rating':    performance,
{indent}    }}
{indent}    # Add V2 fields if they exist (Phase 2 additions)
{indent}    for k in ('completion_rate','certs_count','courses_count','training_hrs'):
{indent}        if k in dir():
{indent}            mapped = {{
{indent}                'completion_rate':'task_completion_rate',
{indent}                'certs_count':'certifications_count',
{indent}                'courses_count':'courses_completed',
{indent}                'training_hrs':'training_hours',
{indent}            }}[k]
{indent}            emp_data_for_analysis[mapped] = locals().get(k)
{indent}    churn_causes = analyze_churn_causes(emp_data_for_analysis, iid)
{indent}except Exception as _ce:
{indent}    log.warning(f"Cause analysis failed: {{_ce}}")
{indent}    churn_causes = None

"""

# Insert the analyzer block right before 'result = {'
insert_point = target.start()
new_code = code[:insert_point] + '\n' + analyzer_block + code[insert_point:]
print("  ✅ Analyzer call inserted before 'result = {' block\n")

# ═══════════════════════════════════════════════════════════════
# EDIT 2: Add churn_causes to render_template call
# ═══════════════════════════════════════════════════════════════
print("🔨 Edit 2: Adding churn_causes to render_template ...\n")

# Find: return render_template('index.html', result=result, error=error, form=form,
#                              hr_recipients=hr_recipients, email_sent=email_sent)
render_pattern = re.compile(
    r"(return render_template\('index\.html',\s*result=result[^)]+)\)",
    re.DOTALL
)
m = render_pattern.search(new_code)
if m:
    old_render = m.group(0)
    inner = m.group(1).rstrip().rstrip(',')
    new_render = inner + ', churn_causes=churn_causes)'
    new_code = new_code.replace(old_render, new_render, 1)
    print("  ✅ render_template now passes churn_causes\n")
else:
    print("  ⚠️  Could not find render_template — manual check needed\n")

# Save
with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(new_code)

# Verify
with open(APP_PY, 'r', encoding='utf-8') as f:
    final = f.read()

count = final.count('churn_causes')
print("="*70)
print(f"  ✅ Result: 'churn_causes' appears {count} times in app.py")
print("="*70)
print("""
📋 Expected count: ≥ 4
  • def analyze_churn_causes (the function)         = 1
  • emp_data_for_analysis dict (the new code)       = 1
  • churn_causes = analyze_churn_causes(...)        = 1
  • churn_causes=churn_causes in render_template    = 1+

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
  1. Open http://192.168.0.121:5002/predict
  2. Login as superadmin
  3. Fill the form completely
  4. Click 'Analyse Churn Risk'
  5. Below the result you should see:
     - 🎯 Personal Analysis (Critical/Warning/Strengths cards)
     - 📊 Top Causes in Your Institution
""")
