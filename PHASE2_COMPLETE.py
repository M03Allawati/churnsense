"""
🎯 PHASE 2: COMPLETE Enhancement
==================================
Adds to CHURN copy 3:
1. Job Role section (Academic / Administrative / Support)
2. Performance Data section
3. File Upload section
4. Smart Risk Adjustment
5. Database schema updates

Run from CHURN copy 3/web folder:
    python3 PHASE2_COMPLETE.py
"""
import os
import sys
import shutil
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
INDEX_HTML = SCRIPT_DIR / "templates" / "index.html"

# ── Verify environment ──
if not APP_PY.exists():
    print(f"❌ app.py not found at {APP_PY}")
    sys.exit(1)
if not INDEX_HTML.exists():
    print(f"❌ index.html not found at {INDEX_HTML}")
    sys.exit(1)

print("="*65)
print("  🎯 PHASE 2 — Complete Enhancement (CHURN copy 3)")
print("="*65 + "\n")

# ── Backups ──
shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_phase2'))
shutil.copy(INDEX_HTML, INDEX_HTML.with_suffix('.html.bak_phase2'))
print("💾 Backups: app.py.bak_phase2 + index.html.bak_phase2\n")

# ── Create uploads directory ──
uploads_dir = SCRIPT_DIR / "uploads" / "predictions"
uploads_dir.mkdir(parents=True, exist_ok=True)
print(f"📁 Created: {uploads_dir.relative_to(SCRIPT_DIR)}/\n")

# ═══════════════════════════════════════════════════════
# STEP 1: Database schema update
# ═══════════════════════════════════════════════════════
print("🔨 Step 1: Database schema update ...")
import pymysql
import pymysql.cursors

try:
    conn = pymysql.connect(
        host='127.0.0.1', port=3308, user='churn_user', password=os.getenv('DB_PASS',''),
        db='churn_db_v2', charset='utf8mb4', cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )
    cur = conn.cursor()

    # Create prediction_documents table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS prediction_documents (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            prediction_id   INT NOT NULL,
            document_type   ENUM('cv', 'certificate', 'course', 'task_list', 'other') NOT NULL,
            file_name       VARCHAR(255) NOT NULL,
            file_path       VARCHAR(500) NOT NULL,
            file_size       INT,
            mime_type       VARCHAR(100),
            uploaded_at     DATETIME DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_prediction (prediction_id),
            INDEX idx_type (document_type),
            FOREIGN KEY (prediction_id) REFERENCES predictions(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)
    print("  ✅ Created prediction_documents table")

    # Add columns to predictions (each separately, ignore if exists)
    new_columns = [
        ("job_category",            "VARCHAR(50)"),
        ("job_subtype",             "VARCHAR(100)"),
        ("annual_tasks_assigned",   "INT"),
        ("annual_tasks_completed",  "INT"),
        ("task_completion_rate",    "DECIMAL(5,2)"),
        ("certifications_count",    "INT DEFAULT 0"),
        ("courses_completed",       "INT DEFAULT 0"),
        ("training_hours",          "INT DEFAULT 0"),
        ("skills_score",            "INT"),
        ("manager_notes",           "TEXT"),
        ("adjusted_probability",    "DECIMAL(5,2)"),
    ]
    for col_name, col_type in new_columns:
        try:
            cur.execute(f"ALTER TABLE predictions ADD COLUMN {col_name} {col_type}")
            print(f"  ✅ Added column: {col_name}")
        except pymysql.err.OperationalError as e:
            if 'Duplicate' in str(e):
                print(f"  ℹ️  Column already exists: {col_name}")
            else:
                print(f"  ⚠️  {col_name}: {e}")

    cur.close()
    conn.close()
