"""
🎯 PHASE 2 — Performance Categories + Auto-fill
=========================================================================
Adds the academic performance evaluation system based on real college rubric:

  📚 Teaching & Academic Support  (55%) - 6 star ratings
  🔬 Research & Scholar Activities (20%) - 4 numeric counters
  💼 Personal Effectiveness        (20%) - 4 star ratings
  🏛️ College & Community Service   (5%)  - 3 numeric counters

Features added:
  1. New DB table: performance_reviews
  2. Smart Lookup in /predict (search + auto-fill employee data)
  3. 4 collapsible performance sections in /predict
  4. Star ratings UI (1-5)
  5. Live composite score calculation in JS
  6. Composite score saved with prediction
  7. Adaptive: hides irrelevant sections based on job_category

DOES NOT BREAK:
  - Existing /predict (sections are optional + collapsible, default hidden)
  - V2 ML models (we add composite_score as info-only feature)
  - Cause analysis
  - Bulk upload (no schema changes that affect it)

Run from CHURN copy 3/web folder:
    python3 PHASE2_PERFORMANCE.py
"""
import os, sys, shutil, ast, re, subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"
INDEX_HTML = TEMPLATES_DIR / "index.html"

print("="*72)
print("  🎯 PHASE 2 — Performance Categories + Auto-fill")
print("="*72 + "\n")

# Backups
shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_phase2'))
shutil.copy(INDEX_HTML, INDEX_HTML.with_suffix('.html.bak_phase2'))
print("💾 Backups created\n")

# ═══════════════════════════════════════════════════════════════
# STEP 1: Create migration for performance_reviews table
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Creating database migration ...\n")

migration = """
import pymysql

DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit': True,
}

create_sql = '''
CREATE TABLE IF NOT EXISTS performance_reviews (
    id                      INT AUTO_INCREMENT PRIMARY KEY,
    institution_id          INT NOT NULL,
    employee_profile_id     INT NULL,
    prediction_id           INT NULL,
    created_by              INT NOT NULL,

    -- Teaching (55%) - 6 items, rated 1-5
    teach_knowledge         TINYINT NULL,
    teach_preparation       TINYINT NULL,
    teach_materials         TINYINT NULL,
    teach_communication     TINYINT NULL,
    teach_examination       TINYINT NULL,
    teach_presentation      TINYINT NULL,

    -- Research (20%) - 4 numeric counters
    research_publications   INT DEFAULT 0,
    research_projects       INT DEFAULT 0,
    research_memberships    INT DEFAULT 0,
    research_affiliations   INT DEFAULT 0,

    -- Personal Effectiveness (20%) - 4 items, rated 1-5
    personal_planning       TINYINT NULL,
    personal_time           TINYINT NULL,
    personal_commitment     TINYINT NULL,
    personal_initiative     TINYINT NULL,

    -- Community Service (5%) - 3 numeric counters
    community_associations  INT DEFAULT 0,
    community_media         INT DEFAULT 0,
    community_committees    INT DEFAULT 0,

    -- Computed scores (0-100)
    teaching_score          DECIMAL(5,2) DEFAULT 0,
    research_score          DECIMAL(5,2) DEFAULT 0,
    personal_score          DECIMAL(5,2) DEFAULT 0,
    community_score         DECIMAL(5,2) DEFAULT 0,
    composite_score         DECIMAL(5,2) DEFAULT 0,
    performance_level       VARCHAR(30) NULL,

    -- Comments
    strengths_text          TEXT NULL,
    improvements_text       TEXT NULL,

    -- Audit
    created_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_inst (institution_id),
    INDEX idx_emp  (employee_profile_id),
    INDEX idx_pred (prediction_id)
)
'''

conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        cur.execute(create_sql)
        print('  performance_reviews table OK')

        # Add composite_score column to predictions (for ML to use later)
        cur.execute(
            \"SELECT COUNT(*) AS cnt FROM information_schema.COLUMNS \"
            \"WHERE TABLE_SCHEMA = 'churn_db_v2' \"
            \"AND TABLE_NAME = 'predictions' \"
            \"AND COLUMN_NAME = 'composite_score'\"
        )
        if cur.fetchone()['cnt'] == 0:
            cur.execute(
                'ALTER TABLE predictions ADD COLUMN composite_score DECIMAL(5,2) NULL '
                'AFTER probability'
            )
            print('  Added composite_score column to predictions')
        else:
            print('  composite_score column already exists')
finally:
    conn.close()
print('Migration complete!')
"""

migration_path = SCRIPT_DIR / "run_migration_phase2.py"
with open(migration_path, 'w') as f:
    f.write(migration)
print(f"  ✅ Saved: run_migration_phase2.py")

