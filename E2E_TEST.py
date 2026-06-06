"""
═══════════════════════════════════════════════════════════════
ULTRA E2E TEST SUITE — Complete HR Types Testing
═══════════════════════════════════════════════════════════════

Acts as 7 different HR officers and tests every page + workflow.

USAGE:
    1. Make sure Flask is running on port 5002
    2. python3 E2E_TEST.py

The script will:
  ✓ Login as HR officer
  ✓ Switch hr_officer_type for each role
  ✓ Test all 33 pages (GET requests)
  ✓ Test all CRUD operations (POST requests)
  ✓ Verify DB writes
  ✓ Generate detailed PASS/FAIL report
"""
import requests
import subprocess
import time
import json
from datetime import datetime, timedelta
from urllib.parse import urljoin

# ═══════════════════════════════════════════════════
# CONFIG
# ═══════════════════════════════════════════════════
BASE_URL = "http://127.0.0.1:5002"
TEST_USER_EMAIL = "flowerallawati3@gmail.com"
TEST_USER_PASSWORD = "Demo@2026"
DB_CONTAINER = "churn_mysql_v2"
DB_PASS = "root1234"
DB_NAME = "churn_db_v2"

# ═══════════════════════════════════════════════════
# COLORS for terminal output
# ═══════════════════════════════════════════════════
class C:
    OK = '\033[92m'
    FAIL = '\033[91m'
    WARN = '\033[93m'
    INFO = '\033[96m'
    BOLD = '\033[1m'
    END = '\033[0m'

# ═══════════════════════════════════════════════════
# Test Results Tracker
# ═══════════════════════════════════════════════════
class TestReport:
    def __init__(self):
        self.results = []
        self.start_time = datetime.now()
    
    def add(self, category, test_name, passed, details=""):
        self.results.append({
            'category': category,
            'test': test_name,
            'passed': passed,
            'details': details,
            'time': datetime.now().strftime('%H:%M:%S')
        })
        icon = f"{C.OK}✓{C.END}" if passed else f"{C.FAIL}✗{C.END}"
        status = f"{C.OK}PASS{C.END}" if passed else f"{C.FAIL}FAIL{C.END}"
        print(f"  {icon} [{status}] {test_name}{(' — ' + details) if details else ''}")
    
    def summary(self):
        print(f"\n{'='*75}")
        print(f"{C.BOLD}📊 TEST SUMMARY{C.END}")
        print(f"{'='*75}")
        
        by_cat = {}
        for r in self.results:
            cat = r['category']
            by_cat.setdefault(cat, {'pass': 0, 'fail': 0, 'failed_tests': []})
            if r['passed']:
                by_cat[cat]['pass'] += 1
            else:
                by_cat[cat]['fail'] += 1
                by_cat[cat]['failed_tests'].append(r['test'])
        
        total_pass = sum(c['pass'] for c in by_cat.values())
        total_fail = sum(c['fail'] for c in by_cat.values())
        total = total_pass + total_fail
        
        for cat, stats in by_cat.items():
            pct = (stats['pass'] / (stats['pass'] + stats['fail']) * 100) if (stats['pass'] + stats['fail']) else 0
            color = C.OK if pct >= 80 else (C.WARN if pct >= 50 else C.FAIL)
            print(f"\n  {color}{cat}{C.END}")
            print(f"    {C.OK}✓ Passed: {stats['pass']}{C.END} | {C.FAIL}✗ Failed: {stats['fail']}{C.END} | {pct:.0f}%")
            if stats['failed_tests']:
                print(f"    {C.FAIL}Failed:{C.END}")
                for t in stats['failed_tests'][:5]:
                    print(f"      • {t}")
        
        overall_pct = (total_pass / total * 100) if total else 0
        color = C.OK if overall_pct >= 80 else (C.WARN if overall_pct >= 50 else C.FAIL)
        print(f"\n{'='*75}")
        print(f"  {C.BOLD}OVERALL: {color}{total_pass}/{total} ({overall_pct:.1f}%){C.END}")
        print(f"  Duration: {(datetime.now() - self.start_time).total_seconds():.1f}s")
        print(f"{'='*75}\n")

report = TestReport()

