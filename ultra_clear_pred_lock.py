#!/usr/bin/env python3
"""
ChurnSense V4.5 — CLEAR stale prediction lock (test cleanup)
api_prediction_submit correctly refuses when prediction_locked_at is set.
But assessment 16 has a stale lock from an earlier aborted run (no actual
prediction row exists). This clears the lock + resets workflow so the HoD
can run a clean prediction.

NOT a code change — the locking logic is correct. This is data cleanup for
the live test. (Production locking stays intact.)
"""
import subprocess

SQL = """
UPDATE employee_self_assessments
SET prediction_locked_at = NULL,
    is_frozen = 0,
    workflow_status = 'dept_reviewed'
WHERE id = 16;
SELECT id, workflow_status, is_frozen, prediction_locked_at
FROM employee_self_assessments WHERE id = 16;
"""

cmd = [
    "docker", "exec", "churn_mysql_v2",
    "mysql", "-uroot", "-proot1234", "churn_db_v2",
    "-e", SQL,
]
print("━"*56)
print("  CLEAR stale prediction lock for assessment 16")
print("━"*56)
res = subprocess.run(cmd, capture_output=True, text=True)
out = "\n".join(l for l in (res.stdout + res.stderr).splitlines() if "Warning" not in l)
print(out)
print("""
  ✅ Lock cleared. Hard-refresh /prediction/16 (Cmd+Shift+R) and the
     "Prediction already locked" message will be gone — the Run ML
     Prediction button will work.

  NOTE: also check the OTHER assessments aren't stuck the same way:
""")

# Show any other stuck locks for transparency
SQL2 = ("SELECT id, user_id, workflow_status, "
        "prediction_locked_at IS NOT NULL AS locked "
        "FROM employee_self_assessments WHERE user_id=146;")
res2 = subprocess.run(
    ["docker","exec","churn_mysql_v2","mysql","-uroot","-proot1234",
     "churn_db_v2","-e",SQL2],
    capture_output=True, text=True)
print("\n".join(l for l in (res2.stdout+res2.stderr).splitlines() if "Warning" not in l))
print("━"*56)
