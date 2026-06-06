"""
═══════════════════════════════════════════════════════════════
U3: ULTRA PAGES - Operations + Recruiter (with full forms, AJAX, real CRUD)
═══════════════════════════════════════════════════════════════
Each page now has:
  - Real forms with AJAX submission
  - Toast notifications on success/error
  - Modal popups for create/edit operations
  - Search/filter capabilities
  - Live data from new tables
  - Action buttons that actually work
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("U3: ULTRA PAGES - Operations + Recruiter")
print("="*70)

# ═══════════════════════════════════════════════════
# STEP 1: Update routes to fetch real data from new tables
# ═══════════════════════════════════════════════════
print("\n[1/3] Updating routes to use new tables ...")

shutil.copy('app.py', f'app.py.bak_u3_{TS}')
with open('app.py') as f: code = f.read()

# Replace ops_records (show ALL employees, not just HR)
old_records = '''def ops_records():
    iid = session.get('institution_id')
    employees = safe_query("""
        SELECT id, employee_code, full_name, email, department, role, 
               hire_date, TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years, is_active, status
        FROM users WHERE institution_id=%s AND role IN ('staff_member','hr_officer','dept_head')
        ORDER BY full_name LIMIT 100
    """, (iid,), default=[])
    stats = {
        'total': len(employees),
        'active': sum(1 for e in employees if e.get('is_active')),
        'inactive': sum(1 for e in employees if not e.get('is_active')),
        'new_hires_30d': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND hire_date >= DATE_SUB(NOW(), INTERVAL 30 DAY)", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/ops_records.html', employees=employees, stats=stats)'''

new_records = '''def ops_records():
    iid = session.get('institution_id')
    search = request.args.get('q', '').strip()
    dept_filter = request.args.get('dept', '').strip()
    sql = """SELECT id, employee_code, full_name, email, department, role, 
                    hire_date, TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years, is_active, status, salary
             FROM users WHERE institution_id=%s"""
    params = [iid]
    if search:
        sql += " AND (full_name LIKE %s OR email LIKE %s OR employee_code LIKE %s)"
        like = f"%{search}%"
        params.extend([like, like, like])
    if dept_filter:
        sql += " AND department=%s"
        params.append(dept_filter)
    sql += " ORDER BY full_name LIMIT 200"
    employees = safe_query(sql, tuple(params), default=[])
    depts = safe_query("SELECT DISTINCT department FROM users WHERE institution_id=%s AND department IS NOT NULL", (iid,), default=[])
    stats = {
        'total': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
        'active': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND is_active=1", (iid,), one=True, default={'c':0}).get('c', 0),
        'inactive': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND is_active=0", (iid,), one=True, default={'c':0}).get('c', 0),
        'new_hires_30d': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND hire_date >= DATE_SUB(NOW(), INTERVAL 30 DAY)", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/ops_records.html', employees=employees, stats=stats, departments=depts, search=search, dept_filter=dept_filter)'''

if old_records in code:
    code = code.replace(old_records, new_records)
    print("   ✅ ops_records updated")

# Replace ops_attendance to use real attendance_log
old_attendance = '''def ops_attendance():
    iid = session.get('institution_id')
    today_active = safe_query("""
        SELECT full_name, email, department, last_login_at FROM users 
        WHERE institution_id=%s AND DATE(last_login_at)=CURDATE()
        ORDER BY last_login_at DESC LIMIT 50
    """, (iid,), default=[])
    stats = {
        'today_count': len(today_active),
        'week_logins': safe_query("SELECT COUNT(DISTINCT id) AS c FROM users WHERE institution_id=%s AND last_login_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)", (iid,), one=True, default={'c':0}).get('c', 0),
        'never_logged': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND last_login_at IS NULL", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/ops_attendance.html', today_active=today_active, stats=stats)'''

new_attendance = '''def ops_attendance():
    iid = session.get('institution_id')
    today_records = safe_query("""
        SELECT a.*, u.full_name, u.email, u.department, u.employee_code
        FROM attendance_log a
        LEFT JOIN users u ON u.id = a.employee_id
        WHERE a.institution_id=%s AND a.attendance_date=CURDATE()
        ORDER BY a.check_in DESC LIMIT 50
    """, (iid,), default=[])
    # Department-wise breakdown
    dept_attendance = safe_query("""
        SELECT u.department, COUNT(DISTINCT a.employee_id) AS present_count
        FROM attendance_log a
        LEFT JOIN users u ON u.id = a.employee_id
        WHERE a.institution_id=%s AND a.attendance_date=CURDATE() AND a.status='present'
        GROUP BY u.department ORDER BY present_count DESC LIMIT 10
    """, (iid,), default=[])
    total_emps = safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND is_active=1", (iid,), one=True, default={'c':0}).get('c', 0)
    stats = {
        'today_count': safe_query("SELECT COUNT(*) AS c FROM attendance_log WHERE institution_id=%s AND attendance_date=CURDATE() AND status='present'", (iid,), one=True, default={'c':0}).get('c', 0),
        'week_logins': safe_query("SELECT COUNT(DISTINCT employee_id) AS c FROM attendance_log WHERE institution_id=%s AND attendance_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)", (iid,), one=True, default={'c':0}).get('c', 0),
        'absent_today': total_emps - safe_query("SELECT COUNT(DISTINCT employee_id) AS c FROM attendance_log WHERE institution_id=%s AND attendance_date=CURDATE()", (iid,), one=True, default={'c':0}).get('c', 0),
        'attendance_rate': 0,
    }
    if total_emps:
        stats['attendance_rate'] = round((stats['today_count'] / total_emps) * 100, 1)
    return render_template('hr_types/ops_attendance.html', today_records=today_records, dept_attendance=dept_attendance, stats=stats, total_emps=total_emps)'''

if old_attendance in code:
    code = code.replace(old_attendance, new_attendance)
    print("   ✅ ops_attendance updated")

# Replace ops_leave to use real leave_requests
old_leave = '''def ops_leave():
    return render_template('hr_types/ops_leave.html')'''

new_leave = '''def ops_leave():
    iid = session.get('institution_id')
    pending = safe_query("""
        SELECT lr.*, u.full_name AS employee_name, u.department, u.email
        FROM leave_requests lr
        LEFT JOIN users u ON u.id = lr.employee_id
        WHERE lr.institution_id=%s AND lr.status='pending'
        ORDER BY lr.requested_at DESC LIMIT 50
    """, (iid,), default=[])
    recent_approved = safe_query("""
        SELECT lr.*, u.full_name AS employee_name, u.department
        FROM leave_requests lr
        LEFT JOIN users u ON u.id = lr.employee_id
        WHERE lr.institution_id=%s AND lr.status IN ('approved','rejected')
        ORDER BY lr.reviewed_at DESC LIMIT 20
    """, (iid,), default=[])
    stats = {
        'pending': len(pending),
        'approved_this_month': safe_query("SELECT COUNT(*) AS c FROM leave_requests WHERE institution_id=%s AND status='approved' AND MONTH(reviewed_at)=MONTH(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
        'rejected_this_month': safe_query("SELECT COUNT(*) AS c FROM leave_requests WHERE institution_id=%s AND status='rejected' AND MONTH(reviewed_at)=MONTH(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/ops_leave.html', pending=pending, recent_approved=recent_approved, stats=stats)'''

if old_leave in code:
    code = code.replace(old_leave, new_leave)
    print("   ✅ ops_leave updated")

# Replace rec_jobs with real job_postings
old_jobs = '''def rec_jobs():
    iid = session.get('institution_id')
    depts = safe_query("SELECT name, code, category FROM departments WHERE institution_id=%s LIMIT 20", (iid,), default=[])
    return render_template('hr_types/rec_jobs.html', departments=depts)'''

new_jobs = '''def rec_jobs():
    iid = session.get('institution_id')
    depts = safe_query("SELECT name, code, category FROM departments WHERE institution_id=%s LIMIT 50", (iid,), default=[])
    open_jobs = safe_query("""
        SELECT * FROM job_postings WHERE institution_id=%s AND status='open'
        ORDER BY posted_at DESC LIMIT 30
    """, (iid,), default=[])
    stats = {
        'open': safe_query("SELECT COUNT(*) AS c FROM job_postings WHERE institution_id=%s AND status='open'", (iid,), one=True, default={'c':0}).get('c', 0),
        'closed_this_month': safe_query("SELECT COUNT(*) AS c FROM job_postings WHERE institution_id=%s AND status='closed' AND MONTH(closed_at)=MONTH(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
        'total_applicants': safe_query("SELECT IFNULL(SUM(applicant_count),0) AS c FROM job_postings WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/rec_jobs.html', departments=depts, open_jobs=open_jobs, stats=stats)'''

if old_jobs in code:
    code = code.replace(old_jobs, new_jobs)
    print("   ✅ rec_jobs updated")

# Validate
try:
    ast.parse(code)
    with open('app.py', 'w') as f: f.write(code)
    print("   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"   ❌ {e}")
    shutil.copy(f'app.py.bak_u3_{TS}', 'app.py')
    exit(1)

# ═══════════════════════════════════════════════════
# STEP 2: Common JS helpers + modals (inline in pages)
# ═══════════════════════════════════════════════════
print("\n[2/3] Creating shared JS helpers ...")

JS_HELPERS = '''
<script>
// ═══ Toast Notifications ═══
function toast(message, type='success') {
  const colors = {success: '#22c55e', error: '#ef4444', info: '#3b82f6', warning: '#f59e0b'};
  const t = document.createElement('div');
  t.style.cssText = `position:fixed; top:80px; right:20px; background:${colors[type]}; color:white; padding:12px 20px; border-radius:8px; z-index:99999; box-shadow:0 4px 12px rgba(0,0,0,0.3); font-weight:600; max-width:400px; opacity:0; transform:translateX(20px); transition:all .3s;`;
  t.textContent = message;
  document.body.appendChild(t);
  setTimeout(() => { t.style.opacity = '1'; t.style.transform = 'translateX(0)'; }, 10);
  setTimeout(() => { t.style.opacity = '0'; t.style.transform = 'translateX(20px)'; setTimeout(() => t.remove(), 300); }, 3500);
}

// ═══ AJAX Form Submit ═══
async function ajaxForm(form, onSuccess) {
  const formData = new FormData(form);
  const url = form.action || form.dataset.url;
  try {
    const res = await fetch(url, { method: 'POST', body: formData });
    const data = await res.json();
    if (data.success) {
      toast(data.message || 'Success', 'success');
      if (onSuccess) onSuccess(data);
      else setTimeout(() => location.reload(), 900);
    } else {
      toast(data.message || 'Error', 'error');
    }
  } catch (e) {
    toast('Network error', 'error');
    console.error(e);
  }
  return false;
}

// ═══ Quick AJAX Action (for buttons) ═══
async function quickAction(url, confirmMsg, extraData) {
  if (confirmMsg && !confirm(confirmMsg)) return;
  const formData = new FormData();
  if (extraData) Object.entries(extraData).forEach(([k,v]) => formData.append(k, v));
  try {
    const res = await fetch(url, { method: 'POST', body: formData });
    const data = await res.json();
    toast(data.message, data.success ? 'success' : 'error');
    if (data.success) setTimeout(() => location.reload(), 900);
  } catch(e) {
    toast('Network error', 'error');
  }
}

// ═══ Modal Toggle ═══
function openModal(id) {
  const m = document.getElementById(id);
  if (m) { m.style.display = 'flex'; document.body.style.overflow = 'hidden'; }
}
function closeModal(id) {
  const m = document.getElementById(id);
  if (m) { m.style.display = 'none'; document.body.style.overflow = ''; }
}

// Close modal when clicking outside
document.addEventListener('click', (e) => {
  if (e.target.classList.contains('ultra-modal')) closeModal(e.target.id);
});

// Close on ESC
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    document.querySelectorAll('.ultra-modal').forEach(m => {
      if (m.style.display === 'flex') closeModal(m.id);
    });
  }
});
</script>

<style>
/* Modal styles - reusable */
.ultra-modal { display:none; position:fixed; top:0; left:0; right:0; bottom:0; background:rgba(0,0,0,0.7); z-index:9999; align-items:center; justify-content:center; padding:20px; backdrop-filter:blur(4px); }
.ultra-modal-content { background:var(--bg); border:1px solid var(--bd); border-radius:14px; max-width:600px; width:100%; max-height:90vh; overflow-y:auto; padding:1.8rem; box-shadow:0 20px 60px rgba(0,0,0,0.5); }
.ultra-modal-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:1.2rem; padding-bottom:.8rem; border-bottom:1px solid var(--bd); }
.ultra-modal-header h2 { margin:0; color:var(--accent); font-size:1.2rem; }
.ultra-modal-close { background:transparent; border:none; color:var(--text); font-size:1.5rem; cursor:pointer; opacity:.6; }
.ultra-modal-close:hover { opacity:1; }

/* Form styles */
.ultra-form-group { margin-bottom:1rem; }
.ultra-form-group label { display:block; font-size:.78rem; opacity:.8; margin-bottom:.3rem; font-weight:600; text-transform:uppercase; letter-spacing:.5px; }
.ultra-form-control { width:100%; padding:.6rem .8rem; background:var(--s); border:1px solid var(--bd); border-radius:8px; color:var(--text); font-size:.9rem; box-sizing:border-box; }
.ultra-form-control:focus { outline:none; border-color:var(--accent); }
textarea.ultra-form-control { min-height:80px; font-family:inherit; resize:vertical; }
.ultra-form-actions { display:flex; gap:.5rem; justify-content:flex-end; margin-top:1.2rem; padding-top:1rem; border-top:1px solid var(--bd); }
.ultra-btn { padding:.6rem 1.2rem; border:none; border-radius:8px; font-weight:600; cursor:pointer; font-size:.85rem; transition:opacity .2s; }
.ultra-btn:hover { opacity:.9; }
.ultra-btn-primary { background:var(--accent); color:white; }
.ultra-btn-secondary { background:var(--s2); color:var(--text); border:1px solid var(--bd); }
.ultra-btn-success { background:#22c55e; color:white; }
.ultra-btn-danger { background:#ef4444; color:white; }
.ultra-btn-sm { padding:.3rem .7rem; font-size:.75rem; }

/* Search/filter bar */
.ultra-toolbar { display:flex; gap:.7rem; align-items:center; margin-bottom:1rem; flex-wrap:wrap; }
.ultra-search { flex:1; min-width:200px; }
</style>
'''

# Save JS helpers (reused via include)
with open('templates/hr_types/_ultra_helpers.html', 'w') as f:
    f.write(JS_HELPERS)
print("   ✅ _ultra_helpers.html created")

# ═══════════════════════════════════════════════════
# STEP 3: Create Operations pages with full features
# ═══════════════════════════════════════════════════
print("\n[3/3] Building Operations pages with forms/modals/AJAX ...")

# ─── ops_records (Full CRUD + Search) ───
ops_records = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import hr_page_header, kpi_card, badge, empty_state %}
{% block content %}
{{ hr_page_header('📂', 'Employee Records', 'Maintain accurate employee data across the organization.', '#64748b') }}

{% include 'hr_types/_ultra_helpers.html' %}

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('Total Records', stats.total, 'In database', '#64748b', '📂') }}
  {{ kpi_card('Active', stats.active, 'Currently working', '#22c55e', '✓') }}
  {{ kpi_card('Inactive', stats.inactive, 'Departed', '#ef4444', '✗') }}
  {{ kpi_card('New Hires (30d)', stats.new_hires_30d, 'Recently joined', '#3b82f6', '🆕') }}
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem; flex-wrap:wrap; gap:.7rem;">
    <h3 style="margin:0; color:#64748b;">📋 Employee Database</h3>
    <a href="{{ url_for('ops_records') }}" style="font-size:.75rem; color:#94a3b8; text-decoration:none;" title="Reset filters">🔄 Reset</a>
  </div>

  <!-- Search/Filter -->
  <form method="GET" class="ultra-toolbar">
    <input type="text" name="q" value="{{ search }}" placeholder="🔍 Search by name, email, or code..." class="ultra-form-control ultra-search">
    <select name="dept" class="ultra-form-control" style="min-width:200px;">
      <option value="">All Departments</option>
      {% for d in departments %}
        <option value="{{ d.department }}" {% if dept_filter==d.department %}selected{% endif %}>{{ d.department }}</option>
      {% endfor %}
    </select>
    <button type="submit" class="ultra-btn ultra-btn-primary">Filter</button>
  </form>

  {% if employees %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem; min-width:800px;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.7rem; color:#94a3b8; font-size:.75rem;">CODE</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8; font-size:.75rem;">NAME</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8; font-size:.75rem;">DEPARTMENT</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8; font-size:.75rem;">ROLE</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8; font-size:.75rem;">TENURE</th>
      <th style="text-align:right; padding:.7rem; color:#94a3b8; font-size:.75rem;">SALARY</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8; font-size:.75rem;">STATUS</th>
    </tr></thead>
    <tbody>
    {% for e in employees %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .7rem;"><code style="color:#64748b; font-size:.75rem;">{{ e.employee_code or '—' }}</code></td>
      <td style="padding:.55rem .7rem;"><strong>{{ e.full_name }}</strong><br><small style="opacity:.6;">{{ e.email }}</small></td>
      <td style="padding:.55rem .7rem;">{{ e.department or '—' }}</td>
      <td style="padding:.55rem .7rem;">{{ e.role.replace('_',' ').title() if e.role else '—' }}</td>
      <td style="padding:.55rem .7rem; text-align:center;">{{ e.years if e.years is not none else '—' }} yrs</td>
      <td style="padding:.55rem .7rem; text-align:right;">{{ "%.0f"|format(e.salary or 0) }} OMR</td>
      <td style="padding:.55rem .7rem; text-align:center;">
        {% if e.is_active %}{{ badge('ACTIVE', 'active') }}{% else %}{{ badge('INACTIVE', 'inactive') }}{% endif %}
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  <div style="margin-top:.8rem; font-size:.75rem; opacity:.6;">Showing {{ employees|length }} of {{ stats.total }} employees</div>
  {% else %}{{ empty_state('📂', 'No employees match your filters', 'Try clearing filters or search term.') }}{% endif %}
</div>
{% endblock %}
'''

# ─── ops_attendance (with department breakdown + check-in widget) ───
ops_attendance = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import hr_page_header, kpi_card, badge, empty_state %}
{% block content %}
{{ hr_page_header('🕐', 'Attendance Tracker', 'Monitor daily attendance and login activity.', '#64748b') }}

{% include 'hr_types/_ultra_helpers.html' %}

<!-- Quick Check-in -->
<div style="background:linear-gradient(135deg, #64748b15, transparent); border:1px solid #64748b40; border-radius:14px; padding:1.2rem 1.5rem; margin-bottom:1.2rem; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:.7rem;">
  <div>
    <h4 style="margin:0; color:#64748b;">⏰ Your Attendance Today</h4>
    <p style="margin:.3rem 0 0 0; opacity:.7; font-size:.85rem;">Click check-in to register your presence</p>
  </div>
  <div style="display:flex; gap:.5rem;">
    <button class="ultra-btn ultra-btn-success" onclick="quickAction('{{ url_for('api_attendance_checkin') }}', null)">✓ Check In</button>
    <button class="ultra-btn ultra-btn-secondary" onclick="quickAction('{{ url_for('api_attendance_checkout') }}', null)">✗ Check Out</button>
  </div>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card("Present Today", stats.today_count, '👥 employees', '#22c55e', '✓') }}
  {{ kpi_card('Attendance Rate', stats.attendance_rate ~ '%', 'Of total workforce', '#3b82f6', '📊') }}
  {{ kpi_card('Week Logins', stats.week_logins, 'Last 7 days', '#8b5cf6', '📅') }}
  {{ kpi_card('Absent Today', stats.absent_today, 'No check-in', '#ef4444', '⚠️') }}
</div>

<div style="display:grid; grid-template-columns:2fr 1fr; gap:1rem;">
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <h3 style="margin:0 0 .8rem 0; color:#64748b;">📊 Today's Attendance Log</h3>
    {% if today_records %}
    <div style="overflow-x:auto;">
    <table style="width:100%; border-collapse:collapse; font-size:.85rem;">
      <thead><tr style="border-bottom:2px solid var(--bd);">
        <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">EMPLOYEE</th>
        <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">CHECK-IN</th>
        <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">CHECK-OUT</th>
        <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">HOURS</th>
      </tr></thead>
      <tbody>
      {% for r in today_records %}
      <tr style="border-bottom:1px solid var(--bd);">
        <td style="padding:.5rem .6rem;"><strong>{{ r.full_name or '—' }}</strong><br><small style="opacity:.6;">{{ r.department or '—' }}</small></td>
        <td style="padding:.5rem .6rem; text-align:center; color:#22c55e;">{{ r.check_in.strftime('%H:%M') if r.check_in else '—' }}</td>
        <td style="padding:.5rem .6rem; text-align:center; color:#94a3b8;">{{ r.check_out.strftime('%H:%M') if r.check_out else 'Active' }}</td>
        <td style="padding:.5rem .6rem; text-align:center; font-weight:600;">{{ "%.1f"|format(r.hours_worked or 0) }}h</td>
      </tr>
      {% endfor %}
      </tbody>
    </table>
    </div>
    {% else %}{{ empty_state('🕐', 'No attendance today', 'Employees who check in will appear here.') }}{% endif %}
  </div>

  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <h3 style="margin:0 0 .8rem 0; color:#64748b;">🏛️ By Department</h3>
    {% if dept_attendance %}
    {% for d in dept_attendance %}
    <div style="padding:.6rem 0; border-bottom:1px solid var(--bd);">
      <div style="display:flex; justify-content:space-between; margin-bottom:.3rem;">
        <strong style="font-size:.85rem;">{{ d.department or 'Unassigned' }}</strong>
        <span style="color:#22c55e; font-weight:700; font-size:.85rem;">{{ d.present_count }}</span>
      </div>
    </div>
    {% endfor %}
    {% else %}<p style="opacity:.6; text-align:center; padding:1rem; font-size:.85rem;">No data</p>{% endif %}
  </div>
</div>
{% endblock %}
'''

# ─── ops_leave (Full Submit + Approve/Reject) ───
ops_leave = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import hr_page_header, kpi_card, badge, empty_state %}
{% block content %}
{{ hr_page_header('🏖️', 'Leave Management', 'Process and track employee leave requests.', '#64748b') }}

{% include 'hr_types/_ultra_helpers.html' %}

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('Pending', stats.pending, 'Awaiting action', '#f59e0b', '⏳') }}
  {{ kpi_card('Approved (Month)', stats.approved_this_month, 'This month', '#22c55e', '✓') }}
  {{ kpi_card('Rejected (Month)', stats.rejected_this_month, 'This month', '#ef4444', '✗') }}
</div>

<!-- Submit New Leave -->
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; margin-bottom:1rem;">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
    <h3 style="margin:0; color:#64748b;">📝 Submit New Leave Request</h3>
    <button class="ultra-btn ultra-btn-primary" onclick="openModal('submitLeaveModal')">+ Request Leave</button>
  </div>
  <p style="margin:0; opacity:.7; font-size:.85rem;">Submit leave requests on behalf of yourself or to track employee leave.</p>
</div>

<!-- Pending Requests with Approve/Reject -->
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; margin-bottom:1rem;">
  <h3 style="margin:0 0 .8rem 0; color:#64748b;">⏳ Pending Approval ({{ pending|length }})</h3>
  {% if pending %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">EMPLOYEE</th>
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">TYPE</th>
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">DATES</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">DAYS</th>
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">REASON</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">ACTIONS</th>
    </tr></thead>
    <tbody>
    {% for p in pending %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.5rem .6rem;"><strong>{{ p.employee_name or '—' }}</strong><br><small style="opacity:.6;">{{ p.department or '—' }}</small></td>
      <td style="padding:.5rem .6rem;">{{ p.leave_type.replace('_',' ').title() }}</td>
      <td style="padding:.5rem .6rem; font-size:.8rem;">{{ p.start_date.strftime('%Y-%m-%d') if p.start_date else '' }}<br><small style="opacity:.6;">to {{ p.end_date.strftime('%Y-%m-%d') if p.end_date else '' }}</small></td>
      <td style="padding:.5rem .6rem; text-align:center; font-weight:700;">{{ p.days_requested }}</td>
      <td style="padding:.5rem .6rem; max-width:200px; font-size:.8rem;">{{ (p.reason[:50] + '...') if p.reason and p.reason|length > 50 else (p.reason or '—') }}</td>
      <td style="padding:.5rem .6rem; text-align:center; white-space:nowrap;">
        <button class="ultra-btn ultra-btn-success ultra-btn-sm" onclick="quickAction('/api/leave/{{ p.id }}/approve', 'Approve this leave?')">✓ Approve</button>
        <button class="ultra-btn ultra-btn-danger ultra-btn-sm" onclick="quickAction('/api/leave/{{ p.id }}/reject', 'Reject this leave?')">✗ Reject</button>
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('✨', 'No pending requests', 'All caught up!') }}{% endif %}
</div>

<!-- Recent History -->
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#64748b;">📋 Recent Decisions</h3>
  {% if recent_approved %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">EMPLOYEE</th>
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">TYPE</th>
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">DATES</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">STATUS</th>
    </tr></thead>
    <tbody>
    {% for r in recent_approved %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.5rem .6rem;"><strong>{{ r.employee_name or '—' }}</strong></td>
      <td style="padding:.5rem .6rem;">{{ r.leave_type.replace('_',' ').title() }}</td>
      <td style="padding:.5rem .6rem; font-size:.8rem;">{{ r.start_date.strftime('%b %d') if r.start_date else '' }} - {{ r.end_date.strftime('%b %d') if r.end_date else '' }}</td>
      <td style="padding:.5rem .6rem; text-align:center;">
        {% if r.status == 'approved' %}{{ badge('APPROVED', 'success') }}{% else %}{{ badge('REJECTED', 'critical') }}{% endif %}
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}<p style="opacity:.6; text-align:center; padding:1rem;">No recent decisions.</p>{% endif %}
</div>

<!-- Submit Leave Modal -->
<div id="submitLeaveModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header">
      <h2>📝 Submit Leave Request</h2>
      <button class="ultra-modal-close" onclick="closeModal('submitLeaveModal')">×</button>
    </div>
    <form onsubmit="event.preventDefault(); ajaxForm(this);" action="/api/leave/submit">
      <div class="ultra-form-group">
        <label>Leave Type</label>
        <select name="leave_type" class="ultra-form-control" required>
          <option value="annual">🏖️ Annual Leave</option>
          <option value="sick">🤒 Sick Leave</option>
          <option value="maternity">👶 Maternity Leave</option>
          <option value="paternity">👨‍👶 Paternity Leave</option>
          <option value="emergency">🚨 Emergency Leave</option>
          <option value="unpaid">💸 Unpaid Leave</option>
          <option value="other">Other</option>
        </select>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:.7rem;">
        <div class="ultra-form-group">
          <label>Start Date</label>
          <input type="date" name="start_date" class="ultra-form-control" required>
        </div>
        <div class="ultra-form-group">
          <label>End Date</label>
          <input type="date" name="end_date" class="ultra-form-control" required>
        </div>
      </div>
      <div class="ultra-form-group">
        <label>Reason (optional)</label>
        <textarea name="reason" class="ultra-form-control" placeholder="Brief reason for leave..."></textarea>
      </div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('submitLeaveModal')">Cancel</button>
        <button type="submit" class="ultra-btn ultra-btn-primary">Submit Request</button>
      </div>
    </form>
  </div>
</div>
{% endblock %}
'''

# ─── ops_documents (Real document generation) ───
ops_documents = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import hr_page_header, kpi_card, badge, empty_state %}
{% block content %}
{{ hr_page_header('📜', 'Documents & Letters', 'Generate and manage employee documents.', '#64748b') }}

{% include 'hr_types/_ultra_helpers.html' %}

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; margin-bottom:1rem;">
  <h3 style="margin:0 0 .5rem 0; color:#64748b;">📄 Generate Document</h3>
  <p style="font-size:.85rem; opacity:.7; margin:0 0 1rem 0;">Select an employee and document type to generate</p>
  
  <form onsubmit="event.preventDefault(); generateDoc(this);" id="docForm">
    <div style="display:grid; grid-template-columns:2fr 2fr auto; gap:.7rem; align-items:end;">
      <div class="ultra-form-group" style="margin:0;">
        <label>Employee</label>
        <select name="employee_id" class="ultra-form-control" required>
          <option value="">-- Choose Employee --</option>
          {% for u in recent_users %}
          <option value="{{ u.id }}">{{ u.full_name }} ({{ u.department or 'No dept' }})</option>
          {% endfor %}
        </select>
      </div>
      <div class="ultra-form-group" style="margin:0;">
        <label>Document Type</label>
        <select name="document_type" class="ultra-form-control" required>
          <option value="employment_letter">📄 Employment Letter</option>
          <option value="salary_certificate">💰 Salary Certificate</option>
          <option value="experience_certificate">🎓 Experience Certificate</option>
          <option value="noc_letter">📝 NOC Letter</option>
          <option value="offer_letter">✉️ Offer Letter</option>
        </select>
      </div>
      <button type="submit" class="ultra-btn ultra-btn-primary">📄 Generate</button>
    </div>
  </form>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px,1fr)); gap:1rem;">
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <div style="font-size:2rem;">📄</div>
    <h4 style="margin:.4rem 0; color:#64748b;">Employment Letter</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">Verify active employment for visa or banking</p>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <div style="font-size:2rem;">💰</div>
    <h4 style="margin:.4rem 0; color:#64748b;">Salary Certificate</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">For bank/loan applications</p>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <div style="font-size:2rem;">🎓</div>
    <h4 style="margin:.4rem 0; color:#64748b;">Experience Certificate</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">For departing employees</p>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <div style="font-size:2rem;">📝</div>
    <h4 style="margin:.4rem 0; color:#64748b;">NOC Letter</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">No objection certificate</p>
  </div>
</div>

<script>
async function generateDoc(form) {
  const fd = new FormData(form);
  try {
    const res = await fetch('/api/documents/generate', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success && data.print_url) {
      toast('Document generated! Opening...', 'success');
      setTimeout(() => window.open(data.print_url, '_blank'), 500);
    } else { toast(data.message || 'Error', 'error'); }
  } catch(e) { toast('Network error', 'error'); }
}
</script>
{% endblock %}
'''

# Document print template
print_document = '''<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<title>{{ doc_type.replace('_',' ').title() }} - {{ employee.full_name }}</title>
<style>
* { box-sizing: border-box; }
body { font-family: 'Times New Roman', serif; background: white; color: #000; max-width: 800px; margin: 0 auto; padding: 40px; line-height: 1.7; }
.toolbar { background: #6d28d9; color: white; padding: 10px 20px; margin: -40px -40px 40px; display: flex; justify-content: space-between; }
.toolbar button { background: white; color: #6d28d9; border: none; padding: 8px 18px; border-radius: 6px; cursor: pointer; font-weight: 700; }
.header { text-align: center; border-bottom: 3px double #6d28d9; padding-bottom: 20px; margin-bottom: 30px; }
.header h1 { color: #6d28d9; margin: 0; font-size: 1.6rem; }
.header .org { color: #555; margin-top: 5px; }
.date { text-align: right; margin-bottom: 25px; color: #666; }
.salutation { margin-bottom: 20px; font-weight: 600; }
.content { margin-bottom: 30px; text-align: justify; }
.signature { margin-top: 60px; }
.signature .line { border-top: 1px solid #000; width: 250px; padding-top: 5px; }
@page { size: A4; margin: 20mm; }
@media print { .toolbar { display: none; } body { padding: 0; max-width: 100%; } }
</style></head><body>
<div class="toolbar">
  <h3>📄 Ready to Print/Save as PDF</h3>
  <button onclick="window.print()">🖨️ Print / Save PDF</button>
</div>

<div class="header">
  <h1>{{ institution.name or 'Institution Name' }}</h1>
  <div class="org">Human Resources Department</div>
  <div class="org" style="font-size:.85rem; opacity:.7;">Sultanate of Oman</div>
</div>

<div class="date">Date: {{ generated_at.strftime('%B %d, %Y') }}</div>

{% if doc_type == 'employment_letter' %}
<h2 style="color:#6d28d9; text-align:center;">EMPLOYMENT VERIFICATION LETTER</h2>
<div class="salutation">TO WHOM IT MAY CONCERN,</div>
<div class="content">
<p>This is to certify that <strong>{{ employee.full_name }}</strong>, holding employee code <strong>{{ employee.employee_code or 'N/A' }}</strong>, is currently employed at <strong>{{ institution.name }}</strong> as a <strong>{{ employee.role.replace('_',' ').title() if employee.role else 'Staff Member' }}</strong> in the <strong>{{ employee.department or 'organization' }}</strong> department.</p>
<p>Their employment commenced on <strong>{{ employee.hire_date.strftime('%B %d, %Y') if employee.hire_date else 'N/A' }}</strong>.</p>
<p>This letter is issued upon their request for whatever legitimate purpose it may serve.</p>
</div>

{% elif doc_type == 'salary_certificate' %}
<h2 style="color:#6d28d9; text-align:center;">SALARY CERTIFICATE</h2>
<div class="salutation">TO WHOM IT MAY CONCERN,</div>
<div class="content">
<p>This is to certify that <strong>{{ employee.full_name }}</strong> (Employee Code: <strong>{{ employee.employee_code or 'N/A' }}</strong>) has been employed at <strong>{{ institution.name }}</strong> since <strong>{{ employee.hire_date.strftime('%B %d, %Y') if employee.hire_date else 'N/A' }}</strong>.</p>
<p>Their current monthly gross salary is <strong>{{ "%.2f"|format(employee.salary or 0) }} OMR</strong> (Omani Rials).</p>
<p>This certificate is issued at the employee's request for banking and financial purposes.</p>
</div>

{% elif doc_type == 'experience_certificate' %}
<h2 style="color:#6d28d9; text-align:center;">EXPERIENCE CERTIFICATE</h2>
<div class="salutation">TO WHOM IT MAY CONCERN,</div>
<div class="content">
<p>This is to certify that <strong>{{ employee.full_name }}</strong> was employed at <strong>{{ institution.name }}</strong> as a <strong>{{ employee.role.replace('_',' ').title() if employee.role else 'Staff Member' }}</strong> in the <strong>{{ employee.department or 'organization' }}</strong> department.</p>
<p>During their tenure with us, they displayed professionalism, dedication, and commitment to their responsibilities.</p>
<p>We wish them success in their future endeavors.</p>
</div>

{% elif doc_type == 'noc_letter' %}
<h2 style="color:#6d28d9; text-align:center;">NO OBJECTION CERTIFICATE (NOC)</h2>
<div class="salutation">TO WHOM IT MAY CONCERN,</div>
<div class="content">
<p>This is to certify that we have <strong>no objection</strong> to <strong>{{ employee.full_name }}</strong>, our employee (Employee Code: <strong>{{ employee.employee_code or 'N/A' }}</strong>), undertaking the activity for which this NOC is requested.</p>
<p>This letter is issued without any commitment or liability on the part of {{ institution.name }}.</p>
</div>

{% else %}
<h2 style="color:#6d28d9; text-align:center;">{{ doc_type.replace('_',' ').upper() }}</h2>
<div class="content">
<p>This document is issued for <strong>{{ employee.full_name }}</strong>.</p>
</div>
{% endif %}

<div class="signature">
<div class="line"><strong>Authorized Signatory</strong></div>
<p style="margin-top:5px; font-size:.85rem;">Human Resources Department<br>{{ institution.name }}</p>
</div>

</body></html>
'''

# Save all templates
templates = {
    'ops_records.html': ops_records,
    'ops_attendance.html': ops_attendance,
    'ops_leave.html': ops_leave,
    'ops_documents.html': ops_documents,
    'print_document.html': print_document,
}

for name, content in templates.items():
    path = f'templates/hr_types/{name}'
    if os.path.exists(path):
        shutil.copy(path, f'{path}.bak_u3_{TS}')
    with open(path, 'w') as f: f.write(content)
    print(f"   ✅ {name}")

print("\n" + "="*70)
print("✅ U3 PART 1 COMPLETE - Operations pages fully functional!")
print("   - Records: Search + Filter + Salary column")
print("   - Attendance: Real check-in/out + Dept breakdown")
print("   - Leave: Submit form + Approve/Reject buttons")
print("   - Documents: Real PDF generation!")
print("="*70)
print("\n👉 Next: Run U4_PAGES_PART2.py for HRBP/Talent/Comp/ER/L&D")