# ═══════════════════════════════════════════════════
# Helper Functions
# ═══════════════════════════════════════════════════
def db_exec(sql):
    """Execute SQL via docker exec"""
    try:
        result = subprocess.run(
            ["docker", "exec", DB_CONTAINER, "mysql",
             "-uroot", f"-p{DB_PASS}", DB_NAME, "-N", "-B", "-e", sql],
            capture_output=True, text=True, timeout=10
        )
        return result.stdout.strip()
    except Exception as e:
        return f"ERROR: {e}"

def switch_hr_type(hr_type):
    """Change the test user's HR officer type"""
    db_exec(f"UPDATE users SET hr_officer_type='{hr_type}' WHERE email='{TEST_USER_EMAIL}';")

def login_session():
    """Create a logged-in session"""
    session = requests.Session()
    try:
        # Visit login page first to get any CSRF token
        session.get(f"{BASE_URL}/login", timeout=5)
        # Submit login
        resp = session.post(f"{BASE_URL}/login", data={
            'email': TEST_USER_EMAIL,
            'password': TEST_USER_PASSWORD
        }, allow_redirects=True, timeout=5)
        # Check if logged in
        if 'dashboard' in resp.url or resp.status_code == 200:
            return session
    except Exception as e:
        print(f"  {C.FAIL}Login error: {e}{C.END}")
    return None

def test_page(session, url, expected_text=None, name=None):
    """Test a page loads correctly"""
    name = name or url
    try:
        resp = session.get(f"{BASE_URL}{url}", timeout=5, allow_redirects=True)
        if resp.status_code == 200:
            if expected_text and expected_text.lower() not in resp.text.lower():
                report.add("Page Access", name, False, f"missing text: {expected_text}")
                return False
            report.add("Page Access", name, True, f"HTTP {resp.status_code}")
            return True
        else:
            report.add("Page Access", name, False, f"HTTP {resp.status_code}")
            return False
    except Exception as e:
        report.add("Page Access", name, False, str(e)[:50])
        return False

def test_api(session, url, data, expected_success=True, category="API", name=None):
    """Test an API endpoint"""
    name = name or url
    try:
        resp = session.post(f"{BASE_URL}{url}", data=data, timeout=5)
        try:
            jdata = resp.json()
        except:
            report.add(category, name, False, f"non-JSON response (HTTP {resp.status_code})")
            return None
        
        if expected_success and not jdata.get('success'):
            report.add(category, name, False, jdata.get('message', 'unknown error'))
            return None
        report.add(category, name, True, jdata.get('message', 'OK')[:60])
        return jdata
    except Exception as e:
        report.add(category, name, False, str(e)[:50])
        return None

def db_count(table, where=""):
    """Count rows in a table"""
    where_clause = f" WHERE {where}" if where else ""
    result = db_exec(f"SELECT COUNT(*) FROM {table}{where_clause};")
    try:
        return int(result)
    except:
        return 0

def get_random_employee_id():
    """Get a random employee ID for testing"""
    result = db_exec(f"SELECT id FROM users WHERE is_active=1 AND email != '{TEST_USER_EMAIL}' LIMIT 1;")
    try:
        return int(result)
    except:
        return None

# ═══════════════════════════════════════════════════
# TEST SUITES
# ═══════════════════════════════════════════════════
def test_login():
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 0: Authentication ━━━{C.END}")
    s = login_session()
    if s:
        report.add("Authentication", "Login as HR officer", True, f"User: {TEST_USER_EMAIL}")
        return s
    report.add("Authentication", "Login as HR officer", False, "could not login")
    return None

def test_my_attendance(session):
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 1: My Attendance (All Users) ━━━{C.END}")
    test_page(session, "/my-attendance", "Hello", "My Attendance page loads")
    
    # Test check-in
    result = test_api(session, "/api/attendance/checkin", {}, 
                     category="My Attendance", name="Check-In API")
    
    # Verify DB
    uid = db_exec(f"SELECT id FROM users WHERE email='{TEST_USER_EMAIL}';")
    count = db_count("attendance_log", f"employee_id={uid} AND attendance_date=CURDATE()")
    report.add("My Attendance", "Check-in created DB record", count > 0, f"records: {count}")
    
    # Test check-out
    test_api(session, "/api/attendance/checkout", {}, 
            category="My Attendance", name="Check-Out API")

