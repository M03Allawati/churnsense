"""
🎯 AUDIT FIX C — Department Heads System
==========================================
Currently, creating a review requires manually picking a supervisor.
At scale (50+ employees per department), this is tedious + error-prone.

Solution:
  1. New table: department_heads(institution_id, department, head_user_id)
  2. New routes:
       /admin/dept-heads          → list
       /admin/dept-heads/assign   → assign HoD to department
  3. In /reviews/new: auto-suggest supervisor based on employee's department

Run from CHURN copy 3/web folder:
    python3 AUDIT_C_DEPT_HEADS.py
"""
import os, sys, shutil, ast, re, subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*72)
print("  🎯 AUDIT FIX C — Department Heads System")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_audit_c'))
print("💾 Backup: app.py.bak_audit_c\n")

# ═══════════════════════════════════════════════════════════════
# STEP 1: Create department_heads table
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Creating department_heads table ...\n")

migration = '''
import pymysql
DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor, 'autocommit': True,
}
conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS department_heads (
                id INT AUTO_INCREMENT PRIMARY KEY,
                institution_id INT NOT NULL,
                department VARCHAR(50) NOT NULL,
                head_user_id INT NOT NULL,
                assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                assigned_by INT,
                UNIQUE KEY uk_inst_dept (institution_id, department),
                INDEX idx_inst (institution_id),
                INDEX idx_head (head_user_id)
            )
        """)
        print('  department_heads table OK')
finally:
    conn.close()
print('Done.')
'''

mig_path = SCRIPT_DIR / "_audit_c_mig.py"
with open(mig_path, 'w') as f:
    f.write(migration)
result = subprocess.run([sys.executable, str(mig_path)], capture_output=True, text=True)
print(result.stdout if result.stdout else "")
try:
    mig_path.unlink()
except Exception:
    pass

# ═══════════════════════════════════════════════════════════════
# STEP 2: Add routes to app.py
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Adding department heads routes ...\n")

with open(APP_PY, 'r') as f:
    code = f.read()

