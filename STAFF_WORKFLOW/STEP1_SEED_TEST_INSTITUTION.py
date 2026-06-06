"""
═══════════════════════════════════════════════════════════════
STEP 1: SEED TEST INSTITUTION
═══════════════════════════════════════════════════════════════
Creates a realistic test institution with:
  - 1 Institution Manager
  - 1 HR Head
  - 4 HR Officers (operations, analyst, business_partner, comp)
  - 5 Department Heads
  - 25 Staff Members (5 in each of 5 departments)
  
Total: 36 users in Test Educational Institute (id=38)

All passwords: Demo@2026
All hire dates: spread over last 5 years
"""
import os, sys, subprocess
from datetime import datetime, timedelta
import random

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
sys.path.insert(0, '.')

from werkzeug.security import generate_password_hash

print("="*70)
print("🏛️  STEP 1: SEED TEST INSTITUTION")
print("="*70)

INSTITUTION_ID = 38  # Test Educational Institute
PASSWORD = 'Demo@2026'
PASSWORD_HASH = generate_password_hash(PASSWORD)

# Departments to use
DEPARTMENTS = [
    'Computer Science',
    'Business Administration', 
    'Engineering',
    'Information Technology',
    'Human Resources'
]

# Arabic-friendly names
FIRST_NAMES = [
    'Ahmed', 'Mohammed', 'Ali', 'Hassan', 'Khalid',
    'Fatima', 'Aisha', 'Maryam', 'Sara', 'Layla',
    'Omar', 'Yousef', 'Abdullah', 'Salem', 'Nasser',
    'Noor', 'Hala', 'Reem', 'Mona', 'Dina',
    'Sultan', 'Faisal', 'Tariq', 'Rashid', 'Hamad'
]
LAST_NAMES = [
    'Al-Balushi', 'Al-Harthi', 'Al-Rawahi', 'Al-Hinai', 'Al-Saadi',
    'Al-Lawati', 'Al-Wahaibi', 'Al-Maamari', 'Al-Kindi', 'Al-Jabri'
]

# Connect to DB
def db_exec(sql, return_output=False):
    result = subprocess.run([
        "docker", "exec", "-i", "churn_mysql_v2", "mysql",
        "-uroot", "-proot1234", "churn_db_v2"
    ], input=sql, capture_output=True, text=True, timeout=15)
    if return_output:
        return result.stdout
    return result.returncode == 0

print(f"\n[1/4] Checking institution {INSTITUTION_ID} exists ...")
output = db_exec(f"SELECT id, name FROM institutions WHERE id={INSTITUTION_ID};", return_output=True)
if str(INSTITUTION_ID) not in output:
    print(f"   ⚠️ Institution {INSTITUTION_ID} not found. Creating ...")
    db_exec(f"""
    INSERT INTO institutions (id, name, code, category, created_at)
    VALUES ({INSTITUTION_ID}, 'Test Educational Institute', 'TEST', 'College', NOW())
    ON DUPLICATE KEY UPDATE name='Test Educational Institute';
    """)
print(f"   ✅ Institution ready")

print(f"\n[2/4] Ensuring departments exist ...")
for dept_name in DEPARTMENTS:
    code = dept_name.replace(' ', '_').upper()[:10]
    db_exec(f"""
    INSERT IGNORE INTO departments (institution_id, name, code, category)
    VALUES ({INSTITUTION_ID}, '{dept_name}', '{code}', 'Academic');
    """)
print(f"   ✅ {len(DEPARTMENTS)} departments ready")

print(f"\n[3/4] Cleaning up old test users ...")
db_exec(f"""
DELETE FROM users 
WHERE institution_id={INSTITUTION_ID} 
AND email LIKE '%@testinst.om';
""")
print(f"   ✅ Old test data cleaned")

print(f"\n[4/4] Creating 36 users ...")

# Helper to create user
def create_user(full_name, email, role, department=None, hr_type=None, gender=None, salary=None, years_ago=None, emp_code=None):
    hire_date = (datetime.now() - timedelta(days=365 * years_ago)).strftime('%Y-%m-%d')
    if not gender:
        gender = random.choice(['male', 'female'])
    if not salary:
        salary = random.randint(400, 1800)
    
    sql = f"""
    INSERT INTO users (
        institution_id, full_name, email, password_hash, role, 
        department, employee_code, hire_date, is_active, status,
        gender, salary, hr_officer_type
    ) VALUES (
        {INSTITUTION_ID},
        '{full_name}',
        '{email}',
        '{PASSWORD_HASH}',
        '{role}',
        {f"'{department}'" if department else 'NULL'},
        {f"'{emp_code}'" if emp_code else 'NULL'},
        '{hire_date}',
        1,
        'active',
        '{gender}',
        {salary},
        {f"'{hr_type}'" if hr_type else 'NULL'}
    );
    """
    return db_exec(sql)

users_created = 0

# 1. Institution Manager
print("\n   👔 Creating Institution Manager ...")
if create_user(
    full_name='Dr. Ahmed Al-Rawahi',
    email='manager@testinst.om',
    role='institution_manager',
    years_ago=5,
    salary=3500,
    gender='male',
    emp_code='MGR-TEST-2021-001'
):
    users_created += 1
    print(f"      ✅ manager@testinst.om")

