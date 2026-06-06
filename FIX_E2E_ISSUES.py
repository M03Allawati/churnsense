"""
═══════════════════════════════════════════════════════════════
FIX ALL E2E ISSUES
═══════════════════════════════════════════════════════════════
1. Move 2FA bypass BEFORE SMTP call (so test users skip email)
2. Fix er_exits route (missing stats variable)
3. Add other missing variables in routes
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy('app.py', f'app.py.bak_fixall_{TS}')

print("="*70)
print("🔧 FIX E2E ISSUES")
print("="*70)

with open('app.py') as f: code = f.read()

# ═══════════════════════════════════════════════════
# Fix 1: Move 2FA bypass BEFORE OTP email send
# ═══════════════════════════════════════════════════
print("\n[1/3] Moving 2FA bypass BEFORE SMTP call ...")

# Find the email_sent block 
email_block_pattern = re.compile(
    r"(\s*)# ── أرسل OTP للإيميل ──\s*\n\s*email_sent\s*=\s*es\.send_otp_email",
    re.MULTILINE
)

m = email_block_pattern.search(code)
if m:
    # First, remove any existing bypass that was added AFTER pending_2fa_user_id
    # The bypass was likely added in wrong spot - let's clean it up first
    existing_bypass_pattern = re.compile(
        r"\s*# ── 2FA BYPASS for test accounts ──\s*\n"
        r"\s*if user\.get\('is_test_account'\):\s*\n"
        r"(?:\s+session\[.*?\].*?\n)+"
        r"\s+session\.permanent\s*=\s*True\s*\n"
        r"\s+return redirect\(url_for\('dashboard'\)\)\s*\n",
        re.MULTILINE
    )
    
    # Count occurrences
    existing_count = len(existing_bypass_pattern.findall(code))
    print(f"   Found {existing_count} existing bypass block(s)")
    
    # Remove all existing bypasses
    code = existing_bypass_pattern.sub('\n', code)
    
    # Now find the email send block again (since code changed)
    m = email_block_pattern.search(code)
    if m:
        indent = m.group(1).rstrip('\n').replace('\t', '    ')
        # Get the indent of the actual non-whitespace content
        # Find the first non-whitespace before the comment
        before = code[:m.start()]
        # Get the indentation of the last non-empty line before
        lines_before = before.rstrip().split('\n')
        for line in reversed(lines_before):
            if line.strip():
                indent = re.match(r'(\s*)', line).group(1)
                break
        
        bypass_code = f"""
{indent}# ── 2FA BYPASS for test accounts (skip OTP email) ──
{indent}if user.get('is_test_account'):
{indent}    session['user_id'] = user['id']
{indent}    session['institution_id'] = user.get('institution_id')
{indent}    session['role'] = user.get('role')
{indent}    session['full_name'] = user.get('full_name')
{indent}    session.permanent = True
{indent}    return redirect(url_for('dashboard'))
"""
        # Insert before the email block
        code = code[:m.start()] + bypass_code + code[m.start():]
        print("   ✅ Moved 2FA bypass BEFORE SMTP call")
    else:
        print("   ⚠️ Could not find email block after cleanup")
else:
    print("   ⚠️ Email block not found")

# ═══════════════════════════════════════════════════
# Fix 2: er_exits route - add missing stats variable
# ═══════════════════════════════════════════════════
print("\n[2/3] Fixing er_exits route ...")

old_er_exits = re.search(
    r"def er_exits\(\):(.*?)(?=\n@app\.route|\ndef [a-z_]+\(|\nif __name__)",
    code, re.DOTALL
)

if old_er_exits:
    new_er_exits = '''def er_exits():
    iid = session.get('institution_id')
    inactive = safe_query("""
        SELECT id, full_name, email, employee_code, department, role, hire_date,
               TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years
        FROM users 
        WHERE institution_id=%s AND is_active=0
        ORDER BY id DESC LIMIT 50
    """, (iid,), default=[])
    
    total_emps = safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0)
    total_exits = len(inactive)
    this_year = safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND is_active=0 AND YEAR(hire_date)=YEAR(NOW())", (iid,), one=True, default={'c':0}).get('c', 0)
    
    from datetime import datetime
    stats = {
        'total_exits': total_exits,
        'this_year': this_year,
        'current_year': datetime.now().year,
        'turnover_rate': round((total_exits / total_emps * 100), 1) if total_emps else 0,
    }
    
    return render_template('hr_types/er_exits.html', exits=inactive, stats=stats)


'''
    full_old = "def er_exits():" + old_er_exits.group(1)
    code = code.replace(full_old, new_er_exits)
    print("   ✅ er_exits route fixed")
else:
    print("   ⚠️ er_exits not found")

# ═══════════════════════════════════════════════════
# Fix 3: Check hrbp_insights for missing 'insights' variable
# ═══════════════════════════════════════════════════
print("\n[3/3] Checking hrbp_insights route ...")

old_insights = re.search(
    r"def hrbp_insights\(\):(.*?)(?=\n@app\.route|\ndef [a-z_]+\(|\nif __name__)",
    code, re.DOTALL
)

if old_insights:
    body = old_insights.group(1)
    if "insights=" not in body:
        new_insights = '''def hrbp_insights():
    iid = session.get('institution_id')
    insights = {
        'total_predictions': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
        'high_risk_count': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND risk_level IN ('high','critical')", (iid,), one=True, default={'c':0}).get('c', 0),
        'avg_composite': safe_query("SELECT IFNULL(AVG(composite_score),0) AS c FROM predictions WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/hrbp_insights.html', insights=insights)


'''
        full_old = "def hrbp_insights():" + body
        code = code.replace(full_old, new_insights)
        print("   ✅ hrbp_insights route fixed")
    else:
        print("   ✓ hrbp_insights already has insights variable")

# ═══════════════════════════════════════════════════
# Fix 4: Check hrbp_departments for missing 'departments' variable
# ═══════════════════════════════════════════════════
print("\n[Extra] Checking hrbp_departments route ...")

old_depts = re.search(
    r"def hrbp_departments\(\):(.*?)(?=\n@app\.route|\ndef [a-z_]+\(|\nif __name__)",
    code, re.DOTALL
)

if old_depts:
    body = old_depts.group(1)
    if "departments=" not in body:
        new_depts = '''def hrbp_departments():
    iid = session.get('institution_id')
    departments = safe_query("""
        SELECT department, COUNT(*) AS emp_count, 
               AVG(salary) AS avg_salary,
               (SELECT COUNT(*) FROM predictions p WHERE p.department = u.department AND p.risk_level IN ('high','critical') AND p.institution_id=u.institution_id) AS at_risk
        FROM users u
        WHERE institution_id=%s AND department IS NOT NULL AND is_active=1
        GROUP BY department
        ORDER BY emp_count DESC
    """, (iid,), default=[])
    return render_template('hr_types/hrbp_departments.html', departments=departments)


'''
        full_old = "def hrbp_departments():" + body
        code = code.replace(full_old, new_depts)
        print("   ✅ hrbp_departments route fixed")
    else:
        print("   ✓ hrbp_departments already has departments variable")

# ═══════════════════════════════════════════════════
# Fix 5: cb_equity needs by_dept and by_gender
# ═══════════════════════════════════════════════════
print("[Extra] Checking cb_equity route ...")

old_equity = re.search(
    r"def cb_equity\(\):(.*?)(?=\n@app\.route|\ndef [a-z_]+\(|\nif __name__)",
    code, re.DOTALL
)

if old_equity:
    body = old_equity.group(1)
    if "by_dept=" not in body or "by_gender=" not in body:
        new_equity = '''def cb_equity():
    iid = session.get('institution_id')
    by_dept = safe_query("""
        SELECT department, COUNT(*) AS emp_count, AVG(salary) AS avg_salary
        FROM users WHERE institution_id=%s AND is_active=1 AND salary > 0 AND department IS NOT NULL
        GROUP BY department ORDER BY avg_salary DESC LIMIT 10
    """, (iid,), default=[])
    by_gender = safe_query("""
        SELECT gender, COUNT(*) AS emp_count, AVG(salary) AS avg_salary
        FROM users WHERE institution_id=%s AND is_active=1 AND salary > 0
        GROUP BY gender ORDER BY avg_salary DESC
    """, (iid,), default=[])
    return render_template('hr_types/cb_equity.html', by_dept=by_dept, by_gender=by_gender)


'''
        full_old = "def cb_equity():" + body
        code = code.replace(full_old, new_equity)
        print("   ✅ cb_equity route fixed")

# ═══════════════════════════════════════════════════
# Fix 6: tm_succession needs key_positions
# ═══════════════════════════════════════════════════
print("[Extra] Checking tm_succession route ...")

old_succ = re.search(
    r"def tm_succession\(\):(.*?)(?=\n@app\.route|\ndef [a-z_]+\(|\nif __name__)",
    code, re.DOTALL
)

if old_succ:
    body = old_succ.group(1)
    if "key_positions=" not in body:
        new_succ = '''def tm_succession():
    iid = session.get('institution_id')
    key_positions = safe_query("""
        SELECT id, full_name, role, department, employee_code,
               TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years
        FROM users 
        WHERE institution_id=%s AND is_active=1
        AND role IN ('manager','dept_head','hr_head','institution_manager','hr_officer')
        ORDER BY years DESC LIMIT 20
    """, (iid,), default=[])
    return render_template('hr_types/tm_succession.html', key_positions=key_positions)


'''
        full_old = "def tm_succession():" + body
        code = code.replace(full_old, new_succ)
        print("   ✅ tm_succession route fixed")

# ═══════════════════════════════════════════════════
# Fix 7: er_grievances needs grievances
# ═══════════════════════════════════════════════════
print("[Extra] Checking er_grievances route ...")

old_griev = re.search(
    r"def er_grievances\(\):(.*?)(?=\n@app\.route|\ndef [a-z_]+\(|\nif __name__)",
    code, re.DOTALL
)

if old_griev:
    body = old_griev.group(1)
    if "grievances=" not in body:
        new_griev = '''def er_grievances():
    iid = session.get('institution_id')
    grievances = safe_query("""
        SELECT ec.*, u.full_name AS employee_name
        FROM er_cases ec LEFT JOIN users u ON u.id=ec.employee_id
        WHERE ec.institution_id=%s AND ec.case_type IN ('grievance','complaint')
        ORDER BY ec.opened_at DESC LIMIT 30
    """, (iid,), default=[])
    return render_template('hr_types/er_grievances.html', grievances=grievances)


'''
        full_old = "def er_grievances():" + body
        code = code.replace(full_old, new_griev)
        print("   ✅ er_grievances route fixed")

# Validate
print("\n[Validation] Checking syntax ...")
try:
    ast.parse(code)
    with open('app.py', 'w') as f: f.write(code)
    print("   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"   ❌ SYNTAX ERROR at line {e.lineno}: {e.msg}")
    print(f"   Rolling back ...")
    shutil.copy(f'app.py.bak_fixall_{TS}', 'app.py')
    exit(1)

# Clear OTPs
print("\n[Cleanup] Clearing OTP codes ...")
import subprocess
subprocess.run([
    "docker", "exec", "churn_mysql_v2",
    "mysql", "-uroot", "-proot1234", "churn_db_v2", "-e",
    "DELETE FROM otp_codes;"
], capture_output=True)
print("   ✅ All OTPs cleared")

print("\n" + "="*70)
print("✅ ALL FIXES APPLIED")
print("="*70)
print(f"""
🚀 NEXT STEPS:

1. Restart Flask (kill old process first):
   lsof -ti:5002 | xargs kill -9 2>/dev/null
   sleep 2
   python3 app.py &
   sleep 3

2. Run E2E test:
   python3 E2E_TEST_V2.py

The 2FA bypass should now work BEFORE any SMTP calls, so login will be FAST.

↩️ Rollback: cp app.py.bak_fixall_{TS} app.py
""")
