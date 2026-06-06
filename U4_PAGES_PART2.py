"""
═══════════════════════════════════════════════════════════════
U4: ULTRA PAGES PART 2 - Recruiter + HRBP + Talent + Comp + ER + L&D
═══════════════════════════════════════════════════════════════
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("U4: ULTRA PAGES PART 2")
print("="*70)

shutil.copy('app.py', f'app.py.bak_u4_{TS}')
with open('app.py') as f: code = f.read()

# Update tm_approvals to use intervention_history with real approve/reject
old_approvals_route = '''def tm_approvals():
    iid = session.get('institution_id')
    pending = safe_query("""
        SELECT ih.*, u.full_name AS employee_name
        FROM intervention_history ih
        LEFT JOIN users u ON u.id = ih.employee_profile_id
        WHERE ih.institution_id=%s AND ih.applied_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
        ORDER BY ih.applied_at DESC LIMIT 20
    """, (iid,), default=[])
    return render_template('hr_types/tm_approvals.html', pending=pending)'''

new_approvals_route = '''def tm_approvals():
    iid = session.get('institution_id')
    pending = safe_query("""
        SELECT ih.*, u.full_name AS employee_name
        FROM intervention_history ih
        LEFT JOIN users u ON u.id = ih.employee_profile_id
        WHERE ih.institution_id=%s 
        AND (ih.notes IS NULL OR (ih.notes NOT LIKE '%%[APPROVED%%' AND ih.notes NOT LIKE '%%[REJECTED%%'))
        AND ih.applied_at >= DATE_SUB(NOW(), INTERVAL 60 DAY)
        ORDER BY ih.applied_at DESC LIMIT 30
    """, (iid,), default=[])
    return render_template('hr_types/tm_approvals.html', pending=pending)'''

if old_approvals_route in code:
    code = code.replace(old_approvals_route, new_approvals_route)
    print("   ✅ tm_approvals route updated")

# Validate
try:
    ast.parse(code)
    with open('app.py', 'w') as f: f.write(code)
    print("   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"   ❌ {e}")
    shutil.copy(f'app.py.bak_u4_{TS}', 'app.py')
    exit(1)

# ═══════════════════════════════════════════════════
# Update key templates with action buttons + AJAX
# ═══════════════════════════════════════════════════

# ─── rec_jobs (Job posting form + list) ───
rec_jobs = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import hr_page_header, kpi_card, badge, empty_state %}
{% block content %}
{{ hr_page_header('📢', 'Job Postings', 'Manage open positions and create new job listings.', '#22c55e') }}

{% include 'hr_types/_ultra_helpers.html' %}

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('Open Positions', stats.open, 'Currently posted', '#22c55e', '📢') }}
  {{ kpi_card('Total Applicants', stats.total_applicants, 'Across all jobs', '#3b82f6', '👥') }}
  {{ kpi_card('Filled (Month)', stats.closed_this_month, 'This month', '#8b5cf6', '✓') }}
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; margin-bottom:1rem;">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
    <h3 style="margin:0; color:#22c55e;">📋 Open Job Postings</h3>
    <button class="ultra-btn ultra-btn-primary" onclick="openModal('newJobModal')" style="background:#22c55e;">+ New Job</button>
  </div>
  
  {% if open_jobs %}
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(300px,1fr)); gap:.8rem;">
  {% for j in open_jobs %}
  <div style="background:var(--s); border:1px solid var(--bd); border-left:4px solid #22c55e; border-radius:10px; padding:1rem;">
    <div style="display:flex; justify-content:space-between; align-items:start; margin-bottom:.5rem;">
      <strong style="color:#22c55e; font-size:1rem;">{{ j.title }}</strong>
      {{ badge('OPEN', 'success') }}
    </div>
    <div style="font-size:.8rem; opacity:.8; margin-bottom:.3rem;">🏛️ {{ j.department or '—' }} • {{ j.job_type.replace('_',' ').title() }}</div>
    {% if j.salary_min or j.salary_max %}
    <div style="font-size:.8rem; color:#fbbf24;">💰 {{ "%.0f"|format(j.salary_min or 0) }}-{{ "%.0f"|format(j.salary_max or 0) }} OMR</div>
    {% endif %}
    <div style="font-size:.75rem; opacity:.6; margin-top:.5rem;">Posted: {{ j.posted_at.strftime('%Y-%m-%d') if j.posted_at else '' }}</div>
    <div style="margin-top:.7rem; display:flex; gap:.4rem;">
      <span style="font-size:.75rem; color:#3b82f6;">👥 {{ j.applicant_count or 0 }} applicants</span>
      <button class="ultra-btn ultra-btn-danger ultra-btn-sm" style="margin-left:auto;" onclick="quickAction('/api/jobs/{{ j.id }}/close', 'Close this job posting?')">Close</button>
    </div>
  </div>
  {% endfor %}
  </div>
  {% else %}{{ empty_state('📢', 'No open positions', 'Click "+ New Job" to post your first opening.') }}{% endif %}
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#22c55e;">🏛️ Available Departments</h3>
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px,1fr)); gap:.5rem;">
    {% for d in departments %}
    <div style="background:var(--s); padding:.6rem .9rem; border-radius:6px; border-left:3px solid #22c55e; font-size:.85rem;">
      <strong>{{ d.name }}</strong>
      <div style="font-size:.7rem; opacity:.6;">{{ d.code or '' }}</div>
    </div>
    {% endfor %}
  </div>
</div>

<!-- New Job Modal -->
<div id="newJobModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header">
      <h2 style="color:#22c55e;">📢 Post New Job</h2>
      <button class="ultra-modal-close" onclick="closeModal('newJobModal')">×</button>
    </div>
    <form onsubmit="event.preventDefault(); ajaxForm(this);" action="/api/jobs/create">
      <div class="ultra-form-group">
        <label>Job Title *</label>
        <input type="text" name="title" class="ultra-form-control" placeholder="e.g. Senior Software Engineer" required>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:.7rem;">
        <div class="ultra-form-group">
          <label>Department</label>
          <select name="department" class="ultra-form-control">
            <option value="">-- Select --</option>
            {% for d in departments %}<option value="{{ d.name }}">{{ d.name }}</option>{% endfor %}
          </select>
        </div>
        <div class="ultra-form-group">
          <label>Type</label>
          <select name="job_type" class="ultra-form-control">
            <option value="full_time">Full Time</option>
            <option value="part_time">Part Time</option>
            <option value="contract">Contract</option>
            <option value="internship">Internship</option>
          </select>
        </div>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:.7rem;">
        <div class="ultra-form-group">
          <label>Min Salary (OMR)</label>
          <input type="number" name="salary_min" class="ultra-form-control" placeholder="800" step="50">
        </div>
        <div class="ultra-form-group">
          <label>Max Salary (OMR)</label>
          <input type="number" name="salary_max" class="ultra-form-control" placeholder="1500" step="50">
        </div>
      </div>
      <div class="ultra-form-group">
        <label>Description</label>
        <textarea name="description" class="ultra-form-control" placeholder="Brief job description..."></textarea>
      </div>
      <div class="ultra-form-group">
        <label>Requirements</label>
        <textarea name="requirements" class="ultra-form-control" placeholder="Required skills and qualifications..."></textarea>
      </div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('newJobModal')">Cancel</button>
        <button type="submit" class="ultra-btn ultra-btn-primary" style="background:#22c55e;">📢 Post Job</button>
      </div>
    </form>
  </div>
</div>
{% endblock %}
'''

# ─── tm_approvals (REAL Approve/Reject with backend) ───
tm_approvals = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import hr_page_header, kpi_card, badge, empty_state %}
{% block content %}
{{ hr_page_header('✅', 'Approve Interventions', 'Review and approve retention interventions for at-risk employees.', '#f59e0b') }}

{% include 'hr_types/_ultra_helpers.html' %}

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
    <h3 style="margin:0; color:#f59e0b;">⏳ Pending Reviews</h3>
    <span style="background:#f59e0b20; color:#f59e0b; padding:.3rem .8rem; border-radius:99px; font-size:.75rem; font-weight:600;">{{ pending|length }} items</span>
  </div>
  
  {% if pending %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.7rem; color:#94a3b8; font-size:.75rem;">EMPLOYEE</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8; font-size:.75rem;">TYPE</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8; font-size:.75rem;">DESCRIPTION</th>
      <th style="text-align:right; padding:.7rem; color:#94a3b8; font-size:.75rem;">COST</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8; font-size:.75rem;">ACTIONS</th>
    </tr></thead>
    <tbody>
    {% for p in pending %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .7rem;"><strong>{{ p.employee_name or 'Employee #' ~ p.employee_profile_id }}</strong></td>
      <td style="padding:.55rem .7rem;">{{ p.intervention_type.replace('_',' ').title() if p.intervention_type else '—' }}</td>
      <td style="padding:.55rem .7rem; max-width:300px;">{{ (p.description[:60] + '...') if p.description and p.description|length > 60 else (p.description or '—') }}</td>
      <td style="padding:.55rem .7rem; text-align:right;">{{ "%.0f"|format(p.cost_estimate or 0) }} OMR</td>
      <td style="padding:.55rem .7rem; text-align:center; white-space:nowrap;">
        <button class="ultra-btn ultra-btn-success ultra-btn-sm" onclick="quickAction('/api/intervention/{{ p.id }}/approve', 'Approve this intervention?')">✓ Approve</button>
        <button class="ultra-btn ultra-btn-danger ultra-btn-sm" onclick="quickAction('/api/intervention/{{ p.id }}/reject', 'Reject this intervention?')">✗ Reject</button>
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('✅', 'No pending approvals', 'All interventions have been reviewed!') }}{% endif %}
</div>
{% endblock %}
'''

# ─── ld_assignments (Real assign training form) ───
ld_assignments = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import hr_page_header, kpi_card, badge, empty_state %}
{% block content %}
{{ hr_page_header('📝', 'Training Assignments', 'Assign training programs to employees.', '#06b6d4') }}

{% include 'hr_types/_ultra_helpers.html' %}

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
    <h3 style="margin:0; color:#06b6d4;">📚 Active Training Assignments</h3>
    <button class="ultra-btn ultra-btn-primary" onclick="openModal('assignTrainingModal')" style="background:#06b6d4;">+ Assign Course</button>
  </div>
  {{ empty_state('📝', 'No active assignments', 'Click "+ Assign Course" to start.') }}
</div>

<!-- Assign Training Modal -->
<div id="assignTrainingModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header">
      <h2 style="color:#06b6d4;">📚 Assign Training Course</h2>
      <button class="ultra-modal-close" onclick="closeModal('assignTrainingModal')">×</button>
    </div>
    <form onsubmit="event.preventDefault(); ajaxForm(this);" action="/api/training/assign">
      <div class="ultra-form-group">
        <label>Employee ID *</label>
        <input type="number" name="employee_id" class="ultra-form-control" placeholder="Employee user ID" required>
        <small style="opacity:.6;">Find from Employee Records page</small>
      </div>
      <div class="ultra-form-group">
        <label>Course Name *</label>
        <input type="text" name="course_name" class="ultra-form-control" placeholder="e.g. Advanced Python Programming" required>
      </div>
      <div class="ultra-form-group">
        <label>Category</label>
        <select name="course_category" class="ultra-form-control">
          <option value="technical">💻 Technical</option>
          <option value="soft_skills">🗣️ Soft Skills</option>
          <option value="leadership">👔 Leadership</option>
          <option value="compliance">🛡️ Compliance</option>
          <option value="certification">🎓 Certification</option>
          <option value="other">Other</option>
        </select>
      </div>
      <div class="ultra-form-group">
        <label>Deadline</label>
        <input type="date" name="deadline" class="ultra-form-control">
      </div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('assignTrainingModal')">Cancel</button>
        <button type="submit" class="ultra-btn ultra-btn-primary" style="background:#06b6d4;">📚 Assign</button>
      </div>
    </form>
  </div>
</div>
{% endblock %}
'''

# ─── er_investigations (Open new case form) ───
er_investigations = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import hr_page_header, kpi_card, badge, empty_state %}
{% block content %}
{{ hr_page_header('🔍', 'Investigations', 'Formal investigations of policy violations and incidents.', '#ec4899') }}

{% include 'hr_types/_ultra_helpers.html' %}

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
    <h3 style="margin:0; color:#ec4899;">🔍 Open Cases</h3>
    <button class="ultra-btn ultra-btn-primary" onclick="openModal('newCaseModal')" style="background:#ec4899;">+ New Case</button>
  </div>
  {{ empty_state('🔍', 'No active investigations', 'Open cases will be tracked here with timeline and resolution.') }}
</div>

<div style="background:linear-gradient(135deg, #ec489915, transparent); border-left:4px solid #ec4899; border-radius:8px; padding:1rem 1.5rem; margin-top:1rem;">
  <strong style="color:#ec4899;">📋 Investigation Process:</strong>
  <ol style="margin:.5rem 0 0 0; padding-left:1.5rem; font-size:.85rem; opacity:.85;">
    <li>Receive complaint or report</li>
    <li>Initial assessment within 48 hours</li>
    <li>Gather evidence and statements</li>
    <li>Interview involved parties</li>
    <li>Document findings and recommendations</li>
    <li>Close case with action plan</li>
  </ol>
</div>

<!-- New Case Modal -->
<div id="newCaseModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header">
      <h2 style="color:#ec4899;">🔍 Open New Case</h2>
      <button class="ultra-modal-close" onclick="closeModal('newCaseModal')">×</button>
    </div>
    <form onsubmit="event.preventDefault(); ajaxForm(this);" action="/api/er-case/create">
      <div class="ultra-form-group">
        <label>Employee ID *</label>
        <input type="number" name="employee_id" class="ultra-form-control" required>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:.7rem;">
        <div class="ultra-form-group">
          <label>Case Type *</label>
          <select name="case_type" class="ultra-form-control" required>
            <option value="grievance">Grievance</option>
            <option value="harassment">Harassment</option>
            <option value="disciplinary">Disciplinary</option>
            <option value="investigation">Investigation</option>
            <option value="conflict">Conflict</option>
            <option value="complaint">Complaint</option>
            <option value="other">Other</option>
          </select>
        </div>
        <div class="ultra-form-group">
          <label>Priority *</label>
          <select name="priority" class="ultra-form-control" required>
            <option value="low">🟢 Low</option>
            <option value="medium" selected>🟡 Medium</option>
            <option value="high">🟠 High</option>
            <option value="urgent">🔴 Urgent</option>
          </select>
        </div>
      </div>
      <div class="ultra-form-group">
        <label>Subject *</label>
        <input type="text" name="subject" class="ultra-form-control" placeholder="Brief case title" required>
      </div>
      <div class="ultra-form-group">
        <label>Description</label>
        <textarea name="description" class="ultra-form-control" placeholder="Detailed case description..." rows="4"></textarea>
      </div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('newCaseModal')">Cancel</button>
        <button type="submit" class="ultra-btn ultra-btn-primary" style="background:#ec4899;">🔍 Open Case</button>
      </div>
    </form>
  </div>
</div>
{% endblock %}
'''

# ─── cb_salary (with Update Salary buttons) ───
cb_salary = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import hr_page_header, kpi_card, badge, empty_state %}
{% block content %}
{{ hr_page_header('💰', 'Salary Overview', 'Manage compensation structure across the organization.', '#eab308') }}

{% include 'hr_types/_ultra_helpers.html' %}

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('Total Payroll', "%.0f"|format(stats.total_payroll) ~ ' OMR', 'Monthly cost', '#eab308', '💰') }}
  {{ kpi_card('Avg Salary', "%.0f"|format(stats.avg_salary) ~ ' OMR', 'Per employee', '#3b82f6', '📊') }}
  {{ kpi_card('Tracked', stats.count, 'With salary data', '#8b5cf6', '👥') }}
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#eab308;">💵 Employee Salaries</h3>
  {% if salaries %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.7rem; color:#94a3b8; font-size:.75rem;">CODE</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8; font-size:.75rem;">EMPLOYEE</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8; font-size:.75rem;">DEPT</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8; font-size:.75rem;">TENURE</th>
      <th style="text-align:right; padding:.7rem; color:#94a3b8; font-size:.75rem;">SALARY (OMR)</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8; font-size:.75rem;">ACTION</th>
    </tr></thead>
    <tbody>
    {% for s in salaries %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .7rem;"><code style="color:#eab308; font-size:.75rem;">{{ s.employee_code or '—' }}</code></td>
      <td style="padding:.55rem .7rem;"><strong>{{ s.full_name }}</strong></td>
      <td style="padding:.55rem .7rem;">{{ s.department or '—' }}</td>
      <td style="padding:.55rem .7rem; text-align:center;">{{ s.years or 0 }} yrs</td>
      <td style="padding:.55rem .7rem; text-align:right; font-weight:700; color:#eab308;">{{ "%.0f"|format(s.salary or 0) }}</td>
      <td style="padding:.55rem .7rem; text-align:center;">
        <button class="ultra-btn ultra-btn-sm" style="background:#eab308; color:#1f2937;" onclick="openUpdateSalary({{ s.id }}, '{{ s.full_name }}', {{ s.salary or 0 }})">✏️ Update</button>
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('💰', 'No salary data', 'Add salary information to employees.') }}{% endif %}
</div>

<!-- Update Salary Modal -->
<div id="updateSalaryModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header">
      <h2 style="color:#eab308;">💰 Update Salary</h2>
      <button class="ultra-modal-close" onclick="closeModal('updateSalaryModal')">×</button>
    </div>
    <form id="updateSalaryForm" onsubmit="event.preventDefault(); submitSalaryUpdate();">
      <p>Updating salary for: <strong id="updateSalaryName"></strong></p>
      <div class="ultra-form-group">
        <label>New Salary (OMR)</label>
        <input type="number" id="updateSalaryValue" class="ultra-form-control" step="10" required>
      </div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('updateSalaryModal')">Cancel</button>
        <button type="submit" class="ultra-btn ultra-btn-primary" style="background:#eab308; color:#1f2937;">💰 Update</button>
      </div>
    </form>
  </div>
</div>

<script>
let _empId = null;
function openUpdateSalary(id, name, salary) {
  _empId = id;
  document.getElementById('updateSalaryName').textContent = name;
  document.getElementById('updateSalaryValue').value = salary;
  openModal('updateSalaryModal');
}
async function submitSalaryUpdate() {
  const newSalary = document.getElementById('updateSalaryValue').value;
  const fd = new FormData(); fd.append('salary', newSalary);
  const res = await fetch(`/api/employee/${_empId}/update-salary`, { method: 'POST', body: fd });
  const data = await res.json();
  toast(data.message, data.success ? 'success' : 'error');
  if (data.success) { closeModal('updateSalaryModal'); setTimeout(() => location.reload(), 800); }
}
</script>
{% endblock %}
'''

# Save templates
templates_to_save = {
    'rec_jobs.html': rec_jobs,
    'tm_approvals.html': tm_approvals,
    'ld_assignments.html': ld_assignments,
    'er_investigations.html': er_investigations,
    'cb_salary.html': cb_salary,
}

print("\n[Templates] Saving enhanced pages ...")
for name, content in templates_to_save.items():
    path = f'templates/hr_types/{name}'
    if os.path.exists(path):
        shutil.copy(path, f'{path}.bak_u4_{TS}')
    with open(path, 'w') as f: f.write(content)
    print(f"   ✅ {name}")

print("\n" + "="*70)
print("✅ U4 COMPLETE - ULTRA PAGES PART 2!")
print("="*70)
print("""
🎉 KEY ENHANCEMENTS:
   ✅ Recruiter Jobs:  Real job posting form + close action
   ✅ Talent Approvals: REAL approve/reject buttons (saves to DB)
   ✅ L&D Assignments: Real assign training form
   ✅ ER Investigations: Open new case form with priority
   ✅ Comp Salary: Update salary with modal

🚀 RESTART FLASK:
   lsof -ti:5002 | xargs kill -9 2>/dev/null
   sleep 1
   python3 app.py

🧪 TEST WORKFLOW:
   1. Operations → Records: Search "flower", filter by department
   2. Operations → Attendance: Click Check-In button → see your time
   3. Operations → Leave: Click "Request Leave" → submit form
   4. Operations → Documents: Generate "Employment Letter" → PDF opens
   5. Recruiter → Jobs: Click "+ New Job" → fill form → see card
   6. Talent → Approvals: Click ✓/✗ on intervention → status updates
   7. L&D → Assignments: Click "+ Assign Course" → submit
""")
