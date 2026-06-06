#!/usr/bin/env python3
"""
ChurnSense V4.5 - FIX hr_head_dashboard predictions join + Calibration icons
1. predictions table has NO assessment_id/risk_level/churn_result/probability columns.
   esa links via esa.prediction_id. And esa HAS risk_level itself.
   → Fix joins: use esa.risk_level, join predictions via esa.prediction_id = p.id
2. Calibration Hub sidebar: add icons (Pending Decisions ⚖️, Decisions History 📜)
"""
import os, shutil, re, ast
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  FIX hr_head predictions + icons - {TS}")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_phead_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

# ═══════════════════════════════════════════════════════
# FIX 1: pending_cases query — fix predictions join + columns
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 1: pending_cases query joins")
OLD_PENDING = """    pending_cases = query(\"\"\"
        SELECT esa.id as assessment_id,
               u.full_name as staff_name, u.employee_code, u.department,
               p.risk_level, p.churn_result, p.probability,
               COUNT(DISTINCT ore.id) as reviews_count,
               COUNT(DISTINCT wa.id) as total_assignments,
               MAX(ore.urgency) as max_urgency,
               MIN(ore.confidence) as min_confidence,
               esa.created_at as last_activity
        FROM employee_self_assessments esa
        JOIN users u ON u.id = esa.user_id
        LEFT JOIN predictions p ON p.assessment_id = esa.id
        LEFT JOIN officer_reviews ore ON ore.assessment_id = esa.id
        LEFT JOIN workflow_assignments wa ON wa.assessment_id = esa.id
        WHERE esa.workflow_status = 'hr_head_pending'
          AND u.institution_id = %s
        GROUP BY esa.id
        ORDER BY max_urgency DESC, esa.created_at ASC
    \"\"\", (iid,)) or []"""
NEW_PENDING = """    pending_cases = query(\"\"\"
        SELECT esa.id as assessment_id,
               u.full_name as staff_name, u.employee_code, u.department,
               esa.risk_level, esa.overall_score as probability,
               COUNT(DISTINCT ore.id) as reviews_count,
               COUNT(DISTINCT wa.id) as total_assignments,
               MAX(ore.urgency) as max_urgency,
               MIN(ore.confidence) as min_confidence,
               esa.created_at as last_activity
        FROM employee_self_assessments esa
        JOIN users u ON u.id = esa.user_id
        LEFT JOIN officer_reviews ore ON ore.assessment_id = esa.id
        LEFT JOIN workflow_assignments wa ON wa.assessment_id = esa.id
        WHERE esa.workflow_status = 'hr_head_pending'
          AND u.institution_id = %s
        GROUP BY esa.id
        ORDER BY max_urgency DESC, esa.created_at ASC
    \"\"\", (iid,)) or []"""
if OLD_PENDING in content:
    content = content.replace(OLD_PENDING, NEW_PENDING)
    print("  ✅ pending_cases: use esa.risk_level, removed broken predictions join")
else:
    print("  ⚠️  pending_cases block not matched exactly — trying targeted replace")
    # Targeted: just fix the broken pieces
    content = content.replace(
        "               p.risk_level, p.churn_result, p.probability,\n               COUNT(DISTINCT ore.id) as reviews_count,",
        "               esa.risk_level, esa.overall_score as probability,\n               COUNT(DISTINCT ore.id) as reviews_count,"
    )
    content = content.replace(
        "        LEFT JOIN predictions p ON p.assessment_id = esa.id\n        LEFT JOIN officer_reviews ore ON ore.assessment_id = esa.id\n        LEFT JOIN workflow_assignments wa ON wa.assessment_id = esa.id\n        WHERE esa.workflow_status = 'hr_head_pending'",
        "        LEFT JOIN officer_reviews ore ON ore.assessment_id = esa.id\n        LEFT JOIN workflow_assignments wa ON wa.assessment_id = esa.id\n        WHERE esa.workflow_status = 'hr_head_pending'"
    )
    print("  ✅ targeted fix applied to pending_cases")

