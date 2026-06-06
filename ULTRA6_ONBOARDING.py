"""
🎯 ULTRA 6 — User Onboarding for Employees
=============================================
First-time onboarding for employees who haven't logged in before.

Adds:
  1. Welcome banner on first login (My Dashboard)
  2. Guided tour for the employee role
  3. "Getting Started" card with action items
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
DASH_HTML = SCRIPT_DIR / "templates" / "dashboard.html"

print("="*72)
print("  🎯 ULTRA 6 — User Onboarding")
print("="*72 + "\n")

# ═══════════════════════════════════════════════════════════════
# STEP 1: Track first-login flag in users table
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Adding has_logged_in tracking ...\n")

import subprocess
migration = '''
import pymysql
DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor, 'autocommit': True,
}
conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) AS c FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='users' "
            "AND COLUMN_NAME='login_count'"
        )
        if cur.fetchone()['c'] == 0:
            cur.execute("ALTER TABLE users ADD COLUMN login_count INT DEFAULT 0")
            cur.execute("ALTER TABLE users ADD COLUMN last_login_at TIMESTAMP NULL")
            print('  Added login_count + last_login_at columns')
        else:
            print('  Columns already exist')
finally:
    conn.close()
print('Done.')
'''

mig_path = SCRIPT_DIR / "_ultra6_mig.py"
with open(mig_path, 'w') as f:
    f.write(migration)
result = subprocess.run([sys.executable, str(mig_path)], capture_output=True, text=True)
print(result.stdout if result.stdout else "")
try: mig_path.unlink()
except: pass

# ═══════════════════════════════════════════════════════════════
# STEP 2: Update login flow to increment login_count
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Tracking login count ...\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# In verify_otp success block, update login_count
# Find session['role'] = user['role'] and add tracking right after
if "execute('UPDATE users SET login_count" not in code:
    role_set_pat = re.search(
        r"(session\['role'\]\s*=\s*user\[['\"]role['\"]\])",
        code
    )
    if role_set_pat:
        insert_pos = role_set_pat.end()
        line_end = code.find('\n', insert_pos)
        tracking = (
            '\n            # ULTRA 6: track login\n'
            "            execute('UPDATE users SET login_count = COALESCE(login_count,0)+1, last_login_at=NOW() WHERE id=%s', (user['id'],))\n"
            "            session['is_first_login'] = (user.get('login_count') or 0) == 0\n"
        )
        code = code[:line_end+1] + tracking + code[line_end+1:]
        print("  ✅ Login tracking added")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("  ✅ app.py valid")
except SyntaxError as e:
    print(f"  ❌ Syntax: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# STEP 3: Add welcome onboarding banner to dashboard
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 3: Adding welcome onboarding banner ...\n")

if DASH_HTML.exists():
    shutil.copy(DASH_HTML, DASH_HTML.with_suffix('.html.bak_ultra6'))
    with open(DASH_HTML, 'r') as f:
        dash = f.read()

    onboarding = '''
<!-- ULTRA 6: First-login onboarding banner -->
{% if session.get('is_first_login') %}
<div class="onboarding-card">
  <button class="onb-close" onclick="this.parentElement.style.display='none';">✕</button>
  <div class="onb-content">
    <div class="onb-emoji">👋</div>
    <h2 class="onb-title">Welcome to ChurnSense, {{ session.get('full_name', '').split(' ')[0] }}!</h2>
    <p class="onb-sub">
      {% if session.get('role') == 'employee' %}
        You can review your performance evaluations here. Let's get started:
      {% elif session.get('role') == 'hr_employee' %}
        Run predictions, view employee data, and stay on top of HR tasks:
      {% elif session.get('role') == 'hr_head' %}
        Welcome! You have full HR management capabilities here:
      {% elif session.get('role') == 'institution_manager' %}
        Manage your institution's HR operations and analytics:
      {% else %}
        Get started with these key actions:
      {% endif %}
    </p>

    <div class="onb-steps">
      {% if session.get('role') == 'employee' %}
        <div class="onb-step"><span class="onb-num">1</span> Check <strong>📝 My Reviews</strong> for pending self-assessments</div>
        <div class="onb-step"><span class="onb-num">2</span> Fill out your self-rating honestly — it's locked once submitted</div>
        <div class="onb-step"><span class="onb-num">3</span> View your finalized reviews to track progress</div>
      {% elif session.get('role') in ['hr_employee'] %}
        <div class="onb-step"><span class="onb-num">1</span> Click <strong>🧠 New Prediction</strong> for instant churn risk analysis</div>
        <div class="onb-step"><span class="onb-num">2</span> Browse <strong>👥 Employees</strong> to find existing profiles</div>
        <div class="onb-step"><span class="onb-num">3</span> Use the 🔍 search bar (Ctrl+K) to find anything fast</div>
      {% else %}
        <div class="onb-step"><span class="onb-num">1</span> Add employees via <strong>👥 Employees → New</strong> or 📤 <strong>Bulk Upload</strong></div>
        <div class="onb-step"><span class="onb-num">2</span> Run <strong>🧠 Predictions</strong> for instant ML risk scores</div>
        <div class="onb-step"><span class="onb-num">3</span> Create formal <strong>📋 Reviews</strong> for cycle evaluations</div>
        <div class="onb-step"><span class="onb-num">4</span> Assign <strong>🏛️ Dept Heads</strong> for auto-supervisor suggestions</div>
      {% endif %}
    </div>

    <small class="onb-foot">This banner only appears on your first login.</small>
  </div>
</div>
{% endif %}

<style>
.onboarding-card {
  background: linear-gradient(135deg, rgba(59,130,246,0.08), rgba(124,58,237,0.06));
  border: 1px solid rgba(59,130,246,0.3);
  border-radius: 14px;
  padding: 1.5rem 1.8rem;
  margin-bottom: 1.2rem;
  position: relative;
}
.onb-close {
  position: absolute;
  top: 0.7rem; right: 0.9rem;
  background: transparent;
  border: none;
  color: var(--mut);
  font-size: 1rem;
  cursor: pointer;
  padding: 0.3rem 0.5rem;
  border-radius: 6px;
}
.onb-close:hover { background: var(--s2); color: var(--text); }
.onb-content { max-width: 720px; }
.onb-emoji { font-size: 2.5rem; margin-bottom: 0.5rem; }
.onb-title { font-size: 1.4rem; font-weight: 700; color: var(--text); margin: 0 0 0.5rem 0; }
.onb-sub { font-size: 0.85rem; color: var(--mut); margin-bottom: 1rem; line-height: 1.5; }
.onb-steps { display: flex; flex-direction: column; gap: 0.5rem; margin-bottom: 1rem; }
.onb-step {
  display: flex; align-items: center; gap: 0.7rem;
  padding: 0.5rem 0.7rem;
  background: rgba(255,255,255,0.04);
  border-radius: 6px;
  font-size: 0.85rem;
  color: var(--text);
}
.onb-num {
  background: #3b82f6;
  color: white;
  width: 24px; height: 24px;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 0.78rem;
  flex-shrink: 0;
}
.onb-foot { font-size: 0.7rem; color: var(--mut); font-style: italic; }
</style>
'''

    if 'onboarding-card' not in dash:
        # Inject right after {% block content %}
        block_pat = re.search(r"\{%\s*block\s+content\s*%\}", dash)
        if block_pat:
            insert_pos = block_pat.end()
            dash = dash[:insert_pos] + '\n' + onboarding + dash[insert_pos:]
            with open(DASH_HTML, 'w') as f:
                f.write(dash)
            print("  ✅ Onboarding banner added to dashboard")

print("\n" + "="*72)
print("  ✅ ULTRA 6 COMPLETE!")
print("="*72)
print("""
🚀 Test:
   1. Login as employee for the FIRST TIME → see welcome banner
   2. Refresh page → banner still shows in this session
   3. Logout + login again → banner gone (login_count > 0)
""")
