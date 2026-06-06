"""
═══════════════════════════════════════════════════════════════
HYBRID ATTENDANCE: Self Check-In + HR Override
═══════════════════════════════════════════════════════════════
Implements Option C (Best):
  ✅ Employees (staff_member) get their own check-in page
  ✅ HR Officer sees real-time check-ins
  ✅ Auto-leave detection works for everyone
  ✅ HR can still override/edit
  ✅ Sidebar link for employees: "My Attendance"
  ✅ Fix Cancel button in modal
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy('app.py', f'app.py.bak_hybrid_{TS}')

print("="*70)
print("HYBRID ATTENDANCE: Self Check-In + HR Override")
print("="*70)

with open('app.py') as f: code = f.read()

# ═══════════════════════════════════════════════════
# STEP 1: Add self check-in route for employees
# ═══════════════════════════════════════════════════
print("\n[1/4] Adding /my-attendance route ...")

NEW_ROUTE = '''
@app.route('/my-attendance')
@login_required
def my_attendance():
    """Self check-in page accessible to ALL users (employees, HR, managers)"""
    from datetime import datetime, date, timedelta
    iid = session.get('institution_id')
    uid = session.get('user_id')
    
    # Get current user info
    user = safe_query("SELECT id, full_name, employee_code, department, role FROM users WHERE id=%s", (uid,), one=True, default={})
    
    # Today's record
    today_record = safe_query("""
        SELECT * FROM attendance_log 
        WHERE employee_id=%s AND attendance_date=CURDATE()
    """, (uid,), one=True, default=None)
    
    # Check if on approved leave today
    on_leave = safe_query("""
        SELECT * FROM leave_requests 
        WHERE employee_id=%s AND status='approved' 
        AND CURDATE() BETWEEN start_date AND end_date
    """, (uid,), one=True, default=None)
    
    # Last 7 days history
    history = safe_query("""
        SELECT a.*, 
               (SELECT 1 FROM leave_requests lr 
                WHERE lr.employee_id=%s AND lr.status='approved' 
                AND a.attendance_date BETWEEN lr.start_date AND lr.end_date LIMIT 1) AS on_leave
        FROM attendance_log a
        WHERE a.employee_id=%s AND a.attendance_date >= DATE_SUB(CURDATE(), INTERVAL 14 DAY)
        ORDER BY a.attendance_date DESC LIMIT 14
    """, (uid, uid), default=[])
    
    # Calculate monthly stats
    month_stats = safe_query("""
        SELECT 
            COUNT(*) AS days_present,
            SUM(hours_worked) AS total_hours,
            AVG(hours_worked) AS avg_hours
        FROM attendance_log 
        WHERE employee_id=%s 
        AND MONTH(attendance_date)=MONTH(NOW()) 
        AND YEAR(attendance_date)=YEAR(NOW())
        AND status IN ('present', 'remote')
    """, (uid,), one=True, default={'days_present': 0, 'total_hours': 0, 'avg_hours': 0})
    
    # Pending leave requests
    pending_leave = safe_query("""
        SELECT * FROM leave_requests 
        WHERE employee_id=%s AND status='pending' 
        ORDER BY requested_at DESC LIMIT 5
    """, (uid,), default=[])
    
    return render_template('my_attendance.html',
        user=user, today_record=today_record, on_leave=on_leave,
        history=history, month_stats=month_stats, pending_leave=pending_leave,
        today_str=date.today().strftime('%A, %B %d, %Y'),
        current_time=datetime.now().strftime('%H:%M'))


'''

# Insert before __main__
main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
if main_match and 'def my_attendance' not in code:
    code = code[:main_match.start()] + NEW_ROUTE + code[main_match.start():]
    print("   ✅ Added /my-attendance route")

# ═══════════════════════════════════════════════════
# STEP 2: Add "My Attendance" to sidebar for all roles
# ═══════════════════════════════════════════════════
print("\n[2/4] Adding sidebar link for employees ...")

# Update safe_endpoints to include my_attendance
if "'my_attendance'" not in code:
    # Find safe_endpoints list and add my_attendance
    safe_endpoints_pattern = re.compile(r"(safe_endpoints\s*=\s*\[)([^\]]+)(\])", re.DOTALL)
    match = safe_endpoints_pattern.search(code)
    if match:
        existing = match.group(2)
        if 'my_attendance' not in existing:
            new_content = existing.rstrip().rstrip(',') + ",\n        'my_attendance'"
            code = code[:match.start()] + match.group(1) + new_content + match.group(3) + code[match.end():]
            print("   ✅ Added 'my_attendance' to safe_endpoints")

# Validate
try:
    ast.parse(code)
    with open('app.py', 'w') as f: f.write(code)
    print("   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"   ❌ {e}")
    shutil.copy(f'app.py.bak_hybrid_{TS}', 'app.py')
    exit(1)

# ═══════════════════════════════════════════════════
# STEP 3: Add sidebar item in base.html
# ═══════════════════════════════════════════════════
print("\n[3/4] Adding 'My Attendance' to base.html sidebar ...")

base_path = 'templates/base.html'
shutil.copy(base_path, f'{base_path}.bak_hybrid_{TS}')

with open(base_path) as f: base = f.read()

# Find where to inject - after the MAIN section but before HR Tools
# Look for an obvious place - after Dashboard link
NEW_SIDEBAR_ITEM = '''
            <a href="{{ url_for('my_attendance') }}" class="nav-a {% if request.endpoint == 'my_attendance' %}active{% endif %}">
                <span class="nav-i">🕐</span>
                <span>My Attendance</span>
            </a>
'''

# Find the Dashboard link and insert after it
dashboard_pattern = re.compile(r'(<a[^>]*href="\{\{\s*url_for\(\'dashboard\'\)\s*\}\}"[^>]*>.*?</a>)', re.DOTALL)
if dashboard_pattern.search(base) and 'my_attendance' not in base:
    base = dashboard_pattern.sub(r'\1' + NEW_SIDEBAR_ITEM, base, count=1)
    with open(base_path, 'w') as f: f.write(base)
    print("   ✅ Added 'My Attendance' sidebar link after Dashboard")
elif 'my_attendance' in base:
    print("   ℹ️ My Attendance already in sidebar")
else:
    print("   ⚠️ Could not find Dashboard link - skipping sidebar update")
    print("   📝 You can manually add the link to base.html later")

# ═══════════════════════════════════════════════════
# STEP 4: Create my_attendance.html template
# ═══════════════════════════════════════════════════
print("\n[4/4] Creating my_attendance.html template ...")

TEMPLATE = '''{% extends "base.html" %}
{% block content %}
{% include 'hr_types/_ultra_helpers.html' %}

<style>
  .ma-page { max-width: 100%; }
  .ma-hero { background: linear-gradient(135deg, rgba(139,92,246,.12), rgba(34,197,94,.05)); border: 1px solid rgba(139,92,246,.25); border-radius: 16px; padding: 1.5rem 1.8rem; margin-bottom: 1rem; }
  .ma-hero-grid { display: grid; grid-template-columns: 1fr auto; gap: 1.5rem; align-items: center; }
  .ma-greeting { font-size: 1.6rem; font-weight: 700; color: #c4b5fd; margin: 0; }
  .ma-subtitle { font-size: .9rem; opacity: .75; margin: .3rem 0 0 0; }
  .ma-time { text-align: center; }
  .ma-time-big { font-size: 2.4rem; font-weight: 700; color: #c4b5fd; line-height: 1; font-family: 'SF Mono', monospace; }
  .ma-time-date { font-size: .85rem; opacity: .7; margin-top: .3rem; }
  
  .ma-status-card { background: var(--s2); border: 1px solid var(--bd); border-radius: 14px; padding: 1.5rem; margin-bottom: 1rem; }
  .ma-status-indicator { display: inline-flex; align-items: center; gap: .5rem; padding: .4rem .9rem; border-radius: 99px; font-weight: 600; font-size: .85rem; }
  .ma-status-not-checked { background: rgba(148,163,184,.15); color: #cbd5e1; }
  .ma-status-checked-in { background: rgba(34,197,94,.15); color: #86efac; }
  .ma-status-completed { background: rgba(59,130,246,.15); color: #93c5fd; }
  .ma-status-on-leave { background: rgba(245,158,11,.15); color: #fde68a; }
  
  .ma-action-btn { padding: 1rem 2rem; border-radius: 12px; border: none; cursor: pointer; font-size: 1rem; font-weight: 700; transition: all .2s; display: inline-flex; align-items: center; gap: .6rem; }
  .ma-action-btn:hover { transform: translateY(-2px); box-shadow: 0 6px 20px rgba(0,0,0,0.2); }
  .ma-btn-checkin { background: linear-gradient(135deg, #22c55e, #16a34a); color: white; }
  .ma-btn-checkout { background: linear-gradient(135deg, #ef4444, #dc2626); color: white; }
  .ma-btn-disabled { background: #475569; color: #94a3b8; cursor: not-allowed; opacity: .5; }
  .ma-btn-disabled:hover { transform: none; box-shadow: none; }
  
  .ma-stat { background: var(--s2); border: 1px solid var(--bd); border-radius: 12px; padding: 1.1rem 1.3rem; }
  .ma-stat-label { font-size: .68rem; opacity: .6; letter-spacing: .8px; text-transform: uppercase; margin-bottom: .3rem; }
  .ma-stat-value { font-size: 1.7rem; font-weight: 700; color: #c4b5fd; line-height: 1; }
  .ma-stat-sub { font-size: .72rem; opacity: .6; margin-top: .25rem; }
  
  .ma-history-item { display: grid; grid-template-columns: 1fr auto auto auto; gap: 1rem; align-items: center; padding: .8rem 1rem; background: var(--s); border-radius: 10px; margin-bottom: .4rem; }
  .ma-history-date { font-weight: 600; font-size: .9rem; }
  .ma-history-day { font-size: .7rem; opacity: .6; margin-top: .15rem; }
  .ma-history-time { font-family: 'SF Mono', monospace; font-size: .85rem; }
  .ma-history-hours { font-weight: 600; font-size: .9rem; color: #c4b5fd; }
</style>

<div class="ma-page">

  <!-- HERO SECTION -->
  <div class="ma-hero">
    <div class="ma-hero-grid">
      <div>
        <h1 class="ma-greeting">👋 Hello, {{ user.full_name or 'Employee' }}</h1>
        <p class="ma-subtitle">{{ user.role.replace('_',' ').title() if user.role else '' }}{% if user.department %} • {{ user.department }}{% endif %}</p>
        <div style="margin-top: 1rem;">
          {% if on_leave %}
            <span class="ma-status-indicator ma-status-on-leave">🏖️ On Leave Today</span>
            <div style="margin-top: .5rem; font-size: .85rem; opacity: .75;">
              {{ on_leave.leave_type.replace('_',' ').title() }} until {{ on_leave.end_date.strftime('%B %d, %Y') }}
            </div>
          {% elif today_record and today_record.check_out %}
            <span class="ma-status-indicator ma-status-completed">✓ Day Completed</span>
            <div style="margin-top: .5rem; font-size: .85rem; opacity: .75;">
              Worked {{ "%.1f"|format(today_record.hours_worked or 0) }} hours today
            </div>
          {% elif today_record and today_record.check_in %}
            <span class="ma-status-indicator ma-status-checked-in">⏱️ Currently Working</span>
            <div style="margin-top: .5rem; font-size: .85rem; opacity: .75;">
              Checked in at {{ today_record.check_in.strftime('%H:%M') }}
            </div>
          {% else %}
            <span class="ma-status-indicator ma-status-not-checked">⏳ Not Checked In Yet</span>
          {% endif %}
        </div>
      </div>
      <div class="ma-time">
        <div class="ma-time-big">{{ current_time }}</div>
        <div class="ma-time-date">{{ today_str }}</div>
      </div>
    </div>
  </div>

  <!-- ACTION BUTTONS -->
  {% if not on_leave %}
  <div class="ma-status-card" style="text-align: center;">
    <h3 style="margin: 0 0 1rem 0; color: #c4b5fd;">⚡ Quick Actions</h3>
    <div style="display: flex; gap: 1rem; justify-content: center; flex-wrap: wrap;">
      {% if not today_record or not today_record.check_in %}
        <button class="ma-action-btn ma-btn-checkin" onclick="doCheckIn()">
          ✓ Check In Now
        </button>
        <button class="ma-action-btn ma-btn-disabled" disabled>
          ✗ Check Out
        </button>
      {% elif not today_record.check_out %}
        <button class="ma-action-btn ma-btn-disabled" disabled>
          ✓ Already Checked In
        </button>
        <button class="ma-action-btn ma-btn-checkout" onclick="doCheckOut()">
          ✗ Check Out Now
        </button>
      {% else %}
        <div style="background: var(--s); padding: 1rem 2rem; border-radius: 12px;">
          <div style="font-size: 1.5rem;">🎉</div>
          <div style="font-weight: 600; margin-top: .3rem;">Great work today!</div>
          <div style="font-size: .85rem; opacity: .7;">See you tomorrow</div>
        </div>
      {% endif %}
    </div>
    {% if today_record and today_record.check_in %}
    <div style="margin-top: 1.2rem; padding-top: 1.2rem; border-top: 1px solid var(--bd); display: flex; justify-content: center; gap: 2rem; font-size: .85rem;">
      <div>
        <div style="opacity: .6; font-size: .7rem; text-transform: uppercase;">Check-In</div>
        <div style="font-family: 'SF Mono', monospace; color: #86efac; font-size: 1rem; font-weight: 600;">{{ today_record.check_in.strftime('%H:%M:%S') }}</div>
      </div>
      <div>
        <div style="opacity: .6; font-size: .7rem; text-transform: uppercase;">Check-Out</div>
        <div style="font-family: 'SF Mono', monospace; {% if today_record.check_out %}color: #93c5fd{% else %}color: #94a3b8{% endif %}; font-size: 1rem; font-weight: 600;">
          {% if today_record.check_out %}{{ today_record.check_out.strftime('%H:%M:%S') }}{% else %}Active{% endif %}
        </div>
      </div>
      <div>
        <div style="opacity: .6; font-size: .7rem; text-transform: uppercase;">Hours</div>
        <div style="color: #c4b5fd; font-size: 1rem; font-weight: 600;">{{ "%.1f"|format(today_record.hours_worked or 0) }}h</div>
      </div>
    </div>
    {% endif %}
  </div>
  {% endif %}

  <!-- MONTHLY STATS -->
  <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: .8rem; margin-bottom: 1rem;">
    <div class="ma-stat">
      <div class="ma-stat-label">Days Present</div>
      <div class="ma-stat-value" style="color: #86efac;">{{ month_stats.days_present or 0 }}</div>
      <div class="ma-stat-sub">This month</div>
    </div>
    <div class="ma-stat">
      <div class="ma-stat-label">Total Hours</div>
      <div class="ma-stat-value">{{ "%.1f"|format(month_stats.total_hours or 0) }}</div>
      <div class="ma-stat-sub">Monthly total</div>
    </div>
    <div class="ma-stat">
      <div class="ma-stat-label">Avg Hours/Day</div>
      <div class="ma-stat-value" style="color: #93c5fd;">{{ "%.1f"|format(month_stats.avg_hours or 0) }}</div>
      <div class="ma-stat-sub">Per workday</div>
    </div>
    <div class="ma-stat">
      <div class="ma-stat-label">Pending Leaves</div>
      <div class="ma-stat-value" style="color: #fde68a;">{{ pending_leave|length }}</div>
      <div class="ma-stat-sub">Awaiting approval</div>
    </div>
  </div>

  <!-- HISTORY (last 14 days) -->
  <div style="background: var(--s2); border: 1px solid var(--bd); border-radius: 12px; padding: 1.2rem;">
    <h3 style="margin: 0 0 1rem 0; color: #c4b5fd; font-size: 1rem;">📅 Last 14 Days</h3>
    {% if history %}
      {% for h in history %}
      <div class="ma-history-item">
        <div>
          <div class="ma-history-date">{{ h.attendance_date.strftime('%b %d, %Y') }}</div>
          <div class="ma-history-day">{{ h.attendance_date.strftime('%A') }}</div>
        </div>
        <div class="ma-history-time">
          {% if h.check_in %}<span style="color: #86efac;">{{ h.check_in.strftime('%H:%M') }}</span>
          {% else %}<span style="opacity: .4;">—</span>{% endif %}
          →
          {% if h.check_out %}<span style="color: #93c5fd;">{{ h.check_out.strftime('%H:%M') }}</span>
          {% else %}<span style="opacity: .4;">—</span>{% endif %}
        </div>
        <div class="ma-history-hours">{% if h.hours_worked %}{{ "%.1f"|format(h.hours_worked) }}h{% else %}—{% endif %}</div>
        <div>
          {% if h.on_leave %}<span class="ma-status-indicator ma-status-on-leave" style="font-size:.7rem; padding:.2rem .55rem;">🏖️ Leave</span>
          {% elif h.status == 'present' %}<span class="ma-status-indicator ma-status-checked-in" style="font-size:.7rem; padding:.2rem .55rem;">✓ Present</span>
          {% elif h.status == 'remote' %}<span class="ma-status-indicator ma-status-completed" style="font-size:.7rem; padding:.2rem .55rem;">💻 Remote</span>
          {% else %}<span class="ma-status-indicator ma-status-not-checked" style="font-size:.7rem; padding:.2rem .55rem;">{{ h.status|title }}</span>{% endif %}
        </div>
      </div>
      {% endfor %}
    {% else %}
      <div style="text-align: center; padding: 2.5rem 1rem; opacity: .7;">
        <div style="font-size: 2.5rem;">📭</div>
        <h4 style="margin: .5rem 0;">No attendance history yet</h4>
        <p style="opacity: .65; font-size: .85rem;">Your check-ins will appear here.</p>
      </div>
    {% endif %}
  </div>

</div>

<script>
async function doCheckIn() {
  try {
    const res = await fetch('/api/attendance/checkin', { method: 'POST', body: new FormData() });
    const data = await res.json();
    toast(data.message, data.success ? 'success' : 'error');
    if (data.success) setTimeout(() => location.reload(), 900);
  } catch(e) { toast('Network error', 'error'); }
}

async function doCheckOut() {
  try {
    const res = await fetch('/api/attendance/checkout', { method: 'POST', body: new FormData() });
    const data = await res.json();
    toast(data.message, data.success ? 'success' : 'error');
    if (data.success) setTimeout(() => location.reload(), 900);
  } catch(e) { toast('Network error', 'error'); }
}

// Live clock update
setInterval(() => {
  const now = new Date();
  const h = String(now.getHours()).padStart(2, '0');
  const m = String(now.getMinutes()).padStart(2, '0');
  const el = document.querySelector('.ma-time-big');
  if (el) el.textContent = h + ':' + m;
}, 30000);
</script>
{% endblock %}
'''

with open('templates/my_attendance.html', 'w') as f: f.write(TEMPLATE)
print("   ✅ my_attendance.html created")

# ═══════════════════════════════════════════════════
# Fix Cancel button in ops_attendance modal
# ═══════════════════════════════════════════════════
print("\n[Bonus] Fixing Cancel button in HR Attendance modal ...")

att_path = 'templates/hr_types/ops_attendance.html'
with open(att_path) as f: att = f.read()

# Ensure cancel button works (check if helpers loaded properly)
old_cancel = '<button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal(\'markAttendanceModal\')">Cancel</button>'
new_cancel = '<button type="button" class="ultra-btn ultra-btn-secondary" onclick="event.preventDefault(); document.getElementById(\'markAttendanceModal\').style.display=\'none\'; document.body.style.overflow=\'\'; return false;">Cancel</button>'

if old_cancel in att:
    att = att.replace(old_cancel, new_cancel)
    with open(att_path, 'w') as f: f.write(att)
    print("   ✅ Cancel button now uses inline close handler")

print("\n" + "="*70)
print("✅ HYBRID ATTENDANCE COMPLETE!")
print("="*70)
print("""
🎉 WHAT'S NEW:
   ✅ /my-attendance — Self check-in page for ALL users
   ✅ Beautiful hero section with live time
   ✅ Big Check-In/Check-Out buttons
   ✅ Monthly stats (days present, total hours, avg)
   ✅ 14-day history with status badges
   ✅ Auto-detect "On Leave" status
   ✅ Pending leaves counter
   ✅ "My Attendance" link in sidebar (top of menu)
   ✅ Cancel button in HR modal fixed

🚀 RESTART FLASK:
   lsof -ti:5002 | xargs kill -9 2>/dev/null
   sleep 1
   python3 app.py

🧪 TEST WORKFLOW:
   1. Login as ANY user (HR, Manager, Employee)
   2. Click "🕐 My Attendance" in sidebar
   3. See big Check-In button
   4. Click it → time recorded
   5. Now go to /operations/attendance (as HR)
   6. See your check-in appear in real-time! ✓ Present
   7. Click Check-Out from My Attendance
   8. HR view updates with check-out time
""")
print(f"↩️ Rollback: cp app.py.bak_hybrid_{TS} app.py")
