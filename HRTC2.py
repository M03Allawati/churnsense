"""
═══════════════════════════════════════════════════
TEMPLATES: Base macros + 34 page templates
═══════════════════════════════════════════════════
Strategy:
  - Create 1 macro file with reusable components (kpi_card, bar_chart, table, etc.)
  - Each page template imports macros → super clean, super short
  - All pages share consistent dark theme
"""
import os

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
os.makedirs('templates/hr_types', exist_ok=True)

print("="*60)
print("Creating reusable macros + 34 page templates")
print("="*60)

# ═══════════════════════════════════════════════════
# STEP 1: Macros file with reusable components
# ═══════════════════════════════════════════════════

MACROS = '''{# Reusable HR Type macros — dark theme components #}

{% macro hr_page_header(icon, title, mission, color='#8b5cf6') %}
<div class="page-head"><h1 class="page-title">{{ icon }} {{ title }}</h1></div>
<div style="background:linear-gradient(135deg, {{ color }}15, transparent); border:1px solid {{ color }}40; border-radius:14px; padding:1.2rem 1.5rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .3rem 0; color:{{ color }}; font-size:1.1rem;">{{ title }}</h3>
  <p style="margin:0; opacity:.85; font-size:.85rem;">{{ mission }}</p>
</div>
{% endmacro %}


{% macro kpi_card(label, value, sub='', color='#8b5cf6', icon='') %}
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1rem 1.2rem;">
  <div style="font-size:.7rem; opacity:.6; letter-spacing:1px; text-transform:uppercase; margin-bottom:.3rem;">{{ icon }} {{ label }}</div>
  <div style="font-size:1.7rem; font-weight:700; color:{{ color }};">{{ value }}</div>
  {% if sub %}<div style="font-size:.75rem; opacity:.65; margin-top:.2rem;">{{ sub }}</div>{% endif %}
</div>
{% endmacro %}


{% macro kpi_grid(kpis) %}
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px, 1fr)); gap:1rem; margin-bottom:1.2rem;">
  {% for k in kpis %}
  {{ kpi_card(k.label, k.value, k.get('sub',''), k.get('color','#8b5cf6'), k.get('icon','')) }}
  {% endfor %}
</div>
{% endmacro %}


{% macro section_card(title, content, color='#8b5cf6') %}
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; margin-bottom:1rem;">
  <h3 style="margin:0 0 .8rem 0; color:{{ color }}; font-size:1rem; padding-bottom:.5rem; border-bottom:1px solid {{ color }}30;">{{ title }}</h3>
  {{ content|safe }}
</div>
{% endmacro %}


{% macro badge(text, level='medium') %}
{% set colors = {
  'critical': ('#ef444420', '#ef4444'),
  'high': ('#fb923c20', '#fb923c'),
  'medium': ('#fcd34d20', '#fcd34d'),
  'low': ('#22c55e20', '#22c55e'),
  'active': ('#22c55e20', '#22c55e'),
  'inactive': ('#94a3b820', '#94a3b8'),
  'pending': ('#fcd34d20', '#fcd34d'),
  'success': ('#22c55e20', '#22c55e'),
  'info': ('#3b82f620', '#3b82f6'),
} %}
{% set bg, fg = colors.get(level, ('#94a3b820', '#94a3b8')) %}
<span style="background:{{ bg }}; color:{{ fg }}; padding:.15rem .55rem; border-radius:99px; font-size:.7rem; font-weight:600;">{{ text }}</span>
{% endmacro %}


{% macro empty_state(icon, title, msg='') %}
<div style="text-align:center; padding:3rem 2rem; opacity:.7;">
  <div style="font-size:3rem; margin-bottom:.5rem; opacity:.5;">{{ icon }}</div>
  <h3 style="margin:0 0 .5rem 0;">{{ title }}</h3>
  {% if msg %}<p style="opacity:.7; font-size:.85rem;">{{ msg }}</p>{% endif %}
</div>
{% endmacro %}


{% macro data_table(headers, rows) %}
<table style="width:100%; border-collapse:collapse; font-size:.85rem;">
  <thead><tr style="border-bottom:2px solid var(--bd);">
    {% for h in headers %}<th style="text-align:left; padding:.7rem; color:#94a3b8; font-weight:600; font-size:.75rem;">{{ h }}</th>{% endfor %}
  </tr></thead>
  <tbody>
    {% for row in rows %}
    <tr style="border-bottom:1px solid var(--bd);">
      {% for cell in row %}<td style="padding:.55rem .7rem;">{{ cell|safe }}</td>{% endfor %}
    </tr>
    {% endfor %}
  </tbody>
</table>
{% endmacro %}
'''

