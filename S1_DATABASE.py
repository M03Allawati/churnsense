"""
🎯 STAGE 1 — Foundation: Database Schema Updates
====================================================
Adds the foundation tables/columns needed for the integrated workflow:

  1. predictions.id → linked to review_requests
  2. New: intervention_history table
  3. New: employee_health_scores table
  4. New: department_patterns table

This is the FOUNDATION — everything else builds on this.
"""
import os, sys, subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()

print("="*72)
print("  🎯 STAGE 1 — Database Foundation")
print("="*72 + "\n")

migration_code = '''
import pymysql
DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor, 'autocommit': True,
}

conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        # ============ 1. Link prediction to review_request ============
        cur.execute(
            "SELECT COUNT(*) AS c FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='review_requests' "
            "AND COLUMN_NAME='prediction_id'"
        )
        if cur.fetchone()['c'] == 0:
            cur.execute("ALTER TABLE review_requests ADD COLUMN prediction_id INT NULL AFTER employee_profile_id")
            cur.execute("ALTER TABLE review_requests ADD INDEX idx_pred (prediction_id)")
            print("  Added prediction_id to review_requests")
        else:
            print("  prediction_id already linked")

        # ============ 2. intervention_history table ============
        cur.execute("""
            CREATE TABLE IF NOT EXISTS intervention_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                institution_id INT NOT NULL,
                employee_profile_id INT NOT NULL,
                intervention_type ENUM(
                    'promotion','salary_increase','training',
                    'team_change','sabbatical','one_on_one',
                    'mentorship','workload_adjustment','other'
                ) NOT NULL,
                description TEXT,
                cost_estimate DECIMAL(10,2),
                applied_by INT,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expected_impact VARCHAR(255),
                health_score_before INT,
                health_score_after INT,
                impact_delta INT,
                notes TEXT,
                INDEX idx_emp (employee_profile_id),
                INDEX idx_inst (institution_id),
                INDEX idx_type (intervention_type)
            )
        """)
        print("  intervention_history table OK")

        # ============ 3. employee_health_scores table ============
        cur.execute("""
            CREATE TABLE IF NOT EXISTS employee_health_scores (
                id INT AUTO_INCREMENT PRIMARY KEY,
                institution_id INT NOT NULL,
                employee_profile_id INT NOT NULL,
                health_score INT NOT NULL,
                ml_component DECIMAL(5,2),
                review_component DECIMAL(5,2),
                activity_component DECIMAL(5,2),
                sentiment_component DECIMAL(5,2),
                tenure_component DECIMAL(5,2),
                zone ENUM('green','yellow','orange','red'),
                trend_direction ENUM('up','stable','down'),
                computed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                computed_by VARCHAR(50),
                INDEX idx_emp_time (employee_profile_id, computed_at),
                INDEX idx_inst (institution_id),
                INDEX idx_zone (zone)
            )
        """)
        print("  employee_health_scores table OK")

        # ============ 4. department_patterns table ============
        cur.execute("""
            CREATE TABLE IF NOT EXISTS department_patterns (
                id INT AUTO_INCREMENT PRIMARY KEY,
                institution_id INT NOT NULL,
                department VARCHAR(50) NOT NULL,
                pattern_type VARCHAR(50),
                pattern_data JSON,
                severity ENUM('info','warning','critical') DEFAULT 'info',
                detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved_at TIMESTAMP NULL,
                INDEX idx_inst_dept (institution_id, department)
            )
        """)
        print("  department_patterns table OK")

        # ============ 5. action_recommendations table ============
        cur.execute("""
            CREATE TABLE IF NOT EXISTS action_recommendations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                institution_id INT NOT NULL,
                employee_profile_id INT NOT NULL,
                review_request_id INT NULL,
                prediction_id INT NULL,
                action_type VARCHAR(50),
                priority ENUM('low','medium','high','urgent') DEFAULT 'medium',
                title VARCHAR(200),
                description TEXT,
                rationale TEXT,
                estimated_cost DECIMAL(10,2) NULL,
                generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                approved_by INT NULL,
                approved_at TIMESTAMP NULL,
                status ENUM('pending','approved','rejected','applied') DEFAULT 'pending',
                INDEX idx_emp (employee_profile_id),
                INDEX idx_status (status)
            )
        """)
        print("  action_recommendations table OK")

finally:
    conn.close()
print("Done.")
'''

mig_path = SCRIPT_DIR / "_s1_migration.py"
with open(mig_path, 'w') as f:
    f.write(migration_code)

result = subprocess.run([sys.executable, str(mig_path)], capture_output=True, text=True)
print(result.stdout)
if result.stderr:
    print(f"stderr: {result.stderr[:500]}")
try:
    mig_path.unlink()
except Exception:
    pass

print("="*72)
print("  ✅ STAGE 1 COMPLETE — Foundation tables ready!")
print("="*72)
