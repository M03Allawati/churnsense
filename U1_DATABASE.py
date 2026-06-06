"""
═══════════════════════════════════════════════════════════════
U1: DATABASE FOUNDATION
═══════════════════════════════════════════════════════════════
Creates 6 new tables to power production-grade HR operations:
  1. leave_requests - Leave management workflow
  2. attendance_log - Daily attendance tracking
  3. generated_documents - Document generation audit
  4. job_postings - Recruiter pipeline
  5. training_assignments - L&D course tracking
  6. er_cases - Employee Relations case management
"""
import os, sys, shutil
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
sys.path.insert(0, '.')

TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("U1: DATABASE FOUNDATION - 6 NEW TABLES")
print("="*70)

try:
    from database import execute, query
except ImportError as e:
    print(f"❌ Cannot import database module: {e}")
    exit(1)

# Helper to safely create table
def create_table(name, sql):
    try:
        execute(sql)
        print(f"   ✅ {name}")
        return True
    except Exception as e:
        print(f"   ⚠️ {name}: {e}")
        return False

print("\n[1/6] Creating leave_requests table ...")
create_table('leave_requests', """
CREATE TABLE IF NOT EXISTS leave_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    employee_id INT NOT NULL,
    leave_type ENUM('annual','sick','maternity','paternity','emergency','unpaid','other') NOT NULL DEFAULT 'annual',
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    days_requested INT DEFAULT 1,
    reason TEXT,
    status ENUM('pending','approved','rejected','cancelled') NOT NULL DEFAULT 'pending',
    requested_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    reviewed_by INT NULL,
    reviewed_at DATETIME NULL,
    review_notes TEXT,
    INDEX idx_inst_status (institution_id, status),
    INDEX idx_emp (employee_id)
)
""")

print("\n[2/6] Creating attendance_log table ...")
create_table('attendance_log', """
CREATE TABLE IF NOT EXISTS attendance_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    employee_id INT NOT NULL,
    attendance_date DATE NOT NULL,
    check_in DATETIME NULL,
    check_out DATETIME NULL,
    status ENUM('present','absent','leave','holiday','remote') NOT NULL DEFAULT 'present',
    hours_worked DECIMAL(4,2) DEFAULT 0,
    notes VARCHAR(255),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_emp_date (employee_id, attendance_date),
    INDEX idx_inst_date (institution_id, attendance_date)
)
""")

print("\n[3/6] Creating generated_documents table ...")
create_table('generated_documents', """
CREATE TABLE IF NOT EXISTS generated_documents (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    employee_id INT NOT NULL,
    document_type ENUM('employment_letter','salary_certificate','experience_certificate','noc_letter','offer_letter','warning_letter','other') NOT NULL,
    generated_by INT NOT NULL,
    generated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    document_data JSON,
    notes TEXT,
    INDEX idx_inst_emp (institution_id, employee_id),
    INDEX idx_type (document_type)
)
""")

print("\n[4/6] Creating job_postings table ...")
create_table('job_postings', """
CREATE TABLE IF NOT EXISTS job_postings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    title VARCHAR(200) NOT NULL,
    department VARCHAR(100),
    department_id INT NULL,
    job_type ENUM('full_time','part_time','contract','internship') NOT NULL DEFAULT 'full_time',
    location VARCHAR(100) DEFAULT 'Muscat, Oman',
    salary_min DECIMAL(10,2),
    salary_max DECIMAL(10,2),
    description TEXT,
    requirements TEXT,
    status ENUM('draft','open','closed','filled') NOT NULL DEFAULT 'open',
    posted_by INT NOT NULL,
    posted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    closed_at DATETIME NULL,
    applicant_count INT DEFAULT 0,
    INDEX idx_inst_status (institution_id, status)
)
""")

