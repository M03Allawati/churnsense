#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════
  ChurnSense V4.5 — FIX SELF-ASSESSMENT SUBMIT (real bug from manual test)
═══════════════════════════════════════════════════════════════════
Manual testing found: the self-assessment form posts to {{ request.path }}
(= /my-assessment, GET-only) → 405 Method Not Allowed. The correct handler
is /api/assessment/submit-v2 (matches the 20-question form, returns JSON).
But submit-v2 also forgot to notify the HoD (the workflow needs that).

Fixes:
1. Form submits via fetch() → /api/assessment/submit-v2, then redirects to
   the returned next_url (or a success state).
2. submit-v2 notifies the employee's HoD after insert (kicks off workflow).

SAFE: targeted edits, .bak created for both files.
═══════════════════════════════════════════════════════════════════
"""
import shutil, ast, re
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  FIX SELF-ASSESSMENT SUBMIT - {TS}")
print("━"*60)

# ═══════════════════════════════════════════════════════
# FIX 1: Form → fetch to submit-v2
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 1: form submits via fetch to /api/assessment/submit-v2")
TMPL = "templates/staff/my_assessment.html"
shutil.copy2(TMPL, f"{TMPL}.bak_submitfix_{TS}")
with open(TMPL, 'r', encoding='utf-8') as f:
    tmpl = f.read()

# Replace the submit guard's success path (currently just clears draft, then
# lets the native POST go to request.path → 405). We intercept and fetch.
OLD_SUBMIT = """      // Clear draft on successful submit
      try { localStorage.removeItem(STORAGE_KEY); } catch(e) {}
    });"""
NEW_SUBMIT = """      // Validation passed → submit via fetch to the v2 API (returns JSON)
      e.preventDefault();
      try { localStorage.removeItem(STORAGE_KEY); } catch(e) {}
      const _btn = document.getElementById('sa-submit');
      if (_btn) { _btn.disabled = true; _btn.textContent = 'Submitting…'; }
      const _fd = new FormData(document.getElementById('sa-form'));
      fetch('/api/assessment/submit-v2', { method: 'POST', body: _fd })
        .then(r => r.json())
        .then(d => {
          if (d.success) {
            window.location.href = d.next_url || '/my-profile';
          } else {
            alert(d.message || 'Submission failed');
            if (_btn) { _btn.disabled = false; _btn.textContent = '✓ Submit assessment'; }
          }
        })
        .catch(err => {
          alert('Network error: ' + err);
          if (_btn) { _btn.disabled = false; _btn.textContent = '✓ Submit assessment'; }
        });
    });"""
if OLD_SUBMIT in tmpl:
    tmpl = tmpl.replace(OLD_SUBMIT, NEW_SUBMIT)
    print("  ✅ form now fetches submit-v2 + redirects on success")
else:
    print("  ⚠️  submit handler block not matched")

# Also neutralize the native action so even a stray submit won't 405
OLD_FORM = '<form id="sa-form" method="POST" action="{{ request.path }}">'
NEW_FORM = '<form id="sa-form" method="POST" action="/api/assessment/submit-v2" onsubmit="return false;">'
if OLD_FORM in tmpl:
    tmpl = tmpl.replace(OLD_FORM, NEW_FORM)
    print("  ✅ form action points to submit-v2 (native submit disabled; JS handles it)")
else:
    print("  ⚠️  form tag not matched")

with open(TMPL, 'w', encoding='utf-8') as f:
    f.write(tmpl)

# ═══════════════════════════════════════════════════════
# FIX 2: submit-v2 notifies the HoD after insert
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 2: submit-v2 notifies HoD (kick off workflow)")
APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_submitfix_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    app = f.read()

# Insert a notify block right before submit-v2's return jsonify success.
# Anchor on the unique _new_aid retrieval + return.
OLD_RET = """        return jsonify({
            'success': True,
            'message': 'Assessment submitted',
            'assessment_id': _new_aid,
            'next_url': f'/my-performance/{_new_aid}',"""
NEW_RET = """        # Notify the employee's department head — start the workflow
        try:
            _u = safe_query("SELECT full_name, department FROM users WHERE id=%s", (uid,), one=True, default={})
            _hod = safe_query(\"\"\"SELECT id FROM users WHERE institution_id=%s AND role='dept_head'
                                  AND department=%s AND is_active=1 LIMIT 1\"\"\",
                              (iid, _u.get('department')), one=True, default=None)
            if _hod:
                notify(recipient_id=_hod['id'], notif_type='assessment_submitted',
                       title=f"New self-assessment from {_u.get('full_name','an employee')}",
                       message=f"Risk level: {risk_level.upper()}. Please review and run prediction.",
                       related_employee_id=uid, related_url=url_for('dh_reviews'),
                       priority='high' if risk_level in ['high','critical'] else 'medium')
        except Exception as _e:
            print(f"[submit-v2 notify warn] {_e}")
        return jsonify({
            'success': True,
            'message': 'Assessment submitted',
            'assessment_id': _new_aid,
            'next_url': f'/my-performance/{_new_aid}',"""
if OLD_RET in app:
    app = app.replace(OLD_RET, NEW_RET)
    print("  ✅ submit-v2 now notifies HoD")
else:
    print("  ⚠️  submit-v2 return block not matched")

try:
    ast.parse(app)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(app)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_submitfix_{TS}", APP)
    raise SystemExit("Aborted — restored")

# ═══════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════
print("\n" + "━"*60)
print("  VERIFICATION")
print("━"*60)
with open(TMPL,'r') as f: t = f.read()
print(f"  {'✅' if 'submit-v2' in t else '❌'} form targets submit-v2")
print(f"  {'✅' if 'fetch(' in t and 'next_url' in t else '❌'} fetch + redirect logic")
with open(APP,'r') as f: a = f.read()
print(f"  {'✅' if a.count('assessment_submitted') >= 1 else '❌'} submit-v2 notifies HoD")
try:
    ast.parse(a); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  🎯 FIXED — RESTART Flask, then retry the journey:
  lsof -ti:5002 | xargs kill -9 ; sleep 2 ; python3 app.py

  Now as the employee (staff_com_1@testinst.om):
  1. Fill the 20 questions (use low scores 1–2 for an at-risk profile)
  2. Click "✓ Submit assessment"
  → it POSTs to submit-v2, saves as 'submitted', notifies the HoD,
    and redirects you to your performance page (no more 405!)

  Then login as HoD (head_cs@testinst.om) → 🔔 bell shows the new
  assessment → Department Reviews → Run Prediction.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
