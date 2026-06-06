"""
═══════════════════════════════════════════════════════════════════════
PHASE 1: DATABASE AUDIT + INTEGRITY LAYER
═══════════════════════════════════════════════════════════════════════
Adds:
  - audit_log table (every sensitive action)
  - security_incidents table (privilege escalation attempts, anomalies)
  - bias_flags table (statistical bias detections)
  - approval_chain table (two-eyes principle for let_go)
  - Hash columns + frozen flag in existing tables
  - workflow_status enum expansion
"""
import subprocess
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("="*70)
print("🗄️  PHASE 1: DB Audit + Integrity Layer")
print("="*70)

DB_CMD = ['docker', 'exec', 'churn_mysql_v2', 'mysql', '-uroot', '-proot1234', 'churn_db_v2', '-e']

def run_sql(sql, label=""):
    try:
        r = subprocess.run(DB_CMD + [sql], capture_output=True, text=True, timeout=30)
        if r.returncode == 0:
            print(f"   ✓ {label}")
            return True
        err = r.stderr.strip()
        if 'Duplicate' in err or 'exists' in err.lower():
            print(f"   ⏭️  {label} (exists)")
            return True
        print(f"   ⚠️ {label}: {err[:150]}")
        return False
    except Exception as e:
        print(f"   ❌ {label}: {e}")
        return False

# Backup
print(f"\n📦 Backup DB ...")
try:
    with open(f'/tmp/churn_db_backup_strict1_{TS}.sql', 'w') as f:
        subprocess.run(['docker', 'exec', 'churn_mysql_v2', 'mysqldump', '-uroot', '-proot1234', 'churn_db_v2'],
                      stdout=f, timeout=60, check=True)
    print(f"   ✓ /tmp/churn_db_backup_strict1_{TS}.sql")
except Exception as e:
    print(f"   ⚠️ {e}")

# ═══════════════════════════════════════════════════════════════════
# Table 1: Master Audit Log
# ═══════════════════════════════════════════════════════════════════
print(f"\n[1/8] Creating audit_log ...")
run_sql("""
CREATE TABLE IF NOT EXISTS audit_log (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT,
    actor_user_id INT NOT NULL COMMENT 'Who did the action',
    actor_role VARCHAR(50),
    action_type ENUM(
        'self_assessment_submit',
        'self_assessment_view',
        'quick_review_submit',
        'quick_review_view',
        'mgr360_submit',
        'mgr360_view',
        'mgr360_update',
        'ml_prediction_run',
        'hr_decision',
        'user_create','user_edit','user_delete',
        'login','logout','login_failed',
        'permission_denied',
        'data_export',
        'sensitive_view'
    ) NOT NULL,
    target_employee_id INT COMMENT 'Subject of the action',
    target_resource VARCHAR(100) COMMENT 'e.g., assessment:123 or user:45',
    ip_address VARCHAR(45),
    user_agent VARCHAR(255),
    request_url VARCHAR(500),
    metadata JSON COMMENT 'Action-specific details',
    risk_level ENUM('info','low','medium','high','critical') DEFAULT 'info',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_actor (actor_user_id, created_at),
    INDEX idx_target (target_employee_id, created_at),
    INDEX idx_action (action_type, created_at),
    INDEX idx_risk (risk_level, created_at)
) ENGINE=InnoDB;
""", "audit_log")

# ═══════════════════════════════════════════════════════════════════
# Table 2: Security Incidents
# ═══════════════════════════════════════════════════════════════════
print(f"\n[2/8] Creating security_incidents ...")
run_sql("""
CREATE TABLE IF NOT EXISTS security_incidents (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT,
    actor_user_id INT,
    incident_type ENUM(
        'privilege_escalation_attempt',
        'cross_dept_access_attempt',
        'rapid_submission',
        'identical_pattern_submission',
        'self_data_tampering',
        'frozen_record_edit_attempt',
        'suspicious_login',
        'bias_pattern_detected',
        'collusion_suspected',
        'role_mismatch_request'
    ) NOT NULL,
    severity ENUM('low','medium','high','critical') DEFAULT 'medium',
    description TEXT,
    target_resource VARCHAR(200),
    ip_address VARCHAR(45),
    metadata JSON,
    status ENUM('open','investigating','resolved','false_positive') DEFAULT 'open',
    reviewed_by INT,
    reviewed_at DATETIME,
    reviewer_notes TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_actor (actor_user_id),
    INDEX idx_severity (severity, status),
    INDEX idx_status (status, created_at)
) ENGINE=InnoDB;
""", "security_incidents")

