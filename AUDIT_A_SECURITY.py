"""
🎯 AUDIT FIX A — Critical Security Role Checks
================================================
Fixes the 3 critical role-based access gaps:

  1. /upload (bulk CSV)         → restrict to hr_head, manager, super_admin
  2. /employees/new             → restrict to hr_head, manager, super_admin
  3. /predict hr_recipients     → include ALL HR (employees + heads + manager)

Run from CHURN copy 3/web folder:
    python3 AUDIT_A_SECURITY.py
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*72)
print("  🎯 AUDIT FIX A — Critical Security Role Checks")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_audit_a'))
print("💾 Backup: app.py.bak_audit_a\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════
# FIX 1: /upload — add role check
# ═══════════════════════════════════════════════════════════════
print("🔨 Fix 1: Adding role check to /upload ...\n")

# Find the upload function
upload_pat = re.search(
    r"(@app\.route\(['\"]\/upload['\"][^)]*\)\s*\n@login_required\s*\ndef upload_csv\(\):\s*\n)",
    code
)
if upload_pat:
    # Check if role check already exists
    upload_start = upload_pat.end()
    upload_body_preview = code[upload_start:upload_start + 500]
    if "role not in ('hr_head'" not in upload_body_preview and "user_role not in" not in upload_body_preview:
        # Inject role check
        role_check = (
            '    # Audit Fix A: Restrict bulk upload to authorized roles\n'
            '    user_role = session.get(\'role\', \'\')\n'
            '    allowed = (\'hr_head\', \'institution_manager\', \'super_admin\')\n'
            '    if user_role not in allowed:\n'
            '        flash(f\'Only HR Head, Manager, or Super Admin can bulk upload. Your role: {user_role}\', \'error\')\n'
            '        return redirect(url_for(\'predict\'))\n'
        )
        code = code[:upload_start] + role_check + code[upload_start:]
        print("  ✅ Role check added to /upload")
    else:
        print("  ℹ️  /upload already has role check")
else:
    print("  ⚠️  Could not find /upload route")

# ═══════════════════════════════════════════════════════════════
# FIX 2: /employees/new — add role check
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Fix 2: Adding role check to /employees/new ...\n")

emp_new_pat = re.search(
    r"(@app\.route\(['\"]\/employees\/new['\"][^)]*\)\s*\n@login_required\s*\ndef employee_new\(\):\s*\n\s*\"\"\".*?\"\"\"\s*\n)",
    code, re.DOTALL
)
if not emp_new_pat:
    # Try without docstring
    emp_new_pat = re.search(
        r"(@app\.route\(['\"]\/employees\/new['\"][^)]*\)\s*\n@login_required\s*\ndef employee_new\(\):\s*\n)",
        code
    )

if emp_new_pat:
    insert_at = emp_new_pat.end()
    body_preview = code[insert_at:insert_at + 500]
    if "user_role not in" not in body_preview and "role not in" not in body_preview:
        role_check = (
            '    # Audit Fix A: Restrict employee creation to authorized roles\n'
            '    user_role = session.get(\'role\', \'\')\n'
            '    allowed_create = (\'hr_head\', \'institution_manager\', \'super_admin\')\n'
            '    if user_role not in allowed_create:\n'
            '        flash(f\'Only HR Head, Manager, or Super Admin can add employees. Your role: {user_role}\', \'error\')\n'
            '        return redirect(url_for(\'employees_list\'))\n'
        )
        code = code[:insert_at] + role_check + code[insert_at:]
        print("  ✅ Role check added to /employees/new")
    else:
        print("  ℹ️  /employees/new already has role check")
else:
    print("  ⚠️  Could not find /employees/new route")

# ═══════════════════════════════════════════════════════════════
# FIX 3: /predict hr_recipients — include ALL HR
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Fix 3: Expanding hr_recipients to include all HR ...\n")

# Find the hr_recipients query in /predict
old_hr_query = """    if selected_iid and uid:
        hr_recipients = query(
            "SELECT full_name, email, role FROM users WHERE institution_id=%s AND role IN ('hr_head','institution_manager') AND is_active=1 AND id != %s",
            (selected_iid, uid)
        ) or []"""

new_hr_query = """    if selected_iid and uid:
        hr_recipients = query(
            "SELECT full_name, email, role FROM users WHERE institution_id=%s AND role IN ('hr_head','institution_manager','hr_employee') AND is_active=1 AND id != %s",
            (selected_iid, uid)
        ) or []"""

if old_hr_query in code:
    code = code.replace(old_hr_query, new_hr_query)
    print("  ✅ hr_recipients now includes hr_employee")
else:
    # Try a more flexible pattern
    hr_pat = re.compile(
        r"(hr_recipients = query\(\s*\n?\s*\"SELECT full_name, email, role FROM users WHERE institution_id=%s AND role IN \()'hr_head','institution_manager'(\)[^)]+\))",
        re.DOTALL
    )
    m = hr_pat.search(code)
    if m:
        new = m.group(1) + "'hr_head','institution_manager','hr_employee'" + m.group(2)
        code = code.replace(m.group(0), new)
        print("  ✅ hr_recipients expanded (alternative pattern)")
    else:
        print("  ℹ️  hr_recipients query pattern not found or already updated")

# ═══════════════════════════════════════════════════════════════
# Validate
# ═══════════════════════════════════════════════════════════════
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("\n  ✅ app.py is syntactically valid")
except SyntaxError as e:
    print(f"\n  ❌ Syntax error at line {e.lineno}: {e.msg}")
    sys.exit(1)

print("\n" + "="*72)
print("  ✅ AUDIT FIX A COMPLETE!")
print("="*72)
print("""
📋 What was fixed:

  Security:
    ✅ /upload          restricted to hr_head, manager, super_admin
    ✅ /employees/new   restricted to hr_head, manager, super_admin

  Functionality:
    ✅ /predict email notification now includes hr_employee recipients

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Login as hr_employee (flowerallawati3@gmail.com)
   2. Try /upload → should be blocked with "Only HR Head..." message
   3. Try /employees/new → same block
   4. Login as hr_head → both work ✅
   5. In /predict result page → email list now shows hr_employee colleagues too
""")
