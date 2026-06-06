"""
🎯 STAGE 3 — ML Context Display in Reviews
=============================================
Shows the linked ML prediction inside the review view page.
The supervisor sees the ML context while filling their rating.

Adds:
  1. review_view fetches linked prediction
  2. New card showing ML insights
  3. Cause analysis displayed prominently
  4. Confidence band visualization
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*72)
print("  🎯 STAGE 3 — ML Context Display in Reviews")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_stage3'))
print("💾 Backup\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════
# 1. Modify review_view to fetch linked prediction
# ═══════════════════════════════════════════════════════════════
print("🔨 1. Fetching linked prediction in review_view ...\n")

review_view_func = code.find('def review_view(review_id):')
if review_view_func > 0:
    # Find where rr is fetched
    rr_pos = code.find("rr, err = get_review_or_403", review_view_func)
    if rr_pos > 0:
        # Find next blank line after error handling
        next_section = code.find("self_rating = get_review_ratings", review_view_func)
        if next_section > 0:
            insert_at = code.rfind('\n', 0, next_section)

            ml_fetch = '''

    # STAGE 3: Fetch linked ML prediction if any
    linked_prediction = None
    if rr.get('prediction_id'):
        linked_prediction = query(
            "SELECT * FROM predictions WHERE id=%s",
            (rr['prediction_id'],), one=True
        )
'''

            if 'STAGE 3: Fetch linked ML' not in code:
                code = code[:insert_at] + ml_fetch + code[insert_at:]
                print("  ✅ Added linked_prediction fetch")

    # Pass to template
    render_pat = re.compile(
        r"(return render_template\('review_view\.html',[^)]+)\)"
    )
    matches = list(render_pat.finditer(code))
    for m in matches:
        if 'linked_prediction' not in m.group(0):
            new_call = m.group(1) + ', linked_prediction=linked_prediction)'
            code = code.replace(m.group(0), new_call, 1)
            print("  ✅ linked_prediction passed to template")
            break

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("  ✅ app.py valid\n")
except SyntaxError as e:
    print(f"  ❌ Syntax error at line {e.lineno}: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# 2. Update review_view.html with ML Context card
# ═══════════════════════════════════════════════════════════════
print("🔨 2. Adding ML Context card to review_view.html ...\n")

REVIEW_VIEW = TEMPLATES_DIR / "review_view.html"
if REVIEW_VIEW.exists():
    shutil.copy(REVIEW_VIEW, REVIEW_VIEW.with_suffix('.html.bak_stage3'))
    with open(REVIEW_VIEW, 'r') as f:
        html = f.read()

    ml_card = '''
{# STAGE 3: ML Prediction Context Card #}
{% if linked_prediction %}
<div class="card ml-context-card">
  <div class="card-title" style="display:flex;align-items:center;gap:0.5rem;">
    🧠 ML Prediction Context
    <span class="ml-badge ml-{{ linked_prediction.risk_level|lower }}">{{ linked_prediction.risk_level }}</span>
  </div>

  <div class="ml-grid">
    <div class="ml-box">
      <div class="ml-label">Churn Probability</div>
      <div class="ml-value" style="font-size:1.6rem;color:{% if linked_prediction.risk_level in ['HIGH','CRITICAL'] %}#fca5a5{% else %}#86efac{% endif %};">
        {{ linked_prediction.churn_probability }}%
      </div>
    </div>

    <div class="ml-box">
      <div class="ml-label">Ensemble Confidence</div>
      <div class="ml-value" style="font-size:1.1rem;">
        {% if linked_prediction.agreement %}{{ linked_prediction.agreement }}{% else %}—{% endif %}
      </div>
      <div class="ml-sub">
        RF: {{ linked_prediction.rf_probability or '—' }}% ·
        NN: {{ linked_prediction.mlp_probability or linked_prediction.nn_probability or '—' }}%
      </div>
    </div>

    <div class="ml-box">
      <div class="ml-label">Predicted On</div>
      <div class="ml-value" style="font-size:0.95rem;">
        {{ linked_prediction.created_at.strftime('%d %b %Y') if linked_prediction.created_at else '—' }}
      </div>
    </div>

    <div class="ml-box">
      <div class="ml-label">Predicted By</div>
      <div class="ml-value" style="font-size:0.95rem;">
        ML Model V2 (RF+NN)
      </div>
    </div>
  </div>

  {# Key ML signals from prediction data #}
  <div class="ml-signals">
    <div class="ml-signals-title">📊 Key Signals from Prediction:</div>
    <div class="ml-signal-grid">
      {% if linked_prediction.performance_rating %}
      <div class="ml-signal"><strong>Performance:</strong> {{ linked_prediction.performance_rating }}/5</div>
      {% endif %}
      {% if linked_prediction.job_satisfaction %}
      <div class="ml-signal"><strong>Satisfaction:</strong> {{ linked_prediction.job_satisfaction }}/5</div>
      {% endif %}
      {% if linked_prediction.work_life_balance %}
      <div class="ml-signal"><strong>Work-Life Balance:</strong> {{ linked_prediction.work_life_balance }}/5</div>
      {% endif %}
      {% if linked_prediction.last_promotion_years is not none %}
      <div class="ml-signal"><strong>Last Promotion:</strong> {{ linked_prediction.last_promotion_years }} years ago</div>
      {% endif %}
      {% if linked_prediction.monthly_overtime %}
      <div class="ml-signal"><strong>Overtime:</strong> {{ linked_prediction.monthly_overtime }} hrs/month</div>
      {% endif %}
    </div>
  </div>

  <div style="margin-top:1rem;padding:0.7rem;background:rgba(59,130,246,0.08);border-radius:6px;font-size:0.78rem;color:var(--mut);line-height:1.5;">
    💡 <strong style="color:#93c5fd;">Why this matters:</strong>
    The ML model identified concerning patterns BEFORE this review was created.
    Use these insights to inform your supervisor rating and discuss specific
    concerns with the employee.
  </div>
</div>

<style>
.ml-context-card {
  background: linear-gradient(135deg, rgba(124,58,237,0.06), rgba(59,130,246,0.04));
  border-left: 4px solid #7c3aed;
}
.ml-badge {
  display:inline-block; padding:0.2rem 0.6rem;
  border-radius:12px; font-size:0.7rem; font-weight:700;
}
.ml-low { background:rgba(34,197,94,0.2); color:#86efac; }
.ml-medium { background:rgba(245,158,11,0.2); color:#fcd34d; }
.ml-high { background:rgba(239,68,68,0.2); color:#fca5a5; }
.ml-critical { background:rgba(220,38,38,0.3); color:#fecaca; }

.ml-grid {
  display:grid;
  grid-template-columns:repeat(auto-fit,minmax(160px,1fr));
  gap:0.7rem;
  margin-top:0.7rem;
}
.ml-box {
  background:var(--s1);
  padding:0.7rem 0.9rem;
  border-radius:8px;
  border:1px solid var(--bd);
}
.ml-label { font-size:0.65rem; color:var(--mut); text-transform:uppercase; letter-spacing:0.04em; margin-bottom:0.3rem; }
.ml-value { font-size:1rem; font-weight:700; color:var(--text); }
.ml-sub { font-size:0.7rem; color:var(--mut); margin-top:0.2rem; }
.ml-signals { margin-top:1rem; }
.ml-signals-title { font-size:0.85rem; font-weight:600; color:var(--text); margin-bottom:0.5rem; }
.ml-signal-grid {
  display:grid;
  grid-template-columns:repeat(auto-fit,minmax(170px,1fr));
  gap:0.4rem;
}
.ml-signal {
  font-size:0.78rem;
  padding:0.4rem 0.6rem;
  background:rgba(255,255,255,0.03);
  border-radius:5px;
  color:var(--mut);
}
.ml-signal strong { color:var(--text); }
</style>
{% endif %}
'''

    if 'STAGE 3: ML Prediction Context' not in html:
        # Inject right after the action buttons card, before the Discrepancies card
        marker_options = [
            'Discrepancies Detected',
            'Ratings Comparison',
        ]
        inserted = False
        for marker in marker_options:
            pos = html.find(marker)
            if pos > 0:
                # Walk back to find the start of that card
                card_start = html.rfind('<div class="card"', 0, pos)
                if card_start > 0:
                    html = html[:card_start] + ml_card + '\n\n' + html[card_start:]
                    inserted = True
                    print(f"  ✅ ML card injected before '{marker}'")
                    break

        if not inserted:
            # Fallback: inject before the first {% endblock %}
            endblock = re.search(r'\{%\s*endblock\s*%\}\s*$', html)
            if endblock:
                html = html[:endblock.start()] + ml_card + '\n' + html[endblock.start():]
                print("  ✅ ML card injected before endblock (fallback)")

        with open(REVIEW_VIEW, 'w') as f:
            f.write(html)
    else:
        print("  ℹ️  ML context card already present")

print("\n" + "="*72)
print("  ✅ STAGE 3 COMPLETE — ML Context visible in reviews!")
print("="*72)
