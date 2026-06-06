"""
🎯 ULTRA 8 — Auto-Notification Triggers
==========================================
Wires the notification system into key events:

  • Review created → notify employee + supervisor
  • Self-assessment submitted → notify supervisor
  • Review finalized → notify employee
  • HIGH/CRITICAL prediction → notify HR Head

This is the final piece that makes notifications come alive!
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*72)
print("  🎯 ULTRA 8 — Auto-Notification Triggers")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_ultra8'))
print("💾 Backup: app.py.bak_ultra8\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════
# Trigger 1: review_new → notify employee + supervisor
# ═══════════════════════════════════════════════════════════════
print("🔨 Trigger 1: review_new notification ...\n")

# Find the success block in review_new
trigger1_old = """                log_audit(f'Created review request #{new_id}')
                flash('Review created successfully.', 'success')"""

trigger1_new = """                log_audit(f'Created review request #{new_id}')

                # ULTRA 8: Push notifications
                emp_name = ''
                try:
                    emp_row = query("SELECT full_name FROM employee_profiles WHERE id=%s", (emp_id,), one=True)
                    emp_name = emp_row['full_name'] if emp_row else ''
                except Exception: pass

                if emp_user_id:
                    push_notification(emp_user_id, 'review_new',
                        'New review assigned',
                        f'Cycle {cycle}: Please complete your self-assessment.',
                        url_for('review_fill_self', review_id=new_id))
                if sup_id and sup_id != uid:
                    push_notification(sup_id, 'review_new',
                        'You are assigned as supervisor',
                        f'Review for {emp_name} ({cycle}). Wait for their self-assessment.',
                        url_for('review_view', review_id=new_id))

                flash('Review created successfully.', 'success')"""

if trigger1_old in code:
    code = code.replace(trigger1_old, trigger1_new)
    print("  ✅ Notifications when review is created")

# ═══════════════════════════════════════════════════════════════
# Trigger 2: Self-assessment submitted → notify supervisor
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Trigger 2: Self-assessment submitted ...\n")

trigger2_old = """                execute(
                    "INSERT INTO review_audit (review_request_id, actor_user_id, action, details) "
                    "VALUES (%s,%s,%s,%s)",
                    (review_id, uid, 'self_submitted', 'Self-assessment locked')
                )
                flash('Self-assessment submitted and locked.', 'success')"""

trigger2_new = """                execute(
                    "INSERT INTO review_audit (review_request_id, actor_user_id, action, details) "
                    "VALUES (%s,%s,%s,%s)",
                    (review_id, uid, 'self_submitted', 'Self-assessment locked')
                )

                # ULTRA 8: Notify supervisor that self is ready
                if rr.get('supervisor_user_id'):
                    push_notification(rr['supervisor_user_id'], 'review_self_done',
                        'Self-assessment ready for review',
                        f"{rr.get('emp_name', '?')} submitted their self-rating. Your supervisor rating is needed.",
                        url_for('review_fill_supervisor', review_id=review_id))

                flash('Self-assessment submitted and locked.', 'success')"""

if trigger2_old in code:
    code = code.replace(trigger2_old, trigger2_new)
    print("  ✅ Notification when self submitted")

# ═══════════════════════════════════════════════════════════════
# Trigger 3: Review finalized → notify employee
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Trigger 3: Review finalized ...\n")

trigger3_old = """                execute(
                    "INSERT INTO review_audit (review_request_id, actor_user_id, action, details) "
                    "VALUES (%s,%s,%s,%s)",
                    (review_id, uid, 'finalized',
                     f'Final composite {final}% ({final_level}). Discrepancy: {has_disc}')
                )
                flash(f'Review finalized. Final composite: {final}% ({final_level})', 'success')"""

trigger3_new = """                execute(
                    "INSERT INTO review_audit (review_request_id, actor_user_id, action, details) "
                    "VALUES (%s,%s,%s,%s)",
                    (review_id, uid, 'finalized',
                     f'Final composite {final}% ({final_level}). Discrepancy: {has_disc}')
                )

                # ULTRA 8: Notify employee that review is finalized
                if rr.get('employee_user_id'):
                    push_notification(rr['employee_user_id'], 'review_finalized',
                        'Your review has been finalized',
                        f'Cycle {rr.get("cycle_label","")}: Final score {final}% ({final_level}).',
                        url_for('review_view', review_id=review_id))

                flash(f'Review finalized. Final composite: {final}% ({final_level})', 'success')"""

if trigger3_old in code:
    code = code.replace(trigger3_old, trigger3_new)
    print("  ✅ Notification when review finalized")

# ═══════════════════════════════════════════════════════════════
# Trigger 4: HIGH/CRITICAL prediction → notify HR Heads
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Trigger 4: High-risk prediction alert ...\n")

# Find where prediction is saved — after execute INSERT INTO predictions
# Then check if risk_level is HIGH/CRITICAL and notify HR Heads
predict_helper = '''

def notify_hr_high_risk(institution_id, employee_name, risk_level, prediction_id, exclude_user_id=None):
    """ULTRA 8: Push notification to HR Heads when prediction is HIGH/CRITICAL."""
    if risk_level not in ('HIGH', 'CRITICAL'):
        return
    try:
        hrs = query(
            "SELECT id FROM users WHERE institution_id=%s "
            "AND role IN ('hr_head', 'institution_manager') AND is_active=1 "
            "AND (id != %s OR %s IS NULL)",
            (institution_id, exclude_user_id, exclude_user_id)
        ) or []
        for hr in hrs:
            push_notification(hr['id'], 'high_risk_prediction',
                f'{risk_level} risk: {employee_name}',
                f'New prediction shows {risk_level} churn risk. Review recommended.',
                f'/history')
    except Exception as e:
        log.error(f"notify_hr_high_risk failed: {e}")

'''

if 'def notify_hr_high_risk(' not in code:
    # Insert before first @app.route
    first_route = code.find('\n@app.route(')
    if first_route > 0:
        code = code[:first_route] + predict_helper + code[first_route:]
        print("  ✅ notify_hr_high_risk() helper added")

# Now wire it into /predict where the prediction is saved
# Look for: log_audit(f'PREDICT
audit_marker = "log_audit(f'PREDICT"
audit_pos = code.find(audit_marker)
if audit_pos > 0 and 'notify_hr_high_risk(' not in code[audit_pos:audit_pos+500]:
    # Find end of the log_audit line
    line_end = code.find('\n', audit_pos)
    # Inject notification call
    notif_call = (
        "\n                # ULTRA 8: notify HR Heads on high-risk predictions\n"
        "                try:\n"
        "                    notify_hr_high_risk(\n"
        "                        institution_id=selected_iid or iid,\n"
        "                        employee_name=form.get('employee_name','?'),\n"
        "                        risk_level=risk_level,\n"
        "                        prediction_id=new_pred_id if 'new_pred_id' in dir() else None,\n"
        "                        exclude_user_id=uid\n"
        "                    )\n"
        "                except Exception as e:\n"
        "                    log.error(f'high-risk notify failed: {e}')\n"
    )
    code = code[:line_end+1] + notif_call + code[line_end+1:]
    print("  ✅ Auto-notify wired to /predict")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("\n  ✅ app.py is syntactically valid")
except SyntaxError as e:
    print(f"\n  ❌ Syntax error at line {e.lineno}: {e.msg}")
    lines = code.split('\n')
    if e.lineno:
        for i in range(max(0, e.lineno-3), min(len(lines), e.lineno+2)):
            marker = '>>>' if i+1 == e.lineno else '   '
            print(f"    {marker} {i+1}: {lines[i]}")
    sys.exit(1)

print("\n" + "="*72)
print("  ✅ ULTRA 8 COMPLETE!")
print("="*72)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test the full notification flow:

  1. As HR Head, create a review for Ahmed
     → Ahmed (employee) gets notif: 'New review assigned'
     → Supervisor gets notif: 'You are assigned as supervisor'

  2. As Ahmed, submit self-assessment
     → Supervisor gets notif: 'Self-assessment ready for review'

  3. As Supervisor, finalize review
     → Ahmed gets notif: 'Your review has been finalized'

  4. Run a prediction with HIGH risk → HR Head gets notif
""")
