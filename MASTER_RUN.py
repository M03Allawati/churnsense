"""
🎯 MASTER RUNNER — Execute all 8 Stages
==========================================
Runs S1 → S8 in correct order. Each is independent.

Stages:
  S1 — Database Foundation (tables + columns)
  S2 — Auto-Review on HIGH/CRITICAL (link prediction → review)
  S3 — ML Context in Reviews (show ML data in review_view)
  S4 — Risk-Adapted Smart Weights (dynamic 30/70)
  S5 — Employee Health Score (living number)
  S6 — Smart Routing UI (3-mode chooser on dashboard)
  S7 — Action Recommendations Engine (AI suggestions)
  S8 — Intervention Tracking (log + measure HR actions)

Run from CHURN copy 3/web folder:
    python3 MASTER_RUN.py
"""
import os, sys, subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()

print("="*72)
print("  🎯 MASTER RUNNER — 8-Stage Intelligence Platform")
print("="*72 + "\n")

stages = [
    ('S1', 'S1_DATABASE.py',       'Database Foundation'),
    ('S2', 'S2_AUTO_REVIEW.py',    'Auto-Review on HIGH/CRITICAL'),
    ('S3', 'S3_ML_CONTEXT.py',     'ML Context in Reviews'),
    ('S4', 'S4_SMART_WEIGHTS.py',  'Risk-Adapted Smart Weights'),
    ('S5', 'S5_HEALTH_SCORE.py',   'Employee Health Score'),
    ('S6', 'S6_SMART_UI.py',       'Smart Routing UI'),
    ('S7', 'S7_ACTIONS.py',        'Action Recommendations'),
    ('S8', 'S8_INTERVENTIONS.py',  'Intervention Tracking'),
]

results = []
for letter, fname, desc in stages:
    path = SCRIPT_DIR / fname
    print(f"\n{'─'*72}")
    print(f"  ▶️  STAGE {letter}: {desc}")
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
        for line in out[-22:]:
            if line.strip():
                print('  ' + line)
        if result.stderr:
            print('  STDERR:', result.stderr[:400])
        ok = (result.returncode == 0)
        results.append((letter, ok, 'OK' if ok else f'exit code {result.returncode}'))
    except subprocess.TimeoutExpired:
        print(f"  ❌ TIMEOUT")
        results.append((letter, False, 'timeout'))
    except Exception as e:
        print(f"  ❌ ERROR: {e}")
        results.append((letter, False, str(e)[:100]))

# Summary
print("\n" + "="*72)
print("  📊 EXECUTION SUMMARY")
print("="*72)
for letter, ok, msg in results:
    emoji = '✅' if ok else '❌'
    print(f"  {emoji} STAGE {letter}: {msg}")

successful = sum(1 for _, ok, _ in results if ok)
total = len(results)
print(f"\n  Total: {successful}/{total} successful")

if successful == total:
    print("""
  🎉 ALL 8 STAGES COMPLETE!

  Your ChurnSense is now a:
    ✨ Multi-stage Employee Intelligence Platform

  Features active:
    ✅ Prediction → Review linkage
    ✅ ML context visible in reviews
    ✅ Risk-adapted smart weights
    ✅ Employee Health Score (live)
    ✅ Smart routing UI (3 modes)
    ✅ AI action recommendations
    ✅ Intervention impact tracking

  🚀 Restart Flask:
     lsof -ti:5002 | xargs kill -9; python3 app.py

  🧪 Test the integrated workflow:

  1. Run a prediction for Ahmed → HIGH risk
     → See "📋 Promote to Formal Review" button
     → Click → review_new opens with ML banner

  2. Create the review → auto-links prediction
     → Ahmed gets notification

  3. Ahmed fills self-assessment
     → Locks → supervisor notified

  4. Supervisor opens review
     → Sees: 🧠 ML Context card
     → Sees: Side-by-side ratings
     → Fills + Finalize

  5. After finalization:
     → 💡 Action Recommendations appear
     → 🎯 Health Score updates
     → 📋 Log intervention button available

  6. Visit Dashboard
     → 🎯 Smart Routing card (3 modes)
     → Quick / Formal / Smart workflow

  7. Visit Employee profile
     → 🎯 Health Score: XX/100 with trend
     → 📋 Log Intervention → measure impact
""")
else:
    print(f"\n  ⚠️  {total - successful} stage(s) failed. Review output above.")