# ═══════════════════════════════════════════════════════════════════
# Table 3: Bias Flags (statistical detection)
# ═══════════════════════════════════════════════════════════════════
print(f"\n[3/8] Creating bias_flags ...")
run_sql("""
CREATE TABLE IF NOT EXISTS bias_flags (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    flagged_user_id INT NOT NULL COMMENT 'The manager being flagged',
    bias_type ENUM(
        'low_rating_outlier',
        'high_let_go_rate',
        'gender_disparity',
        'department_skew',
        'rapid_negative_ratings',
        'consistent_extremes'
    ) NOT NULL,
    target_group VARCHAR(100) COMMENT 'e.g., gender:female or dept:CS',
    metric_value DECIMAL(10,4),
    threshold_value DECIMAL(10,4),
    sample_size INT,
    period_start DATE,
    period_end DATE,
    severity ENUM('low','medium','high') DEFAULT 'medium',
    status ENUM('new','reviewed','dismissed','action_taken') DEFAULT 'new',
    reviewed_by INT,
    reviewed_at DATETIME,
    notes TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_flagged (flagged_user_id, status),
    INDEX idx_inst (institution_id, severity)
) ENGINE=InnoDB;
""", "bias_flags")

# ═══════════════════════════════════════════════════════════════════
# Table 4: Approval Chain (two-eyes principle)
# ═══════════════════════════════════════════════════════════════════
print(f"\n[4/8] Creating approval_chain ...")
run_sql("""
CREATE TABLE IF NOT EXISTS approval_chain (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    employee_id INT NOT NULL COMMENT 'Subject employee',
    decision_type ENUM('let_go','demotion','high_risk_action','salary_cut','transfer') NOT NULL,
    initiated_by INT NOT NULL COMMENT 'Manager who initiated',
    manager_360_id INT COMMENT 'Source 360 record',
    initiator_reason TEXT NOT NULL,
    
    -- Two-eyes: HR Head approval
    hr_head_approver_id INT,
    hr_head_decision ENUM('pending','approved','rejected','needs_more_info') DEFAULT 'pending',
    hr_head_notes TEXT,
    hr_head_decided_at DATETIME,
    
    -- Optional: Institution Manager final approval
    inst_mgr_approver_id INT,
    inst_mgr_decision ENUM('pending','approved','rejected') DEFAULT 'pending',
    inst_mgr_decided_at DATETIME,
    
    -- Final state
    final_status ENUM('pending','approved','rejected','cancelled') DEFAULT 'pending',
    cooling_period_ends DATE COMMENT '30-day cooling for let_go',
    
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_emp (employee_id),
    INDEX idx_status (final_status, created_at),
    INDEX idx_initiator (initiated_by)
) ENGINE=InnoDB;
""", "approval_chain")