with open('templates/hr_types/_macros.html', 'w') as f: f.write(MACROS)
print("✅ _macros.html created (reusable components)")


# ═══════════════════════════════════════════════════
# Helper to build template with consistent structure
# ═══════════════════════════════════════════════════

def make_template(filename, theme_color, icon, title, mission, body):
    """Build a page using base + macros"""
    return f'''{{% extends "base.html" %}}
{{% from "hr_types/_macros.html" import hr_page_header, kpi_card, kpi_grid, section_card, badge, empty_state %}}
{{% block content %}}
{{{{ hr_page_header('{icon}', '{title}', '{mission}', '{theme_color}') }}}}
{body}
{{% endblock %}}
'''


# ═══════════════════════════════════════════════════
# 1. HR OPERATIONS TEMPLATES (4)
# ═══════════════════════════════════════════════════
COLOR_OPS = '#64748b'

# 1.1 Records
ops_records = make_template('ops_records.html', COLOR_OPS, '📂', 'Employee Records',
    'Maintain accurate employee data and records across the organization.',
    '''
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('Total Records', stats.total, 'In database', '#64748b', '📂') }}
  {{ kpi_card('Active', stats.active, 'Currently working', '#22c55e', '✓') }}
  {{ kpi_card('Inactive', stats.inactive, 'Departed', '#ef4444', '✗') }}
  {{ kpi_card('New Hires (30d)', stats.new_hires_30d, 'Recently joined', '#3b82f6', '🆕') }}
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#64748b;">📋 Employee Database</h3>
  {% if employees %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem; min-width:700px;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Code</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Name</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Department</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Role</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8;">Tenure</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8;">Status</th>
    </tr></thead>
    <tbody>
    {% for e in employees %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .7rem;"><code style="color:#64748b;">{{ e.employee_code or '—' }}</code></td>
      <td style="padding:.55rem .7rem;"><strong>{{ e.full_name }}</strong><br><small style="opacity:.6;">{{ e.email }}</small></td>
      <td style="padding:.55rem .7rem;">{{ e.department or '—' }}</td>
      <td style="padding:.55rem .7rem;">{{ e.role.replace('_',' ').title() if e.role else '—' }}</td>
      <td style="padding:.55rem .7rem; text-align:center;">{{ e.years if e.years else '—' }} yrs</td>
      <td style="padding:.55rem .7rem; text-align:center;">
        {% if e.is_active %}{{ badge('ACTIVE', 'active') }}{% else %}{{ badge('INACTIVE', 'inactive') }}{% endif %}
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('📂', 'No employees yet', 'Records will appear here as employees join.') }}{% endif %}
</div>
''')

# 1.2 Attendance
ops_attendance = make_template('ops_attendance.html', COLOR_OPS, '🕐', 'Attendance Tracker',
    'Monitor daily attendance and login activity across the organization.',
    '''
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card("Today's Logins", stats.today_count, 'Active users today', '#22c55e', '✓') }}
  {{ kpi_card('Week Logins', stats.week_logins, 'Last 7 days', '#3b82f6', '📅') }}
  {{ kpi_card('Never Logged In', stats.never_logged, 'Inactive accounts', '#ef4444', '⚠️') }}
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#64748b;">📊 Today's Activity</h3>
  {% if today_active %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem; min-width:600px;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Employee</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Department</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Last Login</th>
    </tr></thead>
    <tbody>
    {% for u in today_active %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .7rem;"><strong>{{ u.full_name }}</strong><br><small style="opacity:.6;">{{ u.email }}</small></td>
      <td style="padding:.55rem .7rem;">{{ u.department or '—' }}</td>
      <td style="padding:.55rem .7rem;">{{ u.last_login_at.strftime('%H:%M:%S') if u.last_login_at else '—' }}</td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('🕐', 'No activity today', 'Login activity will appear here.') }}{% endif %}
</div>
''')

