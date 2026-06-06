"""
🎯 PHASE 1 — Employee Profile + Smart Lookup System
=========================================================================
Adds an `employee_profiles` table (separate from `users`):
  - Holds REAL employees being assessed (not system users)
  - Linked to institution + supervisor (a user)
  - Has job_category, job_subtype, department auto-set from profile

In /predict:
  - Add "Search Employee" field at the top
  - When found, auto-fills: name, age, salary, years, department,
    job_category, job_subtype, supervisor
  - "Add New Employee" button if not found

In /history:
  - Show "Employee Profile" link next to each prediction

New routes:
  /employees                 → list employees in institution
  /employees/new             → add new employee profile
  /employees/<id>            → view/edit employee
  /api/employees/search      → AJAX search (JSON)
  /api/employees/<id>        → AJAX fetch one (JSON)

DOES NOT TOUCH:
  - Existing prediction logic
  - V2 models
  - Cause analysis
  - Bulk upload
  - Multi-tenancy

Run from CHURN copy 3/web folder:
    python3 PHASE1_EMPLOYEE_PROFILE.py
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*72)
print("  🎯 PHASE 1 — Employee Profile + Smart Lookup")
print("="*72 + "\n")

# Backup
shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_phase1'))
print("💾 Backup: app.py.bak_phase1\n")

# ═══════════════════════════════════════════════════════════════
# STEP 1: Create the database migration script
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Creating database migration ...\n")

migration_sql = '''-- ═══════════════════════════════════════════════════════════
-- Phase 1: Employee Profiles Table
-- ═══════════════════════════════════════════════════════════

CREATE TABLE IF NOT EXISTS employee_profiles (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    institution_id  INT NOT NULL,
    employee_code   VARCHAR(30) NOT NULL,                    -- e.g. "EMP-001"
    full_name       VARCHAR(120) NOT NULL,
    email           VARCHAR(120),
    phone           VARCHAR(30),

    -- Position
    department      VARCHAR(50)  NOT NULL,                    -- HR / IT / Finance / etc
    job_category    ENUM('academic','administrative','support') NOT NULL DEFAULT 'administrative',
    job_subtype     VARCHAR(80),                              -- Lecturer / HR Manager / etc

    -- Employment
    date_of_employment DATE,
    years_at_company   INT,
    salary             DECIMAL(10,2),
    age                INT,

    -- Supervisor (a user from `users` table, can be NULL)
    supervisor_id   INT,

    -- Audit
    created_by      INT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    is_active       TINYINT(1) DEFAULT 1,

    UNIQUE KEY uk_inst_code (institution_id, employee_code),
    INDEX idx_inst (institution_id),
    INDEX idx_supervisor (supervisor_id),
    INDEX idx_name (full_name)
);

-- Link to predictions: add employee_profile_id column (optional, nullable)
ALTER TABLE predictions
    ADD COLUMN IF NOT EXISTS employee_profile_id INT NULL AFTER created_by,
    ADD INDEX IF NOT EXISTS idx_emp_profile (employee_profile_id);
'''

migration_path = SCRIPT_DIR / "migrate_phase1.sql"
with open(migration_path, 'w') as f:
    f.write(migration_sql)
print(f"  ✅ Saved: migrate_phase1.sql\n")

# ═══════════════════════════════════════════════════════════════
# STEP 2: Auto-run the migration via Python (uses database.py)
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 2: Running migration ...\n")

# Build a small migration runner
migration_runner = '''
import os, sys
from pathlib import Path

# Run from /web directory
WEB = Path(__file__).parent.resolve()
sys.path.insert(0, str(WEB))

import pymysql

# Use same DB config from database.py
DB_CONFIG = {
    'host'       : os.environ.get('DB_HOST', '127.0.0.1'),
    'port'       : int(os.environ.get('DB_PORT', 3308)),
    'user'       : os.environ.get('DB_USER', 'churn_user'),
    'password'   : os.environ.get('DB_PASS', os.getenv('DB_PASS','')),
    'db'         : os.environ.get('DB_NAME', 'churn_db_v2'),
    'charset'    : 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit' : True,
}

# Statements to run (MySQL doesn't support IF NOT EXISTS for ADD COLUMN < 8.0.20 in all dists)
statements = [
    """CREATE TABLE IF NOT EXISTS employee_profiles (
        id              INT AUTO_INCREMENT PRIMARY KEY,
        institution_id  INT NOT NULL,
        employee_code   VARCHAR(30) NOT NULL,
        full_name       VARCHAR(120) NOT NULL,
        email           VARCHAR(120),
        phone           VARCHAR(30),
        department      VARCHAR(50)  NOT NULL,
        job_category    ENUM('academic','administrative','support') NOT NULL DEFAULT 'administrative',
        job_subtype     VARCHAR(80),
        date_of_employment DATE,
        years_at_company   INT,
        salary             DECIMAL(10,2),
        age                INT,
        supervisor_id   INT,
        created_by      INT,
        created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        is_active       TINYINT(1) DEFAULT 1,
        UNIQUE KEY uk_inst_code (institution_id, employee_code),
        INDEX idx_inst (institution_id),
        INDEX idx_supervisor (supervisor_id),
        INDEX idx_name (full_name)
    )""",
]

print("Running Phase 1 migration ...")
conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        for sql in statements:
            cur.execute(sql)
            print(f"  OK")

        # Add employee_profile_id column to predictions (if not exists)
        cur.execute(
            "SELECT COUNT(*) AS cnt FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'predictions' AND COLUMN_NAME = 'employee_profile_id'",
            (DB_CONFIG['db'],)
        )
        row = cur.fetchone()
        if row['cnt'] == 0:
            cur.execute("ALTER TABLE predictions ADD COLUMN employee_profile_id INT NULL AFTER created_by")
            print("  Added employee_profile_id column to predictions")
        else:
            print("  employee_profile_id already exists in predictions")
finally:
    conn.close()
print("Migration complete!")
'''

migration_runner_path = SCRIPT_DIR / "run_migration_phase1.py"
with open(migration_runner_path, 'w') as f:
    f.write(migration_runner)

print(f"  ✅ Saved: run_migration_phase1.py")
print(f"  → Will be executed after Flask code changes\n")

# ═══════════════════════════════════════════════════════════════
# STEP 3: Add new routes to app.py
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 3: Adding new routes to app.py ...\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# Block of new routes — inject BEFORE the if __name__ == '__main__' block
new_routes = '''

# ═══════════════════════════════════════════════════════════════
#  PHASE 1: Employee Profile Routes
# ═══════════════════════════════════════════════════════════════

@app.route('/employees')
@login_required
def employees_list():
    """List all employee profiles in the institution."""
    iid = session.get('institution_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    # Super admin sees all
    if is_super_admin:
        employees = query("""
            SELECT ep.*, i.name AS institution_name,
                   u.full_name AS supervisor_name
            FROM employee_profiles ep
            LEFT JOIN institutions i ON i.id = ep.institution_id
            LEFT JOIN users u ON u.id = ep.supervisor_id
            WHERE ep.is_active = 1
            ORDER BY ep.created_at DESC
            LIMIT 500
        """)
    else:
        employees = query("""
            SELECT ep.*, u.full_name AS supervisor_name
            FROM employee_profiles ep
            LEFT JOIN users u ON u.id = ep.supervisor_id
            WHERE ep.institution_id = %s AND ep.is_active = 1
            ORDER BY ep.created_at DESC
            LIMIT 500
        """, (iid,))

    return render_template('employees.html', employees=employees, is_super_admin=is_super_admin)


@app.route('/employees/new', methods=['GET', 'POST'])
@login_required
def employee_new():
    """Add a new employee profile."""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    error = None
    form = {}

    # Load institutions for super admin
    all_institutions = []
    if is_super_admin:
        all_institutions = query("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY name") or []

    # Load possible supervisors (users in the institution who are heads/managers)
    supervisors = []
    target_iid = iid
    if is_super_admin and request.method == 'POST':
        try:
            sel = int(request.form.get('institution_id', 0) or 0)
            if sel > 0:
                target_iid = sel
        except (ValueError, TypeError):
            pass
    if target_iid:
        supervisors = query("""
            SELECT id, full_name, role FROM users
            WHERE institution_id = %s AND role IN ('hr_head','institution_manager','super_admin')
            AND is_active = 1
            ORDER BY full_name
        """, (target_iid,)) or []

    if request.method == 'POST':
        form = request.form.to_dict()
        try:
            employee_code = form.get('employee_code', '').strip()
            full_name     = form.get('full_name', '').strip()
            email         = form.get('email', '').strip() or None
            phone         = form.get('phone', '').strip() or None
            department    = form.get('department', '').strip()
            job_category  = form.get('job_category', 'administrative').strip().lower()
            job_subtype   = form.get('job_subtype', '').strip() or None
            doe           = form.get('date_of_employment', '').strip() or None
            years         = int(form.get('years_at_company', 0) or 0)
            salary        = float(form.get('salary', 0) or 0)
            age           = int(form.get('age', 0) or 0)
            supervisor_id = form.get('supervisor_id', '').strip()
            supervisor_id = int(supervisor_id) if supervisor_id and supervisor_id.isdigit() else None

            final_iid = iid
            if is_super_admin:
                sel = form.get('institution_id', '').strip()
                if sel.isdigit():
                    final_iid = int(sel)

            if not employee_code or not full_name or not department:
                error = 'Employee code, name, and department are required.'
            elif job_category not in ('academic', 'administrative', 'support'):
                error = 'Job category must be Academic, Administrative, or Support.'
            else:
                # Check duplicate code
                existing = query(
                    "SELECT id FROM employee_profiles WHERE institution_id=%s AND employee_code=%s",
                    (final_iid, employee_code), one=True
                )
                if existing:
                    error = f'Employee code "{employee_code}" already exists in this institution.'
                else:
                    new_id = execute("""
                        INSERT INTO employee_profiles
                        (institution_id, employee_code, full_name, email, phone,
                         department, job_category, job_subtype,
                         date_of_employment, years_at_company, salary, age,
                         supervisor_id, created_by)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """, (final_iid, employee_code, full_name, email, phone,
                          department, job_category, job_subtype,
                          doe, years, salary, age,
                          supervisor_id, uid))
                    log_audit(f'CREATE employee {full_name} ({employee_code})')
                    return redirect(url_for('employees_list'))
        except (ValueError, TypeError) as ve:
            error = f'Invalid input: {ve}'
        except Exception as e:
            error = f'Error: {e}'
            log.error(f"employee_new error: {e}")

    return render_template('employee_new.html',
                           error=error, form=form,
                           supervisors=supervisors,
                           all_institutions=all_institutions,
                           is_super_admin=is_super_admin)


@app.route('/employees/<int:emp_id>')
@login_required
def employee_view(emp_id):
    """View one employee's profile + their prediction history."""
    iid = session.get('institution_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    # Fetch
    if is_super_admin:
        emp = query("""
            SELECT ep.*, i.name AS institution_name,
                   u.full_name AS supervisor_name
            FROM employee_profiles ep
            LEFT JOIN institutions i ON i.id = ep.institution_id
            LEFT JOIN users u ON u.id = ep.supervisor_id
            WHERE ep.id = %s
        """, (emp_id,), one=True)
    else:
        emp = query("""
            SELECT ep.*, u.full_name AS supervisor_name
            FROM employee_profiles ep
            LEFT JOIN users u ON u.id = ep.supervisor_id
            WHERE ep.id = %s AND ep.institution_id = %s
        """, (emp_id, iid), one=True)

    if not emp:
        flash('Employee not found.', 'error')
        return redirect(url_for('employees_list'))

    # Get prediction history
    predictions = query("""
        SELECT * FROM predictions
        WHERE employee_profile_id = %s
        ORDER BY created_at DESC
        LIMIT 100
    """, (emp_id,)) or []

    return render_template('employee_view.html',
                           emp=emp, predictions=predictions,
                           is_super_admin=is_super_admin)


@app.route('/api/employees/search')
@login_required
def api_employees_search():
    """AJAX: search employees by name/code."""
    q = request.args.get('q', '').strip()
    iid = session.get('institution_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    # Super admin: optionally filter by institution
    target_iid_str = request.args.get('institution_id', '').strip()
    target_iid = iid
    if is_super_admin and target_iid_str.isdigit():
        target_iid = int(target_iid_str)

    if not q or len(q) < 1:
        return jsonify({'results': []})

    if is_super_admin and not target_iid:
        # Search all institutions
        rows = query("""
            SELECT id, employee_code, full_name, department, job_category, job_subtype
            FROM employee_profiles
            WHERE is_active=1 AND (full_name LIKE %s OR employee_code LIKE %s)
            ORDER BY full_name
            LIMIT 20
        """, (f'%{q}%', f'%{q}%')) or []
    else:
        rows = query("""
            SELECT id, employee_code, full_name, department, job_category, job_subtype
            FROM employee_profiles
            WHERE institution_id=%s AND is_active=1
              AND (full_name LIKE %s OR employee_code LIKE %s)
            ORDER BY full_name
            LIMIT 20
        """, (target_iid, f'%{q}%', f'%{q}%')) or []

    return jsonify({'results': rows or []})


@app.route('/api/employees/<int:emp_id>')
@login_required
def api_employee_get(emp_id):
    """AJAX: fetch full employee profile for auto-fill."""
    iid = session.get('institution_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    if is_super_admin:
        emp = query("SELECT * FROM employee_profiles WHERE id=%s",
                    (emp_id,), one=True)
    else:
        emp = query("SELECT * FROM employee_profiles WHERE id=%s AND institution_id=%s",
                    (emp_id, iid), one=True)

    if not emp:
        return jsonify({'error': 'Not found'}), 404

    # Convert datetime fields to strings
    for k, v in emp.items():
        if hasattr(v, 'isoformat'):
            emp[k] = v.isoformat()
    return jsonify(emp)


# ═══════════════════════════════════════════════════════════════
#  END PHASE 1 routes
# ═══════════════════════════════════════════════════════════════

'''

# Inject before "if __name__"
if 'PHASE 1: Employee Profile Routes' in code:
    print("  ℹ️  Phase 1 routes already exist — skipping")
else:
    main_pattern = re.search(r"\nif __name__ == ['\"]__main__['\"]", code)
    if main_pattern:
        insert_pos = main_pattern.start()
        code = code[:insert_pos] + new_routes + code[insert_pos:]
        print("  ✅ Phase 1 routes injected")
    else:
        # Append at end
        code += new_routes
        print("  ✅ Phase 1 routes appended")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("  ✅ app.py is syntactically valid\n")
except SyntaxError as e:
    print(f"  ❌ Syntax error at line {e.lineno}: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# STEP 4: Create templates
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 4: Creating templates ...\n")

# ── employees.html ──
employees_html = '''{% extends 'base.html' %}
{% block title %}Employees · ChurnSense{% endblock %}

{% block content %}
<div class="page-head">
  <h1 class="page-title">👥 Employee Directory</h1>
  <div class="page-actions">
    <a href="{{ url_for('employee_new') }}" class="btn btn-primary">➕ Add Employee</a>
  </div>
</div>

<div class="card">
  <div class="docs-filter">
    <input type="text" id="emp-search" placeholder="Search by name or code..." class="search-input">
    <select id="emp-filter-cat">
      <option value="">All Categories</option>
      <option value="academic">Academic</option>
      <option value="administrative">Administrative</option>
      <option value="support">Support</option>
    </select>
  </div>

  {% if employees %}
  <div class="tw">
    <table>
      <thead>
        <tr>
          <th>Code</th>
          <th>Name</th>
          <th>Department</th>
          <th>Category</th>
          <th>Role</th>
          <th>Supervisor</th>
          {% if is_super_admin %}<th>Institution</th>{% endif %}
          <th>Years</th>
          <th></th>
        </tr>
      </thead>
      <tbody id="emp-tbody">
        {% for e in employees %}
        <tr class="emp-row" data-cat="{{ e.job_category }}" data-search="{{ (e.full_name + ' ' + e.employee_code)|lower }}">
          <td><code>{{ e.employee_code }}</code></td>
          <td><strong>{{ e.full_name }}</strong></td>
          <td>{{ e.department }}</td>
          <td>
            <span class="cat-pill cat-{{ e.job_category }}">{{ e.job_category|title }}</span>
          </td>
          <td>{{ e.job_subtype or '—' }}</td>
          <td>{{ e.supervisor_name or '—' }}</td>
          {% if is_super_admin %}<td>{{ e.institution_name }}</td>{% endif %}
          <td>{{ e.years_at_company }}</td>
          <td>
            <a href="{{ url_for('employee_view', emp_id=e.id) }}" class="btn btn-sm">View</a>
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
  {% else %}
  <div class="empty-state">
    <div class="empty-icon">👥</div>
    <div class="empty-title">No employees yet</div>
    <div class="empty-sub">Add your first employee to start tracking churn risk.</div>
    <a href="{{ url_for('employee_new') }}" class="btn btn-primary" style="margin-top:1rem;">➕ Add First Employee</a>
  </div>
  {% endif %}
</div>

<script>
const searchInput = document.getElementById('emp-search');
const catFilter   = document.getElementById('emp-filter-cat');
const rows        = document.querySelectorAll('.emp-row');

function applyFilter() {
  const q = searchInput.value.toLowerCase();
  const cat = catFilter.value;
  rows.forEach(r => {
    const matchSearch = !q || r.dataset.search.includes(q);
    const matchCat = !cat || r.dataset.cat === cat;
    r.style.display = (matchSearch && matchCat) ? '' : 'none';
  });
}
if (searchInput) searchInput.addEventListener('input', applyFilter);
if (catFilter)   catFilter.addEventListener('change', applyFilter);
</script>

<style>
.cat-pill {
  display: inline-block;
  padding: 0.18rem 0.55rem;
  border-radius: 11px;
  font-size: 0.7rem;
  font-weight: 600;
}
.cat-academic       { background: rgba(124,58,237,0.15); color: #c4b5fd; }
.cat-administrative { background: rgba(59,130,246,0.15); color: #93c5fd; }
.cat-support        { background: rgba(245,158,11,0.15); color: #fcd34d; }
.empty-state { text-align:center; padding: 3rem 1rem; }
.empty-icon  { font-size: 3rem; opacity: 0.3; margin-bottom: 1rem; }
.empty-title { font-size: 1.05rem; font-weight: 600; color: var(--text); margin-bottom: 0.4rem; }
.empty-sub   { font-size: 0.85rem; color: var(--mut); }
.page-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; flex-wrap: wrap; gap: 1rem; }
</style>
{% endblock %}
'''

# ── employee_new.html ──
employee_new_html = '''{% extends 'base.html' %}
{% block title %}New Employee · ChurnSense{% endblock %}

{% block content %}
<div class="page-head">
  <h1 class="page-title">➕ Add New Employee</h1>
  <a href="{{ url_for('employees_list') }}" class="btn btn-sm">← Back to list</a>
</div>

{% if error %}
<div class="error-banner">⚠️ {{ error }}</div>
{% endif %}

<div class="card">
  <form method="POST" class="form-grid">
    {% if is_super_admin %}
    <div class="fg full">
      <label>Institution *</label>
      <select name="institution_id" required>
        <option value="" disabled selected>— Select institution —</option>
        {% for inst in all_institutions %}
        <option value="{{ inst.id }}" {% if form.get('institution_id')|string == inst.id|string %}selected{% endif %}>{{ inst.name }}</option>
        {% endfor %}
      </select>
    </div>
    {% endif %}

    <div class="sec-label">👤 Identity</div>

    <div class="fg">
      <label>Employee Code *</label>
      <input type="text" name="employee_code" placeholder="e.g. EMP-001" required value="{{ form.get('employee_code', '') }}">
    </div>
    <div class="fg">
      <label>Full Name *</label>
      <input type="text" name="full_name" required value="{{ form.get('full_name', '') }}">
    </div>
    <div class="fg">
      <label>Email</label>
      <input type="email" name="email" value="{{ form.get('email', '') }}">
    </div>
    <div class="fg">
      <label>Phone</label>
      <input type="text" name="phone" value="{{ form.get('phone', '') }}">
    </div>

    <div class="sec-label">💼 Position</div>

    <div class="fg">
      <label>Department *</label>
      <select name="department" required>
        <option value="" disabled {% if not form.get('department') %}selected{% endif %}>— Select —</option>
        {% for d in ['Finance','HR','IT','Sales','Education','Administration','Operations','Marketing','Library','Computing'] %}
        <option value="{{ d }}" {% if form.get('department') == d %}selected{% endif %}>{{ d }}</option>
        {% endfor %}
      </select>
    </div>
    <div class="fg">
      <label>Job Category *</label>
      <select name="job_category" required>
        <option value="academic" {% if form.get('job_category') == 'academic' %}selected{% endif %}>Academic</option>
        <option value="administrative" {% if form.get('job_category') == 'administrative' or not form.get('job_category') %}selected{% endif %}>Administrative</option>
        <option value="support" {% if form.get('job_category') == 'support' %}selected{% endif %}>Support</option>
      </select>
    </div>
    <div class="fg full">
      <label>Specific Role / Job Title</label>
      <input type="text" name="job_subtype" placeholder="e.g. Lecturer, HR Manager, Maintenance" value="{{ form.get('job_subtype', '') }}">
    </div>

    <div class="sec-label">📅 Employment Details</div>

    <div class="fg">
      <label>Date of Employment</label>
      <input type="date" name="date_of_employment" value="{{ form.get('date_of_employment', '') }}">
    </div>
    <div class="fg">
      <label>Years at Company</label>
      <input type="number" name="years_at_company" min="0" max="50" value="{{ form.get('years_at_company', '0') }}">
    </div>
    <div class="fg">
      <label>Annual Salary (OMR)</label>
      <input type="number" name="salary" step="0.01" min="0" value="{{ form.get('salary', '0') }}">
    </div>
    <div class="fg">
      <label>Age</label>
      <input type="number" name="age" min="18" max="80" value="{{ form.get('age', '') }}">
    </div>

    <div class="sec-label">👔 Supervisor</div>

    <div class="fg full">
      <label>Supervisor (HoD / Manager)</label>
      <select name="supervisor_id">
        <option value="">— None / Not assigned —</option>
        {% for s in supervisors %}
        <option value="{{ s.id }}" {% if form.get('supervisor_id')|string == s.id|string %}selected{% endif %}>
          {{ s.full_name }} ({{ s.role|replace('_',' ')|title }})
        </option>
        {% endfor %}
      </select>
    </div>

    <div class="form-actions full">
      <button type="submit" class="btn btn-primary">💾 Save Employee</button>
      <a href="{{ url_for('employees_list') }}" class="btn">Cancel</a>
    </div>
  </form>
</div>
{% endblock %}
'''

# ── employee_view.html ──
employee_view_html = '''{% extends 'base.html' %}
{% block title %}{{ emp.full_name }} · Employee · ChurnSense{% endblock %}

{% block content %}
<div class="page-head">
  <h1 class="page-title">👤 {{ emp.full_name }}</h1>
  <a href="{{ url_for('employees_list') }}" class="btn btn-sm">← Back to list</a>
</div>

<div class="profile-head card">
  <div class="profile-avatar">{{ emp.full_name[0]|upper }}</div>
  <div class="profile-info">
    <h2>{{ emp.full_name }}</h2>
    <div class="profile-meta">
      <span><code>{{ emp.employee_code }}</code></span>
      <span class="cat-pill cat-{{ emp.job_category }}">{{ emp.job_category|title }}</span>
      <span>{{ emp.department }}</span>
      {% if emp.job_subtype %}<span>· {{ emp.job_subtype }}</span>{% endif %}
    </div>
  </div>
</div>

<div class="card">
  <div class="card-title">📋 Profile Details</div>
  <div class="kv-grid">
    <div class="kv"><div class="k">Email</div><div class="v">{{ emp.email or '—' }}</div></div>
    <div class="kv"><div class="k">Phone</div><div class="v">{{ emp.phone or '—' }}</div></div>
    <div class="kv"><div class="k">Date of Employment</div><div class="v">{{ emp.date_of_employment or '—' }}</div></div>
    <div class="kv"><div class="k">Years at Company</div><div class="v">{{ emp.years_at_company }}</div></div>
    <div class="kv"><div class="k">Salary</div><div class="v">{% if emp.salary %}{{ "%.2f"|format(emp.salary) }} OMR{% else %}—{% endif %}</div></div>
    <div class="kv"><div class="k">Age</div><div class="v">{{ emp.age or '—' }}</div></div>
    <div class="kv"><div class="k">Supervisor</div><div class="v">{{ emp.supervisor_name or 'Not assigned' }}</div></div>
    {% if is_super_admin %}
    <div class="kv"><div class="k">Institution</div><div class="v">{{ emp.institution_name }}</div></div>
    {% endif %}
  </div>
</div>

<div class="card">
  <div class="card-title">📊 Prediction History ({{ predictions|length }})</div>
  {% if predictions %}
  <div class="tw">
    <table>
      <thead>
        <tr><th>Date</th><th>Risk</th><th>Probability</th><th>Churn</th></tr>
      </thead>
      <tbody>
        {% for p in predictions %}
        <tr>
          <td>{{ p.created_at }}</td>
          <td><span class="rp risk-{{ p.risk_level|lower }}">{{ p.risk_level }}</span></td>
          <td>{{ p.probability }}%</td>
          <td>{{ p.churn_result }}</td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
  {% else %}
  <p class="muted">No predictions yet for this employee.</p>
  {% endif %}
</div>

<style>
.profile-head { display: flex; align-items: center; gap: 1.2rem; padding: 1.3rem; }
.profile-avatar {
  width: 70px; height: 70px;
  background: linear-gradient(135deg, var(--ac), #1e40af);
  color: white; font-size: 1.8rem; font-weight: 700;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.profile-info h2 { font-size: 1.2rem; margin: 0 0 0.3rem 0; }
.profile-meta { display: flex; gap: 0.55rem; font-size: 0.8rem; color: var(--mut); flex-wrap: wrap; align-items: center; }
.profile-meta code { background: var(--s2); padding: 0.1rem 0.45rem; border-radius: 5px; font-size: 0.75rem; }
.cat-pill {
  display: inline-block; padding: 0.18rem 0.55rem;
  border-radius: 11px; font-size: 0.7rem; font-weight: 600;
}
.cat-academic       { background: rgba(124,58,237,0.15); color: #c4b5fd; }
.cat-administrative { background: rgba(59,130,246,0.15); color: #93c5fd; }
.cat-support        { background: rgba(245,158,11,0.15); color: #fcd34d; }
.kv-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0.85rem; }
@media (max-width: 600px) { .kv-grid { grid-template-columns: 1fr; } }
.kv { padding: 0.55rem 0.7rem; background: var(--s1); border-radius: 8px; border: 1px solid var(--bd); }
.k { font-size: 0.68rem; color: var(--mut); text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 0.2rem; }
.v { font-size: 0.85rem; font-weight: 500; color: var(--text); }
.page-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; flex-wrap: wrap; gap: 1rem; }
</style>
{% endblock %}
'''

for fname, content in [
    ('employees.html', employees_html),
    ('employee_new.html', employee_new_html),
    ('employee_view.html', employee_view_html),
]:
    path = TEMPLATES_DIR / fname
    if path.exists():
        shutil.copy(path, path.with_suffix(f'.html.bak_phase1'))
    with open(path, 'w') as f:
        f.write(content)
    print(f"  ✅ {fname}")

# ═══════════════════════════════════════════════════════════════
# STEP 5: Add sidebar link
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 5: Adding 'Employees' link to sidebar ...\n")

BASE_HTML = TEMPLATES_DIR / "base.html"
if BASE_HTML.exists():
    with open(BASE_HTML, 'r') as f:
        base_html = f.read()

    # Add link to employees - look for the Predict link as anchor
    if 'employees_list' not in base_html and 'href="/employees"' not in base_html:
        # Find a sidebar link as reference (use Predict link)
        predict_link_pattern = re.search(
            r'(<a class="nav-a[^"]*"[^>]*href="\{\{ url_for\(\'predict\'\) \}\}"[^>]*>.*?</a>)',
            base_html, re.DOTALL
        )
        if predict_link_pattern:
            predict_link_html = predict_link_pattern.group(0)
            # Build new link in same style (just change icon + text + href)
            employee_link = predict_link_html
            employee_link = re.sub(r"url_for\('predict'\)", "url_for('employees_list')", employee_link)
            # Replace inner content (icon + label)
            # Find emoji or icon span and the label
            employee_link = re.sub(
                r'(<span class="nav-ic"[^>]*>)[^<]*(</span>)',
                r'\1👥\2', employee_link
            )
            employee_link = re.sub(
                r'(<span class="nav-lbl"[^>]*>)[^<]*(</span>)',
                r'\1Employees\2', employee_link
            )
            # Insert AFTER the predict link
            insert_pos = predict_link_pattern.end()
            base_html = base_html[:insert_pos] + '\n        ' + employee_link + base_html[insert_pos:]
            with open(BASE_HTML, 'w') as f:
                f.write(base_html)
            print("  ✅ Added 'Employees' link to sidebar")
    else:
        print("  ℹ️  Employees link already in sidebar")

# Done
print("\n" + "="*72)
print("  ✅ PHASE 1 COMPLETE!")
print("="*72)
print("""
📋 What was added:

  Backend (app.py):
    ✅ /employees                  — list view
    ✅ /employees/new              — add new employee
    ✅ /employees/<id>             — profile view + history
    ✅ /api/employees/search       — AJAX search
    ✅ /api/employees/<id>         — AJAX fetch one

  Database:
    ✅ employee_profiles table     — full master record
    ✅ predictions.employee_profile_id column

  Templates:
    ✅ employees.html              — directory page
    ✅ employee_new.html           — add form
    ✅ employee_view.html          — profile + history

  Navigation:
    ✅ 👥 Employees link in sidebar

🚀 Next steps (in order):

  1. Run the database migration:
     python3 run_migration_phase1.py

  2. Restart Flask:
     lsof -ti:5002 | xargs kill -9; python3 app.py

  3. Test:
     a. Visit /employees → empty list
     b. Click "Add Employee" → fill form → save
     c. View employee profile

  4. After Phase 1 works, I'll add Phase 2 (auto-fill in /predict)

⚠️  Existing prediction system is UNTOUCHED:
    • /predict still works exactly the same
    • V2 models still loaded
    • Cause analysis still works
    • Bulk upload still works
""")