print("\n[5/6] Creating training_assignments table ...")
create_table('training_assignments', """
CREATE TABLE IF NOT EXISTS training_assignments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    employee_id INT NOT NULL,
    course_name VARCHAR(200) NOT NULL,
    course_category ENUM('technical','soft_skills','leadership','compliance','certification','other') NOT NULL DEFAULT 'other',
    assigned_by INT NOT NULL,
    assigned_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    deadline DATE,
    status ENUM('assigned','in_progress','completed','overdue','cancelled') NOT NULL DEFAULT 'assigned',
    progress_pct INT DEFAULT 0,
    completed_at DATETIME NULL,
    notes TEXT,
    INDEX idx_inst_emp (institution_id, employee_id),
    INDEX idx_status (status)
)
""")

print("\n[6/6] Creating er_cases table ...")
create_table('er_cases', """
CREATE TABLE IF NOT EXISTS er_cases (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    employee_id INT NOT NULL,
    case_type ENUM('grievance','harassment','disciplinary','investigation','conflict','complaint','other') NOT NULL DEFAULT 'grievance',
    priority ENUM('low','medium','high','urgent') NOT NULL DEFAULT 'medium',
    subject VARCHAR(200) NOT NULL,
    description TEXT,
    status ENUM('open','investigating','resolved','closed','escalated') NOT NULL DEFAULT 'open',
    assigned_to INT NULL,
    opened_by INT NOT NULL,
    opened_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    resolved_at DATETIME NULL,
    resolution_notes TEXT,
    confidential BOOLEAN DEFAULT TRUE,
    INDEX idx_inst_status (institution_id, status),
    INDEX idx_priority (priority)
)
""")

# Verify tables
print("\n" + "="*70)
print("VERIFICATION")
print("="*70)
tables_to_check = ['leave_requests', 'attendance_log', 'generated_documents', 'job_postings', 'training_assignments', 'er_cases']
all_good = True
for t in tables_to_check:
    try:
        result = query(f"SHOW TABLES LIKE '{t}'")
        if result:
            count = query(f"SELECT COUNT(*) AS c FROM {t}", one=True)
            print(f"   ✅ {t} exists ({count.get('c', 0)} rows)")
        else:
            print(f"   ❌ {t} MISSING")
            all_good = False
    except Exception as e:
        print(f"   ⚠️ {t}: {e}")
        all_good = False

# Add some sample data for testing
print("\n[Sample Data] Seeding leave types and demo records ...")
try:
    iid = query("SELECT id FROM institutions LIMIT 1", one=True)
    if iid:
        institution_id = iid['id']
        # Get a few employee IDs for sample data
        emps = query("SELECT id FROM users WHERE institution_id=%s LIMIT 3", (institution_id,))
        if emps:
            # Sample leave requests
            for i, emp in enumerate(emps[:2]):
                try:
                    execute("""
                        INSERT IGNORE INTO leave_requests (institution_id, employee_id, leave_type, start_date, end_date, days_requested, reason, status)
                        VALUES (%s, %s, 'annual', DATE_ADD(NOW(), INTERVAL 7 DAY), DATE_ADD(NOW(), INTERVAL 14 DAY), 7, 'Family vacation', 'pending')
                    """, (institution_id, emp['id']))
                except: pass
            print("   ✅ Sample leave requests added")
            
            # Sample attendance log for today
            for emp in emps:
                try:
                    execute("""
                        INSERT IGNORE INTO attendance_log (institution_id, employee_id, attendance_date, check_in, check_out, status, hours_worked)
                        VALUES (%s, %s, CURDATE(), CONCAT(CURDATE(), ' 08:30:00'), CONCAT(CURDATE(), ' 17:00:00'), 'present', 8.5)
                    """, (institution_id, emp['id']))
                except: pass
            print("   ✅ Sample attendance logs added")
except Exception as e:
    print(f"   ⚠️ Sample data: {e}")

print("\n" + "="*70)
if all_good:
    print("✅ U1 COMPLETE - Database foundation ready!")
else:
    print("⚠️ U1 PARTIAL - Some tables may need attention")
print("="*70)
print("\n👉 Next: Run U2_BACKEND_APIS.py")
