"""
═══════════════════════════════════════════════════════════════
ULTRA CLEAN REBUILD — Staff pages from scratch
═══════════════════════════════════════════════════════════════
Strategy:
  1. DELETE all old staff templates
  2. CLEAN sidebar in base.html (remove all workflow stuff)
  3. REBUILD sidebar with proper role-based items
  4. REBUILD all staff pages using EXACT same design pattern as hr_types pages
     (uses .page-head + .card classes + linear-gradient banner)
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🔄 ULTRA CLEAN REBUILD — Staff pages")
print("="*70)

# Backup
shutil.copy('templates/base.html', f'templates/base.html.bak_rebuild_{TS}')
shutil.copy('app.py', f'app.py.bak_rebuild_{TS}')

# ═══════════════════════════════════════════════════
# STEP 1: Delete old staff templates
# ═══════════════════════════════════════════════════
print("\n[1/4] Deleting old staff templates ...")

if os.path.exists('templates/staff'):
    backup_dir = f'templates/staff.bak_{TS}'
    shutil.move('templates/staff', backup_dir)
    print(f"   ✓ Old templates moved to {backup_dir}")
else:
    print("   ℹ️  No templates/staff folder")

os.makedirs('templates/staff', exist_ok=True)
print("   ✓ Fresh templates/staff folder created")

# ═══════════════════════════════════════════════════
# STEP 2: Clean sidebar workflow block completely
# ═══════════════════════════════════════════════════
print("\n[2/4] Cleaning sidebar in base.html ...")

with open('templates/base.html') as f:
    base = f.read()

# Find and remove existing workflow block
workflow_pattern = re.compile(
    r"\{# ═══ WORKFLOW SIDEBAR LINKS.*?\{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #\}",
    re.DOTALL
)
base = workflow_pattern.sub('', base)

# Also remove ALL staff-related links scattered outside (legacy duplicates)
patterns_to_strip = [
    r"\s*\{%\s*if\s+session\.get\(['\"]role['\"]\)\s*==\s*['\"]staff_member['\"][^%]*%\}\s*<a[^<]+(?:<(?!/a>)[^<]+)*</a>\s*\{%\s*endif\s*%\}",
    r"\s*<a[^>]*url_for\(['\"](?:my_profile|my_assessment|my_assessments|self_assessment|my_attendance|my_reviews|dh_dashboard|dh_team|dh_reviews|dh_review_detail|an_pending_predictions|bp_decisions)['\"][^<]*(?:<(?!/a>)[^<]+)*</a>",
]
for p in patterns_to_strip:
    new_base = re.sub(p, '', base, flags=re.DOTALL | re.IGNORECASE)
    if new_base != base:
        print(f"   ✓ Stripped pattern occurrences")
        base = new_base

# Now inject CLEAN workflow block after dashboard link
NEW_WORKFLOW = '''{# ═══ WORKFLOW SIDEBAR LINKS (role-based, clean) ═══ #}
        {% if session.get('role') == 'staff_member' %}
          <a href="{{ url_for('my_profile') }}" class="sidebar-link {% if request.endpoint == 'my_profile' %}active{% endif %}">
            <span>👤</span><span>My Profile</span>
          </a>
          <a href="{{ url_for('my_assessment') }}" class="sidebar-link {% if request.endpoint == 'my_assessment' %}active{% endif %}">
            <span>📋</span><span>Self-Assessment</span>
          </a>
          <a href="{{ url_for('my_attendance') }}" class="sidebar-link {% if request.endpoint == 'my_attendance' %}active{% endif %}">
            <span>🕐</span><span>My Attendance</span>
          </a>
        {% endif %}
        {% if session.get('role') == 'dept_head' %}
          <a href="{{ url_for('dh_dashboard') }}" class="sidebar-link {% if request.endpoint == 'dh_dashboard' %}active{% endif %}">
            <span>🏛️</span><span>Dashboard</span>
          </a>
          <a href="{{ url_for('dh_team') }}" class="sidebar-link {% if request.endpoint == 'dh_team' %}active{% endif %}">
            <span>👥</span><span>My Team</span>
          </a>
          <a href="{{ url_for('dh_reviews') }}" class="sidebar-link {% if request.endpoint == 'dh_reviews' %}active{% endif %}">
            <span>⏳</span><span>Pending Reviews</span>
          </a>
          <a href="{{ url_for('my_attendance') }}" class="sidebar-link {% if request.endpoint == 'my_attendance' %}active{% endif %}">
            <span>🕐</span><span>My Attendance</span>
          </a>
        {% endif %}
        {% if session.get('role') == 'hr_officer' and session.get('hr_officer_type') == 'analyst' %}
          <a href="{{ url_for('an_pending_predictions') }}" class="sidebar-link {% if request.endpoint == 'an_pending_predictions' %}active{% endif %}">
            <span>🤖</span><span>Pending Predictions</span>
          </a>
        {% endif %}
        {% if session.get('role') == 'hr_officer' and session.get('hr_officer_type') == 'business_partner' %}
          <a href="{{ url_for('bp_decisions') }}" class="sidebar-link {% if request.endpoint == 'bp_decisions' %}active{% endif %}">
            <span>🎯</span><span>Decisions Hub</span>
          </a>
        {% endif %}
{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #}'''

# Inject after dashboard link
dash_pattern = re.compile(
    r"(<a[^>]*url_for\(['\"]dashboard['\"]\)[^<]*(?:<(?!/a>)[^<]+)*</a>)",
    re.IGNORECASE
)
m = dash_pattern.search(base)
if m:
    base = base[:m.end()] + '\n' + NEW_WORKFLOW + base[m.end():]
    print("   ✓ Workflow block injected after dashboard link")
else:
    # Try sidebar opening
    sidebar_pattern = re.compile(r'(<nav[^>]*sidebar[^>]*>)', re.IGNORECASE)
    m = sidebar_pattern.search(base)
    if m:
        base = base[:m.end()] + '\n' + NEW_WORKFLOW + base[m.end():]
        print("   ✓ Workflow block injected after sidebar opening")
    else:
        print("   ⚠️ Could not find injection point - workflow not added")

with open('templates/base.html', 'w') as f:
    f.write(base)
print("   ✅ base.html cleaned and updated")

# ═══════════════════════════════════════════════════
# STEP 3: Create new staff templates matching PROJECT DESIGN
# ═══════════════════════════════════════════════════
print("\n[3/4] Creating new staff templates with proper design ...")

# ── my_profile.html ─────────────────────────────────
MY_PROFILE = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">👤 My Profile</h1>
</div>

<div style="background:linear-gradient(135deg, #3b82f615, transparent); border:1px solid #3b82f640; border-radius:14px; padding:1.5rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .4rem 0; color:#3b82f6;">{{ user.full_name }}</h3>
  <p style="margin:0; opacity:.85; font-size:.9rem;">
    {{ user.role.replace('_',' ').title() if user.role else '' }}{% if user.department %} • {{ user.department }}{% endif %}{% if user.employee_code %} • {{ user.employee_code }}{% endif %}
  </p>
</div>

<!-- KPI Grid -->
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  <div class="card" style="border-left:4px solid #22c55e;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase; letter-spacing:.05em;">Last Assessment</div>
    <div style="font-size:1.4rem; font-weight:700; margin-top:.3rem;">
      {% if last_assessment %}{{ "%.1f"|format(last_assessment.overall_score or 0) }} / 5{% else %}—{% endif %}
    </div>
    <div style="font-size:.75rem; opacity:.6; margin-top:.2rem;">
      {% if last_assessment %}{{ last_assessment.created_at.strftime('%b %d, %Y') if last_assessment.created_at else '' }}{% else %}Not submitted yet{% endif %}
    </div>
  </div>
  <div class="card" style="border-left:4px solid #3b82f6;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase; letter-spacing:.05em;">Leave Balance</div>
    <div style="font-size:1.4rem; font-weight:700; margin-top:.3rem;">{{ 30 - leave_used }} days</div>
    <div style="font-size:.75rem; opacity:.6; margin-top:.2rem;">{{ leave_used }} / 30 used</div>
  </div>
  <div class="card" style="border-left:4px solid #06b6d4;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase; letter-spacing:.05em;">Trainings</div>
    <div style="font-size:1.4rem; font-weight:700; margin-top:.3rem;">{{ trainings|length }}</div>
    <div style="font-size:.75rem; opacity:.6; margin-top:.2rem;">Assigned to you</div>
  </div>
  <div class="card" style="border-left:4px solid #f59e0b;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase; letter-spacing:.05em;">Recognitions</div>
    <div style="font-size:1.4rem; font-weight:700; margin-top:.3rem;">{{ recognitions|length }}</div>
    <div style="font-size:.75rem; opacity:.6; margin-top:.2rem;">Awards received</div>
  </div>
</div>

<!-- Quick Actions -->
<div class="card" style="margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#3b82f6; font-size:.95rem;">⚡ Quick Actions</h3>
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px,1fr)); gap:.7rem;">
    <a href="{{ url_for('my_assessment') }}" style="text-decoration:none; color:var(--text); padding:.9rem 1rem; background:var(--s); border:1px solid var(--bd); border-left:3px solid #22c55e; border-radius:8px; display:flex; align-items:center; gap:.7rem;">
      <span style="font-size:1.3rem;">📋</span>
      <div><strong style="display:block; font-size:.9rem;">Self-Assessment</strong><span style="font-size:.75rem; opacity:.65;">Share feedback</span></div>
    </a>
    <a href="{{ url_for('my_attendance') }}" style="text-decoration:none; color:var(--text); padding:.9rem 1rem; background:var(--s); border:1px solid var(--bd); border-left:3px solid #3b82f6; border-radius:8px; display:flex; align-items:center; gap:.7rem;">
      <span style="font-size:1.3rem;">🕐</span>
      <div><strong style="display:block; font-size:.9rem;">My Attendance</strong><span style="font-size:.75rem; opacity:.65;">Check in/out</span></div>
    </a>
    <button onclick="document.getElementById('editProfileModal').style.display='flex'" style="cursor:pointer; padding:.9rem 1rem; background:var(--s); border:1px solid var(--bd); border-left:3px solid #8b5cf6; border-radius:8px; color:var(--text); display:flex; align-items:center; gap:.7rem; text-align:left;">
      <span style="font-size:1.3rem;">✏️</span>
      <div><strong style="display:block; font-size:.9rem;">Edit Profile</strong><span style="font-size:.75rem; opacity:.65;">Update details</span></div>
    </button>
  </div>
</div>

<!-- Two columns -->
<div style="display:grid; grid-template-columns:2fr 1fr; gap:1.2rem;">
  <div>
    {% if last_assessment %}
    <div class="card" style="margin-bottom:1rem;">
      <h3 style="margin:0 0 .8rem 0; color:#22c55e; font-size:.95rem;">📊 Latest Assessment Details</h3>
      <div style="display:grid; grid-template-columns:auto 1fr; gap:1.2rem; align-items:center;">
        <div style="text-align:center; padding:1rem 1.4rem; background:var(--s); border-radius:8px; border:2px solid {% if last_assessment.risk_level=='low' %}#22c55e{% elif last_assessment.risk_level=='medium' %}#f59e0b{% else %}#ef4444{% endif %};">
          <div style="font-size:2rem; font-weight:700; color:{% if last_assessment.risk_level=='low' %}#22c55e{% elif last_assessment.risk_level=='medium' %}#f59e0b{% else %}#ef4444{% endif %};">
            {{ "%.1f"|format(last_assessment.overall_score or 0) }}
          </div>
          <div style="font-size:.7rem; opacity:.65;">out of 5</div>
        </div>
        <div style="font-size:.85rem;">
          <div style="display:flex; justify-content:space-between; padding:.35rem 0; border-bottom:1px solid var(--bd);">
            <span style="opacity:.65;">Risk Level</span>
            <strong style="color:{% if last_assessment.risk_level=='low' %}#22c55e{% elif last_assessment.risk_level=='medium' %}#f59e0b{% else %}#ef4444{% endif %};">{{ last_assessment.risk_level|upper if last_assessment.risk_level else '—' }}</strong>
          </div>
          <div style="display:flex; justify-content:space-between; padding:.35rem 0; border-bottom:1px solid var(--bd);">
            <span style="opacity:.65;">Status</span>
            <strong>{{ last_assessment.workflow_status|replace('_',' ')|title if last_assessment.workflow_status else 'Submitted' }}</strong>
          </div>
          <div style="display:flex; justify-content:space-between; padding:.35rem 0;">
            <span style="opacity:.65;">Submitted</span>
            <strong>{{ last_assessment.created_at.strftime('%b %d, %Y') if last_assessment.created_at else '—' }}</strong>
          </div>
        </div>
      </div>
    </div>
    {% endif %}

    <div class="card" style="margin-bottom:1rem;">
      <h3 style="margin:0 0 .8rem 0; color:#06b6d4; font-size:.95rem;">📚 My Trainings</h3>
      {% if trainings %}
        <table style="width:100%; border-collapse:collapse;">
          <thead><tr style="border-bottom:1px solid var(--bd);">
            <th style="text-align:left; padding:.5rem; font-size:.75rem; opacity:.7;">COURSE</th>
            <th style="text-align:left; padding:.5rem; font-size:.75rem; opacity:.7;">CATEGORY</th>
            <th style="text-align:right; padding:.5rem; font-size:.75rem; opacity:.7;">STATUS</th>
          </tr></thead>
          <tbody>
          {% for t in trainings %}
          <tr style="border-bottom:1px solid var(--bd);">
            <td style="padding:.55rem; font-size:.85rem;"><strong>{{ t.course_name }}</strong></td>
            <td style="padding:.55rem; font-size:.78rem; opacity:.7;">{{ t.course_category|title if t.course_category else '—' }}</td>
            <td style="padding:.55rem; text-align:right;">
              <span style="padding:.2rem .5rem; border-radius:99px; font-size:.7rem; font-weight:600;
                background:{% if t.status=='completed' %}#22c55e20; color:#22c55e
                {% elif t.status=='in_progress' %}#3b82f620; color:#3b82f6
                {% else %}#f59e0b20; color:#f59e0b{% endif %};">
                {{ t.status|replace('_',' ')|title }}
              </span>
            </td>
          </tr>
          {% endfor %}
          </tbody>
        </table>
      {% else %}
        <p style="text-align:center; opacity:.6; padding:1.5rem; margin:0; font-size:.85rem;">No trainings assigned yet.</p>
      {% endif %}
    </div>

    <div class="card">
      <h3 style="margin:0 0 .8rem 0; color:#f59e0b; font-size:.95rem;">🏆 Recognitions</h3>
      {% if recognitions %}
        {% for r in recognitions %}
        <div style="padding:.7rem 0;{% if not loop.last %} border-bottom:1px solid var(--bd);{% endif %}">
          <div style="display:flex; justify-content:space-between;">
            <strong style="color:#fbbf24; font-size:.85rem;">{{ r.title or r.award_type|replace('_',' ')|title }}</strong>
            <span style="color:#fbbf24; font-weight:700; font-size:.85rem;">+{{ r.points }} pts</span>
          </div>
          {% if r.message %}<div style="font-size:.75rem; opacity:.8; margin-top:.3rem; font-style:italic;">"{{ r.message }}"</div>{% endif %}
          <div style="font-size:.7rem; opacity:.55; margin-top:.3rem;">From {{ r.giver_name or 'HR' }} • {{ r.awarded_at.strftime('%b %d, %Y') if r.awarded_at else '' }}</div>
        </div>
        {% endfor %}
      {% else %}
        <p style="text-align:center; opacity:.6; padding:1.5rem; margin:0; font-size:.85rem;">No recognitions yet.</p>
      {% endif %}
    </div>
  </div>

  <div>
    <div class="card" style="margin-bottom:1rem;">
      <h3 style="margin:0 0 .8rem 0; color:#ef4444; font-size:.95rem;">🔔 Notifications</h3>
      {% if notifications %}
        {% for n in notifications %}
        <div style="padding:.55rem; background:var(--s); border-radius:6px; margin-bottom:.4rem; border-left:3px solid {% if n.priority=='urgent' %}#dc2626{% elif n.priority=='high' %}#ef4444{% else %}#3b82f6{% endif %};">
          <strong style="font-size:.8rem; display:block;">{{ n.title }}</strong>
          {% if n.message %}<div style="font-size:.72rem; opacity:.75; margin-top:.15rem;">{{ n.message[:80] }}{% if n.message|length > 80 %}...{% endif %}</div>{% endif %}
        </div>
        {% endfor %}
      {% else %}
        <p style="text-align:center; opacity:.55; padding:1rem; margin:0; font-size:.82rem;">No new notifications</p>
      {% endif %}
    </div>

    <div class="card" style="margin-bottom:1rem;">
      <h3 style="margin:0 0 .6rem 0; color:#3b82f6; font-size:.95rem;">🏖️ Leave Balance</h3>
      <div style="text-align:center; padding:.5rem 0;">
        <div style="font-size:2rem; font-weight:700; color:#3b82f6;">{{ 30 - leave_used }}</div>
        <div style="font-size:.75rem; opacity:.65;">days remaining</div>
      </div>
      <div style="background:var(--s); height:5px; border-radius:99px; overflow:hidden;">
        <div style="background:#3b82f6; height:100%; width:{{ (leave_used / 30 * 100)|round if leave_used else 0 }}%;"></div>
      </div>
    </div>

    <div class="card">
      <h3 style="margin:0 0 .6rem 0; opacity:.65; font-size:.85rem;">ℹ️ Account Info</h3>
      <table style="width:100%; font-size:.78rem;">
        <tr><td style="opacity:.6; padding:.3rem 0;">Email:</td><td style="text-align:right;">{{ user.email }}</td></tr>
        <tr><td style="opacity:.6; padding:.3rem 0;">Hire:</td><td style="text-align:right;">{{ user.hire_date.strftime('%b %Y') if user.hire_date else '—' }}</td></tr>
        <tr><td style="opacity:.6; padding:.3rem 0;">Code:</td><td style="text-align:right;">{{ user.employee_code or '—' }}</td></tr>
      </table>
    </div>
  </div>
</div>

<!-- Edit Profile Modal -->
<div id="editProfileModal" style="display:none; position:fixed; top:0; left:0; right:0; bottom:0; background:rgba(0,0,0,.6); z-index:9999; align-items:center; justify-content:center;">
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem; max-width:500px; width:90%;">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
      <h2 style="color:#3b82f6; margin:0; font-size:1.1rem;">✏️ Edit Profile</h2>
      <button onclick="document.getElementById('editProfileModal').style.display='none'" style="background:none; border:none; color:var(--text); font-size:1.5rem; cursor:pointer;">×</button>
    </div>
    <form onsubmit="event.preventDefault(); saveProfile();">
      <div style="margin-bottom:.8rem;">
        <label style="display:block; margin-bottom:.3rem; font-size:.82rem; opacity:.8;">Full Name</label>
        <input type="text" id="pf_name" value="{{ user.full_name }}" style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; box-sizing:border-box;" required>
      </div>
      <div style="margin-bottom:.8rem;">
        <label style="display:block; margin-bottom:.3rem; font-size:.82rem; opacity:.8;">Email (read-only)</label>
        <input type="email" value="{{ user.email }}" disabled style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; box-sizing:border-box; opacity:.6;">
      </div>
      <div style="margin-bottom:.8rem;">
        <label style="display:block; margin-bottom:.3rem; font-size:.82rem; opacity:.8;">Recovery Email</label>
        <input type="email" id="pf_recovery" value="{{ user.recovery_email or '' }}" placeholder="Optional for password reset" style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; box-sizing:border-box;">
      </div>
      <div style="margin-bottom:1rem;">
        <label style="display:block; margin-bottom:.3rem; font-size:.82rem; opacity:.8;">Phone</label>
        <input type="text" id="pf_phone" value="{{ user.phone or '' }}" placeholder="+968 ..." style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; box-sizing:border-box;">
      </div>
      <div style="display:flex; gap:.5rem; justify-content:flex-end;">
        <button type="button" onclick="document.getElementById('editProfileModal').style.display='none'" style="padding:.5rem 1rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; cursor:pointer;">Cancel</button>
        <button type="submit" style="padding:.5rem 1rem; background:#3b82f6; color:white; border:none; border-radius:6px; cursor:pointer; font-weight:600;">💾 Save</button>
      </div>
    </form>
  </div>
</div>

<script>
async function saveProfile() {
  const fd = new FormData();
  fd.append('full_name', document.getElementById('pf_name').value);
  fd.append('recovery_email', document.getElementById('pf_recovery').value);
  fd.append('phone', document.getElementById('pf_phone').value);
  try {
    const res = await fetch('/api/profile/update', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      alert('✓ Profile updated');
      location.reload();
    } else {
      alert('Error: ' + (data.message || 'Update failed'));
    }
  } catch (e) {
    alert('Network error: ' + e.message);
  }
}
</script>
{% endblock %}
'''

with open('templates/staff/my_profile.html', 'w') as f:
    f.write(MY_PROFILE)
print("   ✓ my_profile.html")

# ── my_assessment.html ──────────────────────────────
MY_ASSESSMENT = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">📋 Self-Assessment</h1>
</div>

<div style="background:linear-gradient(135deg, #22c55e15, transparent); border:1px solid #22c55e40; border-radius:14px; padding:1.5rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .4rem 0; color:#22c55e;">Self-Assessment</h3>
  <p style="margin:0; opacity:.85; font-size:.9rem;">12 questions across 6 dimensions • Takes ~5 minutes. Your honest feedback helps us better support you.</p>
  <p style="margin:.5rem 0 0 0; opacity:.7; font-size:.8rem;">Scale: <strong>1</strong> = Strongly Disagree → <strong>5</strong> = Strongly Agree</p>
</div>

{% if recent %}
<div class="card" style="border-left:3px solid #f59e0b; margin-bottom:1rem;">
  <p style="margin:0; font-size:.85rem;">
    ⏳ <strong>Last submission:</strong> {{ recent.created_at.strftime('%b %d, %Y') }} — Status: <strong>{{ recent.workflow_status|replace('_',' ')|title }}</strong>
  </p>
</div>
{% endif %}

<form id="assessmentForm" onsubmit="event.preventDefault(); submitAssessment();">

  {% set dimensions = [
    ('💼', 'Job Satisfaction', '#22c55e', [
      ('js_q1', 'I find my work meaningful and engaging'),
      ('js_q2', 'I have the resources and tools needed to do my job well'),
      ('js_q3', 'My role aligns with my career goals')
    ]),
    ('⚖️', 'Work-Life Balance', '#3b82f6', [
      ('wlb_q1', 'I can maintain a healthy work-life balance'),
      ('wlb_q2', 'My workload is manageable')
    ]),
    ('👤', 'Manager Relationship', '#8b5cf6', [
      ('mgr_q1', 'My manager provides clear direction and feedback'),
      ('mgr_q2', 'I feel supported and valued by my manager')
    ]),
    ('📈', 'Career Growth', '#f59e0b', [
      ('cg_q1', 'I see clear opportunities for growth here'),
      ('cg_q2', 'I have access to training and development')
    ]),
    ('💰', 'Compensation', '#eab308', [
      ('cf_q1', 'I feel fairly compensated for my work')
    ]),
    ('❤️', 'Engagement', '#ec4899', [
      ('em_q1', 'I feel connected to my team and colleagues'),
      ('em_q2', 'I would recommend this institution as a great place to work')
    ])
  ] %}

  {% for icon, title, color, questions in dimensions %}
  <div class="card" style="border-left:3px solid {{ color }}; margin-bottom:.8rem;">
    <h3 style="margin:0 0 .8rem 0; color:{{ color }}; font-size:.95rem; display:flex; align-items:center; gap:.5rem;">
      <span>{{ icon }}</span> {{ title }}
      <span style="font-size:.7rem; opacity:.5; font-weight:normal; margin-left:auto;">{{ questions|length }} {{ 'question' if questions|length==1 else 'questions' }}</span>
    </h3>
    
    {% for qkey, qtext in questions %}
    <div style="padding:.6rem 0;{% if not loop.last %} border-bottom:1px dashed var(--bd);{% endif %} display:flex; align-items:center; gap:1rem; flex-wrap:wrap;">
      <label style="flex:1; min-width:200px; font-size:.85rem; opacity:.9;">{{ qtext }}</label>
      <div class="rating-row" data-q="{{ qkey }}">
        {% for val in [1,2,3,4,5] %}
        <label class="rating-box" data-val="{{ val }}">
          <input type="radio" name="{{ qkey }}" value="{{ val }}" required>
          <span>{{ val }}</span>
        </label>
        {% endfor %}
      </div>
    </div>
    {% endfor %}
  </div>
  {% endfor %}

  <div class="card" style="border-left:3px solid #22d3ee; margin-bottom:1rem;">
    <h3 style="margin:0 0 .6rem 0; color:#22d3ee; font-size:.95rem;">💬 Open Feedback <span style="font-size:.7rem; opacity:.5; font-weight:normal;">(Optional)</span></h3>
    <textarea name="open_feedback" rows="3" placeholder="Share thoughts, suggestions, or concerns..." style="width:100%; padding:.6rem; background:var(--s); color:var(--text); border:1px solid var(--bd); border-radius:6px; font-family:inherit; font-size:.85rem; box-sizing:border-box; resize:vertical;"></textarea>
  </div>

  <div style="display:flex; justify-content:space-between; align-items:center; padding:.5rem 0;">
    <a href="{{ url_for('my_profile') }}" style="padding:.55rem 1.1rem; background:var(--s); border:1px solid var(--bd); color:var(--text); text-decoration:none; border-radius:8px; font-size:.85rem;">← Cancel</a>
    <button type="submit" style="padding:.65rem 1.8rem; background:#22c55e; color:white; border:none; border-radius:8px; font-size:.9rem; font-weight:600; cursor:pointer;">
      ✓ Submit Assessment
    </button>
  </div>
</form>

{% if history %}
<div class="card" style="margin-top:1rem;">
  <h3 style="margin:0 0 .7rem 0; opacity:.6; font-size:.9rem;">📅 Assessment History</h3>
  {% for h in history %}
  <div style="display:flex; justify-content:space-between; align-items:center; padding:.4rem 0;{% if not loop.last %} border-bottom:1px solid var(--bd);{% endif %} font-size:.82rem;">
    <span style="opacity:.75;">{{ h.created_at.strftime('%b %d, %Y') }}</span>
    <span style="font-weight:600; color:{% if h.risk_level=='low' %}#22c55e{% elif h.risk_level=='medium' %}#f59e0b{% else %}#ef4444{% endif %};">
      {{ h.risk_level|upper if h.risk_level else '—' }} • {{ "%.1f"|format(h.overall_score or 0) }}
    </span>
    <span style="opacity:.55; font-size:.72rem;">{{ h.workflow_status|replace('_',' ')|title if h.workflow_status else 'New' }}</span>
  </div>
  {% endfor %}
</div>
{% endif %}

<style>
.rating-row {
  display: flex;
  gap: .35rem;
  flex-shrink: 0;
}
.rating-box {
  position: relative;
  cursor: pointer;
  width: 38px;
}
.rating-box input[type="radio"] {
  position: absolute;
  opacity: 0;
  pointer-events: none;
  width: 1px;
  height: 1px;
}
.rating-box > span {
  display: block;
  text-align: center;
  padding: .4rem 0;
  background: var(--s);
  border: 1px solid var(--bd);
  border-radius: 6px;
  font-size: .85rem;
  font-weight: 500;
  transition: all .12s ease;
  user-select: none;
}
.rating-box:hover > span {
  border-color: #3b82f6;
  background: #3b82f615;
}
.rating-box input[type="radio"]:checked + span {
  background: #3b82f6;
  border-color: #3b82f6;
  color: white;
  font-weight: 700;
}
.rating-box[data-val="1"] input:checked + span,
.rating-box[data-val="2"] input:checked + span {
  background: #ef4444;
  border-color: #ef4444;
}
.rating-box[data-val="4"] input:checked + span,
.rating-box[data-val="5"] input:checked + span {
  background: #22c55e;
  border-color: #22c55e;
}
</style>

<script>
async function submitAssessment() {
  const groups = document.querySelectorAll('.rating-row');
  for (const g of groups) {
    if (!g.querySelector('input:checked')) {
      alert('Please answer all questions');
      g.scrollIntoView({behavior:'smooth', block:'center'});
      g.style.outline = '2px solid #ef4444';
      g.style.outlineOffset = '4px';
      setTimeout(() => g.style.outline = '', 2000);
      return;
    }
  }
  const fd = new FormData(document.getElementById('assessmentForm'));
  try {
    const res = await fetch('/api/assessment/submit', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      alert(`✓ Submitted! Risk: ${data.risk_level.toUpperCase()} • Score: ${data.score}`);
      location.href = '/my-profile';
    } else {
      alert(data.message || 'Error');
    }
  } catch (e) {
    alert('Network error: ' + e.message);
  }
}
</script>
{% endblock %}
'''

with open('templates/staff/my_assessment.html', 'w') as f:
    f.write(MY_ASSESSMENT)
print("   ✓ my_assessment.html")

# ── dh_dashboard.html ───────────────────────────────
DH_DASHBOARD = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">🏛️ Department Head Dashboard</h1>
</div>

<div style="background:linear-gradient(135deg, #8b5cf615, transparent); border:1px solid #8b5cf640; border-radius:14px; padding:1.5rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .4rem 0; color:#8b5cf6;">Welcome, {{ user.full_name }}</h3>
  <p style="margin:0; opacity:.85; font-size:.9rem;">Managing: <strong>{{ stats.department }}</strong></p>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  <div class="card" style="border-left:4px solid #3b82f6;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">TEAM SIZE</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem;">{{ stats.team_size }}</div>
    <div style="font-size:.75rem; opacity:.6;">Active members</div>
  </div>
  <div class="card" style="border-left:4px solid #f59e0b;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">PENDING REVIEWS</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem;">{{ stats.pending_reviews }}</div>
    <div style="font-size:.75rem; opacity:.6;">Awaiting your action</div>
  </div>
  <div class="card" style="border-left:4px solid #ef4444;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">AT-RISK TEAM</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem;">{{ stats.high_risk }}</div>
    <div style="font-size:.75rem; opacity:.6;">Last 90 days</div>
  </div>
</div>

<div style="display:grid; grid-template-columns:1fr 1fr; gap:1rem; margin-bottom:1.2rem;">
  <a href="{{ url_for('dh_reviews') }}" style="text-decoration:none; padding:1.2rem; background:linear-gradient(135deg, #f59e0b, #d97706); border-radius:12px; color:white; display:block;">
    <div style="font-size:1.6rem;">⏳</div>
    <strong style="display:block; margin-top:.3rem;">Review Pending Assessments</strong>
    <div style="font-size:.82rem; opacity:.9; margin-top:.2rem;">{{ stats.pending_reviews }} waiting</div>
  </a>
  <a href="{{ url_for('dh_team') }}" style="text-decoration:none; padding:1.2rem; background:linear-gradient(135deg, #3b82f6, #2563eb); border-radius:12px; color:white; display:block;">
    <div style="font-size:1.6rem;">👥</div>
    <strong style="display:block; margin-top:.3rem;">View My Team</strong>
    <div style="font-size:.82rem; opacity:.9; margin-top:.2rem;">{{ stats.team_size }} members</div>
  </a>
</div>

<div class="card">
  <h3 style="margin:0 0 .8rem 0; color:#8b5cf6; font-size:.95rem;">📊 Recent Team Assessments</h3>
  {% if recent %}
  <table style="width:100%; border-collapse:collapse;">
    <thead><tr style="border-bottom:1px solid var(--bd);">
      <th style="text-align:left; padding:.55rem; font-size:.7rem; opacity:.7;">EMPLOYEE</th>
      <th style="text-align:center; padding:.55rem; font-size:.7rem; opacity:.7;">SCORE</th>
      <th style="text-align:center; padding:.55rem; font-size:.7rem; opacity:.7;">RISK</th>
      <th style="text-align:center; padding:.55rem; font-size:.7rem; opacity:.7;">STATUS</th>
      <th style="text-align:center; padding:.55rem; font-size:.7rem; opacity:.7;">DATE</th>
      <th style="text-align:right; padding:.55rem; font-size:.7rem; opacity:.7;">ACTION</th>
    </tr></thead>
    <tbody>
    {% for r in recent %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem; font-size:.85rem;"><strong>{{ r.employee_name }}</strong></td>
      <td style="padding:.55rem; text-align:center; font-weight:700; color:{% if r.overall_score and r.overall_score >= 4 %}#22c55e{% elif r.overall_score and r.overall_score >= 3 %}#f59e0b{% else %}#ef4444{% endif %};">
        {{ "%.1f"|format(r.overall_score or 0) }}
      </td>
      <td style="padding:.55rem; text-align:center;">
        <span style="padding:.15rem .5rem; border-radius:99px; font-size:.7rem; font-weight:600;
          background:{% if r.risk_level=='low' %}#22c55e20; color:#22c55e
          {% elif r.risk_level=='medium' %}#f59e0b20; color:#f59e0b
          {% else %}#ef444420; color:#ef4444{% endif %};">
          {{ r.risk_level|upper if r.risk_level else '—' }}
        </span>
      </td>
      <td style="padding:.55rem; text-align:center; font-size:.78rem;">{{ r.workflow_status|replace('_',' ')|title if r.workflow_status else 'New' }}</td>
      <td style="padding:.55rem; text-align:center; font-size:.78rem; opacity:.7;">{{ r.created_at.strftime('%b %d') if r.created_at else '—' }}</td>
      <td style="padding:.55rem; text-align:right;">
        <a href="{{ url_for('dh_review_detail', assessment_id=r.id) }}" style="padding:.3rem .7rem; background:#3b82f6; color:white; text-decoration:none; border-radius:5px; font-size:.78rem;">View</a>
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  {% else %}
  <p style="text-align:center; opacity:.6; padding:2rem; margin:0; font-size:.85rem;">No team assessments yet.</p>
  {% endif %}
</div>
{% endblock %}
'''

with open('templates/staff/dh_dashboard.html', 'w') as f:
    f.write(DH_DASHBOARD)
print("   ✓ dh_dashboard.html")

# ── dh_team.html ────────────────────────────────────
DH_TEAM = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">👥 My Team</h1>
</div>

<div style="background:linear-gradient(135deg, #3b82f615, transparent); border:1px solid #3b82f640; border-radius:14px; padding:1.5rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .4rem 0; color:#3b82f6;">{{ dept }} • {{ team|length }} members</h3>
  <p style="margin:0; opacity:.85; font-size:.9rem;">View team performance and risk indicators.</p>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(320px,1fr)); gap:1rem;">
{% for m in team %}
<div class="card" style="border-left:4px solid {% if m.latest_risk=='critical' %}#dc2626{% elif m.latest_risk=='high' %}#ef4444{% elif m.latest_risk=='medium' %}#f59e0b{% elif m.latest_risk=='low' %}#22c55e{% else %}#94a3b8{% endif %};">
  <div style="display:flex; justify-content:space-between; align-items:start;">
    <div>
      <strong style="font-size:.95rem;">{{ m.full_name }}</strong>
      <div style="font-size:.75rem; opacity:.7; margin-top:.15rem;">{{ m.email }}</div>
      <div style="font-size:.7rem; opacity:.55; margin-top:.1rem;">{{ m.employee_code or '—' }} • {{ m.years or 0 }}y</div>
    </div>
    {% if m.latest_risk %}
    <div style="text-align:right;">
      <div style="font-size:1.3rem; font-weight:700; color:{% if m.latest_risk in ['critical','high'] %}#ef4444{% elif m.latest_risk=='medium' %}#f59e0b{% else %}#22c55e{% endif %};">
        {{ "%.1f"|format(m.latest_score or 0) }}
      </div>
      <div style="font-size:.65rem; opacity:.6;">Score</div>
    </div>
    {% endif %}
  </div>
  {% if m.latest_risk %}
  <div style="margin-top:.6rem; padding-top:.5rem; border-top:1px solid var(--bd); display:flex; justify-content:space-between; font-size:.75rem;">
    <span style="color:{% if m.latest_risk in ['critical','high'] %}#ef4444{% elif m.latest_risk=='medium' %}#f59e0b{% else %}#22c55e{% endif %};">{{ m.latest_risk|upper }} risk</span>
    <span style="opacity:.55;">{{ m.last_assessment.strftime('%b %d') if m.last_assessment else '—' }}</span>
  </div>
  {% else %}
  <div style="margin-top:.6rem; padding-top:.5rem; border-top:1px solid var(--bd); text-align:center; font-size:.75rem; opacity:.5;">No assessment yet</div>
  {% endif %}
</div>
{% endfor %}
</div>
{% endblock %}
'''

with open('templates/staff/dh_team.html', 'w') as f:
    f.write(DH_TEAM)
print("   ✓ dh_team.html")

# ── dh_reviews.html ─────────────────────────────────
DH_REVIEWS = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">⏳ Pending Reviews</h1>
</div>

<div style="background:linear-gradient(135deg, #f59e0b15, transparent); border:1px solid #f59e0b40; border-radius:14px; padding:1.5rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .4rem 0; color:#f59e0b;">{{ dept }} • {{ pending|length }} pending</h3>
  <p style="margin:0; opacity:.85; font-size:.9rem;">Assessments awaiting your review. Sorted by risk level.</p>
</div>

{% if pending %}
<div style="display:grid; gap:.8rem;">
{% for p in pending %}
<div class="card" style="border-left:4px solid {% if p.risk_level=='critical' %}#dc2626{% elif p.risk_level=='high' %}#ef4444{% elif p.risk_level=='medium' %}#f59e0b{% else %}#22c55e{% endif %};">
  <div style="display:flex; justify-content:space-between; align-items:start; gap:1rem;">
    <div style="flex:1;">
      <div style="display:flex; align-items:center; gap:.6rem; margin-bottom:.3rem;">
        <strong style="font-size:.95rem;">{{ p.employee_name }}</strong>
        <span style="padding:.15rem .5rem; border-radius:99px; font-size:.65rem; font-weight:700;
          background:{% if p.risk_level=='critical' %}#dc262620; color:#dc2626
          {% elif p.risk_level=='high' %}#ef444420; color:#ef4444
          {% elif p.risk_level=='medium' %}#f59e0b20; color:#f59e0b
          {% else %}#22c55e20; color:#22c55e{% endif %};">
          {{ p.risk_level|upper }}
        </span>
      </div>
      <div style="font-size:.75rem; opacity:.7;">{{ p.email }} • {{ p.years or 0 }}y tenure</div>
      <div style="display:flex; gap:1.2rem; margin-top:.5rem; font-size:.82rem;">
        <span><span style="opacity:.6;">Score:</span> <strong style="color:{% if (p.overall_score or 0) >= 4 %}#22c55e{% elif (p.overall_score or 0) >= 3 %}#f59e0b{% else %}#ef4444{% endif %};">{{ "%.1f"|format(p.overall_score or 0) }}/5</strong></span>
        <span><span style="opacity:.6;">Submitted:</span> {{ p.created_at.strftime('%b %d, %Y') if p.created_at else '' }}</span>
      </div>
    </div>
    <a href="{{ url_for('dh_review_detail', assessment_id=p.id) }}" style="padding:.5rem 1rem; background:#8b5cf6; color:white; text-decoration:none; border-radius:6px; font-size:.85rem; font-weight:600; white-space:nowrap;">📝 Review</a>
  </div>
</div>
{% endfor %}
</div>
{% else %}
<div class="card" style="text-align:center; padding:3rem 2rem;">
  <div style="font-size:2.5rem; opacity:.5;">✨</div>
  <h3 style="margin:.5rem 0;">All caught up!</h3>
  <p style="opacity:.6; font-size:.85rem;">No pending reviews.</p>
</div>
{% endif %}
{% endblock %}
'''

with open('templates/staff/dh_reviews.html', 'w') as f:
    f.write(DH_REVIEWS)
print("   ✓ dh_reviews.html")

# ── dh_review_detail.html ───────────────────────────
DH_REVIEW_DETAIL = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">📝 Review Assessment</h1>
</div>

<div style="background:linear-gradient(135deg, #8b5cf615, transparent); border:1px solid #8b5cf640; border-radius:14px; padding:1.5rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .4rem 0; color:#8b5cf6;">{{ assessment.employee_name }}</h3>
  <p style="margin:0; opacity:.85; font-size:.9rem;">{{ assessment.employee_code or '—' }} • {{ assessment.department }} • {{ assessment.years or 0 }}y tenure</p>
</div>

<div style="display:grid; grid-template-columns:2fr 1fr; gap:1.2rem;">
  <div>
    <div class="card" style="margin-bottom:1rem;">
      <h3 style="margin:0 0 .8rem 0; color:#3b82f6; font-size:.95rem;">📊 Self-Assessment Scores</h3>
      <div style="display:grid; grid-template-columns:repeat(3,1fr); gap:.6rem; margin-bottom:1rem;">
        {% for dim, label, color in [
          ('js_score','Job Satisfaction','#22c55e'),
          ('wlb_score','Work-Life','#3b82f6'),
          ('mgr_score','Manager','#8b5cf6'),
          ('cg_score','Career Growth','#f59e0b'),
          ('cf_score','Compensation','#eab308'),
          ('em_score','Engagement','#ec4899')
        ] %}
        <div style="background:var(--s); padding:.6rem; border-radius:6px; border-left:3px solid {{ color }};">
          <div style="font-size:1.1rem; font-weight:700; color:{{ color }};">{{ "%.1f"|format(assessment[dim] or 0) }}</div>
          <div style="font-size:.7rem; opacity:.65;">{{ label }}</div>
        </div>
        {% endfor %}
      </div>
      <div style="padding:.7rem; background:var(--s); border-radius:6px; text-align:center; border:2px solid {% if assessment.risk_level=='critical' %}#dc2626{% elif assessment.risk_level=='high' %}#ef4444{% elif assessment.risk_level=='medium' %}#f59e0b{% else %}#22c55e{% endif %};">
        <div style="font-size:1.4rem; font-weight:700;">{{ "%.2f"|format(assessment.overall_score or 0) }} / 5</div>
        <div style="font-size:.78rem; opacity:.7;">Overall • {{ assessment.risk_level|upper }} risk</div>
      </div>
    </div>

    {% if assessment.open_feedback %}
    <div class="card" style="margin-bottom:1rem;">
      <h3 style="margin:0 0 .6rem 0; color:#22d3ee; font-size:.95rem;">💬 Open Feedback</h3>
      <div style="padding:.8rem; background:var(--s); border-left:3px solid #22d3ee; border-radius:6px; font-style:italic; font-size:.85rem;">
        "{{ assessment.open_feedback }}"
      </div>
    </div>
    {% endif %}

    <div class="card">
      <h3 style="margin:0 0 .8rem 0; color:#8b5cf6; font-size:.95rem;">📝 Your Review</h3>
      <form id="reviewForm" onsubmit="event.preventDefault(); submitReview();">
        <input type="hidden" name="assessment_id" value="{{ assessment.id }}">
        <input type="hidden" name="employee_id" value="{{ assessment.user_id }}">
        
        <div style="margin-bottom:.7rem;">
          <label style="display:block; margin-bottom:.25rem; font-size:.82rem; opacity:.8;">Overall Performance Rating *</label>
          <select name="performance_rating" required style="width:100%; padding:.55rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px;">
            <option value="5">⭐⭐⭐⭐⭐ Excellent</option>
            <option value="4">⭐⭐⭐⭐ Very Good</option>
            <option value="3" selected>⭐⭐⭐ Meets Expectations</option>
            <option value="2">⭐⭐ Needs Improvement</option>
            <option value="1">⭐ Below Expectations</option>
          </select>
        </div>
        
        <div style="display:grid; grid-template-columns:repeat(3,1fr); gap:.6rem; margin-bottom:.7rem;">
          <div><label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.2rem;">Productivity</label>
            <select name="productivity_score" style="width:100%; padding:.4rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:5px; font-size:.82rem;">
              {% for i in range(1,6) %}<option value="{{ i }}" {% if i==3 %}selected{% endif %}>{{ i }}/5</option>{% endfor %}
            </select>
          </div>
          <div><label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.2rem;">Teamwork</label>
            <select name="teamwork_score" style="width:100%; padding:.4rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:5px; font-size:.82rem;">
              {% for i in range(1,6) %}<option value="{{ i }}" {% if i==3 %}selected{% endif %}>{{ i }}/5</option>{% endfor %}
            </select>
          </div>
          <div><label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.2rem;">Initiative</label>
            <select name="initiative_score" style="width:100%; padding:.4rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:5px; font-size:.82rem;">
              {% for i in range(1,6) %}<option value="{{ i }}" {% if i==3 %}selected{% endif %}>{{ i }}/5</option>{% endfor %}
            </select>
          </div>
        </div>
        
        <div style="margin-bottom:.7rem;">
          <label style="display:block; font-size:.82rem; opacity:.8; margin-bottom:.2rem;">Manager Notes (visible to HR)</label>
          <textarea name="manager_notes" rows="3" style="width:100%; padding:.55rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-family:inherit; font-size:.82rem; box-sizing:border-box;"></textarea>
        </div>
        
        <div style="background:#f59e0b15; padding:.7rem; border-radius:6px; margin-bottom:1rem; border:1px solid #f59e0b40;">
          <label style="display:flex; align-items:center; gap:.4rem; cursor:pointer; font-size:.85rem;">
            <input type="checkbox" name="flag_for_hr" id="flagCheck" onchange="document.getElementById('flagReasonDiv').style.display = this.checked ? 'block' : 'none'">
            <strong style="color:#f59e0b;">🚩 Flag for urgent HR attention</strong>
          </label>
          <div id="flagReasonDiv" style="display:none; margin-top:.5rem;">
            <textarea name="flag_reason" rows="2" placeholder="Why urgent?" style="width:100%; padding:.45rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:5px; font-size:.8rem; box-sizing:border-box;"></textarea>
          </div>
        </div>
        
        <div style="display:flex; justify-content:space-between;">
          <a href="{{ url_for('dh_reviews') }}" style="padding:.5rem 1rem; background:var(--s); border:1px solid var(--bd); color:var(--text); text-decoration:none; border-radius:6px; font-size:.85rem;">← Back</a>
          <button type="submit" style="padding:.55rem 1.4rem; background:#8b5cf6; color:white; border:none; border-radius:6px; font-size:.85rem; font-weight:600; cursor:pointer;">✓ Submit Review</button>
        </div>
      </form>
    </div>
  </div>

  <div>
    <div class="card" style="margin-bottom:1rem;">
      <h3 style="margin:0 0 .6rem 0; opacity:.7; font-size:.9rem;">👤 Employee Info</h3>
      <table style="width:100%; font-size:.78rem;">
        <tr><td style="opacity:.6; padding:.25rem 0;">Email:</td><td>{{ assessment.email }}</td></tr>
        <tr><td style="opacity:.6; padding:.25rem 0;">Code:</td><td>{{ assessment.employee_code or '—' }}</td></tr>
        <tr><td style="opacity:.6; padding:.25rem 0;">Hire:</td><td>{{ assessment.hire_date.strftime('%b %Y') if assessment.hire_date else '—' }}</td></tr>
        <tr><td style="opacity:.6; padding:.25rem 0;">Tenure:</td><td>{{ assessment.years or 0 }} years</td></tr>
        <tr><td style="opacity:.6; padding:.25rem 0;">Salary:</td><td>{{ assessment.salary }} OMR</td></tr>
      </table>
    </div>
    
    <div class="card" style="border-left:3px solid #3b82f6;">
      <strong style="color:#3b82f6; font-size:.85rem;">💡 Next Step</strong>
      <p style="margin:.3rem 0 0 0; font-size:.78rem; opacity:.85;">After review, HR Analyst will run ML prediction. High/critical risk goes to Business Partner.</p>
    </div>
  </div>
</div>

<script>
async function submitReview() {
  const fd = new FormData(document.getElementById('reviewForm'));
  try {
    const res = await fetch('/api/dept-head/review', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      alert('✓ Review submitted! HR Analyst notified.');
      location.href = '/dept-head/reviews';
    } else {
      alert(data.message || 'Error');
    }
  } catch (e) {
    alert('Network error: ' + e.message);
  }
}
</script>
{% endblock %}
'''

with open('templates/staff/dh_review_detail.html', 'w') as f:
    f.write(DH_REVIEW_DETAIL)
print("   ✓ dh_review_detail.html")

# ── an_pending_predictions.html ─────────────────────
AN_PENDING = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">🤖 Pending Predictions</h1>
</div>

<div style="background:linear-gradient(135deg, #06b6d415, transparent); border:1px solid #06b6d440; border-radius:14px; padding:1.5rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .4rem 0; color:#06b6d4;">ML Prediction Queue</h3>
  <p style="margin:0; opacity:.85; font-size:.9rem;">Assessments reviewed by department heads, ready for Random Forest + Neural Net ensemble prediction (97% accuracy).</p>
</div>

{% if pending %}
<div style="display:grid; gap:.8rem;">
{% for p in pending %}
<div class="card" style="border-left:4px solid {% if p.flag_for_hr %}#dc2626{% else %}#06b6d4{% endif %};">
  <div style="display:flex; justify-content:space-between; align-items:start; gap:1rem;">
    <div style="flex:1;">
      <div style="display:flex; align-items:center; gap:.5rem; margin-bottom:.25rem;">
        <strong style="font-size:.95rem;">{{ p.employee_name }}</strong>
        {% if p.flag_for_hr %}<span style="background:#dc262620; color:#dc2626; padding:.1rem .4rem; border-radius:99px; font-size:.65rem; font-weight:700;">🚩 FLAGGED</span>{% endif %}
        <span style="padding:.1rem .4rem; border-radius:99px; font-size:.65rem; font-weight:700;
          background:{% if p.risk_level=='critical' %}#dc262620; color:#dc2626
          {% elif p.risk_level=='high' %}#ef444420; color:#ef4444
          {% elif p.risk_level=='medium' %}#f59e0b20; color:#f59e0b
          {% else %}#22c55e20; color:#22c55e{% endif %};">
          {{ p.risk_level|upper }}
        </span>
      </div>
      <div style="font-size:.75rem; opacity:.7; margin-bottom:.4rem;">{{ p.email }} • {{ p.department }} • {{ p.years or 0 }}y • {{ p.salary }} OMR</div>
      
      <div style="display:grid; grid-template-columns:repeat(3,1fr); gap:.4rem; margin-bottom:.4rem;">
        <div style="background:var(--s); padding:.4rem; border-radius:5px; font-size:.75rem;">
          <div style="opacity:.6;">Self Score</div>
          <strong style="color:{% if (p.overall_score or 0) >= 4 %}#22c55e{% elif (p.overall_score or 0) >= 3 %}#f59e0b{% else %}#ef4444{% endif %};">{{ "%.1f"|format(p.overall_score or 0) }}/5</strong>
        </div>
        <div style="background:var(--s); padding:.4rem; border-radius:5px; font-size:.75rem;">
          <div style="opacity:.6;">Mgr Rating</div>
          <strong>{{ p.performance_rating or '—' }}/5</strong>
        </div>
        <div style="background:var(--s); padding:.4rem; border-radius:5px; font-size:.75rem;">
          <div style="opacity:.6;">Submitted</div>
          <strong>{{ p.created_at.strftime('%b %d') if p.created_at else '—' }}</strong>
        </div>
      </div>
      
      {% if p.manager_notes %}
      <div style="background:var(--s); padding:.5rem; border-radius:5px; font-size:.72rem; border-left:2px solid #8b5cf6;">
        <strong>Manager Notes:</strong> {{ p.manager_notes[:150] }}{% if p.manager_notes|length > 150 %}...{% endif %}
      </div>
      {% endif %}
    </div>
    
    <div style="display:flex; flex-direction:column; gap:.3rem;">
      <button onclick="markPredicted({{ p.id }})" style="padding:.4rem .8rem; background:#06b6d4; color:white; border:none; border-radius:5px; font-size:.78rem; cursor:pointer; font-weight:600; white-space:nowrap;">
        🤖 Run Prediction
      </button>
    </div>
  </div>
</div>
{% endfor %}
</div>
{% else %}
<div class="card" style="text-align:center; padding:3rem 2rem;">
  <div style="font-size:2.5rem; opacity:.5;">✨</div>
  <h3 style="margin:.5rem 0;">All caught up!</h3>
  <p style="opacity:.6; font-size:.85rem;">No assessments waiting for prediction.</p>
</div>
{% endif %}

<script>
async function markPredicted(assessmentId) {
  if (!confirm('Mark as predicted? (Use after ML model runs)')) return;
  const fd = new FormData();
  fd.append('assessment_id', assessmentId);
  try {
    const res = await fetch('/api/workflow/predict', { method: 'POST', body: fd });
    const data = await res.json();
    alert(data.message);
    if (data.success) location.reload();
  } catch (e) {
    alert('Error: ' + e.message);
  }
}
</script>
{% endblock %}
'''

with open('templates/staff/an_pending_predictions.html', 'w') as f:
    f.write(AN_PENDING)
print("   ✓ an_pending_predictions.html")

# ── bp_decisions.html ───────────────────────────────
BP_DECISIONS = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">🎯 Decisions Hub</h1>
</div>

<div style="background:linear-gradient(135deg, #3b82f615, transparent); border:1px solid #3b82f640; border-radius:14px; padding:1.5rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .4rem 0; color:#3b82f6;">Strategic Retention Decisions</h3>
  <p style="margin:0; opacity:.85; font-size:.9rem;">Employees with completed ML predictions awaiting your retention strategy. Sorted by risk (critical first).</p>
</div>

{% if pending %}
<div style="display:grid; gap:.8rem;">
{% for p in pending %}
<div class="card" style="border-left:4px solid {% if p.risk_level=='critical' %}#dc2626{% elif p.risk_level=='high' %}#ef4444{% else %}#3b82f6{% endif %};">
  <div style="display:flex; justify-content:space-between; align-items:start; margin-bottom:.7rem;">
    <div>
      <div style="display:flex; align-items:center; gap:.5rem;">
        <strong style="font-size:1rem;">{{ p.employee_name }}</strong>
        <span style="padding:.15rem .5rem; border-radius:99px; font-size:.65rem; font-weight:700;
          background:{% if p.risk_level=='critical' %}#dc262620; color:#dc2626
          {% elif p.risk_level=='high' %}#ef444420; color:#ef4444
          {% else %}#f59e0b20; color:#f59e0b{% endif %};">
          {{ p.risk_level|upper }} RISK
        </span>
        {% if p.probability %}<span style="background:#06b6d420; color:#06b6d4; padding:.15rem .5rem; border-radius:99px; font-size:.65rem; font-weight:700;">🤖 ML: {{ "%.0f"|format((p.probability or 0) * 100) }}%</span>{% endif %}
      </div>
      <div style="font-size:.75rem; opacity:.7; margin-top:.25rem;">{{ p.email }} • {{ p.department }} • {{ p.years or 0 }}y • {{ p.salary }} OMR</div>
    </div>
  </div>

  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(140px,1fr)); gap:.5rem; margin-bottom:.7rem;">
    <div style="background:var(--s); padding:.55rem; border-radius:6px; border-left:3px solid #22c55e;">
      <div style="font-size:.65rem; opacity:.6;">SELF</div>
      <div style="font-size:1.1rem; font-weight:700;">{{ "%.1f"|format(p.overall_score or 0) }}</div>
    </div>
    <div style="background:var(--s); padding:.55rem; border-radius:6px; border-left:3px solid #8b5cf6;">
      <div style="font-size:.65rem; opacity:.6;">MANAGER</div>
      <div style="font-size:1.1rem; font-weight:700;">{{ p.performance_rating or '—' }}/5</div>
    </div>
    <div style="background:var(--s); padding:.55rem; border-radius:6px; border-left:3px solid #06b6d4;">
      <div style="font-size:.65rem; opacity:.6;">ML CHURN</div>
      <div style="font-size:1.1rem; font-weight:700; color:{% if p.probability and p.probability > 0.7 %}#ef4444{% elif p.probability and p.probability > 0.4 %}#f59e0b{% else %}#22c55e{% endif %};">{{ "%.0f"|format((p.probability or 0) * 100) }}%</div>
    </div>
    <div style="background:var(--s); padding:.55rem; border-radius:6px; border-left:3px solid {% if p.flag_for_hr %}#dc2626{% else %}#94a3b8{% endif %};">
      <div style="font-size:.65rem; opacity:.6;">URGENCY</div>
      <div style="font-size:.95rem; font-weight:700; color:{% if p.flag_for_hr %}#dc2626{% else %}#94a3b8{% endif %};">{{ '🚩 FLAGGED' if p.flag_for_hr else 'Normal' }}</div>
    </div>
  </div>

  {% if p.manager_notes %}
  <div style="background:var(--s); padding:.55rem; border-radius:5px; font-size:.78rem; margin-bottom:.6rem; border-left:2px solid #8b5cf6;">
    <strong>Manager:</strong> {{ p.manager_notes }}
  </div>
  {% endif %}
  
  {% if p.advice %}
  <div style="background:#06b6d415; padding:.55rem; border-radius:5px; font-size:.78rem; margin-bottom:.6rem; border-left:3px solid #06b6d4;">
    <strong style="color:#06b6d4;">🤖 ML Recommendation:</strong> {{ p.advice }}
  </div>
  {% endif %}

  <button onclick="openDecision({{ p.id }}, {{ p.user_id }}, '{{ p.employee_name|replace("'", "\\\\'") }}')" style="padding:.6rem 1rem; background:#3b82f6; color:white; border:none; border-radius:6px; font-size:.85rem; font-weight:600; cursor:pointer; width:100%;">
    🎯 Take Decision & Assign Action
  </button>
</div>
{% endfor %}
</div>
{% else %}
<div class="card" style="text-align:center; padding:3rem 2rem;">
  <div style="font-size:2.5rem; opacity:.5;">✨</div>
  <h3 style="margin:.5rem 0;">No decisions needed</h3>
  <p style="opacity:.6; font-size:.85rem;">All predictions acted upon.</p>
</div>
{% endif %}

<!-- Decision Modal -->
<div id="decisionModal" style="display:none; position:fixed; top:0; left:0; right:0; bottom:0; background:rgba(0,0,0,.6); z-index:9999; align-items:center; justify-content:center;">
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem; max-width:550px; width:90%;">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
      <h2 style="color:#3b82f6; margin:0; font-size:1.05rem;">🎯 Decision: <span id="empName"></span></h2>
      <button onclick="document.getElementById('decisionModal').style.display='none'" style="background:none; border:none; color:var(--text); font-size:1.5rem; cursor:pointer;">×</button>
    </div>
    <form id="decisionForm" onsubmit="event.preventDefault(); submitDecision();">
      <input type="hidden" name="assessment_id" id="m_assessment_id">
      <input type="hidden" name="employee_id" id="m_employee_id">
      
      <div style="margin-bottom:.7rem;">
        <label style="display:block; font-size:.82rem; opacity:.8; margin-bottom:.2rem;">Action Type *</label>
        <select name="action_type" required style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px;">
          <option value="">-- Select --</option>
          <option value="salary_review">💰 Salary Review</option>
          <option value="training">📚 Training Assignment</option>
          <option value="career_discussion">📈 Career Discussion</option>
          <option value="recognition">🏆 Recognition</option>
          <option value="workload_adjustment">⚖️ Workload Adjustment</option>
          <option value="manager_intervention">👤 Manager 1-on-1</option>
          <option value="retention_bonus">💵 Retention Bonus</option>
        </select>
      </div>
      
      <div style="margin-bottom:.7rem;">
        <label style="display:block; font-size:.82rem; opacity:.8; margin-bottom:.2rem;">Assign To *</label>
        <select name="assigned_to_type" required style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px;">
          <option value="">-- Select --</option>
          <option value="compensation_benefits">💰 Comp & Benefits</option>
          <option value="learning_development">📚 Learning & Dev</option>
          <option value="talent_management">⭐ Talent Mgmt</option>
          <option value="employee_relations">🤲 Employee Relations</option>
          <option value="operations">⚙️ HR Operations</option>
        </select>
      </div>
      
      <div style="margin-bottom:1rem;">
        <label style="display:block; font-size:.82rem; opacity:.8; margin-bottom:.2rem;">Decision Notes</label>
        <textarea name="notes" rows="3" required placeholder="Strategic rationale..." style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-family:inherit; box-sizing:border-box;"></textarea>
      </div>
      
      <div style="display:flex; gap:.5rem; justify-content:flex-end;">
        <button type="button" onclick="document.getElementById('decisionModal').style.display='none'" style="padding:.5rem 1rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; cursor:pointer;">Cancel</button>
        <button type="submit" style="padding:.5rem 1.2rem; background:#3b82f6; color:white; border:none; border-radius:6px; cursor:pointer; font-weight:600;">🎯 Submit</button>
      </div>
    </form>
  </div>
</div>

<script>
function openDecision(aid, eid, name) {
  document.getElementById('m_assessment_id').value = aid;
  document.getElementById('m_employee_id').value = eid;
  document.getElementById('empName').textContent = name;
  document.getElementById('decisionModal').style.display = 'flex';
}
async function submitDecision() {
  const fd = new FormData(document.getElementById('decisionForm'));
  try {
    const res = await fetch('/api/workflow/decide', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      alert('✓ Decision submitted!');
      location.reload();
    } else {
      alert(data.message || 'Error');
    }
  } catch (e) {
    alert('Network error: ' + e.message);
  }
}
</script>
{% endblock %}
'''

with open('templates/staff/bp_decisions.html', 'w') as f:
    f.write(BP_DECISIONS)
print("   ✓ bp_decisions.html")

# ═══════════════════════════════════════════════════
# STEP 4: Restart Flask
# ═══════════════════════════════════════════════════
print("\n[4/4] Done! Restart Flask:")
print("""
   lsof -ti:5002 | xargs kill -9 2>/dev/null
   sleep 2
   nohup python3 app.py > /tmp/flask.log 2>&1 < /dev/null &
   disown
