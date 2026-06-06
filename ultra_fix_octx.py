#!/usr/bin/env python3
"""
ChurnSense V4.5 — fix officer review page context query
get_assessment_full_context() failed with:
  Unknown column 'esa.hod_reviewer_id'
The real column is 'dept_reviewer_id'. Also the prediction lookup uses
WHERE assessment_id (predictions has no such column) — link via
esa.prediction_id instead. Fixes both so /hr-officer/review/<id> loads.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60); print(f"  fix officer-review context - {TS}"); print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_octx_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

# Fix 1: hod_reviewer_id → dept_reviewer_id
OLD1 = "        LEFT JOIN users hod ON hod.id = esa.hod_reviewer_id"
NEW1 = "        LEFT JOIN users hod ON hod.id = esa.dept_reviewer_id"
if OLD1 in c:
    c = c.replace(OLD1, NEW1)
    print("  ✅ hod_reviewer_id → dept_reviewer_id")
else:
    print("  ⚠️  hod join line not matched")

# Fix 2: prediction lookup by assessment_id → via esa.prediction_id
OLD2 = """    # Get latest prediction
    pred = query(\"\"\"
        SELECT * FROM predictions
        WHERE assessment_id=%s
        ORDER BY created_at DESC LIMIT 1
    \"\"\", (assessment_id,), one=True)"""
NEW2 = """    # Get the linked prediction (predictions has no assessment_id column;
    # it's linked via employee_self_assessments.prediction_id)
    pred = query(\"\"\"
        SELECT p.* FROM predictions p
        JOIN employee_self_assessments esa ON esa.prediction_id = p.id
        WHERE esa.id=%s ORDER BY p.id DESC LIMIT 1
    \"\"\", (assessment_id,), one=True)"""
if OLD2 in c:
    c = c.replace(OLD2, NEW2)
    print("  ✅ prediction lookup → via esa.prediction_id")
else:
    print("  ⚠️  prediction lookup not matched (may already differ)")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_octx_{TS}", APP)
    raise SystemExit("Aborted — restored")

with open(APP,'r') as f: v = f.read()
print(f"  {'✅' if 'esa.dept_reviewer_id' in v else '❌'} dept_reviewer_id fixed")
print(f"  {'✅' if 'esa.hod_reviewer_id' not in v else '⚠️ '} no stray hod_reviewer_id")

print("""
  ✅ DONE. Flask auto-reloads. Refresh /hr-officer/review/19
  (Employee Relations officer). The officer review page should load now.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
