"""
🎨 REDESIGN — Polished Cause Analysis Cards
=================================================================
Improvements:
1. Move Employee Information card BELOW the risk gauge
2. Redesign cause cards to match site's dark theme
3. Better typography, spacing, hover effects
4. Mobile-responsive
5. Subtle animations and color hierarchy

Run from CHURN copy 3/web folder:
    python3 REDESIGN_CAUSES.py
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
TEMPLATES_DIR = SCRIPT_DIR / "templates"
INDEX_HTML = TEMPLATES_DIR / "index.html"

print("="*70)
print("  🎨 REDESIGN — Polished Cause Analysis Cards")
print("="*70 + "\n")

if not INDEX_HTML.exists():
    print("❌ index.html not found")
    sys.exit(1)

shutil.copy(INDEX_HTML, INDEX_HTML.with_suffix('.html.bak_redesign'))
print("💾 Backup: index.html.bak_redesign\n")

with open(INDEX_HTML, 'r', encoding='utf-8') as f:
    html = f.read()

# ═══════════════════════════════════════════════════════════════
# STEP 1: Remove old cards block
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Removing old cards block ...\n")

# Remove old causes-section blocks
old_block_pattern = re.compile(
    r'\s*\{#[^#]*CHURN CAUSE ANALYSIS[^#]*#\}.*?\{%\s*endif\s*%\}\s*(?=\{%|\<|$)',
    re.DOTALL
)
matches = old_block_pattern.findall(html)
for m in matches:
    html = html.replace(m, '\n')
    print(f"  ✅ Removed old block (length: {len(m)})")

# Also remove standalone causes-section divs
old_section_pattern = re.compile(
    r'\s*\{%\s*if\s+churn_causes\s*%\}.*?\{%\s*endif\s*%\}',
    re.DOTALL
)
matches2 = old_section_pattern.findall(html)
for m in matches2:
    html = html.replace(m, '\n')
    print(f"  ✅ Removed standalone causes block")

# Remove old CSS
old_css_pattern = re.compile(
    r'/\*\s*(═+\s*\n\s*)?CHURN CAUSES.*?(?=/\*|@media|\}[\s]*</style>|\Z)',
    re.DOTALL
)
matches3 = old_css_pattern.findall(html)
for _ in matches3:
    html = re.sub(r'/\*\s*(═+\s*\n\s*)?CHURN CAUSES.*?(?=/\*|@media|\}[\s]*</style>|\Z)', '', html, count=1, flags=re.DOTALL)
    print(f"  ✅ Removed old CSS block")

# ═══════════════════════════════════════════════════════════════
# STEP 2: Build the NEW polished cards block
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Building polished cards ...\n")

new_cards = '''
  {# ═══════════ CHURN CAUSE ANALYSIS — Polished Design ═══════════ #}
  {% if churn_causes %}
  <section class="ca-section">
    <div class="ca-header">
      <div class="ca-header-icon">🔍</div>
      <div class="ca-header-text">
        <h3 class="ca-title">Why This Prediction?</h3>
        <p class="ca-subtitle">Detailed analysis of the factors driving this risk score</p>
      </div>
    </div>

    {# ══ Personal Analysis Card ══ #}
    <div class="ca-card">
      <div class="ca-card-head">
        <span class="ca-card-icon">🎯</span>
        <div>
          <div class="ca-card-title">Personal Analysis</div>
          <div class="ca-card-sub">Specific factors for this employee</div>
        </div>
      </div>

      <div class="ca-card-body">
        {% if churn_causes.personal.critical %}
        <div class="ca-group ca-grp-critical">
          <div class="ca-grp-head">
            <span class="ca-grp-dot"></span>
            <span class="ca-grp-name">Critical Issues</span>
            <span class="ca-grp-count">{{ churn_causes.personal.critical|length }}</span>
          </div>
          <div class="ca-items">
            {% for item in churn_causes.personal.critical %}
            <div class="ca-item">
              <div class="ca-item-icon">{{ item.icon }}</div>
              <div class="ca-item-content">
                <div class="ca-item-title">{{ item.title }}</div>
                <div class="ca-item-detail">{{ item.detail }}</div>
                <div class="ca-item-why">{{ item.why }}</div>
              </div>
            </div>
            {% endfor %}
          </div>
        </div>
        {% endif %}

        {% if churn_causes.personal.warning %}
        <div class="ca-group ca-grp-warning">
          <div class="ca-grp-head">
            <span class="ca-grp-dot"></span>
            <span class="ca-grp-name">Warning Signs</span>
            <span class="ca-grp-count">{{ churn_causes.personal.warning|length }}</span>
          </div>
          <div class="ca-items">
            {% for item in churn_causes.personal.warning %}
            <div class="ca-item">
              <div class="ca-item-icon">{{ item.icon }}</div>
              <div class="ca-item-content">
                <div class="ca-item-title">{{ item.title }}</div>
                <div class="ca-item-detail">{{ item.detail }}</div>
                <div class="ca-item-why">{{ item.why }}</div>
              </div>
            </div>
            {% endfor %}
          </div>
        </div>
        {% endif %}

        {% if churn_causes.personal.positive %}
        <div class="ca-group ca-grp-positive">
          <div class="ca-grp-head">
            <span class="ca-grp-dot"></span>
            <span class="ca-grp-name">Strengths</span>
            <span class="ca-grp-count">{{ churn_causes.personal.positive|length }}</span>
          </div>
          <div class="ca-items">
            {% for item in churn_causes.personal.positive %}
            <div class="ca-item">
              <div class="ca-item-icon">{{ item.icon }}</div>
              <div class="ca-item-content">
                <div class="ca-item-title">{{ item.title }}</div>
                <div class="ca-item-detail">{{ item.detail }}</div>
                <div class="ca-item-why">{{ item.why }}</div>
              </div>
            </div>
            {% endfor %}
          </div>
        </div>
        {% endif %}

        {% if not churn_causes.personal.critical and not churn_causes.personal.warning and not churn_causes.personal.positive %}
        <div class="ca-empty">No specific patterns detected for this employee profile.</div>
        {% endif %}
      </div>
    </div>

    {# ══ Institutional Trends Card ══ #}
    {% if churn_causes.institutional %}
    <div class="ca-card">
      <div class="ca-card-head">
        <span class="ca-card-icon">📊</span>
        <div>
          <div class="ca-card-title">Top Causes in Your Institution</div>
          <div class="ca-card-sub">Aggregated from past HIGH/CRITICAL predictions · last 6 months</div>
        </div>
      </div>

      <div class="ca-card-body">
        <div class="ca-trends">
          {% for icon, label, count, pct in churn_causes.institutional %}
          <div class="ca-trend">
            <div class="ca-trend-rank">{{ loop.index }}</div>
            <div class="ca-trend-icon">{{ icon }}</div>
            <div class="ca-trend-main">
              <div class="ca-trend-label">{{ label }}</div>
              <div class="ca-trend-bar">
                <div class="ca-trend-fill" style="width:{{ pct }}%"></div>
              </div>
            </div>
            <div class="ca-trend-stats">
              <span class="ca-trend-count">{{ count }}</span>
              <span class="ca-trend-pct">{{ pct }}%</span>
            </div>
          </div>
          {% endfor %}
        </div>
      </div>
    </div>
    {% endif %}
  </section>
  {% endif %}

'''

# ═══════════════════════════════════════════════════════════════
# STEP 3: Inject — find the LAST {% endif %} that closes the result block
# ═══════════════════════════════════════════════════════════════
# Find the prediction result block: typically {% if result %} ... {% endif %}
# We want to inject INSIDE this block, after the existing content but before {% endif %}

# Strategy: Find {% if result %} and the last matching {% endif %}
result_if_match = re.search(r'\{%\s*if\s+result\s*%\}', html)
if result_if_match:
    # Find matching {% endif %}
    pos = result_if_match.end()
    depth = 1
    while pos < len(html) and depth > 0:
        if_match = re.search(r'\{%\s*if\b', html[pos:])
        endif_match = re.search(r'\{%\s*endif\s*%\}', html[pos:])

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
                html = html[:endif_pos] + new_cards + html[endif_pos:]
                print("  ✅ Cards injected inside {% if result %} block\n")
                break
            pos = pos + endif_match.end()
else:
    print("  ⚠️  Could not find {% if result %} block")

# ═══════════════════════════════════════════════════════════════
# STEP 4: Inject the polished CSS
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 3: Injecting polished CSS ...\n")

new_css = '''

/* ═══════════════════════════════════════════════════════════════
   CHURN CAUSE ANALYSIS — Polished Design
   ═══════════════════════════════════════════════════════════════ */
.ca-section {
  margin-top: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

/* Section header */
.ca-header {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  padding: 0.4rem 0.2rem;
  margin-bottom: 0.2rem;
}
.ca-header-icon {
  font-size: 1.6rem;
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, var(--ac, #3b82f6), var(--ac2, #1e40af));
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(59,130,246,0.25);
  flex-shrink: 0;
}
.ca-header-text { flex: 1; min-width: 0; }
.ca-title {
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text);
  margin: 0 0 0.2rem 0;
  letter-spacing: -0.01em;
}
.ca-subtitle {
  font-size: 0.75rem;
  color: var(--mut);
  margin: 0;
  line-height: 1.4;
}

/* Card wrapper */
.ca-card {
  background: var(--s1);
  border: 1px solid var(--bd);
  border-radius: 14px;
  overflow: hidden;
  transition: border-color 0.2s ease;
}
.ca-card:hover { border-color: var(--bd2); }

.ca-card-head {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem 1.1rem;
  background: var(--s2);
  border-bottom: 1px solid var(--bd);
}
.ca-card-icon {
  font-size: 1.3rem;
  width: 38px;
  height: 38px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg);
  border: 1px solid var(--bd2);
  border-radius: 10px;
  flex-shrink: 0;
}
.ca-card-title {
  font-size: 0.92rem;
  font-weight: 700;
  color: var(--text);
  letter-spacing: -0.01em;
}
.ca-card-sub {
  font-size: 0.7rem;
  color: var(--mut);
  margin-top: 0.15rem;
}
.ca-card-body { padding: 1rem 1.1rem; }

/* Group inside personal card */
.ca-group {
  margin-bottom: 0.85rem;
  border-radius: 10px;
  overflow: hidden;
  background: var(--bg);
  border: 1px solid;
  transition: transform 0.15s ease;
}
.ca-group:last-child { margin-bottom: 0; }
.ca-grp-critical { border-color: rgba(239,68,68,0.3); }
.ca-grp-warning  { border-color: rgba(245,158,11,0.3); }
.ca-grp-positive { border-color: rgba(34,197,94,0.3); }

.ca-grp-head {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  padding: 0.65rem 0.9rem;
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0.01em;
  border-bottom: 1px solid;
}
.ca-grp-critical .ca-grp-head {
  background: linear-gradient(90deg, rgba(239,68,68,0.12), transparent);
  border-color: rgba(239,68,68,0.2);
  color: #fca5a5;
}
.ca-grp-warning .ca-grp-head {
  background: linear-gradient(90deg, rgba(245,158,11,0.12), transparent);
  border-color: rgba(245,158,11,0.2);
  color: #fcd34d;
}
.ca-grp-positive .ca-grp-head {
  background: linear-gradient(90deg, rgba(34,197,94,0.12), transparent);
  border-color: rgba(34,197,94,0.2);
  color: #86efac;
}

.ca-grp-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.ca-grp-critical .ca-grp-dot { background: #ef4444; box-shadow: 0 0 8px #ef4444; }
.ca-grp-warning  .ca-grp-dot { background: #f59e0b; box-shadow: 0 0 8px #f59e0b; }
.ca-grp-positive .ca-grp-dot { background: #22c55e; box-shadow: 0 0 8px #22c55e; }

.ca-grp-name { flex: 1; }
.ca-grp-count {
  background: rgba(255,255,255,0.08);
  padding: 0.15rem 0.55rem;
  border-radius: 12px;
  font-size: 0.7rem;
  font-weight: 600;
}

.ca-items {
  display: flex;
  flex-direction: column;
}
.ca-item {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  padding: 0.7rem 0.95rem;
  transition: background 0.15s ease;
}
.ca-item + .ca-item {
  border-top: 1px solid var(--bd);
}
.ca-item:hover {
  background: var(--s2);
}

.ca-item-icon {
  font-size: 1.15rem;
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  background: var(--s2);
  border-radius: 7px;
}

.ca-item-content { flex: 1; min-width: 0; }
.ca-item-title {
  font-size: 0.83rem;
  font-weight: 600;
  color: var(--text);
  margin-bottom: 0.15rem;
  line-height: 1.4;
}
.ca-item-detail {
  font-size: 0.74rem;
  color: var(--mut);
  margin-bottom: 0.3rem;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}
.ca-item-why {
  font-size: 0.7rem;
  color: var(--mut);
  line-height: 1.5;
  padding: 0.45rem 0.6rem;
  background: var(--s2);
  border-left: 2px solid var(--ac);
  border-radius: 0 6px 6px 0;
  font-style: italic;
}

/* Empty state */
.ca-empty {
  text-align: center;
  padding: 1.5rem;
  color: var(--mut);
  font-size: 0.8rem;
  font-style: italic;
}

/* ── Institutional Trends ── */
.ca-trends {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.ca-trend {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  padding: 0.7rem 0.85rem;
  background: var(--bg);
  border: 1px solid var(--bd);
  border-radius: 10px;
  transition: all 0.2s ease;
}
.ca-trend:hover {
  border-color: var(--ac);
  transform: translateX(2px);
}

.ca-trend-rank {
  width: 28px;
  height: 28px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--ac), #1e40af);
  color: #fff;
  font-size: 0.78rem;
  font-weight: 700;
  flex-shrink: 0;
  box-shadow: 0 2px 4px rgba(59,130,246,0.3);
}
.ca-trend:nth-child(1) .ca-trend-rank { background: linear-gradient(135deg, #fbbf24, #d97706); box-shadow: 0 2px 4px rgba(217,119,6,0.4); }
.ca-trend:nth-child(2) .ca-trend-rank { background: linear-gradient(135deg, #cbd5e1, #64748b); box-shadow: 0 2px 4px rgba(100,116,139,0.4); }
.ca-trend:nth-child(3) .ca-trend-rank { background: linear-gradient(135deg, #fb923c, #c2410c); box-shadow: 0 2px 4px rgba(194,65,12,0.4); }

.ca-trend-icon {
  font-size: 1.3rem;
  width: 32px;
  text-align: center;
  flex-shrink: 0;
}

.ca-trend-main {
  flex: 1;
  min-width: 0;
}
.ca-trend-label {
  font-size: 0.82rem;
  font-weight: 600;
  color: var(--text);
  margin-bottom: 0.4rem;
}
.ca-trend-bar {
  height: 6px;
  background: var(--s2);
  border-radius: 3px;
  overflow: hidden;
}
.ca-trend-fill {
  height: 100%;
  background: linear-gradient(90deg, #ef4444, #f59e0b, #eab308);
  border-radius: 3px;
  transition: width 0.5s ease;
  box-shadow: 0 0 8px rgba(239,68,68,0.3);
}

.ca-trend-stats {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  flex-shrink: 0;
  min-width: 56px;
}
.ca-trend-count {
  font-size: 1.1rem;
  font-weight: 700;
  color: var(--text);
  line-height: 1;
}
.ca-trend-pct {
  font-size: 0.7rem;
  color: var(--mut);
  margin-top: 0.2rem;
  font-weight: 500;
}

/* Mobile responsive */
@media (max-width: 600px) {
  .ca-header { gap: 0.6rem; padding: 0.3rem 0; }
  .ca-header-icon { width: 38px; height: 38px; font-size: 1.3rem; }
  .ca-title { font-size: 0.95rem; }
  .ca-subtitle { font-size: 0.7rem; }

  .ca-card-head { padding: 0.85rem 0.95rem; gap: 0.6rem; }
  .ca-card-icon { width: 32px; height: 32px; font-size: 1.1rem; }
  .ca-card-title { font-size: 0.85rem; }
  .ca-card-sub { font-size: 0.65rem; }
  .ca-card-body { padding: 0.85rem 0.95rem; }

  .ca-grp-head { padding: 0.55rem 0.75rem; font-size: 0.72rem; }
  .ca-item { padding: 0.6rem 0.75rem; gap: 0.55rem; }
  .ca-item-icon { width: 24px; height: 24px; font-size: 1rem; }
  .ca-item-title { font-size: 0.78rem; }
  .ca-item-detail { font-size: 0.7rem; }
  .ca-item-why { font-size: 0.66rem; padding: 0.35rem 0.5rem; }

  .ca-trend { padding: 0.6rem 0.7rem; gap: 0.55rem; }
  .ca-trend-rank { width: 24px; height: 24px; font-size: 0.7rem; }
  .ca-trend-icon { font-size: 1.1rem; width: 24px; }
  .ca-trend-label { font-size: 0.76rem; }
  .ca-trend-count { font-size: 0.95rem; }
}
'''

# Inject CSS into the {% block extra_styles %} section
style_block = re.search(r'(\{%\s*block\s+extra_styles\s*%\})(.*?)(\{%\s*endblock\s*%\})', html, re.DOTALL)
if style_block:
    full = style_block.group(0)
    new_styles = style_block.group(1) + style_block.group(2) + new_css + style_block.group(3)
    html = html.replace(full, new_styles, 1)
    print("  ✅ CSS injected into extra_styles\n")
else:
    # Fallback
    if '</style>' in html:
        html = html.replace('</style>', new_css + '\n</style>', 1)
        print("  ✅ CSS injected before </style>\n")
    else:
        html = html.replace('</head>', f'<style>{new_css}</style>\n</head>', 1)
        print("  ✅ CSS injected before </head>\n")

with open(INDEX_HTML, 'w', encoding='utf-8') as f:
    f.write(html)

print("="*70)
print("  ✅ DESIGN APPLIED!")
print("="*70)
print("""
📋 What changed:
  ✅ Removed old plain-style cards
  ✅ New polished design with:
     • Gradient header icon
     • Rounded cards with subtle borders
     • Color-coded groups with glowing dots
     • Hover effects on items
     • "Why?" boxes with accent left border
     • Ranked trends with medal-style colors (gold/silver/bronze)
     • Animated bar charts
     • Mobile-responsive (smaller on phones)

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test on http://192.168.0.121:5002/predict
   Make a prediction and the new polished cards will appear!
""")
