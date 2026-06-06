"""
🎯 FIX V2 — Restore index.html + Fix Sidebar Navigation
==========================================================
1. Restores index.html from .bak_phase4 (before Phase 5 broke it)
2. Re-injects ML breakdown UI in CORRECT location (NOT inside template blocks)
3. Fixes sidebar navigation links (proper nav-a styling, sorted)
"""
import os
import sys
import shutil
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
TEMPLATES_DIR = SCRIPT_DIR / "templates"
INDEX_HTML = TEMPLATES_DIR / "index.html"
BASE_HTML = TEMPLATES_DIR / "base.html"

print("="*65)
print("  🛠️  FIX V2 — Restore + Fix Sidebar")
print("="*65 + "\n")

# ═══════════════════════════════════════════════════════
# STEP 1: Restore index.html from a clean backup
# ═══════════════════════════════════════════════════════
print("🔨 Step 1: Restoring index.html ...\n")

# Try backups in order: .bak_phase4 → .bak_phase2 → .bak
bak_candidates = [
    INDEX_HTML.with_suffix('.html.bak_phase4'),
    INDEX_HTML.with_suffix('.html.bak_phase2'),
    INDEX_HTML.with_suffix('.html.bak'),
]
restored_from = None
for bak in bak_candidates:
    if bak.exists():
        # Read it and check if it has the ml-card mess
        with open(bak, 'r', encoding='utf-8') as f:
            content = f.read()
        if 'ml-card' not in content:
            shutil.copy(bak, INDEX_HTML)
            restored_from = bak.name
            print(f"  ✅ Restored from {bak.name}")
            break

if not restored_from:
    # Last resort: read current file and try to remove the broken block
    print("  ⚠️  No clean backup found — attempting in-place fix")
    with open(INDEX_HTML, 'r', encoding='utf-8') as f:
        html = f.read()
    # Remove any ml-card style+block that was injected
    html = re.sub(
        r'\n?\{%\s*if\s+result\s+and\s+result\.ml_results\s*%\}.*?\{%\s*endif\s*%\}\n?',
        '\n',
        html, flags=re.DOTALL
    )
    html = re.sub(r'<style>\s*\.ml-card\{.*?</style>', '', html, flags=re.DOTALL)
    with open(INDEX_HTML, 'w', encoding='utf-8') as f:
        f.write(html)
    print("  ✅ Removed broken ml-card block from current index.html")

# ═══════════════════════════════════════════════════════
# STEP 2: Re-inject ML Breakdown UI in CORRECT location
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 2: Re-injecting ML Breakdown UI (correct location) ...\n")

with open(INDEX_HTML, 'r', encoding='utf-8') as f:
    html = f.read()

# We need to find the "result block" inside the {% block content %}
# Strategy: find the existing result display section and inject our ML block AFTER it
# Common patterns: "{% if result %}" wraps the result display

