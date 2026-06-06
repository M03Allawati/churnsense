"""
Print exact code around failing routes
"""
import os, re
os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")

with open('app.py') as f: code = f.read()
lines = code.split('\n')

# Compare working vs failing
ROUTES_TO_CHECK = [
    ('hrbp_dashboard', '✅ WORKING'),
    ('hrbp_departments', '❌ FAILING'),
    ('hrbp_atrisk', '✅ WORKING'),
    ('hrbp_insights', '❌ FAILING'),
    ('cb_salary', '❌ FAILING'),
    ('ld_catalog', '❌ FAILING'),
]

for name, status in ROUTES_TO_CHECK:
    # Find function definition line
    for i, line in enumerate(lines):
        if f"def {name}(" in line:
            # Print 6 lines before and 3 after
            start = max(0, i - 6)
            end = min(len(lines), i + 4)
            print(f"\n{status}: {name} (line {i+1})")
            print("─" * 70)
            for j in range(start, end):
                marker = " >>> " if j == i else "     "
                print(f"{marker}L{j+1}: {lines[j]}")
            print("─" * 70)
            break
    else:
        print(f"\n❌ {name} NOT FOUND in code!")
