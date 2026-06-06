"""
═══════════════════════════════════════════════════════════════
STEP 2: DATABASE WORKFLOW TABLES
═══════════════════════════════════════════════════════════════
Adds:
  - workflow_status column to employee_self_assessments
  - assessment_reviews table (dept head reviews)
  - notifications table (in-app notifications)
"""
import subprocess

print("="*70)
print("🗄️  STEP 2: DATABASE WORKFLOW TABLES")
print("="*70)

def db_run(sql, label):
    result = subprocess.run([
        "docker", "exec", "-i", "churn_mysql_v2", "mysql",
        "-uroot", "-proot1234", "churn_db_v2"
    ], input=sql, capture_output=True, text=True, timeout=15)
    if result.returncode == 0:
        print(f"   ✅ {label}")
        if result.stdout.strip():
            for line in result.stdout.strip().split('\n')[:5]:
                print(f"      {line}")
    else:
        err = result.stderr.strip()
        if 'already exists' in err.lower() or 'duplicate' in err.lower():
            print(f"   ℹ️  {label} (already exists)")
        else:
            print(f"   ⚠️ {label}: {err[:100]}")
    return result.returncode == 0

print("\n[1/4] Adding workflow_status to employee_self_assessments ...")
db_run("""
ALTER TABLE employee_self_assessments 
ADD COLUMN workflow_status ENUM('submitted','reviewed_by_dept','predicted','action_taken','closed') 
DEFAULT 'submitted' AFTER risk_level;
""", "workflow_status column")

db_run("""
ALTER TABLE employee_self_assessments 
ADD COLUMN reviewed_by_dept_at DATETIME NULL,
ADD COLUMN reviewed_by_dept_id INT NULL,
ADD COLUMN predicted_at DATETIME NULL,
ADD COLUMN prediction_id INT NULL,
ADD COLUMN action_taken_at DATETIME NULL,
ADD COLUMN action_taken_by INT NULL;
""", "workflow timestamp columns")

print("\n[2/4] Creating assessment_reviews table ...")
db_run("""
CREATE TABLE IF NOT EXISTS assessment_reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    assessment_id INT NOT NULL,
    employee_id INT NOT NULL,
    reviewer_id INT NOT NULL,
    reviewer_role VARCHAR(50),
    performance_rating INT NOT NULL,
    productivity_score INT,
    teamwork_score INT,
    initiative_score INT,
    manager_notes TEXT,
    flag_for_hr BOOLEAN DEFAULT FALSE,
    flag_reason TEXT,
    reviewed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_inst_emp (institution_id, employee_id),
    INDEX idx_assessment (assessment_id)
)
""", "assessment_reviews table")

print("\n[3/4] Creating notifications table ...")
db_run("""
CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    recipient_id INT NOT NULL,
    notification_type ENUM('assessment_due','assessment_submitted','review_ready','prediction_ready','decision_needed','action_assigned','general') NOT NULL,
    title VARCHAR(200) NOT NULL,
    message TEXT,
    related_employee_id INT,
    related_url VARCHAR(255),
    is_read BOOLEAN DEFAULT FALSE,
    priority ENUM('low','medium','high','urgent') DEFAULT 'medium',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    read_at DATETIME NULL,
    INDEX idx_recipient_unread (recipient_id, is_read),
    INDEX idx_inst (institution_id)
)
""", "notifications table")

print("\n[4/4] Verifying tables ...")
result = subprocess.run([
    "docker", "exec", "-i", "churn_mysql_v2", "mysql",
    "-uroot", "-proot1234", "churn_db_v2", "-e",
    """
    SHOW TABLES LIKE 'assessment_reviews';
    SHOW TABLES LIKE 'notifications';
    SHOW COLUMNS FROM employee_self_assessments LIKE 'workflow_status';
    """
], capture_output=True, text=True)
print(result.stdout)

print("\n" + "="*70)
print("✅ STEP 2 COMPLETE")
print("="*70)
print("""
Database is ready for workflow.

👉 Next: python3 STEP3_ROUTES_APIS.py
""")