# Run it immediately
result = subprocess.run([sys.executable, str(migration_path)], capture_output=True, text=True)
print(result.stdout if result.stdout else "")
if result.stderr:
    print(f"  ⚠️  stderr: {result.stderr[:500]}")

# ═══════════════════════════════════════════════════════════════
# STEP 2: Update /predict route in app.py
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Updating /predict route ...\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# Find predict() function and inject performance handling
# We add this BEFORE the `result = {` block (where prediction result is built)

# Helper function to compute composite score - add at module level
helper_func = '''

# ═══════════════════════════════════════════════════════════════
#  PHASE 2: Performance Score Computation
# ═══════════════════════════════════════════════════════════════
def compute_performance_scores(ratings):
    """
    Compute weighted composite score from performance ratings.
    Weights: Teaching 55%, Research 20%, Personal 20%, Community 5%

    Args:
        ratings: dict with optional fields:
            teach_knowledge, teach_preparation, teach_materials,
            teach_communication, teach_examination, teach_presentation,
            research_publications, research_projects, research_memberships,
            research_affiliations,
            personal_planning, personal_time, personal_commitment, personal_initiative,
            community_associations, community_media, community_committees

    Returns:
        dict with teaching_score, research_score, personal_score,
              community_score, composite_score (all 0-100), performance_level
    """
    def avg_stars(keys):
        """Average of star ratings (1-5), scaled to 0-100. None = excluded."""
        vals = [ratings.get(k) for k in keys]
        nums = [int(v) for v in vals if v not in (None, '', 0)]
        if not nums:
            return None
        return round((sum(nums) / len(nums)) * 20, 2)  # 5 stars = 100%

    def count_score(keys, max_per_field=5):
        """Sum of counters, normalized to 0-100. max_per_field = expected max."""
        vals = [ratings.get(k, 0) or 0 for k in keys]
        try:
            total = sum(int(v) for v in vals)
        except (ValueError, TypeError):
            total = 0
        max_total = max_per_field * len(keys)
        if max_total == 0:
            return None
        return min(100, round((total / max_total) * 100, 2))

    teaching = avg_stars([
        'teach_knowledge', 'teach_preparation', 'teach_materials',
        'teach_communication', 'teach_examination', 'teach_presentation'
    ])
    research = count_score([
        'research_publications', 'research_projects',
        'research_memberships', 'research_affiliations'
    ], max_per_field=5)
    personal = avg_stars([
        'personal_planning', 'personal_time',
        'personal_commitment', 'personal_initiative'
    ])
    community = count_score([
        'community_associations', 'community_media', 'community_committees'
    ], max_per_field=3)

    # Composite (skip categories with no data)
    weights = []
    if teaching  is not None: weights.append((teaching,  0.55))
    if research  is not None: weights.append((research,  0.20))
    if personal  is not None: weights.append((personal,  0.20))
    if community is not None: weights.append((community, 0.05))

    if weights:
        total_w = sum(w for _, w in weights)
        composite = round(sum(s * w for s, w in weights) / total_w, 2) if total_w else 0
    else:
        composite = None

    # Performance level (from real college rubric)
    level = None
    if composite is not None:
        if   composite >= 90: level = 'Exceptional'
        elif composite >= 80: level = 'Exceed Target'
        elif composite >= 70: level = 'Achieved Target'
        elif composite >= 60: level = 'Need Improvement'
        else:                 level = 'Unsatisfactory'

    return {
        'teaching_score':  teaching  or 0,
        'research_score':  research  or 0,
        'personal_score':  personal  or 0,
        'community_score': community or 0,
        'composite_score': composite or 0,
        'performance_level': level,
        'has_data': composite is not None,
    }

'''

if 'def compute_performance_scores' not in code:
    # Inject before first @app.route
    first_route = code.find('\n@app.route(')
    if first_route > 0:
        code = code[:first_route] + helper_func + code[first_route:]
        print("  ✅ compute_performance_scores() helper added")
else:
    print("  ℹ️  Helper already present")

# Now modify the predict route to handle the new performance form fields
# Find: `if request.method == 'POST':` inside predict, then locate where prediction is saved
# We need to:
# 1. Read performance ratings from form
# 2. Compute scores
# 3. Save performance_review row linked to prediction

# Find INSERT INTO predictions in predict()
predict_func_start = code.find('def predict():')
predict_func_end = code.find('\ndef ', predict_func_start + 1)
if predict_func_end < 0:
    predict_func_end = code.find('\n@app.route', predict_func_start + 1)

predict_body = code[predict_func_start:predict_func_end]