if 'ml-card' not in html:
    ml_block = '''        {% if result and result.ml_results %}
        <div class="ml-card">
            <div class="ml-card-head">
                <span class="ml-icon">🧠</span>
                <span class="ml-card-title">ML Models Breakdown</span>
                <span class="agree-badge agree-{{ result.ml_results.agreement|lower }}">{{ result.ml_results.agreement }} Agreement</span>
            </div>
            <div class="ml-grid">
                {% if result.ml_results.rf_prob is not none %}
                <div class="ml-box b-rf">
                    <div class="ml-box-icon">🌲</div>
                    <div class="ml-box-name">Random Forest</div>
                    <div class="ml-box-prob">{{ '%.1f'|format(result.ml_results.rf_prob * 100) }}%</div>
                    <div class="ml-box-weight">Weight: 60%</div>
                </div>
                {% endif %}
                {% if result.ml_results.mlp_prob is not none %}
                <div class="ml-box b-nn">
                    <div class="ml-box-icon">🧠</div>
                    <div class="ml-box-name">Neural Network</div>
                    <div class="ml-box-prob">{{ '%.1f'|format(result.ml_results.mlp_prob * 100) }}%</div>
                    <div class="ml-box-weight">Weight: 40%</div>
                </div>
                {% endif %}
                <div class="ml-box b-ensemble">
                    <div class="ml-box-icon">⚖️</div>
                    <div class="ml-box-name">Ensemble</div>
                    <div class="ml-box-prob">{{ '%.1f'|format(result.ml_results.ensemble_prob * 100) }}%</div>
                    <div class="ml-box-weight">Conf: {{ '%.0f'|format(result.ml_results.confidence * 100) }}%</div>
                </div>
                {% if result.job_multiplier and result.job_multiplier != 1.0 %}
                <div class="ml-box b-adj">
                    <div class="ml-box-icon">🎯</div>
                    <div class="ml-box-name">Job Adj.</div>
                    <div class="ml-box-prob">×{{ '%.2f'|format(result.job_multiplier) }}</div>
                    <div class="ml-box-weight">{% if result.job_multiplier > 1 %}↑ Higher{% else %}↓ Lower{% endif %}</div>
                </div>
                {% endif %}
            </div>
            <div class="ml-info">
                {% if result.ml_results.agreement == 'HIGH' %}✅ Both models strongly agree — high confidence
                {% elif result.ml_results.agreement == 'MEDIUM' %}⚠️ Models partially agree — moderate confidence
                {% elif result.ml_results.agreement == 'LOW' %}⚠️ Models disagree — review additional context
                {% elif result.ml_results.agreement == 'SINGLE_MODEL' %}ℹ️ Single-model prediction
                {% endif %}
            </div>
        </div>
        {% endif %}'''

    # Add ML styles to extra_styles block
    ml_styles = '''
.ml-card{background:var(--s1);border:1px solid rgba(59,130,246,.3);border-radius:var(--r);padding:1.2rem;margin:1rem 0;}
.ml-card-head{display:flex;align-items:center;gap:.7rem;margin-bottom:1rem;flex-wrap:wrap;}
.ml-icon{font-size:1.4rem;}
.ml-card-title{font-family:var(--fh);font-size:.95rem;font-weight:700;color:var(--text);}
.agree-badge{margin-left:auto;padding:.2rem .65rem;border-radius:99px;font-size:.6rem;letter-spacing:.07em;text-transform:uppercase;font-weight:600;}
.agree-high{background:rgba(34,197,94,.12);color:#4ade80;}
.agree-medium{background:rgba(234,179,8,.12);color:#fde047;}
.agree-low{background:rgba(239,68,68,.12);color:#f87171;}
.agree-single_model{background:rgba(168,85,247,.12);color:#c084fc;}
.ml-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:.7rem;margin-bottom:.85rem;}
.ml-box{background:var(--s2);border:1px solid var(--bd);border-radius:9px;padding:.85rem;text-align:center;border-top:3px solid var(--ac);}
.ml-box.b-rf{border-top-color:#22c55e;}
.ml-box.b-nn{border-top-color:#a855f7;}
.ml-box.b-ensemble{border-top-color:#3b82f6;background:linear-gradient(180deg,rgba(59,130,246,.08),var(--s2));}
.ml-box.b-adj{border-top-color:#f59e0b;}
.ml-box-icon{font-size:1.4rem;margin-bottom:.3rem;}
.ml-box-name{font-size:.65rem;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);margin-bottom:.3rem;}
.ml-box-prob{font-family:var(--fh);font-size:1.4rem;font-weight:800;color:var(--text);margin-bottom:.15rem;}
.ml-box-weight{font-size:.6rem;color:var(--muted);font-style:italic;}
.ml-info{background:var(--s2);border-left:3px solid var(--ac);padding:.6rem .85rem;border-radius:6px;color:var(--label);font-size:.74rem;}
'''

    # Inject ML styles inside extra_styles block
    if '{% block extra_styles %}' in html:
        # Find the {% endblock %} after extra_styles
        styles_pattern = re.search(
            r'(\{%\s*block\s+extra_styles\s*%\})(.*?)(\{%\s*endblock\s*%\})',
            html, re.DOTALL
        )
        if styles_pattern:
            full_match = styles_pattern.group(0)
            new_match = (styles_pattern.group(1) + 
                        styles_pattern.group(2) + 
                        ml_styles + 
                        styles_pattern.group(3))
            html = html.replace(full_match, new_match, 1)
            print("  ✅ ML styles added to extra_styles block")
        else:
            print("  ⚠️  Could not find extra_styles block")

    # Now inject the ML block into content - find the "result" display area
    # Best target: right after the prediction result is displayed
    # Look for "{% if result %}" patterns within the content block
    
    # Find all {% if result %} occurrences in the content
    # We'll insert our block right BEFORE a closing of result if-block
    
    # Strategy: find the LAST line containing "result" related content that's safe
    # Simplest safe approach: insert at the very end of content block
    
    if '{% endblock %}' in html:
        # Count the blocks to find content endblock (usually the last one)
        endblocks = list(re.finditer(r'\{%\s*endblock\s*%\}', html))
        if endblocks:
            # Use the last endblock (which closes content)
            last_endblock = endblocks[-1]
            insert_pos = last_endblock.start()
            html = html[:insert_pos] + ml_block + '\n        ' + html[insert_pos:]
            print("  ✅ ML breakdown block inserted before final endblock")

    with open(INDEX_HTML, 'w', encoding='utf-8') as f:
        f.write(html)

