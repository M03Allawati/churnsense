"""
═══════════════════════════════════════════════════
HTML REPORTS BUILDER - Full Implementation
═══════════════════════════════════════════════════
Transforms Reports Builder from CSV downloads to beautiful
interactive HTML reports with charts.

6 Pre-built Reports:
1. 📊 Quarterly Churn Report
2. 👥 Workforce Demographics  
3. 💬 Employee Engagement Report
4. 🎯 Retention Programs
5. 🏛️ Department Snapshot
6. 📈 Executive Dashboard

Each report:
- Fetches real data from DB
- Renders beautiful HTML with Chart.js
- Has print button for PDF export via browser
- Purple theme + analyst branding
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*60)
print("HTML REPORTS BUILDER - 6 Beautiful Report Pages")
print("="*60)

shutil.copy('app.py', f'app.py.bak_htmlrep_{TS}')
print(f"\n✅ Backup: app.py.bak_htmlrep_{TS}")

# ═══════════════════════════════════════════════════
# Step 1: Add 6 new report routes
# ═══════════════════════════════════════════════════
print("\n[1/3] Adding 6 report routes ...")

with open('app.py') as f: code = f.read()

REPORT_ROUTES = '''
# ─── HTML REPORTS (6 interactive reports) ──────────────────
@app.route('/analyst/report/quarterly-churn')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_quarterly_churn():
    """Quarterly Churn Report - Risk distribution + Top at-risk + Trends"""
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    # Risk distribution
    risk_dist = safe_query("""
        SELECT 
            SUM(CASE WHEN risk_level='critical' THEN 1 ELSE 0 END) AS critical,
            SUM(CASE WHEN risk_level='high' THEN 1 ELSE 0 END) AS high,
            SUM(CASE WHEN risk_level='medium' THEN 1 ELSE 0 END) AS medium,
            SUM(CASE WHEN risk_level='low' THEN 1 ELSE 0 END) AS low
        FROM predictions WHERE institution_id=%s
    """, (iid,), one=True, default={'critical': 0, 'high': 0, 'medium': 0, 'low': 0})
    
    # Top 10 at-risk
    top_risk = safe_query("""
        SELECT employee_name, department, probability, risk_level, created_at
        FROM predictions WHERE institution_id=%s 
        ORDER BY probability DESC LIMIT 10
    """, (iid,), default=[])
    
    # Monthly trend
    monthly = safe_query("""
        SELECT DATE_FORMAT(created_at, '%%Y-%%m') AS month, COUNT(*) AS total,
               SUM(CASE WHEN probability > 0.6 THEN 1 ELSE 0 END) AS at_risk
        FROM predictions WHERE institution_id=%s AND created_at >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
        GROUP BY month ORDER BY month
    """, (iid,), default=[])
    
    # Department breakdown
    dept_data = safe_query("""
        SELECT COALESCE(department, 'Unassigned') AS dept,
               COUNT(*) AS total,
               SUM(CASE WHEN probability > 0.6 THEN 1 ELSE 0 END) AS at_risk
        FROM predictions WHERE institution_id=%s
        GROUP BY department ORDER BY total DESC LIMIT 8
    """, (iid,), default=[])
    
    total_predictions = sum([risk_dist.get(k, 0) or 0 for k in ['critical', 'high', 'medium', 'low']])
    total_at_risk = (risk_dist.get('critical') or 0) + (risk_dist.get('high') or 0)
    
    return render_template('hr_types/report_quarterly_churn.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        risk_dist=risk_dist,
        top_risk=top_risk,
        monthly=monthly,
        dept_data=dept_data,
        total_predictions=total_predictions,
        total_at_risk=total_at_risk
    )


@app.route('/analyst/report/workforce-demographics')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_workforce():
    """Workforce Demographics Report"""
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    total = safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND role='staff_member'", (iid,), one=True, default={'c': 0}).get('c', 0)
    
    # Gender breakdown
    gender = safe_query("""
        SELECT 
            SUM(CASE WHEN gender='male' THEN 1 ELSE 0 END) AS male,
            SUM(CASE WHEN gender='female' THEN 1 ELSE 0 END) AS female,
            SUM(CASE WHEN gender='other' OR gender IS NULL THEN 1 ELSE 0 END) AS other
        FROM users WHERE institution_id=%s AND role='staff_member'
    """, (iid,), one=True, default={'male': 0, 'female': 0, 'other': 0})
    
    # Age distribution
    age_dist = safe_query("""
        SELECT 
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, date_of_birth, NOW()) < 25 THEN 1 ELSE 0 END) AS under_25,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, date_of_birth, NOW()) BETWEEN 25 AND 34 THEN 1 ELSE 0 END) AS a25_34,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, date_of_birth, NOW()) BETWEEN 35 AND 44 THEN 1 ELSE 0 END) AS a35_44,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, date_of_birth, NOW()) BETWEEN 45 AND 54 THEN 1 ELSE 0 END) AS a45_54,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, date_of_birth, NOW()) >= 55 THEN 1 ELSE 0 END) AS over_55
        FROM users WHERE institution_id=%s AND date_of_birth IS NOT NULL
    """, (iid,), one=True, default={})
    
    # Tenure
    tenure = safe_query("""
        SELECT 
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) < 1 THEN 1 ELSE 0 END) AS lt_1,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) BETWEEN 1 AND 2 THEN 1 ELSE 0 END) AS y_1_3,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) BETWEEN 3 AND 4 THEN 1 ELSE 0 END) AS y_3_5,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) BETWEEN 5 AND 9 THEN 1 ELSE 0 END) AS y_5_10,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) >= 10 THEN 1 ELSE 0 END) AS gt_10
        FROM users WHERE institution_id=%s AND hire_date IS NOT NULL
    """, (iid,), one=True, default={})
    
    # Department headcount
    dept_count = safe_query("""
        SELECT COALESCE(department, 'Unassigned') AS dept, COUNT(*) AS c
        FROM users WHERE institution_id=%s AND role='staff_member'
        GROUP BY department ORDER BY c DESC LIMIT 10
    """, (iid,), default=[])
    
    return render_template('hr_types/report_workforce.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        total_employees=total,
        gender=gender, age_dist=age_dist, tenure=tenure, dept_count=dept_count
    )


@app.route('/analyst/report/engagement')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_engagement():
    """Employee Engagement Report"""
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    total_assess = safe_query("SELECT COUNT(*) AS c FROM employee_self_assessments WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0)
    
    # Average scores by category
    avg_scores = safe_query("""
        SELECT 
            AVG(js_score) AS js, AVG(wlb_score) AS wlb, AVG(mgr_score) AS mgr,
            AVG(cg_score) AS cg, AVG(cf_score) AS cf, AVG(em_score) AS em,
            AVG(overall_score) AS overall
        FROM employee_self_assessments WHERE institution_id=%s
    """, (iid,), one=True, default={})
    
    # Risk level distribution
    risk_dist = safe_query("""
        SELECT 
            SUM(CASE WHEN risk_level='critical' THEN 1 ELSE 0 END) AS critical,
            SUM(CASE WHEN risk_level='high' THEN 1 ELSE 0 END) AS high,
            SUM(CASE WHEN risk_level='medium' THEN 1 ELSE 0 END) AS medium,
            SUM(CASE WHEN risk_level='low' THEN 1 ELSE 0 END) AS low
        FROM employee_self_assessments WHERE institution_id=%s
    """, (iid,), one=True, default={})
    
    # Recent assessments
    recent = safe_query("""
        SELECT a.overall_score, a.risk_level, a.created_at, u.full_name, u.department
        FROM employee_self_assessments a
        LEFT JOIN users u ON u.id = a.user_id
        WHERE a.institution_id=%s ORDER BY a.created_at DESC LIMIT 10
    """, (iid,), default=[])
    
    return render_template('hr_types/report_engagement.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        total_assessments=total_assess,
        avg_scores=avg_scores, risk_dist=risk_dist, recent=recent
    )


@app.route('/analyst/report/retention')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_retention():
    """Retention Programs Report"""
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    total = safe_query("SELECT COUNT(*) AS c FROM intervention_history WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0)
    
    # Intervention types breakdown
    types_breakdown = safe_query("""
        SELECT intervention_type, COUNT(*) AS c, 
               AVG(impact_delta) AS avg_impact, AVG(cost_estimate) AS avg_cost
        FROM intervention_history WHERE institution_id=%s
        GROUP BY intervention_type ORDER BY c DESC
    """, (iid,), default=[])
    
    # Recent interventions
    recent = safe_query("""
        SELECT ih.intervention_type, ih.description, ih.applied_at,
               ih.health_score_before, ih.health_score_after, ih.impact_delta,
               ih.cost_estimate, ih.expected_impact
        FROM intervention_history ih
        WHERE ih.institution_id=%s ORDER BY ih.applied_at DESC LIMIT 15
    """, (iid,), default=[])
    
    # Stats
    total_cost = safe_query("SELECT SUM(cost_estimate) AS s FROM intervention_history WHERE institution_id=%s", (iid,), one=True, default={'s': 0})
    avg_impact = safe_query("SELECT AVG(impact_delta) AS a FROM intervention_history WHERE institution_id=%s AND impact_delta IS NOT NULL", (iid,), one=True, default={'a': 0})
    
    return render_template('hr_types/report_retention.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        total_interventions=total,
        types_breakdown=types_breakdown, recent=recent,
        total_cost=total_cost.get('s') or 0,
        avg_impact=round(float(avg_impact.get('a') or 0), 1)
    )


@app.route('/analyst/report/department-snapshot')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_department():
    """Department Snapshot Report"""
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    departments = safe_query("""
        SELECT d.id, d.name, d.code, d.category,
               (SELECT COUNT(*) FROM users u WHERE u.department=d.name AND u.institution_id=%s) AS employee_count,
               (SELECT COUNT(*) FROM predictions p WHERE p.department=d.name AND p.institution_id=%s AND p.probability > 0.6) AS at_risk_count,
               (SELECT AVG(p.probability) FROM predictions p WHERE p.department=d.name AND p.institution_id=%s) AS avg_risk
        FROM departments d WHERE d.institution_id=%s
        ORDER BY employee_count DESC
    """, (iid, iid, iid, iid), default=[])
    
    total_depts = len(departments)
    total_emps = sum([(d.get('employee_count') or 0) for d in departments])
    total_at_risk = sum([(d.get('at_risk_count') or 0) for d in departments])
    
    return render_template('hr_types/report_department.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        departments=departments,
        total_departments=total_depts,
        total_employees=total_emps,
        total_at_risk=total_at_risk
    )


@app.route('/analyst/report/executive')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_executive():
    """Executive Dashboard - All key metrics in one view"""
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    # KPIs
    kpis = {
        'total_predictions': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0),
        'total_employees': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND role='staff_member'", (iid,), one=True, default={'c': 0}).get('c', 0),
        'departments': safe_query("SELECT COUNT(*) AS c FROM departments WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0),
        'assessments': safe_query("SELECT COUNT(*) AS c FROM employee_self_assessments WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0),
        'interventions': safe_query("SELECT COUNT(*) AS c FROM intervention_history WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0),
        'at_risk': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND probability > 0.6", (iid,), one=True, default={'c': 0}).get('c', 0),
    }
    
    churn_rate = round((kpis['at_risk'] / kpis['total_predictions'] * 100), 1) if kpis['total_predictions'] else 0
    
    # Risk distribution
    risk_dist = safe_query("""
        SELECT 
            SUM(CASE WHEN risk_level='critical' THEN 1 ELSE 0 END) AS critical,
            SUM(CASE WHEN risk_level='high' THEN 1 ELSE 0 END) AS high,
            SUM(CASE WHEN risk_level='medium' THEN 1 ELSE 0 END) AS medium,
            SUM(CASE WHEN risk_level='low' THEN 1 ELSE 0 END) AS low
        FROM predictions WHERE institution_id=%s
    """, (iid,), one=True, default={})
    
    # Department health
    dept_health = safe_query("""
        SELECT COALESCE(department, 'Unassigned') AS dept, COUNT(*) AS total,
               SUM(CASE WHEN probability > 0.6 THEN 1 ELSE 0 END) AS at_risk
        FROM predictions WHERE institution_id=%s
        GROUP BY department ORDER BY total DESC LIMIT 6
    """, (iid,), default=[])
    
    # Trend
    monthly_trend = safe_query("""
        SELECT DATE_FORMAT(created_at, '%%Y-%%m') AS month, COUNT(*) AS c
        FROM predictions WHERE institution_id=%s AND created_at >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
        GROUP BY month ORDER BY month
    """, (iid,), default=[])
    
    return render_template('hr_types/report_executive.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        kpis=kpis, churn_rate=churn_rate,
        risk_dist=risk_dist, dept_health=dept_health, monthly_trend=monthly_trend
    )


# End HTML Report Routes
'''

# Insert before "# End Analyst Hub Routes"
if '# End HTML Report Routes' not in code:
    anchor = '# End Analyst Hub Routes'
    if anchor in code:
        code = code.replace(anchor, REPORT_ROUTES + '\n' + anchor)
        print("   ✅ 6 report routes added")
    else:
        # Append before __main__
        main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
        if main_match:
            code = code[:main_match.start()] + REPORT_ROUTES + code[main_match.start():]
            print("   ✅ 6 report routes added before __main__")

try:
    ast.parse(code)
    with open('app.py', 'w') as f: f.write(code)
    print("   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"   ❌ {e}")
    shutil.copy(f'app.py.bak_htmlrep_{TS}', 'app.py')
    exit(1)

# ═══════════════════════════════════════════════════
# Step 2: Update an_reports template to point to HTML reports
# ═══════════════════════════════════════════════════
print("\n[2/3] Updating an_reports.html to link to HTML reports ...")

new_reports_template = '''{% extends "base.html" %}
{% block head_extra %}
<style>
.analyst-header { background: linear-gradient(135deg, #8b5cf615, transparent); border: 1px solid #8b5cf640; border-radius: 14px; padding: 1.2rem 1.5rem; margin-bottom: 1.2rem; }
.analyst-header h2 { margin: 0 0 .3rem 0; font-size: 1.3rem; color: #8b5cf6; }
.analyst-header p { margin: 0; opacity: .8; font-size: .85rem; }
.an-kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem; margin-bottom: 1.2rem; }
.an-kpi { background: var(--s2); border: 1px solid var(--bd); border-radius: 12px; padding: 1rem 1.2rem; }
.an-kpi-label { font-size: .7rem; opacity: .6; letter-spacing: 1px; text-transform: uppercase; margin-bottom: .3rem; }
.an-kpi-value { font-size: 1.8rem; font-weight: 700; color: #8b5cf6; }
.an-kpi-sub { font-size: .75rem; opacity: .65; margin-top: .2rem; }
.report-template { background: var(--s2); border: 1px solid var(--bd); border-radius: 12px; padding: 1.4rem; cursor: pointer; transition: all .2s; text-decoration: none; color: var(--text); display: block; }
.report-template:hover { border-color: #8b5cf6; transform: translateY(-3px); box-shadow: 0 8px 20px rgba(139, 92, 246, 0.15); }
.report-template h4 { margin: 0 0 .5rem 0; color: #c4b5fd; font-size: 1.05rem; }
.report-template p { margin: 0 0 .8rem 0; font-size: .82rem; opacity: .8; line-height: 1.5; }
.report-meta { display: flex; align-items: center; justify-content: space-between; font-size: .75rem; }
.report-features { display: flex; gap: .3rem; flex-wrap: wrap; }
.feature-chip { background: #8b5cf620; color: #c4b5fd; padding: .15rem .5rem; border-radius: 99px; font-size: .65rem; font-weight: 500; }
.view-btn { color: #8b5cf6; font-weight: 600; }
.view-btn::after { content: ' →'; }
</style>
{% endblock %}
{% block content %}
<div class="page-head"><h1 class="page-title">📤 Reports Builder</h1></div>

<div class="analyst-header">
  <h2>📊 Pre-Built Interactive Reports</h2>
  <p>Generate beautiful, shareable reports with charts and insights — print-ready for leadership</p>
</div>

<div class="an-kpi-grid">
  <div class="an-kpi">
    <div class="an-kpi-label">Predictions</div>
    <div class="an-kpi-value">{{ counts.predictions }}</div>
    <div class="an-kpi-sub">Total records</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">Employees</div>
    <div class="an-kpi-value">{{ counts.employees }}</div>
    <div class="an-kpi-sub">Staff data points</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">Departments</div>
    <div class="an-kpi-value">{{ counts.departments }}</div>
    <div class="an-kpi-sub">Org units</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">Assessments</div>
    <div class="an-kpi-value">{{ counts.assessments }}</div>
    <div class="an-kpi-sub">Self-evaluations</div>
  </div>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(320px, 1fr)); gap:1rem;">
  
  <a href="{{ url_for('an_report_quarterly_churn') }}" class="report-template">
    <h4>📊 Quarterly Churn Report</h4>
    <p>Complete churn analysis with risk distribution, top at-risk employees, monthly trends, and department breakdown.</p>
    <div class="report-meta">
      <div class="report-features">
        <span class="feature-chip">Charts</span>
        <span class="feature-chip">Tables</span>
        <span class="feature-chip">Trends</span>
      </div>
      <span class="view-btn">View Report</span>
    </div>
  </a>

  <a href="{{ url_for('an_report_workforce') }}" class="report-template">
    <h4>👥 Workforce Demographics</h4>
    <p>Comprehensive employee breakdown by age, gender, tenure, department, and other key demographic factors.</p>
    <div class="report-meta">
      <div class="report-features">
        <span class="feature-chip">Distributions</span>
        <span class="feature-chip">Pie Charts</span>
      </div>
      <span class="view-btn">View Report</span>
    </div>
  </a>

  <a href="{{ url_for('an_report_engagement') }}" class="report-template">
    <h4>💬 Employee Engagement Report</h4>
    <p>Self-assessment results across 6 categories: job satisfaction, work-life balance, career growth, and more.</p>
    <div class="report-meta">
      <div class="report-features">
        <span class="feature-chip">Scores</span>
        <span class="feature-chip">Categories</span>
      </div>
      <span class="view-btn">View Report</span>
    </div>
  </a>

  <a href="{{ url_for('an_report_retention') }}" class="report-template">
    <h4>🎯 Retention Programs</h4>
    <p>Active interventions, their impact on health scores, cost analysis, and program effectiveness metrics.</p>
    <div class="report-meta">
      <div class="report-features">
        <span class="feature-chip">Impact</span>
        <span class="feature-chip">ROI</span>
      </div>
      <span class="view-btn">View Report</span>
    </div>
  </a>

  <a href="{{ url_for('an_report_department') }}" class="report-template">
    <h4>🏛️ Department Snapshot</h4>
    <p>All departments with employee counts, at-risk percentages, health scores, and managerial information.</p>
    <div class="report-meta">
      <div class="report-features">
        <span class="feature-chip">Per Dept</span>
        <span class="feature-chip">Health</span>
      </div>
      <span class="view-btn">View Report</span>
    </div>
  </a>

  <a href="{{ url_for('an_report_executive') }}" class="report-template" style="border-color:#8b5cf680; background:linear-gradient(135deg, #8b5cf615, transparent);">
    <h4>📈 Executive Dashboard ⭐</h4>
    <p>All key metrics in one view — strategic KPIs, risk distribution, department health, and trends for leadership.</p>
    <div class="report-meta">
      <div class="report-features">
        <span class="feature-chip">All-in-One</span>
        <span class="feature-chip">C-Suite</span>
        <span class="feature-chip">Print Ready</span>
      </div>
      <span class="view-btn">View Report</span>
    </div>
  </a>

</div>

<div style="margin-top:1.5rem;background:#8b5cf610;border:1px solid #8b5cf640;border-radius:12px;padding:1.2rem;">
  <h3 style="margin:0 0 .5rem 0;color:#c4b5fd;font-size:1rem;">💡 Pro Tip</h3>
  <p style="margin:0;font-size:.85rem;opacity:.85;">Each report opens in a new view with interactive charts. Use your browser's <strong>Print</strong> function (Cmd+P) to save as PDF or share with leadership. Need raw data instead? Check <a href="{{ url_for('an_exports') }}" style="color:#c4b5fd;">Data Exports</a>.</p>
</div>
{% endblock %}
'''

with open('templates/hr_types/an_reports.html', 'w') as f:
    f.write(new_reports_template)
print("   ✅ an_reports.html updated to link to HTML reports")

print("\n" + "="*60)
print("✅ ROUTES + REPORTS LIST UPDATED")
print("="*60)
print("\n👉 Next: Run 02_TEMPLATES.py to create the 6 report templates")