except Exception as e:
    print(f"❌ DB error: {e}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════
# STEP 2: Patch app.py
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 2: Patching app.py ...")

with open(APP_PY, 'r', encoding='utf-8') as f:
    code = f.read()

# Add secure_filename import
if 'from werkzeug.utils import secure_filename' not in code:
    code = code.replace(
        'from werkzeug.security',
        'from werkzeug.utils    import secure_filename\nfrom werkzeug.security',
        1
    )
    print("  ✅ Added secure_filename import")

# Add Phase 2 config block
upload_config = '''
# ═══════════════════════════════════════════════════════
#  PHASE 2: File Upload + Job Categories Configuration
# ═══════════════════════════════════════════════════════
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads', 'predictions')
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png', 'txt', 'xlsx', 'xls'}
MAX_FILE_SIZE = 10 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

JOB_CATEGORIES = {
    'academic': {
        'label': 'Academic',
        'subtypes': ['Lecturer', 'Assistant Professor', 'Associate Professor', 'Professor', 'Research Assistant', 'Teaching Assistant']
    },
    'administrative': {
        'label': 'Administrative',
        'subtypes': ['HR Manager', 'Finance Officer', 'IT Specialist', 'Registrar', 'Marketing Officer', 'Admin Assistant', 'Department Head']
    },
    'support': {
        'label': 'Support Staff',
        'subtypes': ['Maintenance', 'Security', 'Driver', 'Cafeteria', 'Cleaner', 'Receptionist', 'Library Assistant']
    }
}

def calculate_risk_adjustment(base_prob, performance_data):
    """Adjust ML risk probability based on real performance data."""
    adjustment = 0.0
    completion_rate = performance_data.get('task_completion_rate', 100) or 100
    if completion_rate < 50:
        adjustment += 0.15
    elif completion_rate < 70:
        adjustment += 0.08
    elif completion_rate >= 90:
        adjustment -= 0.05
    certs = performance_data.get('certifications_count', 0) or 0
    courses = performance_data.get('courses_completed', 0) or 0
    if certs + courses == 0:
        adjustment += 0.05
    elif certs + courses >= 5:
        adjustment -= 0.05
    training_hrs = performance_data.get('training_hours', 0) or 0
    if training_hrs >= 40:
        adjustment -= 0.03
    return max(0.0, min(1.0, base_prob + adjustment))

def save_prediction_files(prediction_id, files_dict):
    """Save uploaded files to filesystem and database. Returns count saved."""
    count = 0
    for doc_type, file_list in files_dict.items():
        if not file_list:
            continue
        if not isinstance(file_list, list):
            file_list = [file_list]
        for file in file_list:
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                unique_name = f"{prediction_id}_{doc_type}_{filename}"
                filepath = os.path.join(UPLOAD_FOLDER, unique_name)
                file.save(filepath)
                file_size = os.path.getsize(filepath)
                execute(
                    """INSERT INTO prediction_documents
                       (prediction_id, document_type, file_name, file_path, file_size, mime_type)
                       VALUES (%s, %s, %s, %s, %s, %s)""",
                    (prediction_id, doc_type, filename, filepath, file_size, file.mimetype)
                )
                count += 1
    return count

'''

if 'JOB_CATEGORIES = {' not in code:
    # Insert right before "@app.route('/login'"
    if "@app.route('/login'" in code:
        code = code.replace("@app.route('/login'", upload_config + "\n@app.route('/login'", 1)
        print("  ✅ Added Phase 2 config block (JOB_CATEGORIES, helpers)")
    else:
        print("  ⚠️  Could not find @app.route('/login') anchor")

# Save app.py
with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(code)

# ═══════════════════════════════════════════════════════
# STEP 3: Update predict route to handle new fields
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 3: Updating predict route ...")

with open(APP_PY, 'r', encoding='utf-8') as f:
    code = f.read()

# Find the predict route - we'll inject new logic after the form parsing
old_form_parse = '''        try:
            age         = int(form['age'])
            sal         = float(form['salary'])
            yrs         = int(form['years'])
            dept        = int(form['dept'])
            bal         = int(form['balance'])
            job_sat     = int(form['job_sat'])
            overtime    = int(form['overtime'])
            monthly_ot  = int(form['monthly_ot'])
            distance    = int(form['distance'])
            last_promo  = int(form['last_promo'])
            performance = int(form['performance'])
            emp_name    = form.get('employee_name', '').strip()
        except (KeyError, ValueError) as e:'''

new_form_parse = '''        try:
            age         = int(form['age'])
            sal         = float(form['salary'])
            yrs         = int(form['years'])
            dept        = int(form['dept'])
            bal         = int(form['balance'])
            job_sat     = int(form['job_sat'])
            overtime    = int(form['overtime'])
            monthly_ot  = int(form['monthly_ot'])
            distance    = int(form['distance'])
            last_promo  = int(form['last_promo'])
            performance = int(form['performance'])
            emp_name    = form.get('employee_name', '').strip()
            # ── PHASE 2: Job Role + Performance fields ──
            job_category    = form.get('job_category', '').strip() or None
            job_subtype     = form.get('job_subtype', '').strip() or None
            tasks_assigned  = int(form.get('tasks_assigned', 0) or 0) or None
            tasks_completed = int(form.get('tasks_completed', 0) or 0) or None
            completion_rate = (tasks_completed / tasks_assigned * 100) if tasks_assigned else None
            certs_count     = int(form.get('certifications_count', 0) or 0)
            courses_count   = int(form.get('courses_completed', 0) or 0)
            training_hrs    = int(form.get('training_hours', 0) or 0)
            skills_score    = int(form.get('skills_score', 0) or 0) or None
            manager_notes   = form.get('manager_notes', '').strip() or None
        except (KeyError, ValueError) as e:'''

if old_form_parse in code:
    code = code.replace(old_form_parse, new_form_parse)
    print("  ✅ Form parsing updated with new Phase 2 fields")
else:
    print("  ⚠️  Could not find form parsing block")

# Update the INSERT to save new fields + adjusted probability
old_insert = '''        execute("""
            INSERT INTO predictions
            (institution_id, created_by, employee_name,
             age, salary, years, department, overtime,
             work_life_balance, job_satisfaction, monthly_overtime,
             distance_from_home, last_promotion_years, performance_rating,
             churn_result, probability, risk_level, advice)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (iid, uid, emp_name, age, sal, yrs, dept_name, ot_label,
              bal, job_sat, monthly_ot, distance, last_promo, performance,
              churn_result, round(prob*100,1), risk, advice))'''

new_insert = '''        # ── PHASE 2: Calculate adjusted probability based on performance ──
        perf_data = {
            'task_completion_rate': completion_rate,
            'certifications_count': certs_count,
            'courses_completed':    courses_count,
            'training_hours':       training_hrs,
        }
        adjusted_prob = calculate_risk_adjustment(prob, perf_data)
        adjusted_risk, adjusted_icon = get_risk_level(adjusted_prob)
        adjusted_advice = get_advice(adjusted_risk)
        # Use adjusted values for the final result shown to user
        final_prob = adjusted_prob
        final_risk = adjusted_risk
        final_advice = adjusted_advice
        churn_result = 'Yes' if final_prob >= 0.5 else 'No'

        new_pred_id = execute("""
            INSERT INTO predictions
            (institution_id, created_by, employee_name,
             job_category, job_subtype,
             age, salary, years, department, overtime,
             work_life_balance, job_satisfaction, monthly_overtime,
             distance_from_home, last_promotion_years, performance_rating,
             annual_tasks_assigned, annual_tasks_completed, task_completion_rate,
             certifications_count, courses_completed, training_hours,
             skills_score, manager_notes,
             churn_result, probability, adjusted_probability, risk_level, advice)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (iid, uid, emp_name,
              job_category, job_subtype,
              age, sal, yrs, dept_name, ot_label,
              bal, job_sat, monthly_ot, distance, last_promo, performance,
              tasks_assigned, tasks_completed, completion_rate,
              certs_count, courses_count, training_hrs,
              skills_score, manager_notes,
              churn_result, round(prob*100,1), round(final_prob*100,1), final_risk, final_advice))

        # ── PHASE 2: Save uploaded files ──
        try:
            files_dict = {
                'cv':          request.files.getlist('cv_file'),
                'certificate': request.files.getlist('certificate_files'),
                'course':      request.files.getlist('course_files'),
                'task_list':   request.files.getlist('task_files'),
            }
            files_saved = save_prediction_files(new_pred_id, files_dict)
            if files_saved > 0:
                log.info(f"📎 {files_saved} file(s) uploaded for prediction #{new_pred_id}")
        except Exception as fe:
            log.error(f"File upload error: {fe}")

        # Use adjusted values from now on
        prob = final_prob
        risk = final_risk
        advice = final_advice'''

if old_insert in code:
    code = code.replace(old_insert, new_insert)
    print("  ✅ INSERT updated with new fields + risk adjustment + file upload")
else:
    print("  ⚠️  Could not find INSERT block")

# Pass JOB_CATEGORIES to template
old_render = '''return render_template('index.html', error=error, form=form,
                                   result=None, hr_recipients=hr_recipients, email_sent=False)'''

new_render = '''return render_template('index.html', error=error, form=form,
                                   result=None, hr_recipients=hr_recipients, email_sent=False,
                                   job_categories=JOB_CATEGORIES)'''

if old_render in code:
    code = code.replace(old_render, new_render, 1)
    print("  ✅ Pass JOB_CATEGORIES to template (error case)")

# Find the success render too
old_success = re.search(r"return render_template\('index\.html',\s*result=result,[^)]+\)", code)
if old_success:
    success_render = old_success.group(0)
    if 'job_categories' not in success_render:
        new_success = success_render.rstrip(')') + ', job_categories=JOB_CATEGORIES)'
        code = code.replace(success_render, new_success, 1)
        print("  ✅ Pass JOB_CATEGORIES to template (success case)")

# Find the GET render
old_get = '''return render_template('index.html', error=error, form=form, result=result, hr_recipients=hr_recipients, email_sent=email_sent)'''
new_get = '''return render_template('index.html', error=error, form=form, result=result, hr_recipients=hr_recipients, email_sent=email_sent, job_categories=JOB_CATEGORIES)'''

if old_get in code:
    code = code.replace(old_get, new_get)
    print("  ✅ Pass JOB_CATEGORIES to template (GET case)")

with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(code)

# ═══════════════════════════════════════════════════════
# STEP 4: Update index.html with new sections
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 4: Updating index.html ...")

with open(INDEX_HTML, 'r', encoding='utf-8') as f:
    html = f.read()

# Add enctype to form
if 'enctype="multipart/form-data"' not in html:
    # Find the prediction form
    html = re.sub(
        r'<form\s+method="POST"\s+action="\{\{\s*url_for\([\'"]predict[\'"]\)\s*\}\}"',
        '<form method="POST" action="{{ url_for(\'predict\') }}" enctype="multipart/form-data"',
        html, count=1
    )
    if 'enctype="multipart/form-data"' in html:
        print("  ✅ Added enctype to predict form")
    else:
        # Try simpler form tag
        html = html.replace(
            '<form method="POST"',
            '<form method="POST" enctype="multipart/form-data"',
            1
        )
        print("  ✅ Added enctype (simple form tag)")

# New sections HTML — to inject before submit button
new_sections = '''
        <!-- ═══════════════════════════════════════════════════════ -->
        <!-- PHASE 2: Job Role Section                                -->
        <!-- ═══════════════════════════════════════════════════════ -->
        <div class="section-divider"></div>
        <h3 class="form-section-title">
            <span class="section-icon">💼</span> Job Role
            <small class="section-subtitle">Specify the employee's role for accurate analysis</small>
        </h3>
        <div class="form-row">
            <div class="form-group">
                <label for="job_category">Job Category <span class="required">*</span></label>
                <select name="job_category" id="job_category" required onchange="updateSubtypes()">
                    <option value="">— Select category —</option>
                    {% for key, cat in job_categories.items() %}
                    <option value="{{ key }}">{{ cat.label }}</option>
                    {% endfor %}
                </select>
            </div>
            <div class="form-group">
                <label for="job_subtype">Specific Role <span class="required">*</span></label>
                <select name="job_subtype" id="job_subtype" required>
                    <option value="">— Select category first —</option>
                </select>
            </div>
        </div>

        <!-- ═══════════════════════════════════════════════════════ -->
        <!-- PHASE 2: Performance Data Section                        -->
        <!-- ═══════════════════════════════════════════════════════ -->
        <div class="section-divider"></div>
        <h3 class="form-section-title">
            <span class="section-icon">📊</span> Annual Performance Data
            <small class="section-subtitle">Helps refine prediction accuracy (optional but recommended)</small>
        </h3>
        <div class="form-row">
            <div class="form-group">
                <label for="tasks_assigned">Annual Tasks Assigned</label>
                <input type="number" name="tasks_assigned" id="tasks_assigned" min="0" placeholder="e.g. 20" value="{{ form.tasks_assigned or '' }}">
            </div>
            <div class="form-group">
                <label for="tasks_completed">Annual Tasks Completed</label>
                <input type="number" name="tasks_completed" id="tasks_completed" min="0" placeholder="e.g. 18" value="{{ form.tasks_completed or '' }}">
            </div>
        </div>
        <div class="form-row">
            <div class="form-group">
                <label for="certifications_count">Certifications Earned (this year)</label>
                <input type="number" name="certifications_count" id="certifications_count" min="0" max="50" placeholder="e.g. 2" value="{{ form.certifications_count or '0' }}">
            </div>
            <div class="form-group">
                <label for="courses_completed">Courses Completed (this year)</label>
                <input type="number" name="courses_completed" id="courses_completed" min="0" max="100" placeholder="e.g. 3" value="{{ form.courses_completed or '0' }}">
            </div>
        </div>
        <div class="form-row">
            <div class="form-group">
                <label for="training_hours">Training Hours (this year)</label>
                <input type="number" name="training_hours" id="training_hours" min="0" max="2000" placeholder="e.g. 40" value="{{ form.training_hours or '0' }}">
            </div>
            <div class="form-group">
                <label for="skills_score">Skills Rating (1–5)</label>
                <select name="skills_score" id="skills_score">
                    <option value="">— Optional —</option>
                    <option value="1">1 — Beginner</option>
                    <option value="2">2 — Below Average</option>
                    <option value="3">3 — Average</option>
                    <option value="4">4 — Good</option>
                    <option value="5">5 — Excellent</option>
                </select>
            </div>
        </div>
        <div class="form-group" style="grid-column: 1 / -1;">
            <label for="manager_notes">Manager Notes</label>
            <textarea name="manager_notes" id="manager_notes" rows="3" placeholder="Optional review notes from the manager...">{{ form.manager_notes or '' }}</textarea>
        </div>

        <!-- ═══════════════════════════════════════════════════════ -->
        <!-- PHASE 2: File Uploads Section                            -->
        <!-- ═══════════════════════════════════════════════════════ -->
        <div class="section-divider"></div>
        <h3 class="form-section-title">
            <span class="section-icon">📎</span> Supporting Documents
            <small class="section-subtitle">Upload CV, certificates, and other documents (PDF/DOC/Image — Max 10MB each)</small>
        </h3>
        <div class="form-row">
            <div class="form-group">
                <label for="cv_file">📄 CV / Resume</label>
                <input type="file" name="cv_file" id="cv_file" accept=".pdf,.doc,.docx">
            </div>
            <div class="form-group">
                <label for="certificate_files">🏆 Certificates (multiple allowed)</label>
                <input type="file" name="certificate_files" id="certificate_files" accept=".pdf,.jpg,.jpeg,.png" multiple>
            </div>
        </div>
        <div class="form-row">
            <div class="form-group">
                <label for="course_files">📚 Course Records</label>
                <input type="file" name="course_files" id="course_files" accept=".pdf,.doc,.docx,.jpg,.jpeg,.png" multiple>
            </div>
            <div class="form-group">
                <label for="task_files">📋 Task / KPI Documents</label>
                <input type="file" name="task_files" id="task_files" accept=".pdf,.doc,.docx,.xlsx,.xls" multiple>
            </div>
        </div>

        <script>
        // PHASE 2: Job category → subtype dropdown
        const SUBTYPES = {
            {% for key, cat in job_categories.items() %}
            "{{ key }}": [{% for st in cat.subtypes %}"{{ st }}"{% if not loop.last %}, {% endif %}{% endfor %}],
            {% endfor %}
        };
        function updateSubtypes() {
            const cat = document.getElementById('job_category').value;
            const subSelect = document.getElementById('job_subtype');
            subSelect.innerHTML = '<option value="">— Select role —</option>';
            if (cat && SUBTYPES[cat]) {
                SUBTYPES[cat].forEach(s => {
                    const opt = document.createElement('option');
                    opt.value = s;
                    opt.textContent = s;
                    subSelect.appendChild(opt);
                });
            }
        }
        </script>

        <style>
        .section-divider {
            border-top: 2px solid #e2e8f0;
            margin: 30px 0 20px 0;
        }
        .form-section-title {
            color: #1e293b;
            font-size: 18px;
            font-weight: 700;
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .section-icon {
            font-size: 24px;
        }
        .section-subtitle {
            color: #64748b;
            font-size: 13px;
            font-weight: 400;
            margin-left: auto;
        }
        .required {
            color: #dc2626;
        }
        input[type="file"] {
            padding: 8px;
            border: 2px dashed #cbd5e1;
            border-radius: 8px;
            background: #f8fafc;
            cursor: pointer;
        }
        input[type="file"]:hover {
            border-color: #3b82f6;
            background: #eff6ff;
        }
        textarea {
            width: 100%;
            padding: 10px;
            border: 1px solid #cbd5e1;
            border-radius: 8px;
            font-family: inherit;
            font-size: 14px;
            resize: vertical;
        }
        </style>
'''

# Inject new sections before the submit button
# Find <button type="submit"> or <input type="submit"> in the form
button_pattern = re.compile(r'(<button[^>]*type=["\']submit["\'][^>]*>|<input[^>]*type=["\']submit["\'][^>]*>)', re.IGNORECASE)
match = button_pattern.search(html)
if match and 'PHASE 2' not in html:
    # Insert before the submit button line
    button_pos = match.start()
    # Find start of the button's parent line
    line_start = html.rfind('\n', 0, button_pos) + 1
    html = html[:line_start] + new_sections + '\n' + html[line_start:]
    print("  ✅ Injected Phase 2 sections (Job Role, Performance, File Uploads)")
elif 'PHASE 2' in html:
    print("  ℹ️  Phase 2 sections already in HTML")
else:
    print("  ⚠️  Could not find submit button to inject sections")

with open(INDEX_HTML, 'w', encoding='utf-8') as f:
    f.write(html)

# ═══════════════════════════════════════════════════════
# Done
# ═══════════════════════════════════════════════════════
print("\n" + "="*65)
print("  ✅ PHASE 2 COMPLETE!")
print("="*65)
print("""
📋 Summary:
  ✅ Database: prediction_documents table created
  ✅ Database: 11 new columns added to predictions
  ✅ Code: app.py patched (job categories, file upload, risk adjustment)
  ✅ UI: index.html enhanced with 3 new sections:
       1️⃣  Job Role (3 categories + 19 sub-types)
       2️⃣  Performance Data (tasks, certs, training, skills)
       3️⃣  File Uploads (CV, certificates, courses, KPIs)

🚀 Next:
   lsof -ti:5002 | xargs kill -9 && python3 app.py
   Then open: http://127.0.0.1:5002/predict
""")
