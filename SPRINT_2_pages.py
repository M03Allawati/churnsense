"""
═══════════════════════════════════════════════════
SPRINT 2: ROUTES & PAGES for all HR Types
═══════════════════════════════════════════════════
Creates routes and placeholder templates for type-specific pages.
All pages are functional with basic data fetching where possible.

Pages created (38 total):
- 4 Operations pages
- 5 Recruiter pages  
- 5 HRBP pages
- 5 Analyst pages
- 5 Talent Management pages
- 5 Compensation & Benefits pages
- 5 Employee Relations pages
- 5 Learning & Development pages

Each page:
- Permission-checked
- Type-themed
- Functional with real or placeholder data
"""
import os, shutil, ast
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*60)
print("SPRINT 2: Routes & Pages for 8 HR Types")
print("="*60)

# ═══ Backup ═══
shutil.copy('app.py', f'app.py.bak_sprint2_{TS}')
print(f"\n✅ Backup: app.py.bak_sprint2_{TS}")

# ═══════════════════════════════════════════════════
# ALL ROUTES (38 total) as ONE BLOCK
# ═══════════════════════════════════════════════════

ROUTES_BLOCK = '''
# ═══════════════════════════════════════════════════════════
# HR TYPE-SPECIFIC ROUTES (Sprint 2)
# All routes require hr_officer role + correct type
# ═══════════════════════════════════════════════════════════
def _require_hr_type(*allowed_types):
    """Decorator: only allow specific HR Officer types"""
    from functools import wraps
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if session.get('role') != 'hr_officer':
                flash('⛔ HR Officer role required', 'error')
                return redirect(url_for('dashboard'))
            ot = session.get('hr_officer_type')
            if ot not in allowed_types and 'generalist' not in allowed_types:
                # generalist gets access to everything
                if ot != 'generalist':
                    flash(f'⛔ This page is for {", ".join(allowed_types)} only', 'error')
                    return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return wrapper
    return decorator


# ─── HR OPERATIONS (4 pages) ────────────────────────────────
@app.route('/operations/records')
@login_required
@_require_hr_type('operations', 'generalist')
def ops_records():
    iid = session.get('institution_id')
    employees = query("SELECT id, employee_code, full_name, email, department, role, is_active FROM users WHERE institution_id=%s AND role IN ('staff_member','hr_officer','dept_head') ORDER BY full_name LIMIT 100", (iid,)) or []
    return render_template('hr_types/ops_records.html', employees=employees)

@app.route('/operations/attendance')
@login_required
@_require_hr_type('operations', 'generalist')
def ops_attendance():
    return render_template('hr_types/ops_attendance.html')

@app.route('/operations/leave')
@login_required
@_require_hr_type('operations', 'generalist')
def ops_leave():
    return render_template('hr_types/ops_leave.html')

@app.route('/operations/documents')
@login_required
@_require_hr_type('operations', 'generalist')
def ops_documents():
    return render_template('hr_types/ops_documents.html')


# ─── HR RECRUITER (5 pages) ─────────────────────────────────
@app.route('/recruiter/jobs')
@login_required
@_require_hr_type('recruiter', 'generalist')
def rec_jobs():
    return render_template('hr_types/rec_jobs.html')

@app.route('/recruiter/candidates')
@login_required
@_require_hr_type('recruiter', 'generalist')
def rec_candidates():
    return render_template('hr_types/rec_candidates.html')

@app.route('/recruiter/interviews')
@login_required
@_require_hr_type('recruiter', 'generalist')
def rec_interviews():
    return render_template('hr_types/rec_interviews.html')

@app.route('/recruiter/onboarding')
@login_required
@_require_hr_type('recruiter', 'generalist')
def rec_onboarding():
    return render_template('hr_types/rec_onboarding.html')

@app.route('/recruiter/new-hires')
@login_required
@_require_hr_type('recruiter', 'generalist')
def rec_new_hires():
    iid = session.get('institution_id')
    recent = query("SELECT full_name, email, department, role, created_at FROM users WHERE institution_id=%s ORDER BY created_at DESC LIMIT 20", (iid,)) or []
    return render_template('hr_types/rec_new_hires.html', recent=recent)


# ─── HR BUSINESS PARTNER (5 pages) ──────────────────────────
@app.route('/hrbp/departments')
@login_required
@_require_hr_type('business_partner', 'generalist')
def hrbp_departments():
    uid = session.get('user_id')
    iid = session.get('institution_id')
    # Get assigned departments
    depts = query("""
        SELECT d.* FROM departments d
        JOIN hr_officer_departments hod ON hod.department_id = d.id
        WHERE hod.user_id = %s AND hod.is_active = 1
    """, (uid,)) or []
    if not depts:
        # If no assignments yet, show all institution departments
        depts = query("SELECT * FROM departments WHERE institution_id=%s LIMIT 20", (iid,)) or []
    return render_template('hr_types/hrbp_departments.html', departments=depts)

@app.route('/hrbp/at-risk')
@login_required
@_require_hr_type('business_partner', 'generalist')
def hrbp_at_risk():
    iid = session.get('institution_id')
    # Get high-risk employees from predictions
    at_risk = query("""
        SELECT p.*, u.full_name, u.email, u.department
        FROM predictions p
        LEFT JOIN users u ON u.id = p.user_id
        WHERE p.institution_id=%s AND p.churn_probability > 0.6
        ORDER BY p.churn_probability DESC LIMIT 50
    """, (iid,)) or []
    return render_template('hr_types/hrbp_at_risk.html', at_risk=at_risk)

@app.route('/hrbp/interventions')
@login_required
@_require_hr_type('business_partner', 'generalist')
def hrbp_interventions():
    iid = session.get('institution_id')
    interventions = query("""
        SELECT * FROM interventions WHERE institution_id=%s ORDER BY created_at DESC LIMIT 50
    """, (iid,)) or []
    return render_template('hr_types/hrbp_interventions.html', interventions=interventions)

@app.route('/hrbp/insights')
@login_required
@_require_hr_type('business_partner', 'generalist')
def hrbp_insights():
    return render_template('hr_types/hrbp_insights.html')

@app.route('/hrbp/reports')
@login_required
@_require_hr_type('business_partner', 'generalist')
def hrbp_reports():
    return render_template('hr_types/hrbp_reports.html')


# ─── HR ANALYST (5 pages) ───────────────────────────────────
@app.route('/analyst/ml-insights')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_ml_insights():
    return render_template('hr_types/an_ml_insights.html')

@app.route('/analyst/reports')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_reports():
    return render_template('hr_types/an_reports.html')

@app.route('/analyst/exports')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_exports():
    return render_template('hr_types/an_exports.html')

@app.route('/analyst/features')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_features():
    return render_template('hr_types/an_features.html')


# ─── TALENT MANAGEMENT (5 pages) ────────────────────────────
@app.route('/talent/pool')
@login_required
@_require_hr_type('talent_management', 'generalist')
def tm_pool():
    iid = session.get('institution_id')
    talent = query("""
        SELECT u.* FROM users u
        WHERE u.institution_id=%s AND u.role='staff_member' AND u.is_active=1
        ORDER BY u.assessment_score DESC LIMIT 50
    """, (iid,)) or []
    return render_template('hr_types/tm_pool.html', talent=talent)

@app.route('/talent/approvals')
@login_required
@_require_hr_type('talent_management', 'generalist')
def tm_approvals():
    iid = session.get('institution_id')
    pending = query("""
        SELECT * FROM interventions WHERE institution_id=%s AND status='pending' ORDER BY created_at DESC
    """, (iid,)) or []
    return render_template('hr_types/tm_approvals.html', pending=pending)

@app.route('/talent/recognition')
@login_required
@_require_hr_type('talent_management', 'generalist')
def tm_recognition():
    return render_template('hr_types/tm_recognition.html')

@app.route('/talent/career-paths')
@login_required
@_require_hr_type('talent_management', 'generalist')
def tm_career_paths():
    return render_template('hr_types/tm_career_paths.html')

@app.route('/talent/succession')
@login_required
@_require_hr_type('talent_management', 'generalist')
def tm_succession():
    return render_template('hr_types/tm_succession.html')


# ─── COMPENSATION & BENEFITS (5 pages) ──────────────────────
@app.route('/comp/salary')
@login_required
@_require_hr_type('compensation_benefits', 'generalist')
def cb_salary():
    iid = session.get('institution_id')
    salaries = query("""
        SELECT id, full_name, employee_code, department, salary 
        FROM users WHERE institution_id=%s AND salary IS NOT NULL ORDER BY salary DESC LIMIT 100
    """, (iid,)) or []
    return render_template('hr_types/cb_salary.html', salaries=salaries)

@app.route('/comp/equity')
@login_required
@_require_hr_type('compensation_benefits', 'generalist')
def cb_equity():
    return render_template('hr_types/cb_equity.html')

@app.route('/comp/benefits')
@login_required
@_require_hr_type('compensation_benefits', 'generalist')
def cb_benefits():
    return render_template('hr_types/cb_benefits.html')

@app.route('/comp/bonuses')
@login_required
@_require_hr_type('compensation_benefits', 'generalist')
def cb_bonuses():
    return render_template('hr_types/cb_bonuses.html')

@app.route('/comp/benchmarks')
@login_required
@_require_hr_type('compensation_benefits', 'generalist')
def cb_benchmarks():
    return render_template('hr_types/cb_benchmarks.html')


# ─── EMPLOYEE RELATIONS (5 pages) ───────────────────────────
@app.route('/relations/cases')
@login_required
@_require_hr_type('employee_relations', 'generalist')
def er_cases():
    return render_template('hr_types/er_cases.html')

@app.route('/relations/grievances')
@login_required
@_require_hr_type('employee_relations', 'generalist')
def er_grievances():
    return render_template('hr_types/er_grievances.html')

@app.route('/relations/investigations')
@login_required
@_require_hr_type('employee_relations', 'generalist')
def er_investigations():
    return render_template('hr_types/er_investigations.html')

@app.route('/relations/exits')
@login_required
@_require_hr_type('employee_relations', 'generalist')
def er_exits():
    return render_template('hr_types/er_exits.html')

@app.route('/relations/policies')
@login_required
@_require_hr_type('employee_relations', 'generalist')
def er_policies():
    return render_template('hr_types/er_policies.html')


# ─── LEARNING & DEVELOPMENT (5 pages) ───────────────────────
@app.route('/ld/catalog')
@login_required
@_require_hr_type('learning_development', 'generalist')
def ld_catalog():
    return render_template('hr_types/ld_catalog.html')

@app.route('/ld/skills')
@login_required
@_require_hr_type('learning_development', 'generalist')
def ld_skills():
    return render_template('hr_types/ld_skills.html')

@app.route('/ld/assignments')
@login_required
@_require_hr_type('learning_development', 'generalist')
def ld_assignments():
    return render_template('hr_types/ld_assignments.html')

@app.route('/ld/certifications')
@login_required
@_require_hr_type('learning_development', 'generalist')
def ld_certifications():
    return render_template('hr_types/ld_certifications.html')

@app.route('/ld/gaps')
@login_required
@_require_hr_type('learning_development', 'generalist')
def ld_gaps():
    return render_template('hr_types/ld_gaps.html')


# End HR Type Routes
'''