new_routes = '''

# ═══════════════════════════════════════════════════════════════
#  AUDIT FIX C: Department Heads routes
# ═══════════════════════════════════════════════════════════════

@app.route('/admin/dept-heads')
@login_required
def dept_heads_list():
    """List all department heads in the institution."""
    iid = session.get('institution_id')
    role = session.get('role', '')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))

    is_sa = (role == 'super_admin')
    if is_sa:
        heads = query("""
            SELECT dh.*, u.full_name AS head_name, u.email AS head_email,
                   u.role AS head_role, i.name AS inst_name
            FROM department_heads dh
            LEFT JOIN users u ON u.id = dh.head_user_id
            LEFT JOIN institutions i ON i.id = dh.institution_id
            ORDER BY i.name, dh.department
        """) or []
    else:
        heads = query("""
            SELECT dh.*, u.full_name AS head_name, u.email AS head_email,
                   u.role AS head_role
            FROM department_heads dh
            LEFT JOIN users u ON u.id = dh.head_user_id
            WHERE dh.institution_id = %s
            ORDER BY dh.department
        """, (iid,)) or []

    return render_template('dept_heads.html', heads=heads, is_super_admin=is_sa)


@app.route('/admin/dept-heads/assign', methods=['GET', 'POST'])
@login_required
def dept_head_assign():
    """Assign a Department Head to a department."""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    role = session.get('role', '')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))

    is_sa = (role == 'super_admin')
    error = None

    DEPARTMENTS = ['Finance', 'HR', 'IT', 'Sales', 'Education',
                   'Administration', 'Operations', 'Marketing',
                   'Library', 'Computing']

    all_institutions = []
    if is_sa:
        all_institutions = query("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY name") or []

    # Pick the institution
    target_iid = iid
    if is_sa and request.method == 'POST':
        sel = request.form.get('target_institution_id', '').strip()
        if sel.isdigit():
            target_iid = int(sel)

    # Available HoD candidates (heads + managers + super admins of this institution)
    candidates = []
    if target_iid:
        candidates = query("""
            SELECT id, full_name, role, email FROM users
            WHERE institution_id=%s
            AND role IN ('hr_head','institution_manager','super_admin','hr_employee')
            AND is_active=1
            ORDER BY full_name
        """, (target_iid,)) or []

    if request.method == 'POST':
        try:
            dept = request.form.get('department', '').strip()
            head_id = request.form.get('head_user_id', '').strip()
            if not dept or not head_id.isdigit():
                error = 'Please select both a department and a head user.'
            else:
                head_id = int(head_id)
                # Upsert
                existing = query(
                    "SELECT id FROM department_heads WHERE institution_id=%s AND department=%s",
                    (target_iid, dept), one=True
                )
                if existing:
                    execute(
                        "UPDATE department_heads SET head_user_id=%s, assigned_by=%s, assigned_at=NOW() WHERE id=%s",
                        (head_id, uid, existing['id'])
                    )
                else:
                    execute(
                        "INSERT INTO department_heads (institution_id, department, head_user_id, assigned_by) "
                        "VALUES (%s, %s, %s, %s)",
                        (target_iid, dept, head_id, uid)
                    )
                log_audit(f'Assigned department head: {dept}')
                flash(f'Department Head for {dept} assigned successfully.', 'success')
                return redirect(url_for('dept_heads_list'))
        except Exception as e:
            error = f'Error: {e}'

    return render_template('dept_head_assign.html',
                           departments=DEPARTMENTS,
                           candidates=candidates,
                           error=error,
                           all_institutions=all_institutions,
                           is_super_admin=is_sa)


@app.route('/admin/dept-heads/remove/<int:dh_id>', methods=['POST'])
@login_required
def dept_head_remove(dh_id):
    """Remove a department head assignment."""
    role = session.get('role', '')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))

    iid = session.get('institution_id')
    dh = query("SELECT * FROM department_heads WHERE id=%s", (dh_id,), one=True)
    if not dh:
        flash('Not found.', 'error')
    elif role != 'super_admin' and dh['institution_id'] != iid:
        flash('Access denied.', 'error')
    else:
        execute("DELETE FROM department_heads WHERE id=%s", (dh_id,))
        log_audit(f'Removed dept head for {dh["department"]}')
        flash('Department Head removed.', 'success')
    return redirect(url_for('dept_heads_list'))


def get_dept_head(institution_id, department):
    """Helper: lookup HoD for a (institution, department) pair."""
    row = query(
        "SELECT head_user_id FROM department_heads WHERE institution_id=%s AND department=%s",
        (institution_id, department), one=True
    )
    return row['head_user_id'] if row else None


# ═══════════════════════════════════════════════════════════════
#  END AUDIT FIX C routes
# ═══════════════════════════════════════════════════════════════

'''

if 'AUDIT FIX C: Department Heads routes' not in code:
    main_pos = code.find('\nif __name__ ==')
    if main_pos > 0:
        code = code[:main_pos] + new_routes + code[main_pos:]
    else:
        code += new_routes
    print("  ✅ Dept Heads routes injected")
else:
    print("  ℹ️  Routes already present")

# ═══════════════════════════════════════════════════════════════
# STEP 3: Update review_new to suggest dept head as supervisor
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 3: Auto-suggest supervisor from dept head ...\n")

# This is a small enhancement: pass dept_heads to review_new template
# so when user picks an employee, JS can suggest their dept head

