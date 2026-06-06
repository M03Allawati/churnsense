"""
═══════════════════════════════════════════════════════════════
LOGIN DIAGNOSTIC — Find the right way to login
═══════════════════════════════════════════════════════════════
"""
import requests
import re

BASE_URL = "http://127.0.0.1:5002"

print("="*70)
print("🔍 LOGIN DIAGNOSTIC")
print("="*70)

# Step 1: Get login page and inspect it
print("\n[1/4] Fetching /login page ...")
session = requests.Session()
try:
    r = session.get(f"{BASE_URL}/login", timeout=5)
    print(f"   Status: {r.status_code}")
    print(f"   Final URL: {r.url}")
    print(f"   Content length: {len(r.text)} chars")
    
    # Find form
    forms = re.findall(r'<form[^>]*>(.*?)</form>', r.text, re.DOTALL | re.IGNORECASE)
    if forms:
        print(f"\n   Found {len(forms)} form(s)")
        # Find form action
        actions = re.findall(r'<form[^>]*action="([^"]*)"', r.text)
        methods = re.findall(r'<form[^>]*method="([^"]*)"', r.text)
        print(f"   Actions: {actions}")
        print(f"   Methods: {methods}")
        
        # Find input names
        for i, form in enumerate(forms[:2]):
            inputs = re.findall(r'<input[^>]*name="([^"]*)"[^>]*(?:type="([^"]*)")?', form)
            print(f"\n   Form #{i+1} inputs:")
            for name, type_ in inputs:
                if type_ != 'hidden':
                    print(f"      - name='{name}' type='{type_ or 'text'}'")
    
    # Look for CSRF
    csrf = re.search(r'name="csrf_token"\s+value="([^"]*)"', r.text)
    if csrf:
        print(f"\n   ⚠️ CSRF token detected: {csrf.group(1)[:20]}...")
    else:
        print(f"\n   ✓ No CSRF token")
        
except Exception as e:
    print(f"   ❌ Error: {e}")

# Step 2: Try common login combinations
print("\n[2/4] Testing login attempts ...")

attempts = [
    {'email': 'flowerallawati3@gmail.com', 'password': 'Demo@2026'},
    {'username': 'flowerallawati3@gmail.com', 'password': 'Demo@2026'},
    {'email': 'flowerallawati3@gmail.com', 'password': 'Demo@2026', 'remember': 'on'},
]

for i, payload in enumerate(attempts, 1):
    s = requests.Session()
    s.get(f"{BASE_URL}/login")  # Get cookies first
    try:
        r = s.post(f"{BASE_URL}/login", data=payload, allow_redirects=False, timeout=5)
        print(f"\n   Attempt {i} with fields {list(payload.keys())}:")
        print(f"      Status: {r.status_code}")
        print(f"      Location: {r.headers.get('Location', 'none')}")
        if r.status_code in [302, 303]:
            # Follow redirect
            redirect_url = r.headers.get('Location')
            if redirect_url:
                r2 = s.get(urljoin(BASE_URL, redirect_url) if not redirect_url.startswith('http') else redirect_url)
                print(f"      After redirect: {r2.url} ({r2.status_code})")
                if 'dashboard' in r2.url.lower() or 'home' in r2.url.lower():
                    print(f"      ✅ Looks like LOGIN SUCCESS!")
                    # Now test API
                    api_test = s.get(f"{BASE_URL}/api/attendance/checkin")
                    print(f"      API test: {api_test.status_code} - {api_test.text[:100]}")
    except Exception as e:
        print(f"      Error: {e}")

from urllib.parse import urljoin

# Step 3: Test with successful session
print("\n[3/4] Visiting protected page after login ...")
session = requests.Session()
session.get(f"{BASE_URL}/login")
r = session.post(f"{BASE_URL}/login", data={
    'email': 'flowerallawati3@gmail.com',
    'password': 'Demo@2026'
}, allow_redirects=True, timeout=5)
print(f"   Final URL after login POST: {r.url}")
print(f"   Cookies: {dict(session.cookies)}")

# Now test a protected page
r2 = session.get(f"{BASE_URL}/operations/records")
print(f"\n   /operations/records → {r2.status_code} ({r2.url})")
# Print first 300 chars to see what's loaded
print(f"   First 200 chars of response:")
print(f"   {r2.text[:200]}")

# Check for typical logged-in text
indicators = ['logout', 'dashboard', 'sign out', 'churn', 'employee records']
for ind in indicators:
    if ind.lower() in r2.text.lower():
        print(f"   ✓ Found '{ind}'")
    else:
        print(f"   ✗ Missing '{ind}'")

# Step 4: Try API
print("\n[4/4] Testing API endpoint ...")
r3 = session.post(f"{BASE_URL}/api/attendance/checkin", data={})
print(f"   /api/attendance/checkin → {r3.status_code}")
print(f"   Content-Type: {r3.headers.get('Content-Type')}")
print(f"   Response: {r3.text[:200]}")

print("\n" + "="*70)
print("Diagnostic complete. Check output above to determine login config.")
print("="*70)