# 1.3 Leave
ops_leave = make_template('ops_leave.html', COLOR_OPS, '🏖️', 'Leave Management',
    'Process and track employee leave requests.',
    '''
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; margin-bottom:1rem;">
  <h3 style="margin:0 0 .5rem 0; color:#64748b;">⏳ Pending Requests</h3>
  <p style="font-size:.85rem; opacity:.7; margin:0 0 1rem 0;">Leave requests awaiting approval</p>
  <div style="text-align:center; padding:2.5rem 1rem;">
    <div style="font-size:3rem; opacity:.4;">🏖️</div>
    <h4 style="margin:.5rem 0;">No pending leave requests</h4>
    <p style="opacity:.6; font-size:.85rem;">When employees request leave, requests will appear here for approval.</p>
  </div>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px,1fr)); gap:1rem;">
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <div style="font-size:2rem;">🏖️</div>
    <h4 style="margin:.4rem 0;">Annual Leave Policy</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">30 days per year for full-time staff</p>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <div style="font-size:2rem;">🤒</div>
    <h4 style="margin:.4rem 0;">Sick Leave</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">10 days paid, medical certificate required for 3+ days</p>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <div style="font-size:2rem;">👶</div>
    <h4 style="margin:.4rem 0;">Maternity/Paternity</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">As per Omani Labour Law provisions</p>
  </div>
</div>
''')

# 1.4 Documents
ops_documents = make_template('ops_documents.html', COLOR_OPS, '📜', 'Documents & Letters',
    'Generate and manage employee documents, letters, and certificates.',
    '''
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; cursor:pointer;" onclick="alert('Template: Employment Verification Letter')">
    <div style="font-size:2rem;">📄</div>
    <h4 style="margin:.4rem 0;">Employment Letter</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">Verify active employment</p>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; cursor:pointer;" onclick="alert('Template: Salary Certificate')">
    <div style="font-size:2rem;">💰</div>
    <h4 style="margin:.4rem 0;">Salary Certificate</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">For bank/loan applications</p>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; cursor:pointer;" onclick="alert('Template: Experience Certificate')">
    <div style="font-size:2rem;">🎓</div>
    <h4 style="margin:.4rem 0;">Experience Certificate</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">For departing employees</p>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; cursor:pointer;" onclick="alert('Template: NOC Letter')">
    <div style="font-size:2rem;">📝</div>
    <h4 style="margin:.4rem 0;">NOC Letter</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">No objection certificate</p>
  </div>
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .5rem 0; color:#64748b;">🔍 Generate Document for Employee</h3>
  <p style="font-size:.85rem; opacity:.7; margin:0 0 1rem 0;">Recent employees</p>
  {% if recent_users %}
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px,1fr)); gap:.5rem;">
    {% for u in recent_users[:9] %}
    <div style="background:var(--s); padding:.7rem 1rem; border-radius:8px; display:flex; align-items:center; gap:.7rem;">
      <div style="width:36px;height:36px;border-radius:50%;background:#64748b30;color:#64748b;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:.85rem;">{{ u.full_name[0]|upper if u.full_name else '?' }}</div>
      <div style="flex:1; min-width:0;">
        <div style="font-weight:600; font-size:.85rem; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">{{ u.full_name }}</div>
        <div style="font-size:.7rem; opacity:.6;">{{ u.department or 'No dept' }}</div>
      </div>
    </div>
    {% endfor %}
  </div>
  {% endif %}
</div>
''')


# ═══════════════════════════════════════════════════
# 2. RECRUITER TEMPLATES (5)
# ═══════════════════════════════════════════════════
COLOR_REC = '#22c55e'

