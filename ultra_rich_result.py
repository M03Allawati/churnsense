#!/usr/bin/env python3
"""
ChurnSense V4.5 — RICH result page (more details)
Rebuilds prediction_result.html to show, in addition to the existing
churn %, staff-vs-HoD dimensions, and routed officers:
  • a prominent RECOMMENDATION banner (retain / monitor / intervene)
  • the ML FEATURES actually used (age, salary, tenure, overtime, WLB,
    job satisfaction, distance, performance, training, promotion gap…)
  • HR OBSERVATIONS from the HoD 360 (quality, goal %, reliability,
    initiative, attendance, disengagement, conflicts, salary-vs-market,
    skills gap)
  • METADATA (prediction date, method, employee profile facts)

Also passes the extra context from dept_review_page's inline render and the
standalone route. SAFE: .bak; targeted.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  RICH result page - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_rich_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

# ── 1) Enrich the standalone prediction_result_page render context ──
OLD_STANDALONE = """    return render_template('staff/prediction_result.html',
                           assessment=assessment, mgr360=mgr360, pred=pred,
                           churn_pct=churn_pct, risk_level=risk_level,
                           top_drivers=top_drivers, dims=dims, officers=officers,
                           manager_recommendation=mgr360.get('manager_recommendation'))"""
NEW_STANDALONE = """    _features = (ml.get('features') if isinstance(ml, dict) else None) or {}
    return render_template('staff/prediction_result.html',
                           assessment=assessment, mgr360=mgr360, pred=pred,
                           churn_pct=churn_pct, risk_level=risk_level,
                           top_drivers=top_drivers, dims=dims, officers=officers,
                           features=_features, advice=pred.get('advice'),
                           manager_recommendation=mgr360.get('manager_recommendation'))"""
if OLD_STANDALONE in c:
    c = c.replace(OLD_STANDALONE, NEW_STANDALONE)
    print("  ✅ enriched standalone render context (features, advice)")
else:
    print("  ⚠️  standalone render not matched")

# ── 2) Enrich the inline (dept_review_page) render context ──
OLD_INLINE = """        return render_template('staff/prediction_result.html',
                               assessment=assessment, mgr360=_mgr360, pred=_pred,
                               churn_pct=_churn_pct, risk_level=_risk,
                               top_drivers=_drivers, dims=_dims, officers=_officers,
                               manager_recommendation=_mgr360.get('manager_recommendation'))"""
NEW_INLINE = """        _features = (_ml.get('features') if isinstance(_ml, dict) else None) or {}
        return render_template('staff/prediction_result.html',
                               assessment=assessment, mgr360=_mgr360, pred=_pred,
                               churn_pct=_churn_pct, risk_level=_risk,
                               top_drivers=_drivers, dims=_dims, officers=_officers,
                               features=_features, advice=_pred.get('advice'),
                               manager_recommendation=_mgr360.get('manager_recommendation'))"""
if OLD_INLINE in c:
    c = c.replace(OLD_INLINE, NEW_INLINE)
    print("  ✅ enriched inline render context (features, advice)")
else:
    print("  ⚠️  inline render not matched")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_rich_{TS}", APP)
    raise SystemExit("Aborted — restored")

# ── 3) Rebuild the template (real emojis, rich sections) ──
TPL = "templates/staff/prediction_result.html"
shutil.copy2(TPL, f"{TPL}.bak_rich_{TS}")

TEMPLATE = '''{% extends "base.html" %}
{% block title %}Prediction Result — ChurnSense{% endblock %}
{% block content %}
<style>
  .pr-wrap{max-width:1040px;margin:0 auto;padding:8px 4px 56px}
  .pr-hero{background:linear-gradient(135deg,#1e293b,#0f172a);border:1px solid #334155;border-radius:18px;padding:24px 28px;margin-bottom:20px}
  .pr-hero h1{margin:0 0 4px;font-size:1.5rem;color:#f1f5f9}
  .pr-hero .sub{color:#94a3b8;font-size:.9rem}
  .pr-emp{display:flex;align-items:center;gap:14px;margin-top:14px}
  .pr-emp .av{width:52px;height:52px;border-radius:50%;background:#3b82f6;display:flex;align-items:center;justify-content:center;font-size:1.3rem;font-weight:700;color:#fff}
  .pr-rec-banner{display:flex;align-items:center;gap:14px;border-radius:14px;padding:16px 22px;margin-bottom:20px;font-size:1.05rem;font-weight:600}
  .pr-rec-banner.intervene{background:#7f1d1d33;border:1px solid #ef444455;color:#fca5a5}
  .pr-rec-banner.monitor{background:#78350f33;border:1px solid #f59e0b55;color:#fbbf24}
  .pr-rec-banner.retain{background:#064e3b33;border:1px solid #10b98155;color:#6ee7b7}
  .pr-grid{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-bottom:20px}
  @media(max-width:760px){.pr-grid{grid-template-columns:1fr}}
  .pr-card{background:#0f172a;border:1px solid #1e293b;border-radius:16px;padding:22px;margin-bottom:20px}
  .pr-card h3{margin:0 0 16px;font-size:1.05rem;color:#e2e8f0;display:flex;align-items:center;gap:8px}
  .pr-risk{text-align:center;padding:28px 22px;margin:0}
  .pr-risk .pct{font-size:3.4rem;font-weight:800;line-height:1}
  .pr-risk .lvl{margin-top:8px;font-size:1.05rem;font-weight:700;letter-spacing:.04em;text-transform:uppercase}
  .pr-row{display:flex;align-items:center;justify-content:space-between;padding:9px 0;border-bottom:1px solid #1e293b}
  .pr-row:last-child{border-bottom:none}
  .pr-row .nm{color:#cbd5e1;font-size:.9rem}
  .pr-row .val{color:#e2e8f0;font-weight:600;font-size:.9rem}
  .pr-pill{font-size:.78rem;padding:3px 10px;border-radius:20px;font-weight:600}
  .pr-pill.s{background:#1e3a8a33;color:#93c5fd}
  .pr-pill.m{background:#78350f33;color:#fbbf24}
  .pr-dim{display:flex;align-items:center;justify-content:space-between;padding:9px 0;border-bottom:1px solid #1e293b}
  .pr-dim:last-child{border-bottom:none}
  .pr-dim .vals{display:flex;gap:12px;align-items:center}
  .pr-off{display:flex;align-items:center;justify-content:space-between;padding:11px 14px;background:#1e293b55;border:1px solid #334155;border-radius:10px;margin-bottom:9px}
  .pr-off .ot{color:#e2e8f0;font-weight:600;font-size:.93rem}
  .pr-off .st{font-size:.75rem;padding:3px 10px;border-radius:20px;background:#334155;color:#cbd5e1;text-transform:capitalize}
  .pr-off .st.pending{background:#78350f44;color:#fbbf24}
  .pr-rec{margin-top:14px;padding:12px 14px;background:#064e3b33;border:1px solid #065f4644;border-radius:10px;color:#6ee7b7;font-size:.9rem}
  .pr-back{display:inline-block;margin-bottom:14px;color:#60a5fa;text-decoration:none;font-size:.9rem}
  .pr-empty{color:#64748b;font-size:.88rem;text-align:center;padding:14px}
  .pr-meta{display:flex;flex-wrap:wrap;gap:18px;color:#94a3b8;font-size:.82rem;margin-top:6px}
  .pr-meta b{color:#cbd5e1;font-weight:600}
</style>
<div class="pr-wrap">
  <a href="{{ url_for('dashboard') }}" class="pr-back">&larr; Back to dashboard</a>

  <div class="pr-hero">
    <h1>🧠 Prediction Result</h1>
    <div class="sub">ML retention analysis &middot; assessment #{{ assessment.id }}</div>
    <div class="pr-emp">
      <div class="av">{{ (assessment.full_name or 'E')[0]|upper }}</div>
      <div>
        <div style="color:#f1f5f9;font-weight:700">{{ assessment.full_name }}</div>
        <div style="color:#94a3b8;font-size:.85rem">{{ assessment.department }}{% if assessment.employee_code %} &middot; {{ assessment.employee_code }}{% endif %}</div>
      </div>
    </div>
    <div class="pr-meta">
      {% if pred.created_at %}<span>Predicted: <b>{{ pred.created_at }}</b></span>{% endif %}
      {% if pred.prediction_method %}<span>Method: <b>{{ pred.prediction_method|replace('_',' ')|title }}</b></span>{% endif %}
      {% if features.age %}<span>Age: <b>{{ features.age }}</b></span>{% endif %}
      {% if features.years_at_company %}<span>Tenure: <b>{{ features.years_at_company }}y</b></span>{% endif %}
    </div>
  </div>

  {# Recommendation banner #}
  {% set adv = (advice or '')|lower %}
  {% if adv %}
  <div class="pr-rec-banner {{ adv }}">
    {% if adv == 'intervene' %}🚨 Recommended action: <strong>Intervene</strong> — high churn risk, immediate retention effort advised.
    {% elif adv == 'monitor' %}👀 Recommended action: <strong>Monitor</strong> — moderate risk, keep a close watch.
    {% else %}✅ Recommended action: <strong>Retain (standard)</strong> — low risk.
    {% endif %}
  </div>
  {% endif %}

  <div class="pr-grid">
    <div class="pr-card pr-risk">
      <h3 style="justify-content:center">🎯 Churn Risk</h3>
      {% set col = '#ef4444' if churn_pct > 60 else ('#f59e0b' if churn_pct > 30 else '#22c55e') %}
      <div class="pct" style="color:{{ col }}">{{ churn_pct }}%</div>
      <div class="lvl" style="color:{{ col }}">{{ risk_level }}</div>
    </div>

    <div class="pr-card">
      <h3>🧮 ML Features Used</h3>
      {% if features %}
        {% if features.monthly_salary is defined %}<div class="pr-row"><span class="nm">Monthly salary</span><span class="val">{{ features.monthly_salary }}</span></div>{% endif %}
        {% if features.job_satisfaction is defined %}<div class="pr-row"><span class="nm">Job satisfaction</span><span class="val">{{ features.job_satisfaction }}/5</span></div>{% endif %}
        {% if features.work_life_balance is defined %}<div class="pr-row"><span class="nm">Work-life balance</span><span class="val">{{ features.work_life_balance }}/5</span></div>{% endif %}
        {% if features.performance_rating is defined %}<div class="pr-row"><span class="nm">Performance rating</span><span class="val">{{ features.performance_rating }}/5</span></div>{% endif %}
        {% if features.overtime_hours_monthly is defined %}<div class="pr-row"><span class="nm">Overtime (hrs/mo)</span><span class="val">{{ features.overtime_hours_monthly }}</span></div>{% endif %}
        {% if features.years_since_last_promotion is defined %}<div class="pr-row"><span class="nm">Years since promotion</span><span class="val">{{ features.years_since_last_promotion }}</span></div>{% endif %}
        {% if features.distance_from_home_km is defined %}<div class="pr-row"><span class="nm">Distance from home</span><span class="val">{{ features.distance_from_home_km }} km</span></div>{% endif %}
        {% if features.training_hours_last_year is defined %}<div class="pr-row"><span class="nm">Training hours/yr</span><span class="val">{{ features.training_hours_last_year }}</span></div>{% endif %}
      {% else %}
        <div class="pr-empty">No feature breakdown available.</div>
      {% endif %}
    </div>
  </div>

  {# Staff vs HoD #}
  <div class="pr-card">
    <h3>📋 Self-Assessment vs HoD Review</h3>
    {% for d in dims %}
    <div class="pr-dim">
      <span class="nm">{{ d.icon }} {{ d.label }}</span>
      <span class="vals">
        <span class="pr-pill s">Staff: {{ d.staff if d.staff is not none else '—' }}</span>
        <span class="pr-pill m">HoD: {{ d.mgr if d.mgr is not none else '—' }}</span>
      </span>
    </div>
    {% endfor %}
    {% if manager_recommendation %}
    <div class="pr-rec">📝 HoD recommendation: <strong>{{ manager_recommendation|replace('_',' ')|title }}</strong></div>
    {% endif %}
  </div>

  {# HR Observations #}
  <div class="pr-card">
    <h3>👔 HR Observations (HoD 360)</h3>
    {% if mgr360 %}
      {% if mgr360.quality_of_work is defined and mgr360.quality_of_work is not none %}<div class="pr-row"><span class="nm">Quality of work</span><span class="val">{{ mgr360.quality_of_work }}/5</span></div>{% endif %}
      {% if mgr360.goal_achievement_pct is defined and mgr360.goal_achievement_pct is not none %}<div class="pr-row"><span class="nm">Goal achievement</span><span class="val">{{ mgr360.goal_achievement_pct }}%</span></div>{% endif %}
      {% if mgr360.reliability_score is defined and mgr360.reliability_score is not none %}<div class="pr-row"><span class="nm">Reliability</span><span class="val">{{ mgr360.reliability_score }}/5</span></div>{% endif %}
      {% if mgr360.initiative_shown is defined and mgr360.initiative_shown is not none %}<div class="pr-row"><span class="nm">Initiative</span><span class="val">{{ mgr360.initiative_shown }}/5</span></div>{% endif %}
      {% if mgr360.absences_last_30d is defined and mgr360.absences_last_30d is not none %}<div class="pr-row"><span class="nm">Absences (30d)</span><span class="val">{{ mgr360.absences_last_30d }}</span></div>{% endif %}
      {% if mgr360.late_arrivals_last_30d is defined and mgr360.late_arrivals_last_30d is not none %}<div class="pr-row"><span class="nm">Late arrivals (30d)</span><span class="val">{{ mgr360.late_arrivals_last_30d }}</span></div>{% endif %}
      {% if mgr360.visible_disengagement is defined and mgr360.visible_disengagement is not none %}<div class="pr-row"><span class="nm">Visible disengagement</span><span class="val">{{ 'Yes' if mgr360.visible_disengagement else 'No' }}</span></div>{% endif %}
      {% if mgr360.conflict_incidents is defined and mgr360.conflict_incidents is not none %}<div class="pr-row"><span class="nm">Conflict incidents</span><span class="val">{{ mgr360.conflict_incidents }}</span></div>{% endif %}
      {% if mgr360.salary_vs_market %}<div class="pr-row"><span class="nm">Salary vs market</span><span class="val">{{ mgr360.salary_vs_market|replace('_',' ')|title }}</span></div>{% endif %}
      {% if mgr360.skills_gap_identified is defined and mgr360.skills_gap_identified is not none %}<div class="pr-row"><span class="nm">Skills gap identified</span><span class="val">{{ 'Yes' if mgr360.skills_gap_identified else 'No' }}</span></div>{% endif %}
    {% else %}
      <div class="pr-empty">No HR observations recorded.</div>
    {% endif %}
  </div>

  {# Routed officers #}
  <div class="pr-card">
    <h3>📤 Routed to HR Officers</h3>
    {% if officers %}
      {% for o in officers %}
      <div class="pr-off">
        <span class="ot">{{ o.officer_type|replace('_',' ')|title }}{% if o.is_mandatory %} <span style="opacity:.6;font-size:.8em">(mandatory)</span>{% endif %}</span>
        <span class="st {{ o.status }}">{{ o.status|replace('_',' ') }}</span>
      </div>
      {% endfor %}
    {% else %}
      <div class="pr-empty">No officers routed yet.</div>
    {% endif %}
  </div>
</div>
{% endblock %}
'''
with open(TPL, 'w', encoding='utf-8') as f:
    f.write(TEMPLATE)
print(f"  ✅ rebuilt {TPL} (rich sections, real emojis)")

_for = TEMPLATE.count('{% for'); _endfor = TEMPLATE.count('{% endfor')
_if = TEMPLATE.count('{% if'); _endif = TEMPLATE.count('{% endif')
print(f"  {'✅' if _for==_endfor else '⚠️ '} for/endfor ({_for}/{_endfor})")
print(f"  {'✅' if _if==_endif else '⚠️ '} if/endif ({_if}/{_endif})")
_no_esc = '\\u' not in TEMPLATE
print(f"  {'✅' if _no_esc else '⚠️ '} no backslash-u escapes (real emojis)")

print("""
  ✅ DONE. Hard-refresh /dept-review/16 (Cmd+Shift+R).
  Now shows: recommendation banner, ML features used, staff-vs-HoD,
  HR observations, and routed officers — all with real emojis.
  (Template change; restart Flask if it caches.)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
