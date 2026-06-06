#!/usr/bin/env python3
"""
ChurnSense V4.5 — compact result page layout (less scrolling)
Same rich content, reorganized into a tighter 2-column grid so the page
fits with far less vertical scroll:
  • Hero (full width, condensed)
  • Recommendation banner (full width, slim)
  • Row: Churn Risk  |  ML Features
  • Row: Self-vs-HoD  |  HR Observations   (side by side, was stacked)
  • Routed officers (full width, compact 2-col chips)
Template-only change. .bak kept.
"""
import shutil, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  compact result layout - {TS}")
print("━"*60)

TPL = "templates/staff/prediction_result.html"
shutil.copy2(TPL, f"{TPL}.bak_compact_{TS}")

TEMPLATE = '''{% extends "base.html" %}
{% block title %}Prediction Result — ChurnSense{% endblock %}
{% block content %}
<style>
  .pr-wrap{max-width:1080px;margin:0 auto;padding:6px 4px 32px}
  .pr-hero{background:linear-gradient(135deg,#1e293b,#0f172a);border:1px solid #334155;border-radius:14px;padding:16px 22px;margin-bottom:12px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px}
  .pr-hero .l{display:flex;align-items:center;gap:13px}
  .pr-hero .av{width:46px;height:46px;border-radius:50%;background:#3b82f6;display:flex;align-items:center;justify-content:center;font-size:1.2rem;font-weight:700;color:#fff;flex-shrink:0}
  .pr-hero h1{margin:0;font-size:1.15rem;color:#f1f5f9}
  .pr-hero .nm{color:#f1f5f9;font-weight:700;font-size:1rem}
  .pr-hero .sub{color:#94a3b8;font-size:.8rem}
  .pr-meta{display:flex;flex-wrap:wrap;gap:14px;color:#94a3b8;font-size:.76rem;text-align:right}
  .pr-meta b{color:#cbd5e1;font-weight:600}
  .pr-rec-banner{border-radius:11px;padding:11px 18px;margin-bottom:12px;font-size:.92rem;font-weight:600}
  .pr-rec-banner.intervene{background:#7f1d1d33;border:1px solid #ef444455;color:#fca5a5}
  .pr-rec-banner.monitor{background:#78350f33;border:1px solid #f59e0b55;color:#fbbf24}
  .pr-rec-banner.retain{background:#064e3b33;border:1px solid #10b98155;color:#6ee7b7}
  .pr-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:12px;align-items:start}
  @media(max-width:820px){.pr-grid{grid-template-columns:1fr}}
  .pr-card{background:#0f172a;border:1px solid #1e293b;border-radius:13px;padding:16px 18px}
  .pr-card h3{margin:0 0 11px;font-size:.95rem;color:#e2e8f0;display:flex;align-items:center;gap:7px}
  .pr-risk{display:flex;flex-direction:column;align-items:center;justify-content:center}
  .pr-risk .pct{font-size:3rem;font-weight:800;line-height:1;margin-top:4px}
  .pr-risk .lvl{margin-top:5px;font-size:.95rem;font-weight:700;letter-spacing:.04em;text-transform:uppercase}
  .pr-row{display:flex;align-items:center;justify-content:space-between;padding:6px 0;border-bottom:1px solid #1e293b;font-size:.85rem}
  .pr-row:last-child{border-bottom:none}
  .pr-row .nm{color:#cbd5e1}
  .pr-row .val{color:#e2e8f0;font-weight:600}
  .pr-pill{font-size:.74rem;padding:2px 9px;border-radius:20px;font-weight:600}
  .pr-pill.s{background:#1e3a8a33;color:#93c5fd}
  .pr-pill.m{background:#78350f33;color:#fbbf24}
  .pr-dim{display:flex;align-items:center;justify-content:space-between;padding:6px 0;border-bottom:1px solid #1e293b}
  .pr-dim:last-child{border-bottom:none}
  .pr-dim .nm{color:#cbd5e1;font-size:.85rem}
  .pr-dim .vals{display:flex;gap:8px;align-items:center}
  .pr-rec{margin-top:11px;padding:9px 12px;background:#064e3b33;border:1px solid #065f4644;border-radius:9px;color:#6ee7b7;font-size:.84rem}
  .pr-offgrid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
  @media(max-width:820px){.pr-offgrid{grid-template-columns:1fr}}
  .pr-off{display:flex;align-items:center;justify-content:space-between;padding:10px 13px;background:#1e293b55;border:1px solid #334155;border-radius:9px}
  .pr-off .ot{color:#e2e8f0;font-weight:600;font-size:.88rem}
  .pr-off .st{font-size:.72rem;padding:2px 9px;border-radius:20px;background:#334155;color:#cbd5e1;text-transform:capitalize}
  .pr-off .st.pending{background:#78350f44;color:#fbbf24}
  .pr-back{display:inline-block;margin-bottom:10px;color:#60a5fa;text-decoration:none;font-size:.85rem}
  .pr-empty{color:#64748b;font-size:.85rem;text-align:center;padding:10px}
</style>
<div class="pr-wrap">
  <a href="{{ url_for('dashboard') }}" class="pr-back">&larr; Back to dashboard</a>

  <div class="pr-hero">
    <div class="l">
      <div class="av">{{ (assessment.full_name or 'E')[0]|upper }}</div>
      <div>
        <div class="nm">{{ assessment.full_name }}</div>
        <div class="sub">🧠 Prediction Result &middot; {{ assessment.department }}{% if assessment.employee_code %} &middot; {{ assessment.employee_code }}{% endif %}</div>
      </div>
    </div>
    <div class="pr-meta">
      {% if pred.created_at %}<span>Predicted<br><b>{{ pred.created_at }}</b></span>{% endif %}
      {% if pred.prediction_method %}<span>Method<br><b>{{ pred.prediction_method|replace('_',' ')|title }}</b></span>{% endif %}
      {% if features.age %}<span>Age<br><b>{{ features.age }}</b></span>{% endif %}
      {% if features.years_at_company %}<span>Tenure<br><b>{{ features.years_at_company }}y</b></span>{% endif %}
    </div>
  </div>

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
        {% if features.performance_rating is defined %}<div class="pr-row"><span class="nm">Performance</span><span class="val">{{ features.performance_rating }}/5</span></div>{% endif %}
        {% if features.overtime_hours_monthly is defined %}<div class="pr-row"><span class="nm">Overtime (hrs/mo)</span><span class="val">{{ features.overtime_hours_monthly }}</span></div>{% endif %}
        {% if features.years_since_last_promotion is defined %}<div class="pr-row"><span class="nm">Years since promotion</span><span class="val">{{ features.years_since_last_promotion }}</span></div>{% endif %}
        {% if features.distance_from_home_km is defined %}<div class="pr-row"><span class="nm">Distance</span><span class="val">{{ features.distance_from_home_km }} km</span></div>{% endif %}
        {% if features.training_hours_last_year is defined %}<div class="pr-row"><span class="nm">Training/yr</span><span class="val">{{ features.training_hours_last_year }}</span></div>{% endif %}
      {% else %}<div class="pr-empty">No feature breakdown.</div>{% endif %}
    </div>
  </div>

  <div class="pr-grid">
    <div class="pr-card">
      <h3>📋 Self-Assessment vs HoD</h3>
      {% for d in dims %}
      <div class="pr-dim">
        <span class="nm">{{ d.icon }} {{ d.label }}</span>
        <span class="vals">
          <span class="pr-pill s">S: {{ d.staff if d.staff is not none else '—' }}</span>
          <span class="pr-pill m">H: {{ d.mgr if d.mgr is not none else '—' }}</span>
        </span>
      </div>
      {% endfor %}
      {% if manager_recommendation %}
      <div class="pr-rec">📝 HoD rec: <strong>{{ manager_recommendation|replace('_',' ')|title }}</strong></div>
      {% endif %}
    </div>

    <div class="pr-card">
      <h3>👔 HR Observations</h3>
      {% if mgr360 %}
        {% if mgr360.quality_of_work is defined and mgr360.quality_of_work is not none %}<div class="pr-row"><span class="nm">Quality of work</span><span class="val">{{ mgr360.quality_of_work }}/5</span></div>{% endif %}
        {% if mgr360.goal_achievement_pct is defined and mgr360.goal_achievement_pct is not none %}<div class="pr-row"><span class="nm">Goal achievement</span><span class="val">{{ mgr360.goal_achievement_pct }}%</span></div>{% endif %}
        {% if mgr360.reliability_score is defined and mgr360.reliability_score is not none %}<div class="pr-row"><span class="nm">Reliability</span><span class="val">{{ mgr360.reliability_score }}/5</span></div>{% endif %}
        {% if mgr360.initiative_shown is defined and mgr360.initiative_shown is not none %}<div class="pr-row"><span class="nm">Initiative</span><span class="val">{{ mgr360.initiative_shown }}/5</span></div>{% endif %}
        {% if mgr360.absences_last_30d is defined and mgr360.absences_last_30d is not none %}<div class="pr-row"><span class="nm">Absences (30d)</span><span class="val">{{ mgr360.absences_last_30d }}</span></div>{% endif %}
        {% if mgr360.late_arrivals_last_30d is defined and mgr360.late_arrivals_last_30d is not none %}<div class="pr-row"><span class="nm">Late arrivals (30d)</span><span class="val">{{ mgr360.late_arrivals_last_30d }}</span></div>{% endif %}
        {% if mgr360.visible_disengagement is defined and mgr360.visible_disengagement is not none %}<div class="pr-row"><span class="nm">Disengagement</span><span class="val">{{ 'Yes' if mgr360.visible_disengagement else 'No' }}</span></div>{% endif %}
        {% if mgr360.conflict_incidents is defined and mgr360.conflict_incidents is not none %}<div class="pr-row"><span class="nm">Conflicts</span><span class="val">{{ mgr360.conflict_incidents }}</span></div>{% endif %}
        {% if mgr360.salary_vs_market %}<div class="pr-row"><span class="nm">Salary vs market</span><span class="val">{{ mgr360.salary_vs_market|replace('_',' ')|title }}</span></div>{% endif %}
        {% if mgr360.skills_gap_identified is defined and mgr360.skills_gap_identified is not none %}<div class="pr-row"><span class="nm">Skills gap</span><span class="val">{{ 'Yes' if mgr360.skills_gap_identified else 'No' }}</span></div>{% endif %}
      {% else %}<div class="pr-empty">No HR observations.</div>{% endif %}
    </div>
  </div>

  <div class="pr-card">
    <h3>📤 Routed to HR Officers</h3>
    {% if officers %}
    <div class="pr-offgrid">
      {% for o in officers %}
      <div class="pr-off">
        <span class="ot">{{ o.officer_type|replace('_',' ')|title }}{% if o.is_mandatory %} <span style="opacity:.6;font-size:.8em">(mandatory)</span>{% endif %}</span>
        <span class="st {{ o.status }}">{{ o.status|replace('_',' ') }}</span>
      </div>
      {% endfor %}
    </div>
    {% else %}<div class="pr-empty">No officers routed yet.</div>{% endif %}
  </div>
</div>
{% endblock %}
'''
with open(TPL, 'w', encoding='utf-8') as f:
    f.write(TEMPLATE)
print(f"  ✅ rewrote {TPL} (compact 2-col layout)")

_for = TEMPLATE.count('{% for'); _endfor = TEMPLATE.count('{% endfor')
_if = TEMPLATE.count('{% if'); _endif = TEMPLATE.count('{% endif')
print(f"  {'✅' if _for==_endfor else '⚠️ '} for/endfor ({_for}/{_endfor})")
print(f"  {'✅' if _if==_endif else '⚠️ '} if/endif ({_if}/{_endif})")
print("""
  ✅ DONE. Hard-refresh /dept-review/16 (Cmd+Shift+R).
  Layout is now compact: Self-vs-HoD and HR Observations sit side-by-side,
  officers in a 2-col grid — much less scrolling.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
