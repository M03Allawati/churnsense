"""
🎯 FIX — Resolve nested {% if churn_causes %} placement
=================================================================
The cards block was injected INSIDE the {% else %} branch of {% if result %},
which is wrong. It should be inside the {% if result %} branch ONLY,
right after the existing prediction display.

This script:
1. Reads index.html
2. Finds the {% if churn_causes %} and removes it
3. Re-injects it in the correct place (inside {% if result %} branch)

Run from CHURN copy 3/web folder:
    python3 FIX_NESTED.py
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
TEMPLATES_DIR = SCRIPT_DIR / "templates"
INDEX_HTML = TEMPLATES_DIR / "index.html"

print("="*70)
print("  🎯 FIX — Resolve nested placement")
print("="*70 + "\n")

shutil.copy(INDEX_HTML, INDEX_HTML.with_suffix('.html.bak_nested'))
print("💾 Backup: index.html.bak_nested\n")

with open(INDEX_HTML, 'r', encoding='utf-8') as f:
    html = f.read()

# ═══════════════════════════════════════════════════════════════
# STEP 1: Remove the existing {% if churn_causes %} block (cleanly)
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Removing existing churn_causes block ...\n")

# Find {% if churn_causes %}
start_pattern = re.compile(r'\{%\s*if\s+churn_causes\s*%\}')
m = start_pattern.search(html)

if not m:
    print("  ❌ No {% if churn_causes %} found")
    sys.exit(1)

# Find matching {% endif %}
pos = m.end()
depth = 1
end_pos = None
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
            end_pos = pos + endif_m.end()
            break
        pos += endif_m.end()

if end_pos is None:
    print("  ❌ Could not find matching {% endif %}")
    sys.exit(1)

# Cut out the block (and optionally surrounding whitespace)
block_start = m.start()
# Include leading newline/whitespace
while block_start > 0 and html[block_start-1] in ' \t':
    block_start -= 1
# Include preceding newline
if block_start > 0 and html[block_start-1] == '\n':
    block_start -= 1

# Capture the block content
extracted_block = html[m.start():end_pos]
html = html[:block_start] + html[end_pos:]
print(f"  ✅ Extracted churn_causes block ({len(extracted_block)} chars)")

# ═══════════════════════════════════════════════════════════════
# STEP 2: Find the right place to inject
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Finding correct injection point ...\n")

# We want to inject INSIDE {% if result %} ... {% else %} branch
# i.e., right BEFORE the {% else %} that pairs with {% if result %}

# Find {% if result %}
result_if = re.search(r'\{%\s*if\s+result\s*%\}', html)
if not result_if:
    print("  ❌ Could not find {% if result %}")
    sys.exit(1)

# Find its matching {% else %} or {% endif %} (whichever comes first at depth 1)
pos = result_if.end()
depth = 1
inject_pos = None

while pos < len(html) and depth > 0:
    # Look for next {% if %}, {% for %}, {% else %}, {% elif %}, {% endif %}, {% endfor %}
    if_m = re.search(r'\{%\s*(if|for)\b', html[pos:])
    endif_m = re.search(r'\{%\s*end(if|for)\s*%\}', html[pos:])
    else_m = re.search(r'\{%\s*else\s*%\}', html[pos:])

    candidates = []
    if if_m: candidates.append((pos + if_m.start(), 'if', if_m))
    if endif_m: candidates.append((pos + endif_m.start(), 'endif', endif_m))
    if else_m: candidates.append((pos + else_m.start(), 'else', else_m))

    if not candidates:
        break

    candidates.sort(key=lambda x: x[0])
    earliest_pos, kind, match_obj = candidates[0]

    if kind == 'if':
        depth += 1
        pos = earliest_pos + match_obj.end() - if_m.start()
    elif kind == 'endif':
        depth -= 1
        if depth == 0:
            # No {% else %} found at depth 1; inject before this {% endif %}
            inject_pos = earliest_pos
            break
        pos = earliest_pos + match_obj.end() - endif_m.start()
    elif kind == 'else':
        if depth == 1:
            # Inject right before this {% else %}
            inject_pos = earliest_pos
            break
        pos = earliest_pos + match_obj.end() - else_m.start()

if inject_pos is None:
    print("  ❌ Could not find injection point")
    sys.exit(1)

# Inject the block
html = html[:inject_pos] + '\n  ' + extracted_block.strip() + '\n  ' + html[inject_pos:]
print("  ✅ Re-injected inside {% if result %} branch (before {% else %})")

# ═══════════════════════════════════════════════════════════════
# STEP 3: Final balance check
# ═══════════════════════════════════════════════════════════════
final_if = html.count('{% if ')
final_endif = html.count('{% endif %}')
print(f"\n  Final balance: {final_if} {{% if %}} vs {final_endif} {{% endif %}}")

if final_if == final_endif:
    print("  ✅ Template is balanced!")
else:
    print(f"  ⚠️  Imbalance: {abs(final_if - final_endif)}")

with open(INDEX_HTML, 'w', encoding='utf-8') as f:
    f.write(html)

print("\n" + "="*70)
print("  ✅ FIX APPLIED!")
print("="*70)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Open http://192.168.0.121:5002/predict
   2. Fill the form
   3. Click 'Analyse Churn Risk'
   4. The polished cards should now display correctly!
""")
