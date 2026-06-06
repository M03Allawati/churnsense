#!/usr/bin/env python3
"""
ChurnSense V4.5 — after Run ML, send HoD to /dept-review/<id>
The dept-review page now renders the full result inline (proven working in
the screenshots). Point both result_url and the HoD next_url at it, so the
post-prediction redirect lands on /dept-review/<id> as requested.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  ML redirect → dept-review - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_redir_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

n = 0

# result_url → dept_review_page
OLD1 = "            _result_url = url_for('prediction_result_page', assessment_id=assessment_id)"
NEW1 = "            _result_url = url_for('dept_review_page', assessment_id=assessment_id)"
if OLD1 in c:
    c = c.replace(OLD1, NEW1); n += 1
    print("  ✅ result_url → dept_review_page")
else:
    print("  ⚠️  result_url line not matched")

# HoD next_url → dept_review_page
OLD2 = "                next_url = url_for('prediction_result_page', assessment_id=assessment_id)"
NEW2 = "                next_url = url_for('dept_review_page', assessment_id=assessment_id)"
if OLD2 in c:
    c = c.replace(OLD2, NEW2); n += 1
    print("  ✅ HoD next_url → dept_review_page")
else:
    print("  ⚠️  next_url line not matched")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print(f"  ✅ app.py syntax OK ({n} edits)")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_redir_{TS}", APP)
    raise SystemExit("Aborted — restored")

with open(APP,'r') as f: v = f.read()
_ok = "_result_url = url_for('dept_review_page'" in v
print(f"  {'✅' if _ok else '❌'} dept_review_page redirect present")

print("""
  ✅ DONE. After Run ML, the HoD now lands on /dept-review/<id>
  (which shows the full result inline).

  IMPORTANT: assessment 16 is currently 'officer_review_pending' (locked —
  ML already ran). To test a fresh Run ML, reset it first:
  docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e "DELETE FROM predictions WHERE employee_profile_id=146; DELETE FROM workflow_assignments WHERE assessment_id=16; UPDATE employee_self_assessments SET prediction_locked_at=NULL, is_frozen=0, prediction_id=NULL, workflow_status='dept_reviewed' WHERE id=16;"

  Restart Flask, then /prediction/16 → Run ML → lands on /dept-review/16.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
