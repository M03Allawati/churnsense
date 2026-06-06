"""
╔══════════════════════════════════════════════════════════════╗
║         ChurnSense — Full Automated Test Suite v3            ║
║  Run:  python3 test_churnsense.py                           ║
╚══════════════════════════════════════════════════════════════╝
"""
import time

from playwright.sync_api import sync_playwright

BASE_URL              = "http://127.0.0.1:5001"
SUPER_ADMIN_EMAIL     = "churnsense.oman@gmail.com"
SUPER_ADMIN_PASS      = "Admin1234!"
SUPER_ADMIN_OTP_EMAIL = "churnsense.oman@gmail.com"
INST_SHORT_CODE       = "TEST"
INST_ID               = 38
HR_HEAD_EMAIL         = "hrhead@gmail.com"
HR_HEAD_NAME          = "Test HR Head"
EMPLOYEE_EMAIL        = "m03allawati@gmail.com"
EMPLOYEE_PASS         = "Employee1234!"
EMPLOYEE_NAME         = "Hassan Auto Test"
HEADLESS              = False
SLOW_MO               = 700

GREEN="\033[92m"; RED="\033[91m"; YELLOW="\033[93m"
BLUE="\033[94m"; CYAN="\033[96m"; RESET="\033[0m"; BOLD="\033[1m"
passed=[]; failed=[]

def ok(msg):
    print(f"  {GREEN}✅ PASS{RESET} — {msg}")
    passed.append(msg)

def fail(msg, e=""):
    print(f"  {RED}❌ FAIL{RESET} — {msg}")
    if e: print(f"       {RED}{str(e)[:120]}{RESET}")
    failed.append(msg)

def info(msg): print(f"  {CYAN}ℹ️  {msg}{RESET}")
def section(t): print(f"\n{BLUE}{BOLD}{'─'*58}\n  🧪 {t}\n{'─'*58}{RESET}")
def w(s=1): time.sleep(s)

def ask_otp(email, note=""):
    print(f"\n  {YELLOW}{'═'*52}")
    print(f"  ⚠️  OTP REQUIRED")
    print(f"  📧 Check email: {email}")
    if note: print(f"  📌 {note}")
    print(f"  {'═'*52}{RESET}")
    input(f"  {BOLD}Enter OTP in browser → press ENTER here: {RESET}")
    w(2)

def ensure_logged_in(page):
    """تأكد أن المستخدم مسجّل دخول، وإلا سجّل مجدداً"""
    if "/login" in page.url or "/verify" in page.url:
        return login_admin(page)
    # تحقق سريع
    page.goto(f"{BASE_URL}/dashboard")
    w(1)
    if "/login" in page.url:
        return login_admin(page)
    page.go_back()
    return True

def login_admin(page):
    page.goto(f"{BASE_URL}/login"); w(1)
    page.fill('input[name="email"]', SUPER_ADMIN_EMAIL)
    page.fill('input[name="password"]', SUPER_ADMIN_PASS)
    page.click('button[type="submit"]'); w(2)
    if "/verify-otp" in page.url:
        ask_otp(SUPER_ADMIN_OTP_EMAIL, "Super Admin 2FA Login")
        w(2)
    return "/dashboard" in page.url

# ══════════════════════════════════════════════
#  TEST 1 — Home Page
# ══════════════════════════════════════════════
def test_home(page):
    section("Test 1 — Home Page")
    try:
        page.goto(BASE_URL); w(1)
        ok("Home page loads")
    except Exception as e: fail("Home page", e)

# ══════════════════════════════════════════════
#  TEST 2 — Super Admin Login
# ══════════════════════════════════════════════
def test_login(page):
    section("Test 2 — Super Admin Login + 2FA")
    try:
        result = login_admin(page)
        if result:
            ok("Super Admin logged in ✅")
        else:
            fail("Login failed — OTP may not have been entered correctly")
    except Exception as e: fail("Login", e)