rec_jobs = make_template('rec_jobs.html', COLOR_REC, '📢', 'Job Postings',
    'Manage open positions and job descriptions.',
    '''
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('Open Positions', 0, 'Currently posted', '#22c55e', '📢') }}
  {{ kpi_card('Total Applicants', 0, 'Across all jobs', '#3b82f6', '👥') }}
  {{ kpi_card('Filled This Month', 0, 'Hires completed', '#8b5cf6', '✓') }}
  {{ kpi_card('Avg Time to Hire', '—', 'Days', '#f59e0b', '⏱️') }}
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; margin-bottom:1rem;">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
    <h3 style="margin:0; color:#22c55e;">📋 Available Departments to Post Jobs</h3>
    <button style="background:#22c55e; color:white; border:none; padding:.5rem 1rem; border-radius:6px; cursor:pointer; font-weight:600;" onclick="alert('Job posting form would open here')">+ New Job</button>
  </div>
  {% if departments %}
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px,1fr)); gap:.7rem;">
    {% for d in departments %}
    <div style="background:var(--s); padding:.8rem 1rem; border-radius:8px; border-left:3px solid #22c55e;">
      <div style="font-weight:600;">{{ d.name }}</div>
      <div style="font-size:.7rem; opacity:.6;">{{ d.code }} • {{ d.category|upper if d.category else 'GENERAL' }}</div>
    </div>
    {% endfor %}
  </div>
  {% else %}{{ empty_state('🏛️', 'No departments configured', 'Add departments first.') }}{% endif %}
</div>
''')

rec_candidates = make_template('rec_candidates.html', COLOR_REC, '👥', 'Candidate Pipeline',
    'Track applicants through hiring stages.',
    '''
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('Total Candidates', candidates|length, 'In pipeline', '#22c55e', '👥') }}
  {{ kpi_card('Pending Review', candidates|length, 'Awaiting action', '#f59e0b', '⏳') }}
  {{ kpi_card('Interviewed', 0, 'This week', '#3b82f6', '💬') }}
  {{ kpi_card('Offered', 0, 'Pending acceptance', '#8b5cf6', '✉️') }}
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#22c55e;">🎯 Pending Candidates</h3>
  {% if candidates %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem; min-width:600px;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Candidate</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Role</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Department</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Applied</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8;">Status</th>
    </tr></thead>
    <tbody>
    {% for c in candidates %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .7rem;"><strong>{{ c.full_name }}</strong><br><small style="opacity:.6;">{{ c.email }}</small></td>
      <td style="padding:.55rem .7rem;">{{ c.role.replace('_',' ').title() if c.role else '—' }}</td>
      <td style="padding:.55rem .7rem;">{{ c.department or '—' }}</td>
      <td style="padding:.55rem .7rem;">{{ c.created_at.strftime('%Y-%m-%d') if c.created_at else '—' }}</td>
      <td style="padding:.55rem .7rem; text-align:center;">{{ badge(c.status|upper if c.status else 'PENDING', 'pending') }}</td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('👥', 'No pending candidates', 'Applicants will appear here.') }}{% endif %}
</div>
''')

rec_interviews = make_template('rec_interviews.html', COLOR_REC, '📅', 'Interview Schedule',
    'Coordinate interviews and track feedback.',
    '''
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; margin-bottom:1rem;">
  <h3 style="margin:0 0 .5rem 0; color:#22c55e;">📅 This Week's Interviews</h3>
  <p style="font-size:.85rem; opacity:.7; margin:0 0 1rem 0;">Upcoming scheduled interviews</p>
  <div style="text-align:center; padding:2.5rem 1rem;">
    <div style="font-size:3rem; opacity:.4;">📅</div>
    <h4 style="margin:.5rem 0;">No interviews scheduled</h4>
    <p style="opacity:.6; font-size:.85rem;">Schedule interviews from the Candidate Pipeline.</p>
  </div>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px,1fr)); gap:1rem;">
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <div style="font-size:2rem;">💼</div>
    <h4 style="margin:.4rem 0;">Technical Interview</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">Skills assessment & technical questions</p>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <div style="font-size:2rem;">🗣️</div>
    <h4 style="margin:.4rem 0;">HR Interview</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">Cultural fit & behavioral questions</p>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <div style="font-size:2rem;">👔</div>
    <h4 style="margin:.4rem 0;">Management Interview</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">Final round with leadership</p>
  </div>
</div>
''')