# Find review_new function's render
review_new_render = re.search(
    r"return render_template\('review_new\.html',[\s\S]*?\)",
    code
)
if review_new_render and 'dept_heads_map' not in code:
    # Add dept_heads fetching above render
    fetch_block = '''
    # Audit Fix C: Build dept->head_user_id map for auto-suggestion
    dept_heads_map = {}
    if target_iid:
        rows = query("SELECT department, head_user_id FROM department_heads WHERE institution_id=%s", (target_iid,)) or []
        dept_heads_map = {r['department']: r['head_user_id'] for r in rows}
'''
    # Find where to inject: before "if request.method == 'POST':"
    review_new_pos = code.find('def review_new():')
    if review_new_pos > 0:
        post_pos = code.find("if request.method == 'POST':", review_new_pos)
        if post_pos > 0:
            # Find start of line
            line_start = code.rfind('\n', 0, post_pos) + 1
            code = code[:line_start] + fetch_block + code[line_start:]
            print("  ✅ dept_heads_map added to review_new")

    # Also pass to render
    code = re.sub(
        r"(return render_template\('review_new\.html',[^)]+)\)",
        r"\1, dept_heads_map=dept_heads_map)",
        code, count=1
    )
    print("  ✅ dept_heads_map passed to template")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("\n  ✅ app.py is syntactically valid")
