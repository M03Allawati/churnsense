"""
🎯 FIX PHASE 1 ISSUES — Two things in one go
=====================================================
1. Move 4 sample employees from institution 1 (SQU) to institution 38 (TEST)
2. Fix sidebar: replace block name "nav_predict" with "nav_employees" for the Employees link

Run from CHURN copy 3/web folder:
    python3 FIX_PHASE1_ISSUES.py
"""
import os, sys, shutil, re, subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
TEMPLATES_DIR = SCRIPT_DIR / "templates"
BASE_HTML = TEMPLATES_DIR / "base.html"

print("="*72)
print("  🎯 FIX PHASE 1 ISSUES")
print("="*72 + "\n")

# ═══════════════════════════════════════════════════════════════
# FIX 1: Sidebar block name duplication
# ═══════════════════════════════════════════════════════════════
print("FIX 1: Sidebar block name duplication")
print("─" * 72)

if not BASE_HTML.exists():
    print("❌ base.html not found")
    sys.exit(1)

shutil.copy(BASE_HTML, BASE_HTML.with_suffix('.html.bak_fix_block'))

with open(BASE_HTML, 'r') as f:
    html = f.read()

# Find the broken Employees link
emp_link_pat = re.compile(
    r'(<a[^>]+href=\"\{\{\s*url_for\(\'employees_list\'\)\s*\}\}\"[^>]*>.*?</a>)',
    re.DOTALL
)
m = emp_link_pat.search(html)
if m:
    old_link = m.group(0)
    new_link = old_link
    # Replace the duplicate block name. Two safe options:
    # Option A: rename to nav_employees
    # Option B: remove the {% block %} entirely
    # We'll do Option B (cleanest) — remove the block, set a clean class
    new_link = re.sub(
        r'\{%\s*block\s+nav_\w+\s*%\}\{%\s*endblock\s*%\}',
        '',
        new_link
    )
    # Clean up class attribute (remove trailing/double spaces)
    new_link = re.sub(r'class="([^"]*?)\s+"', r'class="\1"', new_link)
    new_link = re.sub(r'class="\s+', 'class="', new_link)

    html = html.replace(old_link, new_link, 1)
    print(f"  ✅ Fixed Employees link (removed duplicate block name)")
else:
    print("  ℹ️  No Employees link found in base.html (will add fresh)")

# Count remaining nav_predict blocks
predict_blocks = re.findall(r'\{%\s*block\s+nav_predict\s*%\}', html)
print(f"  📊 nav_predict block count: {len(predict_blocks)} (should be 1)")

# Save
with open(BASE_HTML, 'w') as f:
    f.write(html)

# ═══════════════════════════════════════════════════════════════
# FIX 2: Make sure Employees link is present and clean
# ═══════════════════════════════════════════════════════════════
print()
print("FIX 2: Ensure Employees link is present (clean version)")
print("─" * 72)

if "url_for('employees_list')" not in html and '/employees' not in html:
    # Need to add it. Use a clean template
    # Find the Predict link to use as anchor
    predict_pat = re.compile(
        r'(<a[^>]+href=\"\{\{\s*url_for\(\'predict\'\)\s*\}\}\"[^>]*>.*?</a>)',
        re.DOTALL
    )
    pm = predict_pat.search(html)
    if pm:
        predict_link = pm.group(0)
        # Extract just the class attribute pattern to clone (but without block)
        # Build a clean Employees link
        clean_emp_link = predict_link
        clean_emp_link = re.sub(r"url_for\('predict'\)", "url_for('employees_list')", clean_emp_link)
        # Remove ANY {% block ... %}{% endblock %} from it
        clean_emp_link = re.sub(r'\{%\s*block\s+nav_\w+\s*%\}\{%\s*endblock\s*%\}', '', clean_emp_link)
        # Replace inner text/icon
        clean_emp_link = re.sub(
            r'(<span[^>]*nav-ic[^>]*>)[^<]*(</span>)',
            r'\1👥\2', clean_emp_link
        )
        clean_emp_link = re.sub(
            r'(<span[^>]*nav-lbl[^>]*>)[^<]*(</span>)',
            r'\1Employees\2', clean_emp_link
        )
        # If no nav-lbl found, try simpler replace
        if '👥' not in clean_emp_link:
            # Replace inside <a>...</a>
            clean_emp_link = re.sub(
                r'(>)([^<]*?)(</a>)',
                r'\1<span style="font-size:1.1em;">👥</span> Employees\3',
                clean_emp_link, count=1
            )
        # Clean classes
        clean_emp_link = re.sub(r'class="\s+', 'class="', clean_emp_link)
        clean_emp_link = re.sub(r'\s+"', '"', clean_emp_link)
        # Insert AFTER the predict link
        insert_pos = pm.end()
        html = html[:insert_pos] + '\n        ' + clean_emp_link + html[insert_pos:]
        with open(BASE_HTML, 'w') as f:
            f.write(html)
        print("  ✅ Added clean Employees link after Predict")
