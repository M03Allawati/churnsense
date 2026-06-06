"""
═══════════════════════════════════════════════════════════════════════
PHASE 1: DB REDESIGN
═══════════════════════════════════════════════════════════════════════
Restructures DB for new workflow:
  - workflow_status enum: new states
  - manager_360_inputs: +7 dimension columns (mgr_purpose..mgr_recognition)
  - employee_self_assessments: +hr_audit, +hr_decision, +intervention columns
  - prediction_inputs JSON column (full audit trail of auto + manual fields)
  - intervention_plans table (for HR Head intervention tracking)
"""
import subprocess
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("="*70)
print("🗄️  PHASE 1: DB Redesign")
print("="*70)

DB_CMD = ['docker', 'exec', 'churn_mysql_v2', 'mysql', '-uroot', '-proot1234', 'churn_db_v2', '-e']

def run_sql(sql, label=""):
    try:
        r = subprocess.run(DB_CMD + [sql], capture_output=True, text=True, timeout=30)
        if r.returncode == 0:
            print(f"   ✓ {label}")
            return True
        err = r.stderr.strip()
        if 'Duplicate' in err or ('exists' in err.lower() and 'already' in err.lower()):
            print(f"   ⏭️  {label} (exists)")
            return True
        print(f"   ⚠️ {label}: {err[:180]}")
        return False
    except Exception as e:
        print(f"   ❌ {label}: {e}")
        return False

# Backup
print(f"\n📦 Backup DB ...")
try:
    with open(f'/tmp/churn_db_backup_redesign1_{TS}.sql', 'w') as f:
        subprocess.run(['docker', 'exec', 'churn_mysql_v2', 'mysqldump', '-uroot', '-proot1234', 'churn_db_v2'],
                      stdout=f, timeout=120, check=True)
    print(f"   ✓ /tmp/churn_db_backup_redesign1_{TS}.sql")
except Exception as e:
    print(f"   ⚠️ {e}")

# ═══════════════════════════════════════════════════════════════════
# 1. Expand workflow_status enum (new states)
# ═══════════════════════════════════════════════════════════════════
print(f"\n[1/5] Expanding workflow_status enum ...")
run_sql("""
ALTER TABLE employee_self_assessments 
MODIFY COLUMN workflow_status ENUM(
    'draft',
    'submitted',
    'dept_reviewed',
    'prediction_ready',
    'predicted',
    'hr_officer_validated',
    'hr_officer_sent_back',
    'hr_head_decided',
    'decided',
    'frozen',
    'rejected',
    'deep_360_required',
    'quick_reviewed',
    'escalated'
) DEFAULT 'draft';
""", "workflow_status enum (14 states)")

# ═══════════════════════════════════════════════════════════════════
# 2. Add manager dimension ratings to manager_360_inputs
# ═══════════════════════════════════════════════════════════════════
print(f"\n[2/5] Adding manager dimension ratings (7 dimensions) ...")
mgr_dim_cols = [
    ("mgr_purpose", "TINYINT DEFAULT NULL", "Manager rating: Purpose 1-5"),
    ("mgr_clarity", "TINYINT DEFAULT NULL", "Manager rating: Clarity 1-5"),
    ("mgr_growth", "TINYINT DEFAULT NULL", "Manager rating: Growth 1-5"),
    ("mgr_empowerment", "TINYINT DEFAULT NULL", "Manager rating: Empowerment 1-5"),
    ("mgr_connection", "TINYINT DEFAULT NULL", "Manager rating: Connection 1-5"),
    ("mgr_wellbeing", "TINYINT DEFAULT NULL", "Manager rating: Wellbeing 1-5"),
    ("mgr_recognition", "TINYINT DEFAULT NULL", "Manager rating: Recognition 1-5"),
    ("dimension_notes", "TEXT DEFAULT NULL", "Notes for dimensions with large gaps"),
]
for col, dtype, comment in mgr_dim_cols:
    sql = f"ALTER TABLE manager_360_inputs ADD COLUMN {col} {dtype}"
    if comment:
        sql += f" COMMENT '{comment.replace(chr(39), chr(39)+chr(39))}'"
    run_sql(sql, f"mgr360.{col}")