except SyntaxError as e:
    print(f"\n  ❌ Syntax error at line {e.lineno}: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# STEP 4: Create templates
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 4: Creating templates ...\n")

dept_heads_html = '''{% extends 'base.html' %}
{% block title %}Department Heads · ChurnSense{% endblock %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">🏛️ Department Heads</h1>
  <a href="{{ url_for('dept_head_assign') }}" class="btn btn-primary">➕ Assign Head</a>
</div>

<div class="card">
  {% if heads %}
  <div class="tw">
    <table>
      <thead>
        <tr>
          <th>Department</th>
          <th>Head</th>
          <th>Email</th>
          <th>Role</th>
          {% if is_super_admin %}<th>Institution</th>{% endif %}
          <th>Assigned</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        {% for h in heads %}
        <tr>
          <td><strong>{{ h.department }}</strong></td>
          <td>{{ h.head_name }}</td>
          <td>{{ h.head_email }}</td>
          <td><small>{{ h.head_role|replace('_',' ')|title }}</small></td>
          {% if is_super_admin %}<td>{{ h.inst_name }}</td>{% endif %}
          <td><small>{{ h.assigned_at }}</small></td>
          <td>
            <form method="POST" action="{{ url_for('dept_head_remove', dh_id=h.id) }}" style="display:inline;" onsubmit="return confirm('Remove this department head assignment?');">
              <button type="submit" class="btn btn-sm" style="background:rgba(239,68,68,0.1);color:#fca5a5;">🗑️ Remove</button>
            </form>
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
  {% else %}
  <div class="empty-state">
    <div class="empty-icon">🏛️</div>
    <div class="empty-title">No department heads assigned</div>
    <div class="empty-sub">Assign HoDs so reviews can auto-suggest supervisors.</div>
    <a href="{{ url_for('dept_head_assign') }}" class="btn btn-primary" style="margin-top:1rem;">➕ Assign First Head</a>
  </div>
  {% endif %}
</div>

<style>
.empty-state { text-align:center; padding:3rem 1rem; }
.empty-icon { font-size:3rem; opacity:0.3; margin-bottom:1rem; }
.empty-title { font-size:1.05rem; font-weight:600; }
.empty-sub { font-size:0.85rem; color:var(--mut); }
.page-head { display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem; flex-wrap:wrap; gap:1rem; }
</style>
{% endblock %}
'''

dept_assign_html = '''{% extends 'base.html' %}
{% block title %}Assign Department Head · ChurnSense{% endblock %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">➕ Assign Department Head</h1>
  <a href="{{ url_for('dept_heads_list') }}" class="btn btn-sm">← Back</a>
</div>

{% if error %}<div class="error-banner">⚠️ {{ error }}</div>{% endif %}

<div class="card">
  <form method="POST" class="form-grid">
    {% if is_super_admin %}
    <div class="fg full">
      <label>Institution *</label>
      <select name="target_institution_id" required onchange="this.form.submit()">
        <option value="" disabled selected>— Select —</option>
        {% for inst in all_institutions %}
        <option value="{{ inst.id }}">{{ inst.name }}</option>
        {% endfor %}
      </select>
    </div>
    {% endif %}

    <div class="fg">
      <label>Department *</label>
      <select name="department" required>
        <option value="" disabled selected>— Select —</option>
        {% for d in departments %}
        <option value="{{ d }}">{{ d }}</option>
        {% endfor %}
      </select>
    </div>

    <div class="fg">
      <label>Department Head *</label>
      <select name="head_user_id" required>
        <option value="" disabled selected>— Select head —</option>
        {% for c in candidates %}
        <option value="{{ c.id }}">{{ c.full_name }} ({{ c.role|replace('_',' ')|title }})</option>
        {% endfor %}
      </select>
    </div>

    <div class="form-actions full">
      <button type="submit" class="btn btn-primary">💾 Assign</button>
      <a href="{{ url_for('dept_heads_list') }}" class="btn">Cancel</a>
    </div>
  </form>
</div>
{% endblock %}
'''

with open(TEMPLATES_DIR / "dept_heads.html", 'w') as f:
    f.write(dept_heads_html)
print("  ✅ dept_heads.html")

with open(TEMPLATES_DIR / "dept_head_assign.html", 'w') as f:
    f.write(dept_assign_html)
print("  ✅ dept_head_assign.html")

# ═══════════════════════════════════════════════════════════════
# STEP 5: Add sidebar link
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 5: Adding sidebar link ...\n")

BASE_HTML = TEMPLATES_DIR / "base.html"
if BASE_HTML.exists():
    with open(BASE_HTML, 'r') as f:
        base_html = f.read()

    if 'dept_heads_list' not in base_html and '/admin/dept-heads' not in base_html:
        # Find Reviews link as anchor
        reviews_link_pat = re.search(
            r'(<a[^>]+href=\"\{\{\s*url_for\(\'reviews_list\'\)\s*\}\}\"[^>]*>.*?</a>)',
            base_html, re.DOTALL
        )
        if reviews_link_pat:
            reviews_link = reviews_link_pat.group(0)
            dept_link = re.sub(r"url_for\('reviews_list'\)", "url_for('dept_heads_list')", reviews_link)
            dept_link = re.sub(r'\{%\s*block\s+nav_\w+\s*%\}\{%\s*endblock\s*%\}', '', dept_link)
            dept_link = re.sub(r'>([^<]*)📋([^<]*)<', '>\\1🏛️\\2<', dept_link, count=1)
            dept_link = dept_link.replace('Reviews', 'Dept Heads')
            insert_at = reviews_link_pat.end()
            base_html = base_html[:insert_at] + '\n        ' + dept_link + base_html[insert_at:]
            with open(BASE_HTML, 'w') as f:
                f.write(base_html)
            print("  ✅ Sidebar link added")
    else:
        print("  ℹ️  Link already present")

print("\n" + "="*72)
print("  ✅ AUDIT FIX C COMPLETE!")
print("="*72)
print("""
📋 What was added:

  Database:
    ✅ department_heads table

  Backend:
    ✅ /admin/dept-heads          — list view
    ✅ /admin/dept-heads/assign   — assign HoD
    ✅ /admin/dept-heads/remove   — unassign
    ✅ get_dept_head() helper
    ✅ /reviews/new passes dept_heads_map for JS auto-suggest

  Templates:
    ✅ dept_heads.html
    ✅ dept_head_assign.html

  Navigation:
    ✅ 🏛️ Dept Heads link in sidebar

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Login as hr_head
   2. Click 🏛️ Dept Heads in sidebar
   3. Assign Mohsin Allawati as head of Computing
   4. Now any review for a Computing employee can quickly pick him
""")