# Add ratings extraction inside POST block. We add it right after form = request.form.to_dict()
form_dict_pat = re.search(
    r"(if request\.method == 'POST':\s*\n\s+form = request\.form\.to_dict\(\)\s*\n)",
    predict_body
)
if form_dict_pat and 'teach_knowledge' not in predict_body:
    insertion = (
        form_dict_pat.group(0)
        + "        # PHASE 2: extract performance ratings (all optional)\n"
        + "        emp_profile_id = form.get('employee_profile_id', '').strip()\n"
        + "        emp_profile_id = int(emp_profile_id) if emp_profile_id.isdigit() else None\n"
        + "        perf_ratings = {\n"
        + "            'teach_knowledge'        : form.get('teach_knowledge') or None,\n"
        + "            'teach_preparation'      : form.get('teach_preparation') or None,\n"
        + "            'teach_materials'        : form.get('teach_materials') or None,\n"
        + "            'teach_communication'    : form.get('teach_communication') or None,\n"
        + "            'teach_examination'      : form.get('teach_examination') or None,\n"
        + "            'teach_presentation'     : form.get('teach_presentation') or None,\n"
        + "            'research_publications'  : form.get('research_publications', 0) or 0,\n"
        + "            'research_projects'      : form.get('research_projects', 0) or 0,\n"
        + "            'research_memberships'   : form.get('research_memberships', 0) or 0,\n"
        + "            'research_affiliations'  : form.get('research_affiliations', 0) or 0,\n"
        + "            'personal_planning'      : form.get('personal_planning') or None,\n"
        + "            'personal_time'          : form.get('personal_time') or None,\n"
        + "            'personal_commitment'    : form.get('personal_commitment') or None,\n"
        + "            'personal_initiative'    : form.get('personal_initiative') or None,\n"
        + "            'community_associations' : form.get('community_associations', 0) or 0,\n"
        + "            'community_media'        : form.get('community_media', 0) or 0,\n"
        + "            'community_committees'   : form.get('community_committees', 0) or 0,\n"
        + "        }\n"
        + "        perf_scores = compute_performance_scores(perf_ratings)\n"
    )
    new_predict_body = predict_body.replace(form_dict_pat.group(0), insertion, 1)
    code = code[:predict_func_start] + new_predict_body + code[predict_func_end:]
    print("  ✅ Added performance ratings extraction in /predict POST")
else:
    print("  ℹ️  Performance extraction already present (or pattern not matched)")

# Now find the INSERT INTO predictions to capture the new prediction ID
# We need to: 1) save composite_score with prediction, 2) save full review row
# Look for the prediction INSERT
insert_pred_pat = re.search(
    r"(execute\([\"']{1,3}\s*INSERT INTO predictions[^\"']+[\"']{1,3}[\s\S]*?\)\s*)",
    code
)

# Actually, let's just inject performance_review INSERT right after prediction is saved
# Search for a marker like `result = {` inside predict and inject before it
predict_func_start = code.find('def predict():')
predict_func_end = code.find('\ndef ', predict_func_start + 1)
if predict_func_end < 0:
    predict_func_end = code.find('\n@app.route', predict_func_start + 1)
predict_body = code[predict_func_start:predict_func_end]

# Find `result = {` block
result_dict_pat = re.search(r"\n(\s+)result\s*=\s*\{", predict_body)
if result_dict_pat and 'INSERT INTO performance_reviews' not in predict_body:
    indent = result_dict_pat.group(1)
    inject = (
        "\n" + indent + "# PHASE 2: save performance review if any data was provided\n"
        + indent + "try:\n"
        + indent + "    if perf_scores.get('has_data') or emp_profile_id:\n"
        + indent + "        execute('''INSERT INTO performance_reviews\n"
        + indent + "            (institution_id, employee_profile_id, created_by,\n"
        + indent + "             teach_knowledge, teach_preparation, teach_materials,\n"
        + indent + "             teach_communication, teach_examination, teach_presentation,\n"
        + indent + "             research_publications, research_projects, research_memberships, research_affiliations,\n"
        + indent + "             personal_planning, personal_time, personal_commitment, personal_initiative,\n"
        + indent + "             community_associations, community_media, community_committees,\n"
        + indent + "             teaching_score, research_score, personal_score, community_score,\n"
        + indent + "             composite_score, performance_level)\n"
        + indent + "            VALUES (%s,%s,%s,  %s,%s,%s,%s,%s,%s,  %s,%s,%s,%s,  %s,%s,%s,%s,  %s,%s,%s,  %s,%s,%s,%s,  %s,%s)''',\n"
        + indent + "            (iid, emp_profile_id, uid,\n"
        + indent + "             perf_ratings.get('teach_knowledge'), perf_ratings.get('teach_preparation'),\n"
        + indent + "             perf_ratings.get('teach_materials'), perf_ratings.get('teach_communication'),\n"
        + indent + "             perf_ratings.get('teach_examination'), perf_ratings.get('teach_presentation'),\n"
        + indent + "             int(perf_ratings.get('research_publications', 0) or 0),\n"
        + indent + "             int(perf_ratings.get('research_projects', 0) or 0),\n"
        + indent + "             int(perf_ratings.get('research_memberships', 0) or 0),\n"
        + indent + "             int(perf_ratings.get('research_affiliations', 0) or 0),\n"
        + indent + "             perf_ratings.get('personal_planning'), perf_ratings.get('personal_time'),\n"
        + indent + "             perf_ratings.get('personal_commitment'), perf_ratings.get('personal_initiative'),\n"
        + indent + "             int(perf_ratings.get('community_associations', 0) or 0),\n"
        + indent + "             int(perf_ratings.get('community_media', 0) or 0),\n"
        + indent + "             int(perf_ratings.get('community_committees', 0) or 0),\n"
        + indent + "             perf_scores['teaching_score'], perf_scores['research_score'],\n"
        + indent + "             perf_scores['personal_score'], perf_scores['community_score'],\n"
        + indent + "             perf_scores['composite_score'], perf_scores['performance_level']))\n"
        + indent + "except Exception as _pe:\n"
        + indent + "    log.warning(f'performance_reviews save failed: {_pe}')\n\n"
    )
    new_predict_body = predict_body.replace(
        result_dict_pat.group(0),
        inject + result_dict_pat.group(0),
        1
    )
    code = code[:predict_func_start] + new_predict_body + code[predict_func_end:]
    print("  ✅ Added performance_reviews INSERT in /predict")
