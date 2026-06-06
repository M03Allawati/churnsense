"""
═══════════════════════════════════════════════════════════════
DEBUG 302 REDIRECTS - Why some pages fail?
═══════════════════════════════════════════════════════════════
"""
import requests, subprocess, time

BASE_URL = "http://127.0.0.1:5002"
TEST_EMAIL = "flowerallawati3@gmail.com"
TEST_PASS = "Demo@2026"

def db_exec(sql):
    result = subprocess.run([
        "docker", "exec", "churn_mysql_v2", "mysql",
        "-uroot", "-proot1234", "churn_db_v2", "-N", "-B", "-e", sql
    ], capture_output=True, text=True, timeout=10)
    return result.stdout.strip()

def switch_hr_type(hr_type):
    db_exec(f"UPDATE users SET hr_officer_type='{hr_type}' WHERE email='{TEST_EMAIL}';")

def login():
    s = requests.Session()
    s.get(f"{BASE_URL}/login")
    s.post(f"{BASE_URL}/login", data={'email': TEST_EMAIL, 'password': TEST_PASS}, allow_redirects=True)
    return s

print("="*70)
print("🔍 DEBUG 302 REDIRECTS")
print("="*70)

# Test for each HR type, check which pages return 302
HR_TYPES_PAGES = {
    'business_partner': [
        '/business-partner/dashboard',
        '/business-partner/departments',
        '/business-partner/at-risk',
        '/business-partner/insights',
        '/business-partner/reports',
    ],
    'compensation_benefits': [
        '/compensation/salary',
        '/compensation/equity',
        '/compensation/benefits',
        '/compensation/bonuses',
        '/compensation/benchmarks',
    ],
    'learning_development': [
        '/learning/catalog',
        '/learning/assignments',
        '/learning/skills',
        '/learning/certifications',
        '/learning/gaps',
    ],
}

for hr_type, pages in HR_TYPES_PAGES.items():
    print(f"\n━━━ Testing as {hr_type} ━━━")
    switch_hr_type(hr_type)
    time.sleep(0.3)
    
    s = login()
    
    # Verify DB state
    actual_type = db_exec(f"SELECT hr_officer_type FROM users WHERE email='{TEST_EMAIL}';")
    print(f"  DB hr_officer_type: '{actual_type}'")
    
    # Test session - visit dashboard first to verify logged in
    r = s.get(f"{BASE_URL}/dashboard", allow_redirects=False)
    print(f"  /dashboard: HTTP {r.status_code}")
    if r.status_code == 302:
        print(f"    Redirected to: {r.headers.get('Location')}")
    
    for url in pages:
        r = s.get(f"{BASE_URL}{url}", allow_redirects=False)
        status = r.status_code
        location = r.headers.get('Location', '') if status in [301,302,303] else ''
        marker = "✓" if status == 200 else "✗"
        print(f"  {marker} {url} → HTTP {status} {('→ ' + location) if location else ''}")

# Reset
print("\n" + "="*70)
print("Resetting to operations ...")
switch_hr_type('operations')
print("Done")
