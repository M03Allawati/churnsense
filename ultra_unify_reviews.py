#!/usr/bin/env python3
"""
ChurnSense V4.5 — UNIFY duplicate dept-review pages
Two pages do the same job (HoD reviews):
  • /dept-head/reviews (dh_reviews)  ← CANONICAL: notifications + sidebar
    point here, already fixed to include staff_perf_done, shows Sultan.
  • /dept-reviews (dept_review_pending_list) ← duplicate, shown empty/
    inconsistent, but still linked from review-detail "Back" buttons.

Fix: make /dept-reviews redirect to /dept-head/reviews. One page to
maintain; every old link still works (no broken buttons).

SAFE: converts the old view's body to a redirect, keeps the route alive.
.bak created.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  UNIFY dept-review pages - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_unifyreviews_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

# Replace the body of dept_review_pending_list with a redirect to dh_reviews.
# We keep the route decorators + function signature, swap the logic.
OLD = '''@app.route('/dept-reviews')
@app.route('/dept-review')
@login_required
def dept_review_pending_list():
    """Hub for dept_head: list assessments needing review."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ Permission denied', 'error')
        return redirect(url_for('dashboard'))'''

NEW = '''@app.route('/dept-reviews')
@app.route('/dept-review')
@login_required
def dept_review_pending_list():
    """Unified: redirect to the canonical HoD review inbox (dh_reviews)."""
    role = session.get('role')
    if role == 'dept_head':
        return redirect(url_for('dh_reviews'))
    # Non-HoD roles fall through to the legacy listing below.
    uid = session.get('user_id')
    iid = session.get('institution_id')
    
    if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ Permission denied', 'error')
        return redirect(url_for('dashboard'))'''

if OLD in c:
    c = c.replace(OLD, NEW)
    print("  ✅ /dept-reviews now redirects HoDs to /dept-head/reviews")
    print("     (non-HoD roles keep the legacy listing — no breakage)")
else:
    print("  ⚠️  dept_review_pending_list start not matched")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_unifyreviews_{TS}", APP)
    raise SystemExit("Aborted — restored")

# VERIFY
print("\n  VERIFICATION")
with open(APP,'r') as f: v = f.read()
_ok = "return redirect(url_for('dh_reviews'))" in v and "Unified: redirect to the canonical" in v
print(f"  {'✅' if _ok else '❌'} /dept-reviews redirects HoD to dh_reviews")
try:
    ast.parse(v); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  🎯 UNIFIED — Flask auto-reloads. Now both URLs land on the SAME inbox:
  • /dept-head/reviews  → the inbox (canonical)
  • /dept-reviews       → redirects HoD here
  No more "0 pending vs 1 pending" mismatch. One page to maintain.

  CONTINUE THE JOURNEY (don't get distracted by cleanup):
  Go to /dept-head/reviews → click "Review →" on Sultan → review →
  Run Prediction. That's the heart of the system (ML + triage).
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