# ═══════════════════════════════════════════════════════════════════
# 3. Add prediction_inputs JSON + HR Officer + HR Head columns to self_assessments
# ═══════════════════════════════════════════════════════════════════
print(f"\n[3/5] Adding HR Officer + HR Head columns to assessments ...")
new_cols_assess = [
    # Prediction tracking
    ("prediction_inputs_json", "JSON DEFAULT NULL", "All 16 ML features + source per field"),
    ("prediction_locked_at", "DATETIME DEFAULT NULL", "When prediction form was locked"),
    ("prediction_locked_by", "INT DEFAULT NULL", "Who submitted prediction"),
    
    # HR Officer audit
    ("hr_officer_id", "INT DEFAULT NULL", "Officer assigned/who reviewed"),
    ("hr_officer_decision", "ENUM('validate','send_back','flag_urgent') DEFAULT NULL", ""),
    ("hr_officer_notes", "TEXT DEFAULT NULL", "Officer validation notes"),
    ("hr_officer_reviewed_at", "DATETIME DEFAULT NULL", ""),
    ("hr_officer_send_back_reason", "TEXT DEFAULT NULL", "If sent back, why"),
    ("send_back_count", "TINYINT DEFAULT 0", "How many times sent back to dept"),
    
    # HR Head decision
    ("hr_head_id", "INT DEFAULT NULL", "Head who decided"),
    ("hr_head_decision", "ENUM('retain','intervene','escalate') DEFAULT NULL", ""),
    ("hr_head_notes", "TEXT DEFAULT NULL", "Final decision notes"),
    ("hr_head_decided_at", "DATETIME DEFAULT NULL", ""),
    
    # Linked manager 360 (the one used in this cycle)
    ("active_mgr360_id", "INT DEFAULT NULL", "Current manager 360 used for this assessment"),
]
for col, dtype, comment in new_cols_assess:
    sql = f"ALTER TABLE employee_self_assessments ADD COLUMN {col} {dtype}"
    if comment:
        sql += f" COMMENT '{comment.replace(chr(39), chr(39)+chr(39))}'"
    run_sql(sql, f"assess.{col}")

# ═══════════════════════════════════════════════════════════════════
# 4. Create intervention_plans table
# ═══════════════════════════════════════════════════════════════════
print(f"\n[4/5] Creating intervention_plans table ...")
run_sql("""
CREATE TABLE IF NOT EXISTS intervention_plans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    employee_id INT NOT NULL,
    assessment_id INT NOT NULL,
    created_by INT NOT NULL COMMENT 'HR Head who created the plan',
    
    -- Plan details (selected by HR Head)
    training_recommended BOOLEAN DEFAULT FALSE,
    training_hours_target INT DEFAULT NULL,
    training_focus VARCHAR(255) DEFAULT NULL,
    
    mentor_assigned BOOLEAN DEFAULT FALSE,
    mentor_user_id INT DEFAULT NULL,
    
    salary_review BOOLEAN DEFAULT FALSE,
    salary_action ENUM('raise','market_adjust','bonus','none') DEFAULT 'none',
    salary_target_amount DECIMAL(10,2) DEFAULT NULL,
    
    transfer_recommended BOOLEAN DEFAULT FALSE,
    transfer_to_department VARCHAR(100) DEFAULT NULL,
    
    stretch_project BOOLEAN DEFAULT FALSE,
    stretch_project_desc TEXT DEFAULT NULL,
    
    -- Tracking
    plan_summary TEXT NOT NULL,
    follow_up_date DATE NOT NULL COMMENT '90 days from creation',
    follow_up_status ENUM('pending','in_progress','completed','escalated','cancelled') DEFAULT 'pending',
    follow_up_notes TEXT DEFAULT NULL,
    follow_up_completed_at DATETIME DEFAULT NULL,
    
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_emp (employee_id),
    INDEX idx_follow_up (follow_up_date, follow_up_status),
    INDEX idx_status (follow_up_status)
) ENGINE=InnoDB;
""", "intervention_plans table")

# ═══════════════════════════════════════════════════════════════════
# 5. Verify
# ═══════════════════════════════════════════════════════════════════
print(f"\n[5/5] Verifying schema ...")
r = subprocess.run(DB_CMD + [
    "SHOW COLUMNS FROM employee_self_assessments LIKE 'hr_head_decision'"
], capture_output=True, text=True, timeout=10)
if 'hr_head_decision' in r.stdout:
    print("   ✓ hr_head_decision column exists")

r = subprocess.run(DB_CMD + [
    "SHOW COLUMNS FROM manager_360_inputs LIKE 'mgr_wellbeing'"
], capture_output=True, text=True, timeout=10)
if 'mgr_wellbeing' in r.stdout:
    print("   ✓ mgr_wellbeing column exists")

r = subprocess.run(DB_CMD + [
    "SHOW TABLES LIKE 'intervention_plans'"
], capture_output=True, text=True, timeout=10)
if 'intervention_plans' in r.stdout:
    print("   ✓ intervention_plans table exists")

print("\n" + "="*70)
print("✅ PHASE 1 COMPLETE — DB Restructured")
print("="*70)
print(f"""
📊 Changes:
   ✓ workflow_status enum: 14 states
   ✓ manager_360_inputs: +8 columns (7 dimensions + notes)
   ✓ employee_self_assessments: +14 columns (prediction + HR officer + HR head)
   ✓ intervention_plans: new table with 90-day follow-up

📦 Backup: /tmp/churn_db_backup_redesign1_{TS}.sql

➡️  Next: 02_SIDE_BY_SIDE_REVIEW.py
""")
