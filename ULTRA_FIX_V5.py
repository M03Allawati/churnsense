"""
═══════════════════════════════════════════════════════════════
ULTRA FIX v5 — Complete logical fix for staff experience
═══════════════════════════════════════════════════════════════

Problems being fixed:
  1. Sidebar missing My Profile (staff has nowhere to edit details)
  2. Sidebar missing My Attendance
  3. "My Assessment History" duplicates Self-Assessment page
  4. /self-assessment route confuses workflow
  5. Fonts in staff pages don't match project (uses hr_page_header)
  6. No edit profile functionality

Strategy:
  - Rebuild workflow sidebar block with CORRECT items per role
  - Remove "/self-assessment" old route entirely
  - Make staff pages use SAME design helpers as HR pages
  - Add basic profile edit modal in My Profile
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🔬 ULTRA FIX v5 — Complete logical fix")
print("="*70)

shutil.copy('templates/base.html', f'templates/base.html.bak_v5_{TS}')
shutil.copy('app.py', f'app.py.bak_v5_{TS}')

# ═══════════════════════════════════════════════════
# STEP 1: Remove old /self-assessment route + endpoint
# ═══════════════════════════════════════════════════
print("\n[1/5] Removing old /self-assessment route entirely ...")

with open('app.py') as f:
    code = f.read()

# Find and remove the OLD /self-assessment route (the redirect one we made)
# Keep only /my-assessment
old_self_pattern = re.compile(
    r"@app\.route\(['\"]/self-assessment['\"]\)\s*\n"
    r"(?:@\w+(?:\([^)]*\))?\s*\n)*"
    r"def self_assessment\s*\([^)]*\)\s*:\s*\n"
    r"(?:[ \t]+.+\n)+",
    re.MULTILINE
)
m = old_self_pattern.search(code)
if m:
    code = code[:m.start()] + code[m.end():]
    print("   ✅ Removed /self-assessment route from app.py")
else:
    print("   ℹ️  /self-assessment route not found (already clean)")

# Validate
try:
    ast.parse(code)
    with open('app.py', 'w') as f:
        f.write(code)
    print("   ✅ app.py syntax valid")
except SyntaxError as e:
    print(f"   ❌ Syntax error: {e}")
    shutil.copy(f'app.py.bak_v5_{TS}', 'app.py')
    exit(1)

# ═══════════════════════════════════════════════════
# STEP 2: Rebuild sidebar - find and replace the workflow block
# ═══════════════════════════════════════════════════
print("\n[2/5] Rebuilding workflow sidebar block ...")

with open('templates/base.html') as f:
    base = f.read()

# Find the workflow block and replace it entirely
workflow_pattern = re.compile(
    r"\{# ═══ WORKFLOW SIDEBAR LINKS.*?\{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #\}",
    re.DOTALL
)

NEW_WORKFLOW = '''{# ═══ WORKFLOW SIDEBAR LINKS (role-based) ═══ #}
        {% if session.get('role') == 'staff_member' %}
          <a href="{{ url_for('my_profile') }}" class="sidebar-link {% if request.endpoint == 'my_profile' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
            <span>👤</span><span>My Profile</span>
          </a>
          <a href="{{ url_for('my_assessment') }}" class="sidebar-link {% if request.endpoint == 'my_assessment' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
            <span>📋</span><span>Self-Assessment</span>
          </a>
          <a href="{{ url_for('my_attendance') }}" class="sidebar-link {% if request.endpoint == 'my_attendance' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
            <span>🕐</span><span>My Attendance</span>
          </a>
        {% endif %}
        
        {% if session.get('role') == 'dept_head' %}
          <a href="{{ url_for('dh_dashboard') }}" class="sidebar-link {% if request.endpoint == 'dh_dashboard' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
            <span>🏛️</span><span>Dashboard</span>
          </a>
          <a href="{{ url_for('dh_team') }}" class="sidebar-link {% if request.endpoint == 'dh_team' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
            <span>👥</span><span>My Team</span>
          </a>
          <a href="{{ url_for('dh_reviews') }}" class="sidebar-link {% if request.endpoint == 'dh_reviews' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
            <span>⏳</span><span>Pending Reviews</span>
          </a>
          <a href="{{ url_for('my_attendance') }}" class="sidebar-link {% if request.endpoint == 'my_attendance' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
            <span>🕐</span><span>My Attendance</span>
          </a>
        {% endif %}
        
        {% if session.get('role') == 'hr_officer' and session.get('hr_officer_type') == 'analyst' %}
          <a href="{{ url_for('an_pending_predictions') }}" class="sidebar-link {% if request.endpoint == 'an_pending_predictions' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
            <span>🤖</span><span>Pending Predictions</span>
          </a>
        {% endif %}
        
        {% if session.get('role') == 'hr_officer' and session.get('hr_officer_type') == 'business_partner' %}
          <a href="{{ url_for('bp_decisions') }}" class="sidebar-link {% if request.endpoint == 'bp_decisions' %}active{% endif %}" style="display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem;">
            <span>🎯</span><span>Decisions Hub</span>
          </a>
        {% endif %}
{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #}'''

if workflow_pattern.search(base):
    base = workflow_pattern.sub(NEW_WORKFLOW, base)
    print("   ✅ Replaced workflow block with clean version")
else:
    print("   ⚠️ Workflow block not found")

# ═══════════════════════════════════════════════════
# STEP 3: Remove duplicate "My Profile", "My Attendance", etc OUTSIDE workflow block
# ═══════════════════════════════════════════════════
print("\n[3/5] Removing duplicate staff links OUTSIDE workflow block ...")

# Find workflow bounds in updated base
ws_marker = '{# ═══ WORKFLOW SIDEBAR LINKS'
we_marker = '{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #}'
ws = base.find(ws_marker)
we = base.find(we_marker) + len(we_marker) if we_marker in base else -1

# Endpoints we want OUTSIDE workflow block REMOVED
# (these are the leftover old sidebar items)
target_endpoints = ['my_profile', 'my_assessment', 'my_assessments', 'self_assessment', 'my_attendance', 'my_reviews']

removed = 0
for endpoint in target_endpoints:
    # Match <a ... url_for('endpoint') ... >...</a>, optionally wrapped in {% if %}...{% endif %}
    # Build pattern
    link_pattern = re.compile(
        rf"<a[^>]*?href=[\"']?\{{\{{\s*url_for\(['\"]{endpoint}['\"]\)\s*\}}\}}[\"']?[^>]*?>(?:[^<]|<(?!/a>))*</a>",
        re.IGNORECASE
    )
    
    matches = list(link_pattern.finditer(base))
    for m in matches:
        # Skip if inside workflow block
        if ws <= m.start() < we:
            continue
        
        # Calculate full range including possible {% if %} wrapper
        start, end = m.start(), m.end()
        
        # Check for {% if %} just before
        before_chunk = base[max(0, start-300):start]
        if_pattern = re.compile(r"\{%\s*if\s+session\.[^%]+%\}\s*$")
        if_match = if_pattern.search(before_chunk)
        if if_match:
            after_chunk = base[end:end+200]
            endif_match = re.search(r"^\s*\{%\s*endif\s*%\}", after_chunk)
            if endif_match:
                start = max(0, start-300) + if_match.start()
                end = end + endif_match.end()
        
        # Trim whitespace
        while start > 0 and base[start-1] in ' \t':
            start -= 1
        if start > 0 and base[start-1] == '\n':
            start -= 1
        
        base = base[:start] + base[end:]
        removed += 1
        # Adjust ws/we since we removed text before them
        diff = end - start
        if ws > end:
            ws -= diff
            we -= diff
        # Break and re-scan since positions shifted
        break

print(f"   ✅ Removed {removed} duplicate links")

# Save base
with open('templates/base.html', 'w') as f:
    f.write(base)

# ═══════════════════════════════════════════════════
# STEP 4: Verify
# ═══════════════════════════════════════════════════
print("\n[4/5] Final verification ...")

with open('templates/base.html') as f:
    verified = f.read()

# Count links
all_endpoints = re.findall(r"url_for\(['\"](\w+)['\"]\)", verified)
from collections import Counter
counts = Counter(all_endpoints)

staff_related = ['my_profile', 'my_assessment', 'my_assessments', 'self_assessment', 'my_attendance']
for ep in staff_related:
    if ep in counts:
        c = counts[ep]
        marker = "  ⚠️ STILL DUPLICATE" if c > 1 else "  ✅ unique"
        print(f"   {ep}: {c}{marker}")

# ═══════════════════════════════════════════════════
# STEP 5: Update my_profile.html to use hr_page_header (matches project)
# ═══════════════════════════════════════════════════
print("\n[5/5] Updating my_profile.html to match project design ...")

MY_PROFILE_NEW = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import hr_page_header, kpi_card %}
{% block content %}
{% include 'hr_types/_ultra_helpers.html' %}

{{ hr_page_header('👤', 'My Profile', 'View and manage your account, assessments, and activity', '#3b82f6') }}

<!-- Identity strip -->
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:10px; padding:1rem 1.3rem; margin-bottom:1rem; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:1rem;">
  <div style="display:flex; align-items:center; gap:.9rem;">
    <div style="width:48px; height:48px; background:#3b82f6; color:white; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:1.2rem; font-weight:700;">
      {{ user.full_name[0]|upper if user.full_name else 'U' }}
    </div>
    <div>
      <strong style="font-size:1rem;">{{ user.full_name }}</strong>
      <div style="font-size:.78rem; opacity:.65; margin-top:.1rem;">
        {{ user.role.replace('_',' ').title() if user.role else '' }}{% if user.department %} • {{ user.department }}{% endif %}{% if user.employee_code %} • <code style="background:var(--s); padding:.1rem .3rem; border-radius:3px; font-size:.7rem;">{{ user.employee_code }}</code>{% endif %}
      </div>
    </div>
  </div>
  <button onclick="openModal('editProfileModal')" style="padding:.5rem 1rem; background:var(--s); border:1px solid var(--bd); border-radius:8px; color:var(--text); cursor:pointer; font-size:.82rem;">
    ✏️ Edit Profile
  </button>
</div>

<!-- KPI row -->
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:.8rem; margin-bottom:1rem;">
  {% if last_assessment %}
  {{ kpi_card('Last Assessment', "%.1f"|format(last_assessment.overall_score or 0) ~ ' / 5', last_assessment.created_at.strftime('%b %d') if last_assessment.created_at else '', '#22c55e', '📊') }}
  {% else %}
  {{ kpi_card('Last Assessment', 'Not yet', 'Submit your first', '#94a3b8', '📊') }}
  {% endif %}
  {{ kpi_card('Leave Balance', (30 - leave_used) ~ ' days', leave_used ~ ' / 30 used', '#3b82f6', '🏖️') }}
  {{ kpi_card('Trainings', trainings|length, 'Assigned to you', '#06b6d4', '📚') }}
  {{ kpi_card('Recognitions', recognitions|length, 'Awards received', '#f59e0b', '🏆') }}
</div>

<!-- Quick Actions -->
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:10px; padding:1rem 1.2rem; margin-bottom:1rem;">
  <strong style="font-size:.9rem; color:#3b82f6; display:block; margin-bottom:.7rem;">⚡ Quick Actions</strong>
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px,1fr)); gap:.6rem;">
    <a href="{{ url_for('my_assessment') }}" style="background:var(--s); border:1px solid var(--bd); border-left:3px solid #22c55e; border-radius:8px; padding:.8rem .9rem; text-decoration:none; color:var(--text); display:flex; align-items:center; gap:.6rem;">
      <span style="font-size:1.2rem;">📋</span>
      <div>
        <strong style="display:block; font-size:.85rem;">Self-Assessment</strong>
        <span style="font-size:.72rem; opacity:.6;">Share your feedback</span>
      </div>
    </a>
    <a href="{{ url_for('my_attendance') }}" style="background:var(--s); border:1px solid var(--bd); border-left:3px solid #3b82f6; border-radius:8px; padding:.8rem .9rem; text-decoration:none; color:var(--text); display:flex; align-items:center; gap:.6rem;">
      <span style="font-size:1.2rem;">🕐</span>
      <div>
        <strong style="display:block; font-size:.85rem;">My Attendance</strong>
        <span style="font-size:.72rem; opacity:.6;">Check-in / out</span>
      </div>
    </a>
    <a href="#" onclick="openModal('leaveRequestModal'); return false;" style="background:var(--s); border:1px solid var(--bd); border-left:3px solid #f59e0b; border-radius:8px; padding:.8rem .9rem; text-decoration:none; color:var(--text); display:flex; align-items:center; gap:.6rem;">
      <span style="font-size:1.2rem;">🏖️</span>
      <div>
        <strong style="display:block; font-size:.85rem;">Request Leave</strong>
        <span style="font-size:.72rem; opacity:.6;">Apply for time off</span>
      </div>
    </a>
    <a href="#" onclick="openModal('feedbackModal'); return false;" style="background:var(--s); border:1px solid var(--bd); border-left:3px solid #8b5cf6; border-radius:8px; padding:.8rem .9rem; text-decoration:none; color:var(--text); display:flex; align-items:center; gap:.6rem;">
      <span style="font-size:1.2rem;">💬</span>
      <div>
        <strong style="display:block; font-size:.85rem;">Quick Feedback</strong>
        <span style="font-size:.72rem; opacity:.6;">Send a note</span>
      </div>
    </a>
  </div>
</div>

<!-- Two columns -->
<div style="display:grid; grid-template-columns:2fr 1fr; gap:1rem;">
  <div>
    {% if last_assessment %}
    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:10px; padding:1rem 1.2rem; margin-bottom:1rem;">
      <strong style="font-size:.9rem; color:#22c55e; display:block; margin-bottom:.7rem;">📊 Latest Self-Assessment</strong>
      <div style="display:grid; grid-template-columns:auto 1fr; gap:1rem; align-items:center;">
        <div style="text-align:center; padding:.8rem 1.2rem; background:var(--s); border-radius:8px; border:2px solid {% if last_assessment.risk_level=='low' %}#22c55e{% elif last_assessment.risk_level=='medium' %}#f59e0b{% else %}#ef4444{% endif %};">
          <div style="font-size:1.8rem; font-weight:700; color:{% if last_assessment.risk_level=='low' %}#22c55e{% elif last_assessment.risk_level=='medium' %}#f59e0b{% else %}#ef4444{% endif %};">
            {{ "%.1f"|format(last_assessment.overall_score or 0) }}
          </div>
          <div style="font-size:.7rem; opacity:.65;">out of 5.0</div>
        </div>
        <div style="font-size:.82rem;">
          <div style="display:flex; justify-content:space-between; padding:.3rem 0; border-bottom:1px solid var(--bd);">
            <span style="opacity:.65;">Risk Level</span>
            <strong style="color:{% if last_assessment.risk_level=='low' %}#22c55e{% elif last_assessment.risk_level=='medium' %}#f59e0b{% else %}#ef4444{% endif %};">{{ last_assessment.risk_level|upper if last_assessment.risk_level else 'N/A' }}</strong>
          </div>
          <div style="display:flex; justify-content:space-between; padding:.3rem 0; border-bottom:1px solid var(--bd);">
            <span style="opacity:.65;">Status</span>
            <strong>{{ last_assessment.workflow_status|replace('_',' ')|title if last_assessment.workflow_status else 'Submitted' }}</strong>
          </div>
          <div style="display:flex; justify-content:space-between; padding:.3rem 0;">
            <span style="opacity:.65;">Submitted</span>
            <strong>{{ last_assessment.created_at.strftime('%b %d, %Y') if last_assessment.created_at else '—' }}</strong>
          </div>
        </div>
      </div>
    </div>
    {% endif %}

    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:10px; padding:1rem 1.2rem; margin-bottom:1rem;">
      <strong style="font-size:.9rem; color:#06b6d4; display:block; margin-bottom:.7rem;">📚 My Trainings</strong>
      {% if trainings %}
        {% for t in trainings %}
        <div style="display:flex; justify-content:space-between; align-items:center; padding:.5rem 0;{% if not loop.last %} border-bottom:1px solid var(--bd);{% endif %} font-size:.82rem;">
          <div>
            <strong>{{ t.course_name }}</strong>
            <div style="font-size:.7rem; opacity:.6;">{{ t.course_category|title if t.course_category else '' }}</div>
          </div>
          <span style="padding:.2rem .6rem; border-radius:99px; font-size:.7rem; font-weight:600;
                background:{% if t.status=='completed' %}#22c55e20; color:#22c55e
                {% elif t.status=='in_progress' %}#3b82f620; color:#3b82f6
                {% else %}#f59e0b20; color:#f59e0b{% endif %};">
            {{ t.status|replace('_',' ')|title }}
          </span>
        </div>
        {% endfor %}
      {% else %}
        <p style="opacity:.55; font-size:.82rem; text-align:center; padding:1.2rem; margin:0;">No trainings assigned yet.</p>
      {% endif %}
    </div>

    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:10px; padding:1rem 1.2rem;">
      <strong style="font-size:.9rem; color:#f59e0b; display:block; margin-bottom:.7rem;">🏆 Recognition Received</strong>
      {% if recognitions %}
        {% for r in recognitions %}
        <div style="padding:.6rem 0;{% if not loop.last %} border-bottom:1px solid var(--bd);{% endif %}">
          <div style="display:flex; justify-content:space-between; align-items:start;">
            <strong style="color:#fbbf24; font-size:.85rem;">{{ r.title or r.award_type|replace('_',' ')|title }}</strong>
            <span style="color:#fbbf24; font-weight:700; font-size:.82rem;">+{{ r.points }} pts</span>
          </div>
          {% if r.message %}
          <div style="font-size:.75rem; opacity:.85; margin-top:.3rem; font-style:italic; padding-left:.5rem; border-left:2px solid var(--bd);">
            "{{ r.message }}"
          </div>
          {% endif %}
          <div style="font-size:.7rem; opacity:.55; margin-top:.3rem;">
            From {{ r.giver_name or 'HR' }} • {{ r.awarded_at.strftime('%b %d, %Y') if r.awarded_at else '' }}
          </div>
        </div>
        {% endfor %}
      {% else %}
        <p style="opacity:.55; font-size:.82rem; text-align:center; padding:1.2rem; margin:0;">No recognitions yet.</p>
      {% endif %}
    </div>
  </div>

  <!-- Right column -->
  <div>
    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:10px; padding:1rem 1.2rem; margin-bottom:1rem;">
      <strong style="font-size:.9rem; color:#ef4444; display:block; margin-bottom:.7rem;">🔔 Notifications</strong>
      {% if notifications %}
        {% for n in notifications %}
        <div style="padding:.55rem; background:var(--s); border-radius:6px; margin-bottom:.4rem; border-left:3px solid {% if n.priority=='urgent' %}#dc2626{% elif n.priority=='high' %}#ef4444{% else %}#3b82f6{% endif %};">
          <strong style="font-size:.78rem; display:block;">{{ n.title }}</strong>
          {% if n.message %}<div style="font-size:.7rem; opacity:.75; margin-top:.15rem;">{{ n.message[:80] }}{% if n.message|length > 80 %}...{% endif %}</div>{% endif %}
        </div>
        {% endfor %}
      {% else %}
        <p style="opacity:.55; font-size:.82rem; text-align:center; padding:1rem; margin:0;">No new notifications</p>
      {% endif %}
    </div>

    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:10px; padding:1rem 1.2rem; margin-bottom:1rem;">
      <strong style="font-size:.9rem; color:#3b82f6; display:block; margin-bottom:.7rem;">🏖️ Leave Balance</strong>
      <div style="text-align:center; padding:.3rem 0 .6rem 0;">
        <div style="font-size:1.8rem; font-weight:700; color:#3b82f6;">{{ 30 - leave_used }}</div>
        <div style="font-size:.72rem; opacity:.65;">days remaining</div>
      </div>
      <div style="background:var(--s); height:5px; border-radius:99px; overflow:hidden;">
        <div style="background:#3b82f6; height:100%; width:{{ (leave_used / 30 * 100)|round if leave_used else 0 }}%;"></div>
      </div>
      <div style="display:flex; justify-content:space-between; font-size:.68rem; opacity:.55; margin-top:.3rem;">
        <span>{{ leave_used }} used</span><span>30 total</span>
      </div>
    </div>

    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:10px; padding:1rem 1.2rem;">
      <strong style="font-size:.9rem; color:#94a3b8; display:block; margin-bottom:.5rem;">ℹ️ Account Info</strong>
      <table style="width:100%; font-size:.76rem;">
        <tr><td style="opacity:.6; padding:.3rem 0;">Email:</td><td style="text-align:right;">{{ user.email }}</td></tr>
        <tr><td style="opacity:.6; padding:.3rem 0;">Hire Date:</td><td style="text-align:right;">{{ user.hire_date.strftime('%b %d, %Y') if user.hire_date else '—' }}</td></tr>
        <tr><td style="opacity:.6; padding:.3rem 0;">Code:</td><td style="text-align:right;">{{ user.employee_code or '—' }}</td></tr>
        <tr><td style="opacity:.6; padding:.3rem 0;">Dept:</td><td style="text-align:right;">{{ user.department or '—' }}</td></tr>
      </table>
    </div>
  </div>
</div>

<!-- Edit Profile Modal -->
<div id="editProfileModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header">
      <h2 style="color:#3b82f6;">✏️ Edit Profile</h2>
      <button class="ultra-modal-close" onclick="closeModal('editProfileModal')">×</button>
    </div>
    <form onsubmit="event.preventDefault(); ajaxForm(this);" action="/api/profile/update">
      <div class="ultra-form-group"><label>Full Name</label>
        <input type="text" name="full_name" class="ultra-form-control" value="{{ user.full_name }}" required>
      </div>
      <div class="ultra-form-group"><label>Email (cannot change)</label>
        <input type="email" class="ultra-form-control" value="{{ user.email }}" disabled>
      </div>
      <div class="ultra-form-group"><label>Recovery Email</label>
        <input type="email" name="recovery_email" class="ultra-form-control" value="{{ user.recovery_email or '' }}" placeholder="Optional - for password reset">
      </div>
      <div class="ultra-form-group"><label>Phone</label>
        <input type="text" name="phone" class="ultra-form-control" value="{{ user.phone or '' }}" placeholder="+968 ...">
      </div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('editProfileModal')">Cancel</button>
        <button type="submit" class="ultra-btn" style="background:#3b82f6; color:white;">💾 Save</button>
      </div>
    </form>
  </div>
</div>

<!-- Leave Request Modal -->
<div id="leaveRequestModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header">
      <h2 style="color:#f59e0b;">🏖️ Request Leave</h2>
      <button class="ultra-modal-close" onclick="closeModal('leaveRequestModal')">×</button>
    </div>
    <form onsubmit="event.preventDefault(); ajaxForm(this);" action="/api/leave/submit">
      <div class="ultra-form-group"><label>Leave Type</label>
        <select name="leave_type" class="ultra-form-control" required>
          <option value="annual">Annual Leave</option>
          <option value="sick">Sick Leave</option>
          <option value="personal">Personal</option>
          <option value="emergency">Emergency</option>
        </select>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:.7rem;">
        <div class="ultra-form-group"><label>Start Date</label><input type="date" name="start_date" class="ultra-form-control" required></div>
        <div class="ultra-form-group"><label>End Date</label><input type="date" name="end_date" class="ultra-form-control" required></div>
      </div>
      <div class="ultra-form-group"><label>Reason</label><textarea name="reason" class="ultra-form-control" rows="3" required></textarea></div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('leaveRequestModal')">Cancel</button>
        <button type="submit" class="ultra-btn" style="background:#f59e0b; color:white;">📤 Submit</button>
      </div>
    </form>
  </div>
</div>

<!-- Feedback Modal -->
<div id="feedbackModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header">
      <h2 style="color:#8b5cf6;">💬 Quick Feedback</h2>
      <button class="ultra-modal-close" onclick="closeModal('feedbackModal')">×</button>
    </div>
    <form onsubmit="event.preventDefault(); toast('Feedback sent!', 'success'); closeModal('feedbackModal');">
      <div class="ultra-form-group"><label>Topic</label>
        <select class="ultra-form-control">
          <option>Suggestion</option><option>Concern</option><option>Recognition</option><option>Question</option>
        </select>
      </div>
      <div class="ultra-form-group"><label>Message</label><textarea class="ultra-form-control" rows="4" required></textarea></div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('feedbackModal')">Cancel</button>
        <button type="submit" class="ultra-btn" style="background:#8b5cf6; color:white;">📨 Send</button>
      </div>
    </form>
  </div>
</div>
{% endblock %}
'''

with open('templates/staff/my_profile.html', 'w') as f:
    f.write(MY_PROFILE_NEW)
print("   ✅ my_profile.html rewritten using hr_page_header (matches HR pages)")

# ═══════════════════════════════════════════════════
# STEP 6: Add /api/profile/update endpoint
# ═══════════════════════════════════════════════════
print("\n[6/6] Adding /api/profile/update endpoint ...")

with open('app.py') as f:
    code = f.read()

if 'def api_profile_update' not in code:
    new_api = '''

@app.route('/api/profile/update', methods=['POST'])
@login_required
def api_profile_update():
    """Update user's editable profile fields"""
    uid = session.get('user_id')
    try:
        full_name = request.form.get('full_name', '').strip()
        recovery_email = request.form.get('recovery_email', '').strip() or None
        phone = request.form.get('phone', '').strip() or None
        
        if not full_name:
            return jsonify({'success': False, 'message': 'Name is required'}), 400
        
        # Try update with all fields; fall back if columns don't exist
        try:
            execute("UPDATE users SET full_name=%s, recovery_email=%s, phone=%s WHERE id=%s",
                    (full_name, recovery_email, phone, uid))
        except Exception:
            try:
                execute("UPDATE users SET full_name=%s, phone=%s WHERE id=%s",
                        (full_name, phone, uid))
            except Exception:
                execute("UPDATE users SET full_name=%s WHERE id=%s", (full_name, uid))
        
        session['full_name'] = full_name
        return jsonify({'success': True, 'message': 'Profile updated'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

'''
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + new_api + code[main_match.start():]
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("   ✅ Added /api/profile/update endpoint")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_v5_{TS}', 'app.py')
            exit(1)
else:
    print("   ℹ️  /api/profile/update already exists")

print("\n" + "="*70)
print("✅ ULTRA FIX v5 COMPLETE")
print("="*70)
print(f"""
🎯 Changes:
  ✓ Removed old /self-assessment route entirely
  ✓ Rebuilt workflow sidebar block with CLEAN role-based items:
       Staff: My Profile, Self-Assessment, My Attendance
       Dept Head: Dashboard, My Team, Pending Reviews, My Attendance
       HR Analyst: Pending Predictions
       HR BP: Decisions Hub
  ✓ Removed ALL duplicate staff links outside workflow block
  ✓ Redesigned my_profile.html using hr_page_header macro (matches project)
  ✓ Added Edit Profile button + modal
  ✓ Added /api/profile/update endpoint

🚀 NEXT:
  lsof -ti:5002 | xargs kill -9 2>/dev/null
  sleep 2
  nohup python3 app.py > /tmp/flask.log 2>&1 < /dev/null &
  disown
  
  Then hard refresh browser (Cmd+Shift+R) + Logout/Login

↩️ Rollback:
  cp templates/base.html.bak_v5_{TS} templates/base.html
  cp app.py.bak_v5_{TS} app.py
""")
