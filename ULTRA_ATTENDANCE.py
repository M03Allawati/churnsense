"""
═══════════════════════════════════════════════════════════════
ULTRA: Attendance Tracker — Full Logical Implementation
═══════════════════════════════════════════════════════════════
Features:
  ✅ Date filter (any past/today date)
  ✅ Shows ALL employees (not just those with check-in)
  ✅ Auto-marks 'On Leave' from approved leave_requests
  ✅ Status: Present / Absent / On Leave / Remote
  ✅ HR Officer can mark attendance for any employee
  ✅ Department filter
  ✅ Quick navigation (yesterday / today / tomorrow)
  ✅ Bulk mark all present (for testing)
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy('app.py', f'app.py.bak_attu_{TS}')

print("="*70)
print("ULTRA Attendance — Full Implementation")
print("="*70)

with open('app.py') as f: code = f.read()

# ═══════════════════════════════════════════════════
# STEP 1: Replace ops_attendance route with comprehensive version
# ═══════════════════════════════════════════════════
print("\n[1/3] Updating ops_attendance route ...")

old_route_marker = "def ops_attendance():"
old_start = code.find(old_route_marker)
if old_start == -1:
    print("❌ Cannot find ops_attendance")
    exit(1)
# Find end (next @app.route or next def)
search_from = old_start + len(old_route_marker)
next_route = code.find('@app.route', search_from)
next_def = code.find('def ops_leave', search_from)
old_end = min(x for x in [next_route, next_def] if x > 0)
# Go back to find decorator start
decorator_search = code.rfind('@app.route', 0, old_start)
old_block = code[decorator_search:old_end]

NEW_ROUTE = '''@app.route('/operations/attendance')
@login_required
@_require_hr_type('operations', 'generalist')
def ops_attendance():
    from datetime import datetime, date, timedelta
    iid = session.get('institution_id')
    
    # Date filter (default: today)
    date_str = request.args.get('date', date.today().isoformat())
    dept_filter = request.args.get('dept', '').strip()
    try:
        view_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except:
        view_date = date.today()
    
    # Build employee list with their attendance status for that date
    sql_emps = """
        SELECT u.id, u.full_name, u.email, u.employee_code, u.department, u.role,
               a.check_in, a.check_out, a.status AS att_status, a.hours_worked,
               (SELECT 1 FROM leave_requests lr 
                WHERE lr.employee_id=u.id AND lr.status='approved' 
                AND %s BETWEEN lr.start_date AND lr.end_date LIMIT 1) AS on_leave
        FROM users u
        LEFT JOIN attendance_log a ON a.employee_id=u.id AND a.attendance_date=%s
        WHERE u.institution_id=%s AND u.is_active=1
    """
    params = [view_date, view_date, iid]
    if dept_filter:
        sql_emps += " AND u.department=%s"
        params.append(dept_filter)
    sql_emps += " ORDER BY u.full_name LIMIT 200"
    
    employees = safe_query(sql_emps, tuple(params), default=[])
    
    # Build derived status for each
    for e in employees:
        if e.get('att_status') == 'present':
            e['derived_status'] = 'present'
        elif e.get('att_status') == 'remote':
            e['derived_status'] = 'remote'
        elif e.get('on_leave'):
            e['derived_status'] = 'leave'
        elif view_date == date.today():
            e['derived_status'] = 'absent_today'
        else:
            e['derived_status'] = 'absent'
    
    # Stats for this date
    total_emps = len(employees)
    stats = {
        'date_str': view_date.isoformat(),
        'date_display': view_date.strftime('%A, %B %d, %Y'),
        'is_today': view_date == date.today(),
        'total': total_emps,
        'present': sum(1 for e in employees if e['derived_status'] in ['present', 'remote']),
        'on_leave': sum(1 for e in employees if e['derived_status'] == 'leave'),
        'absent': sum(1 for e in employees if e['derived_status'] in ['absent', 'absent_today']),
    }
    stats['attendance_rate'] = round((stats['present'] / total_emps * 100), 1) if total_emps else 0
    
    # Quick date navigation
    stats['prev_date'] = (view_date - timedelta(days=1)).isoformat()
    stats['next_date'] = (view_date + timedelta(days=1)).isoformat()
    stats['today_str'] = date.today().isoformat()
    
    # Department breakdown for this date
    dept_breakdown = {}
    for e in employees:
        dept = e.get('department') or 'Unassigned'
        if dept not in dept_breakdown:
            dept_breakdown[dept] = {'total': 0, 'present': 0, 'leave': 0, 'absent': 0}
        dept_breakdown[dept]['total'] += 1
        if e['derived_status'] in ['present', 'remote']:
            dept_breakdown[dept]['present'] += 1
        elif e['derived_status'] == 'leave':
            dept_breakdown[dept]['leave'] += 1
        else:
            dept_breakdown[dept]['absent'] += 1
    
    # Sort by total desc
    dept_summary = sorted(
        [{'name': k, **v} for k, v in dept_breakdown.items()],
        key=lambda x: -x['total']
    )[:10]
    
    # Department list for filter
    departments = safe_query("SELECT DISTINCT department FROM users WHERE institution_id=%s AND department IS NOT NULL", (iid,), default=[])
    
    return render_template('hr_types/ops_attendance.html', 
        employees=employees, stats=stats, dept_summary=dept_summary,
        departments=departments, dept_filter=dept_filter, view_date=view_date)


'''

# Replace
if old_block:
    code = code.replace(old_block, NEW_ROUTE)
    print(f"   ✅ Replaced ops_attendance route ({len(old_block)} chars → {len(NEW_ROUTE)} chars)")

# ═══════════════════════════════════════════════════
# STEP 2: Add API endpoint to manually mark attendance
# ═══════════════════════════════════════════════════
print("\n[2/3] Adding API to mark attendance for any employee ...")

NEW_API = '''
@app.route('/api/attendance/mark', methods=['POST'])
@login_required
def api_attendance_mark():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        emp_id = int(request.form.get('employee_id'))
        att_date = request.form.get('date')
        att_status = request.form.get('status', 'present')
        check_in = request.form.get('check_in') or None
        check_out = request.form.get('check_out') or None
        notes = request.form.get('notes', '')
        
        # Build datetime strings if times provided
        ci_dt = f"{att_date} {check_in}:00" if check_in else None
        co_dt = f"{att_date} {check_out}:00" if check_out else None
        
        # Calculate hours
        hours = 0
        if ci_dt and co_dt:
            try:
                from datetime import datetime as dt
                ci = dt.strptime(ci_dt, '%Y-%m-%d %H:%M:%S')
                co = dt.strptime(co_dt, '%Y-%m-%d %H:%M:%S')
                hours = (co - ci).total_seconds() / 3600
            except: pass
        
        execute("""
            INSERT INTO attendance_log (institution_id, employee_id, attendance_date, check_in, check_out, status, hours_worked, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE 
                check_in=VALUES(check_in), check_out=VALUES(check_out),
                status=VALUES(status), hours_worked=VALUES(hours_worked), notes=VALUES(notes)
        """, (iid, emp_id, att_date, ci_dt, co_dt, att_status, hours, notes))
        
        return jsonify({'success': True, 'message': 'Attendance recorded'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/attendance/bulk-mark-present', methods=['POST'])
@login_required
def api_attendance_bulk_mark():
    """Mark all active employees as present for given date (testing/quick action)"""
    iid = session.get('institution_id')
    try:
        att_date = request.form.get('date')
        if not att_date:
            from datetime import date
            att_date = date.today().isoformat()
        execute("""
            INSERT IGNORE INTO attendance_log (institution_id, employee_id, attendance_date, check_in, check_out, status, hours_worked)
            SELECT %s, id, %s, CONCAT(%s, ' 08:30:00'), CONCAT(%s, ' 17:00:00'), 'present', 8.5
            FROM users WHERE institution_id=%s AND is_active=1
        """, (iid, att_date, att_date, att_date, iid))
        return jsonify({'success': True, 'message': 'All employees marked present for ' + att_date})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


'''

# Insert after the existing api_attendance_checkout
checkout_pattern = "def api_attendance_checkout():"
ck_pos = code.find(checkout_pattern)
if ck_pos != -1 and 'api_attendance_mark' not in code:
    # Find end of the function
    next_route_after = code.find('@app.route', ck_pos)
    if next_route_after > 0:
        code = code[:next_route_after] + NEW_API + code[next_route_after:]
        print("   ✅ Added api_attendance_mark + api_attendance_bulk_mark")

# Validate
try:
    ast.parse(code)
    with open('app.py', 'w') as f: f.write(code)
    print("   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"   ❌ SYNTAX ERROR: {e}")
    shutil.copy(f'app.py.bak_attu_{TS}', 'app.py')
    exit(1)

# ═══════════════════════════════════════════════════
# STEP 3: New attendance template with date filter + full features
# ═══════════════════════════════════════════════════
print("\n[3/3] Creating new ops_attendance template ...")

shutil.copy('templates/hr_types/ops_attendance.html', f'templates/hr_types/ops_attendance.html.bak_attu_{TS}')

NEW_TEMPLATE = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import hr_page_header, kpi_card, badge, empty_state %}
{% block content %}
{{ hr_page_header('🕐', 'Attendance Tracker', 'Monitor daily attendance for all employees.', '#64748b') }}

{% include 'hr_types/_ultra_helpers.html' %}

<!-- Date Navigator -->
<div style="background:linear-gradient(135deg, #64748b15, transparent); border:1px solid #64748b40; border-radius:14px; padding:1rem 1.4rem; margin-bottom:1rem; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:.7rem;">
  <div style="display:flex; align-items:center; gap:.5rem;">
    <a href="{{ url_for('ops_attendance', date=stats.prev_date, dept=dept_filter) }}" class="ultra-btn ultra-btn-secondary" title="Previous day">◀</a>
    <div style="text-align:center; min-width:240px;">
      <div style="font-size:.7rem; opacity:.6; text-transform:uppercase; letter-spacing:1px;">Viewing</div>
      <div style="font-weight:700; color:#c4b5fd; font-size:1.1rem;">{{ stats.date_display }}</div>
      {% if stats.is_today %}<span style="font-size:.7rem; color:#22c55e;">⏰ Today</span>{% endif %}
    </div>
    <a href="{{ url_for('ops_attendance', date=stats.next_date, dept=dept_filter) }}" class="ultra-btn ultra-btn-secondary" title="Next day">▶</a>
    {% if not stats.is_today %}
    <a href="{{ url_for('ops_attendance', date=stats.today_str, dept=dept_filter) }}" class="ultra-btn ultra-btn-primary" style="margin-left:1rem;">📅 Today</a>
    {% endif %}
  </div>
  
  <form method="GET" style="display:flex; gap:.5rem; align-items:center;">
    <input type="date" name="date" value="{{ stats.date_str }}" class="ultra-form-control" style="min-width:160px;" onchange="this.form.submit()">
    <select name="dept" class="ultra-form-control" style="min-width:180px;" onchange="this.form.submit()">
      <option value="">All Departments</option>
      {% for d in departments %}
        <option value="{{ d.department }}" {% if dept_filter==d.department %}selected{% endif %}>{{ d.department }}</option>
      {% endfor %}
    </select>
  </form>
</div>

<!-- Quick Self Actions (only for today) -->
{% if stats.is_today %}
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1rem 1.3rem; margin-bottom:1rem; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:.7rem;">
  <div>
    <strong style="color:#64748b;">⏰ Your Attendance Today</strong>
    <div style="font-size:.8rem; opacity:.7; margin-top:.2rem;">Quick actions for HR staff</div>
  </div>
  <div style="display:flex; gap:.5rem; flex-wrap:wrap;">
    <button class="ultra-btn ultra-btn-success" onclick="quickAction('{{ url_for('api_attendance_checkin') }}', null)">✓ Check In</button>
    <button class="ultra-btn ultra-btn-secondary" onclick="quickAction('{{ url_for('api_attendance_checkout') }}', null)">✗ Check Out</button>
    <button class="ultra-btn ultra-btn-primary" onclick="openModal('markAttendanceModal')">+ Mark Employee</button>
    <button class="ultra-btn" style="background:#06b6d4; color:white;" onclick="bulkMarkPresent()">⚡ Mark All Present</button>
  </div>
</div>
{% else %}
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1rem 1.3rem; margin-bottom:1rem; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:.7rem;">
  <div>
    <strong style="color:#94a3b8;">📅 Historical View</strong>
    <div style="font-size:.8rem; opacity:.7;">Viewing past attendance — read-only mode for date navigation</div>
  </div>
  <button class="ultra-btn ultra-btn-primary" onclick="openModal('markAttendanceModal')">+ Mark Employee</button>
</div>
{% endif %}

<!-- KPIs -->
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('Total Employees', stats.total, 'Active workforce', '#64748b', '👥') }}
  {{ kpi_card('Present', stats.present, stats.attendance_rate ~ '% rate', '#22c55e', '✓') }}
  {{ kpi_card('On Leave', stats.on_leave, 'Approved leave', '#f59e0b', '🏖️') }}
  {{ kpi_card('Absent', stats.absent, 'No record', '#ef4444', '⚠️') }}
</div>

<!-- Main grid -->
<div style="display:grid; grid-template-columns:2fr 1fr; gap:1rem;">

  <!-- Employee List with Status -->
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <h3 style="margin:0 0 .8rem 0; color:#64748b;">📊 Employee Attendance — {{ stats.date_display }}</h3>
    
    {% if employees %}
    <div style="overflow-x:auto;">
    <table style="width:100%; border-collapse:collapse; font-size:.85rem;">
      <thead><tr style="border-bottom:2px solid var(--bd);">
        <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">EMPLOYEE</th>
        <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">DEPARTMENT</th>
        <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">CHECK-IN</th>
        <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">CHECK-OUT</th>
        <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">HOURS</th>
        <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">STATUS</th>
        <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">ACTION</th>
      </tr></thead>
      <tbody>
      {% for e in employees %}
      <tr style="border-bottom:1px solid var(--bd);">
        <td style="padding:.5rem .6rem;">
          <strong>{{ e.full_name or '—' }}</strong><br>
          <small style="opacity:.6;">{{ e.employee_code or e.email }}</small>
        </td>
        <td style="padding:.5rem .6rem;">{{ e.department or '—' }}</td>
        <td style="padding:.5rem .6rem; text-align:center;">
          {% if e.check_in %}<span style="color:#22c55e;">{{ e.check_in.strftime('%H:%M') }}</span>
          {% else %}<span style="opacity:.4;">—</span>{% endif %}
        </td>
        <td style="padding:.5rem .6rem; text-align:center;">
          {% if e.check_out %}<span style="color:#94a3b8;">{{ e.check_out.strftime('%H:%M') }}</span>
          {% elif e.check_in %}<span style="color:#3b82f6; font-size:.75rem;">Active</span>
          {% else %}<span style="opacity:.4;">—</span>{% endif %}
        </td>
        <td style="padding:.5rem .6rem; text-align:center; font-weight:600;">
          {% if e.hours_worked %}{{ "%.1f"|format(e.hours_worked) }}h{% else %}—{% endif %}
        </td>
        <td style="padding:.5rem .6rem; text-align:center;">
          {% if e.derived_status == 'present' %}{{ badge('✓ PRESENT', 'success') }}
          {% elif e.derived_status == 'remote' %}{{ badge('💻 REMOTE', 'info') }}
          {% elif e.derived_status == 'leave' %}{{ badge('🏖️ ON LEAVE', 'medium') }}
          {% elif e.derived_status == 'absent_today' %}{{ badge('⏳ NOT YET', 'pending') }}
          {% else %}{{ badge('✗ ABSENT', 'critical') }}{% endif %}
        </td>
        <td style="padding:.5rem .6rem; text-align:center;">
          <button class="ultra-btn ultra-btn-sm ultra-btn-secondary" 
                  onclick="openMarkModal({{ e.id }}, '{{ e.full_name }}', '{{ stats.date_str }}')"
                  title="Mark attendance for this employee">✏️</button>
        </td>
      </tr>
      {% endfor %}
      </tbody>
    </table>
    </div>
    <div style="margin-top:.7rem; font-size:.75rem; opacity:.6;">Showing {{ employees|length }} employees</div>
    {% else %}{{ empty_state('🕐', 'No employees', 'Add employees first.') }}{% endif %}
  </div>

  <!-- Department Breakdown -->
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <h3 style="margin:0 0 .8rem 0; color:#64748b;">🏛️ By Department</h3>
    {% if dept_summary %}
    {% for d in dept_summary %}
    <div style="padding:.7rem 0; border-bottom:1px solid var(--bd);">
      <div style="display:flex; justify-content:space-between; margin-bottom:.4rem;">
        <strong style="font-size:.85rem;">{{ d.name }}</strong>
        <span style="font-size:.75rem; opacity:.7;">{{ d.total }} total</span>
      </div>
      <div style="display:flex; gap:.3rem; height:8px; border-radius:99px; overflow:hidden; background:#33415560;">
        {% if d.present %}<div style="background:#22c55e; flex:{{ d.present }};" title="Present: {{ d.present }}"></div>{% endif %}
        {% if d.leave %}<div style="background:#f59e0b; flex:{{ d.leave }};" title="Leave: {{ d.leave }}"></div>{% endif %}
        {% if d.absent %}<div style="background:#ef4444; flex:{{ d.absent }};" title="Absent: {{ d.absent }}"></div>{% endif %}
      </div>
      <div style="display:flex; gap:.6rem; margin-top:.3rem; font-size:.7rem;">
        <span style="color:#22c55e;">●{{ d.present }} present</span>
        {% if d.leave %}<span style="color:#f59e0b;">●{{ d.leave }} leave</span>{% endif %}
        {% if d.absent %}<span style="color:#ef4444;">●{{ d.absent }} absent</span>{% endif %}
      </div>
    </div>
    {% endfor %}
    {% else %}<p style="opacity:.6; text-align:center; padding:1rem; font-size:.85rem;">No data</p>{% endif %}
  </div>
</div>

<!-- Mark Attendance Modal -->
<div id="markAttendanceModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header">
      <h2 style="color:#64748b;">✏️ Mark Attendance</h2>
      <button class="ultra-modal-close" onclick="closeModal('markAttendanceModal')">×</button>
    </div>
    <form onsubmit="event.preventDefault(); ajaxForm(this);" action="/api/attendance/mark">
      <div class="ultra-form-group">
        <label>Employee</label>
        <select name="employee_id" class="ultra-form-control" id="markEmpSelect" required>
          <option value="">-- Select Employee --</option>
          {% for e in employees %}
          <option value="{{ e.id }}">{{ e.full_name }} ({{ e.department or 'No dept' }})</option>
          {% endfor %}
        </select>
      </div>
      <div class="ultra-form-group">
        <label>Date</label>
        <input type="date" name="date" id="markDateInput" value="{{ stats.date_str }}" class="ultra-form-control" required>
      </div>
      <div class="ultra-form-group">
        <label>Status</label>
        <select name="status" class="ultra-form-control" required>
          <option value="present">✓ Present</option>
          <option value="remote">💻 Remote</option>
          <option value="absent">✗ Absent</option>
          <option value="holiday">🎉 Holiday</option>
        </select>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:.7rem;">
        <div class="ultra-form-group">
          <label>Check-In Time</label>
          <input type="time" name="check_in" value="08:30" class="ultra-form-control">
        </div>
        <div class="ultra-form-group">
          <label>Check-Out Time</label>
          <input type="time" name="check_out" value="17:00" class="ultra-form-control">
        </div>
      </div>
      <div class="ultra-form-group">
        <label>Notes (optional)</label>
        <input type="text" name="notes" class="ultra-form-control" placeholder="Optional notes...">
      </div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('markAttendanceModal')">Cancel</button>
        <button type="submit" class="ultra-btn ultra-btn-primary">💾 Save</button>
      </div>
    </form>
  </div>
</div>

<script>
function openMarkModal(empId, empName, date) {
  document.getElementById('markEmpSelect').value = empId;
  document.getElementById('markDateInput').value = date;
  openModal('markAttendanceModal');
}

async function bulkMarkPresent() {
  if (!confirm('Mark ALL active employees as Present for {{ stats.date_str }}?')) return;
  const fd = new FormData();
  fd.append('date', '{{ stats.date_str }}');
  try {
    const res = await fetch('/api/attendance/bulk-mark-present', { method: 'POST', body: fd });
    const data = await res.json();
    toast(data.message, data.success ? 'success' : 'error');
    if (data.success) setTimeout(() => location.reload(), 900);
  } catch(e) { toast('Network error', 'error'); }
}
</script>
{% endblock %}
'''

with open('templates/hr_types/ops_attendance.html', 'w') as f:
    f.write(NEW_TEMPLATE)
print("   ✅ ops_attendance.html rewritten")

print("\n" + "="*70)
print("✅ ULTRA Attendance COMPLETE!")
print("="*70)
print("""
🎯 NEW FEATURES:
   ✅ Date navigator (◀ ▶ + jump to Today)
   ✅ Date picker (any date)
   ✅ Department filter
   ✅ Shows ALL employees with their status:
      - ✓ PRESENT (checked-in)
      - 💻 REMOTE (working from home)
      - 🏖️ ON LEAVE (auto-detected from leave_requests)
      - ⏳ NOT YET (haven't checked in today)
      - ✗ ABSENT (past date, no record)
   ✅ Manual mark attendance for any employee
   ✅ Bulk "Mark All Present" for testing
   ✅ Department-wise visual bars (present/leave/absent)
   ✅ Real check-in/check-out times displayed
   ✅ Hours worked calculation

🚀 RESTART FLASK:
   lsof -ti:5002 | xargs kill -9 2>/dev/null
   sleep 1
   python3 app.py

🧪 TEST FLOW:
   1. Open /operations/attendance — see all employees
   2. Click ◀ / ▶ to navigate dates
   3. Click "⚡ Mark All Present" — fills today
   4. Click ✏️ on any employee — modal opens with their info
   5. Change date → see different day's attendance
   6. Filter by department
""")
print(f"↩️ Rollback: cp app.py.bak_attu_{TS} app.py")