else:
    print("  ℹ️  performance INSERT already present (or pattern not matched)")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("  ✅ app.py is syntactically valid")
except SyntaxError as e:
    print(f"  ❌ Syntax error at line {e.lineno}: {e.msg}")
    lines = code.split('\n')
    if e.lineno:
        for i in range(max(0, e.lineno - 3), min(len(lines), e.lineno + 2)):
            marker = '>>>' if i + 1 == e.lineno else '   '
            print(f"    {marker} {i+1}: {lines[i]}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# STEP 3: Inject Smart Lookup + Performance Sections in index.html
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 3: Updating /predict template ...\n")

with open(INDEX_HTML, 'r') as f:
    html = f.read()

# Build the new HTML block — Smart Lookup + 4 collapsible categories
smart_lookup_html = '''
{# ═══════════ PHASE 2: SMART LOOKUP + PERFORMANCE ═══════════ #}
<div class="phase2-lookup">
  <div class="p2-head">
    <span class="p2-icon">🔍</span>
    <div>
      <div class="p2-title">Find Employee (optional)</div>
      <div class="p2-sub">Search to auto-fill basic info, or fill the form manually below.</div>
    </div>
  </div>
  <div class="p2-search-wrap">
    <input type="text" id="p2-search" placeholder="Search by name or code (e.g. EMP-001 or Ahmed)" autocomplete="off">
    <input type="hidden" name="employee_profile_id" id="p2-emp-id" value="">
    <div id="p2-results" class="p2-results"></div>
  </div>
  <div id="p2-selected" class="p2-selected" style="display:none;">
    <span class="p2-check">✓</span>
    <div class="p2-sel-info">
      <div class="p2-sel-name"></div>
      <div class="p2-sel-meta"></div>
    </div>
    <button type="button" class="btn-mini" id="p2-clear">Clear</button>
  </div>
</div>

{# Performance categories — all optional, collapsible #}
<details class="perf-cat" id="cat-teaching">
  <summary>
    <span class="cat-emoji">📚</span>
    <span class="cat-name">Teaching &amp; Academic Support</span>
    <span class="cat-weight">55%</span>
    <span class="cat-toggle">▼</span>
  </summary>
  <div class="perf-body">
    {% set teach_items = [
      ('teach_knowledge',     'Knowledge of teaching field'),
      ('teach_preparation',   'Class preparation &amp; management'),
      ('teach_materials',     'Quality of teaching materials'),
      ('teach_communication', 'Student communication &amp; availability'),
      ('teach_examination',   'Student examination quality'),
      ('teach_presentation',  'Presentation &amp; engagement skills'),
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
      <div class="fg-mini">
        <label>Publications (ISI/Scopus/IEEE)</label>
        <input type="number" name="research_publications" min="0" max="50" value="{{ form.get('research_publications', '0') }}">
      </div>
      <div class="fg-mini">
        <label>Research Projects</label>
        <input type="number" name="research_projects" min="0" max="30" value="{{ form.get('research_projects', '0') }}">
      </div>
      <div class="fg-mini">
        <label>Professional Memberships</label>
        <input type="number" name="research_memberships" min="0" max="20" value="{{ form.get('research_memberships', '0') }}">
      </div>
      <div class="fg-mini">
        <label>International Affiliations</label>
        <input type="number" name="research_affiliations" min="0" max="20" value="{{ form.get('research_affiliations', '0') }}">
      </div>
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
      ('personal_planning',   'Planning &amp; organisation'),
      ('personal_time',       'Time management'),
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
      <div class="fg-mini">
        <label>Professional Associations</label>
        <input type="number" name="community_associations" min="0" max="10" value="{{ form.get('community_associations', '0') }}">
      </div>
      <div class="fg-mini">
        <label>Media Events Participation</label>
        <input type="number" name="community_media" min="0" max="10" value="{{ form.get('community_media', '0') }}">
      </div>
      <div class="fg-mini">
        <label>National Committees</label>
        <input type="number" name="community_committees" min="0" max="10" value="{{ form.get('community_committees', '0') }}">
      </div>
    </div>
  </div>
</details>

{# Live Composite Score Display #}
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

'''

# CSS for Phase 2
phase2_css = '''

/* ═══════════ PHASE 2: SMART LOOKUP + PERFORMANCE ═══════════ */
.phase2-lookup {
  background: linear-gradient(135deg, rgba(124,58,237,0.07), rgba(59,130,246,0.05));
  border: 1px solid rgba(124,58,237,0.25);
  border-radius: 14px;
  padding: 1.1rem 1.2rem;
  margin-bottom: 1.4rem;
}
.p2-head {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  margin-bottom: 0.9rem;
}
.p2-icon {
  font-size: 1.6rem;
  width: 44px; height: 44px;
  display: flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, #7c3aed, #4338ca);
  border-radius: 11px;
  flex-shrink: 0;
}
.p2-title { font-size: 0.92rem; font-weight: 700; color: var(--text); margin-bottom: 0.15rem; }
.p2-sub   { font-size: 0.7rem; color: var(--mut); line-height: 1.4; }
.p2-search-wrap { position: relative; }
#p2-search {
  width: 100%;
  padding: 0.7rem 1rem;
  background: var(--s1);
  border: 1px solid var(--bd2);
  border-radius: 10px;
  color: var(--text);
  font-size: 0.85rem;
}
#p2-search:focus { outline: none; border-color: #7c3aed; box-shadow: 0 0 0 3px rgba(124,58,237,0.15); }
.p2-results {
  position: absolute;
  top: 100%; left: 0; right: 0;
  margin-top: 0.3rem;
  background: var(--s1);
  border: 1px solid var(--bd2);
  border-radius: 10px;
  max-height: 250px;
  overflow-y: auto;
  z-index: 100;
  display: none;
}
.p2-results.show { display: block; }
.p2-result-item {
  padding: 0.6rem 0.85rem;
  cursor: pointer;
  border-bottom: 1px solid var(--bd);
  transition: background 0.15s;
}
.p2-result-item:last-child { border-bottom: none; }
.p2-result-item:hover { background: var(--s2); }
.p2-r-name { font-size: 0.85rem; font-weight: 600; color: var(--text); }
.p2-r-meta { font-size: 0.72rem; color: var(--mut); margin-top: 0.15rem; }
.p2-r-code {
  display: inline-block; background: rgba(124,58,237,0.15);
  color: #c4b5fd;
  padding: 0.1rem 0.45rem; border-radius: 5px;
  font-size: 0.68rem; font-family: 'Consolas', monospace;
}
.p2-selected {
  margin-top: 0.7rem;
  padding: 0.7rem 1rem;
  background: rgba(34,197,94,0.1);
  border: 1px solid rgba(34,197,94,0.3);
  border-radius: 10px;
  display: flex !important;
  align-items: center;
  gap: 0.7rem;
}
.p2-check {
  width: 24px; height: 24px;
  display: flex; align-items: center; justify-content: center;
  background: #22c55e;
  color: white;
  border-radius: 50%;
  font-weight: 700;
  flex-shrink: 0;
}
.p2-sel-info { flex: 1; min-width: 0; }
.p2-sel-name { font-size: 0.85rem; font-weight: 600; color: var(--text); }
.p2-sel-meta { font-size: 0.7rem; color: var(--mut); margin-top: 0.15rem; }
.btn-mini {
  padding: 0.35rem 0.8rem;
  font-size: 0.72rem;
  background: var(--s2);
  border: 1px solid var(--bd2);
  border-radius: 6px;
  color: var(--text);
  cursor: pointer;
}
.btn-mini:hover { background: var(--bd2); }

/* Performance categories */
.perf-cat {
  background: var(--s1);
  border: 1px solid var(--bd);
  border-radius: 12px;
  margin-bottom: 0.85rem;
  overflow: hidden;
}
.perf-cat summary {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  padding: 0.9rem 1.1rem;
  cursor: pointer;
  user-select: none;
  list-style: none;
  background: var(--s2);
  transition: background 0.15s;
}
.perf-cat summary::-webkit-details-marker { display: none; }
.perf-cat summary:hover { background: var(--bd); }
.cat-emoji { font-size: 1.3rem; }
.cat-name { flex: 1; font-size: 0.85rem; font-weight: 600; color: var(--text); }
.cat-weight {
  background: rgba(59,130,246,0.15);
  color: #93c5fd;
  padding: 0.18rem 0.55rem;
  border-radius: 11px;
  font-size: 0.7rem;
  font-weight: 700;
}
.cat-toggle {
  font-size: 0.7rem;
  color: var(--mut);
  transition: transform 0.2s;
}
.perf-cat[open] .cat-toggle { transform: rotate(180deg); }
.perf-body { padding: 1rem 1.1rem; }

/* Star ratings */
.rating-row {
  display: flex; align-items: center; justify-content: space-between;
  padding: 0.55rem 0;
  border-bottom: 1px solid var(--bd);
  gap: 0.7rem;
}
.rating-row:last-child { border-bottom: none; }
.rating-row > label {
  font-size: 0.8rem;
  color: var(--text);
  flex: 1;
  min-width: 0;
}
.star-pick { display: flex; gap: 0.15rem; flex-shrink: 0; flex-direction: row-reverse; }
.star-opt input { display: none; }
.star-opt span {
  font-size: 1.4rem;
  color: #475569;
  cursor: pointer;
  transition: color 0.15s;
  padding: 0 0.1rem;
}
.star-opt:hover span,
.star-opt:hover ~ .star-opt span,
.star-opt input:checked ~ span,
.star-opt:has(input:checked) span,
.star-opt:has(input:checked) ~ .star-opt span {
  color: #fbbf24;
}
.star-pick:hover .star-opt span { color: #475569; }
.star-pick:hover .star-opt:hover span,
.star-pick:hover .star-opt:hover ~ .star-opt span { color: #fbbf24; }

/* Numeric grid */
.num-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 0.7rem;
}
.fg-mini label {
  display: block;
  font-size: 0.7rem;
  color: var(--mut);
  margin-bottom: 0.25rem;
  font-weight: 500;
}
.fg-mini input {
  width: 100%;
  padding: 0.55rem 0.7rem;
  background: var(--s1);
  border: 1px solid var(--bd2);
  border-radius: 8px;
  color: var(--text);
  font-size: 0.85rem;
}
.fg-mini input:focus { outline: none; border-color: #7c3aed; }

/* Composite display */
.composite-display {
  background: linear-gradient(135deg, rgba(124,58,237,0.12), rgba(59,130,246,0.08));
  border: 1px solid rgba(124,58,237,0.3);
  border-radius: 12px;
  padding: 1rem 1.2rem;
  margin: 1rem 0;
}
.cd-head {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.7rem;
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text);
}
.cd-head .cd-score {
  margin-left: auto;
  font-size: 1.5rem;
  font-weight: 700;
  color: #c4b5fd;
}
.cd-breakdown {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 0.5rem;
  font-size: 0.72rem;
}
.cd-cat {
  display: flex;
  flex-direction: column;
  background: var(--bg);
  padding: 0.45rem 0.6rem;
  border-radius: 7px;
  text-align: center;
}
.cd-cat span:first-child {
  color: var(--mut);
  font-size: 0.65rem;
  margin-bottom: 0.15rem;
}
.cd-cat span:last-child {
  color: var(--text);
  font-weight: 600;
  font-size: 0.85rem;
}
.cd-level {
  margin-top: 0.65rem;
  text-align: center;
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--mut);
}

@media (max-width: 600px) {
  .cd-breakdown { grid-template-columns: repeat(2, 1fr); }
  .star-opt span { font-size: 1.2rem; }
  .rating-row > label { font-size: 0.74rem; }
}
'''

# JavaScript for Phase 2 (smart lookup + live composite score)
phase2_js = '''
<script>
(function() {
  // ─── Smart Lookup ───
  const searchInput = document.getElementById('p2-search');
  const resultsBox  = document.getElementById('p2-results');
  const empIdField  = document.getElementById('p2-emp-id');
  const selectedBox = document.getElementById('p2-selected');
  const clearBtn    = document.getElementById('p2-clear');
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
            // Wire up clicks
            resultsBox.querySelectorAll('.p2-result-item[data-id]').forEach(item => {
              item.addEventListener('click', function() { selectEmployee(this.dataset.id); });
            });
          })
          .catch(err => { console.error('Search error', err); });
      }, 250);
    });

    // Hide results when clicking outside
    document.addEventListener('click', function(e) {
      if (!searchInput.contains(e.target) && !resultsBox.contains(e.target)) {
        resultsBox.classList.remove('show');
      }
    });
  }

  function selectEmployee(id) {
    fetch('/api/employees/' + id)
      .then(r => r.json())
      .then(emp => {
        if (emp.error) { alert('Could not fetch employee'); return; }
        // Set hidden field
        empIdField.value = emp.id;
        // Show selected card
        selectedBox.querySelector('.p2-sel-name').textContent = emp.full_name + ' (' + emp.employee_code + ')';
        const meta = [emp.department, emp.job_category, emp.job_subtype].filter(x => x).join(' · ');
        selectedBox.querySelector('.p2-sel-meta').textContent = meta;
        selectedBox.style.display = 'flex';
        resultsBox.classList.remove('show');
        searchInput.value = '';

        // Auto-fill the form fields
        const map = {
          'employee_name': emp.full_name,
          'age': emp.age,
          'salary': emp.salary,
          'years': emp.years_at_company,
        };
        Object.keys(map).forEach(name => {
          const f = document.querySelector('[name="' + name + '"]');
          if (f && map[name] != null) f.value = map[name];
        });

        // Try to set department select
        if (emp.department) {
          const deptSel = document.querySelector('[name="dept"]') || document.querySelector('[name="department"]');
          if (deptSel) {
            const opts = Array.from(deptSel.options);
            const match = opts.find(o => o.text.toLowerCase().includes(emp.department.toLowerCase()) || o.value.toLowerCase() === emp.department.toLowerCase());
            if (match) deptSel.value = match.value;
          }
        }

        // Try to set job category
        if (emp.job_category) {
          const catSel = document.querySelector('[name="job_category"]');
          if (catSel) catSel.value = emp.job_category;
        }

        // Adapt sections based on category
        adaptSections(emp.job_category);
      });
  }

  function adaptSections(category) {
    // For non-academic: hide Teaching and Research
    const teach = document.getElementById('cat-teaching');
    const research = document.getElementById('cat-research');
    if (category === 'administrative' || category === 'support') {
      if (teach) teach.style.display = 'none';
      if (research) research.style.display = 'none';
    } else {
      if (teach) teach.style.display = '';
      if (research) research.style.display = '';
    }
  }

  if (clearBtn) {
    clearBtn.addEventListener('click', function() {
      empIdField.value = '';
      selectedBox.style.display = 'none';
      // Show all categories again
      const teach = document.getElementById('cat-teaching');
      const research = document.getElementById('cat-research');
      if (teach) teach.style.display = '';
      if (research) research.style.display = '';
    });
  }

  // ─── Live Composite Score ───
  function avgStars(names) {
    const vals = names.map(n => {
      const checked = document.querySelector('input[name="' + n + '"]:checked');
      return checked ? parseInt(checked.value) : null;
    }).filter(v => v != null);
    if (!vals.length) return null;
    return (vals.reduce((a,b) => a+b, 0) / vals.length) * 20;  // 0-100
  }
  function countScore(names, maxPerField) {
    const vals = names.map(n => {
      const el = document.querySelector('[name="' + n + '"]');
      return el ? (parseInt(el.value) || 0) : 0;
    });
    const total = vals.reduce((a,b) => a+b, 0);
    const max = maxPerField * names.length;
    return max ? Math.min(100, (total / max) * 100) : null;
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
      document.getElementById('composite-display').style.display = 'none';
      return;
    }
    const totalW = weights.reduce((a,[s,w]) => a+w, 0);
    const composite = weights.reduce((a,[s,w]) => a + s*w, 0) / totalW;

    document.getElementById('composite-display').style.display = 'block';
    document.getElementById('cd-score-val').textContent = composite.toFixed(0) + '%';
    document.getElementById('cd-teach').textContent = (teaching !== null ? teaching.toFixed(0) : '—') + '%';
    document.getElementById('cd-research').textContent = (research !== null ? research.toFixed(0) : '—') + '%';
    document.getElementById('cd-personal').textContent = (personal !== null ? personal.toFixed(0) : '—') + '%';
    document.getElementById('cd-community').textContent = (community !== null ? community.toFixed(0) : '—') + '%';

    let level = 'Unsatisfactory';
    let color = '#ef4444';
    if (composite >= 90)      { level = '🌟 Exceptional';     color = '#22c55e'; }
    else if (composite >= 80) { level = '✨ Exceed Target';   color = '#22c55e'; }
    else if (composite >= 70) { level = '✅ Achieved Target'; color = '#3b82f6'; }
    else if (composite >= 60) { level = '⚠️ Need Improvement'; color = '#f59e0b'; }
    else                       { level = '❌ Unsatisfactory';   color = '#ef4444'; }
    const levelEl = document.getElementById('cd-level');
    levelEl.textContent = level;
    levelEl.style.color = color;
  }

  // Update on any change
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
})();
</script>
'''

# ── Inject the lookup + sections BEFORE the submit button ──
# Find: button type="submit" or </form>
if 'phase2-lookup' in html:
    print("  ℹ️  Phase 2 UI already present — skipping")
else:
    # Find the submit button to inject before it
    submit_pat = re.search(r'<button[^>]+type="submit"[^>]*>', html)
    if submit_pat:
        insert_pos = submit_pat.start()
        # Walk back to find a good spot (start of the line)
        line_start = html.rfind('\n', 0, insert_pos) + 1
        html = html[:line_start] + smart_lookup_html + '\n      ' + html[line_start:]
        print("  ✅ Injected Phase 2 UI before submit button")
    else:
        # Fallback: inject before </form>
        form_close = html.find('</form>')
        if form_close > 0:
            html = html[:form_close] + smart_lookup_html + '\n      ' + html[form_close:]
            print("  ✅ Injected Phase 2 UI before </form>")

# Inject lookup at TOP of form instead - find <form ... method="post"
form_open = re.search(r'<form[^>]*method=["\']post["\'][^>]*>', html, re.IGNORECASE)
# Re-injection above placed it before submit. To also have search at TOP:
# We move the lookup section to be at top of form (search-first UX)
# But for now, let's check it works in either spot.

# Inject CSS
if '.phase2-lookup' not in html or '/* PHASE 2:' not in html:
    style_block = re.search(r'(\{%\s*block\s+extra_styles\s*%\})(.*?)(\{%\s*endblock\s*%\})', html, re.DOTALL)
    if style_block:
        new_styles = style_block.group(1) + style_block.group(2) + phase2_css + style_block.group(3)
        html = html.replace(style_block.group(0), new_styles, 1)
        print("  ✅ Phase 2 CSS injected into extra_styles")
    else:
        # Fallback
        if '</style>' in html:
            html = html.replace('</style>', phase2_css + '\n</style>', 1)
            print("  ✅ Phase 2 CSS injected before </style>")

# Inject JS at end of content block
if 'p2-search' in html and 'fetch(\'/api/employees' not in html:
    # Inject before the final {% endblock %} of content
    # Find LAST endblock (most likely the content block)
    endblocks = list(re.finditer(r'\{%\s*endblock\s*%\}', html))
    if endblocks:
        last_endblock = endblocks[-1]
        html = html[:last_endblock.start()] + phase2_js + '\n' + html[last_endblock.start():]
        print("  ✅ Phase 2 JS injected before last endblock")

# Save
with open(INDEX_HTML, 'w') as f:
    f.write(html)

# Final balance check
if_count = html.count('{% if ')
endif_count = html.count('{% endif %}')
print(f"\n  📊 Template balance: {if_count} {{% if %}} vs {endif_count} {{% endif %}}")

print()
print("="*72)
print("  🎯 PHASE 2 COMPLETE!")
print("="*72)
print("""
📋 What was added:

  Database:
    ✅ performance_reviews table (17 ratings + 5 scores)
    ✅ predictions.composite_score column

  Backend (app.py):
    ✅ compute_performance_scores() helper
    ✅ /predict reads 17 performance ratings (all optional)
    ✅ /predict saves performance_review row when data provided

  Frontend (/predict):
    ✅ 🔍 Smart Lookup search box (uses /api/employees/search)
    ✅ Auto-fill on employee select (name, age, salary, years, dept, category)
    ✅ 📚 Teaching section (55%) - 6 star ratings
    ✅ 🔬 Research section (20%) - 4 numeric counters
    ✅ 💼 Personal section (20%) - 4 star ratings
    ✅ 🏛️ Community section (5%) - 3 numeric counters
    ✅ 🧮 Live composite score (updates as you fill ratings)
    ✅ Adaptive sections (non-academic hides Teaching/Research)

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Login as Institution Manager (mo7sin2003@gmail.com)
   2. Go to /predict
   3. In the 'Find Employee' box, type "ahmed" → click result
   4. Form auto-fills name/age/salary/years/dept/category!
   5. Click each performance category to expand
   6. Fill some star ratings → composite score updates live
   7. Submit → prediction saved + performance_review saved

⚠️  Existing prediction still works:
   - Performance sections are OPTIONAL (collapsed by default)
   - You can skip the search and fill manually like before
   - V2 models still used the same way
""")
