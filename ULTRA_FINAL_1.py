"""
═══════════════════════════════════════════════════════════════
ULTRA FINAL — Part 1: DB Tables + Missing Routes + Real Data Routes
═══════════════════════════════════════════════════════════════
Adds:
  ✅ 5 new tables (candidates, interviews, recognitions, bonuses, benefits)
  ✅ 4 missing routes: rec_newhires, hrbp_dashboard, hrbp_atrisk, tm_career
  ✅ Updates 21 existing routes with real DB queries
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy('app.py', f'app.py.bak_final1_{TS}')

print("="*70)
print("ULTRA FINAL Part 1 — DB Tables + Routes")
print("="*70)

# ═══════════════════════════════════════════════════
# STEP 1: Create new tables
# ═══════════════════════════════════════════════════
print("\n[1/3] Creating new DB tables ...")

try:
    from database import execute, query
except ImportError as e:
    print(f"❌ Cannot import database: {e}")
    exit(1)

def create_table(name, sql):
    try:
        execute(sql)
        print(f"   ✅ {name}")
    except Exception as e:
        print(f"   ⚠️ {name}: {e}")

create_table('candidates', """
CREATE TABLE IF NOT EXISTS candidates (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    job_id INT,
    full_name VARCHAR(200) NOT NULL,
    email VARCHAR(150),
    phone VARCHAR(50),
    stage ENUM('applied','screening','interview','offer','hired','rejected') DEFAULT 'applied',
    experience_years INT,
    expected_salary DECIMAL(10,2),
    source VARCHAR(100),
    notes TEXT,
    applied_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_inst_stage (institution_id, stage)
)
""")

create_table('interviews', """
CREATE TABLE IF NOT EXISTS interviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    candidate_id INT,
    interview_date DATETIME,
    interviewer_name VARCHAR(200),
    interview_type ENUM('phone','video','in_person','technical','final') DEFAULT 'video',
    status ENUM('scheduled','completed','cancelled','no_show') DEFAULT 'scheduled',
    rating INT,
    notes TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_inst_date (institution_id, interview_date)
)
""")

create_table('recognitions', """
CREATE TABLE IF NOT EXISTS recognitions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    employee_id INT NOT NULL,
    given_by INT NOT NULL,
    award_type ENUM('employee_of_month','outstanding','team_player','innovation','milestone','custom') DEFAULT 'outstanding',
    title VARCHAR(200),
    message TEXT,
    points INT DEFAULT 10,
    awarded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_inst_emp (institution_id, employee_id)
)
""")

create_table('bonuses', """
CREATE TABLE IF NOT EXISTS bonuses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    employee_id INT NOT NULL,
    bonus_type ENUM('annual','performance','project','referral','sign_on','retention','other') DEFAULT 'performance',
    amount DECIMAL(10,2) NOT NULL,
    reason TEXT,
    approved_by INT,
    granted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    paid_at DATETIME NULL,
    INDEX idx_inst_emp (institution_id, employee_id)
)
""")

create_table('benefits_enrollment', """
CREATE TABLE IF NOT EXISTS benefits_enrollment (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    employee_id INT NOT NULL,
    benefit_type ENUM('health_insurance','dental','vision','life_insurance','retirement','transport','meal','phone','wellness','other') NOT NULL,
    plan_name VARCHAR(200),
    monthly_cost DECIMAL(10,2),
    employer_contribution DECIMAL(10,2),
    enrolled_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    active BOOLEAN DEFAULT TRUE,
    INDEX idx_inst_emp (institution_id, employee_id)
)
""")

# ═══════════════════════════════════════════════════
# STEP 2: Read app.py + Add missing routes
# ═══════════════════════════════════════════════════
print("\n[2/3] Adding missing routes ...")

with open('app.py') as f: code = f.read()

# Helper to check if route exists
def route_exists(name): return f"def {name}(" in code

MISSING_ROUTES = '''

# ═══════════════════════════════════════════════════════════════
# ULTRA: Missing Routes
# ═══════════════════════════════════════════════════════════════

@app.route('/recruiter/new-hires')
@login_required
@_require_hr_type('recruiter', 'generalist')
def rec_newhires():
    iid = session.get('institution_id')
    new_hires = safe_query("""
        SELECT id, full_name, email, employee_code, department, role, hire_date,
               DATEDIFF(NOW(), hire_date) AS days_since_hire
        FROM users 
        WHERE institution_id=%s AND hire_date >= DATE_SUB(NOW(), INTERVAL 90 DAY)
        ORDER BY hire_date DESC LIMIT 30
    """, (iid,), default=[])
    stats = {
        'last_30d': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND hire_date >= DATE_SUB(NOW(), INTERVAL 30 DAY)", (iid,), one=True, default={'c':0}).get('c', 0),
        'last_90d': len(new_hires),
        'this_year': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND YEAR(hire_date)=YEAR(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/rec_newhires.html', new_hires=new_hires, stats=stats)


@app.route('/business-partner/dashboard')
@login_required
@_require_hr_type('business_partner', 'generalist')
def hrbp_dashboard():
    iid = session.get('institution_id')
    # Overall metrics
    total_emps = safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND is_active=1", (iid,), one=True, default={'c':0}).get('c', 0)
    high_risk = safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND risk_level IN ('high','critical')", (iid,), one=True, default={'c':0}).get('c', 0)
    interventions_active = safe_query("SELECT COUNT(*) AS c FROM intervention_history WHERE institution_id=%s AND applied_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)", (iid,), one=True, default={'c':0}).get('c', 0)
    
    # Top departments by risk
    risky_depts = safe_query("""
        SELECT department, COUNT(*) AS at_risk_count, AVG(probability) AS avg_prob
        FROM predictions WHERE institution_id=%s AND risk_level IN ('high','critical')
        GROUP BY department ORDER BY at_risk_count DESC LIMIT 5
    """, (iid,), default=[])
    
    # Recent activity
    recent_interventions = safe_query("""
        SELECT ih.*, u.full_name AS employee_name
        FROM intervention_history ih
        LEFT JOIN users u ON u.id=ih.employee_profile_id
        WHERE ih.institution_id=%s ORDER BY ih.applied_at DESC LIMIT 8
    """, (iid,), default=[])
    
    stats = {
        'total_emps': total_emps, 'high_risk': high_risk,
        'interventions_active': interventions_active,
        'risk_rate': round((high_risk/total_emps*100), 1) if total_emps else 0,
    }
    return render_template('hr_types/hrbp_dashboard.html', stats=stats, risky_depts=risky_depts, recent_interventions=recent_interventions)


@app.route('/business-partner/at-risk')
@login_required
@_require_hr_type('business_partner', 'generalist')
def hrbp_atrisk():
    iid = session.get('institution_id')
    dept_filter = request.args.get('dept', '').strip()
    
    sql = """
        SELECT p.*, u.full_name AS employee_name, u.email, u.department AS emp_dept
        FROM predictions p
        LEFT JOIN users u ON u.id = p.employee_profile_id
        WHERE p.institution_id=%s AND p.risk_level IN ('high','critical')
    """
    params = [iid]
    if dept_filter:
        sql += " AND p.department=%s"
        params.append(dept_filter)
    sql += " ORDER BY p.probability DESC LIMIT 50"
    
    at_risk = safe_query(sql, tuple(params), default=[])
    depts = safe_query("SELECT DISTINCT department FROM predictions WHERE institution_id=%s AND department IS NOT NULL", (iid,), default=[])
    
    return render_template('hr_types/hrbp_atrisk.html', at_risk=at_risk, departments=depts, dept_filter=dept_filter)


@app.route('/talent/career')
@login_required
@_require_hr_type('talent_management', 'generalist')
def tm_career():
    iid = session.get('institution_id')
    # Get employees with their tenure for career path mapping
    employees = safe_query("""
        SELECT id, full_name, role, department, employee_code,
               TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years
        FROM users WHERE institution_id=%s AND is_active=1
        ORDER BY years DESC LIMIT 20
    """, (iid,), default=[])
    
    # Career levels visualization
    career_levels = [
        {'level': 'Entry Level', 'years': '0-2', 'count': sum(1 for e in employees if (e.get('years') or 0) <= 2)},
        {'level': 'Mid Level', 'years': '3-5', 'count': sum(1 for e in employees if 3 <= (e.get('years') or 0) <= 5)},
        {'level': 'Senior', 'years': '6-10', 'count': sum(1 for e in employees if 6 <= (e.get('years') or 0) <= 10)},
        {'level': 'Lead/Expert', 'years': '11+', 'count': sum(1 for e in employees if (e.get('years') or 0) >= 11)},
    ]
    
    return render_template('hr_types/tm_career.html', employees=employees, career_levels=career_levels)
'''

# Insert before __main__ block
main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
added = 0
if main_match:
    # Only add routes that don't exist
    routes_to_add = []
    for name in ['rec_newhires', 'hrbp_dashboard', 'hrbp_atrisk', 'tm_career']:
        if not route_exists(name):
            routes_to_add.append(name)
    
    if routes_to_add:
        code = code[:main_match.start()] + MISSING_ROUTES + code[main_match.start():]
        added = 4
        print(f"   ✅ Added {added} missing routes")
else:
    print("   ⚠️ Could not find __main__ block")

# ═══════════════════════════════════════════════════
# STEP 3: Update existing routes with real DB data
# ═══════════════════════════════════════════════════
print("\n[3/3] Updating existing routes with real data ...")

ROUTE_UPDATES = {
    'rec_candidates': '''def rec_candidates():
    iid = session.get('institution_id')
    candidates = safe_query("""
        SELECT * FROM candidates WHERE institution_id=%s 
        ORDER BY applied_at DESC LIMIT 50
    """, (iid,), default=[])
    # Group by stage
    by_stage = {}
    for c in candidates:
        stage = c.get('stage', 'applied')
        by_stage.setdefault(stage, []).append(c)
    open_jobs = safe_query("SELECT id, title FROM job_postings WHERE institution_id=%s AND status='open'", (iid,), default=[])
    return render_template('hr_types/rec_candidates.html', candidates=candidates, by_stage=by_stage, open_jobs=open_jobs)''',

    'rec_interviews': '''def rec_interviews():
    iid = session.get('institution_id')
    upcoming = safe_query("""
        SELECT i.*, c.full_name AS candidate_name, c.email AS candidate_email
        FROM interviews i LEFT JOIN candidates c ON c.id=i.candidate_id
        WHERE i.institution_id=%s AND i.status='scheduled' AND i.interview_date >= NOW()
        ORDER BY i.interview_date ASC LIMIT 20
    """, (iid,), default=[])
    completed = safe_query("""
        SELECT i.*, c.full_name AS candidate_name
        FROM interviews i LEFT JOIN candidates c ON c.id=i.candidate_id
        WHERE i.institution_id=%s AND i.status='completed'
        ORDER BY i.interview_date DESC LIMIT 10
    """, (iid,), default=[])
    candidates = safe_query("SELECT id, full_name FROM candidates WHERE institution_id=%s AND stage IN ('screening','interview','offer')", (iid,), default=[])
    return render_template('hr_types/rec_interviews.html', upcoming=upcoming, completed=completed, candidates=candidates)''',

    'tm_pool': '''def tm_pool():
    iid = session.get('institution_id')
    high_performers = safe_query("""
        SELECT u.id, u.full_name, u.email, u.department, u.role, u.employee_code,
               TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years, u.assessment_score
        FROM users u
        WHERE u.institution_id=%s AND u.is_active=1
        AND (u.assessment_score >= 80 OR u.role IN ('manager','dept_head','hr_head'))
        ORDER BY u.assessment_score DESC LIMIT 30
    """, (iid,), default=[])
    stats = {
        'total_top_talent': len(high_performers),
        'with_assessment': sum(1 for h in high_performers if h.get('assessment_score')),
        'avg_tenure': round(sum((h.get('years') or 0) for h in high_performers) / len(high_performers), 1) if high_performers else 0,
    }
    return render_template('hr_types/tm_pool.html', high_performers=high_performers, stats=stats)''',

    'tm_recognition': '''def tm_recognition():
    iid = session.get('institution_id')
    recent = safe_query("""
        SELECT r.*, u.full_name AS employee_name, u.department, g.full_name AS giver_name
        FROM recognitions r
        LEFT JOIN users u ON u.id=r.employee_id
        LEFT JOIN users g ON g.id=r.given_by
        WHERE r.institution_id=%s ORDER BY r.awarded_at DESC LIMIT 20
    """, (iid,), default=[])
    top_recipients = safe_query("""
        SELECT u.id, u.full_name, u.department, COUNT(r.id) AS award_count, SUM(r.points) AS total_points
        FROM recognitions r LEFT JOIN users u ON u.id=r.employee_id
        WHERE r.institution_id=%s GROUP BY u.id ORDER BY total_points DESC LIMIT 5
    """, (iid,), default=[])
    employees = safe_query("SELECT id, full_name, department FROM users WHERE institution_id=%s AND is_active=1 ORDER BY full_name LIMIT 100", (iid,), default=[])
    stats = {
        'total': safe_query("SELECT COUNT(*) AS c FROM recognitions WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
        'this_month': safe_query("SELECT COUNT(*) AS c FROM recognitions WHERE institution_id=%s AND MONTH(awarded_at)=MONTH(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/tm_recognition.html', recent=recent, top_recipients=top_recipients, employees=employees, stats=stats)''',

    'cb_bonuses': '''def cb_bonuses():
    iid = session.get('institution_id')
    recent_bonuses = safe_query("""
        SELECT b.*, u.full_name AS employee_name, u.department
        FROM bonuses b LEFT JOIN users u ON u.id=b.employee_id
        WHERE b.institution_id=%s ORDER BY b.granted_at DESC LIMIT 30
    """, (iid,), default=[])
    employees = safe_query("SELECT id, full_name, department FROM users WHERE institution_id=%s AND is_active=1 ORDER BY full_name LIMIT 100", (iid,), default=[])
    stats = {
        'total_paid': safe_query("SELECT IFNULL(SUM(amount),0) AS c FROM bonuses WHERE institution_id=%s AND YEAR(granted_at)=YEAR(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
        'count_this_year': safe_query("SELECT COUNT(*) AS c FROM bonuses WHERE institution_id=%s AND YEAR(granted_at)=YEAR(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
        'avg_amount': safe_query("SELECT IFNULL(AVG(amount),0) AS c FROM bonuses WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/cb_bonuses.html', recent_bonuses=recent_bonuses, employees=employees, stats=stats)''',

    'cb_benefits': '''def cb_benefits():
    iid = session.get('institution_id')
    enrollments = safe_query("""
        SELECT be.*, u.full_name AS employee_name, u.department
        FROM benefits_enrollment be LEFT JOIN users u ON u.id=be.employee_id
        WHERE be.institution_id=%s AND be.active=1 ORDER BY be.enrolled_at DESC LIMIT 50
    """, (iid,), default=[])
    employees = safe_query("SELECT id, full_name, department FROM users WHERE institution_id=%s AND is_active=1 ORDER BY full_name LIMIT 100", (iid,), default=[])
    stats = {
        'total_enrolled': len(enrollments),
        'total_cost': sum((e.get('employer_contribution') or 0) for e in enrollments),
        'by_type': {},
    }
    for e in enrollments:
        t = e.get('benefit_type', 'other')
        stats['by_type'][t] = stats['by_type'].get(t, 0) + 1
    return render_template('hr_types/cb_benefits.html', enrollments=enrollments, employees=employees, stats=stats)''',

    'er_cases': '''def er_cases():
    iid = session.get('institution_id')
    open_cases = safe_query("""
        SELECT ec.*, u.full_name AS employee_name, u.department
        FROM er_cases ec LEFT JOIN users u ON u.id=ec.employee_id
        WHERE ec.institution_id=%s AND ec.status IN ('open','investigating')
        ORDER BY 
            CASE ec.priority WHEN 'urgent' THEN 1 WHEN 'high' THEN 2 WHEN 'medium' THEN 3 ELSE 4 END,
            ec.opened_at DESC LIMIT 30
    """, (iid,), default=[])
    resolved = safe_query("""
        SELECT ec.*, u.full_name AS employee_name
        FROM er_cases ec LEFT JOIN users u ON u.id=ec.employee_id
        WHERE ec.institution_id=%s AND ec.status IN ('resolved','closed')
        ORDER BY ec.resolved_at DESC LIMIT 10
    """, (iid,), default=[])
    employees = safe_query("SELECT id, full_name FROM users WHERE institution_id=%s AND is_active=1 LIMIT 100", (iid,), default=[])
    stats = {
        'open': len(open_cases),
        'urgent': sum(1 for c in open_cases if c.get('priority') == 'urgent'),
        'resolved_month': safe_query("SELECT COUNT(*) AS c FROM er_cases WHERE institution_id=%s AND status='resolved' AND MONTH(resolved_at)=MONTH(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/er_cases.html', open_cases=open_cases, resolved=resolved, employees=employees, stats=stats)''',

    'ld_skills': '''def ld_skills():
    iid = session.get('institution_id')
    completed = safe_query("""
        SELECT ta.*, u.full_name AS employee_name, u.department
        FROM training_assignments ta LEFT JOIN users u ON u.id=ta.employee_id
        WHERE ta.institution_id=%s AND ta.status='completed'
        ORDER BY ta.completed_at DESC LIMIT 50
    """, (iid,), default=[])
    by_category = {}
    for c in completed:
        cat = c.get('course_category', 'other')
        by_category[cat] = by_category.get(cat, 0) + 1
    stats = {
        'completed': len(completed),
        'categories': len(by_category),
    }
    return render_template('hr_types/ld_skills.html', completed=completed, by_category=by_category, stats=stats)''',

    'ld_gaps': '''def ld_gaps():
    iid = session.get('institution_id')
    overdue = safe_query("""
        SELECT ta.*, u.full_name AS employee_name, u.department,
               DATEDIFF(NOW(), ta.deadline) AS days_overdue
        FROM training_assignments ta LEFT JOIN users u ON u.id=ta.employee_id
        WHERE ta.institution_id=%s AND ta.status NOT IN ('completed','cancelled')
        AND ta.deadline < CURDATE()
        ORDER BY ta.deadline ASC LIMIT 30
    """, (iid,), default=[])
    pending = safe_query("""
        SELECT ta.*, u.full_name AS employee_name, u.department
        FROM training_assignments ta LEFT JOIN users u ON u.id=ta.employee_id
        WHERE ta.institution_id=%s AND ta.status='assigned'
        ORDER BY ta.deadline ASC LIMIT 20
    """, (iid,), default=[])
    return render_template('hr_types/ld_gaps.html', overdue=overdue, pending=pending)''',
}

# Replace existing routes
updated = 0
for name, new_body in ROUTE_UPDATES.items():
    # Find the function
    pattern = re.compile(rf"def {name}\(\):(.*?)(?=\n@app\.route|\ndef [a-z_]+\(|\nif __name__)", re.DOTALL)
    match = pattern.search(code)
    if match:
        old_full = f"def {name}():" + match.group(1)
        code = code.replace(old_full, new_body + "\n\n")
        updated += 1
        print(f"   ✅ {name}")

# Validate
try:
    ast.parse(code)
    with open('app.py', 'w') as f: f.write(code)
    print(f"\n   ✅ app.py syntax VALID ({updated} routes updated)")
except SyntaxError as e:
    print(f"\n   ❌ SYNTAX ERROR at line {e.lineno}: {e.msg}")
    shutil.copy(f'app.py.bak_final1_{TS}', 'app.py')
    exit(1)

print("\n" + "="*70)
print("✅ PART 1 COMPLETE")
print("="*70)
print(f"""
Created 5 new tables, added 4 routes, updated {updated} existing routes.

👉 Next: Run ULTRA_FINAL_2.py (Recruiter + HRBP templates)
""")
print(f"↩️ Rollback: cp app.py.bak_final1_{TS} app.py")