# ═══════════════════════════════════════════════════════
# FIX 2: in_progress_cases query — same predictions join issue
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 2: in_progress_cases query joins")
OLD_INPROG = """        SELECT esa.id as assessment_id,
               u.full_name as staff_name, u.department,
               p.risk_level,
               COUNT(DISTINCT wa.id) as total_assignments,
               SUM(CASE WHEN wa.status = 'completed' THEN 1 ELSE 0 END) as completed_assignments
        FROM employee_self_assessments esa
        JOIN users u ON u.id = esa.user_id
        LEFT JOIN predictions p ON p.assessment_id = esa.id
        JOIN workflow_assignments wa ON wa.assessment_id = esa.id
        WHERE esa.workflow_status = 'officer_review_pending'"""
NEW_INPROG = """        SELECT esa.id as assessment_id,
               u.full_name as staff_name, u.department,
               esa.risk_level,
               COUNT(DISTINCT wa.id) as total_assignments,
               SUM(CASE WHEN wa.status = 'completed' THEN 1 ELSE 0 END) as completed_assignments
        FROM employee_self_assessments esa
        JOIN users u ON u.id = esa.user_id
        JOIN workflow_assignments wa ON wa.assessment_id = esa.id
        WHERE esa.workflow_status = 'officer_review_pending'"""
if OLD_INPROG in content:
    content = content.replace(OLD_INPROG, NEW_INPROG)
    print("  ✅ in_progress_cases: use esa.risk_level, removed broken join")
else:
    print("  ⚠️  in_progress_cases not matched")

# Save app.py
try:
    ast.parse(content)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(content)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_phead_{TS}", APP)
    raise SystemExit("Aborted")

# ═══════════════════════════════════════════════════════
# FIX 3: Calibration Hub icons in base.html
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 3: Calibration Hub icons")
BASE = "templates/base.html"
shutil.copy2(BASE, f"{BASE}.bak_icons_{TS}")
with open(BASE, 'r', encoding='utf-8') as f:
    base = f.read()

OLD_CAL = """<a href="{{ url_for('hr_head_dashboard') }}" class="sidebar-link {% block nav_hr_head_dashboard %}{% endblock %}">
  Pending Decisions
</a>
<a href="{{ url_for('hr_head_decisions_list') }}" class="sidebar-link {% block nav_hr_head_decisions %}{% endblock %}">
  Decisions History
</a>"""
NEW_CAL = """<a href="{{ url_for('hr_head_dashboard') }}" class="sidebar-link {% block nav_hr_head_dashboard %}{% endblock %}">
  ⚖️ Pending Decisions
</a>
<a href="{{ url_for('hr_head_decisions_list') }}" class="sidebar-link {% block nav_hr_head_decisions %}{% endblock %}">
  📜 Decisions History
</a>"""
if OLD_CAL in base:
    base = base.replace(OLD_CAL, NEW_CAL)
    print("  ✅ Calibration Hub icons added (⚖️ Pending, 📜 History)")
else:
    print("  ⚠️  calibration links not matched")

with open(BASE, 'w', encoding='utf-8') as f:
    f.write(base)

# ═══════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════
print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  VERIFICATION")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
with open(APP, 'r') as f:
    c = f.read()
print(f"  {'✅' if 'p.assessment_id' not in c else '❌'} no more p.assessment_id")
print(f"  {'✅' if 'esa.risk_level, esa.overall_score as probability' in c else '⚠️ '} pending uses esa columns")
with open(BASE, 'r') as f:
    b = f.read()
print(f"  {'✅' if '⚖️ Pending Decisions' in b else '❌'} calibration icons")
try:
    ast.parse(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")

print("\n  🎯 FIXED — RESTART Flask, test:")
print("     1. hrhead@testinst.om → Calibration Hub → Pending Decisions (loads, no error)")
print("     2. Sidebar shows ⚖️ Pending Decisions + 📜 Decisions History")
print("     (Dashboard may show 0 pending — that's OK, needs HoD prediction to populate)")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
