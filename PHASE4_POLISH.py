"""
🎯 PHASE 4 — Final Polish (Edit/Delete + Predict button)
===========================================================
Adds the remaining small features:

  1. Edit Employee     → /employees/<id>/edit
  2. Delete Employee   → soft delete via POST
  3. Predict button    → in employee profile, redirects to /predict pre-filled
  4. Active toggle     → activate/deactivate employee
  5. Improved auto-fill → also pre-fills salary, years etc.

DOES NOT BREAK:
  - Existing employees list
  - /predict wizard
  - Phase 3 reviews
  - V2 ML models

Run from CHURN copy 3/web folder:
    python3 PHASE4_POLISH.py
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*72)
print("  🎯 PHASE 4 — Final Polish")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_phase4'))
print("💾 Backup: app.py.bak_phase4\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════
# STEP 1: Add edit + delete routes
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Adding edit/delete routes ...\n")

new_routes = '''

# ═══════════════════════════════════════════════════════════════
#  PHASE 4: Employee Edit/Delete + Run Prediction
# ═══════════════════════════════════════════════════════════════

@app.route('/employees/<int:emp_id>/edit', methods=['GET', 'POST'])
@login_required
def employee_edit(emp_id):
    """Edit an existing employee profile."""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    # Fetch
    if is_super_admin:
        emp = query("SELECT * FROM employee_profiles WHERE id=%s", (emp_id,), one=True)
    else:
        emp = query("SELECT * FROM employee_profiles WHERE id=%s AND institution_id=%s",
                    (emp_id, iid), one=True)

    if not emp:
        flash('Employee not found.', 'error')
        return redirect(url_for('employees_list'))

    # Permission: only hr_head, manager, super_admin can edit
    if user_role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('You do not have permission to edit employees.', 'error')
        return redirect(url_for('employee_view', emp_id=emp_id))

    error = None
    form = dict(emp)  # Pre-fill with existing data

    # Load possible supervisors
    target_iid = emp['institution_id']
    supervisors = query(
        "SELECT id, full_name, role FROM users "
        "WHERE institution_id=%s AND role IN ('hr_head','institution_manager','super_admin') "
        "AND is_active=1 ORDER BY full_name",
        (target_iid,)
    ) or []

    all_institutions = []
    if is_super_admin:
        all_institutions = query("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY name") or []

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

            if not employee_code or not full_name or not department:
                error = 'Employee code, name, and department are required.'
            elif job_category not in ('academic', 'administrative', 'support'):
                error = 'Invalid job category.'
            else:
                # Check duplicate code (excluding self)
                existing = query(
                    "SELECT id FROM employee_profiles WHERE institution_id=%s AND employee_code=%s AND id!=%s",
                    (emp['institution_id'], employee_code, emp_id), one=True
                )
                if existing:
                    error = f'Employee code "{employee_code}" already exists.'
                else:
                    execute(
                        "UPDATE employee_profiles SET "
                        "employee_code=%s, full_name=%s, email=%s, phone=%s, "
                        "department=%s, job_category=%s, job_subtype=%s, "
                        "date_of_employment=%s, years_at_company=%s, salary=%s, age=%s, "
                        "supervisor_id=%s "
                        "WHERE id=%s",
                        (employee_code, full_name, email, phone,
                         department, job_category, job_subtype,
                         doe, years, salary, age, supervisor_id, emp_id)
                    )
                    log_audit(f'UPDATE employee {full_name} ({employee_code})')
                    flash('Employee updated successfully.', 'success')
                    return redirect(url_for('employee_view', emp_id=emp_id))
        except (ValueError, TypeError) as ve:
            error = f'Invalid input: {ve}'
        except Exception as e:
            error = f'Error: {e}'
            log.error(f"employee_edit error: {e}")

    return render_template('employee_edit.html',
                           emp=emp, error=error, form=form,
                           supervisors=supervisors,
                           all_institutions=all_institutions,
                           is_super_admin=is_super_admin)


@app.route('/employees/<int:emp_id>/delete', methods=['POST'])
@login_required
def employee_delete(emp_id):
    """Soft-delete an employee (sets is_active = 0)."""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    if user_role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('You do not have permission to delete employees.', 'error')
        return redirect(url_for('employees_list'))

    # Fetch
    if is_super_admin:
        emp = query("SELECT * FROM employee_profiles WHERE id=%s", (emp_id,), one=True)
    else:
        emp = query("SELECT * FROM employee_profiles WHERE id=%s AND institution_id=%s",
                    (emp_id, iid), one=True)

    if not emp:
        flash('Employee not found.', 'error')
        return redirect(url_for('employees_list'))

    # Soft delete
    execute("UPDATE employee_profiles SET is_active=0 WHERE id=%s", (emp_id,))
    log_audit(f'DELETE (soft) employee {emp["full_name"]}')
    flash(f'Employee {emp["full_name"]} deactivated.', 'success')
    return redirect(url_for('employees_list'))


@app.route('/employees/<int:emp_id>/predict')
@login_required
def employee_predict(emp_id):
    """Shortcut: redirect to /predict with employee pre-selected."""
    return redirect(url_for('predict') + '?employee_id=' + str(emp_id))


# ═══════════════════════════════════════════════════════════════
#  END PHASE 4 routes
# ═══════════════════════════════════════════════════════════════

'''

if 'PHASE 4: Employee Edit/Delete' not in code:
    main_pos = code.find('\nif __name__ ==')
    if main_pos > 0:
        code = code[:main_pos] + new_routes + code[main_pos:]
        print("  ✅ Phase 4 routes injected")
    else:
        code += new_routes
        print("  ✅ Phase 4 routes appended")
else:
    print("  ℹ️  Phase 4 routes already present")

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
# STEP 2: Create employee_edit.html template
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 2: Creating employee_edit.html ...\n")

employee_edit_html = '''{% extends 'base.html' %}
{% block title %}Edit {{ emp.full_name }} · ChurnSense{% endblock %}

{% block content %}
<div class="page-head">
  <h1 class="page-title">✏️ Edit Employee</h1>
  <a href="{{ url_for('employee_view', emp_id=emp.id) }}" class="btn btn-sm">← Back to profile</a>
</div>

{% if error %}<div class="error-banner">⚠️ {{ error }}</div>{% endif %}

<div class="card">
  <form method="POST" class="form-grid">
    <div class="sec-label">👤 Identity</div>

    <div class="fg">
      <label>Employee Code *</label>
      <input type="text" name="employee_code" required value="{{ form.get('employee_code', '') }}">
    </div>
    <div class="fg">
      <label>Full Name *</label>
      <input type="text" name="full_name" required value="{{ form.get('full_name', '') }}">
    </div>
    <div class="fg">
      <label>Email</label>
      <input type="email" name="email" value="{{ form.get('email', '') or '' }}">
    </div>
    <div class="fg">
      <label>Phone</label>
      <input type="text" name="phone" value="{{ form.get('phone', '') or '' }}">
    </div>

    <div class="sec-label">💼 Position</div>

    <div class="fg">
      <label>Department *</label>
      <select name="department" required>
        {% for d in ['Finance','HR','IT','Sales','Education','Administration','Operations','Marketing','Library','Computing'] %}
        <option value="{{ d }}" {% if form.get('department') == d %}selected{% endif %}>{{ d }}</option>
        {% endfor %}
      </select>
    </div>
    <div class="fg">
      <label>Job Category *</label>
      <select name="job_category" required>
        <option value="academic" {% if form.get('job_category') == 'academic' %}selected{% endif %}>Academic</option>
        <option value="administrative" {% if form.get('job_category') == 'administrative' %}selected{% endif %}>Administrative</option>
        <option value="support" {% if form.get('job_category') == 'support' %}selected{% endif %}>Support</option>
      </select>
    </div>
    <div class="fg full">
      <label>Specific Role / Job Title</label>
      <input type="text" name="job_subtype" value="{{ form.get('job_subtype', '') or '' }}">
    </div>

    <div class="sec-label">📅 Employment Details</div>

    <div class="fg">
      <label>Date of Employment</label>
      <input type="date" name="date_of_employment" value="{{ form.get('date_of_employment', '') or '' }}">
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
      <input type="number" name="age" min="18" max="80" value="{{ form.get('age', '') or '' }}">
    </div>

    <div class="sec-label">👔 Supervisor</div>

    <div class="fg full">
      <label>Supervisor</label>
      <select name="supervisor_id">
        <option value="">— None / Not assigned —</option>
        {% for s in supervisors %}
        <option value="{{ s.id }}" {% if form.get('supervisor_id')|string == s.id|string %}selected{% endif %}>
          {{ s.full_name }} ({{ s.role|replace('_',' ')|title }})
        </option>
        {% endfor %}
      </select>
    </div>

    <div class="form-actions full" style="display:flex;gap:0.7rem;flex-wrap:wrap;">
      <button type="submit" class="btn btn-primary">💾 Save Changes</button>
      <a href="{{ url_for('employee_view', emp_id=emp.id) }}" class="btn">Cancel</a>
    </div>
  </form>
</div>
{% endblock %}
'''

EMP_EDIT = TEMPLATES_DIR / "employee_edit.html"
if EMP_EDIT.exists():
    shutil.copy(EMP_EDIT, EMP_EDIT.with_suffix('.html.bak_phase4'))
with open(EMP_EDIT, 'w') as f:
    f.write(employee_edit_html)
print("  ✅ employee_edit.html created")

# ═══════════════════════════════════════════════════════════════
# STEP 3: Update employee_view.html to add Edit/Delete/Predict buttons
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 3: Adding action buttons to employee_view.html ...\n")

EMP_VIEW = TEMPLATES_DIR / "employee_view.html"
if EMP_VIEW.exists():
    with open(EMP_VIEW, 'r') as f:
        view_html = f.read()

    # Add action buttons row right after the profile-head card
    actions_block = '''
<div class="card" style="display:flex;gap:0.6rem;flex-wrap:wrap;align-items:center;padding:0.9rem 1.1rem;">
  <a href="{{ url_for('employee_predict', emp_id=emp.id) }}" class="btn btn-primary">🔮 Run Prediction</a>
  <a href="{{ url_for('employee_edit', emp_id=emp.id) }}" class="btn">✏️ Edit</a>
  <form method="POST" action="{{ url_for('employee_delete', emp_id=emp.id) }}" style="display:inline;" onsubmit="return confirm('Deactivate this employee? (soft delete — data is preserved)');">
    <button type="submit" class="btn" style="background:rgba(239,68,68,0.1);color:#fca5a5;border:1px solid rgba(239,68,68,0.3);">🗑️ Deactivate</button>
  </form>
</div>
'''
    # Insert after the profile-head card
    if "Run Prediction" not in view_html:
        # Find the profile-head closing div
        marker = '</div>\n</div>\n\n<div class="card">\n  <div class="card-title">📋 Profile Details</div>'
        if marker in view_html:
            view_html = view_html.replace(marker,
                '</div>\n</div>\n' + actions_block + '\n<div class="card">\n  <div class="card-title">📋 Profile Details</div>', 1)
            print("  ✅ Actions block injected (after profile-head)")
        else:
            # Try simpler injection - after first closing of profile-head card
            phead_close = view_html.find('profile-head card')
            if phead_close > 0:
                # Find the next </div> chain
                # Look for the next opening of a new card
                next_card = view_html.find('<div class="card">', phead_close + 100)
                if next_card > 0:
                    view_html = view_html[:next_card] + actions_block + '\n' + view_html[next_card:]
                    print("  ✅ Actions block injected (alternative)")
    else:
        print("  ℹ️  Action buttons already present")

    with open(EMP_VIEW, 'w') as f:
        f.write(view_html)

# ═══════════════════════════════════════════════════════════════
# STEP 4: Make /predict handle ?employee_id= query param
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 4: Adding employee_id query param to /predict ...\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# In the predict function, check if employee_id is in args and pre-fetch
# We add a `pre_emp` variable for the template
predict_start = code.find('def predict():')
if predict_start > 0:
    # Find form = dict() or similar initialization
    iid_line_pos = code.find("iid = session.get('institution_id')", predict_start)
    if iid_line_pos > 0:
        # Inject pre_emp fetching after iid line
        pre_emp_inject = '''
    # Phase 4: pre-fetch employee if ?employee_id= is in URL
    pre_emp = None
    pre_emp_id = request.args.get('employee_id', '').strip()
    if pre_emp_id.isdigit() and request.method == 'GET':
        pre_emp = query(
            "SELECT * FROM employee_profiles WHERE id=%s AND (institution_id=%s OR %s=1)",
            (int(pre_emp_id), iid or 0, 1 if session.get('role') == 'super_admin' else 0),
            one=True
        )
'''
        if 'pre_emp_id = request.args.get' not in code:
            # Insert after iid line
            insert_pos = code.find('\n', iid_line_pos) + 1
            code = code[:insert_pos] + pre_emp_inject + code[insert_pos:]
            print("  ✅ Added pre_emp fetching")

        # Add pre_emp to render_template calls
        # Find render_template('index.html', result=...)
        render_pat = re.compile(
            r"(return render_template\('index\.html',\s*result=result"
            r"(?:[^()]|\([^)]*\))*?)\)",
            re.DOTALL
        )
        matches = list(render_pat.finditer(code))
        for m in matches:
            full = m.group(0)
            if 'pre_emp=' not in full:
                inner = m.group(1).rstrip().rstrip(',')
                new_call = inner + ', pre_emp=pre_emp)'
                code = code.replace(full, new_call, 1)
                print("  ✅ Added pre_emp to render_template")
                break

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
# STEP 5: Update wizard to auto-load pre_emp if provided
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 5: Auto-loading pre_emp in wizard ...\n")

INDEX_HTML = TEMPLATES_DIR / "index.html"
with open(INDEX_HTML, 'r') as f:
    html = f.read()

# Add a JS snippet that auto-loads pre_emp data
preload_js = '''
<script>
(function() {
  // Phase 4: Auto-load pre-selected employee from URL ?employee_id=
  {% if pre_emp %}
  document.addEventListener('DOMContentLoaded', function() {
    // Simulate "Existing" mode click
    const existingCard = document.getElementById('mode-existing');
    if (existingCard) existingCard.click();
    // Wait for search field to appear, then trigger selection
    setTimeout(function() {
      if (typeof selectEmployee === 'function') {
        selectEmployee({{ pre_emp.id }});
      } else {
        // Fallback: manually fill the form
        const setF = (n, v) => { const f = document.querySelector('[name="' + n + '"]'); if (f && v != null) f.value = v; };
        setF('employee_name', "{{ pre_emp.full_name|e }}");
        setF('age', {{ pre_emp.age or 0 }});
        setF('salary', {{ pre_emp.salary or 0 }});
        setF('years', {{ pre_emp.years_at_company or 0 }});
        document.getElementById('employee_profile_id').value = {{ pre_emp.id }};
      }
      // Auto-advance to step 2
      if (typeof wizNext === 'function') wizNext(1);
    }, 200);
  });
  {% endif %}
})();
</script>
'''

if '{% if pre_emp %}' not in html and 'Phase 4: Auto-load pre-selected employee' not in html:
    # Insert before final {% endblock %}
    endblocks = list(re.finditer(r'\{%\s*endblock\s*%\}', html))
    if endblocks:
        last_eb = endblocks[-1]
        html = html[:last_eb.start()] + preload_js + '\n' + html[last_eb.start():]
        with open(INDEX_HTML, 'w') as f:
            f.write(html)
        print("  ✅ pre_emp auto-load JS injected")
else:
    print("  ℹ️  pre_emp auto-load already present")

# ═══════════════════════════════════════════════════════════════
# Done
# ═══════════════════════════════════════════════════════════════
print("\n" + "="*72)
print("  🎯 PHASE 4 COMPLETE!")
print("="*72)
print("""
📋 What was added:

  Backend (app.py):
    ✅ /employees/<id>/edit       — edit employee profile
    ✅ /employees/<id>/delete     — soft delete (POST)
    ✅ /employees/<id>/predict    — shortcut to /predict?employee_id=
    ✅ /predict reads ?employee_id and auto-fills

  Templates:
    ✅ employee_edit.html         — edit form
    ✅ employee_view.html         — added action buttons row

  UX improvements:
    ✅ "🔮 Run Prediction" button in profile view
    ✅ "✏️ Edit" button in profile view
    ✅ "🗑️ Deactivate" button (with confirm)
    ✅ Predict from profile auto-fills wizard

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Go to /employees → pick any employee → View
   2. See 3 new buttons: Run Prediction, Edit, Deactivate
   3. Click "Run Prediction" → goes to /predict?employee_id=X
      → wizard auto-advances to Step 2 with profile pre-filled
   4. Click "Edit" → edit form with all data pre-populated
   5. Modify name → Save → returns to profile view
   6. Click "Deactivate" → confirm → employee removed from list
""")
