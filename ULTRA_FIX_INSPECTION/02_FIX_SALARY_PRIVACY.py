"""
═══════════════════════════════════════════════════════════════════════
FIX 2: SALARY & BONUS PRIVACY (Role-based field visibility)
═══════════════════════════════════════════════════════════════════════
Hides salary/bonus information from Dept Head in:
  - Review Assessment page (dh_review_detail.html)
  - Manager 360 Form (mgr360_form.html)

Roles that CAN see compensation:
  - super_admin
  - institution_manager
  - hr_head
  - hr_officer (especially compensation_benefits, generalist)

Roles that CANNOT:
  - dept_head (data privacy)
  - staff_member (privacy)
"""
import os, shutil, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🔐 FIX 2: Salary & Bonus Privacy")
print("="*70)

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Fix Review Assessment page (dh_review_detail.html)
# Hide salary from Dept Head
# ═══════════════════════════════════════════════════════════════════
print("\n[1/2] Fixing Review Assessment page - hide salary from Dept Head ...")

if os.path.exists('templates/staff/dh_review_detail.html'):
    shutil.copy('templates/staff/dh_review_detail.html', 
                f'templates/staff/dh_review_detail.html.bak_inspect2_{TS}')
    
    with open('templates/staff/dh_review_detail.html') as f:
        content = f.read()
    
    # Hide salary row in Employee Info card
    # Pattern: <tr><td>Salary:</td><td>{{ assessment.salary }}</td></tr>
    salary_row_pattern = re.compile(
        r"<tr>\s*<td[^>]*>Salary[^<]*</td>\s*<td[^>]*>[^<]*\{\{[^}]*salary[^}]*\}\}[^<]*</td>\s*</tr>",
        re.IGNORECASE | re.DOTALL
    )
    
    m = salary_row_pattern.search(content)
    if m:
        old_row = m.group(0)
        # Wrap with role check (only HR roles see salary)
        new_row = f"""{{% if session.get('role') in ('hr_officer','hr_head','institution_manager','super_admin') %}}
        {old_row}
        {{% endif %}}"""
        content = content.replace(old_row, new_row)
        print("   ✓ Salary row in Employee Info: now HR-only")
    else:
        print("   ⏭️  Salary row pattern not found (may be already protected)")
    
    # Also: "1 years tenure" grammar fix
    grammar_pattern = re.compile(r"(\{\{[^}]*years[^}]*\}\})\s*y\s*tenure", re.IGNORECASE)
    if grammar_pattern.search(content):
        content = grammar_pattern.sub(
            r"\1 year{{ 's' if (assessment.years or 0) != 1 else '' }} tenure",
            content
        )
        print("   ✓ Grammar fix: '1 years' → '1 year' / 'N years'")
    
    # Also fix "1 years" in employee info table
    content = re.sub(
        r"(<td[^>]*>)(\{\{\s*assessment\.years[^}]*\}\})\s*years(</td>)",
        r"\1\2 year{{ 's' if (assessment.years or 0) != 1 else '' }}\3",
        content
    )
    
    with open('templates/staff/dh_review_detail.html', 'w') as f:
        f.write(content)
    print("   ✓ Saved dh_review_detail.html")
else:
    print("   ⚠️ templates/staff/dh_review_detail.html not found")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Fix Manager 360 Form - hide bonus amount from Dept Head
# ═══════════════════════════════════════════════════════════════════
print("\n[2/2] Fixing Manager 360 Form - hide bonus from Dept Head ...")

if os.path.exists('templates/staff/mgr360_form.html'):
    shutil.copy('templates/staff/mgr360_form.html',
                f'templates/staff/mgr360_form.html.bak_inspect2_{TS}')
    
    with open('templates/staff/mgr360_form.html') as f:
        content = f.read()
    
    # Find the "Last Bonus (OMR)" input field block
    bonus_field_pattern = re.compile(
        r"(<div>\s*<label[^>]*>Last Bonus[^<]*</label>\s*<input[^>]*name=\"last_bonus_amount\"[^>]*>\s*</div>)",
        re.IGNORECASE | re.DOTALL
    )
    
    m = bonus_field_pattern.search(content)
    if m:
        old_block = m.group(0)
        new_block = f"""{{% if session.get('role') in ('hr_officer','hr_head','institution_manager','super_admin') %}}
        {old_block}
        {{% else %}}
        <div>
          <label style="display:block; font-size:.78rem; opacity:.5; margin-bottom:.25rem;">Last Bonus (HR-only)</label>
          <div style="padding:.5rem; background:var(--s); border:1px dashed var(--bd); color:var(--text); border-radius:6px; font-size:.78rem; opacity:.6; text-align:center;">🔒 Hidden — HR managed</div>
        </div>
        {{% endif %}}"""
        content = content.replace(old_block, new_block)
        print("   ✓ Bonus field: now HR-only for editing")
    else:
        print("   ⏭️  Bonus field pattern not found (or already protected)")
    
    # Also: hide entire Compensation Context section title if all fields are HR-only
    # OR: just label it more clearly
    # Find compensation section heading and add a note
    comp_heading_pattern = re.compile(
        r"(💰\s*C\.\s*Compensation\s*Context)",
        re.IGNORECASE
    )
    if comp_heading_pattern.search(content) and 'HR sensitive data' not in content:
        # Add a small note after the heading
        content = re.sub(
            r"(<h3[^>]*>💰\s*C\.\s*Compensation\s*Context</h3>)",
            r'\1\n    <p style="margin:0 0 .7rem 0; font-size:.72rem; opacity:.6; font-style:italic;">🔐 Sensitive data — bonus amounts visible only to HR roles</p>',
            content,
            count=1
        )
        print("   ✓ Added privacy note to Compensation Context section")
    
    with open('templates/staff/mgr360_form.html', 'w') as f:
        f.write(content)
    print("   ✓ Saved mgr360_form.html")
else:
    print("   ⚠️ templates/staff/mgr360_form.html not found")

print("\n" + "="*70)
print("✅ FIX 2 COMPLETE")
print("="*70)
print(f"""
📊 Privacy Changes:
   ✓ Review page: Salary hidden from Dept Head (HR-only visible)
   ✓ Manager 360: Bonus amount hidden from Dept Head
   ✓ Compensation section: Privacy notice added
   ✓ Grammar: "1 years" → "1 year"

📦 Backups:
   • templates/staff/dh_review_detail.html.bak_inspect2_{TS}
   • templates/staff/mgr360_form.html.bak_inspect2_{TS}

🔒 Privacy Matrix:
   Salary visible to:    HR Officer, HR Head, Inst Manager, Super Admin
   Bonus visible to:     HR Officer, HR Head, Inst Manager, Super Admin
   Hidden from:          Dept Head, Staff Member

➡️  Next: 03_FIX_DB_CLASH_360.py
""")
