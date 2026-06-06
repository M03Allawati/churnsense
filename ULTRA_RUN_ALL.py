"""
🎯 ULTRA RUN ALL — Execute all 8 UX improvements in order
============================================================
Runs Ultra 1 → 8 sequentially. Each is independent.

Order matters:
  1. SIDEBAR     — Role-based smart sidebar
  2. DASHBOARD   — Action items + Quick actions
  3. CROSS_LINKS — Inter-page navigation
  4. SEARCH      — Global search + activity feed
  5. CLARITY     — Workflow diagrams + step subtitles
  6. ONBOARDING  — First-login welcome banner
  7. NOTIFS      — Notification bell + API
  8. AUTO_NOTIFS — Wire notifications to events

Run from CHURN copy 3/web folder:
    python3 ULTRA_RUN_ALL.py
"""
import os, sys, subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()

print("="*72)
print("  🎯 ULTRA RUN ALL — 8 UX Improvements")
print("="*72 + "\n")

scripts = [
    ('1', 'ULTRA1_SIDEBAR.py',          'Role-based smart sidebar'),
    ('2', 'ULTRA2_DASHBOARD.py',        'Smart dashboard + quick actions'),
    ('3', 'ULTRA3_CROSS_LINKS.py',      'Cross-page navigation links'),
    ('4', 'ULTRA4_SEARCH_NOTIFY.py',    'Global search + activity feed'),
    ('5', 'ULTRA5_WORKFLOW_CLARITY.py', 'Workflow diagrams + step subtitles'),
    ('6', 'ULTRA6_ONBOARDING.py',       'First-login onboarding banner'),
    ('7', 'ULTRA7_NOTIFICATIONS.py',    'Notification bell + API'),
    ('8', 'ULTRA8_AUTO_NOTIFS.py',      'Auto-notification triggers'),
]

results = []
for letter, fname, desc in scripts:
    path = SCRIPT_DIR / fname
    print(f"\n{'─'*72}")
    print(f"  ▶️  ULTRA {letter}: {desc}")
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
        # Show last 20 lines
        for line in out[-20:]:
            if line.strip():
                print('  ' + line)
        if result.stderr:
            print('  STDERR:', result.stderr[:400])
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
print("  📊 ULTRA SUMMARY")
print("="*72)
for letter, ok, msg in results:
    emoji = '✅' if ok else '❌'
    print(f"  {emoji} ULTRA {letter}: {msg}")

successful = sum(1 for _, ok, _ in results if ok)
total = len(results)
print(f"\n  Total: {successful}/{total} successful")

if successful == total:
    print("""
  🎉 ALL ULTRA IMPROVEMENTS APPLIED!

  🚀 Restart Flask:
     lsof -ti:5002 | xargs kill -9; python3 app.py

  🧪 Test these new features:

  PER ROLE TEST:
  --------------
  1. employee (Ahmed): My Dashboard shows pending self-assessment
     → Onboarding banner on first login
     → Notification bell shows new assignments

  2. hr_employee (Flower): Quick actions for Predict/History
     → Search bar in header (Ctrl+K)
     → Activity feed on dashboard

  3. hr_head (Fatma): Full sidebar with Reviews + Dept Heads
     → Onboarding banner with admin tips
     → Notifications when team submits

  4. institution_manager (Mohsin):  Manage Users + Portal
     → All HR features
     → High-risk prediction alerts

  5. super_admin: Everything + Institutions + Audit Log
     → All notification triggers
     → Cross-tenant search

  FLOW TEST:
  ----------
  1. HR Head creates review for Ahmed
     → Ahmed gets notification
     → Supervisor gets notification

  2. Ahmed submits self-assessment
     → Supervisor gets notification

  3. Supervisor finalizes
     → Ahmed gets notification

  4. Run HIGH-risk prediction
     → HR Heads get notification
""")
else:
    print(f"\n  ⚠️  {total - successful} ULTRA(s) had issues. Review output above.")
