"""
🚑 RESTORE & REDESIGN — Fix orphan {% endif %} and apply polished design
=========================================================================
The previous redesign script broke the template (orphan endif).
This script:
1. Restores from the safest backup
2. Cleanly removes ALL old causes blocks (matching pairs)
3. Re-injects the polished cards
4. Re-injects the polished CSS

Run from CHURN copy 3/web folder:
    python3 RESTORE_AND_REDESIGN.py
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
TEMPLATES_DIR = SCRIPT_DIR / "templates"
INDEX_HTML = TEMPLATES_DIR / "index.html"

print("="*70)
print("  🚑 RESTORE & REDESIGN")
print("="*70 + "\n")

# ═══════════════════════════════════════════════════════════════
# STEP 1: Find the best backup to restore from
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Finding best backup ...\n")

backups = sorted(TEMPLATES_DIR.glob('index.html.bak*'))
print(f"  Found {len(backups)} backup(s):")
for b in backups:
    size = b.stat().st_size
    # Try parsing each backup to find one without syntax errors
    with open(b, 'r', encoding='utf-8') as f:
        content = f.read()
    if_count = content.count('{% if ')
    endif_count = content.count('{% endif %}')
    print(f"    • {b.name} — {size:,} bytes — if/endif: {if_count}/{endif_count}")

# Use the bak_redesign (most recent before the redesign) since redesign broke it
# Actually we want the one BEFORE redesign — that should be bak_force or bak_causes
# Let's pick by name priority
priority_order = ['bak_force', 'bak_causes', 'bak_inject_call', 'bak_orphan',
                  'bak_validation', 'bak_specific_role', 'bak_v2', 'bak_mobile_v2']

chosen = None
for prefix in priority_order:
    for b in backups:
        if prefix in b.name:
            with open(b, 'r', encoding='utf-8') as f:
                content = f.read()
            if_count = content.count('{% if ')
            endif_count = content.count('{% endif %}')
            if if_count == endif_count:
                chosen = b
                print(f"\n  ✅ Selected: {b.name} (balanced if/endif)")
                break
    if chosen:
        break

if not chosen:
    # fallback: just use bak_redesign and hope to fix
    print("\n  ⚠️  No balanced backup found, using current and trying to repair")
    chosen = INDEX_HTML

shutil.copy(chosen, INDEX_HTML)
print(f"  📄 Restored from: {chosen.name}\n")

# ═══════════════════════════════════════════════════════════════
# STEP 2: Verify if/endif balance
# ═══════════════════════════════════════════════════════════════
with open(INDEX_HTML, 'r', encoding='utf-8') as f:
    html = f.read()

if_count = html.count('{% if ')
endif_count = html.count('{% endif %}')
print(f"🔍 Template balance check: {if_count} {{% if %}} vs {endif_count} {{% endif %}}")

if if_count != endif_count:
    print(f"  ⚠️  IMBALANCE detected! Difference: {abs(if_count - endif_count)}")
    if endif_count > if_count:
        # Try to remove orphan endifs near the end
        excess = endif_count - if_count
        print(f"  🔨 Attempting to remove {excess} orphan {{% endif %}}")
        # Find {% endif %} entries and remove from the END
        endif_positions = [m.start() for m in re.finditer(r'\{%\s*endif\s*%\}', html)]
        for _ in range(excess):
            if endif_positions:
                pos = endif_positions[-1]
                # Find end of the {% endif %} tag
                end_match = re.search(r'\{%\s*endif\s*%\}', html[pos:])
                if end_match:
                    full_end = pos + end_match.end()
                    # Also remove the whitespace/newline before
                    line_start = html.rfind('\n', 0, pos) + 1
                    if html[line_start:pos].strip() == '':
                        # Whole line is just {% endif %}, safe to remove the line
                        html = html[:line_start] + html[full_end:]
                    else:
                        html = html[:pos] + html[full_end:]
                    endif_positions = endif_positions[:-1]
                    print(f"    Removed orphan endif")
        # Recount
        if_count = html.count('{% if ')
        endif_count = html.count('{% endif %}')
        print(f"  After fix: {if_count} {{% if %}} vs {endif_count} {{% endif %}}")
else:
    print("  ✅ Template is balanced\n")

# ═══════════════════════════════════════════════════════════════
# STEP 3: Remove ALL old churn_causes blocks (clean slate)
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Removing all old causes blocks ...\n")

# Match the WHOLE block from {% if churn_causes %} to its closing {% endif %}
# We need careful matching of nested ifs

def remove_balanced_block(text, start_pattern):
    """Remove from start_pattern to its matching {% endif %}, properly nested."""
    pattern = re.compile(start_pattern)
    while True:
        m = pattern.search(text)
        if not m:
            break
        # Find matching endif
        pos = m.end()
        depth = 1
        while pos < len(text) and depth > 0:
            if_m = re.search(r'\{%\s*(if|for)\b', text[pos:])
            endif_m = re.search(r'\{%\s*end(if|for)\s*%\}', text[pos:])
            if not endif_m:
                break
            if if_m and (pos + if_m.start()) < (pos + endif_m.start()):
                depth += 1
                pos += if_m.end()
            else:
                depth -= 1
                if depth == 0:
                    full_end = pos + endif_m.end()
                    # Include preceding {# comment #} if any
                    block_start = m.start()
                    comment_match = re.search(r'\{#[^#]*#\}\s*$', text[:block_start])
                    if comment_match:
                        block_start = comment_match.start()
                    text = text[:block_start] + text[full_end:]
                    break
                pos += endif_m.end()
        else:
            break
    return text

# Remove all churn_causes blocks
html = remove_balanced_block(html, r'\{%\s*if\s+churn_causes\s*%\}')

# Remove any leftover comment markers
html = re.sub(r'\{#\s*═+\s*CHURN CAUSE ANALYSIS[^#]*#\}\s*', '', html)

# Re-verify balance
if_count = html.count('{% if ')
endif_count = html.count('{% endif %}')
print(f"  After cleanup: {if_count} {{% if %}} vs {endif_count} {{% endif %}}")

# ═══════════════════════════════════════════════════════════════
# STEP 4: Remove old CSS
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 3: Removing old CSS ...\n")

# Remove CSS from .ca-section onwards (the polished CSS)
old_css_patterns = [
    r'/\*\s*═+\s*\n\s*CHURN CAUSE ANALYSIS.*?(?=/\* ═+|@keyframes|\Z)',
    r'\.causes-section\s*\{[^}]*\}.*?(?=\.[a-zA-Z]|@media|\Z)',
    r'\.ca-section\s*\{[^}]*\}.*?(?=@media \(max-width: 600px\) \{[^}]*\.ca-)',
]

# Best approach: remove everything from /* CHURN CAUSE ANALYSIS */ to the next major /* */ marker
# Match comprehensive: /* CHURN CAUSES section */ + all its rules
css_block_pattern = re.compile(
    r'/\*\s*═+[^*]*CHURN[^*]*═+\s*\*/.*?(?=/\*\s*═|</style>)',
    re.DOTALL
)
matches = css_block_pattern.findall(html)
for m in matches:
    html = html.replace(m, '', 1)
    print(f"  ✅ Removed old CSS block (length: {len(m)} chars)")

# Also remove any straggling .ca-* or .causes-* rules
straggler_pattern = re.compile(
    r'(\.ca-[\w-]+|\.causes-[\w-]+|\.cause-[\w-]+|\.trend-[\w-]+)\s*\{[^}]*\}',
    re.DOTALL
)
matches = straggler_pattern.findall(html)
print(f"  Found {len(matches)} straggler CSS rules")
html = straggler_pattern.sub('', html)

# ═══════════════════════════════════════════════════════════════
# STEP 5: Inject new clean polished CSS
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 4: Injecting polished CSS ...\n")

new_css = '''

/* ═══════════ CHURN CAUSE ANALYSIS — Polished ═══════════ */
.ca-section { margin-top: 1.5rem; display: flex; flex-direction: column; gap: 1rem; }
.ca-header {
  display: flex; align-items: center; gap: 0.85rem;
  padding: 0.4rem 0.2rem; margin-bottom: 0.2rem;
}
.ca-header-icon {
  font-size: 1.6rem; width: 44px; height: 44px;
  display: flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, var(--ac, #3b82f6), #1e40af);
  border-radius: 12px; box-shadow: 0 2px 8px rgba(59,130,246,0.25);
  flex-shrink: 0;
}
.ca-title {
  font-size: 1.05rem; font-weight: 700; color: var(--text);
  margin: 0 0 0.2rem 0; letter-spacing: -0.01em;
}
.ca-subtitle { font-size: 0.75rem; color: var(--mut); margin: 0; line-height: 1.4; }
.ca-card {
  background: var(--s1); border: 1px solid var(--bd); border-radius: 14px;
  overflow: hidden; transition: border-color 0.2s ease;
}
.ca-card:hover { border-color: var(--bd2); }
.ca-card-head {
  display: flex; align-items: center; gap: 0.75rem;
  padding: 1rem 1.1rem; background: var(--s2); border-bottom: 1px solid var(--bd);
}
.ca-card-icon {
  font-size: 1.3rem; width: 38px; height: 38px;
  display: flex; align-items: center; justify-content: center;
  background: var(--bg); border: 1px solid var(--bd2);
  border-radius: 10px; flex-shrink: 0;
}
.ca-card-title { font-size: 0.92rem; font-weight: 700; color: var(--text); letter-spacing: -0.01em; }
.ca-card-sub { font-size: 0.7rem; color: var(--mut); margin-top: 0.15rem; }
.ca-card-body { padding: 1rem 1.1rem; }
.ca-group {
  margin-bottom: 0.85rem; border-radius: 10px; overflow: hidden;
  background: var(--bg); border: 1px solid;
}
.ca-group:last-child { margin-bottom: 0; }
.ca-grp-critical { border-color: rgba(239,68,68,0.3); }
.ca-grp-warning  { border-color: rgba(245,158,11,0.3); }
.ca-grp-positive { border-color: rgba(34,197,94,0.3); }
.ca-grp-head {
  display: flex; align-items: center; gap: 0.6rem;
  padding: 0.65rem 0.9rem; font-size: 0.78rem; font-weight: 700;
  letter-spacing: 0.01em; border-bottom: 1px solid;
}
.ca-grp-critical .ca-grp-head {
  background: linear-gradient(90deg, rgba(239,68,68,0.12), transparent);
  border-color: rgba(239,68,68,0.2); color: #fca5a5;
}
.ca-grp-warning .ca-grp-head {
  background: linear-gradient(90deg, rgba(245,158,11,0.12), transparent);
  border-color: rgba(245,158,11,0.2); color: #fcd34d;
}
.ca-grp-positive .ca-grp-head {
  background: linear-gradient(90deg, rgba(34,197,94,0.12), transparent);
  border-color: rgba(34,197,94,0.2); color: #86efac;
}
.ca-grp-dot {
  width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0;
}
.ca-grp-critical .ca-grp-dot { background: #ef4444; box-shadow: 0 0 8px #ef4444; }
.ca-grp-warning  .ca-grp-dot { background: #f59e0b; box-shadow: 0 0 8px #f59e0b; }
.ca-grp-positive .ca-grp-dot { background: #22c55e; box-shadow: 0 0 8px #22c55e; }
.ca-grp-name { flex: 1; }
.ca-grp-count {
  background: rgba(255,255,255,0.08); padding: 0.15rem 0.55rem;
  border-radius: 12px; font-size: 0.7rem; font-weight: 600;
}
.ca-items { display: flex; flex-direction: column; }
.ca-item {
  display: flex; align-items: flex-start; gap: 0.75rem;
  padding: 0.7rem 0.95rem; transition: background 0.15s ease;
}
.ca-item + .ca-item { border-top: 1px solid var(--bd); }
.ca-item:hover { background: var(--s2); }
.ca-item-icon {
  font-size: 1.15rem; width: 28px; height: 28px;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0; background: var(--s2); border-radius: 7px;
}
.ca-item-content { flex: 1; min-width: 0; }
.ca-item-title { font-size: 0.83rem; font-weight: 600; color: var(--text); margin-bottom: 0.15rem; line-height: 1.4; }
.ca-item-detail { font-size: 0.74rem; color: var(--mut); margin-bottom: 0.3rem; }
.ca-item-why {
  font-size: 0.7rem; color: var(--mut); line-height: 1.5;
  padding: 0.45rem 0.6rem; background: var(--s2);
  border-left: 2px solid var(--ac); border-radius: 0 6px 6px 0; font-style: italic;
}
.ca-empty { text-align: center; padding: 1.5rem; color: var(--mut); font-size: 0.8rem; font-style: italic; }
.ca-trends { display: flex; flex-direction: column; gap: 0.4rem; }
.ca-trend {
  display: flex; align-items: center; gap: 0.7rem;
  padding: 0.7rem 0.85rem; background: var(--bg);
  border: 1px solid var(--bd); border-radius: 10px;
  transition: all 0.2s ease;
}
.ca-trend:hover { border-color: var(--ac); transform: translateX(2px); }
.ca-trend-rank {
  width: 28px; height: 28px;
  display: inline-flex; align-items: center; justify-content: center;
  border-radius: 50%; background: linear-gradient(135deg, var(--ac), #1e40af);
  color: #fff; font-size: 0.78rem; font-weight: 700; flex-shrink: 0;
  box-shadow: 0 2px 4px rgba(59,130,246,0.3);
}
.ca-trend:nth-child(1) .ca-trend-rank { background: linear-gradient(135deg, #fbbf24, #d97706); }
.ca-trend:nth-child(2) .ca-trend-rank { background: linear-gradient(135deg, #cbd5e1, #64748b); }
.ca-trend:nth-child(3) .ca-trend-rank { background: linear-gradient(135deg, #fb923c, #c2410c); }
.ca-trend-icon { font-size: 1.3rem; width: 32px; text-align: center; flex-shrink: 0; }
.ca-trend-main { flex: 1; min-width: 0; }
.ca-trend-label { font-size: 0.82rem; font-weight: 600; color: var(--text); margin-bottom: 0.4rem; }
.ca-trend-bar { height: 6px; background: var(--s2); border-radius: 3px; overflow: hidden; }
.ca-trend-fill {
  height: 100%; background: linear-gradient(90deg, #ef4444, #f59e0b, #eab308);
  border-radius: 3px; transition: width 0.5s ease;
}
.ca-trend-stats {
  display: flex; flex-direction: column; align-items: flex-end;
  flex-shrink: 0; min-width: 56px;
}
.ca-trend-count { font-size: 1.1rem; font-weight: 700; color: var(--text); line-height: 1; }
.ca-trend-pct { font-size: 0.7rem; color: var(--mut); margin-top: 0.2rem; font-weight: 500; }

@media (max-width: 600px) {
  .ca-header { gap: 0.6rem; }
  .ca-header-icon { width: 38px; height: 38px; font-size: 1.3rem; }
  .ca-title { font-size: 0.95rem; }
  .ca-card-head { padding: 0.85rem 0.95rem; }
  .ca-card-body { padding: 0.85rem; }
  .ca-item { padding: 0.6rem 0.7rem; }
  .ca-trend { padding: 0.6rem 0.65rem; }
  .ca-trend-count { font-size: 0.95rem; }
}
'''

# Inject into extra_styles block
style_block = re.search(r'(\{%\s*block\s+extra_styles\s*%\})(.*?)(\{%\s*endblock\s*%\})', html, re.DOTALL)
if style_block:
    full = style_block.group(0)
    new_styles = style_block.group(1) + style_block.group(2) + new_css + style_block.group(3)
    html = html.replace(full, new_styles, 1)
    print("  ✅ CSS injected into extra_styles")
elif '</style>' in html:
    html = html.replace('</style>', new_css + '\n</style>', 1)
    print("  ✅ CSS injected before </style>")

# ═══════════════════════════════════════════════════════════════
# STEP 6: Inject the polished cards block
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 5: Injecting polished cards ...\n")

new_cards = '''
  {% if churn_causes %}
  <section class="ca-section">
    <div class="ca-header">
      <div class="ca-header-icon">🔍</div>
      <div class="ca-header-text">
        <h3 class="ca-title">Why This Prediction?</h3>
        <p class="ca-subtitle">Detailed analysis of the factors driving this risk score</p>
      </div>
    </div>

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
      </div>
    </div>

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

# Find {% if result %} block and inject before its matching {% endif %}
result_if = re.search(r'\{%\s*if\s+result\s*%\}', html)
if result_if:
    pos = result_if.end()
    depth = 1
    while pos < len(html) and depth > 0:
        if_m = re.search(r'\{%\s*(if|for)\b', html[pos:])
        endif_m = re.search(r'\{%\s*end(if|for)\s*%\}', html[pos:])
        if not endif_m:
            break
        if if_m and (pos + if_m.start()) < (pos + endif_m.start()):
            depth += 1
            pos += if_m.end()
        else:
            depth -= 1
            if depth == 0:
                # Insert before {% endif %} of result block
                endif_pos = pos + endif_m.start()
                html = html[:endif_pos] + new_cards + html[endif_pos:]
                print("  ✅ Cards injected inside {% if result %} block")
                break
            pos += endif_m.end()

# Final balance check
final_if = html.count('{% if ')
final_endif = html.count('{% endif %}')
print(f"\n  Final balance: {final_if} {{% if %}} vs {final_endif} {{% endif %}}")
if final_if == final_endif:
    print("  ✅ Template is balanced!")
else:
    print(f"  ⚠️  Still imbalanced by {abs(final_if - final_endif)}")

with open(INDEX_HTML, 'w', encoding='utf-8') as f:
    f.write(html)

print("\n" + "="*70)
print("  ✅ RESTORE & REDESIGN COMPLETE!")
print("="*70)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test http://192.168.0.121:5002/predict
   The polished cards should now appear after submitting a prediction.
""")