# ═══════════════════════════════════════════════════════════════════
# Add columns to employee_self_assessments
# ═══════════════════════════════════════════════════════════════════
print(f"\n[5/8] Adding integrity columns to employee_self_assessments ...")
new_cols_assess = [
    ("content_hash", "VARCHAR(64) DEFAULT NULL", "SHA256 of submitted answers"),
    ("submission_duration_seconds", "INT DEFAULT NULL", "How long staff took to fill"),
    ("submission_ip", "VARCHAR(45) DEFAULT NULL", "IP at submission"),
    ("is_frozen", "BOOLEAN DEFAULT FALSE", "Locked from further edits"),
    ("frozen_at", "DATETIME DEFAULT NULL", "When locked"),
    ("frozen_reason", "VARCHAR(255) DEFAULT NULL", "Why locked"),
    ("anomaly_score", "DECIMAL(3,2) DEFAULT 0", "0-1 cheat suspicion score"),
    ("anomaly_flags", "JSON DEFAULT NULL", "Specific flags found"),
    ("linked_360_id", "INT DEFAULT NULL", "FK to manager_360 if linked"),
    ("quick_review_decision", "ENUM('agree','concerned','disagree') DEFAULT NULL", "Quick approval decision"),
    ("quick_review_notes", "TEXT DEFAULT NULL", ""),
    ("quick_reviewed_by", "INT DEFAULT NULL", ""),
    ("quick_reviewed_at", "DATETIME DEFAULT NULL", ""),
]
for col, dtype, comment in new_cols_assess:
    sql = f"ALTER TABLE employee_self_assessments ADD COLUMN {col} {dtype}"
    if comment:
        sql += f" COMMENT '{comment}'"
    run_sql(sql, f"assess.{col}")

# Expand workflow_status enum to include new states
print(f"\n[6/8] Expanding workflow_status enum ...")
run_sql("""
ALTER TABLE employee_self_assessments 
MODIFY COLUMN workflow_status ENUM(
    'draft','submitted','quick_reviewed','deep_360_required',
    'predicted','escalated','decided','frozen','rejected'
) DEFAULT 'draft';
""", "workflow_status enum expanded")

# ═══════════════════════════════════════════════════════════════════
# Add columns to manager_360_inputs
# ═══════════════════════════════════════════════════════════════════
print(f"\n[7/8] Adding integrity columns to manager_360_inputs ...")
new_cols_360 = [
    ("content_hash", "VARCHAR(64) DEFAULT NULL", "SHA256 of submitted values"),
    ("submission_ip", "VARCHAR(45) DEFAULT NULL", ""),
    ("is_frozen", "BOOLEAN DEFAULT FALSE", "Cannot be edited"),
    ("frozen_at", "DATETIME DEFAULT NULL", ""),
    ("frozen_reason", "VARCHAR(255) DEFAULT NULL", ""),
    ("anomaly_score", "DECIMAL(3,2) DEFAULT 0", ""),
    ("anomaly_flags", "JSON DEFAULT NULL", ""),
    ("review_cycle", "VARCHAR(10) DEFAULT NULL", "e.g., 2026-Q2"),
    ("approval_chain_id", "INT DEFAULT NULL", "FK if let_go required approval"),
]
for col, dtype, comment in new_cols_360:
    sql = f"ALTER TABLE manager_360_inputs ADD COLUMN {col} {dtype}"
    if comment:
        sql += f" COMMENT '{comment}'"
    run_sql(sql, f"mgr360.{col}")

# ═══════════════════════════════════════════════════════════════════
# Add submission throttle table (rate limiting)
# ═══════════════════════════════════════════════════════════════════
print(f"\n[8/8] Creating submission_throttle for rate limiting ...")
run_sql("""
CREATE TABLE IF NOT EXISTS submission_throttle (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    action_type VARCHAR(50) NOT NULL,
    last_submission_at DATETIME NOT NULL,
    submission_count_24h INT DEFAULT 1,
    UNIQUE KEY uniq_user_action (user_id, action_type),
    INDEX idx_recent (last_submission_at)
) ENGINE=InnoDB;
""", "submission_throttle")

print("\n" + "="*70)
print("✅ PHASE 1 COMPLETE — DB Audit Layer Ready")
print("="*70)
print(f"""
📊 Created:
   ✓ audit_log              - Full action audit trail
   ✓ security_incidents     - Privilege/anomaly tracking
   ✓ bias_flags             - Statistical bias detection
   ✓ approval_chain         - Two-eyes principle for let_go
   ✓ submission_throttle    - Rate limiting

📊 Modified:
   ✓ employee_self_assessments  → +13 integrity columns
   ✓ manager_360_inputs         → +9 integrity columns
   ✓ workflow_status enum       → expanded (9 states)

📦 Backup: /tmp/churn_db_backup_strict1_{TS}.sql

➡️  Next: 02_CHEAT_DETECTION_ENGINE.py
""")
