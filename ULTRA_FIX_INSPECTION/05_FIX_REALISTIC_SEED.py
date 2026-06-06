"""
═══════════════════════════════════════════════════════════════════════
FIX 5: REALISTIC CORRELATED SEED DATA
═══════════════════════════════════════════════════════════════════════
Problem: Previous seed used pure RAND() which created illogical combos:
  - Quality 5/5 + Reliability 2/5
  - "let_go" recommendation for great performers
  - Bonus 243.25 OMR for "high_risk" employee

Solution: Logical correlated seeding based on persona archetypes.
"""
import subprocess
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🌱 FIX 5: Realistic Correlated Seed Data")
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
# STEP 1: Clean previous random 360 data for test institution
# ═══════════════════════════════════════════════════════════════════
print(f"\n[1/3] Clearing previous random seed data for test institution {TEST_INST_ID} ...")
run_sql(f"DELETE FROM manager_360_inputs WHERE institution_id={TEST_INST_ID};", "Cleared old 360 inputs")
run_sql(f"DELETE FROM risk_score_history WHERE institution_id={TEST_INST_ID};", "Cleared old risk history")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Seed CORRELATED realistic data using personas
# ═══════════════════════════════════════════════════════════════════
print(f"\n[2/3] Seeding correlated data with persona-based logic ...")

# Persona 1: HIGH PERFORMER (3-4 staff) — should be retained
PERSONA_HIGH = f"""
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
    u.id, u.institution_id,
    (SELECT id FROM users WHERE institution_id={TEST_INST_ID} AND role='hr_head' LIMIT 1),
    5, 95, 5, 5, 5,
    0, 0, 'low',
    0, 0,
    8, 800,
    4, 'above',
    15, 45,
    2, 0,
    'retain_priority',
    'Strong performer, consistent excellence, ready for next-level role.',
    DATE_SUB(NOW(), INTERVAL FLOOR(RAND() * 14) DAY)
FROM users u
WHERE u.institution_id={TEST_INST_ID} AND u.role='staff_member'
ORDER BY RAND() LIMIT 3;
"""
run_sql(PERSONA_HIGH, "Seeded 3 HIGH PERFORMERS")

# Persona 2: SOLID PERFORMER (8-10 staff) — retain standard
PERSONA_SOLID = f"""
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
    u.id, u.institution_id,
    (SELECT id FROM users WHERE institution_id={TEST_INST_ID} AND role='hr_head' LIMIT 1),
    FLOOR(3 + RAND() * 2), -- 3-4
    FLOOR(75 + RAND() * 15), -- 75-89
    FLOOR(3 + RAND() * 2),
    FLOOR(3 + RAND() * 2),
    FLOOR(3 + RAND() * 2),
    FLOOR(RAND() * 2), -- 0-1
    FLOOR(RAND() * 2),
    'normal',
    0, 0,
    FLOOR(12 + RAND() * 12), -- 12-23 months
    ROUND(200 + RAND() * 200, 2), -- 200-400 OMR
    FLOOR(1 + RAND() * 2), -- 1-2
    'at',
    FLOOR(18 + RAND() * 12), -- 18-29 months
    ROUND(15 + RAND() * 15, 1), -- 15-30 hrs
    FLOOR(RAND() * 2), -- 0-1
    0,
    'retain_standard',
    'Solid contributor, meets expectations consistently.',
    DATE_SUB(NOW(), INTERVAL FLOOR(RAND() * 21) DAY)
FROM users u
WHERE u.institution_id={TEST_INST_ID} AND u.role='staff_member'
  AND u.id NOT IN (SELECT employee_id FROM manager_360_inputs WHERE institution_id={TEST_INST_ID})
ORDER BY RAND() LIMIT 10;
"""
run_sql(PERSONA_SOLID, "Seeded 10 SOLID PERFORMERS")

