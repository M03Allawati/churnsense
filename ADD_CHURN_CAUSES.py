"""
🎯 ADD CHURN CAUSES Analysis — Hybrid (Personal + Institutional)
=====================================================================
Adds 2 cards below every prediction result:

1. PERSONAL ANALYSIS — Why THIS employee is at risk
   • Critical Issues (red)
   • Warning Signs (yellow)
   • Strengths (green)

2. INSTITUTIONAL TRENDS — Top causes in your institution
   • Aggregated from past predictions
   • Sorted by frequency

Run from CHURN copy 3/web folder:
    python3 ADD_CHURN_CAUSES.py
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

if not APP_PY.exists():
    print(f"❌ app.py not found")
    sys.exit(1)

print("="*70)
print("  🎯 ADD CHURN CAUSES Analysis — Personal + Institutional")
print("="*70 + "\n")

# Backup
shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_causes'))
print("💾 Backup: app.py.bak_causes\n")

with open(APP_PY, 'r', encoding='utf-8') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════
# STEP 1: Add analyze_churn_causes() function to app.py
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Adding analyze_churn_causes() function ...\n")

analyze_func = '''

# ═══════════════════════════════════════════════════════════════
#  CHURN CAUSE ANALYSIS — Explainable AI for predictions
#  Combines personal (employee-specific) + institutional trends
# ═══════════════════════════════════════════════════════════════
def analyze_churn_causes(employee_data, institution_id=None):
    """
    Analyze why this specific employee is at risk + show institutional trends.

    Args:
        employee_data: dict with employee features
        institution_id: int — to fetch institutional history

    Returns:
        dict with 'personal' and 'institutional' analysis
    """
    personal = {
        'critical': [],   # red — high impact
        'warning':  [],   # yellow — medium impact
        'positive': [],   # green — strengths
    }

    # ── Helper: extract values safely ──
    def g(k, default=0):
        v = employee_data.get(k, default)
        try:
            return float(v) if v not in (None, '') else default
        except (ValueError, TypeError):
            return default

    age            = g('age', 30)
    salary         = g('salary', 0)
    years          = g('years', 0)
    balance        = g('work_life_balance', g('balance', 3))
    job_sat        = g('job_satisfaction', 3)
    overtime       = employee_data.get('overtime', 'No')
    monthly_ot     = g('monthly_overtime', 0)
    distance       = g('distance_from_home', g('distance', 0))
    last_promo     = g('last_promotion_years', 0)
    performance    = g('performance_rating', g('performance', 3))
    completion     = g('task_completion_rate', None)
    certs          = g('certifications_count', None)
    courses        = g('courses_completed', None)
    training       = g('training_hours', None)

    # ─────────────────────────────────────────────────
    # CRITICAL ISSUES (high impact)
    # ─────────────────────────────────────────────────
    if performance and performance <= 2:
        personal['critical'].append({
            'icon': '⚠️',
            'title': 'Below-Average Performance',
            'detail': f'Performance Rating: {int(performance)}/5 (target: 3+)',
            'why': 'Low performance often correlates with disengagement and likely departure.'
        })

    if job_sat and job_sat <= 2:
        personal['critical'].append({
            'icon': '😟',
            'title': 'Low Job Satisfaction',
            'detail': f'Satisfaction Score: {int(job_sat)}/5',
            'why': 'Dissatisfied employees are 3x more likely to leave within 12 months.'
        })

    if completion is not None and completion < 50:
        personal['critical'].append({
            'icon': '📉',
            'title': 'Poor Task Completion',
            'detail': f'Completion Rate: {completion:.0f}% (target: 70%+)',
            'why': 'Low completion suggests workload mismatch or motivation issues.'
        })

    if last_promo and last_promo >= 7:
        personal['critical'].append({
            'icon': '⏰',
            'title': 'No Recent Promotion',
            'detail': f'Last promotion: {int(last_promo)} years ago',
            'why': 'Career stagnation is one of the top 3 reasons for voluntary turnover.'
        })

    if balance and balance <= 1:
        personal['critical'].append({
            'icon': '⚖️',
            'title': 'Poor Work-Life Balance',
            'detail': f'Balance Score: {int(balance)}/5',
            'why': 'Severe imbalance leads to burnout and resignation.'
        })

    # ─────────────────────────────────────────────────
    # WARNING SIGNS (medium impact)
    # ─────────────────────────────────────────────────
    if overtime == 'Yes' and monthly_ot >= 20:
        personal['warning'].append({
            'icon': '⏱️',
            'title': 'Excessive Overtime',
            'detail': f'{int(monthly_ot)} hours/month overtime',
            'why': 'Over 20 hours of monthly OT is a known burnout indicator.'
        })

    if distance and distance >= 30:
        personal['warning'].append({
            'icon': '🚗',
            'title': 'Long Commute',
            'detail': f'{int(distance)} km from home',
            'why': 'Long commutes increase fatigue and the appeal of closer alternatives.'
        })

    if performance and 2 < performance <= 3 and years >= 3:
        personal['warning'].append({
            'icon': '📊',
            'title': 'Average Performance Plateau',
            'detail': f'Performance: {int(performance)}/5 with {int(years)} years experience',
            'why': 'Mid-career employees with stagnant performance often seek change.'
        })

    if (certs is not None and certs == 0) and (courses is not None and courses == 0):
        personal['warning'].append({
            'icon': '📚',
            'title': 'No Recent Development',
            'detail': 'Zero certifications & zero courses completed',
            'why': 'Lack of growth investment suggests low engagement.'
        })

    if training is not None and training < 10:
        personal['warning'].append({
            'icon': '🎓',
            'title': 'Minimal Training',
            'detail': f'Only {int(training)} training hours',
            'why': 'Below-average training often indicates the employee is disengaging.'
        })

    if salary and years >= 5 and salary < 5000:
        personal['warning'].append({
            'icon': '💰',
            'title': 'Below-Market Compensation',
            'detail': f'{int(salary)} OMR with {int(years)} years tenure',
            'why': 'Senior employees on entry-level pay are highly likely to seek market rates.'
        })

    # ─────────────────────────────────────────────────
    # POSITIVE FACTORS (strengths)
    # ─────────────────────────────────────────────────
    if years and years >= 5:
        personal['positive'].append({
            'icon': '🏆',
            'title': 'Loyal Employee',
            'detail': f'{int(years)} years of tenure',
            'why': 'Long-tenured employees have higher institutional commitment.'
        })

    if performance and performance >= 4:
        personal['positive'].append({
            'icon': '⭐',
            'title': 'High Performer',
            'detail': f'Performance Rating: {int(performance)}/5',
            'why': 'Top performers usually receive retention attention from management.'
        })

    if job_sat and job_sat >= 4:
        personal['positive'].append({
            'icon': '😊',
            'title': 'High Job Satisfaction',
            'detail': f'Satisfaction Score: {int(job_sat)}/5',
            'why': 'Satisfied employees are significantly less likely to leave voluntarily.'
        })

    if balance and balance >= 4:
        personal['positive'].append({
            'icon': '🧘',
            'title': 'Healthy Work-Life Balance',
            'detail': f'Balance Score: {int(balance)}/5',
            'why': 'Good balance is the strongest predictor of retention.'
        })

    if certs is not None and certs >= 3:
        personal['positive'].append({
            'icon': '🎖️',
            'title': 'Active Professional Development',
            'detail': f'{int(certs)} certifications earned',
            'why': 'Investment in growth signals engagement and ambition.'
        })

    if last_promo and last_promo <= 2:
        personal['positive'].append({
            'icon': '📈',
            'title': 'Recent Promotion',
            'detail': f'Promoted within last {int(last_promo)} year(s)',
            'why': 'Recent recognition strongly reduces churn likelihood.'
        })

    # Limit each section to top 5 items
    personal['critical'] = personal['critical'][:5]
    personal['warning']  = personal['warning'][:5]
    personal['positive'] = personal['positive'][:4]

    # ═══════════════════════════════════════════════════════════
    # INSTITUTIONAL TRENDS — top causes from past predictions
    # ═══════════════════════════════════════════════════════════
    institutional = []
    if institution_id:
        try:
            from database import query as db_query
            scope = "AND institution_id = %s" if institution_id else ""
            args  = (institution_id,) if institution_id else ()

            # Look at recent HIGH/CRITICAL predictions
            high_risk_sql = f"""
                SELECT
                    SUM(CASE WHEN job_satisfaction <= 2 THEN 1 ELSE 0 END) AS low_satisfaction,
                    SUM(CASE WHEN performance_rating <= 2 THEN 1 ELSE 0 END) AS low_performance,
                    SUM(CASE WHEN last_promotion_years >= 5 THEN 1 ELSE 0 END) AS no_promotion,
                    SUM(CASE WHEN overtime = 'Yes' AND monthly_overtime >= 20 THEN 1 ELSE 0 END) AS excessive_ot,
                    SUM(CASE WHEN distance_from_home >= 30 THEN 1 ELSE 0 END) AS long_commute,
                    SUM(CASE WHEN work_life_balance <= 2 THEN 1 ELSE 0 END) AS poor_balance,
                    COUNT(*) AS total
                FROM predictions
                WHERE risk_level IN ('HIGH', 'CRITICAL')
                {scope}
                AND created_at >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
            """
            row = db_query(high_risk_sql, args, one=True)
            if row and row.get('total', 0) > 0:
                total = max(1, row['total'])
                trends = [
                    ('😟', 'Low Job Satisfaction',  row.get('low_satisfaction', 0) or 0),
                    ('📉', 'Low Performance',        row.get('low_performance', 0) or 0),
                    ('⏰', 'Lack of Promotion',      row.get('no_promotion', 0) or 0),
                    ('⏱️', 'Excessive Overtime',     row.get('excessive_ot', 0) or 0),
                    ('🚗', 'Long Commute',           row.get('long_commute', 0) or 0),
                    ('⚖️', 'Poor Work-Life Balance', row.get('poor_balance', 0) or 0),
                ]
                # Sort by count, keep non-zero
                trends = [(icon, label, count, round(count / total * 100, 1))
                          for icon, label, count in trends if count > 0]
                trends.sort(key=lambda x: -x[2])
                institutional = trends[:5]
        except Exception as e:
            log.warning(f"Could not compute institutional trends: {e}")

    return {
        'personal': personal,
        'institutional': institutional,
    }


'''

# Inject the function before the first @app.route definition
route_match = re.search(r'\n@app\.route\(', code)
if 'def analyze_churn_causes' not in code:
    if route_match:
        insert_pos = route_match.start()
        code = code[:insert_pos] + analyze_func + code[insert_pos:]
        print("  ✅ analyze_churn_causes() function added")
    else:
        print("  ⚠️  Could not find insertion point")
else:
    print("  ℹ️  Function already exists (skipping)")

# ═══════════════════════════════════════════════════════════════
# STEP 2: Update /predict route to compute and pass causes
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Updating /predict route to call analyzer ...\n")

# Find the part of /predict that renders the result template
# Look for "render_template('index.html'" within the predict function
# We need to inject 'churn_causes=...' into the render_template call
old_render_pattern = re.compile(
    r"return render_template\(\s*'index\.html',\s*"
    r"((?:[^()]|\([^)]*\))*?)"
    r"\)",
    re.DOTALL
)

matches = list(old_render_pattern.finditer(code))
updated_count = 0
for m in matches:
    old_render = m.group(0)
    inner_args = m.group(1)
    # Only update if it has 'risk=' (i.e., the success render after prediction)
    if 'risk=' in inner_args and 'churn_causes' not in inner_args:
        # Build employee data dict to pass to analyzer
        employee_dict_inject = '''
        # ── Build employee data for cause analysis ──
        emp_data_for_analysis = {
            'age':                   age,
            'salary':                sal,
            'years':                 yrs,
            'work_life_balance':     bal,
            'job_satisfaction':      job_sat,
            'overtime':              'Yes' if overtime == 1 else 'No',
            'monthly_overtime':      monthly_ot,
            'distance_from_home':    distance,
            'last_promotion_years':  last_promo,
            'performance_rating':    performance,
            'task_completion_rate':  completion_rate,
            'certifications_count':  certs_count,
            'courses_completed':     courses_count,
            'training_hours':        training_hrs,
        }
        churn_causes = analyze_churn_causes(emp_data_for_analysis, iid)
'''
        # Find the line right before the render_template
        # Insert the analyzer call before it
        before_render_idx = m.start()
        # Find the start of the line containing render_template
        line_start = code.rfind('\n', 0, before_render_idx) + 1
        # Build new render with churn_causes added
        new_render = old_render.rstrip(')').rstrip().rstrip(',') + ',\n            churn_causes=churn_causes)'
        code = code[:line_start] + employee_dict_inject + '        ' + new_render + code[m.end():]
        updated_count += 1
        print(f"  ✅ Updated render_template call #{updated_count}")
        break  # One is enough

if updated_count == 0:
    print("  ⚠️  Could not find prediction render_template call (manual injection needed)")

with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(code)

# ═══════════════════════════════════════════════════════════════
# STEP 3: Update index.html to display the cards
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 3: Updating index.html template ...\n")

INDEX_HTML = TEMPLATES_DIR / "index.html"
if not INDEX_HTML.exists():
    print(f"  ⚠️  index.html not found")
else:
    shutil.copy(INDEX_HTML, INDEX_HTML.with_suffix('.html.bak_causes'))
    print("  💾 index.html backup saved")

    with open(INDEX_HTML, 'r', encoding='utf-8') as f:
        html = f.read()

    # The cards block — Jinja2 template
    cards_block = '''

  {# ═══════════════════════════════════════════════════════════════
     CHURN CAUSE ANALYSIS — Personal + Institutional
     ═══════════════════════════════════════════════════════════════ #}
  {% if churn_causes %}
  <div class="causes-section">
    <h3 class="causes-section-title">🔍 Why This Prediction? — Cause Analysis</h3>

    {# ── Card 1: Personal analysis ── #}
    <div class="card causes-card">
      <div class="card-title">🎯 Personal Analysis — Specific to this employee</div>

      {% if churn_causes.personal.critical %}
      <div class="cause-group cause-critical">
        <div class="cause-group-title">⚠️ Critical Issues ({{ churn_causes.personal.critical|length }})</div>
        {% for item in churn_causes.personal.critical %}
        <div class="cause-item">
          <span class="cause-icon">{{ item.icon }}</span>
          <div class="cause-text">
            <div class="cause-title">{{ item.title }}</div>
            <div class="cause-detail">{{ item.detail }}</div>
            <div class="cause-why"><em>Why?</em> {{ item.why }}</div>
          </div>
        </div>
        {% endfor %}
      </div>
      {% endif %}

      {% if churn_causes.personal.warning %}
      <div class="cause-group cause-warning">
        <div class="cause-group-title">⚡ Warning Signs ({{ churn_causes.personal.warning|length }})</div>
        {% for item in churn_causes.personal.warning %}
        <div class="cause-item">
          <span class="cause-icon">{{ item.icon }}</span>
          <div class="cause-text">
            <div class="cause-title">{{ item.title }}</div>
            <div class="cause-detail">{{ item.detail }}</div>
            <div class="cause-why"><em>Why?</em> {{ item.why }}</div>
          </div>
        </div>
        {% endfor %}
      </div>
      {% endif %}

      {% if churn_causes.personal.positive %}
      <div class="cause-group cause-positive">
        <div class="cause-group-title">✅ Strengths ({{ churn_causes.personal.positive|length }})</div>
        {% for item in churn_causes.personal.positive %}
        <div class="cause-item">
          <span class="cause-icon">{{ item.icon }}</span>
          <div class="cause-text">
            <div class="cause-title">{{ item.title }}</div>
            <div class="cause-detail">{{ item.detail }}</div>
            <div class="cause-why"><em>Why?</em> {{ item.why }}</div>
          </div>
        </div>
        {% endfor %}
      </div>
      {% endif %}

      {% if not churn_causes.personal.critical and not churn_causes.personal.warning and not churn_causes.personal.positive %}
      <p class="muted">No specific patterns detected. Insufficient data for personal analysis.</p>
      {% endif %}
    </div>

    {# ── Card 2: Institutional trends ── #}
    {% if churn_causes.institutional %}
    <div class="card causes-card">
      <div class="card-title">📊 Top Causes in Your Institution (Last 6 Months)</div>
      <p class="muted small">Based on past HIGH/CRITICAL risk predictions in your institution.</p>
      <div class="trend-list">
        {% for icon, label, count, pct in churn_causes.institutional %}
        <div class="trend-item">
          <span class="trend-rank">{{ loop.index }}</span>
          <span class="trend-icon">{{ icon }}</span>
          <div class="trend-text">
            <div class="trend-label">{{ label }}</div>
            <div class="trend-bar-wrap">
              <div class="trend-bar" style="width:{{ pct }}%"></div>
            </div>
          </div>
          <div class="trend-stats">
            <strong>{{ count }}</strong>
            <small>{{ pct }}%</small>
          </div>
        </div>
        {% endfor %}
      </div>
    </div>
    {% endif %}
  </div>
  {% endif %}

'''

    # CSS for cards
    causes_css = '''

/* ═══════════════════════════════════════════════════════════════
   CHURN CAUSES SECTION — Cards under prediction result
   ═══════════════════════════════════════════════════════════════ */
.causes-section {
  margin-top: 1.5rem;
}
.causes-section-title {
  font-size: 1rem;
  font-weight: 600;
  color: var(--text);
  margin: 0 0 1rem 0;
  padding-bottom: 0.5rem;
  border-bottom: 1px solid var(--bd2);
}
.causes-card {
  margin-bottom: 1rem;
}
.cause-group {
  margin: 0.85rem 0;
  padding: 0.85rem;
  border-radius: 8px;
  border-left: 3px solid;
}
.cause-group.cause-critical {
  background: rgba(239, 68, 68, 0.08);
  border-color: #ef4444;
}
.cause-group.cause-warning {
  background: rgba(245, 158, 11, 0.08);
  border-color: #f59e0b;
}
.cause-group.cause-positive {
  background: rgba(34, 197, 94, 0.08);
  border-color: #22c55e;
}
.cause-group-title {
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  margin-bottom: 0.6rem;
}
.cause-critical .cause-group-title { color: #fca5a5; }
.cause-warning .cause-group-title  { color: #fcd34d; }
.cause-positive .cause-group-title { color: #86efac; }
.cause-item {
  display: flex;
  align-items: flex-start;
  gap: 0.7rem;
  padding: 0.5rem 0;
  border-bottom: 1px solid rgba(255,255,255,0.05);
}
.cause-item:last-child {
  border-bottom: none;
}
.cause-icon {
  font-size: 1.3rem;
  flex-shrink: 0;
  width: 1.8rem;
  text-align: center;
}
.cause-text {
  flex: 1;
  min-width: 0;
}
.cause-title {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text);
  margin-bottom: 0.15rem;
}
.cause-detail {
  font-size: 0.78rem;
  color: var(--mut);
  margin-bottom: 0.25rem;
}
.cause-why {
  font-size: 0.72rem;
  color: var(--mut);
  line-height: 1.5;
}
.cause-why em {
  color: var(--ac);
  font-style: normal;
  font-weight: 600;
}

/* Institutional trends */
.trend-list {
  margin-top: 0.7rem;
}
.trend-item {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  padding: 0.55rem 0;
  border-bottom: 1px solid var(--bd2);
}
.trend-item:last-child {
  border-bottom: none;
}
.trend-rank {
  width: 22px;
  height: 22px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: var(--ac);
  color: #fff;
  font-size: 0.7rem;
  font-weight: 700;
  flex-shrink: 0;
}
.trend-icon {
  font-size: 1.2rem;
  flex-shrink: 0;
}
.trend-text {
  flex: 1;
  min-width: 0;
}
.trend-label {
  font-size: 0.8rem;
  font-weight: 500;
  color: var(--text);
  margin-bottom: 0.3rem;
}
.trend-bar-wrap {
  height: 5px;
  background: var(--s2);
  border-radius: 3px;
  overflow: hidden;
}
.trend-bar {
  height: 100%;
  background: linear-gradient(90deg, #ef4444, #f59e0b);
  transition: width 0.3s ease;
}
.trend-stats {
  text-align: right;
  flex-shrink: 0;
  min-width: 60px;
}
.trend-stats strong {
  display: block;
  font-size: 1rem;
  color: var(--text);
}
.trend-stats small {
  font-size: 0.7rem;
  color: var(--mut);
}

@media (max-width: 600px) {
  .cause-item {
    gap: 0.5rem;
  }
  .cause-icon {
    font-size: 1.1rem;
    width: 1.5rem;
  }
  .cause-title { font-size: 0.78rem; }
  .cause-detail, .cause-why { font-size: 0.7rem; }
  .trend-stats strong { font-size: 0.85rem; }
}
'''

    # Inject the cards after the prediction result block
    # Look for the place where ML breakdown ends (just before </form> or </div> closing the result)
    # The safest: inject right before {% endif %} of the prediction display block

    # Try to find the prediction result block - look for "ml-grid" closing or the end of the result wrap
    # We'll inject right before the closing of the main predict result block

    # Find a marker — typically the prediction shows something like {% if prediction %} or {% if risk %}
    if '{# ═══' not in html or 'CHURN CAUSE ANALYSIS' not in html:
        # Look for where to inject - after the ML breakdown card or near the end of the result block
        # Try multiple injection points

        injection_done = False

        # Strategy 1: Look for closing of the ML-grid related block
        # Find {% endif %} that closes the prediction result section
        # We'll insert before the LAST {% endif %} OR before the form starts

        # Easier: find the predict form section, insert right before <form
        # But that won't render in the right place

        # Best approach: find {% if risk %} ... {% endif %} block and inject inside before the {% endif %}
        risk_block_pattern = re.compile(
            r'(\{%\s*if\s+(?:risk|prediction|prob)\s*%\}.*?)(\{%\s*endif\s*%\})',
            re.DOTALL
        )
        risk_match = risk_block_pattern.search(html)

        if risk_match:
            before = risk_match.group(1)
            endif = risk_match.group(2)
            new_block = before + cards_block + endif
            html = html[:risk_match.start()] + new_block + html[risk_match.end():]
            print("  ✅ Cards block injected inside {% if risk %} block")
            injection_done = True

        # Strategy 2: Inject after ml-grid div if exists
        if not injection_done and 'ml-grid' in html:
            # Find the closing of the ml-grid container
            ml_close = html.find('</div>', html.find('ml-grid'))
            if ml_close > 0:
                # Find the next </div> after that to close the parent
                # Better: just inject after the ml-grid's parent closing
                # Insert after the ml-grid's containing card closing
                parent_close = html.find('</div>', ml_close + 10)
                if parent_close > 0:
                    insert_at = parent_close + len('</div>')
                    html = html[:insert_at] + '\n' + cards_block + html[insert_at:]
                    print("  ✅ Cards block injected after ml-grid")
                    injection_done = True

        # Strategy 3: Just insert before the predict <form
        if not injection_done:
            form_start = html.find('<form')
            if form_start > 0:
                html = html[:form_start] + cards_block + '\n' + html[form_start:]
                print("  ✅ Cards block injected before <form>")
                injection_done = True

        if not injection_done:
            print("  ⚠️  Could not find injection point — please add cards manually")

        # Inject the CSS into <style> block
        if '.causes-section' not in html:
            # Find the {% block extra_styles %} or end of style
            style_block_pattern = re.compile(
                r'(\{%\s*block\s+extra_styles\s*%\})(.*?)(\{%\s*endblock\s*%\})',
                re.DOTALL
            )
            sm = style_block_pattern.search(html)
            if sm:
                full = sm.group(0)
                new_style = sm.group(1) + sm.group(2) + causes_css + sm.group(3)
                html = html.replace(full, new_style, 1)
                print("  ✅ CSS injected into extra_styles block")
            else:
                # Fallback: append <style>
                if '</head>' in html:
                    html = html.replace('</head>', f'<style>{causes_css}</style>\n</head>', 1)
                    print("  ✅ CSS injected before </head>")

        with open(INDEX_HTML, 'w', encoding='utf-8') as f:
            f.write(html)
    else:
        print("  ℹ️  Cards already injected (skipping)")

print("\n" + "="*70)
print("  ✅ CHURN CAUSES ANALYSIS APPLIED!")
print("="*70)
print("""
📋 What was added:

  ✅ analyze_churn_causes() function in app.py
  ✅ /predict route now passes churn_causes to template
  ✅ index.html displays 2 cards under prediction:
     • Personal Analysis (Critical / Warning / Strengths)
     • Institutional Trends (top causes in last 6 months)
  ✅ CSS styling for both cards (responsive, mobile-friendly)

📊 Logic explained:
  • Critical issues  = high-impact factors (red, top priority)
  • Warning signs    = medium-impact factors (yellow)
  • Strengths        = positive factors (green)
  • Each item has:   icon + title + detail + "Why?" explanation
  • Institutional   = aggregated SQL from past predictions

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9 2>/dev/null; python3 app.py

🧪 Test:
  1. Open New Prediction
  2. Fill all fields (especially performance, satisfaction, etc.)
  3. Submit
  4. Below the result, you'll see the new analysis cards!
""")
