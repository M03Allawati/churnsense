"""
═══════════════════════════════════════════════════
PHASE A: Database Foundation
═══════════════════════════════════════════════════
Adds:
1. users.hr_officer_type (ENUM, NULL)
2. users.assessment_score (DECIMAL, default 0)
3. users.last_assessment_date (DATETIME, NULL)
4. employee_self_assessments table
5. hr_officer_departments table (many-to-many)
6. hr_officer_permissions reference table

Backs up DB before making changes.
"""
import subprocess, os, sys
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

DB_CONTAINER = "churn_mysql_v2"
DB_USER = "root"
DB_PASS = "root1234"
DB_NAME = "churn_db_v2"

def run_sql(sql, fatal=False):
    """Execute SQL command via docker exec"""
    cmd = f'docker exec {DB_CONTAINER} mysql -u{DB_USER} -p{DB_PASS} {DB_NAME} -e "{sql}"'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        msg = result.stderr.strip()
        # Ignore "duplicate column" and "table exists" errors (idempotent)
        if 'Duplicate' in msg or 'already exists' in msg:
            print(f"   ⏭️  Already exists (skipping): {msg[:80]}")
            return True
        if fatal:
            print(f"   ❌ FATAL: {msg}")
            sys.exit(1)
        print(f"   ⚠️  {msg[:100]}")
        return False
    if result.stdout.strip():
        print(f"   📊 {result.stdout.strip()[:100]}")
    return True

print("="*60)
print("PHASE A: Database Foundation")
print("="*60)

# ═══ 1. Backup DB ═══
print(f"\n[1/7] Backing up DB to /tmp/churn_db_backup_before_phases_{TS}.sql ...")
backup_cmd = f'docker exec {DB_CONTAINER} mysqldump -u{DB_USER} -p{DB_PASS} {DB_NAME} > /tmp/churn_db_backup_before_phases_{TS}.sql'
result = subprocess.run(backup_cmd, shell=True, capture_output=True, text=True)
if result.returncode == 0:
    print(f"   ✅ Backup created")
else:
    print(f"   ❌ Backup FAILED: {result.stderr}")
    sys.exit(1)

# ═══ 2. Add hr_officer_type column ═══
print("\n[2/7] Adding users.hr_officer_type column ...")
run_sql("""
ALTER TABLE users ADD COLUMN hr_officer_type 
ENUM('operations','recruiter','business_partner','analyst','talent_management','compensation_benefits','employee_relations','learning_development','generalist') 
DEFAULT NULL 
COMMENT 'Sub-type for HR Officers - determines auto-permissions'
""")

# ═══ 3. Add assessment_score column ═══
print("\n[3/7] Adding users.assessment_score column ...")
run_sql("""
ALTER TABLE users ADD COLUMN assessment_score DECIMAL(5,2) DEFAULT 0.0 
COMMENT 'Average self-assessment score (0-5 scale)'
""")

print("\n[4/7] Adding users.last_assessment_date column ...")
run_sql("""
ALTER TABLE users ADD COLUMN last_assessment_date DATETIME DEFAULT NULL 
COMMENT 'Last time staff submitted self-assessment'
""")

# ═══ 5. Create employee_self_assessments table ═══
print("\n[5/7] Creating employee_self_assessments table ...")
run_sql("""
CREATE TABLE IF NOT EXISTS employee_self_assessments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    institution_id INT NOT NULL,
    
    -- Job Satisfaction (3 questions, 1-5 scale)
    js_q1 TINYINT NOT NULL COMMENT 'I enjoy the tasks I perform',
    js_q2 TINYINT NOT NULL COMMENT 'My work has meaning',
    js_q3 TINYINT NOT NULL COMMENT 'I feel valued at work',
    
    -- Work-Life Balance (2 questions)
    wlb_q1 TINYINT NOT NULL COMMENT 'I have good work-life balance',
    wlb_q2 TINYINT NOT NULL COMMENT 'My workload is manageable',
    
    -- Manager Relationship (2 questions)
    mgr_q1 TINYINT NOT NULL COMMENT 'My manager supports me',
    mgr_q2 TINYINT NOT NULL COMMENT 'I receive helpful feedback',
    
    -- Career Growth (2 questions)
    cg_q1 TINYINT NOT NULL COMMENT 'I see opportunities for growth',
    cg_q2 TINYINT NOT NULL COMMENT 'I am developing new skills',
    
    -- Compensation Fairness (1 question)
    cf_q1 TINYINT NOT NULL COMMENT 'I am fairly compensated',
    
    -- Engagement & Motivation (2 questions)
    em_q1 TINYINT NOT NULL COMMENT 'I am motivated to do my best',
    em_q2 TINYINT NOT NULL COMMENT 'I feel engaged at work',
    
    -- Optional open feedback
    open_feedback TEXT DEFAULT NULL,
    
    -- Computed scores
    overall_score DECIMAL(3,2) NOT NULL COMMENT 'Average of all 12 questions',
    js_score DECIMAL(3,2) NOT NULL COMMENT 'Job Satisfaction subscore',
    wlb_score DECIMAL(3,2) NOT NULL,
    mgr_score DECIMAL(3,2) NOT NULL,
    cg_score DECIMAL(3,2) NOT NULL,
    cf_score DECIMAL(3,2) NOT NULL,
    em_score DECIMAL(3,2) NOT NULL,
    
    -- Risk flag (computed)
    risk_level ENUM('low','medium','high','critical') NOT NULL DEFAULT 'low',
    
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_user (user_id),
    INDEX idx_institution (institution_id),
    INDEX idx_risk (risk_level),
    INDEX idx_date (created_at),
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (institution_id) REFERENCES institutions(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
""")