# Persona 3: AT RISK (5-7 staff) — monitor or high_risk
PERSONA_RISK = f"""
INSERT INTO manager_360_inputs (
    employee_id, institution_id, manager_id,
    quality_of_work, goal_achievement_pct, skills_proficiency,
    initiative_shown, reliability_score,
    absences_last_30d, late_arrivals_last_30d, sick_leave_frequency,
    visible_disengagement, conflict_incidents,
    months_since_last_raise_obs, last_bonus_amount,
    recognition_count_6m_obs, salary_vs_market,
    months_since_last_promotion_obs, training_hours_completed_obs,
    internal_mobility_offered, skills_gap_identified, skills_gap_notes,
    manager_recommendation, confidential_notes,
    created_at
)
SELECT 
    u.id, u.institution_id,
    (SELECT id FROM users WHERE institution_id={TEST_INST_ID} AND role='hr_head' LIMIT 1),
    FLOOR(2 + RAND() * 2), -- 2-3
    FLOOR(55 + RAND() * 15), -- 55-69
    FLOOR(2 + RAND() * 2),
    FLOOR(2 + RAND() * 2),
    FLOOR(3 + RAND() * 1),
    FLOOR(2 + RAND() * 3), -- 2-4
    FLOOR(2 + RAND() * 3),
    IF(RAND() < 0.5, 'high', 'normal'),
    IF(RAND() < 0.4, 1, 0),
    FLOOR(RAND() * 2),
    FLOOR(20 + RAND() * 16), -- 20-35 months (stalled comp)
    0, -- no bonus
    0, -- no recognition
    'below',
    FLOOR(30 + RAND() * 24), -- 30-53 months (stalled career!)
    ROUND(RAND() * 10, 1), -- 0-10 hrs (low training)
    0, -- no mobility
    1,
    'Needs upskilling in core competencies and digital tools.',
    IF(RAND() < 0.5, 'monitor', 'high_risk'),
    'Showing signs of disengagement. Stalled growth, below-market pay, low training.',
    DATE_SUB(NOW(), INTERVAL FLOOR(RAND() * 14) DAY)
FROM users u
WHERE u.institution_id={TEST_INST_ID} AND u.role='staff_member'
  AND u.id NOT IN (SELECT employee_id FROM manager_360_inputs WHERE institution_id={TEST_INST_ID})
ORDER BY RAND() LIMIT 7;
"""
run_sql(PERSONA_RISK, "Seeded 7 AT-RISK staff")

# Persona 4: UNDERPERFORMER (1-2 staff) — let_go track
PERSONA_LOW = f"""
INSERT INTO manager_360_inputs (
    employee_id, institution_id, manager_id,
    quality_of_work, goal_achievement_pct, skills_proficiency,
    initiative_shown, reliability_score,
    absences_last_30d, late_arrivals_last_30d, sick_leave_frequency,
    visible_disengagement, conflict_incidents,
    months_since_last_raise_obs, last_bonus_amount,
    recognition_count_6m_obs, salary_vs_market,
    months_since_last_promotion_obs, training_hours_completed_obs,
    internal_mobility_offered, skills_gap_identified, skills_gap_notes,
    manager_recommendation, confidential_notes,
    created_at
)
SELECT 
    u.id, u.institution_id,
    (SELECT id FROM users WHERE institution_id={TEST_INST_ID} AND role='hr_head' LIMIT 1),
    FLOOR(1 + RAND() * 2), -- 1-2
    FLOOR(35 + RAND() * 15), -- 35-49
    FLOOR(1 + RAND() * 2),
    FLOOR(1 + RAND() * 2),
    FLOOR(1 + RAND() * 2),
    FLOOR(5 + RAND() * 5), -- 5-9
    FLOOR(4 + RAND() * 4),
    'high',
    1,
    FLOOR(1 + RAND() * 3),
    FLOOR(30 + RAND() * 30),
    0, 0, 'unknown',
    FLOOR(48 + RAND() * 48), -- 48+ months
    0,
    0, 1,
    'Multiple skill deficiencies, not improving despite coaching.',
    'let_go',
    'Performance management track. Multiple incidents, low improvement.',
    DATE_SUB(NOW(), INTERVAL FLOOR(RAND() * 7) DAY)
FROM users u
WHERE u.institution_id={TEST_INST_ID} AND u.role='staff_member'
  AND u.id NOT IN (SELECT employee_id FROM manager_360_inputs WHERE institution_id={TEST_INST_ID})
ORDER BY RAND() LIMIT 2;
"""
run_sql(PERSONA_LOW, "Seeded 2 UNDERPERFORMERS")

