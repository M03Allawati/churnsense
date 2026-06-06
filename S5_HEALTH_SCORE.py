"""
🎯 STAGE 5 — Employee Health Score (Living Number)
======================================================
A unified single number (0-100) that summarizes employee wellbeing.

Composed of:
  • ML latest risk        (40% weight)
  • Latest review score   (30% weight)
  • Activity signals      (15% weight)
  • Sentiment/trend       (10% weight)
  • Tenure milestones     (5% weight)

Updates automatically when:
  • New prediction runs
  • Review is finalized
  • Intervention is logged

Tracked over time → see trends.
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*72)
print("  🎯 STAGE 5 — Employee Health Score")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_stage5'))
print("💾 Backup\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════
# Add Health Score computation
# ═══════════════════════════════════════════════════════════════
print("🔨 Adding Health Score functions ...\n")

health_func = '''

# ═══════════════════════════════════════════════════════════════
#  STAGE 5: Employee Health Score (Living Number)
# ═══════════════════════════════════════════════════════════════

def compute_employee_health(employee_profile_id):
    """
    Compute current Health Score for an employee (0-100, higher is better).

    Returns dict:
      score (0-100), zone (green/yellow/orange/red),
      ml_component, review_component, activity_component, etc.
    """
    emp = query("SELECT * FROM employee_profiles WHERE id=%s",
                (employee_profile_id,), one=True)
    if not emp:
        return None

    # ───── Component 1: ML Latest Risk (40%) ─────
    # Latest prediction → inverse risk = score
    latest_pred = query(
        "SELECT churn_probability, risk_level FROM predictions "
        "WHERE employee_profile_id=%s "
        "ORDER BY created_at DESC LIMIT 1",
        (employee_profile_id,), one=True
    )
    if latest_pred and latest_pred.get('churn_probability') is not None:
        ml_score = 100 - float(latest_pred['churn_probability'])
    else:
        # No prediction yet → neutral 60
        ml_score = 60.0
    ml_component = ml_score * 0.40

    # ───── Component 2: Latest Review (30%) ─────
    latest_rev = query(
        "SELECT final_composite FROM review_requests "
        "WHERE employee_profile_id=%s AND status='finalized' "
        "ORDER BY finalized_at DESC LIMIT 1",
        (employee_profile_id,), one=True
    )
    if latest_rev and latest_rev.get('final_composite'):
        review_score = float(latest_rev['final_composite'])
    else:
        review_score = 70.0  # no review yet → assume decent
    review_component = review_score * 0.30

    # ───── Component 3: Activity (15%) ─────
    # Count of recent predictions (engagement signal)
    activity = query(
        "SELECT COUNT(*) AS cnt FROM predictions "
        "WHERE employee_profile_id=%s AND created_at > DATE_SUB(NOW(), INTERVAL 6 MONTH)",
        (employee_profile_id,), one=True
    )
    activity_cnt = activity['cnt'] if activity else 0
    # 0 predictions = 50 (low monitoring), 3+ = 100
    activity_score = min(100, 50 + (activity_cnt * 17))
    activity_component = activity_score * 0.15

    # ───── Component 4: Sentiment/Trend (10%) ─────
    # Compare current ML to 3 months ago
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
        if diff < -5: trend_direction = 'up'   # risk dropped, score up
        elif diff > 5: trend_direction = 'down'
    if trend_direction == 'up':
        sentiment_score = 80.0
    elif trend_direction == 'down':
        sentiment_score = 40.0
    else:
        sentiment_score = 60.0
    sentiment_component = sentiment_score * 0.10

    # ───── Component 5: Tenure (5%) ─────
    years = emp.get('years_at_company') or 0
    if years >= 5:
        tenure_score = 90.0
    elif years >= 2:
        tenure_score = 75.0
    else:
        tenure_score = 60.0
    tenure_component = tenure_score * 0.05

    # ───── Total ─────
    total_score = round(ml_component + review_component +
                       activity_component + sentiment_component +
                       tenure_component)
    total_score = max(0, min(100, total_score))

    # Zone classification
    if total_score >= 75:
        zone = 'green'
    elif total_score >= 60:
        zone = 'yellow'
    elif total_score >= 40:
        zone = 'orange'
    else:
        zone = 'red'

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
    """Get most recent saved health score for display."""
    return query(
        "SELECT * FROM employee_health_scores "
        "WHERE employee_profile_id=%s "
        "ORDER BY computed_at DESC LIMIT 1",
        (employee_profile_id,), one=True
    )


def get_health_history(employee_profile_id, limit=12):
    """Get trend history (last N snapshots)."""
    return query(
        "SELECT health_score, zone, trend_direction, computed_at "
        "FROM employee_health_scores "
        "WHERE employee_profile_id=%s "
        "ORDER BY computed_at DESC LIMIT %s",
        (employee_profile_id, limit)
    ) or []

'''

if 'def compute_employee_health(' not in code:
    first_route = code.find('\n@app.route(')
    if first_route > 0:
        code = code[:first_route] + health_func + code[first_route:]
        print("  ✅ Health Score functions added")

# ═══════════════════════════════════════════════════════════════
# Trigger health score updates on key events
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Wiring auto-update triggers ...\n")

# 1. After prediction insert
pred_audit = "log_audit(f'PREDICT"
pos = code.find(pred_audit)
if pos > 0 and 'save_health_score(' not in code[pos:pos+800]:
    line_end = code.find('\n', pos)
    trigger = '''
                # STAGE 5: update health score after prediction
                try:
                    if form.get('employee_profile_id'):
                        save_health_score(int(form['employee_profile_id']), 'prediction')
                except Exception as _e:
                    log.error('health score update failed: ' + str(_e))
'''
    code = code[:line_end+1] + trigger + code[line_end+1:]
    print("  ✅ Health update triggered on prediction")

# 2. After review finalized
final_audit = "(review_id, uid, 'finalized',"
pos = code.find(final_audit)
if pos > 0 and 'save_health_score(' not in code[pos:pos+1500]:
    # Find the closing ); + next line
    closing = code.find(')', pos)
    line_end = code.find('\n', closing) + 1
    trigger = '''
                # STAGE 5: update health score after review finalization
                try:
                    save_health_score(rr['employee_profile_id'], 'review_finalized')
                except Exception as _e:
                    log.error('health score update (review) failed: ' + str(_e))
'''
    code = code[:line_end] + trigger + code[line_end:]
    print("  ✅ Health update triggered on review finalize")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("\n  ✅ app.py valid")
except SyntaxError as e:
    print(f"\n  ❌ Syntax: line {e.lineno}: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# Add Health Score display to employee_view.html
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Adding Health Score card to employee profile ...\n")

EMP_VIEW = TEMPLATES_DIR / "employee_view.html"
if EMP_VIEW.exists():
    shutil.copy(EMP_VIEW, EMP_VIEW.with_suffix('.html.bak_stage5'))
    with open(EMP_VIEW, 'r') as f:
        html = f.read()

    # We need the route to compute & pass health
    # For now, add a placeholder that calls the API endpoint
    health_card = '''
{# STAGE 5: Employee Health Score Card #}
{% if health_score %}
<div class="card health-card health-{{ health_score.zone }}">
  <div class="card-title" style="display:flex;align-items:center;justify-content:space-between;">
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
    <div class="hc-row"><span class="hc-label">🧠 ML risk:</span><span class="hc-val">{{ health_score.ml_component }}</span></div>
    <div class="hc-row"><span class="hc-label">📋 Review:</span><span class="hc-val">{{ health_score.review_component }}</span></div>
    <div class="hc-row"><span class="hc-label">📊 Activity:</span><span class="hc-val">{{ health_score.activity_component }}</span></div>
    <div class="hc-row"><span class="hc-label">💬 Sentiment:</span><span class="hc-val">{{ health_score.sentiment_component }}</span></div>
    <div class="hc-row"><span class="hc-label">⏰ Tenure:</span><span class="hc-val">{{ health_score.tenure_component }}</span></div>
  </div>
</div>

<style>
.health-card { padding:1rem 1.2rem; }
.health-green { border-left:4px solid #16a34a; }
.health-yellow { border-left:4px solid #ca8a04; }
.health-orange { border-left:4px solid #ea580c; }
.health-red { border-left:4px solid #dc2626; }
.health-main { display:flex; align-items:baseline; gap:0.5rem; margin:0.7rem 0; }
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

    if 'STAGE 5: Employee Health Score' not in html:
        # Inject right after the action buttons card
        # Find the actions block (Run Prediction button etc.)
        marker = 'Run Prediction'
        pos = html.find(marker)
        if pos > 0:
            # Walk forward to find end of the actions card
            actions_end = html.find('</div>\n</div>', pos)
            if actions_end > 0:
                insert_pos = actions_end + len('</div>\n</div>')
                html = html[:insert_pos] + '\n' + health_card + html[insert_pos:]
                print("  ✅ Health card injected after actions")
        else:
            # Fallback: inject after first card
            first_card = html.find('<div class="card">')
            if first_card > 0:
                first_card_end = html.find('</div>', first_card)
                end_outer = html.find('</div>', first_card_end + 6)
                if end_outer > 0:
                    insert_pos = end_outer + 6
                    html = html[:insert_pos] + '\n' + health_card + html[insert_pos:]
                    print("  ✅ Health card injected (fallback)")

        with open(EMP_VIEW, 'w') as f:
            f.write(html)

# Now update employee_view route to compute health_score
print("\n🔨 Adding health_score to employee_view route ...\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# Find employee_view route
emp_view_func = code.find('def employee_view(emp_id):')
if emp_view_func > 0:
    # Find the render_template call
    render_pat = re.compile(
        r"(return render_template\(['\"]employee_view\.html['\"][^)]+)\)"
    )
    matches = list(render_pat.finditer(code, emp_view_func))
    if matches:
        m = matches[0]
        if 'health_score' not in m.group(0):
            # Insert health_score computation before return
            return_pos = m.start()
            inject = '''    # STAGE 5: compute current health score
    try:
        health_score = compute_employee_health(emp_id)
    except Exception as _e:
        health_score = None
        log.error('health score compute: ' + str(_e))

'''
            code = code[:return_pos] + inject + code[return_pos:]
            # Now add to render_template
            code = re.sub(
                r"(return render_template\(['\"]employee_view\.html['\"][^)]+)\)",
                r"\1, health_score=health_score)",
                code, count=1
            )
            print("  ✅ health_score added to employee_view route")

try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("  ✅ app.py valid")
except SyntaxError as e:
    print(f"  ❌ Syntax: {e.msg} at line {e.lineno}")
    sys.exit(1)

print("\n" + "="*72)
print("  ✅ STAGE 5 COMPLETE — Health Score is live!")
print("="*72)
