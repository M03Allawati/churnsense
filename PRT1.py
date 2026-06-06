"""
═══════════════════════════════════════════════════
PROFESSIONAL PRINT-READY REPORTS
═══════════════════════════════════════════════════
Creates dedicated PRINT versions of all 6 reports.
User clicks "Export as PDF" → new tab opens with
print-optimized HTML → Cmd+P → perfect PDF.

Architecture:
  /analyst/report/X         → Interactive view (dark, charts)
  /analyst/report/X/print   → Print version (light, A4)
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*60)
print("PROFESSIONAL PRINT-READY REPORTS")
print("="*60)

shutil.copy('app.py', f'app.py.bak_print_{TS}')

# ═══════════════════════════════════════════════════
# Step 1: Add 6 PRINT routes to app.py
# ═══════════════════════════════════════════════════
print("\n[1/3] Adding 6 /print routes ...")

with open('app.py') as f: code = f.read()

PRINT_ROUTES = '''
# ─── PRINT-READY REPORTS (light theme, A4-optimized) ──────
@app.route('/analyst/report/quarterly-churn/print')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_quarterly_churn_print():
    from datetime import datetime
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    risk_dist = safe_query("""
        SELECT 
            SUM(CASE WHEN risk_level='critical' THEN 1 ELSE 0 END) AS critical,
            SUM(CASE WHEN risk_level='high' THEN 1 ELSE 0 END) AS high,
            SUM(CASE WHEN risk_level='medium' THEN 1 ELSE 0 END) AS medium,
            SUM(CASE WHEN risk_level='low' THEN 1 ELSE 0 END) AS low
        FROM predictions WHERE institution_id=%s
    """, (iid,), one=True, default={'critical': 0, 'high': 0, 'medium': 0, 'low': 0})
    
    top_risk = safe_query("""
        SELECT employee_name, department, probability, risk_level, created_at
        FROM predictions WHERE institution_id=%s 
        ORDER BY probability DESC LIMIT 10
    """, (iid,), default=[])
    
    dept_data = safe_query("""
        SELECT COALESCE(department, 'Unassigned') AS dept, COUNT(*) AS total,
               SUM(CASE WHEN probability > 0.6 THEN 1 ELSE 0 END) AS at_risk
        FROM predictions WHERE institution_id=%s
        GROUP BY department ORDER BY total DESC LIMIT 8
    """, (iid,), default=[])
    
    total_predictions = sum([int(risk_dist.get(k, 0) or 0) for k in ['critical','high','medium','low']])
    total_at_risk = int(risk_dist.get('critical') or 0) + int(risk_dist.get('high') or 0)
    
    return render_template('hr_types/print_quarterly_churn.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        risk_dist=risk_dist, top_risk=top_risk, dept_data=dept_data,
        total_predictions=total_predictions, total_at_risk=total_at_risk
    )


@app.route('/analyst/report/workforce-demographics/print')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_workforce_print():
    from datetime import datetime
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    total = safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND role='staff_member'", (iid,), one=True, default={'c': 0}).get('c', 0)
    
    gender = safe_query("""
        SELECT 
            SUM(CASE WHEN gender='male' THEN 1 ELSE 0 END) AS male,
            SUM(CASE WHEN gender='female' THEN 1 ELSE 0 END) AS female,
            SUM(CASE WHEN gender='other' OR gender IS NULL THEN 1 ELSE 0 END) AS other
        FROM users WHERE institution_id=%s AND role='staff_member'
    """, (iid,), one=True, default={'male': 0, 'female': 0, 'other': 0})
    
    tenure = safe_query("""
        SELECT 
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) < 1 THEN 1 ELSE 0 END) AS lt_1,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) BETWEEN 1 AND 2 THEN 1 ELSE 0 END) AS y_1_3,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) BETWEEN 3 AND 4 THEN 1 ELSE 0 END) AS y_3_5,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) BETWEEN 5 AND 9 THEN 1 ELSE 0 END) AS y_5_10,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) >= 10 THEN 1 ELSE 0 END) AS gt_10
        FROM users WHERE institution_id=%s AND hire_date IS NOT NULL
    """, (iid,), one=True, default={})
    
    dept_count = safe_query("""
        SELECT COALESCE(department, 'Unassigned') AS dept, COUNT(*) AS c
        FROM users WHERE institution_id=%s AND role='staff_member'
        GROUP BY department ORDER BY c DESC LIMIT 10
    """, (iid,), default=[])
    
    t = tenure or {}
    total_t = int(t.get('lt_1') or 0)+int(t.get('y_1_3') or 0)+int(t.get('y_3_5') or 0)+int(t.get('y_5_10') or 0)+int(t.get('gt_10') or 0)
    weighted = int(t.get('lt_1') or 0)*0.5+int(t.get('y_1_3') or 0)*2+int(t.get('y_3_5') or 0)*4+int(t.get('y_5_10') or 0)*7+int(t.get('gt_10') or 0)*12
    avg_tenure = round(weighted/total_t, 1) if total_t else 0
    
    return render_template('hr_types/print_workforce.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        total_employees=total, gender=gender, tenure=tenure,
        dept_count=dept_count, avg_tenure=avg_tenure
    )


@app.route('/analyst/report/engagement/print')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_engagement_print():
    from datetime import datetime
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    total_assess = safe_query("SELECT COUNT(*) AS c FROM employee_self_assessments WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0)
    
    avg_scores = safe_query("""
        SELECT AVG(js_score) AS js, AVG(wlb_score) AS wlb, AVG(mgr_score) AS mgr,
               AVG(cg_score) AS cg, AVG(cf_score) AS cf, AVG(em_score) AS em,
               AVG(overall_score) AS overall
        FROM employee_self_assessments WHERE institution_id=%s
    """, (iid,), one=True, default={})
    
    risk_dist = safe_query("""
        SELECT 
            SUM(CASE WHEN risk_level='critical' THEN 1 ELSE 0 END) AS critical,
            SUM(CASE WHEN risk_level='high' THEN 1 ELSE 0 END) AS high,
            SUM(CASE WHEN risk_level='medium' THEN 1 ELSE 0 END) AS medium,
            SUM(CASE WHEN risk_level='low' THEN 1 ELSE 0 END) AS low
        FROM employee_self_assessments WHERE institution_id=%s
    """, (iid,), one=True, default={})
    
    recent = safe_query("""
        SELECT a.overall_score, a.risk_level, a.created_at, u.full_name, u.department
        FROM employee_self_assessments a
        LEFT JOIN users u ON u.id = a.user_id
        WHERE a.institution_id=%s ORDER BY a.created_at DESC LIMIT 10
    """, (iid,), default=[])
    
    return render_template('hr_types/print_engagement.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        total_assessments=total_assess,
        avg_scores=avg_scores, risk_dist=risk_dist, recent=recent
    )


@app.route('/analyst/report/retention/print')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_retention_print():
    from datetime import datetime
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    total = safe_query("SELECT COUNT(*) AS c FROM intervention_history WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0)
    
    types_breakdown = safe_query("""
        SELECT intervention_type, COUNT(*) AS c, 
               AVG(impact_delta) AS avg_impact, AVG(cost_estimate) AS avg_cost
        FROM intervention_history WHERE institution_id=%s
        GROUP BY intervention_type ORDER BY c DESC
    """, (iid,), default=[])
    
    recent = safe_query("""
        SELECT intervention_type, description, applied_at,
               health_score_before, health_score_after, impact_delta, cost_estimate
        FROM intervention_history WHERE institution_id=%s ORDER BY applied_at DESC LIMIT 15
    """, (iid,), default=[])
    
    total_cost = safe_query("SELECT SUM(cost_estimate) AS s FROM intervention_history WHERE institution_id=%s", (iid,), one=True, default={'s': 0})
    avg_impact = safe_query("SELECT AVG(impact_delta) AS a FROM intervention_history WHERE institution_id=%s AND impact_delta IS NOT NULL", (iid,), one=True, default={'a': 0})
    
    return render_template('hr_types/print_retention.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        total_interventions=total, types_breakdown=types_breakdown, recent=recent,
        total_cost=float(total_cost.get('s') or 0),
        avg_impact=round(float(avg_impact.get('a') or 0), 1)
    )


@app.route('/analyst/report/department-snapshot/print')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_department_print():
    from datetime import datetime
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
    
    total_emps = sum([(d.get('employee_count') or 0) for d in departments])
    total_at_risk = sum([(d.get('at_risk_count') or 0) for d in departments])
    
    return render_template('hr_types/print_department.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        departments=departments,
        total_departments=len(departments),
        total_employees=total_emps,
        total_at_risk=total_at_risk
    )


@app.route('/analyst/report/executive/print')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_executive_print():
    from datetime import datetime
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    kpis = {
        'total_predictions': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0),
        'total_employees': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND role='staff_member'", (iid,), one=True, default={'c': 0}).get('c', 0),
        'departments': safe_query("SELECT COUNT(*) AS c FROM departments WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0),
        'assessments': safe_query("SELECT COUNT(*) AS c FROM employee_self_assessments WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0),
        'interventions': safe_query("SELECT COUNT(*) AS c FROM intervention_history WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0),
        'at_risk': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND probability > 0.6", (iid,), one=True, default={'c': 0}).get('c', 0),
    }
    churn_rate = round((kpis['at_risk'] / kpis['total_predictions'] * 100), 1) if kpis['total_predictions'] else 0
    
    risk_dist = safe_query("""
        SELECT 
            SUM(CASE WHEN risk_level='critical' THEN 1 ELSE 0 END) AS critical,
            SUM(CASE WHEN risk_level='high' THEN 1 ELSE 0 END) AS high,
            SUM(CASE WHEN risk_level='medium' THEN 1 ELSE 0 END) AS medium,
            SUM(CASE WHEN risk_level='low' THEN 1 ELSE 0 END) AS low
        FROM predictions WHERE institution_id=%s
    """, (iid,), one=True, default={})
    
    dept_health = safe_query("""
        SELECT COALESCE(department, 'Unassigned') AS dept, COUNT(*) AS total,
               SUM(CASE WHEN probability > 0.6 THEN 1 ELSE 0 END) AS at_risk
        FROM predictions WHERE institution_id=%s
        GROUP BY department ORDER BY total DESC LIMIT 6
    """, (iid,), default=[])
    
    return render_template('hr_types/print_executive.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        kpis=kpis, churn_rate=churn_rate,
        risk_dist=risk_dist, dept_health=dept_health
    )


# End Print Routes
'''

if '# End Print Routes' not in code:
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + PRINT_ROUTES + code[main_match.start():]
        print("   ✅ 6 print routes added")

try:
    ast.parse(code)
    with open('app.py', 'w') as f: f.write(code)
    print("   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"   ❌ {e}")
    shutil.copy(f'app.py.bak_print_{TS}', 'app.py')
    exit(1)

# ═══════════════════════════════════════════════════
# Step 2: Update interactive reports to open /print in new tab
# ═══════════════════════════════════════════════════
print("\n[2/3] Updating interactive reports to link to /print versions ...")

print_url_map = {
    'report_quarterly_churn.html': 'an_report_quarterly_churn_print',
    'report_workforce.html': 'an_report_workforce_print',
    'report_engagement.html': 'an_report_engagement_print',
    'report_retention.html': 'an_report_retention_print',
    'report_department.html': 'an_report_department_print',
    'report_executive.html': 'an_report_executive_print',
}

for tpl_name, print_route in print_url_map.items():
    path = f'templates/hr_types/{tpl_name}'
    if not os.path.exists(path):
        continue
    with open(path) as f: tpl = f.read()
    shutil.copy(path, f'{path}.bak_pdflink_{TS}')
    
    # Replace Export PDF button to open new tab
    # Find any export button variant and replace
    tpl = re.sub(
        r'<button id="pdfExportBtn"[^>]*onclick="[^"]*"[^>]*>[^<]*</button>',
        f'<a href="{{{{ url_for(\'{print_route}\') }}}}" target="_blank" class="rep-btn">📄 Export as PDF</a>',
        tpl
    )
    # Remove all html2pdf scripts and styles
    tpl = re.sub(
        r'<script src="https://cdnjs\.cloudflare\.com/ajax/libs/html2pdf\.js[^"]*"></script>\s*<script>.*?</script>',
        '',
        tpl,
        flags=re.DOTALL
    )
    tpl = re.sub(
        r'<style id="pdfExportStyles">.*?</style>',
        '',
        tpl,
        flags=re.DOTALL
    )
    
    with open(path, 'w') as f: f.write(tpl)
    print(f"   ✅ Updated link in: {tpl_name}")

print("\n" + "="*60)
print("✅ ROUTES + LINKS UPDATED")
print("="*60)
print("\n👉 Now run 02_PRINT_TEMPLATES.py to create the 6 print templates")