rec_onboarding = make_template('rec_onboarding.html', COLOR_REC, '🎓', 'Onboarding Tracker',
    'New hire orientation, paperwork, and setup checklist.',
    '''
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('Recent Hires (90d)', new_hires|length, 'In onboarding', '#22c55e', '🎓') }}
  {{ kpi_card('Completed', 0, 'Fully onboarded', '#3b82f6', '✓') }}
  {{ kpi_card('In Progress', new_hires|length, 'Active onboarding', '#f59e0b', '⏳') }}
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#22c55e;">👋 New Hires in Onboarding</h3>
  {% if new_hires %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem; min-width:600px;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Employee</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Department</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Hire Date</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8;">Onboarding Progress</th>
    </tr></thead>
    <tbody>
    {% for h in new_hires %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .7rem;"><strong>{{ h.full_name }}</strong><br><small style="opacity:.6;">{{ h.email }}</small></td>
      <td style="padding:.55rem .7rem;">{{ h.department or '—' }}</td>
      <td style="padding:.55rem .7rem;">{{ h.hire_date.strftime('%Y-%m-%d') if h.hire_date else '—' }}</td>
      <td style="padding:.55rem .7rem; text-align:center;">
        <div style="background:#33415560; border-radius:99px; height:8px; overflow:hidden; width:120px; margin:0 auto;">
          <div style="background:#22c55e; height:100%; width:65%;"></div>
        </div>
        <small style="opacity:.6;">65%</small>
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('🎓', 'No new hires', 'Recent hires will appear here.') }}{% endif %}
</div>
''')

rec_new_hires = make_template('rec_new_hires.html', COLOR_REC, '🌟', 'Recent Hires',
    'Recently joined employees and hiring metrics.',
    '''
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('All-Time Hires', stats.total, 'Total recruited', '#22c55e', '🌟') }}
  {{ kpi_card('This Month', stats.this_month, 'New joiners', '#3b82f6', '📅') }}
  {{ kpi_card('This Year', stats.this_year, 'YTD hires', '#8b5cf6', '📈') }}
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#22c55e;">📋 Recent Hires</h3>
  {% if recent %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem; min-width:600px;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Name</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Department</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Role</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Hire Date</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Employee Code</th>
    </tr></thead>
    <tbody>
    {% for r in recent %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .7rem;"><strong>{{ r.full_name }}</strong><br><small style="opacity:.6;">{{ r.email }}</small></td>
      <td style="padding:.55rem .7rem;">{{ r.department or '—' }}</td>
      <td style="padding:.55rem .7rem;">{{ r.role.replace('_',' ').title() if r.role else '—' }}</td>
      <td style="padding:.55rem .7rem;">{{ r.hire_date.strftime('%Y-%m-%d') if r.hire_date else (r.created_at.strftime('%Y-%m-%d') if r.created_at else '—') }}</td>
      <td style="padding:.55rem .7rem;"><code style="color:#22c55e;">{{ r.employee_code or '—' }}</code></td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('🌟', 'No recent hires', '') }}{% endif %}
</div>
''')


# Save Operations + Recruiter templates
ops_templates = {
    'ops_records.html': ops_records,
    'ops_attendance.html': ops_attendance,
    'ops_leave.html': ops_leave,
    'ops_documents.html': ops_documents,
    'rec_jobs.html': rec_jobs,
    'rec_candidates.html': rec_candidates,
    'rec_interviews.html': rec_interviews,
    'rec_onboarding.html': rec_onboarding,
    'rec_new_hires.html': rec_new_hires,
}

for name, content in ops_templates.items():
    with open(f'templates/hr_types/{name}', 'w') as f: f.write(content)
    print(f"   ✅ {name}")

print(f"\n✅ Operations (4) + Recruiter (5) templates created")
print("\n👉 Now run 03_BUILD_REMAINING.py for the remaining 25 templates")
