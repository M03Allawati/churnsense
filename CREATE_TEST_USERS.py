"""
═══════════════════════════════════════════════════════════════════════
🧪 CREATE TEST USERS — Smart version
═══════════════════════════════════════════════════════════════════════
Creates 7 demo users for testing the redesign workflow.
Auto-detects password hashing method.
Skips users that already exist.
"""
import subprocess
import sys

print("="*70)
print("🧪 Creating Test Users for Redesign Workflow")
print("="*70)

INST_ID = 38
PWD = 'Demo@2026'

DB_CMD = ['docker', 'exec', 'churn_mysql_v2', 'mysql', '-uroot', '-proot1234', '-N', '-B', 'churn_db_v2', '-e']

# ── Detect password hashing method ──
print("\n🔍 Detecting password hash format ...")
r = subprocess.run(DB_CMD + [
    "SELECT password_hash FROM users WHERE password_hash IS NOT NULL AND password_hash != '' LIMIT 1"
], capture_output=True, text=True, timeout=10)
sample_hash = r.stdout.strip() if r.returncode == 0 else ''

if sample_hash.startswith('pbkdf2:') or sample_hash.startswith('scrypt:') or sample_hash.startswith('$2'):
    print(f"   ✓ Detected Werkzeug hash format")
    try:
        from werkzeug.security import generate_password_hash
        PWD_HASH = generate_password_hash(PWD)
        print(f"   ✓ Generated Werkzeug hash")
    except ImportError:
        print(f"   ❌ werkzeug not installed. Run: pip3 install werkzeug")
        sys.exit(1)
elif len(sample_hash) == 64:
    print(f"   ✓ Detected SHA256 hash")
    import hashlib
    PWD_HASH = hashlib.sha256(PWD.encode()).hexdigest()
elif sample_hash:
    print(f"   ⚠ Unknown format: {sample_hash[:30]}... — using Werkzeug")
    try:
        from werkzeug.security import generate_password_hash
        PWD_HASH = generate_password_hash(PWD)
    except ImportError:
        sys.exit(1)
else:
    print(f"   ⚠ No existing passwords found. Using Werkzeug default.")
    try:
        from werkzeug.security import generate_password_hash
        PWD_HASH = generate_password_hash(PWD)
    except ImportError:
        sys.exit(1)

# ── User definitions ──
USERS = [
    ('inst_mgr.test@gmail.com', 'Test Institution Manager', 'institution_manager', None),
    ('hr_head.test@gmail.com', 'Test HR Head', 'hr_head', 'Human Resources'),
    ('hr_officer.test@gmail.com', 'Test HR Officer', 'hr_officer', 'Human Resources'),
    ('hod_cs.test@gmail.com', 'HoD Computer Science', 'dept_head', 'Computer Science'),
    ('hod_math.test@gmail.com', 'HoD Mathematics', 'dept_head', 'Mathematics'),
    ('staff_cs.test@gmail.com', 'Dr. Ahmed Al-Balushi (CS)', 'staff_member', 'Computer Science'),
    ('staff_math.test@gmail.com', 'Dr. Sara Al-Hinai (Math)', 'staff_member', 'Mathematics'),
]

# ── Inspect users table schema ──
print("\n🔍 Inspecting users table schema ...")
r = subprocess.run(DB_CMD + ["SHOW COLUMNS FROM users"], capture_output=True, text=True, timeout=10)
existing_cols = set()
if r.returncode == 0:
    for line in r.stdout.strip().split('\n'):
        if line.strip():
            existing_cols.add(line.split('\t')[0])
print(f"   ✓ Found {len(existing_cols)} columns")

# Required columns (always present)
core_cols = ['email', 'full_name', 'role', 'institution_id', 'password_hash']

# Optional columns we'll set if they exist
optional_cols = {
    'department': lambda u: f"'{u[3]}'" if u[3] else 'NULL',
    'status': lambda u: "'active'",
    'is_active': lambda u: "1",
    'employee_code': lambda u: f"CONCAT(UPPER(LEFT('{u[2]}', 3)), '-TEST-2026-', LPAD(FLOOR(RAND()*999), 3, '0'))",
    'hire_date': lambda u: "DATE_SUB(CURDATE(), INTERVAL FLOOR(1 + RAND()*5) YEAR)",
    'age': lambda u: "25 + FLOOR(RAND()*15)",
    'gender': lambda u: "IF(RAND() < 0.5, 'Male', 'Female')",
    'marital_status': lambda u: "IF(RAND() < 0.5, 'Single', 'Married')",
    'education_level': lambda u: "'Bachelor'",
    'job_level': lambda u: "2 + FLOOR(RAND()*3)",
    'monthly_salary': lambda u: "500 + FLOOR(RAND()*1500)",
    'distance_from_home_km': lambda u: "5 + FLOOR(RAND()*30)",
    'created_at': lambda u: "NOW()",
}

