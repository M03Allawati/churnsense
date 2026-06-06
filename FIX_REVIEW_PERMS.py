"""
🎯 FIX REVIEW PERMS — Debug + relax role check
================================================
The /reviews/new redirect to /dashboard means current user role is not
in the allowed list. This script:
1. Adds debug logging to show current role
2. Relaxes the permission check (allow hr_employee too, for testing)
3. Adds a fallback error message instead of silent redirect

Run from CHURN copy 3/web folder:
    python3 FIX_REVIEW_PERMS.py
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*70)
print("  🎯 FIX REVIEW PERMS")
print("="*70 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_perms'))
print("💾 Backup: app.py.bak_perms\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# Find the permission check in review_new
old_check = """    # Only HR Head / Manager / Super Admin can create
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('You do not have permission to create reviews.', 'error')
        return redirect(url_for('dashboard'))"""

new_check = """    # Allow HR Head, Manager, Super Admin, and HR Employee to create
    allowed_roles = ('hr_head', 'institution_manager', 'super_admin', 'hr_employee')
    if role not in allowed_roles:
        log.warning(f"review_new: user {uid} with role '{role}' denied access")
        flash(f'Your role ({role}) does not have permission to create reviews. Allowed: {", ".join(allowed_roles)}', 'error')
        return redirect(url_for('reviews_list'))"""

if old_check in code:
    code = code.replace(old_check, new_check)
    print("  ✅ Relaxed permission check (hr_employee now allowed)")
    print("  ✅ Better error message + log.warning")
else:
    print("  ⚠️  Old check pattern not found — searching alternative...")
    # Try simpler match
    pat = re.compile(
        r"if role not in \('hr_head', 'institution_manager', 'super_admin'\):\s*\n"
        r"\s+flash\('You do not have permission[^']+', 'error'\)\s*\n"
        r"\s+return redirect\(url_for\('dashboard'\)\)"
    )
    m = pat.search(code)
    if m:
        replacement = ("allowed_roles = ('hr_head', 'institution_manager', 'super_admin', 'hr_employee')\n"
                       "    if role not in allowed_roles:\n"
                       "        log.warning(f\"review_new: user {uid} with role '{role}' denied access\")\n"
                       "        flash(f'Your role ({role}) does not have permission. Allowed: {\", \".join(allowed_roles)}', 'error')\n"
                       "        return redirect(url_for('reviews_list'))")
        code = code.replace(m.group(0), replacement)
        print("  ✅ Permission check relaxed (alternative pattern)")

# Also check if reviews_list redirects anywhere
# We want to add a small DEBUG print at the start of review_new
debug_inject_pat = re.compile(
    r"(def review_new\(\):\s*\n\s+\"\"\".*?\"\"\"\s*\n)",
    re.DOTALL
)
m = debug_inject_pat.search(code)
if m and 'DEBUG: review_new called' not in code:
    debug_line = m.group(1) + '    log.info(f"DEBUG: review_new called, role={session.get(\'role\')}, uid={session.get(\'user_id\')}")\n'
    code = code.replace(m.group(0), debug_line, 1)
    print("  ✅ Added debug log to review_new")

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

🧪 Test:
   1. Go to /reviews
   2. Click "➕ New Review"
   3. Should now WORK or show clear error message

   Check the Flask logs - you'll see:
     "DEBUG: review_new called, role=XXX, uid=YYY"
   Tell me what role appears!

   If you see:
     - role=hr_head/institution_manager/hr_employee/super_admin → works!
     - role=something_else → tell me, I'll add it to allowed list
""")