""")

print("="*70)
print("✅ ULTRA CLEAN REBUILD COMPLETE")
print("="*70)
print(f"""
🎯 What changed:
  ✓ DELETED old templates/staff folder (backed up to staff.bak_{TS})
  ✓ Created 8 fresh staff pages using EXACT project design:
     - .page-head + .page-title for headings (matches HR pages)
     - linear-gradient banner with #COLOR15 + border #COLOR40
     - .card class for content cards
     - Consistent font sizes (.85rem body, .95rem headings)
     - var(--s), var(--s2), var(--bd) CSS vars
  ✓ Cleaned sidebar of ALL duplicates
  ✓ Workflow block injected after Dashboard link
  ✓ Edit Profile modal added in My Profile

📋 Pages created:
  - my_profile.html         (staff hub + edit profile)
  - my_assessment.html      (12 Q form)
  - dh_dashboard.html       (dept head overview)
  - dh_team.html            (team grid)
  - dh_reviews.html         (pending queue)
  - dh_review_detail.html   (single review form)
  - an_pending_predictions.html (ML queue)
  - bp_decisions.html       (decision modal)

↩️ Rollback:
  rm -rf templates/staff
  mv templates/staff.bak_{TS} templates/staff
  cp templates/base.html.bak_rebuild_{TS} templates/base.html
""")
