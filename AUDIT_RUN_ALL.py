"""
🎯 AUDIT RUN ALL — Execute all audit fixes in order
=====================================================
Runs A → B → C → D+E in sequence.
Each is independent; failure of one doesn't break the others.

Run from CHURN copy 3/web folder:
    python3 AUDIT_RUN_ALL.py

Make sure these files are in the same folder:
    - AUDIT_A_SECURITY.py
    - AUDIT_B_EMPLOYEE_ROLE.py
    - AUDIT_C_DEPT_HEADS.py
    - AUDIT_DE_FINAL.py
"""
import os, sys, subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()

print("="*72)
print("  🎯 AUDIT RUN ALL — Complete System Cleanup")
print("="*72 + "\n")

scripts = [
    ('A', 'AUDIT_A_SECURITY.py',      'Critical security role checks'),
    ('B', 'AUDIT_B_EMPLOYEE_ROLE.py', 'Employee role + Phase 3 cleanup'),
    ('C', 'AUDIT_C_DEPT_HEADS.py',    'Department Heads system'),
    ('D+E', 'AUDIT_DE_FINAL.py',      'Role helpers + SA compliance'),
]

results = []
for letter, fname, desc in scripts:
    path = SCRIPT_DIR / fname
    print(f"\n{'─'*72}")
    print(f"  ▶️  AUDIT {letter}: {desc}")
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
        # Show abbreviated output (last 25 lines)
        out = result.stdout.split('\n')
        for line in out[-25:]:
            if line.strip():
                print('  ' + line)
        if result.stderr:
            print('  STDERR:', result.stderr[:300])
        ok = (result.returncode == 0)
        results.append((letter, ok, 'OK' if ok else f'exit code {result.returncode}'))
    except subprocess.TimeoutExpired:
        print(f"  ❌ TIMEOUT after 120s")
        results.append((letter, False, 'timeout'))
    except Exception as e:
        print(f"  ❌ ERROR: {e}")
        results.append((letter, False, str(e)[:100]))

# Final summary
print("\n" + "="*72)
print("  📊 AUDIT SUMMARY")
print("="*72)
for letter, ok, msg in results:
    emoji = '✅' if ok else '❌'
    print(f"  {emoji} AUDIT {letter}: {msg}")

successful = sum(1 for _, ok, _ in results if ok)
total = len(results)
print(f"\n  Total: {successful}/{total} successful")

if successful == total:
    print("""
  🎉 ALL AUDITS PASSED!

  🚀 Restart Flask:
     lsof -ti:5002 | xargs kill -9; python3 app.py

  🧪 Then test the system with each role.
""")
else:
    print(f"\n  ⚠️  {total - successful} audit(s) had issues. Review output above.")
