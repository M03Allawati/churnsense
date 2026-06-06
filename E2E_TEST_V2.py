"""
═══════════════════════════════════════════════════════════════
ULTRA E2E TEST v2 — With 2FA OTP Support
═══════════════════════════════════════════════════════════════
Reads OTP from DB (otp_codes table) and completes 2FA automatically.
"""
import requests
import subprocess
import time
import json
from datetime import datetime, timedelta

# CONFIG
BASE_URL = "http://127.0.0.1:5002"
TEST_USER_EMAIL = "flowerallawati3@gmail.com"
TEST_USER_PASSWORD = "Demo@2026"
DB_CONTAINER = "churn_mysql_v2"
DB_PASS = "root1234"
DB_NAME = "churn_db_v2"

class C:
    OK = '\033[92m'; FAIL = '\033[91m'; WARN = '\033[93m'
    INFO = '\033[96m'; BOLD = '\033[1m'; END = '\033[0m'

# ═══════════════════════════════════════════════════
# Test Results Tracker
# ═══════════════════════════════════════════════════
class TestReport:
    def __init__(self):
        self.results = []
        self.start_time = datetime.now()
    
    def add(self, category, test_name, passed, details=""):
        self.results.append({
            'category': category, 'test': test_name,
            'passed': passed, 'details': details,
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
            if r['passed']: by_cat[cat]['pass'] += 1
            else:
                by_cat[cat]['fail'] += 1
                by_cat[cat]['failed_tests'].append((r['test'], r['details']))
        
        total_pass = sum(c['pass'] for c in by_cat.values())
        total_fail = sum(c['fail'] for c in by_cat.values())
        total = total_pass + total_fail
        
        for cat, stats in by_cat.items():
            pct = (stats['pass'] / (stats['pass'] + stats['fail']) * 100) if (stats['pass'] + stats['fail']) else 0
            color = C.OK if pct >= 80 else (C.WARN if pct >= 50 else C.FAIL)
            print(f"\n  {color}{cat}{C.END}: {C.OK}✓{stats['pass']}{C.END} | {C.FAIL}✗{stats['fail']}{C.END} | {pct:.0f}%")
            if stats['failed_tests']:
                for name, details in stats['failed_tests'][:8]:
                    print(f"    {C.FAIL}✗{C.END} {name}: {details[:80]}")
        
        overall_pct = (total_pass / total * 100) if total else 0
        color = C.OK if overall_pct >= 80 else (C.WARN if overall_pct >= 50 else C.FAIL)
        print(f"\n{'='*75}")
        print(f"  {C.BOLD}OVERALL: {color}{total_pass}/{total} ({overall_pct:.1f}%){C.END}")
        print(f"  Duration: {(datetime.now() - self.start_time).total_seconds():.1f}s")
        print(f"{'='*75}\n")

report = TestReport()

# ═══════════════════════════════════════════════════
# DB Helper
# ═══════════════════════════════════════════════════
def db_exec(sql):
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
    db_exec(f"UPDATE users SET hr_officer_type='{hr_type}' WHERE email='{TEST_USER_EMAIL}';")

def db_count(table, where=""):
    where_clause = f" WHERE {where}" if where else ""
    result = db_exec(f"SELECT COUNT(*) FROM {table}{where_clause};")
    try: return int(result)
    except: return 0

def get_random_employee_id():
    result = db_exec(f"SELECT id FROM users WHERE is_active=1 AND email != '{TEST_USER_EMAIL}' LIMIT 1;")
    try: return int(result)
    except: return None

# ═══════════════════════════════════════════════════
# LOGIN WITH 2FA SUPPORT
# ═══════════════════════════════════════════════════
def login_session():
    """Login with OTP 2FA support"""
    session = requests.Session()
    
    try:
        # Step 1: Get login page (sets cookies)
        session.get(f"{BASE_URL}/login", timeout=5)
        
        # Step 2: Submit login credentials
        r = session.post(f"{BASE_URL}/login", data={
            'email': TEST_USER_EMAIL,
            'password': TEST_USER_PASSWORD
        }, allow_redirects=False, timeout=5)
        
        if r.status_code not in [302, 303]:
            print(f"  {C.FAIL}Login failed: expected redirect, got {r.status_code}{C.END}")
            return None
        
        # Step 3: Check if redirected to OTP verification
        location = r.headers.get('Location', '')
        if 'verify-otp' in location:
            # Step 4: Read OTP from DB
            user_id = db_exec(f"SELECT id FROM users WHERE email='{TEST_USER_EMAIL}';")
            if not user_id:
                print(f"  {C.FAIL}User not found in DB{C.END}")
                return None
            
            # Get the most recent OTP for this user
            otp_code = db_exec(f"""
                SELECT code FROM otp_codes 
                WHERE user_id={user_id} AND purpose='login' 
                AND expires_at > NOW()
                ORDER BY id DESC LIMIT 1;
            """)
            
            if not otp_code or not otp_code.isdigit():
                print(f"  {C.FAIL}OTP not found in DB: {otp_code}{C.END}")
                return None
            
            # Step 5: Submit OTP
            r2 = session.post(f"{BASE_URL}/verify-otp", data={
                'otp_code': otp_code,
                'action': 'verify'
            }, allow_redirects=False, timeout=5)
            
            if r2.status_code not in [302, 303]:
                # Try other common field names
                for field in ['otp', 'code', 'verification_code']:
                    r2 = session.post(f"{BASE_URL}/verify-otp", data={
                        field: otp_code,
                        'action': 'verify'
                    }, allow_redirects=False, timeout=5)
                    if r2.status_code in [302, 303]:
                        break
            
            if r2.status_code in [302, 303]:
                # Verify we're logged in by visiting dashboard
                r3 = session.get(f"{BASE_URL}/dashboard", allow_redirects=False)
                if r3.status_code == 200:
                    return session
                elif r3.status_code in [302, 303] and 'login' not in r3.headers.get('Location', ''):
                    return session
        elif 'dashboard' in location.lower() or location == '/' or 'login' not in location:
            # Direct login without 2FA
            return session
    except Exception as e:
        print(f"  {C.FAIL}Login error: {e}{C.END}")
    
    return None

# ═══════════════════════════════════════════════════
# Test Helpers
# ═══════════════════════════════════════════════════
def test_page(session, url, expected_text=None, name=None, category="Page Access"):
    name = name or url
    try:
        resp = session.get(f"{BASE_URL}{url}", timeout=5, allow_redirects=False)
        
        # Check if redirected to login (means session expired)
        if resp.status_code in [302, 303]:
            loc = resp.headers.get('Location', '')
            if 'login' in loc.lower():
                report.add(category, name, False, "session expired - redirected to login")
                return False
        
        if resp.status_code == 200:
            if expected_text and expected_text.lower() not in resp.text.lower():
                # Check if got login page
                if 'Sign In' in resp.text:
                    report.add(category, name, False, "got login page (auth failed)")
                else:
                    report.add(category, name, False, f"missing: '{expected_text}'")
                return False
            report.add(category, name, True, f"HTTP 200")
            return True
        else:
            report.add(category, name, False, f"HTTP {resp.status_code}")
            return False
    except Exception as e:
        report.add(category, name, False, str(e)[:50])
        return False

def test_api(session, url, data, expected_success=True, category="API", name=None):
    name = name or url
    try:
        resp = session.post(f"{BASE_URL}{url}", data=data, timeout=5, allow_redirects=False)
        
        # Check redirect to login
        if resp.status_code in [302, 303]:
            loc = resp.headers.get('Location', '')
            if 'login' in loc.lower():
                report.add(category, name, False, "session expired")
                return None
        
        try:
            jdata = resp.json()
        except:
            # Maybe got HTML (auth issue)
            if 'Sign In' in resp.text:
                report.add(category, name, False, "got login page")
            else:
                report.add(category, name, False, f"non-JSON (HTTP {resp.status_code})")
            return None
        
        if expected_success and not jdata.get('success'):
            report.add(category, name, False, jdata.get('message', 'unknown error')[:80])
            return None
        report.add(category, name, True, jdata.get('message', 'OK')[:60])
        return jdata
    except Exception as e:
        report.add(category, name, False, str(e)[:50])
        return None

# ═══════════════════════════════════════════════════
# RE-LOGIN HELPER (for switching HR types)
# ═══════════════════════════════════════════════════
def relogin_with_type(hr_type):
    """Switch HR type and re-login"""
    switch_hr_type(hr_type)
    time.sleep(0.3)
    return login_session()

# ═══════════════════════════════════════════════════
# TEST PHASES
# ═══════════════════════════════════════════════════
def test_login():
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 0: Authentication (with 2FA) ━━━{C.END}")
    s = login_session()
    if s:
        report.add("Authentication", "Login + 2FA OTP", True, "session established")
        # Verify with a protected page
        r = s.get(f"{BASE_URL}/dashboard", allow_redirects=False)
        if r.status_code == 200:
            report.add("Authentication", "Dashboard accessible", True)
        else:
            report.add("Authentication", "Dashboard accessible", False, f"HTTP {r.status_code}")
        return s
    report.add("Authentication", "Login + 2FA OTP", False, "could not establish session")
    return None

def test_my_attendance(session):
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 1: My Attendance ━━━{C.END}")
    test_page(session, "/my-attendance", "Hello", "My Attendance page")
    
    test_api(session, "/api/attendance/checkin", {}, category="My Attendance", name="Check-In API")
    uid = db_exec(f"SELECT id FROM users WHERE email='{TEST_USER_EMAIL}';")
    count = db_count("attendance_log", f"employee_id={uid} AND attendance_date=CURDATE()")
    report.add("My Attendance", "Check-in created DB record", count > 0, f"records: {count}")
    test_api(session, "/api/attendance/checkout", {}, category="My Attendance", name="Check-Out API")

def test_operations():
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 2: HR Operations ━━━{C.END}")
    session = relogin_with_type('operations')
    if not session:
        report.add("Operations", "Login as operations", False, "session failed")
        return
    
    test_page(session, "/operations/records", "Employee", "Records page")
    test_page(session, "/operations/attendance", "Attendance", "Attendance page")
    test_page(session, "/operations/leave", "Leave", "Leave page")
    test_page(session, "/operations/documents", "Document", "Documents page")
    
    # WORKFLOW
    emp_id = get_random_employee_id()
    if emp_id:
        future = (datetime.now() + timedelta(days=10)).strftime('%Y-%m-%d')
        future_end = (datetime.now() + timedelta(days=15)).strftime('%Y-%m-%d')
        test_api(session, "/api/leave/submit", {
            'leave_type': 'annual',
            'start_date': future, 'end_date': future_end,
            'reason': 'E2E Test Vacation'
        }, category="Operations Workflow", name="Submit leave request")
        
        count = db_count("leave_requests", "reason='E2E Test Vacation' AND status='pending'")
        report.add("Operations Workflow", "Leave saved to DB", count > 0, f"records: {count}")
        
        leave_id = db_exec("SELECT id FROM leave_requests WHERE reason='E2E Test Vacation' ORDER BY id DESC LIMIT 1;")
        if leave_id and leave_id.isdigit():
            test_api(session, f"/api/leave/{leave_id}/approve", {},
                    category="Operations Workflow", name="Approve leave request")
            count = db_count("leave_requests", f"id={leave_id} AND status='approved'")
            report.add("Operations Workflow", "Leave status → approved", count > 0)
        
        test_api(session, "/api/documents/generate", {
            'employee_id': emp_id, 'document_type': 'employment_letter'
        }, category="Operations Workflow", name="Generate document")

def test_recruiter():
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 3: Recruiter ━━━{C.END}")
    session = relogin_with_type('recruiter')
    if not session:
        report.add("Recruiter", "Login", False)
        return
    
    test_page(session, "/recruiter/jobs", "Job", "Jobs page")
    test_page(session, "/recruiter/candidates", "Candidate", "Candidates page")
    test_page(session, "/recruiter/interviews", "Interview", "Interviews page")
    test_page(session, "/recruiter/onboarding", "Onboarding", "Onboarding page")
    test_page(session, "/recruiter/new-hires", "Hire", "New Hires page")
    
    test_api(session, "/api/jobs/create", {
        'title': 'E2E Test Engineer', 'department': 'Engineering',
        'job_type': 'full_time', 'salary_min': '800', 'salary_max': '1500',
        'description': 'E2E test position', 'requirements': 'Testing skills'
    }, category="Recruiter Workflow", name="Post job")
    
    job_id = db_exec("SELECT id FROM job_postings WHERE title='E2E Test Engineer' ORDER BY id DESC LIMIT 1;")
    
    if job_id and job_id.isdigit():
        test_api(session, "/api/candidate/create", {
            'job_id': job_id, 'full_name': 'E2E Test Candidate',
            'email': 'e2e@test.com', 'phone': '+968-1234567',
            'experience_years': '5', 'expected_salary': '1200', 'source': 'E2E Test'
        }, category="Recruiter Workflow", name="Add candidate")
        
        cand_id = db_exec("SELECT id FROM candidates WHERE full_name='E2E Test Candidate' ORDER BY id DESC LIMIT 1;")
        if cand_id and cand_id.isdigit():
            test_api(session, f"/api/candidate/{cand_id}/stage", {'stage': 'screening'},
                    category="Recruiter Workflow", name="Move candidate to screening")
            
            future = (datetime.now() + timedelta(days=3)).strftime('%Y-%m-%dT10:00')
            test_api(session, "/api/interview/schedule", {
                'candidate_id': cand_id, 'interview_date': future,
                'interviewer_name': 'Mr. Test', 'interview_type': 'video',
                'notes': 'E2E test interview'
            }, category="Recruiter Workflow", name="Schedule interview")
            
            int_id = db_exec("SELECT id FROM interviews ORDER BY id DESC LIMIT 1;")
            if int_id and int_id.isdigit():
                test_api(session, f"/api/interview/{int_id}/complete", {
                    'rating': '5', 'notes': 'E2E test - excellent'
                }, category="Recruiter Workflow", name="Complete interview")
            
            test_api(session, f"/api/jobs/{job_id}/close", {},
                    category="Recruiter Workflow", name="Close job")

def test_hrbp():
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 4: HR Business Partner ━━━{C.END}")
    session = relogin_with_type('business_partner')
    if not session:
        report.add("HRBP", "Login", False)
        return
    
    test_page(session, "/business-partner/dashboard", "Workforce", "Dashboard")
    test_page(session, "/business-partner/departments", "Department", "Departments")
    test_page(session, "/business-partner/at-risk", "Risk", "At-Risk")
    test_page(session, "/business-partner/insights", "Insight", "Insights")
    test_page(session, "/business-partner/reports", "Report", "Reports")

def test_talent():
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 5: Talent Management ━━━{C.END}")
    session = relogin_with_type('talent_management')
    if not session:
        report.add("Talent", "Login", False)
        return
    
    test_page(session, "/talent/approvals", "Approv", "Approvals")
    test_page(session, "/talent/pool", "Pool", "Pool")
    test_page(session, "/talent/recognition", "Recognition", "Recognition")
    test_page(session, "/talent/career", "Career", "Career")
    test_page(session, "/talent/succession", "Succession", "Succession")
    
    emp_id = get_random_employee_id()
    if emp_id:
        test_api(session, "/api/recognition/give", {
            'employee_id': emp_id, 'award_type': 'outstanding',
            'title': 'E2E Test Award', 'message': 'Outstanding contribution',
            'points': '50'
        }, category="Talent Workflow", name="Give recognition")
        
        count = db_count("recognitions", f"employee_id={emp_id} AND title='E2E Test Award'")
        report.add("Talent Workflow", "Recognition saved", count > 0, f"records: {count}")

def test_comp():
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 6: Comp & Benefits ━━━{C.END}")
    session = relogin_with_type('compensation_benefits')
    if not session:
        report.add("Comp", "Login", False)
        return
    
    test_page(session, "/compensation/salary", "Salary", "Salary")
    test_page(session, "/compensation/equity", "Equity", "Equity")
    test_page(session, "/compensation/benefits", "Benefit", "Benefits")
    test_page(session, "/compensation/bonuses", "Bonus", "Bonuses")
    test_page(session, "/compensation/benchmarks", "Benchmark", "Benchmarks")
    
    emp_id = get_random_employee_id()
    if emp_id:
        test_api(session, "/api/bonus/grant", {
            'employee_id': emp_id, 'bonus_type': 'performance',
            'amount': '500', 'reason': 'E2E Test Bonus'
        }, category="Comp Workflow", name="Grant bonus")
        
        test_api(session, "/api/benefit/enroll", {
            'employee_id': emp_id, 'benefit_type': 'health_insurance',
            'plan_name': 'E2E Test Plan', 'monthly_cost': '50',
            'employer_contribution': '40'
        }, category="Comp Workflow", name="Enroll in benefit")

def test_er():
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 7: Employee Relations ━━━{C.END}")
    session = relogin_with_type('employee_relations')
    if not session:
        report.add("ER", "Login", False)
        return
    
    test_page(session, "/relations/cases", "Case", "Cases")
    test_page(session, "/relations/grievances", "Grievance", "Grievances")
    test_page(session, "/relations/investigations", "Invest", "Investigations")
    test_page(session, "/relations/exits", "Exit", "Exits")
    test_page(session, "/relations/policies", "Polic", "Policies")
    
    emp_id = get_random_employee_id()
    if emp_id:
        test_api(session, "/api/er-case/create", {
            'employee_id': emp_id, 'case_type': 'grievance',
            'priority': 'medium', 'subject': 'E2E Test Case',
            'description': 'Testing case workflow'
        }, category="ER Workflow", name="Open case")
        
        case_id = db_exec("SELECT id FROM er_cases WHERE subject='E2E Test Case' ORDER BY id DESC LIMIT 1;")
        if case_id and case_id.isdigit():
            test_api(session, f"/api/er-case/{case_id}/resolve", {'notes': 'E2E resolved'},
                    category="ER Workflow", name="Resolve case")

def test_ld():
    print(f"\n{C.BOLD}{C.INFO}━━━ Phase 8: Learning & Development ━━━{C.END}")
    session = relogin_with_type('learning_development')
    if not session:
        report.add("L&D", "Login", False)
        return
    
    test_page(session, "/learning/catalog", "Catalog", "Catalog")
    test_page(session, "/learning/assignments", "Assignment", "Assignments")
    test_page(session, "/learning/skills", "Skill", "Skills")
    test_page(session, "/learning/certifications", "Certific", "Certifications")
    test_page(session, "/learning/gaps", "Gap", "Gaps")
    
    emp_id = get_random_employee_id()
    if emp_id:
        future = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')
        test_api(session, "/api/training/assign", {
            'employee_id': emp_id, 'course_name': 'E2E Test Training',
            'course_category': 'technical', 'deadline': future
        }, category="L&D Workflow", name="Assign training")
        
        train_id = db_exec("SELECT id FROM training_assignments WHERE course_name='E2E Test Training' ORDER BY id DESC LIMIT 1;")
        if train_id and train_id.isdigit():
            test_api(session, f"/api/training/{train_id}/complete", {},
                    category="L&D Workflow", name="Mark complete")

def cleanup():
    print(f"\n{C.BOLD}{C.INFO}━━━ Cleanup ━━━{C.END}")
    for q in [
        "DELETE FROM leave_requests WHERE reason='E2E Test Vacation';",
        "DELETE FROM job_postings WHERE title='E2E Test Engineer';",
        "DELETE FROM candidates WHERE full_name='E2E Test Candidate';",
        "DELETE FROM interviews WHERE notes LIKE '%E2E test%';",
        "DELETE FROM recognitions WHERE title='E2E Test Award';",
        "DELETE FROM bonuses WHERE reason='E2E Test Bonus';",
        "DELETE FROM benefits_enrollment WHERE plan_name='E2E Test Plan';",
        "DELETE FROM er_cases WHERE subject='E2E Test Case';",
        "DELETE FROM training_assignments WHERE course_name='E2E Test Training';",
        "DELETE FROM otp_codes WHERE expires_at < NOW();",
    ]:
        db_exec(q)
    print(f"  {C.OK}✓{C.END} Test data cleaned")
    switch_hr_type('operations')
    print(f"  {C.OK}✓{C.END} HR type reset")

def main():
    print(f"\n{C.BOLD}{'='*75}")
    print(f"🧪 ULTRA E2E TEST v2 — With 2FA OTP Support")
    print(f"{'='*75}{C.END}")
    print(f"  Target:    {BASE_URL}")
    print(f"  User:      {TEST_USER_EMAIL}")
    print(f"  Started:   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Pre-flight
    print(f"{C.INFO}Pre-flight checks...{C.END}")
    try:
        requests.get(f"{BASE_URL}/login", timeout=3)
        print(f"  {C.OK}✓{C.END} Flask running")
    except:
        print(f"  {C.FAIL}✗ Flask not running{C.END}")
        return
    
    if db_exec("SELECT 1;"):
        print(f"  {C.OK}✓{C.END} Database accessible")
    else:
        print(f"  {C.FAIL}✗ DB not accessible{C.END}")
        return
    
    # Check otp_codes table
    if db_exec("SHOW TABLES LIKE 'otp_codes';"):
        print(f"  {C.OK}✓{C.END} otp_codes table exists")
    else:
        print(f"  {C.WARN}⚠ otp_codes table missing{C.END}")
    
    # Run tests
    session = test_login()
    if not session:
        print(f"\n{C.FAIL}Cannot continue without authentication{C.END}")
        report.summary()
        return
    
    try:
        test_my_attendance(session)
        test_operations()
        test_recruiter()
        test_hrbp()
        test_talent()
        test_comp()
        test_er()
        test_ld()
    except KeyboardInterrupt:
        print(f"\n{C.WARN}Interrupted{C.END}")
    except Exception as e:
        print(f"\n{C.FAIL}Error: {e}{C.END}")
        import traceback; traceback.print_exc()
    
    cleanup()
    report.summary()
    
    # Save report
    report_file = f"e2e_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_file, 'w') as f:
        json.dump({'date': datetime.now().isoformat(), 'results': report.results}, f, indent=2)
    print(f"📄 Report: {C.INFO}{report_file}{C.END}\n")

if __name__ == '__main__':
    main()
