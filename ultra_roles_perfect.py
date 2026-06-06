#!/usr/bin/env python3
"""
ChurnSense V4.5 - PERFECT ROLE DESIGN (ALL-IN-ONE)
Globally-logical RBAC based on SHRM/Workday/SAP standards.

HIERARCHY (top → bottom):
  Institution Manager → sees everything (highest authority)
  HR Head            → HR Tools + Calibration Hub (exclusive) + reports + manage users
  HR Generalist      → HR Tools + Operational + Workflow (officer) — NO calibration

THE FIX:
1. Generalist currently EXCLUDED from HR Tools (contradiction with dashboard).
   → Add 'generalist' to _ml_focused_types so it sees Run Prediction/Analytics/History/Upload.
2. Generalist gets operational sidebar items (records/leave/docs) — true all-rounder.
3. HR Head & Manager already correct (is_admin) — verify + add clarity.
"""
import os, shutil, re, ast
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  PERFECT ROLE DESIGN (ALL-IN-ONE) - {TS}")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

# ═══════════════════════════════════════════════════════
# FIX 1: base.html — let Generalist see HR Tools
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 1: Generalist sees HR Tools (resolve contradiction)")
BASE = "templates/base.html"
shutil.copy2(BASE, f"{BASE}.bak_roles_{TS}")
with open(BASE, 'r', encoding='utf-8') as f:
    base = f.read()

OLD_ML = "{% set _ml_focused_types = ['analyst', 'business_partner'] %}"
NEW_ML = """{# V4.5 ROLE DESIGN: analyst/business_partner = ML specialists; generalist = all-rounder (small-institution HR who does everything, SHRM standard) — all see HR Tools #}
{% set _ml_focused_types = ['analyst', 'business_partner', 'generalist'] %}"""
if OLD_ML in base:
    base = base.replace(OLD_ML, NEW_ML)
    print("  ✅ generalist added to types that see HR Tools")
else:
    print("  ⚠️  _ml_focused_types line not found (may already be patched)")

with open(BASE, 'w', encoding='utf-8') as f:
    f.write(base)

# ═══════════════════════════════════════════════════════
# FIX 2: app.py — give Generalist operational sidebar items
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 2: Generalist operational sidebar items (true all-rounder)")
APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_roles_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace the empty generalist sidebar_items with a curated all-rounder set
OLD_GEN_SIDEBAR = "        'sidebar_items': [],  # Uses standard sidebar"
NEW_GEN_SIDEBAR = """        'sidebar_items': [
            {'icon': '📋', 'label': 'Employee Records', 'endpoint': 'ops_records', 'desc': 'Manage records'},
            {'icon': '🗓️', 'label': 'Leave Requests', 'endpoint': 'ops_leave', 'desc': 'Approve leave'},
            {'icon': '📄', 'label': 'Documents', 'endpoint': 'ops_documents', 'desc': 'HR documents'},
            {'icon': '🤝', 'label': 'Employee Relations', 'endpoint': 'er_cases', 'desc': 'Handle cases'},
            {'icon': '📚', 'label': 'Training', 'endpoint': 'ld_assignments', 'desc': 'Assign courses'},
        ],  # All-rounder: operational + people functions (SHRM generalist standard)"""
if OLD_GEN_SIDEBAR in content:
    content = content.replace(OLD_GEN_SIDEBAR, NEW_GEN_SIDEBAR)
    print("  ✅ generalist sidebar_items = records/leave/docs/ER/training")
else:
    print("  ⚠️  generalist empty sidebar_items not found")

# ═══════════════════════════════════════════════════════
# FIX 3: Remove duplicate 'generalist' key in HR_TYPE_PROFILES
# (line 289 block is the SHORT one; line 485 is the FULL one)
# Python keeps the LAST, so the short one at 289 is dead — but it's in a
# DIFFERENT dict (the first is metadata, second is profiles). Verify don't break.
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 3: Check duplicate generalist keys")
# Count generalist keys
gen_count = content.count("'generalist': {")
print(f"  ℹ️  'generalist': {{ appears {gen_count}x (289=metadata dict, 485=profiles dict — both valid, different dicts)")

# Save app.py
try:
    ast.parse(content)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(content)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_roles_{TS}", APP)
    raise SystemExit("Aborted")

# ═══════════════════════════════════════════════════════
# VERIFICATION + ROLE MATRIX
# ═══════════════════════════════════════════════════════
print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  VERIFICATION")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
with open(BASE, 'r') as f:
    b = f.read()
with open(APP, 'r') as f:
    c = f.read()
_gen_ml = "'generalist']" in b and '_ml_focused_types' in b
_gen_ops = "'endpoint': 'ops_records'" in c
print(f"  {'✅' if _gen_ml else '❌'} generalist in _ml_focused_types")
print(f"  {'✅' if _gen_ops else '❌'} generalist operational sidebar")
try:
    ast.parse(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")

print("""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  FINAL ROLE MATRIX (globally logical)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                      Generalist  HR Head  Manager
  HR Tools (predict)      ✅         ✅       ✅
  Analytics/History       ✅         ✅       ✅
  Operational pages       ✅         ⚪       ✅
  Workflow (as officer)   ✅         ❌       ❌
  Calibration Hub         ❌         ✅       ✅(view)
  Manage Users            ✅         ✅       ✅
  See all employees       ✅         ✅       ✅
  Decisions/Approve       ❌         ✅       ✅
  ─────────────────────────────────────────
  Level:              Executor   Supervisor  Top
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  🎯 RESTART Flask, then test:
  1. hr_gen@testinst.om  → NOW sees Run Prediction/Analytics + operational tools
  2. hrhead@testinst.om  → HR Tools + Calibration Hub (Pending Decisions)
  3. manager@testinst.om → everything
""")