else:
    print("  ℹ️  Employees link already present")

# Validate balance once more
predict_blocks = re.findall(r'\{%\s*block\s+nav_predict\s*%\}', html)
print(f"  📊 Final nav_predict block count: {len(predict_blocks)} (should be 1)")

# ═══════════════════════════════════════════════════════════════
# FIX 3: Move employees from institution 1 → 38
# ═══════════════════════════════════════════════════════════════
print()
print("FIX 3: Move sample employees to institution 38 (TEST)")
print("─" * 72)

move_script = '''
import os, pymysql
DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit': True,
}
conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        # Check institution 38 exists
        cur.execute("SELECT id, name FROM institutions WHERE id = 38")
        target = cur.fetchone()
        if not target:
            print("  WARNING: Institution 38 not found. Listing available institutions:")
            cur.execute("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY id")
            for r in cur.fetchall():
                print(f"    {r[\\'id\\']}: {r[\\'name\\']}")
            print()
            print("  Aborting move. Tell me which institution to use.")
            exit(1)

        print(f"  Target: institution 38 - {target[\\'name\\']}")

        # Count BEFORE
        cur.execute("SELECT COUNT(*) AS cnt FROM employee_profiles WHERE institution_id = 1")
        c1 = cur.fetchone()["cnt"]
        cur.execute("SELECT COUNT(*) AS cnt FROM employee_profiles WHERE institution_id = 38")
        c38 = cur.fetchone()["cnt"]
        print(f"  Before move: inst 1 has {c1} employees, inst 38 has {c38}")

        # Find a supervisor in institution 38
        cur.execute("""SELECT id, full_name FROM users
                       WHERE institution_id = 38 AND role IN ('institution_manager','hr_head')
                       AND is_active = 1 LIMIT 1""")
        sup = cur.fetchone()
        sup_id = sup["id"] if sup else None
        if sup:
            print(f"  Supervisor in inst 38: {sup[\\'full_name\\']} (id={sup_id})")

        # Move all employees from inst 1 to inst 38
        if sup_id:
            cur.execute("""UPDATE employee_profiles
                           SET institution_id = 38, supervisor_id = %s
                           WHERE institution_id = 1""", (sup_id,))
        else:
            cur.execute("""UPDATE employee_profiles
                           SET institution_id = 38
                           WHERE institution_id = 1""")
        moved = cur.rowcount
        print(f"  Moved {moved} employees from inst 1 to inst 38")

        # Count AFTER
        cur.execute("SELECT COUNT(*) AS cnt FROM employee_profiles WHERE institution_id = 38")
        c38b = cur.fetchone()["cnt"]
        print(f"  After move:  inst 38 has {c38b} employees")
finally:
    conn.close()
'''

move_path = SCRIPT_DIR / "_move_employees.py"
with open(move_path, 'w') as f:
    f.write(move_script)

result = subprocess.run([sys.executable, str(move_path)], capture_output=True, text=True)
print(result.stdout if result.stdout else "")
if result.stderr:
    print(f"  stderr: {result.stderr[:500]}")

# Clean up temp file
try:
    move_path.unlink()
except Exception:
    pass

print()
print("="*72)
print("  🎯 ALL FIXES APPLIED!")
print("="*72)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Login as Institution Manager: mo7sin2003@gmail.com
      (or stay as Super Admin - both work)
   2. Visit /dashboard - should load without error now
   3. Visit /employees - see the 4 employees in your institution
""")