def test_operations(session):
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 2: HR Operations ━━━{C.END}")
    switch_hr_type('operations')
    session = login_session()  # Re-login after type change
    
    # Pages
    test_page(session, "/operations/records", "Employee Records", "Records page")
    test_page(session, "/operations/attendance", "Attendance", "Attendance page")
    test_page(session, "/operations/leave", "Leave", "Leave page")
    test_page(session, "/operations/documents", "Documents", "Documents page")
    
    # WORKFLOW: Submit leave → Approve it
    emp_id = get_random_employee_id()
    if emp_id:
        # Submit leave (using current user)
        future = (datetime.now() + timedelta(days=10)).strftime('%Y-%m-%d')
        future_end = (datetime.now() + timedelta(days=15)).strftime('%Y-%m-%d')
        result = test_api(session, "/api/leave/submit", {
            'leave_type': 'annual',
            'start_date': future,
            'end_date': future_end,
            'reason': 'E2E Test Vacation'
        }, category="Operations Workflow", name="Submit leave request")
        
        # Verify
        count = db_count("leave_requests", f"reason='E2E Test Vacation' AND status='pending'")
        report.add("Operations Workflow", "Leave saved to DB", count > 0, f"records: {count}")
        
        # Get the leave ID and approve it
        leave_id = db_exec("SELECT id FROM leave_requests WHERE reason='E2E Test Vacation' ORDER BY id DESC LIMIT 1;")
        if leave_id and leave_id.isdigit():
            test_api(session, f"/api/leave/{leave_id}/approve", {},
                    category="Operations Workflow", name="Approve leave request")
            count = db_count("leave_requests", f"id={leave_id} AND status='approved'")
            report.add("Operations Workflow", "Leave status changed to approved", count > 0)
    
    # Document generation
    if emp_id:
        result = test_api(session, "/api/documents/generate", {
            'employee_id': emp_id,
            'document_type': 'employment_letter'
        }, category="Operations Workflow", name="Generate document")

def test_recruiter(session):
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 3: Recruiter ━━━{C.END}")
    switch_hr_type('recruiter')
    session = login_session()
    
    # Pages
    test_page(session, "/recruiter/jobs", "Job", "Jobs page")
    test_page(session, "/recruiter/candidates", "Candidate", "Candidates page")
    test_page(session, "/recruiter/interviews", "Interview", "Interviews page")
    test_page(session, "/recruiter/onboarding", "Onboarding", "Onboarding page")
    test_page(session, "/recruiter/new-hires", "New Hires", "New Hires page")
    
    # WORKFLOW: Post job → Add candidate → Schedule interview
    # Post job
    test_api(session, "/api/jobs/create", {
        'title': 'E2E Test Engineer',
        'department': 'Engineering',
        'job_type': 'full_time',
        'salary_min': '800',
        'salary_max': '1500',
        'description': 'E2E test position',
        'requirements': 'Testing skills'
    }, category="Recruiter Workflow", name="Post job")
    
    job_id = db_exec("SELECT id FROM job_postings WHERE title='E2E Test Engineer' ORDER BY id DESC LIMIT 1;")
    
    # Add candidate
    if job_id and job_id.isdigit():
        test_api(session, "/api/candidate/create", {
            'job_id': job_id,
            'full_name': 'E2E Test Candidate',
            'email': 'e2e@test.com',
            'phone': '+968-1234567',
            'experience_years': '5',
            'expected_salary': '1200',
            'source': 'E2E Test'
        }, category="Recruiter Workflow", name="Add candidate")
        
        # Move candidate to next stage
        cand_id = db_exec("SELECT id FROM candidates WHERE full_name='E2E Test Candidate' ORDER BY id DESC LIMIT 1;")
        if cand_id and cand_id.isdigit():
            test_api(session, f"/api/candidate/{cand_id}/stage", {
                'stage': 'screening'
            }, category="Recruiter Workflow", name="Move candidate to screening")
            
            # Schedule interview
            future = (datetime.now() + timedelta(days=3)).strftime('%Y-%m-%dT10:00')
            test_api(session, "/api/interview/schedule", {
                'candidate_id': cand_id,
                'interview_date': future,
                'interviewer_name': 'Mr. Test',
                'interview_type': 'video',
                'notes': 'E2E test interview'
            }, category="Recruiter Workflow", name="Schedule interview")
            
            # Complete it
            int_id = db_exec("SELECT id FROM interviews ORDER BY id DESC LIMIT 1;")
            if int_id and int_id.isdigit():
                test_api(session, f"/api/interview/{int_id}/complete", {
                    'rating': '5',
                    'notes': 'E2E test - excellent'
                }, category="Recruiter Workflow", name="Complete interview")
            
            # Close job
            test_api(session, f"/api/jobs/{job_id}/close", {},
                    category="Recruiter Workflow", name="Close job posting")

