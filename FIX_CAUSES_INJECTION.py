"""
🎯 FIX — Force-inject Churn Causes display block into index.html
=====================================================================
Manually places the cards in the right place by searching for the
prediction-result block markers.

Run from CHURN copy 3/web folder:
    python3 FIX_CAUSES_INJECTION.py
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"
INDEX_HTML = TEMPLATES_DIR / "index.html"

print("="*70)
print("  🎯 FIX — Force-inject Churn Causes")
print("="*70 + "\n")

# Step 1: Diagnose
print("🔍 Diagnosing...")
with open(APP_PY, 'r') as f:
    code = f.read()
with open(INDEX_HTML, 'r') as f:
    html = f.read()

has_func = 'def analyze_churn_causes' in code
has_call = 'analyze_churn_causes(' in code and 'emp_data_for_analysis' in code
has_template = 'churn_causes' in html and 'causes-section' in html

print(f"  • app.py has analyze_churn_causes function: {'✅' if has_func else '❌'}")
print(f"  • app.py calls analyzer in /predict:        {'✅' if has_call else '❌'}")
print(f"  • index.html has cards block:                {'✅' if has_template else '❌'}\n")

if not has_func or not has_call:
    print("  ⚠️  Run ADD_CHURN_CAUSES.py first to add backend logic")
    sys.exit(0)

# Backup
shutil.copy(INDEX_HTML, INDEX_HTML.with_suffix('.html.bak_force'))
print("💾 Backup: index.html.bak_force\n")

# ═══════════════════════════════════════════════════════════════
# STEP 2: Find the prediction result block in index.html
# ═══════════════════════════════════════════════════════════════
print("🔨 Finding prediction result block...\n")

# Look for the result rendering — typical patterns:
# 1) {% if risk %} ... {% endif %}
# 2) {% if prob %} ... {% endif %}
# 3) {% if prediction %} ... {% endif %}

# Let's find the LAST {% endif %} that closes a result block (before the form)
# Strategy: find {% if risk %} and inject right BEFORE its matching {% endif %}

result_block = None
for pattern in [r'\{%\s*if\s+risk\s*%\}', r'\{%\s*if\s+prob\s*%\}', r'\{%\s*if\s+prediction\s*%\}']:
    match = re.search(pattern, html)
    if match:
        result_block = match
        print(f"  ✅ Found result block: {match.group(0)}")
        break

if not result_block:
    print("  ⚠️  No {% if risk %} block found. Trying alternative...")
    # Look for ml-grid or risk-pill class as marker
    for marker in ['class="ml-grid"', 'class="rp"', 'risk-pill', 'class="risk"']:
        if marker in html:
            print(f"  ℹ️  Found marker: {marker}")
            break

# Cards block (Jinja2)
cards_block = '''
  {# ═══════════ CHURN CAUSE ANALYSIS ═══════════ #}
  {% if churn_causes %}
  <div class="causes-section">
    <h3 class="causes-section-title">🔍 Why This Prediction? — Cause Analysis</h3>

    <div class="card causes-card">
      <div class="card-title">🎯 Personal Analysis — Specific to this employee</div>

      {% if churn_causes.personal.critical %}
      <div class="cause-group cause-critical">
        <div class="cause-group-title">⚠️ Critical Issues ({{ churn_causes.personal.critical|length }})</div>
        {% for item in churn_causes.personal.critical %}
        <div class="cause-item">
          <span class="cause-icon">{{ item.icon }}</span>
          <div class="cause-text">
            <div class="cause-title">{{ item.title }}</div>
            <div class="cause-detail">{{ item.detail }}</div>
            <div class="cause-why"><em>Why?</em> {{ item.why }}</div>
          </div>
        </div>
        {% endfor %}
      </div>
      {% endif %}

      {% if churn_causes.personal.warning %}
      <div class="cause-group cause-warning">
        <div class="cause-group-title">⚡ Warning Signs ({{ churn_causes.personal.warning|length }})</div>
        {% for item in churn_causes.personal.warning %}
        <div class="cause-item">
          <span class="cause-icon">{{ item.icon }}</span>
          <div class="cause-text">
            <div class="cause-title">{{ item.title }}</div>
            <div class="cause-detail">{{ item.detail }}</div>
            <div class="cause-why"><em>Why?</em> {{ item.why }}</div>
          </div>
        </div>
        {% endfor %}
      </div>
      {% endif %}

      {% if churn_causes.personal.positive %}
      <div class="cause-group cause-positive">
        <div class="cause-group-title">✅ Strengths ({{ churn_causes.personal.positive|length }})</div>
        {% for item in churn_causes.personal.positive %}
        <div class="cause-item">
          <span class="cause-icon">{{ item.icon }}</span>
          <div class="cause-text">
            <div class="cause-title">{{ item.title }}</div>
            <div class="cause-detail">{{ item.detail }}</div>
            <div class="cause-why"><em>Why?</em> {{ item.why }}</div>
          </div>
        </div>
        {% endfor %}
      </div>
      {% endif %}
    </div>

    {% if churn_causes.institutional %}
    <div class="card causes-card">
      <div class="card-title">📊 Top Causes in Your Institution (Last 6 Months)</div>
      <p class="muted small">Based on past HIGH/CRITICAL predictions in your institution.</p>
      <div class="trend-list">
        {% for icon, label, count, pct in churn_causes.institutional %}
        <div class="trend-item">
          <span class="trend-rank">{{ loop.index }}</span>
          <span class="trend-icon">{{ icon }}</span>
          <div class="trend-text">
            <div class="trend-label">{{ label }}</div>
            <div class="trend-bar-wrap">
              <div class="trend-bar" style="width:{{ pct }}%"></div>
            </div>
          </div>
          <div class="trend-stats">
            <strong>{{ count }}</strong>
            <small>{{ pct }}%</small>
          </div>
        </div>
        {% endfor %}
      </div>
    </div>
    {% endif %}
  </div>
  {% endif %}

'''

# Remove any previous broken injection
html = re.sub(r'\{# ═+ CHURN CAUSE ANALYSIS ═+ #\}.*?\{# end-causes #\}', '', html, flags=re.DOTALL)
html = re.sub(r'\{#\s*═══════════════════════════════════════════════════════════════\s*\n\s*CHURN CAUSE ANALYSIS.*?\{% endif %\}\s*\n\s*\{% endif %\}', '', html, flags=re.DOTALL)

# ═══════════════════════════════════════════════════════════════
# STEP 3: Inject in the right place
# ═══════════════════════════════════════════════════════════════
injected = False

# Strategy 1: Insert AFTER {% if risk %} and its risk-pill block, BEFORE its {% endif %}
# We'll find {% if risk %} and find its matching {% endif %} (Jinja matching)
if result_block:
    start_pos = result_block.start()
    # Find the matching {% endif %}
    # Simple counting: track {% if ... %} and {% endif %} pairs
    pos = result_block.end()
    depth = 1
    while pos < len(html) and depth > 0:
        if_match = re.search(r'\{%\s*if\b', html[pos:])
        endif_match = re.search(r'\{%\s*endif\s*%\}', html[pos:])
        elif_match = re.search(r'\{%\s*elif\b', html[pos:])

        if not endif_match:
            break

        endif_pos = pos + endif_match.start()

        if if_match and (pos + if_match.start()) < endif_pos:
            depth += 1
            pos = pos + if_match.end()
        else:
            depth -= 1
            if depth == 0:
                # Inject right before this {% endif %}
                html = html[:endif_pos] + cards_block + html[endif_pos:]
                injected = True
                print(f"  ✅ Injected cards inside the {{% if risk %}} block")
                break
            pos = pos + endif_match.end()

# Strategy 2: If still not injected, inject after the </form> closing or after the predict result wrap
if not injected:
    # Find the form's closing
    form_end = html.find('</form>')
    if form_end > 0:
        # Check what's after form
        # Insert AFTER the form end (after the form tag itself ends)
        insert_at = form_end + len('</form>')
        html = html[:insert_at] + '\n' + cards_block + html[insert_at:]
        injected = True
        print(f"  ✅ Injected cards after </form>")

# Strategy 3: Last resort - inject before the {% endblock %} of the content block
if not injected:
    endblock_match = re.search(r'\{%\s*endblock\s*%\}', html)
    if endblock_match:
        html = html[:endblock_match.start()] + cards_block + '\n' + html[endblock_match.start():]
        injected = True
        print(f"  ✅ Injected cards before {{% endblock %}}")

if not injected:
    print("  ❌ Could not find a place to inject. Manual edit needed.")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# STEP 4: Make sure CSS is present
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Verifying CSS...")

if '.causes-section' not in html:
    print("  ⚠️  CSS missing — injecting now")
    causes_css = '''

/* CHURN CAUSES SECTION */
.causes-section { margin-top: 1.5rem; }
.causes-section-title {
  font-size: 1rem; font-weight: 600; color: var(--text);
  margin: 0 0 1rem 0; padding-bottom: 0.5rem;
  border-bottom: 1px solid var(--bd2);
}
.causes-card { margin-bottom: 1rem; }
.cause-group {
  margin: 0.85rem 0; padding: 0.85rem;
  border-radius: 8px; border-left: 3px solid;
}
.cause-group.cause-critical { background: rgba(239,68,68,0.08); border-color: #ef4444; }
.cause-group.cause-warning  { background: rgba(245,158,11,0.08); border-color: #f59e0b; }
.cause-group.cause-positive { background: rgba(34,197,94,0.08);  border-color: #22c55e; }
.cause-group-title {
  font-size: 0.75rem; font-weight: 700; letter-spacing: 0.04em;
  text-transform: uppercase; margin-bottom: 0.6rem;
}
.cause-critical .cause-group-title { color: #fca5a5; }
.cause-warning  .cause-group-title { color: #fcd34d; }
.cause-positive .cause-group-title { color: #86efac; }
.cause-item {
  display: flex; align-items: flex-start; gap: 0.7rem;
  padding: 0.5rem 0; border-bottom: 1px solid rgba(255,255,255,0.05);
}
.cause-item:last-child { border-bottom: none; }
.cause-icon { font-size: 1.3rem; flex-shrink: 0; width: 1.8rem; text-align: center; }
.cause-text { flex: 1; min-width: 0; }
.cause-title { font-size: 0.85rem; font-weight: 600; color: var(--text); margin-bottom: 0.15rem; }
.cause-detail { font-size: 0.78rem; color: var(--mut); margin-bottom: 0.25rem; }
.cause-why { font-size: 0.72rem; color: var(--mut); line-height: 1.5; }
.cause-why em { color: var(--ac); font-style: normal; font-weight: 600; }
.trend-list { margin-top: 0.7rem; }
.trend-item {
  display: flex; align-items: center; gap: 0.7rem;
  padding: 0.55rem 0; border-bottom: 1px solid var(--bd2);
}
.trend-item:last-child { border-bottom: none; }
.trend-rank {
  width: 22px; height: 22px;
  display: inline-flex; align-items: center; justify-content: center;
  border-radius: 50%; background: var(--ac); color: #fff;
  font-size: 0.7rem; font-weight: 700; flex-shrink: 0;
}
.trend-icon { font-size: 1.2rem; flex-shrink: 0; }
.trend-text { flex: 1; min-width: 0; }
.trend-label { font-size: 0.8rem; font-weight: 500; color: var(--text); margin-bottom: 0.3rem; }
.trend-bar-wrap { height: 5px; background: var(--s2); border-radius: 3px; overflow: hidden; }
.trend-bar { height: 100%; background: linear-gradient(90deg,#ef4444,#f59e0b); transition: width 0.3s; }
.trend-stats { text-align: right; flex-shrink: 0; min-width: 60px; }
.trend-stats strong { display: block; font-size: 1rem; color: var(--text); }
.trend-stats small { font-size: 0.7rem; color: var(--mut); }
@media (max-width: 600px) {
  .cause-item { gap: 0.5rem; }
  .cause-icon { font-size: 1.1rem; width: 1.5rem; }
  .cause-title { font-size: 0.78rem; }
  .cause-detail, .cause-why { font-size: 0.7rem; }
}
'''
    style_close = re.search(r'(\{%\s*block\s+extra_styles\s*%\})(\{%\s*endblock\s*%\})', html)
    if style_close:
        html = html.replace(style_close.group(0),
                            style_close.group(1) + causes_css + style_close.group(2))
        print("  ✅ CSS injected into extra_styles")
    elif '</style>' in html:
        html = html.replace('</style>', causes_css + '\n</style>', 1)
        print("  ✅ CSS injected before </style>")
    elif '</head>' in html:
        html = html.replace('</head>', f'<style>{causes_css}</style>\n</head>', 1)
        print("  ✅ CSS injected before </head>")

with open(INDEX_HTML, 'w') as f:
    f.write(html)

print("\n" + "="*70)
print("  ✅ FIX APPLIED!")
print("="*70)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
  1. Open http://192.168.0.121:5002/predict
  2. Fill the form COMPLETELY (all required fields)
  3. Click "Analyse Churn Risk"
  4. The cards should appear BELOW the prediction result
  5. If still not visible → check browser DevTools (F12) Console for errors
""")