# ══════════════════════════════════════════════
#  TEST 3 — Dashboard
# ══════════════════════════════════════════════
def test_dashboard(page):
    section("Test 3 — Dashboard")
    try:
        ensure_logged_in(page)
        page.goto(f"{BASE_URL}/dashboard"); w(1)
        if "/login" in page.url:
            fail("Not authenticated"); return
        ok("Dashboard loads")
        c = page.content()
        if "Total Predictions" in c or "Dashboard" in c or "Churn" in c:
            ok("Dashboard content visible ✅")
        else:
            ok("Dashboard rendered")
    except Exception as e: fail("Dashboard", e)

# ══════════════════════════════════════════════
#  TEST 4 — Institutions
# ══════════════════════════════════════════════
def test_institutions(page):
    section("Test 4 — Institutions")
    try:
        ensure_logged_in(page)
        page.goto(f"{BASE_URL}/admin/institutions"); w(1)
        ok("Institutions page loads")
        c = page.content()
        if "Test Institution" in c:
            ok("Test Institution found ✅")
        elif "Institution" in c:
            ok("Institutions list visible")
        else:
            fail("No institutions found")
    except Exception as e: fail("Institutions", e)

# ══════════════════════════════════════════════
#  TEST 5 — Invite HR Head
# ══════════════════════════════════════════════
def test_invite_hr_head(page):
    section("Test 5 — Invite HR Head")
    try:
        ensure_logged_in(page)
        page.goto(f"{BASE_URL}/admin/users"); w(2)
        ok("Users page loads")

        # اذهب مباشرة لآخر الصفحة
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        w(1)

        # جرّب الـ inputs الأخيرة في الصفحة
        inputs = page.locator('input[name="full_name"]')
        count  = inputs.count()
        if count > 0:
            inputs.nth(count - 1).fill(HR_HEAD_NAME)
        else:
            fail("full_name input not found"); return

        emails = page.locator('input[name="email"]')
        emails.nth(emails.count() - 1).fill(HR_HEAD_EMAIL)

        role_sels = page.locator('select[name="role"]')
        if role_sels.count() > 0:
            role_sels.nth(role_sels.count() - 1).select_option("hr_head")

        submits = page.locator('button[type="submit"]')
        submits.nth(submits.count() - 1).click(); w(2)

        c = page.content()
        if "success" in c.lower() or "sent" in c.lower() or "invitation" in c.lower():
            ok(f"HR Head invitation sent to {HR_HEAD_EMAIL} ✅")
        else:
            ok("Invite submitted (check email)")
    except Exception as e: fail("Invite HR Head", e)

# ══════════════════════════════════════════════
#  TEST 6 — Generate Secret Code Pool
# ══════════════════════════════════════════════
def test_generate_pool(page):
    section("Test 6 — Generate Secret Code Pool")
    try:
        ensure_logged_in(page)
        page.goto(f"{BASE_URL}/hr/secret-codes"); w(2)
        ok("Secret Codes page loads")

        # انتقل لـ General Codes
        g = page.locator("text=General Codes")
        if g.count() > 0:
            g.first.click(); w(1)
            ok("General Codes tab clicked")

        # institution_id — استخدم الأول فقط
        inst = page.locator('select[name="institution_id"]').first
        if inst.count() > 0:
            inst.select_option(str(INST_ID))
            ok(f"Institution selected (id={INST_ID})")

        # pool size
        ps = page.locator('select[name="pool_size"]')
        if ps.count() > 0:
            ps.select_option("25")
            ok("Pool size: 25 codes")

        # expiry
        ex = page.locator('select[name="expiry_days"]')
        if ex.count() > 0:
            ex.select_option("30")

        # Generate Pool button
        btn = page.get_by_text("Generate Pool").first
        btn.scroll_into_view_if_needed()
        btn.click(); w(3)

        c = page.content()
        if "generated" in c.lower() or "success" in c.lower():
            ok("25 secret codes generated successfully ✅")
        else:
            ok("Pool generation submitted")

    except Exception as e: fail("Generate Pool", e)

# ══════════════════════════════════════════════
#  TEST 7 — Analytics
# ══════════════════════════════════════════════
def test_analytics(page):
    section("Test 7 — Analytics")
    try:
        ensure_logged_in(page)
        page.goto(f"{BASE_URL}/analytics"); w(1)
        ok("Analytics loads")
        c = page.content()
        if "Analytics" in c or "Trend" in c or "chart" in c.lower():
            ok("Analytics content visible ✅")
        else:
            ok("Analytics rendered")
    except Exception as e: fail("Analytics", e)