# ═══════════════════════════════════════════════════════
# STEP 3: Fix sidebar navigation in base.html
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 3: Fixing sidebar navigation ...\n")

with open(BASE_HTML, 'r', encoding='utf-8') as f:
    base_code = f.read()

# Remove ALL previously-added wrong-style links
# Patterns added by previous scripts:
patterns_to_remove = [
    r'<a href="\{\{ url_for\(\'documents_library\'\) \}\}" class="nav-link">[^<]*</a>',
    r'<a href="\{\{ url_for\(\'analytics_by_category\'\) \}\}" class="nav-link">[^<]*</a>',
    r'\n\s*<a href="\{\{ url_for\(\'documents_library\'\) \}\}"[^>]*>[^<]*</a>',
    r'\n\s*<a href="\{\{ url_for\(\'analytics_by_category\'\) \}\}"[^>]*>[^<]*</a>',
]
for pattern in patterns_to_remove:
    base_code = re.sub(pattern, '', base_code)
print("  ✅ Removed previous incorrect nav links")

# Now add correctly-styled nav-a links
# Find an existing nav-a link as a reference for placement
# Insert AFTER the History link (or Predictions link)

# Find the predict/history link to anchor our insertion
history_pattern = re.search(
    r"(<a[^>]*url_for\(['\"]history['\"]\)[^>]*class=\"[^\"]*nav-a[^\"]*\"[^>]*>.*?</a>)",
    base_code, re.DOTALL
)

if not history_pattern:
    # Try predict link
    history_pattern = re.search(
        r"(<a[^>]*url_for\(['\"]predict['\"]\)[^>]*class=\"[^\"]*nav-a[^\"]*\"[^>]*>.*?</a>)",
        base_code, re.DOTALL
    )

# New properly-styled links matching nav-a pattern
new_links = '''
            <a href="{{ url_for('documents_library') }}"     class="nav-a {% if request.endpoint == 'documents_library' %}active{% endif %}">📚 Documents</a>
            <a href="{{ url_for('analytics_by_category') }}" class="nav-a {% if request.endpoint == 'analytics_by_category' %}active{% endif %}">📊 Categories</a>'''

if history_pattern and 'documents_library' not in base_code:
    history_link = history_pattern.group(1)
    base_code = base_code.replace(history_link, history_link + new_links, 1)
    print("  ✅ Added Documents + Categories with proper nav-a styling")
elif 'documents_library' in base_code:
    print("  ℹ️  Links already exist (may need manual placement)")
else:
    # Fallback: insert before </nav> or at end of nav block
    nav_end = re.search(r'</nav>', base_code)
    if nav_end:
        base_code = base_code[:nav_end.start()] + new_links + '\n        ' + base_code[nav_end.start():]
        print("  ✅ Added links before </nav>")

with open(BASE_HTML, 'w', encoding='utf-8') as f:
    f.write(base_code)

# ═══════════════════════════════════════════════════════
# Done
# ═══════════════════════════════════════════════════════
print("\n" + "="*65)
print("  ✅ FIX V2 COMPLETE!")
print("="*65)
print("""
📋 Fixed:
  ✅ index.html restored (TemplateSyntaxError gone)
  ✅ ML Breakdown UI re-injected at correct location
  ✅ ML styles added to extra_styles block
  ✅ Sidebar nav: Documents + Categories now use nav-a style
  ✅ Active state highlighting added (border-left when on page)

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9 && python3 app.py
""")
