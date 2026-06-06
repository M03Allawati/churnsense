"""
Quick test: Print session contents from working vs failing routes
"""
import requests, subprocess, time

BASE_URL = "http://127.0.0.1:5002"

def db_exec(sql):
    r = subprocess.run([
        "docker", "exec", "churn_mysql_v2", "mysql",
        "-uroot", "-proot1234", "churn_db_v2", "-N", "-B", "-e", sql
    ], capture_output=True, text=True, timeout=10)
    return r.stdout.strip()

def login():
    s = requests.Session()
    s.get(f"{BASE_URL}/login")
    s.post(f"{BASE_URL}/login", data={
        'email': 'flowerallawati3@gmail.com', 'password': 'Demo@2026'
    }, allow_redirects=True)
    return s

# Switch to business_partner
db_exec("UPDATE users SET hr_officer_type='business_partner' WHERE email='flowerallawati3@gmail.com';")
print("DB updated to business_partner")
print("DB shows:", db_exec("SELECT hr_officer_type FROM users WHERE email='flowerallawati3@gmail.com';"))

# Fresh login
s = login()

print("\nNow testing routes:")
print(f"  /dashboard:                       HTTP {s.get(f'{BASE_URL}/dashboard', allow_redirects=False).status_code}")
print(f"  /business-partner/dashboard:      HTTP {s.get(f'{BASE_URL}/business-partner/dashboard', allow_redirects=False).status_code}")
print(f"  /business-partner/departments:    HTTP {s.get(f'{BASE_URL}/business-partner/departments', allow_redirects=False).status_code}")
print(f"  /business-partner/at-risk:        HTTP {s.get(f'{BASE_URL}/business-partner/at-risk', allow_redirects=False).status_code}")
print(f"  /business-partner/insights:       HTTP {s.get(f'{BASE_URL}/business-partner/insights', allow_redirects=False).status_code}")

# Check session via dashboard - look for clues in HTML
print("\nFetching dashboard and looking for session info ...")
r = s.get(f"{BASE_URL}/dashboard")
print(f"  Status: {r.status_code}")
print(f"  Cookies: {dict(s.cookies)}")
# Check if role visible in page
if 'business_partner' in r.text.lower() or 'Business Partner' in r.text:
    print("  ✓ business_partner appears in page")
if 'operations' in r.text.lower():
    print("  ⚠ 'operations' also appears (might be old session?)")

# Test with explicit session reset
print("\n\nTrying with fresh session ...")
s2 = requests.Session()
r1 = s2.get(f"{BASE_URL}/login")
print(f"  GET /login: {r1.status_code}")
r2 = s2.post(f"{BASE_URL}/login", data={
    'email': 'flowerallawati3@gmail.com', 'password': 'Demo@2026'
}, allow_redirects=False)
print(f"  POST /login: {r2.status_code} → {r2.headers.get('Location')}")
print(f"  Session cookies: {dict(s2.cookies)}")

# Follow redirect
if r2.status_code == 302:
    final = s2.get(BASE_URL + r2.headers['Location'], allow_redirects=False)
    print(f"  Final: {final.status_code}")

# Test routes
print("\n  Testing routes on fresh session:")
for url in ['/business-partner/dashboard', '/business-partner/departments', '/business-partner/insights']:
    r = s2.get(f"{BASE_URL}{url}", allow_redirects=False)
    print(f"    {url}: HTTP {r.status_code}")
