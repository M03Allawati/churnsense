"""
═══════════════════════════════════════════════════════════════
CLEANUP DUPLICATE ROUTES + Create Accurate E2E Test
═══════════════════════════════════════════════════════════════
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy('app.py', f'app.py.bak_cleanup_{TS}')

print("="*70)
print("🧹 CLEANUP DUPLICATE ROUTES")
print("="*70)

with open('app.py') as f: code = f.read()

# ═══════════════════════════════════════════════════
# STRATEGY: Remove OLD duplicate routes, keep the new comprehensive ones
# ═══════════════════════════════════════════════════

# 1. Remove old /hrbp/departments (keep newer /business-partner/dashboard)
#    But /business-partner/dashboard is different function. So:
#    Keep BOTH but make sure /hrbp/* work too
#    Better: redirect old to new

# Better strategy: ADD the missing routes as aliases
# Need routes for:
#   /business-partner/departments (currently only /hrbp/departments)
#   /business-partner/insights (currently only /hrbp/insights)
#   /business-partner/reports (currently only /hrbp/reports)

# The functions hrbp_departments, hrbp_insights, hrbp_reports ALREADY EXIST
# They just have URL /hrbp/* but our E2E test uses /business-partner/*

# Easiest fix: Add additional @app.route decorators to existing functions

print("\n[1] Adding URL aliases for HRBP routes ...")

# Add /business-partner/departments alias
old1 = "@app.route('/hrbp/departments')\n@login_required\n@_require_hr_type('business_partner', 'generalist')\ndef hrbp_departments():"
new1 = "@app.route('/hrbp/departments')\n@app.route('/business-partner/departments')\n@login_required\n@_require_hr_type('business_partner', 'generalist')\ndef hrbp_departments():"
if old1 in code and "/business-partner/departments" not in code:
    code = code.replace(old1, new1)
    print("   ✅ Added /business-partner/departments alias")

old2 = "@app.route('/hrbp/insights')\n@login_required\n@_require_hr_type('business_partner', 'generalist')\ndef hrbp_insights():"
new2 = "@app.route('/hrbp/insights')\n@app.route('/business-partner/insights')\n@login_required\n@_require_hr_type('business_partner', 'generalist')\ndef hrbp_insights():"
if old2 in code and "/business-partner/insights" not in code:
    code = code.replace(old2, new2)
    print("   ✅ Added /business-partner/insights alias")

old3 = "@app.route('/hrbp/reports')\n@login_required\n@_require_hr_type('business_partner', 'generalist')\ndef hrbp_reports():"
new3 = "@app.route('/hrbp/reports')\n@app.route('/business-partner/reports')\n@login_required\n@_require_hr_type('business_partner', 'generalist')\ndef hrbp_reports():"
if old3 in code and "/business-partner/reports" not in code:
    code = code.replace(old3, new3)
    print("   ✅ Added /business-partner/reports alias")

# 2. Add /operations/records alias for ops_records (currently on /manager/users)
print("\n[2] Adding /operations/records alias ...")
old_ops = "@app.route('/manager/users')"
# Find context — only the ops_records function
# Find the line containing ops_records
m = re.search(r"(@app\.route\(['\"]/manager/users['\"]\)\s*\n)((?:@\w+(?:\([^)]*\))?\s*\n)+)(def ops_records)", code)
if m and "/operations/records" not in code:
    new_block = "@app.route('/manager/users')\n@app.route('/operations/records')\n" + m.group(2) + m.group(3)
    code = code.replace(m.group(0), new_block)
    print("   ✅ Added /operations/records alias")

# 3. /compensation/* aliases (currently /comp/*)
print("\n[3] Adding /compensation/* aliases ...")
for old_url, new_url in [
    ('/comp/salary', '/compensation/salary'),
    ('/comp/equity', '/compensation/equity'),
    ('/comp/benefits', '/compensation/benefits'),
    ('/comp/bonuses', '/compensation/bonuses'),
    ('/comp/benchmarks', '/compensation/benchmarks'),
]:
    old = f"@app.route('{old_url}')"
    new = f"@app.route('{old_url}')\n@app.route('{new_url}')"
    if old in code and new_url not in code:
        # Make sure we only replace where the route is followed by @login_required (the actual route, not just text)
        pattern = re.compile(re.escape(old) + r"\s*\n(\s*@login_required)")
        code = pattern.sub(new + r"\n\1", code, count=1)
        print(f"   ✅ Added {new_url}")

# 4. /learning/* aliases (currently /ld/*)
print("\n[4] Adding /learning/* aliases ...")
for old_url, new_url in [
    ('/ld/catalog', '/learning/catalog'),
    ('/ld/skills', '/learning/skills'),
    ('/ld/assignments', '/learning/assignments'),
    ('/ld/certifications', '/learning/certifications'),
    ('/ld/gaps', '/learning/gaps'),
]:
    old = f"@app.route('{old_url}')"
    new = f"@app.route('{old_url}')\n@app.route('{new_url}')"
    if old in code and new_url not in code:
        pattern = re.compile(re.escape(old) + r"\s*\n(\s*@login_required)")
        code = pattern.sub(new + r"\n\1", code, count=1)
        print(f"   ✅ Added {new_url}")

# Validate
try:
    ast.parse(code)
    with open('app.py', 'w') as f: f.write(code)
    print("\n   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"\n   ❌ SYNTAX ERROR at line {e.lineno}: {e.msg}")
    shutil.copy(f'app.py.bak_cleanup_{TS}', 'app.py')
    exit(1)

print("\n" + "="*70)
print("✅ CLEANUP COMPLETE")
print("="*70)
print(f"""
URL aliases added:
  /business-partner/departments → hrbp_departments
  /business-partner/insights    → hrbp_insights
  /business-partner/reports     → hrbp_reports
  /operations/records           → ops_records
  /compensation/* (5)           → cb_*
  /learning/* (5)               → ld_*

🚀 NEXT:
1. Kill old Flask: lsof -ti:5002 | xargs kill -9
2. Restart: bash ~/Downloads/START_FLASK.sh
3. Run test: python3 E2E_TEST_V2.py

↩️ Rollback: cp app.py.bak_cleanup_{TS} app.py
""")