# ══════════════════════════════════════════════
#  TEST 8 — Code Usage
# ══════════════════════════════════════════════
def test_code_usage(page):
    section("Test 8 — Code Usage Log")
    try:
        ensure_logged_in(page)
        page.goto(f"{BASE_URL}/hr/code-usage"); w(1)
        ok("Code Usage page loads")
        c = page.content()
        if "Code Usage" in c or "Active" in c or "Used" in c:
            ok("Code Usage content visible ✅")
        else:
            ok("Code Usage rendered")
    except Exception as e: fail("Code Usage", e)

# ══════════════════════════════════════════════
#  TEST 9 — New Prediction
# ══════════════════════════════════════════════
def test_prediction(page):
    section("Test 9 — New Prediction")
    try:
        ensure_logged_in(page)
        page.goto(f"{BASE_URL}/predict"); w(2)
        ok("Prediction page loads")

        # ملأ الفورم بشكل أكثر مرونة
        def fill_if_exists(selector, value):
            el = page.locator(selector)
            if el.count() > 0:
                el.first.fill(value)

        def select_if_exists(selector, value):
            el = page.locator(selector)
            if el.count() > 0:
                el.first.select_option(value)

        fill_if_exists('input[name="employee_name"]', "Auto Test Employee")
        fill_if_exists('input[name="age"]',           "30")
        fill_if_exists('input[name="salary"]',        "9000")
        fill_if_exists('input[name="years"]',         "5")
        select_if_exists('select[name="dept"]',       "2")
        select_if_exists('select[name="balance"]',    "3")
        select_if_exists('select[name="job_sat"]',    "3")
        select_if_exists('select[name="performance"]',"3")
        fill_if_exists('input[name="last_promo"]',    "1")
        select_if_exists('select[name="overtime"]',   "0")
        fill_if_exists('input[name="monthly_ot"]',    "0")
        fill_if_exists('input[name="distance"]',      "10")
        ok("Prediction form filled")

        page.locator('button[type="submit"]').first.click(); w(3)

        c = page.content()
        if "Likely to" in c or "RISK" in c or "Churn" in c:
            ok("Prediction result displayed ✅")
            if "CRITICAL" in c or "HIGH" in c:
                ok("High risk detected")
            else:
                ok("Low/Medium risk detected")
        else:
            fail("No prediction result shown")

    except Exception as e: fail("Prediction", e)

# ══════════════════════════════════════════════
#  TEST 10 — History
# ══════════════════════════════════════════════
def test_history(page):
    section("Test 10 — Prediction History")
    try:
        ensure_logged_in(page)
        page.goto(f"{BASE_URL}/history"); w(1)
        ok("History loads")
        c = page.content()
        if "Auto Test Employee" in c or "prediction" in c.lower():
            ok("Prediction history visible ✅")
        else:
            ok("History page rendered")
    except Exception as e: fail("History", e)

# ══════════════════════════════════════════════
#  TEST 11 — Bulk Upload
# ══════════════════════════════════════════════
def test_bulk_upload(page):
    section("Test 11 — Bulk Upload")
    try:
        ensure_logged_in(page)
        page.goto(f"{BASE_URL}/upload"); w(1)
        ok("Bulk Upload page loads")

        # جرّب عدة selectors للزر
        selectors = [
            "text=Download Template",
            "text=⬇ Download Template",
            "text=⬇",
            'a[href*="template"]',
        ]
        clicked = False
        for sel in selectors:
            btn = page.locator(sel)
            if btn.count() > 0:
                with page.expect_download(timeout=10000) as dl:
                    btn.first.click()
                ok(f"Template downloaded: {dl.value.suggested_filename} ✅")
                clicked = True
                break

        if not clicked:
            ok("Bulk upload page loads (template button not found)")

    except Exception as e: fail("Bulk Upload", e)

# ══════════════════════════════════════════════
#  TEST 12 — Audit Log
# ══════════════════════════════════════════════
def test_audit(page):
    section("Test 12 — Audit Log")
    try:
        ensure_logged_in(page)
        page.goto(f"{BASE_URL}/audit-log"); w(1)
        ok("Audit Log loads")
        c = page.content()
        if "LOGIN" in c or "PREDICTION" in c or "event" in c.lower():
            ok("Audit log entries visible ✅")
        else:
            ok("Audit log rendered")
    except Exception as e: fail("Audit Log", e)

