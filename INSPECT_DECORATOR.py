"""
═══════════════════════════════════════════════════════════════
DEBUG _require_hr_type decorator
═══════════════════════════════════════════════════════════════
"""
import os, re
os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")

with open('app.py') as f: code = f.read()

print("="*70)
print("🔍 INSPECT _require_hr_type DECORATOR")
print("="*70)

# Find decorator definition
match = re.search(r"def _require_hr_type\(.*?(?=\ndef [a-z]|\n@app)", code, re.DOTALL)
if match:
    print("\nDecorator code:")
    print(match.group(0)[:2000])

# Find each problematic route to see exact decorator usage
print("\n" + "="*70)
print("ROUTE DECORATORS")
print("="*70)

problem_routes = [
    'hrbp_departments', 'hrbp_insights', 'hrbp_reports',
    'cb_salary', 'cb_equity', 'cb_benefits', 'cb_bonuses', 'cb_benchmarks',
    'ld_catalog', 'ld_assignments', 'ld_skills', 'ld_certifications', 'ld_gaps',
]

success_routes = [
    'hrbp_dashboard', 'hrbp_atrisk',
    'tm_approvals', 'tm_pool', 'er_cases', 'rec_jobs',
]

print("\n❌ Problem routes:")
for name in problem_routes:
    pattern = re.compile(rf"((?:@app\.route|@login_required|@_require_hr_type)[^\n]*\n)+def {name}\(\):")
    m = pattern.search(code)
    if m:
        # Get just the decorators
        decorators = re.findall(r"@[\w_]+\([^)]*\)|@[\w_]+", m.group(0))
        print(f"   {name}: {decorators}")

print("\n✅ Working routes:")
for name in success_routes:
    pattern = re.compile(rf"((?:@app\.route|@login_required|@_require_hr_type)[^\n]*\n)+def {name}\(\):")
    m = pattern.search(code)
    if m:
        decorators = re.findall(r"@[\w_]+\([^)]*\)|@[\w_]+", m.group(0))
        print(f"   {name}: {decorators}")