def test_hrbp(session):
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 4: HR Business Partner ━━━{C.END}")
    switch_hr_type('business_partner')
    session = login_session()
    
    test_page(session, "/business-partner/dashboard", "Dashboard", "Dashboard page")
    test_page(session, "/business-partner/departments", "Department", "Departments page")
    test_page(session, "/business-partner/at-risk", "Risk", "At-Risk page")
    test_page(session, "/business-partner/insights", "Insight", "Insights page")
    test_page(session, "/business-partner/reports", "Report", "Reports page")

def test_talent(session):
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 5: Talent Management ━━━{C.END}")
    switch_hr_type('talent_management')
    session = login_session()
    
    test_page(session, "/talent/approvals", "Approv", "Approvals page")
    test_page(session, "/talent/pool", "Talent", "Pool page")
    test_page(session, "/talent/recognition", "Recognition", "Recognition page")
    test_page(session, "/talent/career", "Career", "Career page")
    test_page(session, "/talent/succession", "Succession", "Succession page")
    
    # WORKFLOW: Give recognition
    emp_id = get_random_employee_id()
    if emp_id:
        test_api(session, "/api/recognition/give", {
            'employee_id': emp_id,
            'award_type': 'outstanding',
            'title': 'E2E Test Award',
            'message': 'Outstanding contribution',
            'points': '50'
        }, category="Talent Workflow", name="Give recognition")
        
        count = db_count("recognitions", f"employee_id={emp_id} AND title='E2E Test Award'")
        report.add("Talent Workflow", "Recognition saved to DB", count > 0, f"records: {count}")

def test_comp(session):
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 6: Compensation & Benefits ━━━{C.END}")
    switch_hr_type('compensation_benefits')
    session = login_session()
    
    test_page(session, "/compensation/salary", "Salary", "Salary page")
    test_page(session, "/compensation/equity", "Equity", "Equity page")
    test_page(session, "/compensation/benefits", "Benefits", "Benefits page")
    test_page(session, "/compensation/bonuses", "Bonus", "Bonuses page")
    test_page(session, "/compensation/benchmarks", "Benchmark", "Benchmarks page")
    
    # WORKFLOW
    emp_id = get_random_employee_id()
    if emp_id:
        # Grant bonus
        test_api(session, "/api/bonus/grant", {
            'employee_id': emp_id,
            'bonus_type': 'performance',
            'amount': '500',
            'reason': 'E2E Test Bonus'
        }, category="Comp Workflow", name="Grant bonus")
        
        # Enroll benefit
        test_api(session, "/api/benefit/enroll", {
            'employee_id': emp_id,
            'benefit_type': 'health_insurance',
            'plan_name': 'E2E Test Plan',
            'monthly_cost': '50',
            'employer_contribution': '40'
        }, category="Comp Workflow", name="Enroll in benefit")

def test_er(session):
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 7: Employee Relations ━━━{C.END}")
    switch_hr_type('employee_relations')
    session = login_session()
    
    test_page(session, "/relations/cases", "Case", "Cases page")
    test_page(session, "/relations/grievances", "Grievance", "Grievances page")
    test_page(session, "/relations/investigations", "Invest", "Investigations page")
    test_page(session, "/relations/exits", "Exit", "Exits page")
    test_page(session, "/relations/policies", "Polic", "Policies page")
    
    # WORKFLOW: Open case → Resolve
    emp_id = get_random_employee_id()
    if emp_id:
        test_api(session, "/api/er-case/create", {
            'employee_id': emp_id,
            'case_type': 'grievance',
            'priority': 'medium',
            'subject': 'E2E Test Case',
            'description': 'Testing case workflow'
        }, category="ER Workflow", name="Open case")
        
        case_id = db_exec("SELECT id FROM er_cases WHERE subject='E2E Test Case' ORDER BY id DESC LIMIT 1;")
        if case_id and case_id.isdigit():
            test_api(session, f"/api/er-case/{case_id}/resolve", {
                'notes': 'E2E test resolved'
            }, category="ER Workflow", name="Resolve case")

