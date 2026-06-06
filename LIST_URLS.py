"""
Print all route URLs vs function names
"""
import os, re
os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")

with open('app.py') as f: code = f.read()

# Find all @app.route + def pairs
pattern = re.compile(
    r"@app\.route\(['\"]([^'\"]+)['\"]\)(?:[^\n]*\n)*?@_require_hr_type\(['\"]([^'\"]+)['\"][^)]*\)\s*\ndef\s+(\w+)\s*\(\s*\)",
    re.MULTILINE
)

routes = []
for m in pattern.finditer(code):
    url, hr_type, name = m.group(1), m.group(2), m.group(3)
    routes.append((hr_type, name, url))

# Group by hr_type
from collections import defaultdict
by_type = defaultdict(list)
for hr, name, url in routes:
    by_type[hr].append((name, url))

print("="*70)
print("ALL HR TYPE ROUTES")
print("="*70)
for hr_type, items in sorted(by_type.items()):
    print(f"\n📁 {hr_type} ({len(items)} routes):")
    for name, url in items:
        print(f"   {url:50s} → {name}()")

print("\n" + "="*70)
print("URL PREFIXES BY TYPE:")
print("="*70)
prefixes = {}
for hr_type, items in by_type.items():
    if items:
        first_url = items[0][1]
        prefix = '/'.join(first_url.split('/')[:2])
        prefixes[hr_type] = prefix
        print(f"   {hr_type:25s} → {prefix}")
