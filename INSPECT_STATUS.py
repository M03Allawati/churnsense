"""
═══════════════════════════════════════════════════════════════
INSPECTOR: Check current state of all 33 HR type pages
═══════════════════════════════════════════════════════════════
"""
import os, re

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")

# All 33 expected pages
EXPECTED_PAGES = {
    'Operations (4)': ['ops_records', 'ops_attendance', 'ops_leave', 'ops_documents'],
    'Recruiter (5)': ['rec_jobs', 'rec_candidates', 'rec_interviews', 'rec_onboarding', 'rec_newhires'],
    'HR Business Partner (5)': ['hrbp_dashboard', 'hrbp_departments', 'hrbp_atrisk', 'hrbp_insights', 'hrbp_reports'],
    'Talent Management (5)': ['tm_approvals', 'tm_pool', 'tm_recognition', 'tm_career', 'tm_succession'],
    'Comp & Benefits (5)': ['cb_salary', 'cb_equity', 'cb_benefits', 'cb_bonuses', 'cb_benchmarks'],
    'Employee Relations (5)': ['er_cases', 'er_grievances', 'er_investigations', 'er_exits', 'er_policies'],
    'Learning & Dev (5)': ['ld_catalog', 'ld_assignments', 'ld_skills', 'ld_certifications', 'ld_gaps'],
}

# Read app.py to find route implementations
with open('app.py') as f: code = f.read()

# Read template directory
template_dir = 'templates/hr_types'
templates_exist = set(os.listdir(template_dir)) if os.path.exists(template_dir) else set()

print("="*75)
print("ULTRA INSPECTOR — HR Types Status Report")
print("="*75)

results = {}
total_pages = 0
fully_ultra = 0
basic_only = 0
missing = 0

# Detection markers
ULTRA_MARKERS = ['ultra-modal', 'ajaxForm', 'quickAction', 'ultra-btn ultra-btn-primary']
BASIC_MARKERS = ['kpi_card', 'extends "base.html"']

for category, pages in EXPECTED_PAGES.items():
    results[category] = []
    print(f"\n📁 {category}:")
    for page in pages:
        total_pages += 1
        # Check route
        route_match = re.search(rf"def {page}\(\):(.*?)(?=\n@app\.route|\ndef [a-z]|\nif __name__)", code, re.DOTALL)
        has_route = route_match is not None
        route_size = len(route_match.group(1)) if route_match else 0
        
        # Check template
        template_name = f"{page}.html"
        has_template = template_name in templates_exist
        
        # Check ultra level
        ultra_level = "❌ Missing"
        if has_template:
            with open(f'{template_dir}/{template_name}') as f:
                tpl = f.read()
            ultra_count = sum(1 for m in ULTRA_MARKERS if m in tpl)
            
            if ultra_count >= 3:
                ultra_level = "⭐⭐⭐⭐⭐ ULTRA"
                fully_ultra += 1
            elif ultra_count >= 1:
                ultra_level = "⭐⭐⭐ Enhanced"
                fully_ultra += 1
            elif has_route and route_size > 200:
                ultra_level = "⭐⭐ Basic+Data"
                basic_only += 1
            else:
                ultra_level = "⭐ Placeholder"
                basic_only += 1
        else:
            missing += 1
        
        status = "✓" if has_route else "✗"
        tpl_status = "✓" if has_template else "✗"
        
        print(f"  {ultra_level:25} Route:{status} Template:{tpl_status}  {page}")
        results[category].append({
            'name': page,
            'route': has_route,
            'template': has_template,
            'level': ultra_level
        })

print("\n" + "="*75)
print(f"📊 SUMMARY:")
print(f"   Total pages expected:  {total_pages}")
print(f"   ⭐⭐⭐⭐⭐ ULTRA / Enhanced: {fully_ultra}")
print(f"   ⭐⭐ Basic only:         {basic_only}")
print(f"   ❌ Missing:             {missing}")
print(f"   Completion: {(fully_ultra/total_pages)*100:.0f}% ultra-ready")
print("="*75)

# What needs ultra treatment
print(f"\n🎯 PAGES NEEDING ULTRA TREATMENT:")
pages_to_upgrade = []
for cat, items in results.items():
    for item in items:
        if "⭐⭐⭐⭐⭐" not in item['level'] and "⭐⭐⭐ " not in item['level']:
            pages_to_upgrade.append((cat, item['name']))

for cat, page in pages_to_upgrade:
    print(f"   • {cat:30} → {page}")

print(f"\n📋 Total to upgrade: {len(pages_to_upgrade)} pages")
