"""
═══════════════════════════════════════════════════════════════
ULTRA DESIGN: Attendance Tracker — Clean Layout
═══════════════════════════════════════════════════════════════
Design improvements:
  ✅ Compact one-line date navigator with filters
  ✅ Clear visual hierarchy (KPI → Actions → Main content)
  ✅ Consistent 1rem gaps between sections
  ✅ Better department breakdown cards
  ✅ Cleaner table with proper spacing
  ✅ Mobile-responsive
"""
import os, shutil
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

shutil.copy('templates/hr_types/ops_attendance.html', f'templates/hr_types/ops_attendance.html.bak_redesign_{TS}')

NEW_TEMPLATE = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import badge, empty_state %}
{% block content %}
{% include 'hr_types/_ultra_helpers.html' %}

<style>
  /* Page-specific styles for breathing room */
  .att-page { max-width: 100%; }
  .att-section { margin-bottom: 1rem; }
  .att-section:last-child { margin-bottom: 0; }
  .att-card { background: var(--s2); border: 1px solid var(--bd); border-radius: 12px; padding: 1.1rem 1.3rem; }
  .att-card-compact { padding: .8rem 1rem; }
  .att-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: .9rem; flex-wrap: wrap; gap: .6rem; }
  .att-header h3 { margin: 0; font-size: 1rem; color: #c4b5fd; }
  .att-kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: .8rem; }
  .att-kpi { background: var(--s2); border: 1px solid var(--bd); border-radius: 12px; padding: 1rem 1.1rem; display: flex; align-items: center; gap: .9rem; }
  .att-kpi-icon { width: 44px; height: 44px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 1.3rem; flex-shrink: 0; }
  .att-kpi-content { min-width: 0; }
  .att-kpi-label { font-size: .68rem; opacity: .6; letter-spacing: .8px; text-transform: uppercase; margin-bottom: .15rem; }
  .att-kpi-value { font-size: 1.5rem; font-weight: 700; line-height: 1; }
  .att-kpi-sub { font-size: .7rem; opacity: .6; margin-top: .2rem; }
  .att-status-cell { display: inline-flex; align-items: center; gap: .3rem; padding: .25rem .65rem; border-radius: 99px; font-size: .7rem; font-weight: 600; }
  .att-status-present { background: rgba(34,197,94,.15); color: #86efac; }
  .att-status-remote { background: rgba(59,130,246,.15); color: #93c5fd; }
  .att-status-leave { background: rgba(245,158,11,.15); color: #fde68a; }
  .att-status-notyet { background: rgba(148,163,184,.15); color: #cbd5e1; }
  .att-status-absent { background: rgba(239,68,68,.15); color: #fca5a5; }
  .att-table { width: 100%; border-collapse: collapse; font-size: .85rem; }
  .att-table th { text-align: left; padding: .65rem .7rem; color: #94a3b8; font-size: .68rem; letter-spacing: .8px; text-transform: uppercase; border-bottom: 1px solid var(--bd); font-weight: 600; }
  .att-table td { padding: .65rem .7rem; border-bottom: 1px solid var(--bd); }
  .att-table tr:hover td { background: rgba(139,92,246,0.03); }
  .att-dept-item { background: var(--s); padding: .75rem .9rem; border-radius: 10px; margin-bottom: .55rem; }
  .att-dept-item:last-child { margin-bottom: 0; }
  .att-dept-bar { display: flex; height: 6px; border-radius: 99px; overflow: hidden; background: rgba(51,65,85,0.4); margin: .4rem 0 .35rem; }
  .att-dept-legend { display: flex; gap: .8rem; font-size: .68rem; }
  .att-icon-btn { background: var(--s); border: 1px solid var(--bd); color: var(--text); padding: .35rem .55rem; border-radius: 6px; cursor: pointer; font-size: .85rem; transition: all .15s; }
  .att-icon-btn:hover { background: var(--s2); border-color: #8b5cf6; }
  @media (max-width: 1024px) {
    .att-main-grid { grid-template-columns: 1fr !important; }
  }
</style>

<div class="att-page">

  <!-- PAGE HEADER -->
  <div class="att-section">
    <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .7rem;">
      <div>
        <h1 style="margin: 0; font-size: 1.4rem; color: #c4b5fd;">🕐 Attendance Tracker</h1>
        <p style="margin: .2rem 0 0 0; font-size: .85rem; opacity: .7;">Monitor daily attendance for all employees</p>
      </div>
    </div>
  </div>

  <!-- COMPACT DATE NAVIGATOR + FILTERS -->
  <div class="att-section">
    <div class="att-card att-card-compact">
      <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .6rem;">
        
        <!-- Left: Date Navigator -->
        <div style="display: flex; align-items: center; gap: .4rem;">
          <a href="{{ url_for('ops_attendance', date=stats.prev_date, dept=dept_filter) }}" 
             class="att-icon-btn" title="Previous day" style="padding: .4rem .7rem;">◀</a>
          
          <div style="text-align: center; padding: 0 .8rem; min-width: 180px;">
            <div style="font-weight: 700; color: #c4b5fd; font-size: 1rem;">{{ stats.date_display }}</div>
            {% if stats.is_today %}<div style="font-size: .68rem; color: #22c55e;">⏰ Today</div>{% endif %}
          </div>
          
          <a href="{{ url_for('ops_attendance', date=stats.next_date, dept=dept_filter) }}" 
             class="att-icon-btn" title="Next day" style="padding: .4rem .7rem;">▶</a>
          
          {% if not stats.is_today %}
          <a href="{{ url_for('ops_attendance', date=stats.today_str, dept=dept_filter) }}" 
             class="ultra-btn ultra-btn-primary" style="padding: .4rem .9rem; font-size: .78rem; margin-left: .3rem;">📅 Today</a>
          {% endif %}
        </div>

        <!-- Right: Filters -->
        <form method="GET" style="display: flex; gap: .4rem; align-items: center;">
          <input type="date" name="date" value="{{ stats.date_str }}" 
                 class="ultra-form-control" style="padding: .4rem .6rem; min-width: 140px; font-size: .8rem;" 
                 onchange="this.form.submit()">
          <select name="dept" class="ultra-form-control" 
                  style="padding: .4rem .6rem; min-width: 160px; font-size: .8rem;" 
                  onchange="this.form.submit()">
            <option value="">All Departments</option>
            {% for d in departments %}
              <option value="{{ d.department }}" {% if dept_filter==d.department %}selected{% endif %}>{{ d.department }}</option>
            {% endfor %}
          </select>
        </form>
      </div>
    </div>
  </div>

  <!-- KPI CARDS -->
  <div class="att-section">
    <div class="att-kpi-grid">
      <div class="att-kpi">
        <div class="att-kpi-icon" style="background: rgba(100,116,139,.2); color: #94a3b8;">👥</div>
        <div class="att-kpi-content">
          <div class="att-kpi-label">Total Employees</div>
          <div class="att-kpi-value" style="color: #cbd5e1;">{{ stats.total }}</div>
          <div class="att-kpi-sub">Active workforce</div>
        </div>
      </div>
      <div class="att-kpi">
        <div class="att-kpi-icon" style="background: rgba(34,197,94,.2); color: #22c55e;">✓</div>
        <div class="att-kpi-content">
          <div class="att-kpi-label">Present</div>
          <div class="att-kpi-value" style="color: #86efac;">{{ stats.present }}</div>
          <div class="att-kpi-sub">{{ stats.attendance_rate }}% attendance rate</div>
        </div>
      </div>
      <div class="att-kpi">
        <div class="att-kpi-icon" style="background: rgba(245,158,11,.2); color: #f59e0b;">🏖️</div>
        <div class="att-kpi-content">
          <div class="att-kpi-label">On Leave</div>
          <div class="att-kpi-value" style="color: #fde68a;">{{ stats.on_leave }}</div>
          <div class="att-kpi-sub">Approved leave</div>
        </div>
      </div>
      <div class="att-kpi">
        <div class="att-kpi-icon" style="background: rgba(239,68,68,.2); color: #ef4444;">⚠️</div>
        <div class="att-kpi-content">
          <div class="att-kpi-label">Absent</div>
          <div class="att-kpi-value" style="color: #fca5a5;">{{ stats.absent }}</div>
          <div class="att-kpi-sub">No record</div>
        </div>
      </div>
    </div>
  </div>

  <!-- QUICK ACTIONS BAR -->
  <div class="att-section">
    <div class="att-card att-card-compact" style="background: linear-gradient(135deg, rgba(139,92,246,.08), transparent);">
      <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .6rem;">
        <div>
          <strong style="color: #c4b5fd; font-size: .9rem;">⚡ Quick Actions</strong>
          <span style="font-size: .8rem; opacity: .7; margin-left: .6rem;">
            {% if stats.is_today %}Today — actions available{% else %}Historical view{% endif %}
          </span>
        </div>
        <div style="display: flex; gap: .4rem; flex-wrap: wrap;">
          {% if stats.is_today %}
          <button class="ultra-btn ultra-btn-success" style="padding: .4rem .9rem; font-size: .8rem;" 
                  onclick="quickAction('{{ url_for('api_attendance_checkin') }}', null)">✓ My Check-In</button>
          <button class="ultra-btn ultra-btn-secondary" style="padding: .4rem .9rem; font-size: .8rem;" 
                  onclick="quickAction('{{ url_for('api_attendance_checkout') }}', null)">✗ My Check-Out</button>
          <button class="ultra-btn" style="background: #06b6d4; color: white; padding: .4rem .9rem; font-size: .8rem;" 
                  onclick="bulkMarkPresent()">⚡ Mark All Present</button>
          {% endif %}
          <button class="ultra-btn ultra-btn-primary" style="padding: .4rem .9rem; font-size: .8rem;" 
                  onclick="openModal('markAttendanceModal')">+ Mark Employee</button>
        </div>
      </div>
    </div>
  </div>

  <!-- MAIN CONTENT GRID -->
  <div class="att-section">
    <div class="att-main-grid" style="display: grid; grid-template-columns: 2.2fr 1fr; gap: 1rem;">
      
      <!-- EMPLOYEE ATTENDANCE TABLE -->
      <div class="att-card">
        <div class="att-header">
          <h3>📊 Employee Attendance</h3>
          <span style="font-size: .75rem; opacity: .6;">{{ employees|length }} employees</span>
        </div>
        
        {% if employees %}
        <div style="overflow-x: auto; margin: 0 -.3rem;">
          <table class="att-table">
            <thead>
              <tr>
                <th>Employee</th>
                <th>Department</th>
                <th style="text-align: center;">Check-In</th>
                <th style="text-align: center;">Check-Out</th>
                <th style="text-align: center;">Hours</th>
                <th style="text-align: center;">Status</th>
                <th style="text-align: center;"></th>
              </tr>
            </thead>
            <tbody>
              {% for e in employees %}
              <tr>
                <td>
                  <strong style="font-size: .88rem;">{{ e.full_name or '—' }}</strong>
                  <div style="font-size: .7rem; opacity: .55; margin-top: .15rem;">{{ e.employee_code or e.email }}</div>
                </td>
                <td style="font-size: .82rem; opacity: .85;">{{ e.department or '—' }}</td>
                <td style="text-align: center; font-family: 'SF Mono', monospace;">
                  {% if e.check_in %}<span style="color: #86efac;">{{ e.check_in.strftime('%H:%M') }}</span>
                  {% else %}<span style="opacity: .3;">—</span>{% endif %}
                </td>
                <td style="text-align: center; font-family: 'SF Mono', monospace;">
                  {% if e.check_out %}<span style="color: #cbd5e1;">{{ e.check_out.strftime('%H:%M') }}</span>
                  {% elif e.check_in %}<span style="color: #93c5fd; font-size: .72rem;">Active</span>
                  {% else %}<span style="opacity: .3;">—</span>{% endif %}
                </td>
                <td style="text-align: center; font-weight: 600; font-size: .82rem;">
                  {% if e.hours_worked %}{{ "%.1f"|format(e.hours_worked) }}h
                  {% else %}<span style="opacity: .3;">—</span>{% endif %}
                </td>
                <td style="text-align: center;">
                  {% if e.derived_status == 'present' %}<span class="att-status-cell att-status-present">✓ Present</span>
                  {% elif e.derived_status == 'remote' %}<span class="att-status-cell att-status-remote">💻 Remote</span>
                  {% elif e.derived_status == 'leave' %}<span class="att-status-cell att-status-leave">🏖️ Leave</span>
                  {% elif e.derived_status == 'absent_today' %}<span class="att-status-cell att-status-notyet">⏳ Not yet</span>
                  {% else %}<span class="att-status-cell att-status-absent">✗ Absent</span>{% endif %}
                </td>
                <td style="text-align: center;">
                  <button class="att-icon-btn" 
                          onclick="openMarkModal({{ e.id }}, '{{ e.full_name }}', '{{ stats.date_str }}')"
                          title="Edit attendance">✏️</button>
                </td>
              </tr>
              {% endfor %}
            </tbody>
          </table>
        </div>
        {% else %}{{ empty_state('🕐', 'No employees', 'Add employees first.') }}{% endif %}
      </div>

      <!-- DEPARTMENT BREAKDOWN -->
      <div class="att-card">
        <div class="att-header">
          <h3>🏛️ By Department</h3>
        </div>
        {% if dept_summary %}
          {% for d in dept_summary %}
          <div class="att-dept-item">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: .15rem;">
              <strong style="font-size: .85rem;">{{ d.name }}</strong>
              <span style="font-size: .72rem; opacity: .65;">{{ d.total }} total</span>
            </div>
            <div class="att-dept-bar">
              {% if d.present %}<div style="background: #22c55e; flex: {{ d.present }};"></div>{% endif %}
              {% if d.leave %}<div style="background: #f59e0b; flex: {{ d.leave }};"></div>{% endif %}
              {% if d.absent %}<div style="background: #ef4444; flex: {{ d.absent }};"></div>{% endif %}
            </div>
            <div class="att-dept-legend">
              <span style="color: #86efac;">●{{ d.present }}</span>
              {% if d.leave %}<span style="color: #fde68a;">●{{ d.leave }}</span>{% endif %}
              {% if d.absent %}<span style="color: #fca5a5;">●{{ d.absent }}</span>{% endif %}
            </div>
          </div>
          {% endfor %}
        {% else %}<p style="opacity: .5; text-align: center; padding: 1.5rem 0; font-size: .85rem;">No department data</p>{% endif %}
      </div>

    </div>
  </div>

</div>

<!-- Mark Attendance Modal -->
<div id="markAttendanceModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header">
      <h2 style="color: #c4b5fd;">✏️ Mark Attendance</h2>
      <button class="ultra-modal-close" onclick="closeModal('markAttendanceModal')">×</button>
    </div>
    <form onsubmit="event.preventDefault(); ajaxForm(this);" action="/api/attendance/mark">
      <div class="ultra-form-group">
        <label>Employee</label>
        <select name="employee_id" class="ultra-form-control" id="markEmpSelect" required>
          <option value="">-- Select Employee --</option>
          {% for e in employees %}
          <option value="{{ e.id }}">{{ e.full_name }} {% if e.department %}({{ e.department }}){% endif %}</option>
          {% endfor %}
        </select>
      </div>
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: .7rem;">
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
      </div>
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: .7rem;">
        <div class="ultra-form-group">
          <label>Check-In</label>
          <input type="time" name="check_in" value="08:30" class="ultra-form-control">
        </div>
        <div class="ultra-form-group">
          <label>Check-Out</label>
          <input type="time" name="check_out" value="17:00" class="ultra-form-control">
        </div>
      </div>
      <div class="ultra-form-group">
        <label>Notes (optional)</label>
        <input type="text" name="notes" class="ultra-form-control" placeholder="Optional notes...">
      </div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('markAttendanceModal')">Cancel</button>
        <button type="submit" class="ultra-btn ultra-btn-primary">💾 Save Attendance</button>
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

print("="*70)
print("✅ ULTRA DESIGN APPLIED!")
print("="*70)
print("""
🎨 DESIGN IMPROVEMENTS:
   ✅ Compact one-line date navigator (saves vertical space)
   ✅ Clean KPI cards with icons
   ✅ Quick Actions bar with gradient
   ✅ Better table typography (font-mono for times)
   ✅ Cleaner status badges (rounded pills)
   ✅ Improved department breakdown (cards with bars)
   ✅ Consistent 1rem spacing between sections
   ✅ Better mobile responsiveness
   ✅ Hover effects on rows

📐 LAYOUT HIERARCHY:
   1. Page header
   2. Date navigator (compact)
   3. KPI cards (4-column)
   4. Quick actions bar
   5. Main content grid (table + dept)
""")
print(f"↩️ Rollback: cp templates/hr_types/ops_attendance.html.bak_redesign_{TS} templates/hr_types/ops_attendance.html")