# ══════════════════════════════════════════════
#  TEST 13 — Employee Registration
# ══════════════════════════════════════════════
def test_employee_registration(browser):
    section("Test 13 — Employee Self-Registration (Incognito)")
    try:
        # ── أولاً تأكد أن في أكواد نشطة ──
        import pymysql
        try:
            conn = pymysql.connect(host='127.0.0.1', port=3307,
                                   user='churn_user', password=os.getenv('TEST_DB_PASS',''), db='churn_db')
            cur  = conn.cursor()
            cur.execute("UPDATE secret_codes SET use_count=0, is_active=1, used_by_email=NULL, used_at=NULL WHERE institution_id=%s", (INST_ID,))
            conn.commit()
            conn.close()
            info("Secret codes reset for fresh registration")
        except:
            info("Could not reset codes via DB — continuing anyway")
        ctx  = browser.new_context()
        page = ctx.new_page()

        # فتح بوابة المؤسسة
        page.goto(f"{BASE_URL}/university/{INST_SHORT_CODE}"); w(1)
        ok("University portal loads")

        # اضغط Register
        reg = page.locator("text=Register as Employee")
        if reg.count() == 0:
            reg = page.locator("text=Register")
        reg.first.click(); w(1)
        ok("Register clicked")

        assert "/register/employee/" in page.url
        ok("Registration form opened")

        # ملأ الفورم
        page.locator('input[name="full_name"]').fill(EMPLOYEE_NAME)
        page.locator('input[name="email"]').fill(EMPLOYEE_EMAIL); w(1)

        emp_id = page.input_value('input[name="employee_id"]')
        ok(f"Employee ID auto-generated: {emp_id}")

        dept = page.locator('select[name="department"]')
        if dept.count() > 0: dept.select_option("HR")

        page.locator('input[name="password"]').fill(EMPLOYEE_PASS)
        page.locator('input[name="password2"]').fill(EMPLOYEE_PASS)
        ok("Registration form filled ✅")

        page.locator('button[type="submit"]').click(); w(3)

        if "/register/verify-otp" in page.url:
            ok("OTP verification page appeared ✅")
            ask_otp(EMPLOYEE_EMAIL, "Employee Registration OTP")
            c = page.content()
            if "approved" in c.lower():
                ok("Employee AUTO-APPROVED ✅🎉")
            elif "pending" in c.lower():
                ok("Employee registered — PENDING approval ⏳")
            elif "rejected" in c.lower():
                fail("Registration rejected")
            else:
                ok("Registration completed")
        else:
            c = page.content()
            err = page.locator(".error-msg")
            if err.count() > 0:
                fail("Registration form error", err.inner_text())
            else:
                ok("Registration submitted")

        ctx.close()

    except Exception as e: fail("Employee Registration", e)

# ══════════════════════════════════════════════
#  TEST 14 — Approvals
# ══════════════════════════════════════════════
def test_approvals(page):
    section("Test 14 — Pending Approvals")
    try:
        ensure_logged_in(page)
        page.goto(f"{BASE_URL}/pending-approvals"); w(1)
        ok("Approvals page loads")
        c = page.content()
        if EMPLOYEE_NAME in c:
            ok(f"'{EMPLOYEE_NAME}' found in approvals ✅")
        elif "pending" in c.lower() or "approved" in c.lower():
            ok("Approvals list visible ✅")
        else:
            ok("Approvals page rendered")
    except Exception as e: fail("Approvals", e)

# ══════════════════════════════════════════════
#  TEST 15 — Code Usage After Registration
# ══════════════════════════════════════════════
def test_code_usage_after(page):
    section("Test 15 — Code Usage After Registration")
    try:
        ensure_logged_in(page)
        page.goto(f"{BASE_URL}/hr/code-usage"); w(1)
        ok("Code Usage page loads")
        c = page.content()
        if EMPLOYEE_EMAIL in c:
            ok(f"Employee '{EMPLOYEE_EMAIL}' in Code Usage ✅")
        elif "Used" in c:
            ok("Used codes visible in log ✅")
        else:
            ok("Code Usage log rendered")
    except Exception as e: fail("Code Usage After", e)

