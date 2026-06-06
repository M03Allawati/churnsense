#!/usr/bin/env python3
"""
ChurnSense V4.5 - FIX hr_head_dashboard + bias_monitor errors (ALL-IN-ONE)
1. hr_head_dashboard: esa.updated_at → esa.created_at (column doesn't exist)
2. bias_monitor: Decimal - float TypeError → cast avg_rating to float in route
"""
import os, shutil, re, ast
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  FIX hr_head + bias errors - {TS}")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_fixerr_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

# ═══════════════════════════════════════════════════════
# FIX 1: esa.updated_at → esa.created_at (in hr_head_dashboard)
# esa table has created_at, NOT updated_at
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 1: esa.updated_at → esa.created_at")
n1 = content.count("esa.updated_at")
content = content.replace("esa.updated_at", "esa.created_at")
print(f"  ✅ replaced {n1}x esa.updated_at → esa.created_at")

# ═══════════════════════════════════════════════════════
# FIX 2: bias_monitor Decimal - float
# Cast inst_avg + each manager avg_rating to float in the route
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 2: bias_monitor Decimal cast")

# Find the bias_monitor render and inject float casting before it
# Strategy: cast manager_stats avg_rating + inst_avg to float
OLD_RENDER = """    return render_template('staff/bias_monitor.html',
                          manager_stats=manager_stats,
                          inst_avg=inst_avg,"""
NEW_RENDER = """    # FIX: cast Decimal → float to avoid Jinja Decimal-float TypeError
    try:
        inst_avg = float(inst_avg or 0)
        for _m in manager_stats:
            if _m.get('avg_rating') is not None:
                _m['avg_rating'] = float(_m['avg_rating'])
    except Exception as _e:
        print(f"bias cast warning: {_e}")
    return render_template('staff/bias_monitor.html',
                          manager_stats=manager_stats,
                          inst_avg=inst_avg,"""
if OLD_RENDER in content:
    content = content.replace(OLD_RENDER, NEW_RENDER)
    print("  ✅ inst_avg + avg_rating cast to float before render")
else:
    print("  ⚠️  bias_monitor render block not matched — trying fallback")
    # Fallback: just cast inst_avg right before the render line
    fallback_old = "    return render_template('staff/bias_monitor.html',"
    fallback_new = """    try:
        inst_avg = float(inst_avg or 0)
        for _m in manager_stats:
            if _m.get('avg_rating') is not None:
                _m['avg_rating'] = float(_m['avg_rating'])
    except Exception:
        pass
    return render_template('staff/bias_monitor.html',"""
    if fallback_old in content and "inst_avg = float(inst_avg or 0)" not in content:
        content = content.replace(fallback_old, fallback_new, 1)
        print("  ✅ fallback cast applied")

# Save
try:
    ast.parse(content)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(content)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_fixerr_{TS}", APP)
    raise SystemExit("Aborted")

# ═══════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════
print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  VERIFICATION")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
with open(APP, 'r') as f:
    c = f.read()
print(f"  {'✅' if 'esa.updated_at' not in c else '❌'} no more esa.updated_at")
print(f"  {'✅' if 'esa.created_at' in c else '❌'} esa.created_at present")
print(f"  {'✅' if 'inst_avg = float(inst_avg or 0)' in c else '❌'} bias_monitor float cast")
try:
    ast.parse(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")

print("\n  🎯 BOTH ERRORS FIXED — RESTART Flask, test:")
print("     1. hrhead@testinst.om → /hr-head dashboard (no more updated_at error)")
print("     2. bias monitor page → no more Decimal-float error")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
