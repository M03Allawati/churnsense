"""
🎯 FIX FIELD NAMES — Align template field names with backend expectations
==========================================================================
The wizard template uses `job_satisfaction` but app.py reads form['job_sat'].
Fix: rename the field in index.html to match (job_satisfaction → job_sat).

Also check other field mismatches.

Run from CHURN copy 3/web folder:
    python3 FIX_FIELD_NAMES.py
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
INDEX_HTML = SCRIPT_DIR / "templates" / "index.html"
APP_PY = SCRIPT_DIR / "app.py"

print("="*72)
print("  🎯 FIX FIELD NAMES — Template vs Backend Alignment")
print("="*72 + "\n")

# Backup
shutil.copy(INDEX_HTML, INDEX_HTML.with_suffix('.html.bak_fields'))
print("💾 Backup: index.html.bak_fields\n")

# Read app.py to find what field names it expects
with open(APP_PY, 'r') as f:
    app_code = f.read()
with open(INDEX_HTML, 'r') as f:
    html = f.read()

# ═══════════════════════════════════════════════════════════════
# Find what field names predict() actually reads from form
# ═══════════════════════════════════════════════════════════════
predict_start = app_code.find('def predict():')
predict_end = app_code.find('\n@app.route', predict_start + 1)
if predict_end < 0:
    predict_end = predict_start + 8000
predict_body = app_code[predict_start:predict_end]

# Find all form['xxx'] and form.get('xxx') references
form_fields = set()
for match in re.finditer(r"form\[['\"](\w+)['\"]\]", predict_body):
    form_fields.add(match.group(1))
for match in re.finditer(r"form\.get\(['\"](\w+)['\"]", predict_body):
    form_fields.add(match.group(1))

print(f"📋 Fields read by /predict POST:")
for f in sorted(form_fields):
    print(f"  • {f}")

# ═══════════════════════════════════════════════════════════════
# Find current name= attributes in the form
# ═══════════════════════════════════════════════════════════════
template_fields = set()
for match in re.finditer(r'name=["\'](\w+)["\']', html):
    template_fields.add(match.group(1))

print(f"\n📋 Fields in template:")
relevant = template_fields & {
    'age','salary','years','dept','department','balance','overtime','job_sat',
    'job_satisfaction','monthly_ot','distance','last_promo','performance',
    'employee_name','job_category','job_subtype'
}
for f in sorted(relevant):
    print(f"  • {f}")

# ═══════════════════════════════════════════════════════════════
# Build alignment map: template name → expected backend name
# ═══════════════════════════════════════════════════════════════
# These are the known mappings based on what we know
renames = {}

# job_satisfaction → job_sat
if 'job_sat' in form_fields and 'job_satisfaction' in template_fields:
    renames['job_satisfaction'] = 'job_sat'

print(f"\n🔨 Renames needed:")
if renames:
    for old, new in renames.items():
        print(f"  • {old} → {new}")
else:
    print("  (none auto-detected)")

# Apply renames in HTML
for old, new in renames.items():
    # Replace name="xxx"
    html = re.sub(r'(name=["\'])' + re.escape(old) + r'(["\'])', r'\1' + new + r'\2', html)
    # Replace form.xxx in Jinja (e.g., {{ form.job_satisfaction }} → {{ form.job_sat }})
    html = html.replace('form.' + old, 'form.' + new)
    # Replace form.get('xxx')
    html = re.sub(r"form\.get\(['\"]" + re.escape(old) + r"['\"]", "form.get('" + new + "'", html)
    # Replace input[name="xxx"] in JS
    html = html.replace("name=\"" + old + "\"", "name=\"" + new + "\"")
    html = html.replace("name='" + old + "'", "name='" + new + "'")
    print(f"  ✅ Renamed {old} → {new}")

# Save
with open(INDEX_HTML, 'w') as f:
    f.write(html)

# ═══════════════════════════════════════════════════════════════
# Verify the fix
# ═══════════════════════════════════════════════════════════════
print(f"\n🔍 Verification:")
with open(INDEX_HTML, 'r') as f:
    final_html = f.read()

# Check all form fields exist in template
required_backend_fields = {
    'age', 'salary', 'years', 'dept', 'balance', 'overtime',
    'job_sat', 'monthly_ot', 'distance', 'last_promo', 'performance'
}
template_fields_after = set()
for match in re.finditer(r'name=["\'](\w+)["\']', final_html):
    template_fields_after.add(match.group(1))

missing = required_backend_fields - template_fields_after
if missing:
    print(f"  ⚠️  Still missing in template: {missing}")
else:
    print(f"  ✅ All required fields present in template")

# Show specifically job_sat
if 'job_sat' in final_html:
    print(f"  ✅ 'job_sat' field present in HTML")
if 'job_satisfaction' in final_html:
    count = final_html.count('job_satisfaction')
    print(f"  ⚠️  'job_satisfaction' still appears {count} times (may be in comments)")

print("\n" + "="*72)
print("  ✅ FIX APPLIED!")
print("="*72)
print("""
🚀 Refresh your browser (Cmd+Shift+R for hard reload) and try again.
   No Flask restart needed (template changes only).

🧪 Test:
   1. Go to /predict
   2. Fill the wizard from Step 1 to Step 5
   3. Click 🔮 Analyse Churn Risk
   4. Should now work without the field name error!
""")