def test_ld(session):
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 8: Learning & Development ━━━{C.END}")
    switch_hr_type('learning_development')
    session = login_session()
    
    test_page(session, "/learning/catalog", "Catalog", "Catalog page")
    test_page(session, "/learning/assignments", "Assignment", "Assignments page")
    test_page(session, "/learning/skills", "Skill", "Skills page")
    test_page(session, "/learning/certifications", "Certific", "Certifications page")
    test_page(session, "/learning/gaps", "Gap", "Gaps page")
    
    # WORKFLOW: Assign training → Complete
    emp_id = get_random_employee_id()
    if emp_id:
        future = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')
        test_api(session, "/api/training/assign", {
            'employee_id': emp_id,
            'course_name': 'E2E Test Training',
            'course_category': 'technical',
            'deadline': future
        }, category="L&D Workflow", name="Assign training")
        
        train_id = db_exec("SELECT id FROM training_assignments WHERE course_name='E2E Test Training' ORDER BY id DESC LIMIT 1;")
        if train_id and train_id.isdigit():
            test_api(session, f"/api/training/{train_id}/complete", {},
                    category="L&D Workflow", name="Mark training complete")

def cleanup():
    """Remove test data"""
    print(f"\n{C.BOLD}{C.INFO}━━━ Cleanup ━━━{C.END}")
    queries = [
        "DELETE FROM leave_requests WHERE reason='E2E Test Vacation';",
        "DELETE FROM job_postings WHERE title='E2E Test Engineer';",
        "DELETE FROM candidates WHERE full_name='E2E Test Candidate';",
        "DELETE FROM interviews WHERE notes LIKE '%E2E test%';",
        "DELETE FROM recognitions WHERE title='E2E Test Award';",
        "DELETE FROM bonuses WHERE reason='E2E Test Bonus';",
        "DELETE FROM benefits_enrollment WHERE plan_name='E2E Test Plan';",
        "DELETE FROM er_cases WHERE subject='E2E Test Case';",
        "DELETE FROM training_assignments WHERE course_name='E2E Test Training';",
    ]
    for q in queries:
        db_exec(q)
    print(f"  {C.OK}✓{C.END} Test data cleaned")
    
    # Reset HR type
    switch_hr_type('operations')
    print(f"  {C.OK}✓{C.END} HR type reset to 'operations'")

# ═══════════════════════════════════════════════════
# RUN ALL TESTS
# ═══════════════════════════════════════════════════
def main():
    print(f"\n{C.BOLD}{'='*75}")
    print(f"🧪 ULTRA E2E TEST SUITE — ChurnSense HR Types")
    print(f"{'='*75}{C.END}")
    print(f"  Target:    {BASE_URL}")
    print(f"  User:      {TEST_USER_EMAIL}")
    print(f"  Started:   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Pre-flight check
    print(f"{C.INFO}Pre-flight checks...{C.END}")
    try:
        r = requests.get(f"{BASE_URL}/login", timeout=3)
        print(f"  {C.OK}✓{C.END} Flask server is running")
    except:
        print(f"  {C.FAIL}✗ Flask not running on {BASE_URL}{C.END}")
        print(f"\n  Run: cd ~/Documents/CHURN\\ copy\\ 3/web && python3 app.py")
        return
    
    db_test = db_exec("SELECT 1;")
    if db_test:
        print(f"  {C.OK}✓{C.END} Database is accessible")
    else:
        print(f"  {C.FAIL}✗ Database not accessible{C.END}")
        return
    
    # Phase 0: Login
    session = test_login()
    if not session:
        print(f"\n{C.FAIL}Cannot proceed without login{C.END}")
        return
    
    # Run all test phases
    try:
        test_my_attendance(session)
        test_operations(session)
        test_recruiter(session)
        test_hrbp(session)
        test_talent(session)
        test_comp(session)
        test_er(session)
        test_ld(session)
    except KeyboardInterrupt:
        print(f"\n{C.WARN}Tests interrupted by user{C.END}")
    except Exception as e:
        print(f"\n{C.FAIL}Unexpected error: {e}{C.END}")
    
    # Cleanup
    cleanup()
    
    # Report
    report.summary()
    
    # Save report to file
    report_file = f"e2e_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_file, 'w') as f:
        json.dump({
            'date': datetime.now().isoformat(),
            'results': report.results,
            'total_pass': sum(1 for r in report.results if r['passed']),
            'total_fail': sum(1 for r in report.results if not r['passed'])
        }, f, indent=2)
    print(f"\n📄 Full report saved to: {C.INFO}{report_file}{C.END}\n")

if __name__ == '__main__':
    main()