# ═══════════════════════════════════════════════════════════════════
# STEP 3: Also update users table to be consistent
# ═══════════════════════════════════════════════════════════════════
print(f"\n[3/3] Syncing users table fields to match 360 personas ...")

SYNC_SQL = f"""
UPDATE users u
INNER JOIN (
    SELECT employee_id, 
           months_since_last_raise_obs,
           months_since_last_promotion_obs,
           training_hours_completed_obs,
           recognition_count_6m_obs,
           salary_vs_market
    FROM manager_360_inputs
    WHERE institution_id={TEST_INST_ID}
) m360 ON u.id = m360.employee_id
SET 
    u.months_since_last_raise = m360.months_since_last_raise_obs,
    u.years_since_last_promotion = m360.months_since_last_promotion_obs / 12.0,
    u.training_hours_last_year = m360.training_hours_completed_obs,
    u.recognition_count_6m = m360.recognition_count_6m_obs,
    u.salary_market_position = m360.salary_vs_market;
"""
run_sql(SYNC_SQL, "Synced users table with 360 values")

# ═══════════════════════════════════════════════════════════════════
# Verification
# ═══════════════════════════════════════════════════════════════════
print(f"\n📊 Final verification:")

verify_queries = [
    (f"SELECT COUNT(*) AS total FROM manager_360_inputs WHERE institution_id={TEST_INST_ID};",
     "Total 360 records"),
    (f"SELECT manager_recommendation, COUNT(*) AS c FROM manager_360_inputs WHERE institution_id={TEST_INST_ID} GROUP BY manager_recommendation;",
     "Recommendation distribution"),
    (f"""SELECT 
        CASE 
          WHEN quality_of_work >= 4 AND reliability_score >= 4 THEN 'high_performer'
          WHEN quality_of_work >= 3 AND reliability_score >= 3 THEN 'solid'
          WHEN quality_of_work >= 2 THEN 'at_risk'
          ELSE 'low'
        END AS bucket,
        COUNT(*) AS c
        FROM manager_360_inputs 
        WHERE institution_id={TEST_INST_ID}
        GROUP BY bucket;""", "Performance buckets"),
]

for sql, label in verify_queries:
    result = subprocess.run(DB_CMD + [sql], capture_output=True, text=True, timeout=30)
    if result.returncode == 0:
        print(f"\n   📊 {label}:")
        for line in result.stdout.strip().split('\n')[:10]:
            print(f"      {line}")

print("\n" + "="*70)
print("✅ FIX 5 COMPLETE")
print("="*70)
print(f"""
📊 Realistic Distribution Created:
   • 3  HIGH PERFORMERS (retain_priority, all metrics high, recent bonuses)
   • 10 SOLID PERFORMERS (retain_standard, balanced, normal)
   • 7  AT-RISK (monitor/high_risk, stalled career, below market)
   • 2  UNDERPERFORMERS (let_go track, multiple issues)
   
   Total: ~22 logically correlated records

💡 No more contradictions like:
   ❌ Quality 5/5 + Reliability 2/5
   ❌ "let_go" + 243.25 OMR bonus
   ❌ "retain_priority" + visible_disengagement
   
✅ ALL FIXES COMPLETE — Run 00_RUN_ALL.sh to apply all 5 phases
""")
