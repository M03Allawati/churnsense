#!/usr/bin/env python3
"""
ChurnSense V4.5 - FIX RBAC decorator (SECURITY)
BUG: _require_hr_type allowed ALL officers when 'generalist' was in allowed_types.
  Old logic: if ot not in allowed_types AND 'generalist' not in allowed_types
    → when decorator is ('analyst','generalist'), 'generalist' IS in allowed_types,
      so the whole condition is False → block never runs → everyone passes.
  This affected 56 routes (every page with 'generalist' in decorator).

FIX: Allow only if officer's type is in allowed_types OR officer is a generalist.
  if ot not in allowed_types and ot != 'generalist': block
"""
import shutil, ast
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  FIX RBAC DECORATOR (SECURITY) - {TS}")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_rbac_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

OLD = """            ot = session.get('hr_officer_type')
            if ot not in allowed_types and 'generalist' not in allowed_types:
                # generalist gets access to everything
                if ot != 'generalist':
                    flash(f'⛔ This page is for {", ".join(allowed_types)} only', 'error')
                    return redirect(url_for('dashboard'))
            return f(*args, **kwargs)"""

NEW = """            ot = session.get('hr_officer_type')
            # Allow if: officer's type is explicitly permitted, OR officer is a
            # generalist (all-rounder who can access any HR function — SHRM standard).
            if ot not in allowed_types and ot != 'generalist':
                flash(f'⛔ This page is for {", ".join(allowed_types)} only', 'error')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)"""

if OLD in content:
    content = content.replace(OLD, NEW)
    print("\n  ✅ RBAC logic fixed: only matching-type OR generalist allowed")
else:
    print("\n  ⚠️  exact decorator block not matched — checking if already fixed")
    if "if ot not in allowed_types and ot != 'generalist':" in content:
        print("  ℹ️  already fixed")
    else:
        print("  ❌ could not find decorator block — manual fix needed")

# Save
try:
    ast.parse(content)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(content)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_rbac_{TS}", APP)
    raise SystemExit("Aborted")

# Verify
print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  VERIFICATION")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
with open(APP, 'r') as f:
    c = f.read()
fixed = "if ot not in allowed_types and ot != 'generalist':" in c
old_gone = "'generalist' not in allowed_types:" not in c
print(f"  {'✅' if fixed else '❌'} new correct logic present")
print(f"  {'✅' if old_gone else '❌'} old broken logic removed")
try:
    ast.parse(c); print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")

print("""
  🎯 SECURITY FIX DONE — RESTART Flask, then verify:
  • recruiter → /analyst/ml-insights → should now REDIRECT (blocked) ✅
  • analyst   → /analyst/ml-insights → still works ✅
  • generalist→ /analyst/ml-insights → still works (all-rounder) ✅
  • Re-run ultra_e2e_test.py → RBAC warning should disappear
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
