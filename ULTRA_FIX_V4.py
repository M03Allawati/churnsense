"""
═══════════════════════════════════════════════════════════════
ULTRA FIX v4 — Python EOF style, inspect REAL duplicates
═══════════════════════════════════════════════════════════════
The previous fix found unique endpoints but duplicates appear
because:
  - my_assessment   AND  my_assessments  (different routes, same label)
  - my_profile      AND  profile         (different routes, same label)

We need to inspect the LABELS shown, not just endpoints.
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🔬 ULTRA FIX v4 — Real duplicate inspection")
print("="*70)

shutil.copy('templates/base.html', f'templates/base.html.bak_v4_{TS}')

with open('templates/base.html') as f:
    code = f.read()

# ═══════════════════════════════════════════════════
# STEP 1: Find ALL sidebar links with their VISIBLE labels
# ═══════════════════════════════════════════════════
print("\n[1/3] Extracting all sidebar links with their labels ...")

# Match: <a ... url_for('X') ... >SOMETHING WITH LABEL</a>
link_pattern = re.compile(
    r"<a[^>]*?href=[\"']?\{\{\s*url_for\(['\"](\w+)['\"]\)\s*\}\}[\"']?[^>]*?>(.*?)</a>",
    re.DOTALL
)

links = []
for m in link_pattern.finditer(code):
    endpoint = m.group(1)
    inner = m.group(2)
    # Extract visible text - strip HTML tags, emojis, whitespace
    label = re.sub(r"<[^>]+>", " ", inner)  # strip tags
    label = re.sub(r"\s+", " ", label).strip()
    # Strip leading emojis
    label_clean = re.sub(r"^[^\w]+", "", label).strip()
    links.append({
        'endpoint': endpoint,
        'label': label,
        'label_clean': label_clean.lower(),
        'pos': m.start(),
        'end': m.end(),
        'full': m.group(0)
    })

print(f"   Found {len(links)} sidebar links")

# Find duplicates by LABEL (not endpoint)
from collections import Counter
label_counts = Counter(l['label_clean'] for l in links if l['label_clean'])

print(f"\n   📋 Labels by occurrence:")
for label, count in sorted(label_counts.items(), key=lambda x: -x[1]):
    if count > 1:
        marker = "  ⚠️ DUPLICATE"
        endpoints_for_label = [l['endpoint'] for l in links if l['label_clean'] == label]
        print(f"      '{label}': {count}x → endpoints: {endpoints_for_label} {marker}")

# ═══════════════════════════════════════════════════
# STEP 2: Find workflow block bounds
# ═══════════════════════════════════════════════════
print("\n[2/3] Locating workflow block ...")
ws = code.find('{# ═══ WORKFLOW SIDEBAR LINKS')
we_marker = '{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #}'
we = code.find(we_marker)
if we > 0:
    we += len(we_marker)
print(f"   Workflow block: {ws} → {we}")

# ═══════════════════════════════════════════════════
# STEP 3: Remove duplicates by label
# ═══════════════════════════════════════════════════
print("\n[3/3] Removing duplicate labels ...")

# Group links by label
from collections import defaultdict
by_label = defaultdict(list)
for l in links:
    if l['label_clean']:
        by_label[l['label_clean']].append(l)

# For each duplicated label, keep ONE (prefer the one in workflow block)
to_remove = []
for label, occurrences in by_label.items():
    if len(occurrences) <= 1:
        continue
    
    # Strategy: keep the one inside workflow block; if multiple inside, keep first; if none inside, keep first
    inside_workflow = [o for o in occurrences if ws <= o['pos'] < we]
    outside_workflow = [o for o in occurrences if not (ws <= o['pos'] < we)]
    
    keep = None
    if inside_workflow:
        keep = inside_workflow[0]
        # Remove all others (other inside + all outside)
        for o in inside_workflow[1:] + outside_workflow:
            to_remove.append(o)
    else:
        # No workflow version - keep first
        keep = occurrences[0]
        for o in occurrences[1:]:
            to_remove.append(o)
    
    print(f"   '{label}': keeping endpoint='{keep['endpoint']}' at pos {keep['pos']}, removing {len(occurrences)-1}")

# Remove from end to start to preserve indices
to_remove.sort(key=lambda x: -x['pos'])

# Track wrapping {% if %}...{% endif %} blocks
def expand_to_jinja_block(code, start, end):
    """Expand range to include wrapping {% if %} ... {% endif %} if present"""
    # Look backwards for {% if ... %}
    before = code[max(0, start-300):start]
    if_pattern = re.compile(r"\{%\s*if\s+[^%]+%\}\s*$")
    if_match = if_pattern.search(before)
    
    if if_match:
        # Look forward for matching {% endif %}
        after = code[end:end+300]
        endif_match = re.search(r"^\s*\{%\s*endif\s*%\}", after)
        if endif_match:
            return (
                max(0, start-300) + if_match.start(),
                end + endif_match.end()
            )
    return (start, end)

for r in to_remove:
    new_start, new_end = expand_to_jinja_block(code, r['pos'], r['end'])
    # Also strip surrounding whitespace
    while new_start > 0 and code[new_start-1] in ' \t':
        new_start -= 1
    if new_start > 0 and code[new_start-1] == '\n':
        new_start -= 1
    
    code = code[:new_start] + code[new_end:]
    # Adjust ws/we for subsequent removals (since we removed text before them)
    diff = new_end - new_start
    if r['pos'] < ws:
        ws -= diff
        we -= diff

# Save
with open('templates/base.html', 'w') as f:
    f.write(code)

print(f"\n   ✅ Removed {len(to_remove)} duplicate links")
print(f"   ✅ base.html saved ({len(code)} chars)")

# Verify
print("\n[Verify] Re-scanning after fix ...")
with open('templates/base.html') as f:
    new_code = f.read()

new_links = []
for m in link_pattern.finditer(new_code):
    inner = m.group(2)
    label = re.sub(r"<[^>]+>", " ", inner)
    label = re.sub(r"\s+", " ", label).strip()
    label_clean = re.sub(r"^[^\w]+", "", label).strip().lower()
    new_links.append({'endpoint': m.group(1), 'label': label, 'label_clean': label_clean})

new_label_counts = Counter(l['label_clean'] for l in new_links if l['label_clean'])
duplicates_remaining = {l: c for l, c in new_label_counts.items() if c > 1}

if duplicates_remaining:
    print(f"   ⚠️ Still have duplicates: {duplicates_remaining}")
else:
    print(f"   ✅ NO duplicate labels remaining!")

# Show final sidebar structure
print(f"\n   📋 Final sidebar links by section:")

# Find where workflow block is now
new_ws = new_code.find('{# ═══ WORKFLOW SIDEBAR LINKS')
new_we = new_code.find('{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #}')

for l in new_links:
    # Find position
    for m in link_pattern.finditer(new_code):
        if m.group(1) == l['endpoint']:
            pos = m.start()
            section = "WORKFLOW" if (new_ws <= pos < new_we) else "OTHER"
            print(f"      [{section}] {l['endpoint']} → '{l['label']}'")
            break

print("\n" + "="*70)
print("✅ ULTRA FIX v4 COMPLETE")
print("="*70)
print(f"""
🚀 Next:
  1. Restart Flask:
     lsof -ti:5002 | xargs kill -9 2>/dev/null
     sleep 2
     python3 app.py &
  
  2. Hard refresh browser (Cmd+Shift+R)
  3. Logout + Login

↩️ Rollback:
   cp templates/base.html.bak_v4_{TS} templates/base.html
""")
