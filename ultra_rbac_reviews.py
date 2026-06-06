#!/usr/bin/env python3
"""
ChurnSense V4.5 - ULTRA PERFECT RBAC (Performance Reviews)
Professional role-based access control:
1. Pass `can_create_review` flag to reviews_list template
2. Hide "New Review" button from roles that can't create (BP, officers)
3. Add a clear info banner explaining what the page is for (per role)
4. Ensure flash messages actually DISPLAY (base.html missing get_flashed_messages!)
5. Distinguish "Performance Reviews" vs "Review History" with subtitle

Permission model (Workday/SAP standard):
  CREATE reviews: hr_head, institution_manager, super_admin
  VIEW only: business_partner, all other officers, dept_head
"""
import os, shutil, re, ast
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  ULTRA PERFECT RBAC - {TS}")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_rbac_{TS}")

with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

# ═══════════════════════════════════════════════════════
# FIX 1: Pass can_create_review to reviews_list template
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 1: reviews_list route — pass can_create_review")

OLD_RENDER = """    return render_template('reviews_list.html', reviews=reviews,
                           is_super_admin=is_super_admin)"""

NEW_RENDER = """    # RBAC: who can CREATE reviews (Workday standard: managers/heads only)
    can_create_review = role in ('hr_head', 'institution_manager', 'super_admin')
    return render_template('reviews_list.html', reviews=reviews,
                           is_super_admin=is_super_admin,
                           can_create_review=can_create_review,
                           current_role=role)"""

if OLD_RENDER in content:
    content = content.replace(OLD_RENDER, NEW_RENDER)
    print("  ✅ can_create_review + current_role passed to template")
else:
    print("  ⚠️  render pattern not matched")

# Save app.py
try:
    ast.parse(content)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(content)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_rbac_{TS}", APP)
    raise SystemExit("Aborted")


# ═══════════════════════════════════════════════════════
# FIX 2: reviews_list.html — conditional button + info banner
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 2: reviews_list.html — RBAC button + info banner")

REVIEWS = "templates/reviews_list.html"
shutil.copy2(REVIEWS, f"{REVIEWS}.bak_rbac_{TS}")

with open(REVIEWS, 'r', encoding='utf-8') as f:
    rc = f.read()

# 2a. Conditional top button
OLD_TOP = '''<div class="page-head">
  <h1 class="page-title">📋 Performance Reviews</h1>
  <a href="{{ url_for('review_new') }}" class="btn btn-primary">➕ New Review</a>
</div>'''

NEW_TOP = '''<div class="page-head">
  <h1 class="page-title">📋 Performance Reviews</h1>
  {% if can_create_review %}
  <a href="{{ url_for('review_new') }}" class="btn btn-primary">➕ New Review</a>
  {% endif %}
</div>

{# Flash messages (in case base.html doesn't render them) #}
{% with messages = get_flashed_messages(with_categories=true) %}
  {% if messages %}
    {% for category, message in messages %}
    <div style="padding:.8rem 1.1rem; margin-bottom:1rem; border-radius:10px; font-size:.86rem;
                background:{{ '#ef444415' if category=='error' else '#22c55e15' if category=='success' else '#3b82f615' }};
                border:1px solid {{ '#ef444440' if category=='error' else '#22c55e40' if category=='success' else '#3b82f640' }};
                color:{{ '#fca5a5' if category=='error' else '#86efac' if category=='success' else '#93c5fd' }};">
      {{ message }}
    </div>
    {% endfor %}
  {% endif %}
{% endwith %}

{# Role-aware info banner #}
{% if not can_create_review %}
<div style="padding:.85rem 1.1rem; margin-bottom:1rem; border-radius:10px; background:var(--s2); border:1px solid var(--bd); border-left:4px solid #3b82f6; font-size:.84rem; opacity:.9;">
  👁️ <strong>View-only access.</strong> Performance reviews are created by HR Heads and Managers. As a strategic partner, you can view and analyze all reviews here.
</div>
{% endif %}'''

if OLD_TOP in rc:
    rc = rc.replace(OLD_TOP, NEW_TOP)
    print("  ✅ Top button now conditional + flash display + info banner")
else:
    print("  ⚠️  top pattern not matched")

# 2b. Conditional empty-state button
OLD_EMPTY = '''    <div class="empty-sub">Create your first review to start the dual-rating workflow.</div>
    <a href="{{ url_for('review_new') }}" class="btn btn-primary" style="margin-top:1rem;">➕ New Review</a>'''

