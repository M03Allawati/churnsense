"""
🎯 STAGE 5 v2 — Employee Health Score (FIXED)
=================================================
Fixed version: detects ACTUAL indent of surrounding code
before injecting health-score triggers.

The previous S5 used hardcoded 16-space indent which broke
the predict function's structure.
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*72)
print("  🎯 STAGE 5 v2 — Health Score (Safe Indent)")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_s5v2'))
print("💾 Backup: app.py.bak_s5v2\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# Quick sanity
try:
    ast.parse(code)
    print("✅ Starting from valid app.py\n")
except SyntaxError as e:
    print(f"❌ app.py is already broken at line {e.lineno}: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# 1. Add Health Score functions (module level - no indent issues)
# ═══════════════════════════════════════════════════════════════
print("🔨 1. Adding Health Score functions ...\n")

health_func = '''

# ═══════════════════════════════════════════════════════════════
#  STAGE 5: Employee Health Score (Living Number)
# ═══════════════════════════════════════════════════════════════

def compute_employee_health(employee_profile_id):
    """Compute current Health Score (0-100, higher = better)."""
    emp = query("SELECT * FROM employee_profiles WHERE id=%s",
                (employee_profile_id,), one=True)
    if not emp:
        return None

    # ML component (40%)
    latest_pred = query(
        "SELECT churn_probability, risk_level FROM predictions "
        "WHERE employee_profile_id=%s "
        "ORDER BY created_at DESC LIMIT 1",
        (employee_profile_id,), one=True
    )
    if latest_pred and latest_pred.get('churn_probability') is not None:
        ml_score = 100 - float(latest_pred['churn_probability'])
    else:
        ml_score = 60.0
    ml_component = ml_score * 0.40

    # Review component (30%)
    latest_rev = query(
        "SELECT final_composite FROM review_requests "
        "WHERE employee_profile_id=%s AND status='finalized' "
        "ORDER BY finalized_at DESC LIMIT 1",
        (employee_profile_id,), one=True
    )
    if latest_rev and latest_rev.get('final_composite'):
        review_score = float(latest_rev['final_composite'])
    else:
        review_score = 70.0
    review_component = review_score * 0.30

    # Activity (15%)
    activity = query(
        "SELECT COUNT(*) AS cnt FROM predictions "
        "WHERE employee_profile_id=%s AND created_at > DATE_SUB(NOW(), INTERVAL 6 MONTH)",
        (employee_profile_id,), one=True
    )
    activity_cnt = activity['cnt'] if activity else 0
    activity_score = min(100, 50 + (activity_cnt * 17))
    activity_component = activity_score * 0.15

    # Sentiment/trend (10%)
    older_pred = query(
        "SELECT churn_probability FROM predictions "
        "WHERE employee_profile_id=%s "
        "AND created_at < DATE_SUB(NOW(), INTERVAL 3 MONTH) "
        "ORDER BY created_at DESC LIMIT 1",
        (employee_profile_id,), one=True
    )
    trend_direction = 'stable'
    if latest_pred and older_pred:
        diff = float(latest_pred['churn_probability']) - float(older_pred['churn_probability'])
        if diff < -5: trend_direction = 'up'
        elif diff > 5: trend_direction = 'down'
    sentiment_score = 80.0 if trend_direction == 'up' else (40.0 if trend_direction == 'down' else 60.0)
    sentiment_component = sentiment_score * 0.10

    # Tenure (5%)
    years = emp.get('years_at_company') or 0
    tenure_score = 90.0 if years >= 5 else (75.0 if years >= 2 else 60.0)
    tenure_component = tenure_score * 0.05

    total_score = round(ml_component + review_component +
                       activity_component + sentiment_component +
                       tenure_component)
    total_score = max(0, min(100, total_score))

    if total_score >= 75: zone = 'green'
    elif total_score >= 60: zone = 'yellow'
    elif total_score >= 40: zone = 'orange'
    else: zone = 'red'

    return {
        'score': total_score,
        'zone': zone,
        'trend': trend_direction,
        'ml_component': round(ml_component, 1),
        'review_component': round(review_component, 1),
        'activity_component': round(activity_component, 1),
        'sentiment_component': round(sentiment_component, 1),
        'tenure_component': round(tenure_component, 1),
    }


def save_health_score(employee_profile_id, computed_by='auto'):
    """Compute and save health score snapshot."""
    h = compute_employee_health(employee_profile_id)
    if not h:
        return None
    emp = query("SELECT institution_id FROM employee_profiles WHERE id=%s",
                (employee_profile_id,), one=True)
    if not emp:
        return None
    execute(
        "INSERT INTO employee_health_scores "
        "(institution_id, employee_profile_id, health_score, "
        " ml_component, review_component, activity_component, "
        " sentiment_component, tenure_component, zone, trend_direction, computed_by) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (emp['institution_id'], employee_profile_id, h['score'],
         h['ml_component'], h['review_component'], h['activity_component'],
         h['sentiment_component'], h['tenure_component'],
         h['zone'], h['trend'], computed_by)
    )
    return h


def get_latest_health_score(employee_profile_id):
    """Get most recent saved snapshot."""
    return query(
        "SELECT * FROM employee_health_scores "
        "WHERE employee_profile_id=%s "
        "ORDER BY computed_at DESC LIMIT 1",
        (employee_profile_id,), one=True
    )

'''

if 'def compute_employee_health(' not in code:
    first_route = code.find('\n@app.route(')
    if first_route > 0:
        code = code[:first_route] + health_func + code[first_route:]
        print("  ✅ Health Score functions added (module level)")

# Validate after functions
try:
    ast.parse(code)
    print("  ✅ Still valid after functions")
except SyntaxError as e:
    print(f"  ❌ Functions broke syntax: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# 2. Add health_score to employee_view route (SAFE injection)
# ═══════════════════════════════════════════════════════════════
print("\n🔨 2. Wiring health_score to employee_view route ...\n")

# Find employee_view function
emp_view_pos = code.find('def employee_view(emp_id):')
if emp_view_pos > 0:
    # Find return render_template
    render_match = re.search(
        r"^(\s+)return render_template\(['\"]employee_view\.html['\"]",
        code[emp_view_pos:emp_view_pos+5000],
        re.MULTILINE
    )
    if render_match:
        # Get the EXACT indent
        indent = render_match.group(1)
        absolute_pos = emp_view_pos + render_match.start()

        # Check if already has health_score
        # Look for "health_score=" within the next 500 chars
        next_chunk = code[absolute_pos:absolute_pos+500]
        if 'health_score=' not in next_chunk:
            # Inject computation BEFORE the return, with SAME indent
            inject = f"{indent}# STAGE 5: compute health score\n{indent}health_score = compute_employee_health(emp_id)\n\n"
            code = code[:absolute_pos] + inject + code[absolute_pos:]
            print(f"  ✅ Injected health_score computation (indent={len(indent)})")

            # Now add to render_template — find updated position
            new_pos = code.find("return render_template('employee_view.html'", emp_view_pos)
            if new_pos < 0:
                new_pos = code.find('return render_template("employee_view.html"', emp_view_pos)

            if new_pos > 0:
                # Find closing ) of this call
                # Track parens
                p_open = code.find('(', new_pos)
                depth = 1
                p_close = p_open + 1
                while depth > 0 and p_close < len(code):
                    if code[p_close] == '(': depth += 1
                    elif code[p_close] == ')': depth -= 1
                    p_close += 1
                # p_close-1 is the closing )

                if 'health_score=' not in code[new_pos:p_close]:
                    # Insert before the )
                    insertion = ", health_score=health_score"
                    code = code[:p_close-1] + insertion + code[p_close-1:]
                    print("  ✅ Added health_score to render_template")
        else:
            print("  ℹ️  health_score already in route")
    else:
        print("  ⚠️  Could not find return statement in employee_view")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("\n  ✅ app.py is VALID")
except SyntaxError as e:
    print(f"\n  ❌ Syntax error at line {e.lineno}: {e.msg}")
    # Show context
    lines = code.split('\n')
    for i in range(max(0, e.lineno - 3), min(len(lines), e.lineno + 2)):
        marker = ">>>" if i+1 == e.lineno else "   "
        print(f"    {marker} {i+1}: {lines[i][:100]}")
    print("\n  ⚠️  NOT saving — keeping previous valid version")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# 3. Add Health Score card to employee_view.html
# ═══════════════════════════════════════════════════════════════
print("\n🔨 3. Adding Health Score card to template ...\n")

EMP_VIEW = TEMPLATES_DIR / "employee_view.html"
if EMP_VIEW.exists():
    shutil.copy(EMP_VIEW, EMP_VIEW.with_suffix('.html.bak_s5v2'))
    with open(EMP_VIEW, 'r') as f:
        html = f.read()

    health_card = '''
{# STAGE 5: Employee Health Score Card #}
{% if health_score %}
<div class="card health-card health-{{ health_score.zone }}">
  <div class="card-title" style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:0.5rem;">
    <span>🎯 Employee Health Score</span>
    <span class="health-trend trend-{{ health_score.trend }}">
      {% if health_score.trend == 'up' %}▲ Improving
      {% elif health_score.trend == 'down' %}▼ Declining
      {% else %}● Stable{% endif %}
    </span>
  </div>
  <div class="health-main">
    <div class="health-score-big">{{ health_score.score }}</div>
    <div class="health-score-label">/ 100</div>
    <div class="health-zone-label zone-{{ health_score.zone }}">
      {% if health_score.zone == 'green' %}🟢 Healthy
      {% elif health_score.zone == 'yellow' %}🟡 Watch
      {% elif health_score.zone == 'orange' %}🟠 At Risk
      {% else %}🔴 Critical{% endif %}
    </div>
  </div>
  <div class="health-bar">
    <div class="health-bar-fill zone-{{ health_score.zone }}" style="width:{{ health_score.score }}%;"></div>
  </div>
  <div class="health-components">
    <div class="hc-row"><span class="hc-label">🧠 ML:</span><span class="hc-val">{{ health_score.ml_component }}</span></div>
    <div class="hc-row"><span class="hc-label">📋 Review:</span><span class="hc-val">{{ health_score.review_component }}</span></div>
    <div class="hc-row"><span class="hc-label">📊 Activity:</span><span class="hc-val">{{ health_score.activity_component }}</span></div>
    <div class="hc-row"><span class="hc-label">💬 Trend:</span><span class="hc-val">{{ health_score.sentiment_component }}</span></div>
    <div class="hc-row"><span class="hc-label">⏰ Tenure:</span><span class="hc-val">{{ health_score.tenure_component }}</span></div>
  </div>
</div>
<style>
.health-card { padding:1rem 1.2rem; }
.health-green { border-left:4px solid #16a34a; }
.health-yellow { border-left:4px solid #ca8a04; }
.health-orange { border-left:4px solid #ea580c; }
.health-red { border-left:4px solid #dc2626; }
.health-main { display:flex; align-items:baseline; gap:0.5rem; margin:0.7rem 0; flex-wrap:wrap; }
.health-score-big { font-size:3rem; font-weight:800; color:var(--text); line-height:1; }
.health-score-label { font-size:1rem; color:var(--mut); }
.health-zone-label { margin-left:auto; font-size:0.85rem; font-weight:600; padding:0.3rem 0.7rem; border-radius:6px; }
.zone-green { background:rgba(34,197,94,0.15); color:#86efac; }
.zone-yellow { background:rgba(202,138,4,0.15); color:#fcd34d; }
.zone-orange { background:rgba(234,88,12,0.15); color:#fdba74; }
.zone-red { background:rgba(220,38,38,0.15); color:#fca5a5; }
.health-bar { height:8px; background:var(--s2); border-radius:4px; overflow:hidden; margin-bottom:1rem; }
.health-bar-fill { height:100%; border-radius:4px; transition:width 0.5s; }
.health-bar-fill.zone-green { background:#16a34a; }
.health-bar-fill.zone-yellow { background:#ca8a04; }
.health-bar-fill.zone-orange { background:#ea580c; }
.health-bar-fill.zone-red { background:#dc2626; }
.health-components { display:grid; grid-template-columns:repeat(auto-fit,minmax(110px,1fr)); gap:0.4rem; }
.hc-row { display:flex; justify-content:space-between; padding:0.3rem 0.5rem; background:var(--s1); border-radius:4px; font-size:0.72rem; }
.hc-label { color:var(--mut); }
.hc-val { font-weight:600; color:var(--text); }
.health-trend { font-size:0.75rem; padding:0.2rem 0.5rem; border-radius:4px; }
.trend-up { background:rgba(34,197,94,0.15); color:#86efac; }
.trend-down { background:rgba(239,68,68,0.15); color:#fca5a5; }
.trend-stable { background:var(--s2); color:var(--mut); }
</style>
{% endif %}
'''

    if 'STAGE 5: Employee Health Score Card' not in html:
        # Inject after the first card (profile info)
        # Look for </div></div> pattern after first card
        first_card_close = html.find('</div>', html.find('<div class="card">'))
        if first_card_close > 0:
            # walk to end of this outer container
            second_close = html.find('</div>', first_card_close + 6)
            if second_close > 0:
                insert_pos = second_close + 6
                html = html[:insert_pos] + '\n' + health_card + html[insert_pos:]
                with open(EMP_VIEW, 'w') as f:
                    f.write(html)
                print("  ✅ Health card added to employee_view template")
    else:
        print("  ℹ️  Already present")

print("\n" + "="*72)
print("  ✅ STAGE 5 v2 COMPLETE — Health Score live!")
print("="*72)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   /employees/<id> → see "🎯 Employee Health Score: XX/100"

Note: Health Score auto-computes on display. Save snapshots via:
  - Predict for an employee (call save_health_score in route)
  - Finalize a review (call save_health_score in finalize)

For now, every employee_view computes a LIVE score on display.
""")