# ═══ 6. Create hr_officer_departments (many-to-many) ═══
print("\n[6/7] Creating hr_officer_departments table ...")
run_sql("""
CREATE TABLE IF NOT EXISTS hr_officer_departments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT 'The HR Officer user',
    department_id INT NOT NULL COMMENT 'Department they are assigned to',
    assigned_by INT NOT NULL COMMENT 'Who assigned this (usually HR Head)',
    assigned_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    is_active TINYINT(1) DEFAULT 1,
    
    UNIQUE KEY uniq_user_dept (user_id, department_id),
    INDEX idx_user (user_id),
    INDEX idx_dept (department_id),
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE CASCADE,
    FOREIGN KEY (assigned_by) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
""")

# ═══ 7. Create hr_officer_permissions reference table ═══
print("\n[7/7] Creating hr_officer_permissions reference table ...")
run_sql("""
CREATE TABLE IF NOT EXISTS hr_officer_permissions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    officer_type ENUM('operations','recruiter','business_partner','analyst','talent_management','compensation_benefits','employee_relations','learning_development','generalist') NOT NULL,
    permission_key VARCHAR(50) NOT NULL,
    permission_value TINYINT(1) DEFAULT 0,
    
    UNIQUE KEY uniq_type_perm (officer_type, permission_key),
    INDEX idx_type (officer_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
""")

# ═══ 8. Seed permissions matrix ═══
print("\n[8/7] Seeding HR Officer permissions matrix ...")

# Permission matrix based on global HR standards
permissions_matrix = {
    'operations': {
        'view_predictions': 0, 'create_predictions': 0, 'export_data': 0,
        'view_salary': 0, 'approve_interventions': 0, 'suggest_interventions': 0,
        'view_assessments': 0, 'manage_users': 0,
    },
    'recruiter': {
        'view_predictions': 1, 'create_predictions': 0, 'export_data': 0,
        'view_salary': 0, 'approve_interventions': 0, 'suggest_interventions': 0,
        'view_assessments': 0, 'manage_users': 1,  # for hiring
    },
    'business_partner': {
        'view_predictions': 1, 'create_predictions': 1, 'export_data': 1,
        'view_salary': 1, 'approve_interventions': 0, 'suggest_interventions': 1,
        'view_assessments': 1, 'manage_users': 1,
    },
    'analyst': {
        'view_predictions': 1, 'create_predictions': 1, 'export_data': 1,
        'view_salary': 1, 'approve_interventions': 0, 'suggest_interventions': 0,
        'view_assessments': 1, 'manage_users': 0,
    },
    'talent_management': {
        'view_predictions': 1, 'create_predictions': 1, 'export_data': 1,
        'view_salary': 0, 'approve_interventions': 1, 'suggest_interventions': 1,
        'view_assessments': 1, 'manage_users': 1,
    },
    'compensation_benefits': {
        'view_predictions': 1, 'create_predictions': 0, 'export_data': 1,
        'view_salary': 1, 'approve_interventions': 0, 'suggest_interventions': 1,
        'view_assessments': 0, 'manage_users': 0,
    },
    'employee_relations': {
        'view_predictions': 1, 'create_predictions': 0, 'export_data': 0,
        'view_salary': 0, 'approve_interventions': 0, 'suggest_interventions': 1,
        'view_assessments': 1, 'manage_users': 0,
    },
    'learning_development': {
        'view_predictions': 1, 'create_predictions': 0, 'export_data': 0,
        'view_salary': 0, 'approve_interventions': 0, 'suggest_interventions': 1,
        'view_assessments': 0, 'manage_users': 0,
    },
    'generalist': {  # Combo role - moderate access
        'view_predictions': 1, 'create_predictions': 1, 'export_data': 1,
        'view_salary': 1, 'approve_interventions': 0, 'suggest_interventions': 1,
        'view_assessments': 1, 'manage_users': 1,
    },
}

for officer_type, perms in permissions_matrix.items():
    for perm_key, perm_val in perms.items():
        sql = f"INSERT IGNORE INTO hr_officer_permissions (officer_type, permission_key, permission_value) VALUES ('{officer_type}', '{perm_key}', {perm_val})"
        run_sql(sql)
print(f"   ✅ Seeded {len(permissions_matrix) * 8} permission entries")

# ═══ 9. Set default type for existing HR Officers ═══
print("\n[9/7] Setting default type 'business_partner' for existing HR Officers ...")
run_sql("""
UPDATE users SET hr_officer_type = 'business_partner' 
WHERE role = 'hr_officer' AND hr_officer_type IS NULL
""")

# ═══ Verify ═══
print("\n" + "="*60)
print("VERIFICATION")
print("="*60)
run_sql("DESCRIBE users")
print("\n--- New tables ---")
run_sql("SHOW TABLES LIKE 'employee_self_assessments'")
run_sql("SHOW TABLES LIKE 'hr_officer_departments'")  
run_sql("SHOW TABLES LIKE 'hr_officer_permissions'")
print("\n--- Permissions seeded ---")
run_sql("SELECT officer_type, COUNT(*) as perm_count FROM hr_officer_permissions GROUP BY officer_type")

print("\n" + "="*60)
print(f"✅ PHASE A COMPLETE")
print(f"📦 DB Backup: /tmp/churn_db_backup_before_phases_{TS}.sql")
print(f"↩️  Rollback: docker exec -i {DB_CONTAINER} mysql -u{DB_USER} -p{DB_PASS} {DB_NAME} < /tmp/churn_db_backup_before_phases_{TS}.sql")
print("="*60)
print("\n👉 Next: python3 PHASE_B_hr_officer_types.py")
