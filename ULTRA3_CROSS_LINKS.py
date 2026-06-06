"""
🎯 ULTRA 3 — Cross-Page Links + Predict vs Review Clarity
============================================================
Adds smart navigation between pages:

  Employee Profile:
    + 🧠 Run Quick Prediction
    + 📋 Create Formal Review
    + 🕐 View History

  Prediction Result:
    + 📋 Promote to Formal Review

  Review:
    + 🧠 Run Quick Prediction for this employee
    + 👤 View Employee Profile

Also: Predict page top banner clarifies the difference.
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*72)
print("  🎯 ULTRA 3 — Cross-Page Links")
print("="*72 + "\n")

# ═══════════════════════════════════════════════════════════════
# 1. employee_view.html — add "Create Review" button
# ═══════════════════════════════════════════════════════════════
print("🔨 1. Employee Profile cross-links ...\n")

EMP_VIEW = TEMPLATES_DIR / "employee_view.html"
if EMP_VIEW.exists():
    shutil.copy(EMP_VIEW, EMP_VIEW.with_suffix('.html.bak_ultra3'))
    with open(EMP_VIEW, 'r') as f:
        html = f.read()

    if 'Create Review' not in html and 'review_new' not in html:
        # Find the existing actions block (Run Prediction + Edit + Deactivate)
        actions_pat = re.search(
            r'(<a[^>]+url_for\(\'employee_predict\'[^>]*>.*?Run Prediction.*?</a>)',
            html, re.DOTALL
        )
        if actions_pat:
            create_review_btn = (
                '<a href="{{ url_for(\'review_new\') }}?employee_id={{ emp.id }}" '
                'class="btn" style="background:rgba(202,138,4,0.15);color:#fcd34d;'
                'border:1px solid rgba(202,138,4,0.3);">📋 Create Review</a>\n  '
            )
            insert_pos = actions_pat.end()
            html = html[:insert_pos] + '\n  ' + create_review_btn + html[insert_pos:]
            with open(EMP_VIEW, 'w') as f:
                f.write(html)
            print("  ✅ '📋 Create Review' button added to employee profile")

# ═══════════════════════════════════════════════════════════════
# 2. predict result section — add "Promote to Review" 
# ═══════════════════════════════════════════════════════════════
print("\n🔨 2. Predict Result cross-links ...\n")

INDEX_HTML = TEMPLATES_DIR / "index.html"
if INDEX_HTML.exists():
    shutil.copy(INDEX_HTML, INDEX_HTML.with_suffix('.html.bak_ultra3'))
    with open(INDEX_HTML, 'r') as f:
        html = f.read()

    # Find where the result block displays — after {% if result %}
    if 'Promote to Formal Review' not in html and '{% if result %}' in html:
        # Find {% if result %} block
        result_open = html.find('{% if result %}')
        if result_open > 0:
            # Add a "what's next" card right after the if opens
            whats_next_card = '''
{# ULTRA 3: What's next after prediction #}
{% if result and result.risk_level in ['HIGH', 'CRITICAL'] %}
<div class="card" style="background:linear-gradient(135deg,rgba(202,138,4,0.08),rgba(245,158,11,0.05));border-left:3px solid #ca8a04;margin-top:1rem;">
  <div class="card-title" style="color:#fcd34d;">📋 Recommended Next Step</div>
  <p style="font-size:0.85rem;color:var(--mut);line-height:1.5;margin-bottom:0.7rem;">
    This employee shows <strong>{{ result.risk_level }}</strong> risk. Consider creating a formal performance review with the Self-Assessment + Supervisor workflow to validate and document the findings.
  </p>
  {% if form.employee_profile_id %}
  <a href="{{ url_for('review_new') }}?employee_id={{ form.employee_profile_id }}" class="btn btn-primary">
    📋 Promote to Formal Review →
  </a>
  {% else %}
  <small style="color:var(--mut);font-style:italic;">Tip: pick an existing employee in the wizard to enable this shortcut.</small>
  {% endif %}
</div>
{% endif %}
'''
            # Find a good injection point — after the </div> of result main card
            # Use a marker we can rely on
            insert_marker = '{% if result %}'
            html = html.replace(insert_marker, insert_marker + whats_next_card, 1)
            with open(INDEX_HTML, 'w') as f:
                f.write(html)
            print("  ✅ 'Promote to Formal Review' card added to predict results")

# ═══════════════════════════════════════════════════════════════
# 3. Add explanatory banner at top of /predict
# ═══════════════════════════════════════════════════════════════
print("\n🔨 3. Predict vs Review clarity banner ...\n")

with open(INDEX_HTML, 'r') as f:
    html = f.read()

if 'predict-vs-review-banner' not in html and not html.find('Quick Churn Prediction'):
    banner = '''
<!-- ULTRA 3: Predict vs Review explainer -->
<div class="predict-vs-review-banner">
  <div class="pvr-content">
    <span class="pvr-icon">🧠</span>
    <div class="pvr-text">
      <div class="pvr-title">Quick Churn Prediction</div>
      <div class="pvr-sub">Instant ML risk score. For formal evaluation cycles with Self-Assessment workflow, use <a href="{{ url_for('reviews_list') }}" style="color:#fcd34d;">Performance Reviews</a> instead.</div>
    </div>
  </div>
</div>

<style>
.predict-vs-review-banner {
  background: linear-gradient(135deg, rgba(59,130,246,0.08), rgba(124,58,237,0.05));
  border: 1px solid rgba(59,130,246,0.25);
  border-radius: 12px;
  padding: 1rem 1.2rem;
  margin-bottom: 1.2rem;
}
.pvr-content { display: flex; gap: 0.9rem; align-items: center; }
.pvr-icon { font-size: 1.8rem; flex-shrink: 0; }
.pvr-title { font-size: 1rem; font-weight: 700; color: var(--text); margin-bottom: 0.2rem; }
.pvr-sub { font-size: 0.78rem; color: var(--mut); line-height: 1.45; }
</style>
'''
    # Inject after {% block content %}
    block_pat = re.search(r"\{%\s*block\s+content\s*%\}", html)
    if block_pat:
        insert_pos = block_pat.end()
        html = html[:insert_pos] + '\n' + banner + html[insert_pos:]
        with open(INDEX_HTML, 'w') as f:
            f.write(html)
        print("  ✅ Predict vs Review banner added")

# ═══════════════════════════════════════════════════════════════
# 4. Add reviews → predict link in review_view.html
# ═══════════════════════════════════════════════════════════════
print("\n🔨 4. Review → Predict cross-link ...\n")

REVIEW_VIEW = TEMPLATES_DIR / "review_view.html"
if REVIEW_VIEW.exists():
    shutil.copy(REVIEW_VIEW, REVIEW_VIEW.with_suffix('.html.bak_ultra3'))
    with open(REVIEW_VIEW, 'r') as f:
        html = f.read()

    if 'Run Quick Prediction' not in html:
        # Add a quick-action card after the main info
        quick_card = '''
{# ULTRA 3: Quick actions related to this review #}
<div class="card" style="display:flex;gap:0.7rem;flex-wrap:wrap;">
  <a href="{{ url_for('employee_view', emp_id=rr.employee_profile_id) }}" class="btn btn-sm">
    👤 View Employee Profile
  </a>
  <a href="{{ url_for('predict') }}?employee_id={{ rr.employee_profile_id }}" class="btn btn-sm">
    🧠 Run Quick Prediction
  </a>
</div>
'''
        # Find the existing action card (with Fill Self/Supervisor buttons)
        # Inject before the Ratings Comparison card
        comp_marker = 'Ratings Comparison'
        comp_pos = html.find(comp_marker)
        if comp_pos > 0:
            # Walk back to find the start of that card div
            card_start = html.rfind('<div class="card"', 0, comp_pos)
            if card_start > 0:
                html = html[:card_start] + quick_card + '\n\n' + html[card_start:]
                with open(REVIEW_VIEW, 'w') as f:
                    f.write(html)
                print("  ✅ Quick links added to review view")

print("\n" + "="*72)
print("  ✅ ULTRA 3 COMPLETE!")
print("="*72)
