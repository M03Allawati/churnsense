"""
═══════════════════════════════════════════════════════════════════════
PHASE 5: SEED TEST DATA
═══════════════════════════════════════════════════════════════════════
Populates new fields for test institution staff so the new system has
realistic data to display.
"""
import subprocess
from datetime import datetime
import random

TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🌱 PHASE 5: Seed Test Data")
print("="*70)

DB_CMD = ['docker', 'exec', 'churn_mysql_v2', 'mysql', '-uroot', '-proot1234', 'churn_db_v2', '-e']

def run_sql(sql, label=""):
    try:
        result = subprocess.run(DB_CMD + [sql], capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            if label:
                print(f"   ✓ {label}")
            return True, result.stdout
        else:
            print(f"   ⚠️ {label}: {result.stderr.strip()[:150]}")
            return False, result.stderr
    except Exception as e:
        print(f"   ❌ {label}: {e}")
        return False, str(e)

TEST_INST_ID = 38

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Populate new user fields with realistic values
# ═══════════════════════════════════════════════════════════════════
print(f"\n[1/3] Populating new user fields for test institution {TEST_INST_ID} ...")

# Get list of staff
import json
result = subprocess.run(
    DB_CMD + [f"SELECT id, full_name, role, hire_date FROM users WHERE institution_id={TEST_INST_ID};"],
    capture_output=True, text=True
)
print(f"   Found staff in test institution")

# Sample realistic distributions
UPDATE_SQL = f"""
UPDATE users SET
    overtime_hours_monthly = ROUND(RAND() * 30, 1),
    distance_from_home_km = ROUND(5 + RAND() * 30, 1),
    commute_mode = ELT(FLOOR(1 + RAND() * 5), 'car', 'public', 'walk', 'remote', 'mixed'),
    business_travel = ELT(FLOOR(1 + RAND() * 3), 'none', 'rare', 'frequent'),
    years_since_last_promotion = ROUND(RAND() * 4, 2),
    years_with_current_manager = ROUND(0.5 + RAND() * 3, 2),
    num_companies_worked_before = FLOOR(RAND() * 4),
    training_hours_last_year = ROUND(RAND() * 60, 1),
    last_salary_hike_percent = ROUND(RAND() * 15, 2),
    months_since_last_raise = FLOOR(6 + RAND() * 24),
    stock_options_level = FLOOR(RAND() * 4),
    salary_market_position = ELT(FLOOR(1 + RAND() * 4), 'below', 'at', 'above', 'unknown'),
    education_level = ELT(FLOOR(1 + RAND() * 5), 'high_school', 'diploma', 'bachelor', 'master', 'phd'),
    job_level = FLOOR(1 + RAND() * 5),
    recognition_count_6m = FLOOR(RAND() * 5)
WHERE institution_id={TEST_INST_ID}
  AND role IN ('staff_member', 'dept_head', 'hr_officer');
"""

run_sql(UPDATE_SQL, "Populated new user fields")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Seed manager 360 inputs for staff
# ═══════════════════════════════════════════════════════════════════
print(f"\n[2/3] Seeding manager 360 inputs ...")

SEED_MGR360 = f"""
INSERT INTO manager_360_inputs (
    employee_id, institution_id, manager_id,
    quality_of_work, goal_achievement_pct, skills_proficiency,
    initiative_shown, reliability_score,
    absences_last_30d, late_arrivals_last_30d, sick_leave_frequency,
    visible_disengagement, conflict_incidents,
    months_since_last_raise_obs, last_bonus_amount,
    recognition_count_6m_obs, salary_vs_market,
    months_since_last_promotion_obs, training_hours_completed_obs,
    internal_mobility_offered, skills_gap_identified,
    manager_recommendation, confidential_notes,
    created_at
)
SELECT 
    u.id AS employee_id,
    u.institution_id,
    (SELECT id FROM users WHERE institution_id={TEST_INST_ID} AND role='hr_head' LIMIT 1) AS manager_id,
    FLOOR(2 + RAND() * 4) AS quality,
    FLOOR(50 + RAND() * 50) AS goal_pct,
    FLOOR(2 + RAND() * 4) AS skills,
    FLOOR(2 + RAND() * 4) AS initiative,
    FLOOR(2 + RAND() * 4) AS reliability,
    FLOOR(RAND() * 5) AS absences,
    FLOOR(RAND() * 5) AS lates,
    ELT(FLOOR(1 + RAND() * 3), 'low', 'normal', 'high') AS sick,
    IF(RAND() < 0.3, 1, 0) AS disengaged,
    FLOOR(RAND() * 3) AS conflicts,
    FLOOR(6 + RAND() * 30) AS mths_raise,
    ROUND(RAND() * 1000, 2) AS bonus,
    FLOOR(RAND() * 5) AS recognitions,
    ELT(FLOOR(1 + RAND() * 4), 'below', 'at', 'above', 'unknown') AS market,
    FLOOR(6 + RAND() * 36) AS mths_promo,
    ROUND(RAND() * 50, 1) AS train,
    FLOOR(RAND() * 4) AS mobility,
    IF(RAND() < 0.4, 1, 0) AS skills_gap,
    ELT(FLOOR(1 + RAND() * 5), 'retain_priority', 'retain_standard', 'monitor', 'high_risk', 'let_go') AS recommendation,
    CONCAT('Seeded test data for ', u.full_name) AS notes,
    DATE_SUB(NOW(), INTERVAL FLOOR(RAND() * 30) DAY) AS created
FROM users u
WHERE u.institution_id={TEST_INST_ID}
  AND u.role IN ('staff_member')
LIMIT 25;
"""

run_sql(SEED_MGR360, "Seeded ~25 manager 360 inputs")

# ═══════════════════════════════════════════════════════════════════
# STEP 3: Verify counts
# ═══════════════════════════════════════════════════════════════════
print(f"\n[3/3] Verifying seed data ...")

queries = [
    (f"SELECT COUNT(*) AS c FROM users WHERE institution_id={TEST_INST_ID} AND overtime_hours_monthly IS NOT NULL;", "Users with new fields"),
    (f"SELECT COUNT(*) AS c FROM manager_360_inputs WHERE institution_id={TEST_INST_ID};", "Manager 360 records"),
    (f"SELECT manager_recommendation, COUNT(*) AS c FROM manager_360_inputs WHERE institution_id={TEST_INST_ID} GROUP BY manager_recommendation;", "Recommendation distribution"),
]

for sql, label in queries:
    result = subprocess.run(DB_CMD + [sql], capture_output=True, text=True, timeout=30)
    if result.returncode == 0:
        print(f"\n   📊 {label}:")
        for line in result.stdout.strip().split('\n')[:10]:
            print(f"      {line}")

print("\n" + "="*70)
print("✅ PHASE 5 COMPLETE — Test data seeded")
print("="*70)
print(f"""
📊 Seeded data ready for:
   • Test institution: {TEST_INST_ID}
   • ~36 users with new IBM-grade fields
   • ~25 manager 360 input records
   • Random but realistic distributions

🧪 NEXT STEPS:
1. Restart Flask:
     lsof -ti:5002 | xargs kill -9 2>/dev/null
     nohup python3 app.py > /tmp/flask.log 2>&1 < /dev/null & disown

2. Test as different users:
   • staff_com_1@testinst.om → Submit new 20Q self-assessment
   • head_cs@testinst.om → Open Manager 360°, assess team
   • hrhead@testinst.om → View institution-wide 360 hub
   
3. Visit /risk-profile/<employee_id> to see 5-dim breakdown

   All passwords: Demo@2026
""")
