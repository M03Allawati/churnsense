"""
═══════════════════════════════════════════════════════════════════════
PHASE 4: 5-DIMENSION RISK DECOMPOSITION (Peakon-style)
═══════════════════════════════════════════════════════════════════════
Instead of one risk score, show:
  🟢 Engagement Risk     (from self-assessment dimensions)
  🟡 Performance Risk    (from manager 360 input)
  🟠 Compensation Risk   (from salary/market data)
  🔴 Career Risk         (from career stagnation indicators)
  🟣 Behavioral Risk     (from attendance/sick patterns)

Plus SHAP-style top 3 drivers (e.g., "18 months since promotion +24%")
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🎯 PHASE 4: 5-Dimension Risk Decomposition")
print("="*70)

shutil.copy('app.py', f'app.py.bak_ultra_phase4_{TS}')
print(f"📦 Backup: app.py.bak_ultra_phase4_{TS}")

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Add risk calculation helper functions to app.py
# ═══════════════════════════════════════════════════════════════════
print("\n[1/3] Adding risk calculation engine to app.py ...")

with open('app.py') as f:
    code = f.read()

if 'def compute_5dim_risk' not in code:
    RISK_ENGINE = '''

# ═══════════════════════════════════════════════════════════════════
# 5-DIMENSION RISK DECOMPOSITION ENGINE (Phase 4 - Peakon-style)
# ═══════════════════════════════════════════════════════════════════

def compute_5dim_risk(employee_id, save_history=True):
    """
    Compute 5-dimensional risk decomposition for an employee.
    
    Returns dict with:
        - overall_risk (0-100)
        - risk_level (low/medium/high/critical)
        - dimensions: {engagement, performance, compensation, career, behavioral}
        - top_drivers: [{factor, impact, direction}, ...]
    """
    # Fetch comprehensive employee data
    emp = safe_query("""
        SELECT u.*, 
               TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years_at_company
        FROM users u WHERE u.id=%s
    """, (employee_id,), one=True, default={})
    
    if not emp:
        return None
    
    # Latest self-assessment
    assess = safe_query("""
        SELECT * FROM employee_self_assessments WHERE user_id=%s
        ORDER BY created_at DESC LIMIT 1
    """, (employee_id,), one=True, default={})
    
    # Latest manager 360
    mgr360 = safe_query("""
        SELECT * FROM manager_360_inputs WHERE employee_id=%s
        ORDER BY created_at DESC LIMIT 1
    """, (employee_id,), one=True, default={})
    
    # ──────────────────────────────────────────────────────
    # DIMENSION 1: ENGAGEMENT RISK (0-100, higher = more risk)
    # ──────────────────────────────────────────────────────
    engagement_risk = 50.0  # neutral default
    if assess:
        # Average all dimension scores (1-5 scale)
        dim_scores = []
        for f in ['purpose_score', 'clarity_score', 'growth_score',
                  'empowerment_score', 'connection_score', 'wellbeing_score',
                  'respect_feedback_score', 'js_score', 'wlb_score',
                  'mgr_score', 'cg_score', 'em_score']:
            if assess.get(f) is not None:
                dim_scores.append(float(assess[f]))
        
        if dim_scores:
            avg_score = sum(dim_scores) / len(dim_scores)
            # Convert 1-5 score → 0-100 risk (inverse: 5=0% risk, 1=100% risk)
            engagement_risk = round((5 - avg_score) / 4 * 100, 2)
            engagement_risk = max(0, min(100, engagement_risk))
    
    # ──────────────────────────────────────────────────────
    # DIMENSION 2: PERFORMANCE RISK (from manager 360)
    # ──────────────────────────────────────────────────────
    performance_risk = 50.0
    if mgr360:
        # Inverse: high performance = low risk
        quality = float(mgr360.get('quality_of_work') or 3)
        skills = float(mgr360.get('skills_proficiency') or 3)
        initiative = float(mgr360.get('initiative_shown') or 3)
        reliability = float(mgr360.get('reliability_score') or 3)
        goal_pct = float(mgr360.get('goal_achievement_pct') or 70)
        
        # Average performance (1-5 scale) → risk
        perf_avg = (quality + skills + initiative + reliability) / 4
        perf_from_ratings = (5 - perf_avg) / 4 * 100
        
        # Goal achievement (0-100% → reverse to risk)
        perf_from_goals = 100 - goal_pct
        
        performance_risk = round((perf_from_ratings * 0.7) + (perf_from_goals * 0.3), 2)
        performance_risk = max(0, min(100, performance_risk))
    
    # ──────────────────────────────────────────────────────
    # DIMENSION 3: COMPENSATION RISK
    # ──────────────────────────────────────────────────────
    compensation_risk = 30.0  # default low if unknown
    
    market_pos = emp.get('salary_market_position') or 'unknown'
    if mgr360 and mgr360.get('salary_vs_market'):
        market_pos = mgr360.get('salary_vs_market')
    
    if market_pos == 'below':
        compensation_risk = 75
    elif market_pos == 'at':
        compensation_risk = 35
    elif market_pos == 'above':
        compensation_risk = 15
    
    # Months since raise
    mths_raise = emp.get('months_since_last_raise')
    if mgr360 and mgr360.get('months_since_last_raise_obs'):
        mths_raise = mgr360.get('months_since_last_raise_obs')
    
    if mths_raise:
        mths_raise = int(mths_raise)
        if mths_raise > 24:
            compensation_risk = min(100, compensation_risk + 20)
        elif mths_raise > 18:
            compensation_risk = min(100, compensation_risk + 10)
        elif mths_raise > 12:
            compensation_risk = min(100, compensation_risk + 5)
    
    # Last bonus boost
    if mgr360 and mgr360.get('last_bonus_amount'):
        if float(mgr360.get('last_bonus_amount') or 0) > 0:
            compensation_risk = max(0, compensation_risk - 10)
    
    compensation_risk = round(compensation_risk, 2)
    
    # ──────────────────────────────────────────────────────
    # DIMENSION 4: CAREER RISK (Workday 2025: #1 driver)
    # ──────────────────────────────────────────────────────
    career_risk = 30.0
    
    # Years since last promotion
    years_since_promo = emp.get('years_since_last_promotion')
    if mgr360 and mgr360.get('months_since_last_promotion_obs'):
        years_since_promo = (mgr360.get('months_since_last_promotion_obs') or 0) / 12.0
    
    if years_since_promo is not None:
        years_since_promo = float(years_since_promo)
        if years_since_promo > 4:
            career_risk = 85
        elif years_since_promo > 3:
            career_risk = 70
        elif years_since_promo > 2:
            career_risk = 55
        elif years_since_promo > 1.5:
            career_risk = 40
        else:
            career_risk = 20
    
    # Training boost
    training_hrs = emp.get('training_hours_last_year') or 0
    if mgr360 and mgr360.get('training_hours_completed_obs') is not None:
        training_hrs = mgr360.get('training_hours_completed_obs') or 0
    training_hrs = float(training_hrs)
    
    if training_hrs < 5:
        career_risk = min(100, career_risk + 10)
    elif training_hrs > 40:
        career_risk = max(0, career_risk - 10)
    
    # Internal mobility
    if mgr360:
        mobility = int(mgr360.get('internal_mobility_offered') or 0)
        if mobility == 0:
            career_risk = min(100, career_risk + 5)
        elif mobility >= 2:
            career_risk = max(0, career_risk - 10)
    
    # Skills gap penalty
    if mgr360 and mgr360.get('skills_gap_identified'):
        career_risk = min(100, career_risk + 10)
    
    # Growth dimension from self-assessment
    if assess and assess.get('growth_score') is not None:
        growth_score = float(assess['growth_score'])
        if growth_score < 2.5:
            career_risk = min(100, career_risk + 15)
        elif growth_score > 4.0:
            career_risk = max(0, career_risk - 10)
    
    career_risk = round(career_risk, 2)
    
    # ──────────────────────────────────────────────────────
    # DIMENSION 5: BEHAVIORAL RISK
    # ──────────────────────────────────────────────────────
    behavioral_risk = 20.0
    if mgr360:
        absences = int(mgr360.get('absences_last_30d') or 0)
        lates = int(mgr360.get('late_arrivals_last_30d') or 0)
        sick = mgr360.get('sick_leave_frequency') or 'normal'
        conflicts = int(mgr360.get('conflict_incidents') or 0)
        disengaged = bool(mgr360.get('visible_disengagement'))
        
        if absences > 5:
            behavioral_risk += 25
        elif absences > 3:
            behavioral_risk += 15
        elif absences > 1:
            behavioral_risk += 5
        
        if lates > 5:
            behavioral_risk += 15
        elif lates > 3:
            behavioral_risk += 8
        
        if sick == 'high':
            behavioral_risk += 20
        elif sick == 'low':
            behavioral_risk -= 5
        
        if conflicts > 2:
            behavioral_risk += 20
        elif conflicts > 0:
            behavioral_risk += 10
        
        if disengaged:
            behavioral_risk += 25
    
    behavioral_risk = max(0, min(100, round(behavioral_risk, 2)))
    
    # ──────────────────────────────────────────────────────
    # OVERALL COMPOSITE (weighted average)
    # ──────────────────────────────────────────────────────
    # Weights: Career & Engagement matter most (Workday 2025 findings)
    weights = {
        'engagement': 0.25,
        'performance': 0.15,
        'compensation': 0.20,
        'career': 0.25,
        'behavioral': 0.15
    }
    
    overall = round(
        engagement_risk * weights['engagement'] +
        performance_risk * weights['performance'] +
        compensation_risk * weights['compensation'] +
        career_risk * weights['career'] +
        behavioral_risk * weights['behavioral'],
        2
    )
    
    if overall >= 70:
        risk_level = 'critical'
    elif overall >= 50:
        risk_level = 'high'
    elif overall >= 30:
        risk_level = 'medium'
    else:
        risk_level = 'low'
    
    # ──────────────────────────────────────────────────────
    # TOP DRIVERS (SHAP-style explanations)
    # ──────────────────────────────────────────────────────
    drivers = []
    
    # Check each significant risk factor
    if years_since_promo is not None and years_since_promo > 2:
        drivers.append({
            'factor': f"{years_since_promo:.1f} years since last promotion",
            'impact': round(min(25, years_since_promo * 6), 1),
            'direction': 'up',
            'dimension': 'career'
        })
    
    if mths_raise and int(mths_raise) > 18:
        drivers.append({
            'factor': f"{mths_raise} months since last raise",
            'impact': round(min(20, int(mths_raise) * 0.8), 1),
            'direction': 'up',
            'dimension': 'compensation'
        })
    
    if market_pos == 'below':
        drivers.append({
            'factor': "Salary below market rate",
            'impact': 18.0,
            'direction': 'up',
            'dimension': 'compensation'
        })
    
    if assess and assess.get('growth_score') and float(assess['growth_score']) < 2.5:
        drivers.append({
            'factor': "Very low growth/development score",
            'impact': 22.0,
            'direction': 'up',
            'dimension': 'engagement'
        })
    
    if assess and assess.get('wellbeing_score') and float(assess['wellbeing_score']) < 2.5:
        drivers.append({
            'factor': "Poor wellbeing/burnout indicators",
            'impact': 20.0,
            'direction': 'up',
            'dimension': 'engagement'
        })
    
    if assess and assess.get('connection_q4') and int(assess['connection_q4']) <= 2:
        drivers.append({
            'factor': "Would not recommend workplace (low eNPS)",
            'impact': 24.0,
            'direction': 'up',
            'dimension': 'engagement'
        })
    
    if mgr360 and mgr360.get('visible_disengagement'):
        drivers.append({
            'factor': "Manager observed disengagement signs",
            'impact': 20.0,
            'direction': 'up',
            'dimension': 'behavioral'
        })
    
    if mgr360 and mgr360.get('manager_recommendation') == 'high_risk':
        drivers.append({
            'factor': "Manager flagged as high risk",
            'impact': 22.0,
            'direction': 'up',
            'dimension': 'performance'
        })
    
    # Positive (risk-reducing) drivers
    if mgr360 and mgr360.get('quality_of_work') and int(mgr360['quality_of_work']) >= 4:
        drivers.append({
            'factor': "Strong work quality rating",
            'impact': -8.0,
            'direction': 'down',
            'dimension': 'performance'
        })
    
    if assess and assess.get('connection_q2') and int(assess['connection_q2']) >= 4:
        drivers.append({
            'factor': "Strong manager relationship",
            'impact': -10.0,
            'direction': 'down',
            'dimension': 'engagement'
        })
    
    if training_hrs > 40:
        drivers.append({
            'factor': "High training engagement (40+ hours)",
            'impact': -8.0,
            'direction': 'down',
            'dimension': 'career'
        })
    
    # Sort by absolute impact, keep top 5
    drivers.sort(key=lambda d: -abs(d['impact']))
    drivers = drivers[:5]
    
    result = {
        'overall_risk_score': overall,
        'risk_level': risk_level,
        'dimensions': {
            'engagement': engagement_risk,
            'performance': performance_risk,
            'compensation': compensation_risk,
            'career': career_risk,
            'behavioral': behavioral_risk
        },
        'top_drivers': drivers,
        'has_self_assessment': bool(assess),
        'has_manager_360': bool(mgr360)
    }
    
    # Save to history if requested
    if save_history:
        try:
            import json as _json
            assess_id = assess.get('id') if assess else None
            mgr360_id = mgr360.get('id') if mgr360 else None
            execute("""
                INSERT INTO risk_score_history (
                    employee_id, institution_id,
                    overall_risk_score, risk_level,
                    engagement_risk, performance_risk, compensation_risk,
                    career_risk, behavioral_risk,
                    top_drivers, assessment_id, manager_360_id,
                    computed_by, computed_at
                ) VALUES (
                    %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, 'auto', NOW()
                )
            """, (
                employee_id, emp.get('institution_id'),
                overall, risk_level,
                engagement_risk, performance_risk, compensation_risk,
                career_risk, behavioral_risk,
                _json.dumps(drivers), assess_id, mgr360_id
            ))
        except Exception as e:
            print(f"Warning: could not save risk history: {e}")
    
    return result


@app.route('/api/risk-decomposition/<int:employee_id>')
@login_required
def api_risk_decomposition(employee_id):
    """Get 5-dimension risk decomposition for an employee"""
    role = session.get('role')
    uid = session.get('user_id')
    iid = session.get('institution_id')
    
    # Permission: self, manager, HR
    if employee_id != uid:
        if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
            return jsonify({'success': False, 'message': 'Permission denied'}), 403
    
    # Verify same institution
    emp_inst = safe_query("SELECT institution_id FROM users WHERE id=%s", (employee_id,), one=True, default={})
    if emp_inst.get('institution_id') != iid and role != 'super_admin':
        return jsonify({'success': False, 'message': 'Permission denied'}), 403
    
    result = compute_5dim_risk(employee_id, save_history=False)
    if result is None:
        return jsonify({'success': False, 'message': 'Employee not found'}), 404
    
    return jsonify({'success': True, 'risk': result})


@app.route('/risk-profile/<int:employee_id>')
@login_required
def view_risk_profile(employee_id):
    """View detailed 5-dim risk profile page"""
    role = session.get('role')
    uid = session.get('user_id')
    iid = session.get('institution_id')
    
    if employee_id != uid:
        if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
            flash('Permission denied', 'error')
            return redirect(url_for('dashboard'))
    
    emp = safe_query("""
        SELECT id, full_name, email, employee_code, department, role, hire_date,
               TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years
        FROM users WHERE id=%s AND institution_id=%s
    """, (employee_id, iid), one=True, default=None)
    
    if not emp:
        flash('Employee not found', 'error')
        return redirect(url_for('dashboard'))
    
    risk = compute_5dim_risk(employee_id, save_history=True)
    
    # History trend (last 10 entries)
    history = safe_query("""
        SELECT overall_risk_score, risk_level, computed_at
        FROM risk_score_history WHERE employee_id=%s
        ORDER BY computed_at DESC LIMIT 10
    """, (employee_id,), default=[])
    
    return render_template('staff/risk_profile.html', emp=emp, risk=risk, history=history)

'''
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + RISK_ENGINE + code[main_match.start():]
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("   ✓ Risk engine added (compute_5dim_risk + 2 routes)")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_ultra_phase4_{TS}', 'app.py')
            exit(1)
else:
    print("   ⏭️  Risk engine already exists")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Create risk profile template
# ═══════════════════════════════════════════════════════════════════
print("\n[2/3] Creating risk profile template ...")

RISK_PROFILE = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">🎯 Risk Profile — {{ emp.full_name }}</h1>
</div>

<!-- Overall Risk Banner -->
{% set risk_colors = {'low':'#22c55e', 'medium':'#f59e0b', 'high':'#ef4444', 'critical':'#dc2626'} %}
{% set rcolor = risk_colors.get(risk.risk_level, '#94a3b8') %}

<div style="background:linear-gradient(135deg, {{ rcolor }}15, transparent); border:1px solid {{ rcolor }}40; border-radius:14px; padding:1.5rem; margin-bottom:1.2rem;">
  <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:1rem;">
    <div>
      <h3 style="margin:0 0 .3rem 0; color:{{ rcolor }};">Overall Churn Risk</h3>
      <p style="margin:0; opacity:.85; font-size:.85rem;">
        {{ emp.department or '—' }} • {{ emp.role.replace('_',' ').title() }} • {{ emp.years or 0 }}y tenure
      </p>
    </div>
    <div style="text-align:right;">
      <div style="font-size:2.5rem; font-weight:800; color:{{ rcolor }};">{{ "%.0f"|format(risk.overall_risk_score) }}%</div>
      <div style="font-size:.85rem; font-weight:600; color:{{ rcolor }}; text-transform:uppercase; letter-spacing:.05em;">{{ risk.risk_level }} RISK</div>
    </div>
  </div>
  
  {% if not risk.has_self_assessment or not risk.has_manager_360 %}
  <div style="margin-top:.8rem; padding:.6rem; background:#f59e0b20; border-radius:6px; border-left:3px solid #f59e0b; font-size:.78rem;">
    ⚠ <strong>Incomplete data:</strong>
    {% if not risk.has_self_assessment %}Self-assessment missing.{% endif %}
    {% if not risk.has_manager_360 %} Manager 360° input missing.{% endif %}
    Score is based on partial data.
  </div>
  {% endif %}
</div>

<!-- 5-Dimension Breakdown -->
<div class="card" style="margin-bottom:1rem;">
  <h3 style="margin:0 0 1rem 0; font-size:.95rem;">📊 5-Dimension Risk Breakdown (Peakon-style)</h3>
  
  {% set dim_meta = [
    ('engagement', '🟢 Engagement Risk', '#22c55e', 'From self-assessment dimensions'),
    ('performance', '🟡 Performance Risk', '#f59e0b', 'From manager 360 performance metrics'),
    ('compensation', '🟠 Compensation Risk', '#eab308', 'From salary vs market & raise history'),
    ('career', '🔴 Career Risk', '#ef4444', 'From promotion gap, training, mobility'),
    ('behavioral', '🟣 Behavioral Risk', '#a855f7', 'From attendance, sick leave, conflicts')
  ] %}
  
  {% for key, label, color, desc in dim_meta %}
    {% set val = risk.dimensions[key] %}
  <div style="margin-bottom:1rem;">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:.3rem;">
      <div>
        <strong style="font-size:.88rem;">{{ label }}</strong>
        <span style="font-size:.72rem; opacity:.55; margin-left:.5rem;">{{ desc }}</span>
      </div>
      <strong style="font-size:1.05rem; color:{% if val >= 70 %}#dc2626{% elif val >= 50 %}#ef4444{% elif val >= 30 %}#f59e0b{% else %}#22c55e{% endif %};">{{ "%.0f"|format(val) }}%</strong>
    </div>
    <div style="background:var(--s); height:10px; border-radius:99px; overflow:hidden;">
      <div style="height:100%; width:{{ val }}%; background:linear-gradient(90deg, {{ color }}, {% if val >= 70 %}#dc2626{% elif val >= 50 %}#ef4444{% elif val >= 30 %}#f59e0b{% else %}#22c55e{% endif %}); transition:width .5s;"></div>
    </div>
  </div>
  {% endfor %}
</div>

<!-- Top Drivers (SHAP-style) -->
<div class="card" style="margin-bottom:1rem;">
  <h3 style="margin:0 0 .8rem 0; font-size:.95rem;">🔍 Top Risk Drivers <span style="font-size:.7rem; opacity:.5; font-weight:normal;">(SHAP-style explanations)</span></h3>
  
  {% if risk.top_drivers %}
    {% for d in risk.top_drivers %}
    <div style="display:flex; align-items:center; gap:.7rem; padding:.55rem 0;{% if not loop.last %} border-bottom:1px solid var(--bd);{% endif %}">
      <div style="width:24px; height:24px; border-radius:50%; background:{% if d.direction=='up' %}#ef444420; color:#ef4444{% else %}#22c55e20; color:#22c55e{% endif %}; display:flex; align-items:center; justify-content:center; font-weight:700; font-size:.8rem; flex-shrink:0;">
        {% if d.direction == 'up' %}↑{% else %}↓{% endif %}
      </div>
      <div style="flex:1;">
        <strong style="font-size:.85rem;">{{ d.factor }}</strong>
        <div style="font-size:.7rem; opacity:.6; text-transform:capitalize;">{{ d.dimension }} dimension</div>
      </div>
      <span style="font-weight:700; font-size:.9rem; color:{% if d.direction=='up' %}#ef4444{% else %}#22c55e{% endif %};">
        {% if d.direction == 'up' %}+{% endif %}{{ "%.1f"|format(d.impact) }}%
      </span>
    </div>
    {% endfor %}
  {% else %}
    <p style="text-align:center; opacity:.6; padding:1rem; margin:0;">No significant drivers identified.</p>
  {% endif %}
</div>

<!-- Action Recommendations -->
<div class="card" style="margin-bottom:1rem; border-left:3px solid #3b82f6;">
  <h3 style="margin:0 0 .8rem 0; color:#3b82f6; font-size:.95rem;">💡 Recommended Actions</h3>
  <ul style="margin:0; padding-left:1.2rem; font-size:.85rem; line-height:1.7;">
    {% if risk.dimensions.career > 50 %}<li>🚀 <strong>Career conversation</strong> — Discuss growth path and development opportunities</li>{% endif %}
    {% if risk.dimensions.compensation > 50 %}<li>💰 <strong>Compensation review</strong> — Benchmark against market, consider raise/bonus</li>{% endif %}
    {% if risk.dimensions.engagement > 50 %}<li>❤️ <strong>Engagement intervention</strong> — 1-on-1 with manager to address concerns</li>{% endif %}
    {% if risk.dimensions.performance > 50 %}<li>📊 <strong>Performance support</strong> — Clarify expectations, provide coaching</li>{% endif %}
    {% if risk.dimensions.behavioral > 50 %}<li>⚡ <strong>Behavioral check-in</strong> — Address attendance/wellbeing concerns</li>{% endif %}
    {% if risk.overall_risk_score < 30 %}<li>✨ <strong>Recognition</strong> — Low risk, consider recognition for sustained performance</li>{% endif %}
  </ul>
</div>

{% if history|length > 1 %}
<!-- History trend -->
<div class="card">
  <h3 style="margin:0 0 .8rem 0; font-size:.95rem;">📈 Risk Trend</h3>
  <table style="width:100%; border-collapse:collapse;">
    <thead><tr style="border-bottom:1px solid var(--bd);">
      <th style="text-align:left; padding:.4rem; font-size:.72rem; opacity:.65;">DATE</th>
      <th style="text-align:center; padding:.4rem; font-size:.72rem; opacity:.65;">SCORE</th>
      <th style="text-align:center; padding:.4rem; font-size:.72rem; opacity:.65;">LEVEL</th>
    </tr></thead>
    <tbody>
    {% for h in history %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.4rem; font-size:.8rem;">{{ h.computed_at.strftime('%b %d, %Y %H:%M') }}</td>
      <td style="padding:.4rem; text-align:center; font-weight:600;">{{ "%.0f"|format(h.overall_risk_score) }}%</td>
      <td style="padding:.4rem; text-align:center;">
        <span style="padding:.15rem .5rem; border-radius:99px; font-size:.7rem; font-weight:600;
              background:{{ risk_colors.get(h.risk_level, '#94a3b8') }}20;
              color:{{ risk_colors.get(h.risk_level, '#94a3b8') }};">
          {{ h.risk_level|upper }}
        </span>
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
</div>
{% endif %}

<div style="margin-top:1rem; text-align:center;">
  <a href="{{ url_for('dashboard') }}" style="padding:.55rem 1.2rem; background:var(--s); border:1px solid var(--bd); color:var(--text); text-decoration:none; border-radius:8px; font-size:.85rem;">← Back to Dashboard</a>
</div>
{% endblock %}
'''

with open('templates/staff/risk_profile.html', 'w') as f:
    f.write(RISK_PROFILE)
print("   ✓ templates/staff/risk_profile.html")

# ═══════════════════════════════════════════════════════════════════
# STEP 3: Verify
# ═══════════════════════════════════════════════════════════════════
print("\n[3/3] Verification ...")
with open('app.py') as f:
    code = f.read()

checks = {
    'compute_5dim_risk function': 'def compute_5dim_risk' in code,
    'risk-decomposition API': "/api/risk-decomposition/" in code,
    'view_risk_profile route': 'def view_risk_profile' in code,
    'risk_profile.html template': os.path.exists('templates/staff/risk_profile.html'),
}
for label, ok in checks.items():
    print(f"   {'✓' if ok else '✗'} {label}")

print("\n" + "="*70)
print("✅ PHASE 4 COMPLETE")
print("="*70)
print(f"""
📊 What was added:
   • Risk engine: compute_5dim_risk()
   • 5 risk dimensions (Engagement, Performance, Compensation, Career, Behavioral)
   • SHAP-style top drivers explanation
   • Action recommendations
   • Risk trend history
   • Routes:
       /risk-profile/<employee_id>     (view page)
       /api/risk-decomposition/<id>    (JSON API)
   • Template: templates/staff/risk_profile.html

🎯 Use cases:
   • Staff can view their own risk profile
   • Managers can view team risk profiles
   • HR can monitor institution-wide risk patterns

📐 Weighted formula:
   Overall = 0.25×Career + 0.25×Engagement + 0.20×Compensation 
           + 0.15×Performance + 0.15×Behavioral

➡️  Next: Run 05_PHASE5_SEED_TEST_DATA.py
""")
