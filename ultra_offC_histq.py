#!/usr/bin/env python3
"""
ChurnSense V4.5 — officer review COMPLETE (C) — PART C: history query
The Actions column locks Edit/Delete when the case has advanced past
officer_review_pending. The history route's SELECT must therefore expose
esa.workflow_status. This adds it. Run after the routes + templates scripts.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60); print(f"  history query: add workflow_status - {TS}"); print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_histq_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

OLD = """        SELECT ore.*, wa.officer_type, wa.assignment_reason,
               u.full_name as staff_name, u.department,
               esa.id as assessment_id_real
        FROM officer_reviews ore"""
NEW = """        SELECT ore.*, wa.officer_type, wa.assignment_reason,
               u.full_name as staff_name, u.department,
               esa.id as assessment_id_real, esa.workflow_status
        FROM officer_reviews ore"""

if "esa.workflow_status" in c and OLD not in c:
    print("  ⏭️  workflow_status already in history query")
elif OLD in c:
    c = c.replace(OLD, NEW)
    try:
        ast.parse(c)
        with open(APP, 'w', encoding='utf-8') as f:
            f.write(c)
        print("  ✅ added esa.workflow_status to history SELECT")
        print("  ✅ app.py syntax OK")
    except SyntaxError as e:
        print(f"  ❌ {e}")
        shutil.copy2(f"{APP}.bak_histq_{TS}", APP)
        raise SystemExit("Aborted — restored")
else:
    print("  ⚠️  history SELECT not matched — verify manually")

print("""
  ✅ ALL DONE (C complete). Restart Flask:
     lsof -ti:5002 | xargs kill -9 ; sleep 2 ; python3 app.py

  Test flow:
   1) As ER (already submitted) → /hr-officer/history → see View/PDF
      (Edit/Delete hidden because... actually case still officer_review_pending
       since BP hasn't reviewed, so Edit/Delete SHOW. Good.)
   2) Click 👁️ View → opens the submitted page with trail.
   3) Click 📄 PDF → downloads a clean PDF.
   4) Then log in as BP (hr_partner@testinst.om) → /hr-officer/review/20 →
      submit → lands on the submitted page; trail shows BOTH done →
      'moved to HR Head'.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