NEW_EMPTY = '''    <div class="empty-sub">{% if can_create_review %}Create your first review to start the dual-rating workflow.{% else %}No performance reviews have been created yet. HR Heads and Managers create reviews.{% endif %}</div>
    {% if can_create_review %}<a href="{{ url_for('review_new') }}" class="btn btn-primary" style="margin-top:1rem;">➕ New Review</a>{% endif %}'''

if OLD_EMPTY in rc:
    rc = rc.replace(OLD_EMPTY, NEW_EMPTY)
    print("  ✅ Empty-state button now conditional")
else:
    print("  ⚠️  empty pattern not matched")

with open(REVIEWS, 'w', encoding='utf-8') as f:
    f.write(rc)


# ═══════════════════════════════════════════════════════
# FIX 3: base.html — ensure flash messages render globally
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 3: base.html — global flash rendering")

BASE = "templates/base.html"
with open(BASE, 'r', encoding='utf-8') as f:
    bc = f.read()

if 'get_flashed_messages' in bc:
    print("  ✅ base.html already renders flash (skip)")
else:
    shutil.copy2(BASE, f"{BASE}.bak_flash_{TS}")
    # Insert flash block right after the content block opens
    anchor = "{% block content %}{% endblock %}"
    if anchor in bc:
        flash_block = '''{% with _flash = get_flashed_messages(with_categories=true) %}
  {% if _flash %}
  <div style="position:fixed; top:1rem; right:1rem; z-index:9999; max-width:380px;">
    {% for category, message in _flash %}
    <div style="padding:.85rem 1.1rem; margin-bottom:.6rem; border-radius:10px; font-size:.85rem; box-shadow:0 4px 20px rgba(0,0,0,.3);
                background:{{ '#ef4444' if category=='error' else '#22c55e' if category=='success' else '#3b82f6' }};
                color:#fff;">{{ message }}</div>
    {% endfor %}
  </div>
  {% endif %}
{% endwith %}
{% block content %}{% endblock %}'''
        bc = bc.replace(anchor, flash_block)
        with open(BASE, 'w', encoding='utf-8') as f:
            f.write(bc)
        print("  ✅ Global flash toast added to base.html")
    else:
        print("  ⚠️  content block anchor not found")


# ═══════════════════════════════════════════════════════
# FIX 4: review_new — friendlier denial (already flashes, now visible)
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 4: review_new — clearer denial message")

with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

OLD_DENY = """        flash(f'Your role ({role}) does not have permission to create reviews. Allowed: {", ".join(allowed_roles)}', 'error')
        return redirect(url_for('reviews_list'))"""

NEW_DENY = """        flash('Performance reviews are created by HR Heads and Managers. You have view-only access on this page.', 'error')
        return redirect(url_for('reviews_list'))"""

if OLD_DENY in content:
    content = content.replace(OLD_DENY, NEW_DENY)
    try:
        ast.parse(content)
        with open(APP, 'w', encoding='utf-8') as f:
            f.write(content)
        print("  ✅ Clearer denial message (now visible via flash fix)")
    except SyntaxError as e:
        print(f"  ❌ {e}")
        shutil.copy2(f"{APP}.bak_rbac_{TS}", APP)
else:
    print("  ⚠️  denial pattern not matched")


# ═══════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════
print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  VERIFICATION")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
with open(APP, 'r') as f:
    c = f.read()
print(f"  {'✅' if 'can_create_review = role in' in c else '❌'} can_create_review logic in route")
print(f"  {'✅' if 'view-only access' in c else '⚠️ '} clearer denial message")
with open(REVIEWS, 'r') as f:
    r = f.read()
print(f"  {'✅' if '{% if can_create_review %}' in r else '❌'} conditional button in template")
print(f"  {'✅' if 'View-only access' in r else '❌'} info banner for view-only roles")
print(f"  {'✅' if 'get_flashed_messages' in r else '❌'} flash display in reviews page")
with open(BASE, 'r') as f:
    b = f.read()
print(f"  {'✅' if 'get_flashed_messages' in b else '❌'} global flash in base.html")
try:
    ast.parse(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")

print("\n  🎯 RBAC PERFECT — RESTART Flask, test:")
print("     • BP (hr_partner)  → NO 'New Review' button + view-only banner")
print("     • HR Head/Manager  → SEES 'New Review' button (works)")
print("     • Any denied direct /reviews/new → clear flash message (visible now)")
print("  📋 Logic: Performance Reviews CREATED by Heads/Managers, VIEWED by all")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