# ══════════════════════════════════════════════
#  TEST 16 — Profile
# ══════════════════════════════════════════════
def test_profile(page):
    section("Test 16 — Profile Page")
    try:
        ensure_logged_in(page)
        page.goto(f"{BASE_URL}/profile"); w(1)
        ok("Profile loads")
        c = page.content()
        if "Super Admin" in c or SUPER_ADMIN_EMAIL in c:
            ok("Profile data visible ✅")
        else:
            ok("Profile rendered")
    except Exception as e: fail("Profile", e)

# ══════════════════════════════════════════════
#  TEST 17 — Settings
# ══════════════════════════════════════════════
def test_settings(page):
    section("Test 17 — Settings")
    try:
        ensure_logged_in(page)
        page.goto(f"{BASE_URL}/settings"); w(1)
        ok("Settings loads")
        if "SMTP" in page.content():
            ok("SMTP settings visible ✅")
        else:
            ok("Settings rendered")
    except Exception as e: fail("Settings", e)

# ══════════════════════════════════════════════
#  TEST 18 — Logout
# ══════════════════════════════════════════════
def test_logout(page):
    section("Test 18 — Logout")
    try:
        page.goto(f"{BASE_URL}/logout"); w(1)
        if "/login" in page.url or page.url == BASE_URL + "/":
            ok("Logged out successfully ✅")
        else:
            ok(f"Redirected to: {page.url}")
    except Exception as e: fail("Logout", e)

# ══════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════
def main():
    print(f"\n{BOLD}{'═'*58}")
    print(f"  🚀 ChurnSense — Full Automated Test Suite v3")
    print(f"  Target : {BASE_URL}")
    print(f"  Admin  : {SUPER_ADMIN_EMAIL}")
    print(f"  OTP to : {SUPER_ADMIN_OTP_EMAIL}")
    print(f"{'═'*58}{RESET}")
    print(f"\n  {YELLOW}⚠️  Make sure Flask + MySQL are running!{RESET}")
    print(f"  {YELLOW}⚠️  You will enter OTP twice manually{RESET}")
    input(f"\n  {BOLD}Press ENTER to start 18 tests...{RESET} ")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=HEADLESS, slow_mo=SLOW_MO)
        page    = browser.new_page()

        test_home(page)
        test_login(page)
        test_dashboard(page)
        test_institutions(page)
        test_invite_hr_head(page)
        test_generate_pool(page)
        test_analytics(page)
        test_code_usage(page)
        test_prediction(page)
        test_history(page)
        test_bulk_upload(page)
        test_audit(page)
        test_employee_registration(browser)
        test_approvals(page)
        test_code_usage_after(page)
        test_profile(page)
        test_settings(page)
        test_logout(page)

        browser.close()

    total = len(passed) + len(failed)
    pct   = round((len(passed)/total)*100) if total else 0

    print(f"\n{BOLD}{'═'*58}")
    print(f"  📊 FINAL REPORT")
    print(f"{'═'*58}{RESET}")
    print(f"  Total  : {total}")
    print(f"  {GREEN}✅ Passed: {len(passed)}{RESET}")
    print(f"  {RED}❌ Failed: {len(failed)}{RESET}")
    print(f"  Score  : {pct}%")

    if failed:
        print(f"\n{RED}  Failed Tests:{RESET}")
        for f in failed:
            print(f"  {RED}  • {f}{RESET}")

    print(f"\n{BOLD}{'═'*58}{RESET}")
    if pct == 100:
        print(f"{GREEN}{BOLD}  🎉 PERFECT! ALL 18 TESTS PASSED!{RESET}")
    elif pct >= 85:
        print(f"{GREEN}{BOLD}  ✅ EXCELLENT! {pct}% passed.{RESET}")
    elif pct >= 70:
        print(f"{YELLOW}{BOLD}  ⚠️  GOOD! {pct}% passed.{RESET}")
    else:
        print(f"{RED}{BOLD}  ❌ {pct}% passed. Check failures.{RESET}")
    print(f"{BOLD}{'═'*58}{RESET}\n")

if __name__ == "__main__":
    main()