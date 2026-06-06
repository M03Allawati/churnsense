"""
🎯 ULTRA REDESIGN — Stepper Wizard for /predict
=========================================================================
Transforms the long, scrolling /predict page into a 5-step wizard:

  Step 1: Mode Selection  → Existing Employee or Quick New
  Step 2: Employee Info   → search/auto-fill OR manual entry
  Step 3: Workload        → overtime, distance, balance, satisfaction
  Step 4: Performance     → 4 categories (optional)
  Step 5: Documents       → uploads + submit

Fixes:
  ✅ Department list unified (matches employee_profiles)
  ✅ Specific Role unified
  ✅ Long scroll eliminated (each step = single screen)
  ✅ Validation per step
  ✅ Progress bar
  ✅ Mobile-friendly

Run from CHURN copy 3/web folder:
    python3 ULTRA_WIZARD.py
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"
INDEX_HTML = TEMPLATES_DIR / "index.html"

print("="*72)
print("  🎯 ULTRA WIZARD — Stepper Redesign for /predict")
print("="*72 + "\n")

# Backups
shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_wizard'))
shutil.copy(INDEX_HTML, INDEX_HTML.with_suffix('.html.bak_wizard'))
print("💾 Backups created\n")

# ═══════════════════════════════════════════════════════════════
# Read existing files
# ═══════════════════════════════════════════════════════════════
with open(APP_PY, 'r') as f:
    code = f.read()
with open(INDEX_HTML, 'r') as f:
    html = f.read()

# ═══════════════════════════════════════════════════════════════
# STEP A: Backend - Update Department lists in /predict
# ═══════════════════════════════════════════════════════════════
print("🔨 Step A: Unifying Department lists in app.py ...\n")

# Define unified lists (matches employee_profiles)
UNIFIED_DEPARTMENTS = [
    'Finance', 'HR', 'IT', 'Sales', 'Education',
    'Administration', 'Operations', 'Marketing', 'Library', 'Computing'
]

# Add DEPT_MAP if not present (used by predict route to encode dept→int)
# Look for existing DEPT_MAP
if 'DEPT_MAP_UNIFIED' not in code:
    unified_map_code = '''

# ═══════════════════════════════════════════════════════════════
#  UNIFIED Department mapping (Phase 2.5)
# ═══════════════════════════════════════════════════════════════
DEPT_MAP_UNIFIED = {
    'Finance': 0, 'HR': 1, 'IT': 2, 'Sales': 3, 'Education': 4,
    'Administration': 5, 'Operations': 6, 'Marketing': 7,
    'Library': 8, 'Computing': 9,
}
DEPT_LIST_UNIFIED = ['Finance', 'HR', 'IT', 'Sales', 'Education',
                      'Administration', 'Operations', 'Marketing',
                      'Library', 'Computing']

# Map ID -> department name (reverse lookup)
DEPT_ID_TO_NAME = {v: k for k, v in DEPT_MAP_UNIFIED.items()}

# Job category -> Specific roles (UNIFIED)
SPECIFIC_ROLES_UNIFIED = {
    'academic': [
        'Lecturer', 'Senior Lecturer', 'Assistant Professor',
        'Associate Professor', 'Professor', 'HoD',
        'Research Fellow', 'Teaching Assistant',
    ],
    'administrative': [
        'HR Officer', 'HR Manager', 'HR Director',
        'Finance Officer', 'Finance Manager', 'Accountant',
        'Registrar', 'Admissions Officer', 'Marketing Manager',
        'Operations Manager', 'Administrative Assistant',
    ],
    'support': [
        'IT Technician', 'IT Manager', 'Network Engineer',
        'System Administrator', 'Help Desk', 'Librarian',
        'Library Assistant', 'Maintenance', 'Security',
        'Cleaning Staff', 'Driver',
    ],
}

'''
    # Inject before the first @app.route
    first_route = code.find('\n@app.route(')
    if first_route > 0:
        code = code[:first_route] + unified_map_code + code[first_route:]
        print("  ✅ DEPT_MAP_UNIFIED + SPECIFIC_ROLES_UNIFIED added")
    else:
        print("  ⚠️  Could not find injection point for unified maps")
else:
    print("  ℹ️  Unified maps already present")

# Now make sure the /predict route passes these to the template
# Find the render_template call for predict GET
render_pat = re.compile(
    r"(return render_template\('index\.html',\s*result=result"
    r"(?:[^()]|\([^)]*\))*?)\)",
    re.DOTALL
)
matches = list(render_pat.finditer(code))
for m in matches:
    full = m.group(0)
    if 'dept_list=' not in full:
        inner = m.group(1).rstrip().rstrip(',')
        new_call = inner + ', dept_list=DEPT_LIST_UNIFIED, specific_roles=SPECIFIC_ROLES_UNIFIED)'
        code = code.replace(full, new_call, 1)
        print("  ✅ Added dept_list + specific_roles to render_template")
        break

# Also the error render
err_render = re.compile(
    r"(return render_template\('index\.html',\s*error=error,\s*form=form,\s*\n\s*"
    r"result=None,\s*hr_recipients=hr_recipients,\s*email_sent=False"
    r"(?:[^()]|\([^)]*\))*?)\)",
    re.DOTALL
)
m = err_render.search(code)
if m and 'dept_list=' not in m.group(0):
    new_call = m.group(1) + ', dept_list=DEPT_LIST_UNIFIED, specific_roles=SPECIFIC_ROLES_UNIFIED'
    code = code.replace(m.group(0), new_call + ')', 1)
    print("  ✅ Added dept_list to error render")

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
# STEP B: Replace the form in index.html with Wizard
# ═══════════════════════════════════════════════════════════════
print("🔨 Step B: Building the Wizard UI in index.html ...\n")

# We will inject the wizard right BEFORE the existing <form...predict...>
# We'll ALSO wrap the form so it can be controlled by JS

# Find the form opening tag
form_open_match = re.search(
    r'<form[^>]*method=["\']post["\'][^>]*>',
    html, re.IGNORECASE
)
if not form_open_match:
    print("  ❌ Could not find predict <form>")
    sys.exit(1)

# Find the form closing
form_close_idx = html.find('</form>', form_open_match.end())
if form_close_idx < 0:
    print("  ❌ Could not find </form>")
    sys.exit(1)

print(f"  Found form: open at {form_open_match.start()}, close at {form_close_idx}")

# Build the wizard CSS
wizard_css = '''

/* ═══════════════════════════════════════════════════════════════
   ULTRA WIZARD — Stepper Design
   ═══════════════════════════════════════════════════════════════ */

/* Hide all wizard steps initially, only show active */
.wiz-step { display: none; }
.wiz-step.active { display: block; }

/* Progress bar */
.wiz-progress {
  margin: 0 0 1.4rem 0;
  padding: 0;
}
.wiz-steps-bar {
  display: flex;
  align-items: center;
  gap: 0;
  position: relative;
  margin-bottom: 0.5rem;
}
.wiz-step-dot {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  position: relative;
  cursor: default;
}
.wiz-step-dot::before {
  content: '';
  position: absolute;
  top: 14px;
  left: -50%;
  right: 50%;
  height: 2px;
  background: var(--bd2);
  z-index: 0;
}
.wiz-step-dot:first-child::before { display: none; }
.wiz-step-dot.done::before,
.wiz-step-dot.active::before {
  background: linear-gradient(90deg, #22c55e, #3b82f6);
}
.wiz-step-num {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: var(--s2);
  border: 2px solid var(--bd2);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--mut);
  position: relative;
  z-index: 1;
  transition: all 0.3s ease;
}
.wiz-step-dot.active .wiz-step-num {
  background: #3b82f6;
  border-color: #3b82f6;
  color: white;
  box-shadow: 0 0 0 4px rgba(59,130,246,0.2);
  transform: scale(1.05);
}
.wiz-step-dot.done .wiz-step-num {
  background: #22c55e;
  border-color: #22c55e;
  color: white;
}
.wiz-step-dot.done .wiz-step-num::after {
  content: '✓';
  font-size: 0.9rem;
}
.wiz-step-dot.done .wiz-step-num span { display: none; }

.wiz-step-label {
  margin-top: 0.4rem;
  font-size: 0.68rem;
  color: var(--mut);
  text-align: center;
  font-weight: 500;
  line-height: 1.3;
}
.wiz-step-dot.active .wiz-step-label,
.wiz-step-dot.done .wiz-step-label {
  color: var(--text);
}

/* Step header */
.wiz-header {
  margin-bottom: 1rem;
}
.wiz-step-counter {
  font-size: 0.7rem;
  color: var(--mut);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 0.2rem;
}
.wiz-step-title {
  font-size: 1.1rem;
  font-weight: 700;
  color: var(--text);
  margin: 0 0 0.3rem 0;
  letter-spacing: -0.01em;
}
.wiz-step-desc {
  font-size: 0.8rem;
  color: var(--mut);
  line-height: 1.45;
}

/* Mode selector cards (Step 1) */
.mode-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 1rem;
  margin: 1.4rem 0;
}
.mode-card {
  background: var(--s1);
  border: 2px solid var(--bd2);
  border-radius: 14px;
  padding: 1.5rem 1.2rem;
  cursor: pointer;
  transition: all 0.2s ease;
  text-align: center;
  position: relative;
}
.mode-card:hover {
  border-color: var(--ac);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0,0,0,0.15);
}
.mode-card.selected {
  border-color: #3b82f6;
  background: linear-gradient(135deg, rgba(59,130,246,0.1), rgba(124,58,237,0.06));
}
.mode-card.selected::after {
  content: '✓';
  position: absolute;
  top: 0.7rem;
  right: 0.7rem;
  width: 22px; height: 22px;
  background: #3b82f6;
  color: white;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 0.75rem;
  font-weight: 700;
}
.mode-card-icon {
  font-size: 2.6rem;
  margin-bottom: 0.7rem;
  display: block;
}
.mode-card-title {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text);
  margin-bottom: 0.4rem;
}
.mode-card-desc {
  font-size: 0.78rem;
  color: var(--mut);
  line-height: 1.5;
}
.mode-card-meta {
  margin-top: 0.7rem;
  padding-top: 0.7rem;
  border-top: 1px solid var(--bd);
  font-size: 0.7rem;
  color: var(--mut);
  font-style: italic;
}

/* Step navigation */
.wiz-nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.7rem;
  margin-top: 1.4rem;
  padding-top: 1.2rem;
  border-top: 1px solid var(--bd);
}
.wiz-nav-info {
  flex: 1;
  font-size: 0.75rem;
  color: var(--mut);
}
.btn-wiz {
  padding: 0.65rem 1.4rem;
  font-size: 0.88rem;
  font-weight: 600;
  border-radius: 10px;
  cursor: pointer;
  border: none;
  transition: all 0.2s ease;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
}
.btn-wiz-back {
  background: var(--s2);
  color: var(--text);
  border: 1px solid var(--bd2);
}
.btn-wiz-back:hover { background: var(--bd); }
.btn-wiz-next {
  background: linear-gradient(135deg, #3b82f6, #1e40af);
  color: white;
  box-shadow: 0 2px 6px rgba(59,130,246,0.3);
}
.btn-wiz-next:hover { transform: translateY(-1px); box-shadow: 0 4px 12px rgba(59,130,246,0.4); }
.btn-wiz-next:disabled {
  opacity: 0.4;
  cursor: not-allowed;
  transform: none;
  box-shadow: none;
}
.btn-wiz-submit {
  background: linear-gradient(135deg, #22c55e, #16a34a);
  color: white;
  box-shadow: 0 2px 6px rgba(34,197,94,0.3);
  font-weight: 700;
}
.btn-wiz-submit:hover { transform: translateY(-1px); box-shadow: 0 4px 12px rgba(34,197,94,0.4); }

/* Selected employee badge (when Existing mode chosen) */
.wiz-selected-emp {
  margin: 0.8rem 0;
  padding: 0.7rem 1rem;
  background: rgba(34,197,94,0.1);
  border: 1px solid rgba(34,197,94,0.3);
  border-radius: 10px;
  display: flex;
  align-items: center;
  gap: 0.7rem;
}
.wiz-selected-emp .se-check {
  width: 26px; height: 26px;
  background: #22c55e;
  color: white;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-weight: 700;
}
.wiz-selected-emp .se-name { font-weight: 600; }
.wiz-selected-emp .se-meta { font-size: 0.72rem; color: var(--mut); margin-top: 0.1rem; }

/* Step error message */
.wiz-error {
  background: rgba(239,68,68,0.1);
  border-left: 3px solid #ef4444;
  padding: 0.7rem 1rem;
  border-radius: 6px;
  font-size: 0.8rem;
  color: #fca5a5;
  margin-top: 0.7rem;
  display: none;
}
.wiz-error.show { display: block; }

/* Validation - field marked invalid */
.wiz-invalid { border-color: #ef4444 !important; }

/* Mobile responsive */
@media (max-width: 600px) {
  .wiz-step-label { font-size: 0.6rem; }
  .wiz-step-num { width: 24px; height: 24px; font-size: 0.7rem; }
  .wiz-step-title { font-size: 0.95rem; }
  .wiz-step-desc { font-size: 0.74rem; }
  .mode-cards { grid-template-columns: 1fr; gap: 0.7rem; }
  .mode-card { padding: 1.2rem 1rem; }
  .mode-card-icon { font-size: 2.2rem; }
  .btn-wiz { padding: 0.55rem 1rem; font-size: 0.82rem; }
}
'''

# Build the WIZARD HTML structure
wizard_html = '''

  <div class="wiz-progress">
    <div class="wiz-steps-bar">
      <div class="wiz-step-dot active" data-step="1">
        <div class="wiz-step-num"><span>1</span></div>
        <div class="wiz-step-label">Mode</div>
      </div>
      <div class="wiz-step-dot" data-step="2">
        <div class="wiz-step-num"><span>2</span></div>
        <div class="wiz-step-label">Profile</div>
      </div>
      <div class="wiz-step-dot" data-step="3">
        <div class="wiz-step-num"><span>3</span></div>
        <div class="wiz-step-label">Workload</div>
      </div>
      <div class="wiz-step-dot" data-step="4">
        <div class="wiz-step-num"><span>4</span></div>
        <div class="wiz-step-label">Performance</div>
      </div>
      <div class="wiz-step-dot" data-step="5">
        <div class="wiz-step-num"><span>5</span></div>
        <div class="wiz-step-label">Submit</div>
      </div>
    </div>
  </div>

  <input type="hidden" name="prediction_mode" id="prediction_mode" value="">
  <input type="hidden" name="employee_profile_id" id="employee_profile_id" value="">

  {# ══════════════════════════════════════════════════════════
     STEP 1: Mode Selection
     ══════════════════════════════════════════════════════════ #}
  <div class="wiz-step active" data-step="1">
    <div class="wiz-header">
      <div class="wiz-step-counter">Step 1 of 5</div>
      <h2 class="wiz-step-title">How would you like to start?</h2>
      <p class="wiz-step-desc">Choose how to begin your churn risk analysis.</p>
    </div>

    <div class="mode-cards">
      <div class="mode-card" data-mode="existing" id="mode-existing">
        <span class="mode-card-icon">🔍</span>
        <div class="mode-card-title">Existing Employee</div>
        <div class="mode-card-desc">Pick from the employee database. Auto-fills profile info. Prediction is saved to their history.</div>
        <div class="mode-card-meta">Recommended for employee evaluation</div>
      </div>
      <div class="mode-card" data-mode="quick" id="mode-quick">
        <span class="mode-card-icon">➕</span>
        <div class="mode-card-title">Quick New</div>
        <div class="mode-card-desc">Run a one-off prediction without creating a profile. Useful for candidate screening or hypothetical scenarios.</div>
        <div class="mode-card-meta">No profile saved</div>
      </div>
    </div>

    <div class="wiz-error" id="err-step1">Please select a mode to continue.</div>

    <div class="wiz-nav">
      <div class="wiz-nav-info">Choose a mode above</div>
      <button type="button" class="btn-wiz btn-wiz-next" onclick="wizNext(1)">Continue →</button>
    </div>
  </div>

  {# ══════════════════════════════════════════════════════════
     STEP 2: Employee Profile
     ══════════════════════════════════════════════════════════ #}
  <div class="wiz-step" data-step="2">
    <div class="wiz-header">
      <div class="wiz-step-counter">Step 2 of 5</div>
      <h2 class="wiz-step-title" id="step2-title">Employee Profile</h2>
      <p class="wiz-step-desc" id="step2-desc">Enter the employee\'s basic information.</p>
    </div>

    {# Existing mode: search box #}
    <div id="existing-search-box" style="display:none;">
      <div class="phase2-lookup" style="margin-top:0;">
        <div class="p2-head">
          <span class="p2-icon">🔍</span>
          <div>
            <div class="p2-title">Search Employee</div>
            <div class="p2-sub">Type a name or employee code to auto-fill the form.</div>
          </div>
        </div>
        <div class="p2-search-wrap">
          <input type="text" id="p2-search" placeholder="e.g. Ahmed or EMP-001" autocomplete="off">
          <div id="p2-results" class="p2-results"></div>
        </div>
        <div id="p2-selected" class="wiz-selected-emp" style="display:none;">
          <span class="se-check">✓</span>
          <div class="se-info" style="flex:1;">
            <div class="se-name"></div>
            <div class="se-meta"></div>
          </div>
          <button type="button" class="btn-mini" id="p2-clear">Clear</button>
        </div>
      </div>
    </div>

    <div class="grid">
      <div class="fg">
        <label>Employee Name {% if not form.employee_name %}<span style="color:var(--mut);font-weight:400;">(optional)</span>{% endif %}</label>
        <input type="text" name="employee_name" value="{{ form.employee_name or '' }}" placeholder="Full name">
      </div>
      <div class="fg">
        <label>Age *</label>
        <input type="number" name="age" min="18" max="80" value="{{ form.age or '' }}" required>
      </div>
      <div class="fg">
        <label>Annual Salary (OMR) *</label>
        <input type="number" name="salary" step="0.01" min="0" value="{{ form.salary or '' }}" required>
      </div>
      <div class="fg">
        <label>Years at Company *</label>
        <input type="number" name="years" min="0" max="50" value="{{ form.years or '' }}" required>
      </div>
      <div class="fg">
        <label>Department *</label>
        <select name="dept" required>
          <option value="" disabled {% if not form.dept %}selected{% endif %}>— Select —</option>
          {% for d in dept_list %}
          <option value="{{ loop.index0 }}" {% if form.dept|string == loop.index0|string %}selected{% endif %}>{{ d }}</option>
          {% endfor %}
        </select>
      </div>
      <div class="fg">
        <label>Job Category *</label>
        <select name="job_category" id="job_category_sel" required>
          <option value="" disabled {% if not form.job_category %}selected{% endif %}>— Select —</option>
          <option value="academic" {% if form.job_category == 'academic' %}selected{% endif %}>Academic</option>
          <option value="administrative" {% if form.job_category == 'administrative' %}selected{% endif %}>Administrative</option>
          <option value="support" {% if form.job_category == 'support' %}selected{% endif %}>Support</option>
        </select>
      </div>
      <div class="fg full">
        <label>Specific Role <span style="color:var(--mut);font-weight:400;">(optional)</span></label>
        <select name="job_subtype" id="job_subtype_sel">
          <option value="">— Pick category first —</option>
        </select>
      </div>
    </div>

    <div class="wiz-error" id="err-step2">Please fill all required fields.</div>

    <div class="wiz-nav">
      <button type="button" class="btn-wiz btn-wiz-back" onclick="wizBack(2)">← Back</button>
      <button type="button" class="btn-wiz btn-wiz-next" onclick="wizNext(2)">Continue →</button>
    </div>
  </div>

  {# ══════════════════════════════════════════════════════════
     STEP 3: Workload & Engagement
     ══════════════════════════════════════════════════════════ #}
  <div class="wiz-step" data-step="3">
    <div class="wiz-header">
      <div class="wiz-step-counter">Step 3 of 5</div>
      <h2 class="wiz-step-title">Workload &amp; Engagement</h2>
      <p class="wiz-step-desc">Information about working conditions and satisfaction.</p>
    </div>

    <div class="grid">
      <div class="fg">
        <label>Work-Life Balance *</label>
        <select name="balance" required>
          <option value="" disabled {% if not form.balance %}selected{% endif %}>— Select —</option>
          <option value="1" {% if form.balance == "1" %}selected{% endif %}>1 — Poor</option>
          <option value="2" {% if form.balance == "2" %}selected{% endif %}>2 — Fair</option>
          <option value="3" {% if form.balance == "3" %}selected{% endif %}>3 — Good</option>
          <option value="4" {% if form.balance == "4" %}selected{% endif %}>4 — Excellent</option>
        </select>
      </div>
      <div class="fg">
        <label>Job Satisfaction *</label>
        <select name="job_satisfaction" required>
          <option value="" disabled {% if not form.job_satisfaction %}selected{% endif %}>— Select —</option>
          <option value="1" {% if form.job_satisfaction == "1" %}selected{% endif %}>1 — Very Low</option>
          <option value="2" {% if form.job_satisfaction == "2" %}selected{% endif %}>2 — Low</option>
          <option value="3" {% if form.job_satisfaction == "3" %}selected{% endif %}>3 — Good</option>
          <option value="4" {% if form.job_satisfaction == "4" %}selected{% endif %}>4 — Very High</option>
        </select>
      </div>
      <div class="fg">
        <label>Performance Rating *</label>
        <select name="performance" required>
          <option value="" disabled {% if not form.performance %}selected{% endif %}>— Select —</option>
          <option value="1" {% if form.performance == "1" %}selected{% endif %}>1 — Needs Improvement</option>
          <option value="2" {% if form.performance == "2" %}selected{% endif %}>2 — Meets Expectations</option>
          <option value="3" {% if form.performance == "3" %}selected{% endif %}>3 — Exceeds Expectations</option>
          <option value="4" {% if form.performance == "4" %}selected{% endif %}>4 — Outstanding</option>
        </select>
      </div>
      <div class="fg">
        <label>Years Since Promotion *</label>
        <input type="number" name="last_promo" min="0" max="30" value="{{ form.last_promo or '0' }}" required>
      </div>
      <div class="fg">
        <label>Overtime *</label>
        <select name="overtime" required>
          <option value="" disabled {% if not form.overtime %}selected{% endif %}>— Select —</option>
          <option value="0" {% if form.overtime == "0" %}selected{% endif %}>No</option>
          <option value="1" {% if form.overtime == "1" %}selected{% endif %}>Yes</option>
        </select>
      </div>
      <div class="fg">
        <label>Monthly Overtime (hours) *</label>
        <input type="number" name="monthly_ot" min="0" max="100" value="{{ form.monthly_ot or '0' }}" required>
      </div>
      <div class="fg full">
        <label>Distance from Home (km) *</label>
        <input type="number" name="distance" min="0" max="200" value="{{ form.distance or '0' }}" required>
      </div>
    </div>

    <div class="wiz-error" id="err-step3">Please fill all required fields.</div>

    <div class="wiz-nav">
      <button type="button" class="btn-wiz btn-wiz-back" onclick="wizBack(3)">← Back</button>
      <button type="button" class="btn-wiz btn-wiz-next" onclick="wizNext(3)">Continue →</button>
    </div>
  </div>

  {# ══════════════════════════════════════════════════════════
     STEP 4: Performance Evaluation (Optional)
     ══════════════════════════════════════════════════════════ #}
  <div class="wiz-step" data-step="4">
    <div class="wiz-header">
      <div class="wiz-step-counter">Step 4 of 5 · Optional</div>
      <h2 class="wiz-step-title">Performance Evaluation</h2>
      <p class="wiz-step-desc">Rate the employee on each category. You can skip this step entirely.</p>
    </div>

    {# Compact stats summary - tasks/certs/etc #}
    <details class="perf-cat" id="cat-basic">
      <summary>
        <span class="cat-emoji">📋</span>
        <span class="cat-name">Basic Stats</span>
        <span class="cat-weight">Optional</span>
        <span class="cat-toggle">▼</span>
      </summary>
      <div class="perf-body">
        <div class="num-grid">
          <div class="fg-mini"><label>Tasks Assigned</label><input type="number" name="tasks_assigned" min="0" value="{{ form.tasks_assigned or '0' }}"></div>
          <div class="fg-mini"><label>Tasks Completed</label><input type="number" name="tasks_completed" min="0" value="{{ form.tasks_completed or '0' }}"></div>
          <div class="fg-mini"><label>Certifications</label><input type="number" name="certs_count" min="0" value="{{ form.certs_count or '0' }}"></div>
          <div class="fg-mini"><label>Courses Completed</label><input type="number" name="courses_count" min="0" value="{{ form.courses_count or '0' }}"></div>
          <div class="fg-mini"><label>Training Hours</label><input type="number" name="training_hrs" min="0" value="{{ form.training_hrs or '0' }}"></div>
        </div>
      </div>
    </details>

    {# Performance categories (existing Phase 2 fields) #}
    <details class="perf-cat" id="cat-teaching">
      <summary>
        <span class="cat-emoji">📚</span>
        <span class="cat-name">Teaching &amp; Academic Support</span>
        <span class="cat-weight">55%</span>
        <span class="cat-toggle">▼</span>
      </summary>
      <div class="perf-body">
        {% set teach_items = [
          ('teach_knowledge', 'Knowledge of teaching field'),
          ('teach_preparation', 'Class preparation &amp; management'),
          ('teach_materials', 'Quality of teaching materials'),
          ('teach_communication', 'Student communication &amp; availability'),
          ('teach_examination', 'Student examination quality'),
          ('teach_presentation', 'Presentation &amp; engagement skills'),
        ] %}
        {% for fname, label in teach_items %}
        <div class="rating-row">
          <label>{{ label|safe }}</label>
          <div class="star-pick">
            {% for n in range(1, 6) %}
            <label class="star-opt">
              <input type="radio" name="{{ fname }}" value="{{ n }}" {% if form.get(fname)|string == n|string %}checked{% endif %}>
              <span>★</span>
            </label>
            {% endfor %}
          </div>
        </div>
        {% endfor %}
      </div>
    </details>

    <details class="perf-cat" id="cat-research">
      <summary>
        <span class="cat-emoji">🔬</span>
        <span class="cat-name">Research &amp; Scholar Activities</span>
        <span class="cat-weight">20%</span>
        <span class="cat-toggle">▼</span>
      </summary>
      <div class="perf-body">
        <div class="num-grid">
          <div class="fg-mini"><label>Publications</label><input type="number" name="research_publications" min="0" value="{{ form.research_publications or '0' }}"></div>
          <div class="fg-mini"><label>Research Projects</label><input type="number" name="research_projects" min="0" value="{{ form.research_projects or '0' }}"></div>
          <div class="fg-mini"><label>Memberships</label><input type="number" name="research_memberships" min="0" value="{{ form.research_memberships or '0' }}"></div>
          <div class="fg-mini"><label>Affiliations</label><input type="number" name="research_affiliations" min="0" value="{{ form.research_affiliations or '0' }}"></div>
        </div>
      </div>
    </details>

    <details class="perf-cat" id="cat-personal">
      <summary>
        <span class="cat-emoji">💼</span>
        <span class="cat-name">Personal Effectiveness</span>
        <span class="cat-weight">20%</span>
        <span class="cat-toggle">▼</span>
      </summary>
      <div class="perf-body">
        {% set personal_items = [
          ('personal_planning', 'Planning &amp; organisation'),
          ('personal_time', 'Time management'),
          ('personal_commitment', 'Commitment to work success'),
          ('personal_initiative', 'Initiative &amp; new ideas'),
        ] %}
        {% for fname, label in personal_items %}
        <div class="rating-row">
          <label>{{ label|safe }}</label>
          <div class="star-pick">
            {% for n in range(1, 6) %}
            <label class="star-opt">
              <input type="radio" name="{{ fname }}" value="{{ n }}" {% if form.get(fname)|string == n|string %}checked{% endif %}>
              <span>★</span>
            </label>
            {% endfor %}
          </div>
        </div>
        {% endfor %}
      </div>
    </details>

    <details class="perf-cat" id="cat-community">
      <summary>
        <span class="cat-emoji">🏛️</span>
        <span class="cat-name">College &amp; Community Services</span>
        <span class="cat-weight">5%</span>
        <span class="cat-toggle">▼</span>
      </summary>
      <div class="perf-body">
        <div class="num-grid">
          <div class="fg-mini"><label>Associations</label><input type="number" name="community_associations" min="0" value="{{ form.community_associations or '0' }}"></div>
          <div class="fg-mini"><label>Media Events</label><input type="number" name="community_media" min="0" value="{{ form.community_media or '0' }}"></div>
          <div class="fg-mini"><label>Committees</label><input type="number" name="community_committees" min="0" value="{{ form.community_committees or '0' }}"></div>
        </div>
      </div>
    </details>

    {# Live Composite Score #}
    <div class="composite-display" id="composite-display" style="display:none;">
      <div class="cd-head">
        <span>🧮</span>
        <span>Live Composite Score</span>
        <span class="cd-score" id="cd-score-val">0%</span>
      </div>
      <div class="cd-breakdown">
        <div class="cd-cat"><span>Teaching</span><span id="cd-teach">0%</span></div>
        <div class="cd-cat"><span>Research</span><span id="cd-research">0%</span></div>
        <div class="cd-cat"><span>Personal</span><span id="cd-personal">0%</span></div>
        <div class="cd-cat"><span>Community</span><span id="cd-community">0%</span></div>
      </div>
      <div class="cd-level" id="cd-level"></div>
    </div>

    <div class="wiz-nav">
      <button type="button" class="btn-wiz btn-wiz-back" onclick="wizBack(4)">← Back</button>
      <button type="button" class="btn-wiz btn-wiz-next" onclick="wizNext(4)">Continue →</button>
    </div>
  </div>

  {# ══════════════════════════════════════════════════════════
     STEP 5: Documents & Submit
     ══════════════════════════════════════════════════════════ #}
  <div class="wiz-step" data-step="5">
    <div class="wiz-header">
      <div class="wiz-step-counter">Step 5 of 5 · Final</div>
      <h2 class="wiz-step-title">📎 Documents &amp; Submit</h2>
      <p class="wiz-step-desc">Upload any supporting documents (optional), review, and run the analysis.</p>
    </div>

    <div class="upload-grid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:0.8rem;">
      <div class="up-box">
        <label class="up-label">📄 CV / Resume <span style="font-size:0.7rem;color:var(--mut);">PDF/DOC</span></label>
        <input type="file" name="cv_file" accept=".pdf,.doc,.docx">
      </div>
      <div class="up-box">
        <label class="up-label">🏆 Certificates <span style="font-size:0.7rem;color:var(--mut);">PDF/Image</span></label>
        <input type="file" name="cert_file" accept=".pdf,.jpg,.jpeg,.png">
      </div>
      <div class="up-box">
        <label class="up-label">📚 Course Records <span style="font-size:0.7rem;color:var(--mut);">PDF/DOC</span></label>
        <input type="file" name="course_file" accept=".pdf,.doc,.docx,.jpg,.png">
      </div>
      <div class="up-box">
        <label class="up-label">📋 Tasks / KPIs <span style="font-size:0.7rem;color:var(--mut);">PDF/Excel</span></label>
        <input type="file" name="tasks_file" accept=".pdf,.doc,.docx,.xlsx,.xls">
      </div>
    </div>

    <div class="fg" style="margin-top:1rem;">
      <label>Manager Notes <span style="color:var(--mut);font-weight:400;">(optional)</span></label>
      <textarea name="manager_notes" rows="3" placeholder="Any context for the prediction...">{{ form.manager_notes or '' }}</textarea>
    </div>

    <div class="wiz-nav">
      <button type="button" class="btn-wiz btn-wiz-back" onclick="wizBack(5)">← Back</button>
      <button type="submit" class="btn-wiz btn-wiz-submit">🔮 Analyse Churn Risk</button>
    </div>
  </div>

'''

# Wizard JavaScript
wizard_js = '''
<script>
(function() {
  // ──────── State ────────
  let currentStep = 1;
  const totalSteps = 5;

  // ──────── Helpers ────────
  function getEl(sel) { return document.querySelector(sel); }
  function getAll(sel) { return document.querySelectorAll(sel); }

  function showStep(n) {
    getAll('.wiz-step').forEach(s => s.classList.remove('active'));
    const target = getEl('.wiz-step[data-step="' + n + '"]');
    if (target) target.classList.add('active');

    // Update progress
    getAll('.wiz-step-dot').forEach(d => {
      const num = parseInt(d.dataset.step);
      d.classList.remove('active', 'done');
      if (num < n) d.classList.add('done');
      else if (num === n) d.classList.add('active');
    });

    currentStep = n;
    // Scroll to top of form
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function showError(stepNum, msg) {
    const e = getEl('#err-step' + stepNum);
    if (e) {
      if (msg) e.textContent = msg;
      e.classList.add('show');
      setTimeout(() => e.classList.remove('show'), 4500);
    }
  }

  function validateStep(n) {
    if (n === 1) {
      const mode = getEl('#prediction_mode').value;
      if (!mode) { showError(1, 'Please select a mode (Existing or Quick) to continue.'); return false; }
      return true;
    }
    if (n === 2) {
      const required = ['age', 'salary', 'years', 'dept', 'job_category'];
      for (const name of required) {
        const f = document.querySelector('[name="' + name + '"]');
        if (!f || !f.value) {
          if (f) f.classList.add('wiz-invalid');
          showError(2, 'Please fill all required fields.');
          return false;
        } else {
          f.classList.remove('wiz-invalid');
        }
      }
      return true;
    }
    if (n === 3) {
      const required = ['balance', 'job_satisfaction', 'performance', 'last_promo', 'overtime', 'monthly_ot', 'distance'];
      for (const name of required) {
        const f = document.querySelector('[name="' + name + '"]');
        if (!f || f.value === '' || f.value === null) {
          if (f) f.classList.add('wiz-invalid');
          showError(3, 'Please fill all required fields.');
          return false;
        } else {
          f.classList.remove('wiz-invalid');
        }
      }
      return true;
    }
    return true;
  }

  window.wizNext = function(from) {
    if (!validateStep(from)) return;
    if (from < totalSteps) showStep(from + 1);
  };

  window.wizBack = function(from) {
    if (from > 1) showStep(from - 1);
  };

  // ──────── Step 1: Mode selection ────────
  getAll('.mode-card').forEach(card => {
    card.addEventListener('click', function() {
      getAll('.mode-card').forEach(c => c.classList.remove('selected'));
      this.classList.add('selected');
      const mode = this.dataset.mode;
      getEl('#prediction_mode').value = mode;
      // Update step 2 header
      const step2title = getEl('#step2-title');
      const step2desc = getEl('#step2-desc');
      const searchBox = getEl('#existing-search-box');
      if (mode === 'existing') {
        step2title.textContent = 'Find Employee';
        step2desc.textContent = 'Search to auto-fill from the database.';
        if (searchBox) searchBox.style.display = 'block';
      } else {
        step2title.textContent = 'New Employee Info';
        step2desc.textContent = 'Enter the employee\\'s basic information manually.';
        if (searchBox) searchBox.style.display = 'none';
        // Clear any selected employee
        getEl('#employee_profile_id').value = '';
        const sel = getEl('#p2-selected');
        if (sel) sel.style.display = 'none';
      }
    });
  });

  // ──────── Step 2: Job Category -> Specific Roles ────────
  const SPECIFIC_ROLES = {{ specific_roles|tojson }};
  const jobCat = getEl('#job_category_sel');
  const jobSub = getEl('#job_subtype_sel');

  function updateSubtypes() {
    const cat = jobCat ? jobCat.value : '';
    if (!jobSub) return;
    const roles = SPECIFIC_ROLES[cat] || [];
    const currentValue = jobSub.value;
    jobSub.innerHTML = '<option value="">— No specific role —</option>';
    roles.forEach(r => {
      const opt = document.createElement('option');
      opt.value = r;
      opt.textContent = r;
      if (r === currentValue) opt.selected = true;
      jobSub.appendChild(opt);
    });
  }
  if (jobCat) jobCat.addEventListener('change', updateSubtypes);
  if (jobCat && jobCat.value) updateSubtypes();

  // ──────── Smart Lookup (Search) ────────
  const searchInput = getEl('#p2-search');
  const resultsBox  = getEl('#p2-results');
  const empIdField  = getEl('#employee_profile_id');
  const selectedBox = getEl('#p2-selected');
  const clearBtn    = getEl('#p2-clear');
  let searchTimer  = null;

  if (searchInput) {
    searchInput.addEventListener('input', function() {
      clearTimeout(searchTimer);
      const q = this.value.trim();
      if (q.length < 1) { resultsBox.classList.remove('show'); return; }
      searchTimer = setTimeout(function() {
        fetch('/api/employees/search?q=' + encodeURIComponent(q))
          .then(r => r.json())
          .then(data => {
            const results = data.results || [];
            if (results.length === 0) {
              resultsBox.innerHTML = '<div class="p2-result-item" style="opacity:.6;cursor:default;">No matches</div>';
              resultsBox.classList.add('show');
              return;
            }
            resultsBox.innerHTML = results.map(r =>
              '<div class="p2-result-item" data-id="' + r.id + '">' +
                '<div class="p2-r-name">' + r.full_name + ' <span class="p2-r-code">' + r.employee_code + '</span></div>' +
                '<div class="p2-r-meta">' + (r.department || '') + ' · ' + (r.job_category || '') + (r.job_subtype ? ' · ' + r.job_subtype : '') + '</div>' +
              '</div>'
            ).join('');
            resultsBox.classList.add('show');
            resultsBox.querySelectorAll('.p2-result-item[data-id]').forEach(item => {
              item.addEventListener('click', function() { selectEmployee(this.dataset.id); });
            });
          });
      }, 250);
    });

    document.addEventListener('click', function(e) {
      if (resultsBox && !searchInput.contains(e.target) && !resultsBox.contains(e.target)) {
        resultsBox.classList.remove('show');
      }
    });
  }

  function selectEmployee(id) {
    fetch('/api/employees/' + id)
      .then(r => r.json())
      .then(emp => {
        if (emp.error) { alert('Could not fetch employee'); return; }
        empIdField.value = emp.id;
        selectedBox.querySelector('.se-name').textContent = emp.full_name + ' (' + emp.employee_code + ')';
        const meta = [emp.department, emp.job_category, emp.job_subtype].filter(x => x).join(' · ');
        selectedBox.querySelector('.se-meta').textContent = meta;
        selectedBox.style.display = 'flex';
        resultsBox.classList.remove('show');
        searchInput.value = '';

        // Auto-fill
        const setField = (name, val) => {
          const f = document.querySelector('[name="' + name + '"]');
          if (f && val != null) f.value = val;
        };
        setField('employee_name', emp.full_name);
        setField('age', emp.age);
        setField('salary', emp.salary);
        setField('years', emp.years_at_company);

        // Department: find by name
        if (emp.department) {
          const deptSel = document.querySelector('[name="dept"]');
          if (deptSel) {
            const opts = Array.from(deptSel.options);
            const match = opts.find(o => o.text.toLowerCase() === emp.department.toLowerCase());
            if (match) deptSel.value = match.value;
          }
        }
        // Category
        if (emp.job_category) {
          if (jobCat) jobCat.value = emp.job_category;
          updateSubtypes();
        }
        // Subtype
        if (emp.job_subtype && jobSub) {
          setTimeout(() => { jobSub.value = emp.job_subtype; }, 50);
        }

        // Adapt categories
        if (typeof adaptCategories === 'function') adaptCategories(emp.job_category);
      });
  }

  function adaptCategories(category) {
    const teach = getEl('#cat-teaching');
    const research = getEl('#cat-research');
    if (category === 'administrative' || category === 'support') {
      if (teach) teach.style.display = 'none';
      if (research) research.style.display = 'none';
    } else {
      if (teach) teach.style.display = '';
      if (research) research.style.display = '';
    }
  }
  window.adaptCategories = adaptCategories;

  if (clearBtn) {
    clearBtn.addEventListener('click', function() {
      empIdField.value = '';
      selectedBox.style.display = 'none';
      adaptCategories(null);
    });
  }

  // Also adapt when category dropdown changes
  if (jobCat) {
    jobCat.addEventListener('change', function() {
      adaptCategories(this.value);
    });
  }

  // ──────── Composite Score (Step 4) ────────
  function avgStars(names) {
    const vals = names.map(n => {
      const checked = document.querySelector('input[name="' + n + '"]:checked');
      return checked ? parseInt(checked.value) : null;
    }).filter(v => v != null);
    if (!vals.length) return null;
    return (vals.reduce((a,b) => a+b, 0) / vals.length) * 20;
  }
  function countScore(names, max) {
    const vals = names.map(n => {
      const el = document.querySelector('[name="' + n + '"]');
      return el ? (parseInt(el.value) || 0) : 0;
    });
    const total = vals.reduce((a,b) => a+b, 0);
    const cap = max * names.length;
    return cap ? Math.min(100, (total / cap) * 100) : null;
  }
  function computeAndShow() {
    const teaching = avgStars(['teach_knowledge','teach_preparation','teach_materials','teach_communication','teach_examination','teach_presentation']);
    const research = countScore(['research_publications','research_projects','research_memberships','research_affiliations'], 5);
    const personal = avgStars(['personal_planning','personal_time','personal_commitment','personal_initiative']);
    const community = countScore(['community_associations','community_media','community_committees'], 3);
    const weights = [];
    if (teaching !== null) weights.push([teaching, 0.55]);
    if (research !== null && research > 0) weights.push([research, 0.20]);
    if (personal !== null) weights.push([personal, 0.20]);
    if (community !== null && community > 0) weights.push([community, 0.05]);
    if (!weights.length) {
      const cd = getEl('#composite-display');
      if (cd) cd.style.display = 'none';
      return;
    }
    const totalW = weights.reduce((a,[s,w]) => a+w, 0);
    const composite = weights.reduce((a,[s,w]) => a + s*w, 0) / totalW;
    const cd = getEl('#composite-display');
    if (cd) cd.style.display = 'block';
    const scoreEl = getEl('#cd-score-val');
    if (scoreEl) scoreEl.textContent = composite.toFixed(0) + '%';
    const tEl = getEl('#cd-teach'), rEl = getEl('#cd-research'), pEl = getEl('#cd-personal'), commEl = getEl('#cd-community');
    if (tEl) tEl.textContent = (teaching !== null ? teaching.toFixed(0) : '—') + '%';
    if (rEl) rEl.textContent = (research !== null ? research.toFixed(0) : '—') + '%';
    if (pEl) pEl.textContent = (personal !== null ? personal.toFixed(0) : '—') + '%';
    if (commEl) commEl.textContent = (community !== null ? community.toFixed(0) : '—') + '%';
    let level = 'Unsatisfactory', color = '#ef4444';
    if (composite >= 90)      { level = '🌟 Exceptional';     color = '#22c55e'; }
    else if (composite >= 80) { level = '✨ Exceed Target';   color = '#22c55e'; }
    else if (composite >= 70) { level = '✅ Achieved Target'; color = '#3b82f6'; }
    else if (composite >= 60) { level = '⚠️ Need Improvement'; color = '#f59e0b'; }
    const levelEl = getEl('#cd-level');
    if (levelEl) { levelEl.textContent = level; levelEl.style.color = color; }
  }
  document.addEventListener('change', function(e) {
    if (e.target.name && (e.target.name.startsWith('teach_') || e.target.name.startsWith('research_') || e.target.name.startsWith('personal_') || e.target.name.startsWith('community_'))) {
      computeAndShow();
    }
  });
  document.addEventListener('input', function(e) {
    if (e.target.name && (e.target.name.startsWith('research_') || e.target.name.startsWith('community_'))) {
      computeAndShow();
    }
  });

  // Start at step 1
  showStep(1);
})();
</script>
'''

# ═══════════════════════════════════════════════════════════════
# Now perform the replacement
# ═══════════════════════════════════════════════════════════════
# Strategy: REPLACE everything between the form tags with the wizard

old_form_content = html[form_open_match.end():form_close_idx]
new_form_content = wizard_html

# Build the new HTML
html_new = (
    html[:form_open_match.end()] +
    new_form_content +
    html[form_close_idx:]
)

# Inject CSS - add into extra_styles block
style_block = re.search(r'(\{%\s*block\s+extra_styles\s*%\})(.*?)(\{%\s*endblock\s*%\})', html_new, re.DOTALL)
if style_block:
    new_styles = style_block.group(1) + style_block.group(2) + wizard_css + style_block.group(3)
    html_new = html_new.replace(style_block.group(0), new_styles, 1)
    print("  ✅ Wizard CSS injected")
elif '</style>' in html_new:
    html_new = html_new.replace('</style>', wizard_css + '\n</style>', 1)
    print("  ✅ Wizard CSS injected before </style>")

# Inject JS at end before {% endblock %}
endblocks = list(re.finditer(r'\{%\s*endblock\s*%\}', html_new))
if endblocks:
    # Find the LAST endblock
    last_eb = endblocks[-1]
    html_new = html_new[:last_eb.start()] + wizard_js + '\n' + html_new[last_eb.start():]
    print("  ✅ Wizard JS injected")

# Save
with open(INDEX_HTML, 'w') as f:
    f.write(html_new)

print("  ✅ index.html updated")

# Balance check
if_count = html_new.count('{% if ')
endif_count = html_new.count('{% endif %}')
print(f"\n  📊 Template balance: {if_count} {{% if %}} vs {endif_count} {{% endif %}}")

print()
print("="*72)
print("  🎉 WIZARD APPLIED!")
print("="*72)
print("""
📋 What's new:

  ✨ Step 1: Mode Selection (Existing OR Quick New)
  ✨ Step 2: Profile (auto-fills if Existing mode)
  ✨ Step 3: Workload & Engagement
  ✨ Step 4: Performance Evaluation (optional, 4 categories)
  ✨ Step 5: Documents + Submit

  ✅ Department list UNIFIED (10 options match employee_profiles)
  ✅ Specific Role UNIFIED (per-category dropdown)
  ✅ Progress bar at top
  ✅ Back/Continue navigation
  ✅ Validation per step
  ✅ Live composite score still works
  ✅ Mobile responsive

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Login → /predict
   2. See the 5-step wizard at the top
   3. Step 1: Click 'Existing Employee' or 'Quick New'
   4. Step 2: Fill / auto-fill
   5. Step 3: Workload
   6. Step 4: Skip or fill performance
   7. Step 5: Submit
""")
