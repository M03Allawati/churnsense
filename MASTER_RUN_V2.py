"""
🎯 MASTER RUNNER — Role-Based System Build
==============================================
Runs all 4 phases in correct order:

  Phase 1: Database Foundation (add dept_head role + columns)
  Phase 2: Permission Helpers (in app.py)
  Phase 3: Departments for all 38 institutions
  Phase 4: UI Dropdowns (employee_new, employee_edit)

Run from CHURN copy 3/web folder:
    python3 MASTER_RUN_V2.py
"""
import os
import sys
import subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()

print("="*72)
print("  🎯 MASTER RUNNER V2 — Role-Based System")
print("="*72 + "\n")

phases = [
    ('P1', 'P1_DB_FOUNDATION.py',          'Database Foundation'),
    ('P2', 'P2_PERMISSIONS.py',            'Permission Helpers'),
    ('P3', 'P3_DEPTS_ALL_INSTITUTIONS.py', 'Departments for 38 Institutions'),
    ('P4', 'P4_UI_DROPDOWNS.py',           'UI Dropdowns'),
]

results = []
for letter, fname, desc in phases:
    path = SCRIPT_DIR / fname
    print(f"\n{'─'*72}")
    print(f"  ▶️  PHASE {letter}: {desc}")
    print(f"     Running {fname} ...")
    print(f"{'─'*72}\n")

    if not path.exists():
        print(f"  ❌ MISSING: {fname}")
        results.append((letter, False, 'file missing'))
        continue

    try:
        result = subprocess.run(
            [sys.executable, str(path)],
            capture_output=True, text=True, timeout=120
        )
        out = result.stdout.split('\n')
        for line in out[-30:]:
            if line.strip():
                print('  ' + line)
        if result.stderr:
            print('  STDERR:', result.stderr[:400])
        ok = (result.returncode == 0)
        results.append((letter, ok, 'OK' if ok else f'exit {result.returncode}'))
    except subprocess.TimeoutExpired:
        print("  ❌ TIMEOUT")
        results.append((letter, False, 'timeout'))
    except Exception as e:
        print(f"  ❌ ERROR: {e}")
        results.append((letter, False, str(e)[:80]))

print("\n" + "="*72)
print("  📊 EXECUTION SUMMARY")
print("="*72)
for letter, ok, msg in results:
    emoji = '✅' if ok else '❌'
    print(f"  {emoji} PHASE {letter}: {msg}")

successful = sum(1 for _, ok, _ in results if ok)
total = len(results)
print(f"\n  Total: {successful}/{total} successful")

if successful == total:
    print("""
  🎉 ALL PHASES COMPLETE!

  🚀 Restart Flask:
     lsof -ti:5002 | xargs kill -9; python3 app.py

  🎯 What's now possible:
    ✅ dept_head role exists
    ✅ All 38 institutions have departments
    ✅ Dropdown UI in /employees/new + edit
    ✅ Permission helpers ready to use

  🧪 Test workflow:
    1. Login as Super Admin
    2. Select 'Test Institution' from dropdown
    3. Manage Users → Create:
       - HR Head
       - HR Employee
       - Dept Head for Computing Science
       - Regular Employee
    4. Login as HR Head → Add employees with dropdown ✨
    5. Login as Dept Head → Should only see own dept employees

  📋 Files created/modified:
    • departments table populated for 38 institutions
    • users.role ENUM has 'dept_head'
    • users.department_id column
    • departments.head_user_id column
    • app.py has 10+ permission helpers
    • employee_new.html / employee_edit.html use dropdowns
""")
else:
    print(f"\n  ⚠️  {total - successful} phase(s) failed. Review output above.")