# Ensure departments
print("\n🏢 Ensuring departments exist ...")
DEPT_NAMES = list({u[3] for u in USERS if u[3]})
for dept in DEPT_NAMES:
    dept_safe = dept.replace("'", "''")
    # First check if departments table exists
    r = subprocess.run(DB_CMD + ["SHOW TABLES LIKE 'departments'"], capture_output=True, text=True, timeout=10)
    if 'departments' in r.stdout:
        sql = f"INSERT IGNORE INTO departments (institution_id, name) VALUES ({INST_ID}, '{dept_safe}')"
        subprocess.run(DB_CMD + [sql], capture_output=True, text=True, timeout=10)
        print(f"   ✓ {dept}")
    else:
        print(f"   ⏭️ No departments table — skipping")
        break

# ── Create users ──
print(f"\n👤 Creating {len(USERS)} users in Institution #{INST_ID} ...")
created = []
skipped = []
errors = []

for u in USERS:
    email, name, role, dept = u
    
    # Check exists
    r = subprocess.run(DB_CMD + [
        f"SELECT id FROM users WHERE email='{email}'"
    ], capture_output=True, text=True, timeout=10)
    
    if r.stdout.strip():
        existing_id = r.stdout.strip().split('\n')[0]
        skipped.append((email, existing_id))
        print(f"   ⏭️  {email} (id={existing_id})")
        continue
    
    # Build column list and values list dynamically based on what columns exist
    col_list = ['email', 'full_name', 'role', 'institution_id', 'password_hash']
    name_esc = name.replace("'", "''")
    hash_esc = PWD_HASH.replace("'", "''").replace('\\', '\\\\')
    val_list = [
        f"'{email}'",
        f"'{name_esc}'",
        f"'{role}'",
        str(INST_ID),
        f"'{hash_esc}'",
    ]
    
    for col, val_fn in optional_cols.items():
        if col in existing_cols:
            col_list.append(col)
            val_list.append(val_fn(u))
    
    sql = f"INSERT INTO users ({', '.join(col_list)}) VALUES ({', '.join(val_list)})"
    
    r = subprocess.run(DB_CMD + [sql], capture_output=True, text=True, timeout=15)
    if r.returncode == 0:
        # Get new id
        r2 = subprocess.run(DB_CMD + [f"SELECT id FROM users WHERE email='{email}'"],
                           capture_output=True, text=True, timeout=10)
        new_id = r2.stdout.strip() if r2.returncode == 0 else '?'
        print(f"   ✅ {email} (id={new_id})")
        created.append((email, new_id))
    else:
        err = r.stderr.strip()[:200]
        print(f"   ❌ {email}: {err}")
        errors.append((email, err))

# ── Summary ──
print("\n" + "="*70)
print(f"📊 SUMMARY")
print("="*70)
print(f"   ✅ Created: {len(created)}")
print(f"   ⏭️  Skipped (already exist): {len(skipped)}")
print(f"   ❌ Errors: {len(errors)}")

print(f"\n📋 LOGIN CREDENTIALS")
print(f"   Password for ALL users: {PWD}\n")

icons = {'institution_manager': '👑', 'hr_head': '🎯', 'hr_officer': '🔍',
         'dept_head': '🎓', 'staff_member': '👤'}

for u in USERS:
    email, name, role, dept = u
    icon = icons.get(role, '👋')
    print(f"   {icon} {email:38s} • {role:22s} • {dept or '—'}")

print(f"""
🚀 NEXT STEPS:
   1. Open browser → http://localhost:5002
   2. Login as: staff_cs.test@gmail.com / Demo@2026
   3. Complete self-assessment (20 questions)
   4. Logout
   5. Login as: hod_cs.test@gmail.com / Demo@2026
   6. Go to /dept-reviews → click 'Review →'
   7. Follow the workflow!

💡 TIP: Open different roles in separate browsers / Incognito windows
""")

if errors:
    print("\n⚠ Errors detail:")
    for email, err in errors:
        print(f"   {email}: {err}")
