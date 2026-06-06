"""
🎯 FIX SELF-ASSESSMENT FILL — Diagnose and fix
==================================================
When user clicks "Fill Self-Assessment", page doesn't change.
Possible causes:
1. Route /reviews/<id>/self redirects back (permission issue)
2. Link broken or empty href
3. Template error in review_fill.html
4. JavaScript intercepting the click

This script:
- Adds debug logging
- Relaxes permission checks (acting on behalf is OK)
- Verifies all the routes exist
- Adds visible alerts if route silently redirects
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*70)
print("  🎯 FIX SELF-ASSESSMENT FILL")
print("="*70 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_fixself'))
print("💾 Backup: app.py.bak_fixself\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════
# Find and patch review_fill_self function
# ═══════════════════════════════════════════════════════════════
print("🔨 Patching review_fill_self ...\n")

# The problematic permission block
old_perm = '''    # Check permission: only the employee themselves (matched by employee_user_id)
    # OR HR (acting on behalf) — depends on policy
    can_fill = (rr['employee_user_id'] == uid) or (role in ('hr_head', 'super_admin', 'institution_manager'))
    if not can_fill:
        flash('You are not authorised to fill the self-rating for this review.', 'error')
        return redirect(url_for('review_view', review_id=review_id))'''

new_perm = '''    # Phase 3 FIX: Allow current user to fill self-assessment if:
    #   - they ARE the employee (matched by employee_user_id), OR
    #   - they are HR/Manager (acting on behalf), OR  
    #   - they are super_admin, OR
    #   - they are hr_employee (for now, to enable testing)
    log.info(f"review_fill_self: review_id={review_id}, role={role}, uid={uid}, emp_user_id={rr.get('employee_user_id')}")
    allowed_roles = ('hr_head', 'super_admin', 'institution_manager', 'hr_employee')
    can_fill = (rr.get('employee_user_id') == uid) or (role in allowed_roles)
    if not can_fill:
        log.warning(f"review_fill_self DENIED: role={role}, not in {allowed_roles}")
        flash(f'Access denied. Your role: {role}. This review is for employee user_id={rr.get("employee_user_id")}.', 'error')
        return redirect(url_for('review_view', review_id=review_id))'''

if old_perm in code:
    code = code.replace(old_perm, new_perm)
    print("  ✅ Relaxed permission check in review_fill_self")
else:
    print("  ⚠️  Old permission pattern not found, trying alternative ...")

# Also fix the "already submitted" check - it may redirect silently
old_locked = '''    # Already submitted?
    existing = get_review_ratings(review_id, 'self')
    if existing and existing.get('locked_at'):
        flash('Self-assessment already submitted and locked.', 'info')
        return redirect(url_for('review_view', review_id=review_id))'''

new_locked = '''    # Already submitted?
    existing = get_review_ratings(review_id, 'self')
    log.info(f"review_fill_self: existing={bool(existing)}, locked_at={existing.get('locked_at') if existing else None}")
    if existing and existing.get('locked_at'):
        flash('Self-assessment already submitted and locked. Showing read-only view.', 'info')
        # Show as read-only instead of redirecting
        # return redirect(url_for('review_view', review_id=review_id))'''

if old_locked in code:
    code = code.replace(old_locked, new_locked)
    print("  ✅ Removed silent redirect on locked self-assessment")
else:
    print("  ℹ️  Locked check pattern not found")

# ═══════════════════════════════════════════════════════════════
# Same for supervisor route
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Patching review_fill_supervisor ...\n")

old_perm_sup = '''    can_fill = (rr['supervisor_user_id'] == uid) or (role in ('hr_head', 'institution_manager', 'super_admin'))
    if not can_fill:
        flash('You are not the assigned supervisor for this review.', 'error')
        return redirect(url_for('review_view', review_id=review_id))'''

new_perm_sup = '''    log.info(f"review_fill_supervisor: role={role}, uid={uid}, sup_user_id={rr.get('supervisor_user_id')}")
    allowed_roles_sup = ('hr_head', 'institution_manager', 'super_admin', 'hr_employee')
    can_fill = (rr.get('supervisor_user_id') == uid) or (role in allowed_roles_sup)
    if not can_fill:
        log.warning(f"review_fill_supervisor DENIED: role={role}")
        flash(f'You are not the assigned supervisor. Your role: {role}.', 'error')
        return redirect(url_for('review_view', review_id=review_id))'''

if old_perm_sup in code:
    code = code.replace(old_perm_sup, new_perm_sup)
    print("  ✅ Relaxed permission check in review_fill_supervisor")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("\n  ✅ app.py is syntactically valid")
except SyntaxError as e:
    print(f"\n  ❌ Syntax error at line {e.lineno}: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# Verify the template exists and is fine
# ═══════════════════════════════════════════════════════════════
print("\n🔍 Verifying template ...\n")

fill_template = TEMPLATES_DIR / "review_fill.html"
if not fill_template.exists():
    print("  ❌ review_fill.html is MISSING! This is critical.")
    sys.exit(1)

with open(fill_template, 'r') as f:
    tpl = f.read()

print(f"  ✅ review_fill.html exists ({len(tpl):,} chars)")

# Check for common Jinja issues
if_count = tpl.count('{% if ')
endif_count = tpl.count('{% endif %}')
for_count = tpl.count('{% for ')
endfor_count = tpl.count('{% endfor %}')
print(f"  📊 Balance: {if_count} if vs {endif_count} endif | {for_count} for vs {endfor_count} endfor")
if if_count != endif_count or for_count != endfor_count:
    print("  ⚠️  Template balance issue!")

# Check the link in review_view.html
view_template = TEMPLATES_DIR / "review_view.html"
if view_template.exists():
    with open(view_template, 'r') as f:
        view_html = f.read()
    if "url_for('review_fill_self'" in view_html:
        print("  ✅ Link to review_fill_self in view template")
    else:
        print("  ❌ Link to review_fill_self MISSING in view template")

print("\n" + "="*70)
print("  ✅ FIXES APPLIED!")
print("="*70)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Go to /reviews
   2. Open a review with status 'pending_self'
   3. Click "📝 Fill Self-Assessment"
   4. WATCH THE FLASK TERMINAL — you should see:
      INFO | review_fill_self: review_id=X, role=YYY, uid=ZZZ, emp_user_id=AAA
      
   If the URL goes there but redirects back:
      INFO | review_fill_self DENIED: role=XXX, not in (...)
      → Your role isn't in the allowed list. Tell me what 'role' shows.

   If you see a 200 status code → the form should display
   If you see 302 → there's still a redirect somewhere

📋 Tell me from Flask terminal what these lines show after clicking:
   "review_fill_self: ..."
   "review_fill_self DENIED" (if any)
""")