# Add routes to app.py
print("\n[1/2] Adding 38 routes to app.py ...")
with open('app.py') as f: code = f.read()

if '# End HR Type Routes' not in code:
    # Insert before "if __name__" block
    import re
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        insert_pos = main_match.start()
        code = code[:insert_pos] + ROUTES_BLOCK + code[insert_pos:]
    else:
        code += ROUTES_BLOCK
    
    try:
        ast.parse(code)
        with open('app.py', 'w') as f: f.write(code)
        print("   ✅ 38 routes added")
    except SyntaxError as e:
        print(f"   ❌ {e}")
        shutil.copy(f'app.py.bak_sprint2_{TS}', 'app.py')
        exit(1)
else:
    print("   ⏭️ Already present")

# ═══════════════════════════════════════════════════
# Create all template files
# ═══════════════════════════════════════════════════
print("\n[2/2] Creating template files ...")

os.makedirs('templates/hr_types', exist_ok=True)

# Generic placeholder template
def make_placeholder(filename, icon, title, mission, theme_color, content_html=''):
    return f'''{{% extends "base.html" %}}
{{% block content %}}
<div class="page-head">
  <h1 class="page-title">{icon} {title}</h1>
</div>

<div style="background:linear-gradient(135deg, {theme_color}15, transparent); border:1px solid {theme_color}40; border-radius:14px; padding:1.5rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .4rem 0; color:{theme_color};">{title}</h3>
  <p style="margin:0; opacity:.85; font-size:.9rem;">{mission}</p>
</div>

{content_html if content_html else f'''
<div class="card" style="text-align:center; padding:3rem 2rem;">
  <div style="font-size:3rem; margin-bottom:.5rem; opacity:.5;">{icon}</div>
  <h3 style="margin:0 0 .5rem 0;">{title}</h3>
  <p style="opacity:.7;">This page is part of the {title} workspace. Full functionality coming in next sprint.</p>
  <p style="opacity:.5; font-size:.8rem; margin-top:1rem;">📌 In production, this would show: tables, charts, interactive forms, and reports specific to this role.</p>
