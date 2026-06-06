"""
🎯 DEEP FIX — Replace ALL occurrences of job_satisfaction with job_sat
=======================================================================
Earlier rename was incomplete. JavaScript validator and form attributes
still reference job_satisfaction. This does a complete sweep.

Run from CHURN copy 3/web folder:
    python3 DEEP_FIX.py
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
INDEX_HTML = SCRIPT_DIR / "templates" / "index.html"

print("="*70)
print("  🎯 DEEP FIX — Complete job_satisfaction → job_sat sweep")
print("="*70 + "\n")

shutil.copy(INDEX_HTML, INDEX_HTML.with_suffix('.html.bak_deep'))
print("💾 Backup: index.html.bak_deep\n")

with open(INDEX_HTML, 'r') as f:
    html = f.read()

# Count BEFORE
before_count = html.count('job_satisfaction')
print(f"📊 BEFORE: 'job_satisfaction' appears {before_count} times\n")

if before_count > 0:
    # Show context of each
    print("📍 Locations:")
    for i, m in enumerate(re.finditer(r'job_satisfaction', html)):
        # Get 60 chars around the match
        start = max(0, m.start() - 30)
        end = min(len(html), m.end() + 30)
        context = html[start:end].replace('\n', ' ').strip()
        print(f"  [{i+1}] ...{context}...")
        if i >= 9:
            print(f"  ... and {before_count - 10} more")
            break

# Full sweep: replace ALL job_satisfaction with job_sat
html = html.replace('job_satisfaction', 'job_sat')

# Count AFTER
after_count = html.count('job_satisfaction')
sat_count = html.count('job_sat')
print(f"\n📊 AFTER:  'job_satisfaction' appears {after_count} times")
print(f"📊 AFTER:  'job_sat' appears {sat_count} times")

# Also handle any other potential mismatches we should check
# Check for other backend field names we might have missed
print(f"\n🔍 Checking other field names...")
checks = [
    ('monthly_overtime', 'monthly_ot'),
    ('distance_from_home', 'distance'),
    ('last_promotion_years', 'last_promo'),
    ('performance_rating', 'performance'),
    ('work_life_balance', 'balance'),
    ('department', 'dept'),  # but only in name= context, not display labels
]
for old, new in checks:
    # Only rename in attribute context (name="..." or form.xxx etc), not in display text
    pattern_attr = re.compile(r'name=(["\'])' + re.escape(old) + r'\1')
    matches_attr = pattern_attr.findall(html)
    if matches_attr:
        html = pattern_attr.sub(lambda m: 'name=' + m.group(1) + new + m.group(1), html)
        print(f"  ✅ Renamed name='{old}' → name='{new}' ({len(matches_attr)} occurrences)")

    # form.xxx in Jinja
    pattern_form = re.compile(r'\bform\.' + re.escape(old) + r'\b')
    matches_form = pattern_form.findall(html)
    if matches_form:
        html = pattern_form.sub('form.' + new, html)
        print(f"  ✅ Renamed form.{old} → form.{new} ({len(matches_form)} occurrences)")

    # form.get('xxx')
    pattern_get = re.compile(r"form\.get\((['\"])" + re.escape(old) + r"\1")
    matches_get = pattern_get.findall(html)
    if matches_get:
        html = pattern_get.sub("form.get('" + new + "'", html)
        print(f"  ✅ Renamed form.get('{old}') → form.get('{new}') ({len(matches_get)} occurrences)")

    # JS selectors: 'input[name="xxx"]' or "[name='xxx']"
    pattern_js = re.compile(r'\[name=(["\'])' + re.escape(old) + r'\1\]')
    matches_js = pattern_js.findall(html)
    if matches_js:
        html = pattern_js.sub(lambda m: '[name=' + m.group(1) + new + m.group(1) + ']', html)
        print(f"  ✅ Renamed JS selector [name='{old}'] → [name='{new}']")

with open(INDEX_HTML, 'w') as f:
    f.write(html)

print("\n" + "="*70)
print("  ✅ DEEP FIX APPLIED!")
print("="*70)
print("""
🚀 Refresh browser with Cmd+Shift+R
   (Flask auto-reloads templates)

🧪 Test:
   1. Go to /predict
   2. Click "Quick New" mode
   3. Fill Step 2: Age=35, Salary=5000, Years=3, Dept=HR, Category=Administrative
   4. Click Continue → Step 3
   5. Fill: Balance=2, Satisfaction=2, Performance=3, Promo=5, OT=Yes, MonthlyOT=20, Distance=15
   6. Continue → Step 4 (skip)
   7. Continue → Step 5 → 🔮 Analyse
   8. Should now work!
""")