# 2. HR Head
print("\n   👩‍💼 Creating HR Head ...")
if create_user(
    full_name='Fatima Al-Balushi',
    email='hrhead@testinst.om',
    role='hr_head',
    department='Human Resources',
    years_ago=4,
    salary=2800,
    gender='female',
    emp_code='HRH-TEST-2022-001'
):
    users_created += 1
    print(f"      ✅ hrhead@testinst.om")

# 3. HR Officers (4 types)
print("\n   🧑‍💼 Creating HR Officers ...")
hr_officers = [
    ('Khalid Al-Harthi', 'hr_ops@testinst.om', 'operations', 'male', 'HRO-TEST-2023-001'),
    ('Layla Al-Wahaibi', 'hr_analyst@testinst.om', 'analyst', 'female', 'HRO-TEST-2023-002'),
    ('Sara Al-Hinai', 'hr_partner@testinst.om', 'business_partner', 'female', 'HRO-TEST-2023-003'),
    ('Omar Al-Saadi', 'hr_comp@testinst.om', 'compensation_benefits', 'male', 'HRO-TEST-2023-004'),
]
for name, email, hr_type, gender, code in hr_officers:
    if create_user(
        full_name=name, email=email, role='hr_officer',
        department='Human Resources', hr_type=hr_type,
        gender=gender, years_ago=2, salary=random.randint(1500, 2200),
        emp_code=code
    ):
        users_created += 1
        print(f"      ✅ {email} ({hr_type})")

# 4. Department Heads (5 - one per dept)
print("\n   🏛️  Creating Department Heads ...")
dept_heads = [
    ('Dr. Hassan Al-Lawati', 'head_cs@testinst.om', 'Computer Science', 'male'),
    ('Dr. Aisha Al-Maamari', 'head_business@testinst.om', 'Business Administration', 'female'),
    ('Dr. Ali Al-Kindi', 'head_eng@testinst.om', 'Engineering', 'male'),
    ('Dr. Mona Al-Jabri', 'head_it@testinst.om', 'Information Technology', 'female'),
    ('Dr. Noor Al-Rawahi', 'head_hr@testinst.om', 'Human Resources', 'female'),
]
for name, email, dept, gender in dept_heads:
    code = f"DH-TEST-2022-{users_created+1:03d}"
    if create_user(
        full_name=name, email=email, role='dept_head',
        department=dept, gender=gender, years_ago=3,
        salary=random.randint(2000, 2800), emp_code=code
    ):
        users_created += 1
        print(f"      ✅ {email} ({dept})")

# 5. Staff Members (25 - 5 per dept across 5 depts)
print("\n   👥 Creating 25 Staff Members ...")
random.seed(42)  # Reproducible
staff_counter = 0
for dept in DEPARTMENTS:
    print(f"\n      📁 {dept}:")
    for i in range(5):
        staff_counter += 1
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        gender = 'female' if first in ['Fatima', 'Aisha', 'Maryam', 'Sara', 'Layla', 'Noor', 'Hala', 'Reem', 'Mona', 'Dina'] else 'male'
        
        # Vary tenure: some new (1y), some mid (3-4y), some long (5+y)
        years = random.choice([1, 2, 3, 3, 4, 5, 6])
        salary = 400 + (years * 100) + random.randint(0, 200)
        
        dept_prefix = dept.split()[0][:3].upper()
        email = f"staff_{dept_prefix.lower()}_{i+1}@testinst.om"
        emp_code = f"EMP-TEST-{datetime.now().year - years}-{staff_counter:03d}"
        
        if create_user(
            full_name=f"{first} {last}",
            email=email,
            role='staff_member',
            department=dept,
            gender=gender,
            years_ago=years,
            salary=salary,
            emp_code=emp_code
        ):
            users_created += 1
            print(f"         ✅ {first} {last} ({email}) - {years}y tenure, {salary} OMR")

# Final summary
print("\n" + "="*70)
print(f"✅ STEP 1 COMPLETE")
print("="*70)

# Verify
print("\n📊 Verification:")
output = db_exec(f"""
SELECT role, hr_officer_type, COUNT(*) as cnt 
FROM users 
WHERE institution_id={INSTITUTION_ID} AND is_active=1 
GROUP BY role, hr_officer_type 
ORDER BY 
  CASE role 
    WHEN 'institution_manager' THEN 1
    WHEN 'hr_head' THEN 2
    WHEN 'hr_officer' THEN 3
    WHEN 'dept_head' THEN 4
    WHEN 'staff_member' THEN 5
  END;
""", return_output=True)
print(output)

print(f"""
🔑 LOGIN CREDENTIALS (all use password: {PASSWORD}):

   👔 Institution Manager:
      manager@testinst.om

   👩‍💼 HR Head:
      hrhead@testinst.om

   🧑‍💼 HR Officers:
      hr_ops@testinst.om       (operations)
      hr_analyst@testinst.om   (analyst)
      hr_partner@testinst.om   (business_partner)
      hr_comp@testinst.om      (compensation_benefits)

   🏛️  Department Heads:
      head_cs@testinst.om       (Computer Science)
      head_business@testinst.om (Business Admin)
      head_eng@testinst.om      (Engineering)
      head_it@testinst.om       (IT)
      head_hr@testinst.om       (HR)

   👥 Staff Members (25 total):
      staff_com_1..5@testinst.om   (Computer Science)
      staff_bus_1..5@testinst.om   (Business)
      staff_eng_1..5@testinst.om   (Engineering)
      staff_inf_1..5@testinst.om   (IT)
      staff_hum_1..5@testinst.om   (HR)

👉 Next: python3 STEP2_DB_WORKFLOW_TABLES.py
""")