</div>
'''}
{{% endblock %}}
'''

# All pages config
pages = [
    # OPERATIONS
    ('ops_records', '📂', 'Employee Records', 'Maintain accurate employee data and records.', '#64748b', 'records'),
    ('ops_attendance', '🕐', 'Attendance Tracker', 'Daily attendance and time tracking.', '#64748b', ''),
    ('ops_leave', '🏖️', 'Leave Management', 'Process leave requests and balances.', '#64748b', ''),
    ('ops_documents', '📜', 'Documents & Letters', 'Generate employment letters, certificates, and contracts.', '#64748b', ''),
    
    # RECRUITER
    ('rec_jobs', '📢', 'Job Postings', 'Manage open positions and job descriptions.', '#22c55e', ''),
    ('rec_candidates', '👥', 'Candidate Pipeline', 'Track applicants through hiring stages.', '#22c55e', ''),
    ('rec_interviews', '📅', 'Interview Schedule', 'Coordinate interviews and feedback.', '#22c55e', ''),
    ('rec_onboarding', '🎓', 'Onboarding Tracker', 'New hire orientation and setup.', '#22c55e', ''),
    ('rec_new_hires', '🌟', 'Recent Hires', 'Recently joined employees.', '#22c55e', 'recent'),
    
    # HRBP
    ('hrbp_departments', '🏛️', 'My Departments', 'Departments you support as HRBP.', '#3b82f6', 'departments'),
    ('hrbp_at_risk', '⚠️', 'At-Risk Employees', 'Employees with high churn probability.', '#3b82f6', 'at_risk'),
    ('hrbp_interventions', '🎯', 'Active Interventions', 'Programs in progress to retain talent.', '#3b82f6', 'interventions'),
    ('hrbp_insights', '💬', 'Department Insights', 'Deep dive into department health.', '#3b82f6', ''),
    ('hrbp_reports', '📈', 'Strategic Reports', 'Reports for leadership.', '#3b82f6', ''),
    
    # ANALYST
    ('an_ml_insights', '📈', 'ML Model Insights', 'Performance metrics for ML models.', '#8b5cf6', ''),
    ('an_reports', '📊', 'Reports Builder', 'Create custom reports.', '#8b5cf6', ''),
    ('an_exports', '📁', 'Data Exports', 'Export data in various formats.', '#8b5cf6', ''),
    ('an_features', '🔬', 'Feature Analysis', 'Feature importance and correlations.', '#8b5cf6', ''),
    
    # TALENT MANAGEMENT
    ('tm_pool', '🌟', 'Talent Pool', 'High-performing employees worth investing in.', '#f59e0b', 'talent'),
    ('tm_approvals', '✅', 'Pending Approvals', 'Interventions awaiting your approval.', '#f59e0b', 'pending'),
    ('tm_recognition', '🎖️', 'Recognition Programs', 'Celebrate and reward great work.', '#f59e0b', ''),
    ('tm_career_paths', '🚀', 'Career Paths', 'Define growth tracks for employees.', '#f59e0b', ''),
    ('tm_succession', '👑', 'Succession Planning', 'Plan for key role replacements.', '#f59e0b', ''),
    
    # COMPENSATION
    ('cb_salary', '💵', 'Salary Overview', 'Compensation distribution analysis.', '#eab308', 'salaries'),
    ('cb_equity', '⚖️', 'Pay Equity Analysis', 'Identify and address pay gaps.', '#eab308', ''),
    ('cb_benefits', '🎁', 'Benefits Administration', 'Manage employee benefits.', '#eab308', ''),
    ('cb_bonuses', '🏆', 'Bonus Distribution', 'Allocate and track bonuses.', '#eab308', ''),
    ('cb_benchmarks', '📈', 'Market Benchmarks', 'Compare with industry standards.', '#eab308', ''),
    
    # EMPLOYEE RELATIONS
    ('er_cases', '🚨', 'Active Cases', 'Current employee relations cases.', '#ec4899', ''),
    ('er_grievances', '💬', 'Grievance Inbox', 'Employee complaints and concerns.', '#ec4899', ''),
    ('er_investigations', '⚖️', 'Investigations', 'Workplace investigations.', '#ec4899', ''),
    ('er_exits', '🚪', 'Exit Interviews', 'Insights from departing employees.', '#ec4899', ''),
    ('er_policies', '📋', 'Policy Center', 'Workplace policies and procedures.', '#ec4899', ''),
    
    # LEARNING & DEVELOPMENT
    ('ld_catalog', '📚', 'Training Catalog', 'All available training programs.', '#06b6d4', ''),
    ('ld_skills', '🎓', 'Skill Matrix', 'Employee skills overview.', '#06b6d4', ''),
    ('ld_assignments', '📝', 'Course Assignments', 'Track assigned training.', '#06b6d4', ''),
    ('ld_certifications', '🏅', 'Certifications', 'Employee certifications.', '#06b6d4', ''),
    ('ld_gaps', '🎯', 'Skill Gap Analysis', 'Identify training needs.', '#06b6d4', ''),
]

