"""
═══════════════════════════════════════════════════════════════════════
PHASE 1: DATABASE SCHEMA EXPANSION (IBM HR Analytics-grade)
═══════════════════════════════════════════════════════════════════════
Adds 16 new feature columns to users table + 2 new tables.

All changes are SAFE (use IF NOT EXISTS / try-except).
"""
import subprocess
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🗄️  PHASE 1: DATABASE SCHEMA EXPANSION")
print("="*70)

# Database connection details
DB_CMD = ['docker', 'exec', 'churn_mysql_v2', 'mysql', '-uroot', '-proot1234', 'churn_db_v2', '-e']

def run_sql(sql, label=""):
    """Run SQL via docker mysql client. Returns (success, output)"""
    try:
        result = subprocess.run(DB_CMD + [sql], capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            if label:
                print(f"   ✓ {label}")
            return True, result.stdout
        else:
            err = result.stderr.strip()
            # Skip "already exists" errors
            if 'Duplicate' in err or 'already exists' in err or 'exists' in err.lower():
                if label:
                    print(f"   ⏭️  {label} (already exists)")
                return True, "skipped"
            print(f"   ⚠️ {label or 'SQL'}: {err[:200]}")
            return False, err
    except Exception as e:
        print(f"   ❌ {label or 'SQL'}: {e}")
        return False, str(e)

# Backup database first
print(f"\n📦 Step 1: Backup database ...")
backup_file = f"/tmp/churn_db_backup_phase1_{TS}.sql"
try:
    with open(backup_file, 'w') as f:
        subprocess.run(['docker', 'exec', 'churn_mysql_v2', 'mysqldump', '-uroot', '-proot1234', 'churn_db_v2'],
                      stdout=f, timeout=60, check=True)
    print(f"   ✓ Backup saved: {backup_file}")
except Exception as e:
    print(f"   ⚠️ Backup warning: {e}")

# ═══════════════════════════════════════════════════════════════════
# 1. Add 16 new columns to users table (IBM HR Analytics-grade)
# ═══════════════════════════════════════════════════════════════════
print(f"\n📋 Step 2: Adding 16 new columns to 'users' table ...")

NEW_COLUMNS = [
    # Work Context (IBM top predictors)
    ("overtime_hours_monthly",     "DECIMAL(5,1) DEFAULT 0",              "Avg overtime hours per month"),
    ("distance_from_home_km",      "DECIMAL(5,1) DEFAULT NULL",           "Commute distance one-way"),
    ("commute_mode",               "ENUM('car','public','walk','remote','mixed') DEFAULT NULL", "How they commute"),
    ("business_travel",            "ENUM('none','rare','frequent') DEFAULT 'none'", "Business travel frequency"),
    
    # Career Trajectory (Workday 2025: #1 quit driver)
    ("years_since_last_promotion", "DECIMAL(4,2) DEFAULT NULL",           "Years since last promotion (NULL = never promoted)"),
    ("years_with_current_manager", "DECIMAL(4,2) DEFAULT NULL",           "Tenure with current manager"),
    ("num_companies_worked_before","INT DEFAULT 0",                       "Job hopping indicator"),
    ("training_hours_last_year",   "DECIMAL(6,1) DEFAULT 0",              "Training hours completed"),
    
    # Compensation (IBM top predictors)
    ("last_salary_hike_percent",   "DECIMAL(5,2) DEFAULT 0",              "% raise on last review"),
    ("months_since_last_raise",    "INT DEFAULT NULL",                    "Months since salary increased"),
    ("stock_options_level",        "TINYINT DEFAULT 0",                   "0=None, 1=Low, 2=Med, 3=High"),
    ("salary_market_position",     "ENUM('below','at','above','unknown') DEFAULT 'unknown'", "vs market band"),
    
    # Demographics (optional, IBM dataset)
    ("marital_status",             "ENUM('single','married','divorced','widowed','prefer_not_say') DEFAULT NULL", ""),
    ("education_level",            "ENUM('high_school','diploma','bachelor','master','phd') DEFAULT NULL", ""),
    
    # Engagement context
    ("job_level",                  "TINYINT DEFAULT 1",                   "1=Junior, 2=Mid, 3=Senior, 4=Lead, 5=Manager"),
    ("recognition_count_6m",       "INT DEFAULT 0",                       "Recognitions in last 6 months (auto-updated)"),
]

added = 0
skipped = 0
for col, dtype, comment in NEW_COLUMNS:
    sql = f"ALTER TABLE users ADD COLUMN {col} {dtype}"
    if comment:
        sql += f" COMMENT '{comment}'"
    sql += ";"
    success, output = run_sql(sql, f"users.{col}")
    if success and output != "skipped":
        added += 1
    elif output == "skipped":
        skipped += 1

print(f"\n   📊 Added: {added} new columns, Skipped: {skipped} existing")

# ═══════════════════════════════════════════════════════════════════
# 2. Create manager_360_inputs table
# ═══════════════════════════════════════════════════════════════════
print(f"\n📋 Step 3: Creating 'manager_360_inputs' table ...")

run_sql("""
CREATE TABLE IF NOT EXISTS manager_360_inputs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    institution_id INT NOT NULL,
    manager_id INT NOT NULL,
    assessment_id INT DEFAULT NULL COMMENT 'Linked self-assessment if any',
    
    -- A. Performance Metrics (1-5 scale)
    quality_of_work TINYINT DEFAULT 3 COMMENT '1-5 manager rating',
    goal_achievement_pct TINYINT DEFAULT 70 COMMENT '0-100 percent',
    skills_proficiency TINYINT DEFAULT 3,
    initiative_shown TINYINT DEFAULT 3,
    reliability_score TINYINT DEFAULT 3,
    
    -- B. Behavioral Indicators
    absences_last_30d TINYINT DEFAULT 0,
    late_arrivals_last_30d TINYINT DEFAULT 0,
    sick_leave_frequency ENUM('low','normal','high') DEFAULT 'normal',
    visible_disengagement BOOLEAN DEFAULT FALSE,
    conflict_incidents TINYINT DEFAULT 0,
    
    -- C. Compensation Context
    months_since_last_raise_obs INT DEFAULT NULL,
    last_bonus_amount DECIMAL(10,2) DEFAULT 0,
    recognition_count_6m_obs INT DEFAULT 0,
    salary_vs_market ENUM('below','at','above','unknown') DEFAULT 'unknown',
    
    -- D. Career Indicators
    months_since_last_promotion_obs INT DEFAULT NULL,
    training_hours_completed_obs DECIMAL(6,1) DEFAULT 0,
    internal_mobility_offered TINYINT DEFAULT 0 COMMENT 'count of opportunities last year',
    skills_gap_identified BOOLEAN DEFAULT FALSE,
    skills_gap_notes TEXT DEFAULT NULL,
    
    -- Manager notes
    manager_recommendation ENUM('retain_priority','retain_standard','monitor','high_risk','let_go') DEFAULT 'retain_standard',
    confidential_notes TEXT,
    
    -- Meta
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_emp (employee_id),
    INDEX idx_inst (institution_id),
    INDEX idx_mgr (manager_id),
    INDEX idx_assess (assessment_id),
    INDEX idx_recommendation (manager_recommendation),
    
    FOREIGN KEY (employee_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (manager_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;
""", "manager_360_inputs table")

# ═══════════════════════════════════════════════════════════════════
# 3. Create risk_score_history table (Peakon-style)
# ═══════════════════════════════════════════════════════════════════
print(f"\n📋 Step 4: Creating 'risk_score_history' table ...")

run_sql("""
CREATE TABLE IF NOT EXISTS risk_score_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    institution_id INT NOT NULL,
    
    -- Overall composite
    overall_risk_score DECIMAL(5,2) DEFAULT 0 COMMENT '0-100 churn probability',
    risk_level ENUM('low','medium','high','critical') DEFAULT 'low',
    
    -- 5-dimension decomposition (Peakon-style)
    engagement_risk DECIMAL(5,2) DEFAULT 0 COMMENT 'From self-assessment',
    performance_risk DECIMAL(5,2) DEFAULT 0 COMMENT 'From manager 360',
    compensation_risk DECIMAL(5,2) DEFAULT 0 COMMENT 'From salary data',
    career_risk DECIMAL(5,2) DEFAULT 0 COMMENT 'From career stagnation',
    behavioral_risk DECIMAL(5,2) DEFAULT 0 COMMENT 'From attendance/behavior',
    
    -- Top 3 SHAP-style drivers (JSON)
    top_drivers JSON DEFAULT NULL COMMENT '[{"factor":"...", "impact":+0.24}, ...]',
    
    -- Source data linkage
    assessment_id INT DEFAULT NULL,
    manager_360_id INT DEFAULT NULL,
    prediction_id INT DEFAULT NULL,
    
    -- Meta
    computed_by ENUM('auto','manual','ml') DEFAULT 'auto',
    computed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_emp_time (employee_id, computed_at),
    INDEX idx_risk (risk_level),
    INDEX idx_inst (institution_id),
    
    FOREIGN KEY (employee_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;
""", "risk_score_history table")

# ═══════════════════════════════════════════════════════════════════
# 4. Add new columns to employee_self_assessments for 20Q expansion
# ═══════════════════════════════════════════════════════════════════
print(f"\n📋 Step 5: Expanding 'employee_self_assessments' for 20Q ...")

NEW_ASSESSMENT_COLS = [
    # Purpose dimension (renamed/expanded)
    ("purpose_q1", "TINYINT DEFAULT NULL", "Purpose: meaningful work"),
    ("purpose_q2", "TINYINT DEFAULT NULL", "Purpose: contribution to mission"),
    # Clarity (new)
    ("clarity_q1", "TINYINT DEFAULT NULL", "Clarity: role expectations"),
    ("clarity_q2", "TINYINT DEFAULT NULL", "Clarity: priorities"),
    # Growth (3Q - new dimension critical per Workday 2025)
    ("growth_q1", "TINYINT DEFAULT NULL", "Growth: career path"),
    ("growth_q2", "TINYINT DEFAULT NULL", "Growth: learning opportunities"),
    ("growth_q3", "TINYINT DEFAULT NULL", "Growth: feedback on progress"),
    # Empowerment (3Q)
    ("empowerment_q1", "TINYINT DEFAULT NULL", "Empowerment: resources"),
    ("empowerment_q2", "TINYINT DEFAULT NULL", "Empowerment: autonomy"),
    ("empowerment_q3", "TINYINT DEFAULT NULL", "Empowerment: trust to decide"),
    # Connection (4Q)
    ("connection_q1", "TINYINT DEFAULT NULL", "Connection: belonging"),
    ("connection_q2", "TINYINT DEFAULT NULL", "Connection: manager cares"),
    ("connection_q3", "TINYINT DEFAULT NULL", "Connection: relationships"),
    ("connection_q4", "TINYINT DEFAULT NULL", "Connection: eNPS recommendation"),
    # Wellbeing (4Q)
    ("wellbeing_q1", "TINYINT DEFAULT NULL", "Wellbeing: manage stress"),
    ("wellbeing_q2", "TINYINT DEFAULT NULL", "Wellbeing: work-life balance"),
    ("wellbeing_q3", "TINYINT DEFAULT NULL", "Wellbeing: mental/physical"),
    ("wellbeing_q4", "TINYINT DEFAULT NULL", "Wellbeing: safe to express"),
    # Q12+ Extras
    ("respect_q1", "TINYINT DEFAULT NULL", "Gallup Q12+: treated with respect"),
    ("feedback_q1", "TINYINT DEFAULT NULL", "Gallup Q12+: meaningful feedback"),
    
    # Composite scores per dimension
    ("purpose_score", "DECIMAL(3,2) DEFAULT NULL", "Avg of purpose Qs"),
    ("clarity_score", "DECIMAL(3,2) DEFAULT NULL", "Avg of clarity Qs"),
    ("growth_score", "DECIMAL(3,2) DEFAULT NULL", "Avg of growth Qs"),
    ("empowerment_score", "DECIMAL(3,2) DEFAULT NULL", "Avg of empowerment Qs"),
    ("connection_score", "DECIMAL(3,2) DEFAULT NULL", "Avg of connection Qs"),
    ("wellbeing_score", "DECIMAL(3,2) DEFAULT NULL", "Avg of wellbeing Qs"),
    ("respect_feedback_score", "DECIMAL(3,2) DEFAULT NULL", "Avg of Q12+ extras"),
    
    # Open-ended (Microsoft Viva style)
    ("improvement_suggestion", "TEXT DEFAULT NULL", "What one thing would improve workplace?"),
    
    # Version tracking
    ("assessment_version", "VARCHAR(10) DEFAULT '2.0'", "Survey version (1.0=12Q, 2.0=20Q)"),
]

added_assessment = 0
for col, dtype, comment in NEW_ASSESSMENT_COLS:
    sql = f"ALTER TABLE employee_self_assessments ADD COLUMN {col} {dtype}"
    if comment:
        sql += f" COMMENT '{comment}'"
    sql += ";"
    success, output = run_sql(sql, f"assessment.{col}")
    if success and output != "skipped":
        added_assessment += 1

print(f"\n   📊 Added: {added_assessment} new assessment columns")

# ═══════════════════════════════════════════════════════════════════
# 5. Create unified view for prediction features
# ═══════════════════════════════════════════════════════════════════
print(f"\n📋 Step 6: Creating unified view 'vw_employee_full_profile' ...")

run_sql("""
DROP VIEW IF EXISTS vw_employee_full_profile;
""", "drop old view")

run_sql("""
CREATE VIEW vw_employee_full_profile AS
SELECT 
    u.id, u.full_name, u.email, u.employee_code, u.institution_id, u.department,
    u.role, u.salary, u.hire_date, u.gender, u.age,
    
    -- New IBM-grade features
    u.overtime_hours_monthly, u.distance_from_home_km, u.commute_mode,
    u.business_travel, u.years_since_last_promotion, u.years_with_current_manager,
    u.num_companies_worked_before, u.training_hours_last_year,
    u.last_salary_hike_percent, u.months_since_last_raise, u.stock_options_level,
    u.salary_market_position, u.marital_status, u.education_level,
    u.job_level, u.recognition_count_6m,
    
    -- Computed tenure
    TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years_at_company,
    TIMESTAMPDIFF(MONTH, u.hire_date, NOW()) AS months_at_company,
    
    -- Latest self-assessment scores
    (SELECT a.overall_score FROM employee_self_assessments a 
     WHERE a.user_id = u.id ORDER BY a.created_at DESC LIMIT 1) AS latest_self_score,
    (SELECT a.risk_level FROM employee_self_assessments a 
     WHERE a.user_id = u.id ORDER BY a.created_at DESC LIMIT 1) AS latest_self_risk,
    
    -- Latest manager 360
    (SELECT m360.quality_of_work FROM manager_360_inputs m360 
     WHERE m360.employee_id = u.id ORDER BY m360.created_at DESC LIMIT 1) AS latest_quality,
    (SELECT m360.goal_achievement_pct FROM manager_360_inputs m360 
     WHERE m360.employee_id = u.id ORDER BY m360.created_at DESC LIMIT 1) AS latest_goal_pct,
    (SELECT m360.manager_recommendation FROM manager_360_inputs m360 
     WHERE m360.employee_id = u.id ORDER BY m360.created_at DESC LIMIT 1) AS latest_mgr_recommendation,
    
    -- Latest risk
    (SELECT r.overall_risk_score FROM risk_score_history r 
     WHERE r.employee_id = u.id ORDER BY r.computed_at DESC LIMIT 1) AS latest_risk_score,
    (SELECT r.risk_level FROM risk_score_history r 
     WHERE r.employee_id = u.id ORDER BY r.computed_at DESC LIMIT 1) AS latest_risk_level
    
FROM users u;
""", "vw_employee_full_profile")

print("\n" + "="*70)
print("✅ PHASE 1 COMPLETE — Database schema upgraded")
print("="*70)
print(f"""
📊 Summary:
   • Added {added} columns to users (IBM-grade features)
   • Added {added_assessment} columns to employee_self_assessments
   • Created table: manager_360_inputs
   • Created table: risk_score_history
   • Created view: vw_employee_full_profile

📦 Backup: {backup_file}

🔄 Rollback if needed:
   docker exec -i churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 < {backup_file}

➡️  Next: Run 02_PHASE2_SELF_ASSESSMENT_20Q.py
""")
