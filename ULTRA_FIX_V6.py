"""
═══════════════════════════════════════════════════════════════
ULTRA FIX v6 — Remove duplicate visual header in my_profile.html
═══════════════════════════════════════════════════════════════
Problem: 
  hr_page_header macro generates a header → "👤 My Profile"
  But the page also has its own title box → "My Profile / View and manage..."
  
  This makes the title appear twice visually.

Solution:
  Remove the hr_page_header call from my_profile.html
  Use only ONE clean page-top section directly
"""
import os, shutil
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🔬 ULTRA FIX v6 — Single clean header")
print("="*70)

shutil.copy('templates/staff/my_profile.html', f'templates/staff/my_profile.html.bak_v6_{TS}')
shutil.copy('templates/staff/my_assessment.html', f'templates/staff/my_assessment.html.bak_v6_{TS}')

# ═══════════════════════════════════════════════════
# 1. Inspect what hr_page_header outputs
# ═══════════════════════════════════════════════════
print("\n[1/3] Looking at hr_page_header macro ...")
try:
    with open('templates/hr_types/_macros.html') as f:
        macros = f.read()
    
    # Find hr_page_header macro definition
    import re
    m = re.search(r"\{%\s*macro\s+hr_page_header.*?\{%\s*endmacro\s*%\}", macros, re.DOTALL)
    if m:
        snippet = m.group(0)[:500]
        print("   Macro output preview:")
        for line in snippet.split('\n')[:15]:
            print(f"      {line}")
    else:
        print("   ⚠️ Could not find hr_page_header macro")
except FileNotFoundError:
    print("   ⚠️ _macros.html not found - will skip macro and use direct header")

# ═══════════════════════════════════════════════════
# 2. Rewrite my_profile.html WITHOUT macro header
# ═══════════════════════════════════════════════════
print("\n[2/3] Rewriting my_profile.html with single clean header ...")

MY_PROFILE_V6 = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import kpi_card %}
{% block content %}
{% include 'hr_types/_ultra_helpers.html' %}

<!-- Compact page header (NO duplicate) -->
<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1.2rem; padding-bottom:.8rem; border-bottom:1px solid var(--bd);">
  <div>
    <h1 style="margin:0; font-size:1.4rem; font-weight:600;">👤 My Profile</h1>
    <p style="margin:.25rem 0 0 0; font-size:.82rem; opacity:.6;">
      View and manage your account, assessments, and activity
    </p>
  </div>
</div>

<!-- Identity card with avatar + edit button -->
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

<!-- Two-column layout -->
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
    f.write(MY_PROFILE_V6)
print("   ✅ my_profile.html — single clean header")

# Also remove hr_page_header from my_assessment.html if used
print("\n[3/3] Ensuring my_assessment.html has clean header ...")
with open('templates/staff/my_assessment.html') as f:
    assess = f.read()

if 'hr_page_header' in assess:
    # Replace the macro call with direct compact header
    import re
    # Remove import line
    assess = re.sub(r"\{%\s*from\s+\"hr_types/_macros\.html\"\s+import\s+hr_page_header\s*%\}\s*\n?", "", assess)
    # Replace the macro call
    assess = re.sub(
        r"\{\{\s*hr_page_header\([^)]+\)\s*\}\}",
        '''<div style="display:flex; justify-content:space-between; align-items:flex-end; margin-bottom:1.2rem; padding-bottom:.8rem; border-bottom:1px solid var(--bd);">
  <div>
    <h1 style="margin:0; font-size:1.4rem; font-weight:600;">📋 Self-Assessment</h1>
    <p style="margin:.3rem 0 0 0; font-size:.82rem; opacity:.65;">12 questions across 6 dimensions • Takes ~5 minutes</p>
  </div>
  <div style="font-size:.75rem; opacity:.6;">
    Scale: <span style="color:#ef4444;">1</span> Disagree → <span style="color:#22c55e;">5</span> Agree
  </div>
</div>''',
        assess
    )
    with open('templates/staff/my_assessment.html', 'w') as f:
        f.write(assess)
    print("   ✅ my_assessment.html — replaced macro with compact direct header")
else:
    print("   ℹ️  my_assessment.html already uses direct header")

print("\n" + "="*70)
print("✅ ULTRA FIX v6 COMPLETE")
print("="*70)
print(f"""
🎯 What was fixed:
  ✓ Removed hr_page_header macro call (was producing duplicate visual title)
  ✓ Single clean compact header at top of My Profile
  ✓ Same for My Assessment if it had duplicate

🚀 Restart Flask:
  lsof -ti:5002 | xargs kill -9 2>/dev/null
  sleep 2
  nohup python3 app.py > /tmp/flask.log 2>&1 < /dev/null &
  disown

🔄 Hard refresh browser (Cmd+Shift+R)

↩️ Rollback:
  cp templates/staff/my_profile.html.bak_v6_{TS} templates/staff/my_profile.html
  cp templates/staff/my_assessment.html.bak_v6_{TS} templates/staff/my_assessment.html
""")