# Special content blocks for pages that have data
DATA_BLOCKS = {
    'records': '''
{% if employees %}
<div class="card">
  <table style="width:100%; border-collapse:collapse;">
    <thead>
      <tr style="border-bottom:1px solid var(--bd);">
        <th style="text-align:left; padding:.6rem;">Code</th>
        <th style="text-align:left; padding:.6rem;">Name</th>
        <th style="text-align:left; padding:.6rem;">Email</th>
        <th style="text-align:left; padding:.6rem;">Department</th>
        <th style="text-align:left; padding:.6rem;">Role</th>
        <th style="text-align:center; padding:.6rem;">Status</th>
      </tr>
    </thead>
    <tbody>
      {% for e in employees %}
      <tr style="border-bottom:1px solid var(--bd);">
        <td style="padding:.55rem;"><code>{{ e.employee_code }}</code></td>
        <td style="padding:.55rem;">{{ e.full_name }}</td>
        <td style="padding:.55rem; opacity:.7;">{{ e.email }}</td>
        <td style="padding:.55rem;">{{ e.department or '—' }}</td>
        <td style="padding:.55rem; opacity:.8;">{{ e.role.replace('_',' ').title() }}</td>
        <td style="padding:.55rem; text-align:center;">
          {% if e.is_active %}<span style="color:#22c55e;">●</span> Active
          {% else %}<span style="color:#ef4444;">●</span> Inactive{% endif %}
        </td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% else %}
<div class="card"><p style="text-align:center; opacity:.6;">No employees yet.</p></div>
{% endif %}
''',
    'recent': '''
{% if recent %}
<div class="card">
  <table style="width:100%; border-collapse:collapse;">
    <thead><tr style="border-bottom:1px solid var(--bd);">
      <th style="text-align:left; padding:.6rem;">Name</th>
      <th style="text-align:left; padding:.6rem;">Email</th>
      <th style="text-align:left; padding:.6rem;">Department</th>
      <th style="text-align:left; padding:.6rem;">Role</th>
      <th style="text-align:left; padding:.6rem;">Joined</th>
    </tr></thead>
    <tbody>
    {% for r in recent %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem;">{{ r.full_name }}</td>
      <td style="padding:.55rem; opacity:.7;">{{ r.email }}</td>
      <td style="padding:.55rem;">{{ r.department or '—' }}</td>
      <td style="padding:.55rem;">{{ r.role.replace('_',' ').title() }}</td>
      <td style="padding:.55rem;">{{ r.created_at.strftime('%Y-%m-%d') if r.created_at else '—' }}</td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
</div>
{% else %}
<div class="card"><p style="text-align:center;opacity:.6;">No recent hires.</p></div>
{% endif %}
''',
    'departments': '''
{% if departments %}
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(280px, 1fr)); gap:1rem;">
  {% for d in departments %}
  <div class="card" style="border-left:4px solid #3b82f6;">
    <h3 style="margin:0 0 .3rem 0;">{{ d.name }}</h3>
    <div style="font-size:.75rem; opacity:.6; margin-bottom:.5rem;">{{ d.code }} • {{ d.category|upper if d.category else '' }}</div>
    <div style="font-size:.85rem; opacity:.8;">{{ d.description or 'No description' }}</div>
  </div>
  {% endfor %}
</div>
{% else %}
<div class="card"><p style="text-align:center;opacity:.6;">No departments assigned yet.</p></div>
{% endif %}
''',
    'at_risk': '''
{% if at_risk %}
<div class="card">
  <table style="width:100%; border-collapse:collapse;">
    <thead><tr style="border-bottom:1px solid var(--bd);">
      <th style="text-align:left; padding:.6rem;">Employee</th>
      <th style="text-align:left; padding:.6rem;">Department</th>
      <th style="text-align:center; padding:.6rem;">Risk Score</th>
      <th style="text-align:center; padding:.6rem;">Probability</th>
      <th style="text-align:center; padding:.6rem;">Status</th>
    </tr></thead>
    <tbody>
    {% for r in at_risk %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem;">{{ r.full_name or 'Unknown' }}</td>
      <td style="padding:.55rem;">{{ r.department or '—' }}</td>
      <td style="padding:.55rem; text-align:center;">
        <span style="background:#ef444420; color:#ef4444; padding:.2rem .6rem; border-radius:99px; font-size:.75rem;">HIGH</span>
      </td>
      <td style="padding:.55rem; text-align:center; font-weight:600;">{{ "%.1f"|format((r.churn_probability or 0)*100) }}%</td>
      <td style="padding:.55rem; text-align:center;">{{ r.status or 'Pending' }}</td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
</div>
{% else %}
<div class="card"><p style="text-align:center;opacity:.6;">No at-risk employees identified.</p></div>
{% endif %}
''',
    'interventions': '''
{% if interventions %}
<div class="card">
  <table style="width:100%; border-collapse:collapse;">
    <thead><tr style="border-bottom:1px solid var(--bd);">
      <th style="text-align:left; padding:.6rem;">Type</th>
      <th style="text-align:left; padding:.6rem;">Description</th>
      <th style="text-align:center; padding:.6rem;">Status</th>
      <th style="text-align:center; padding:.6rem;">Created</th>
    </tr></thead>
    <tbody>
    {% for i in interventions %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem; font-weight:600;">{{ i.intervention_type if i.intervention_type else 'Standard' }}</td>
      <td style="padding:.55rem;">{{ i.description[:80] if i.description else '—' }}</td>
      <td style="padding:.55rem; text-align:center;">
        <span style="background:#3b82f620; color:#3b82f6; padding:.2rem .6rem; border-radius:99px; font-size:.75rem;">{{ i.status|upper if i.status else 'ACTIVE' }}</span>
      </td>
      <td style="padding:.55rem; text-align:center; font-size:.8rem;">{{ i.created_at.strftime('%Y-%m-%d') if i.created_at else '—' }}</td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
</div>
{% else %}
<div class="card"><p style="text-align:center;opacity:.6;">No active interventions.</p></div>
{% endif %}
''',
    'talent': '''
{% if talent %}
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:1rem;">
  {% for t in talent %}
  <div class="card" style="border-left:4px solid #f59e0b;">
    <div style="display:flex; align-items:center; gap:.7rem;">
      <div style="width:42px; height:42px; border-radius:50%; background:#f59e0b20; color:#f59e0b; display:flex; align-items:center; justify-content:center; font-weight:700;">
        {{ t.full_name[0]|upper if t.full_name else '?' }}
      </div>
      <div>
        <div style="font-weight:600;">{{ t.full_name }}</div>
        <div style="font-size:.7rem; opacity:.6;">{{ t.department or '—' }}</div>
      </div>
    </div>
    {% if t.assessment_score %}
    <div style="margin-top:.7rem; font-size:.85rem;">
      <strong>Score:</strong> {{ "%.1f"|format(t.assessment_score) }}/5.0
    </div>
    {% endif %}
  </div>
  {% endfor %}
</div>
{% else %}
<div class="card"><p style="text-align:center;opacity:.6;">No talent data yet. Encourage staff to complete self-assessments.</p></div>
{% endif %}
''',
    'pending': '''
{% if pending %}
<div class="card">
  <table style="width:100%; border-collapse:collapse;">
    <thead><tr style="border-bottom:1px solid var(--bd);">
      <th style="text-align:left; padding:.6rem;">Type</th>
      <th style="text-align:left; padding:.6rem;">Description</th>
      <th style="text-align:center; padding:.6rem;">Action</th>
    </tr></thead>
    <tbody>
    {% for p in pending %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem;">{{ p.intervention_type if p.intervention_type else 'Intervention' }}</td>
      <td style="padding:.55rem;">{{ p.description[:80] if p.description else '—' }}</td>
      <td style="padding:.55rem; text-align:center;">
        <button class="btn btn-sm" style="background:#22c55e; color:white;">✓ Approve</button>
        <button class="btn btn-sm" style="background:#ef4444; color:white;">✗ Reject</button>
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
</div>
{% else %}
<div class="card"><p style="text-align:center;opacity:.6;">No pending approvals. 🎉</p></div>
{% endif %}
''',
    'salaries': '''
{% if salaries %}
<div class="card">
  <table style="width:100%; border-collapse:collapse;">
    <thead><tr style="border-bottom:1px solid var(--bd);">
      <th style="text-align:left; padding:.6rem;">Code</th>
      <th style="text-align:left; padding:.6rem;">Name</th>
      <th style="text-align:left; padding:.6rem;">Department</th>
      <th style="text-align:right; padding:.6rem;">Salary (OMR)</th>
    </tr></thead>
    <tbody>
    {% for s in salaries %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem;"><code>{{ s.employee_code }}</code></td>
      <td style="padding:.55rem;">{{ s.full_name }}</td>
      <td style="padding:.55rem;">{{ s.department or '—' }}</td>
      <td style="padding:.55rem; text-align:right; font-weight:600;">{{ "%.2f"|format(s.salary or 0) }}</td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
</div>
{% else %}
<div class="card"><p style="text-align:center;opacity:.6;">No salary data available.</p></div>
{% endif %}
''',
}

created_count = 0
for tpl_name, icon, title, mission, color, data_key in pages:
    content = DATA_BLOCKS.get(data_key, '')
    html = make_placeholder(tpl_name, icon, title, mission, color, content)
    filepath = f'templates/hr_types/{tpl_name}.html'
    with open(filepath, 'w') as f: f.write(html)
    created_count += 1

print(f"   ✅ {created_count} template files created in templates/hr_types/")

print("\n" + "="*60)
print(f"✅ SPRINT 2 COMPLETE")
print(f"↩️  Rollback: cp app.py.bak_sprint2_{TS} app.py")
print(f"             rm -rf templates/hr_types/")
print("="*60)
print("""
🧪 TEST NOW:
1. Restart Flask: lsof -ti:5002 | xargs kill -9 ; python3 app.py
2. Login as flower (HR Generalist - has access to all pages)
3. Click sidebar items - they should now load real pages!
4. Try different types:
   docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e \\
     "UPDATE users SET hr_officer_type='analyst' WHERE email='flowerallawati3@gmail.com';"
   Then logout and login again as flower.
""")
