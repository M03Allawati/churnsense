"""SIMPLIFIED Phase 3 - safe injection for audit log"""
import os, shutil, re, ast, subprocess
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🔄 FIX 3 V2: DB Clash + Audit Log")
print("="*70)

shutil.copy('app.py', f'app.py.bak_inspect3v2_{TS}')

# Step 1: Verify audit table exists
DB_CMD = ['docker', 'exec', 'churn_mysql_v2', 'mysql', '-uroot', '-proot1234', 'churn_db_v2', '-e']
def run_sql(sql, label=""):
    try:
        r = subprocess.run(DB_CMD + [sql], capture_output=True, text=True, timeout=30)
        if r.returncode == 0 or 'exists' in r.stderr.lower():
            print(f"   ✓ {label}")
            return True
        print(f"   ⚠️ {label}: {r.stderr.strip()[:120]}")
        return False
    except Exception as e:
        print(f"   ❌ {label}: {e}")
        return False

print("\n[1/3] Ensuring audit table exists ...")
run_sql("""CREATE TABLE IF NOT EXISTS mgr360_value_changes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL, manager_id INT NOT NULL,
    field_name VARCHAR(80) NOT NULL,
    old_value VARCHAR(255), new_value VARCHAR(255),
    source ENUM('manager_override','hr_data','self_report','system') DEFAULT 'manager_override',
    notes TEXT,
    changed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_emp_field (employee_id, field_name)
) ENGINE=InnoDB;""", "audit table")

# Step 2: Update mgr360_form route to pass db_values
print("\n[2/3] Updating mgr360_form route ...")

with open('app.py') as f:
    code = f.read()

if 'db_values' not in code:
    # Find the mgr360_form return statement and inject db_values before it
    old_return = "return render_template('staff/mgr360_form.html', emp=emp, last=last)"
    new_return = """db_values = {
        'months_since_last_raise_db': emp.get('months_since_last_raise') if emp else None,
        'months_since_last_promotion_db': int((emp.get('years_since_last_promotion') or 0) * 12) if emp and emp.get('years_since_last_promotion') else None,
        'training_hours_db': emp.get('training_hours_last_year') if emp else None,
        'recognition_count_db': emp.get('recognition_count_6m') if emp else None,
        'salary_market_db': emp.get('salary_market_position') if emp else None,
    }
    return render_template('staff/mgr360_form.html', emp=emp, last=last, db_values=db_values)"""
    
    if old_return in code:
        # Also need to make sure the query fetches these fields
        # Find the emp SELECT statement and expand it
        old_select = """emp = safe_query(\"\"\"
        SELECT id, full_name, email, employee_code, department, role, hire_date,
               TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years_at_company
        FROM users WHERE id=%s AND institution_id=%s
    \"\"\", (employee_id, iid), one=True, default=None)"""
        
        new_select = """emp = safe_query(\"\"\"
        SELECT id, full_name, email, employee_code, department, role, hire_date,
               salary, overtime_hours_monthly, distance_from_home_km, business_travel,
               years_since_last_promotion, years_with_current_manager,
               training_hours_last_year, last_salary_hike_percent,
               months_since_last_raise, salary_market_position, recognition_count_6m,
               TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years_at_company
        FROM users WHERE id=%s AND institution_id=%s
    \"\"\", (employee_id, iid), one=True, default=None)"""
        
        if old_select in code:
            code = code.replace(old_select, new_select)
            print("   ✓ Expanded emp SELECT query")
        
        code = code.replace(old_return, new_return)
        print("   ✓ Added db_values to mgr360_form route")
    else:
        print("   ⏭️  return pattern not found")

    try:
        ast.parse(code)
        with open('app.py', 'w') as f:
            f.write(code)
    except SyntaxError as e:
        print(f"   ❌ Syntax error: {e}")
        shutil.copy(f'app.py.bak_inspect3v2_{TS}', 'app.py')
        exit(1)
else:
    print("   ⏭️  db_values already in code")

# Step 3: Inject audit log AFTER the manager_360_inputs INSERT
print("\n[3/3] Injecting audit log into api_mgr360_submit ...")

with open('app.py') as f:
    code = f.read()

if 'mgr360_value_changes' not in code:
    # Find a stable anchor: the line right after the INSERT execute()
    # We'll find "Also update users table" comment which we added before
    anchor = "# Also update users table with observed values"
    
    audit_code = """# ── Audit log: track value changes for ML/HR reference ──
        try:
            db_before = safe_query(
                "SELECT months_since_last_raise, years_since_last_promotion, "
                "training_hours_last_year, recognition_count_6m, salary_market_position "
                "FROM users WHERE id=%s",
                (employee_id,), one=True, default={})
            
            changes = []
            mr_new = request.form.get('months_since_last_raise_obs')
            if mr_new and str(db_before.get('months_since_last_raise') or '') != mr_new:
                changes.append(('months_since_last_raise', str(db_before.get('months_since_last_raise') or ''), mr_new))
            
            mp_new = request.form.get('months_since_last_promotion_obs')
            db_mp = int((db_before.get('years_since_last_promotion') or 0) * 12) if db_before.get('years_since_last_promotion') else None
            if mp_new and str(db_mp or '') != mp_new:
                changes.append(('months_since_last_promotion', str(db_mp or ''), mp_new))
            
            tr_new = request.form.get('training_hours_completed_obs')
            if tr_new and str(db_before.get('training_hours_last_year') or '') != tr_new:
                changes.append(('training_hours_last_year', str(db_before.get('training_hours_last_year') or ''), tr_new))
            
            rc_new = request.form.get('recognition_count_6m_obs')
            if rc_new and str(db_before.get('recognition_count_6m') or '') != rc_new:
                changes.append(('recognition_count_6m', str(db_before.get('recognition_count_6m') or ''), rc_new))
            
            mk_new = request.form.get('salary_vs_market')
            if mk_new and mk_new != 'unknown' and str(db_before.get('salary_market_position') or '') != mk_new:
                changes.append(('salary_market_position', str(db_before.get('salary_market_position') or ''), mk_new))
            
            for fld, ov, nv in changes:
                try:
                    execute(
                        "INSERT INTO mgr360_value_changes "
                        "(employee_id, manager_id, field_name, old_value, new_value, source, notes) "
                        "VALUES (%s, %s, %s, %s, %s, 'manager_override', %s)",
                        (employee_id, manager_id, fld, ov, nv, "Manager 360 form override"))
                except Exception:
                    pass
        except Exception as ae:
            print("Audit log non-fatal:", ae)
        
        """ + anchor
    
    if anchor in code:
        code = code.replace(anchor, audit_code, 1)
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("   ✓ Audit log injected successfully")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_inspect3v2_{TS}', 'app.py')
            exit(1)
    else:
        print("   ⚠️ Anchor not found, audit log NOT injected (non-fatal)")
        print("   The 360 form still works, just without audit logging")
else:
    print("   ⏭️  Audit log already present")

print("\n" + "="*70)
print("✅ FIX 3 V2 COMPLETE")
print("="*70)
