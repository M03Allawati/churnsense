#!/usr/bin/env python3
"""
ChurnSense V4.5 — Case Decision Summary template (option B, part B)
Creates templates/hr_head_case_summary.html — a full case resolution report:
  • Final Calibrated Verdict (fused score + process confidence + model acc)
  • AI Consensus
  • Root Causes of churn (explainable)
  • ML features + Staff-vs-HoD dims
  • Officer reviews (ER + BP)
  • HR Head final decision (plan, budget, timeline, stakeholders)
  • Workflow timeline (audit trail)
  • AI recommendations
Run AFTER ultra_calib_route.py.
"""
import datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60); print(f"  case summary template - {TS}"); print("━"*60)

TPL = '''{% extends "base.html" %}
{% block title %}Case Decision Summary — ChurnSense{% endblock %}
{% block content %}
<style>
  .cs-wrap{max-width:1080px;margin:0 auto;padding:8px 4px 48px;color:#e2e8f0}
  .cs-hero{background:linear-gradient(135deg,#1e1b4b,#0f172a);border:1px solid #4f46e555;border-radius:16px;padding:20px 26px;margin-bottom:16px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:14px}
  .cs-hero .l{display:flex;align-items:center;gap:14px}
  .cs-hero .av{width:50px;height:50px;border-radius:50%;background:linear-gradient(135deg,#6366f1,#4f46e5);display:flex;align-items:center;justify-content:center;font-size:1.3rem;font-weight:700;color:#fff}
  .cs-hero h1{margin:0;font-size:1.3rem}
  .cs-hero .sub{color:#a5b4fc;font-size:.85rem;margin-top:2px}
  .cs-badge{padding:6px 14px;border-radius:20px;font-size:.8rem;font-weight:700;background:#312e81;color:#c7d2fe;border:1px solid #4f46e5}
  /* calibration hero metrics */
  .cs-metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:16px}
  @media(max-width:760px){.cs-metrics{grid-template-columns:repeat(2,1fr)}}
  .cs-metric{background:#0f172a;border:1px solid #1e293b;border-radius:13px;padding:16px;text-align:center}
  .cs-metric .v{font-size:1.9rem;font-weight:800;line-height:1}
  .cs-metric .k{font-size:.74rem;color:#94a3b8;text-transform:uppercase;letter-spacing:.05em;margin-top:6px}
  .cs-metric .h{font-size:.7rem;color:#64748b;margin-top:3px}
  .cs-card{background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:18px 20px;margin-bottom:14px}
  .cs-card h3{margin:0 0 13px;font-size:1rem;color:#e2e8f0;display:flex;align-items:center;gap:8px}
  .cs-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;align-items:start}
  @media(max-width:820px){.cs-grid{grid-template-columns:1fr}}
  .cs-row{display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid #1e293b;font-size:.85rem}
  .cs-row:last-child{border-bottom:none}
  .cs-row .nm{color:#94a3b8}.cs-row .val{color:#e2e8f0;font-weight:600}
  .cs-pill{font-size:.74rem;padding:2px 9px;border-radius:20px;font-weight:600}
  .cs-pill.s{background:#1e3a8a33;color:#93c5fd}.cs-pill.m{background:#78350f33;color:#fbbf24}
  .cs-cause{display:flex;gap:11px;align-items:flex-start;padding:9px 0;border-bottom:1px solid #1e293b}
  .cs-cause:last-child{border-bottom:none}
  .cs-cause .dot{width:8px;height:8px;border-radius:50%;background:#ef4444;margin-top:6px;flex-shrink:0}
  .cs-cause .t{color:#fca5a5;font-weight:600;font-size:.88rem}
  .cs-cause .d{color:#94a3b8;font-size:.8rem;margin-top:1px}
  .cs-officer{background:#1e293b55;border:1px solid #334155;border-radius:11px;padding:13px 16px;margin-bottom:11px}
  .cs-officer .top{display:flex;justify-content:space-between;align-items:center;margin-bottom:7px}
  .cs-officer .nm{font-weight:700;font-size:.92rem}
  .cs-officer .ty{font-size:.74rem;color:#a5b4fc}
  .cs-officer .badges{display:flex;gap:6px}
  .cs-officer .b{font-size:.72rem;padding:2px 8px;border-radius:12px;background:#312e81;color:#c7d2fe}
  .cs-officer .txt{font-size:.82rem;color:#cbd5e1;line-height:1.55;margin-top:5px}
  .cs-decision{background:linear-gradient(135deg,#064e3b33,#0f172a);border:1px solid #10b98155;border-radius:14px;padding:18px 20px;margin-bottom:14px}
  .cs-decision h3{color:#6ee7b7}
  .cs-dtype{display:inline-block;font-size:.95rem;font-weight:700;color:#6ee7b7;padding:6px 14px;background:#064e3b;border:1px solid #10b981;border-radius:20px;margin-bottom:10px}
  .cs-plan{white-space:pre-wrap;font-size:.85rem;color:#cbd5e1;line-height:1.6;background:#0f172a;border:1px solid #1e293b;border-radius:9px;padding:12px 14px;margin-top:8px}
  .cs-rec{display:flex;gap:10px;align-items:flex-start;padding:8px 0;border-bottom:1px solid #1e293b}
  .cs-rec:last-child{border-bottom:none}
  .cs-rec .i{color:#a5b4fc;flex-shrink:0}
  .cs-rec .t{font-size:.86rem;color:#cbd5e1;line-height:1.5}
  /* timeline */
  .cs-tl{position:relative;padding-left:22px}
  .cs-tl::before{content:"";position:absolute;left:6px;top:4px;bottom:4px;width:2px;background:#1e293b}
  .cs-tl-item{position:relative;padding:7px 0 7px 4px}
  .cs-tl-item::before{content:"";position:absolute;left:-19px;top:11px;width:9px;height:9px;border-radius:50%;background:#4f46e5;border:2px solid #0f172a}
  .cs-tl .act{color:#e2e8f0;font-weight:600;font-size:.85rem}
  .cs-tl .meta{color:#64748b;font-size:.74rem}
  .cs-bigscore{font-size:3rem;font-weight:800;line-height:1}
  .cs-actions{display:flex;gap:10px;margin-top:18px;flex-wrap:wrap}
  .cs-btn{padding:9px 18px;border-radius:9px;font-size:.88rem;font-weight:600;text-decoration:none;border:1px solid #334155;color:#e2e8f0;background:#1e293b}
  .cs-btn.primary{background:#4f46e5;border-color:#4f46e5;color:#fff}
  .cs-empty{color:#64748b;font-size:.85rem;text-align:center;padding:10px}
</style>
<div class="cs-wrap">
  <div class="cs-hero">
    <div class="l">
      <div class="av">{{ (staff.full_name or 'E')[0]|upper }}</div>
      <div>
        <h1>{{ staff.full_name }} — Case Resolution Report</h1>
        <div class="sub">{{ staff.department }}{% if staff.employee_code %} · {{ staff.employee_code }}{% endif %} · Assessment #{{ aid }}</div>
      </div>
    </div>
    <span class="cs-badge">✓ Decision Sent</span>
  </div>

  {# Final calibration metrics #}
  {% set fcol = '#ef4444' if calib.final_pct > 60 else ('#f59e0b' if calib.final_pct > 30 else '#22c55e') %}
  <div class="cs-metrics">
    <div class="cs-metric">
      <div class="v" style="color:{{ fcol }}">{{ calib.final_pct }}%</div>
      <div class="k">Final Calibrated Risk</div>
      <div class="h">ML + officers + HoD + decision</div>
    </div>
    <div class="cs-metric">
      <div class="v" style="color:#a5b4fc">{{ calib.process_conf }}%</div>
      <div class="k">Process Confidence</div>
      <div class="h">whole-workflow reliability</div>
    </div>
    <div class="cs-metric">
      <div class="v" style="color:#6ee7b7">{{ calib.model_acc }}%</div>
      <div class="k">Model Accuracy</div>
      <div class="h">RF + Neural Net ensemble</div>
    </div>
    <div class="cs-metric">
      <div class="v" style="color:#fbbf24">{{ calib.consensus_lbl }}</div>
      <div class="k">Officer Consensus</div>
      <div class="h">{{ calib.agreement_pct }}% agreement</div>
    </div>
  </div>

  {# Calibration explanation #}
  <div class="cs-card">
    <h3>🤖 Final Calibration Analysis</h3>
    <div class="cs-grid" style="margin-bottom:0">
      <div>
        <div class="cs-row"><span class="nm">Base ML churn probability</span><span class="val">{{ calib.ml_churn_pct }}%</span></div>
        <div class="cs-row"><span class="nm">Avg officer urgency</span><span class="val">{{ calib.avg_urgency }}/5</span></div>
        <div class="cs-row"><span class="nm">Avg officer confidence</span><span class="val">{{ calib.avg_confidence }}%</span></div>
      </div>
      <div>
        <div class="cs-row"><span class="nm">Staff–HoD perception gap</span><span class="val">{{ calib.dim_gap_pts }} pts</span></div>
        <div class="cs-row"><span class="nm">Risk level</span><span class="val">{{ calib.risk_level|title }}</span></div>
        <div class="cs-row"><span class="nm">Reviews fused</span><span class="val">{{ calib.reviews|length }} officers</span></div>
      </div>
    </div>
    <div style="font-size:.78rem;color:#64748b;margin-top:10px;line-height:1.5">The calibrated risk is a weighted fusion: 40% ML model · 25% officer urgency · 20% staff-manager gap · 15% HR Head decision weight. Process confidence blends model accuracy, officer agreement, and reviewer confidence.</div>
  </div>

  {# Root causes #}
  <div class="cs-card">
    <h3>🎯 Root Causes of Churn Risk</h3>
    {% for c in calib.root_causes %}
    <div class="cs-cause">
      <span class="dot"></span>
      <div><div class="t">{{ c[0] }}</div><div class="d">{{ c[1] }}</div></div>
    </div>
    {% endfor %}
  </div>

  {# ML features + Staff vs HoD #}
  <div class="cs-grid">
    <div class="cs-card">
      <h3>🧮 ML Features</h3>
      {% set f = calib.features %}
      {% if f.monthly_salary is defined %}<div class="cs-row"><span class="nm">Monthly salary</span><span class="val">{{ f.monthly_salary }}</span></div>{% endif %}
      {% if f.job_satisfaction is defined %}<div class="cs-row"><span class="nm">Job satisfaction</span><span class="val">{{ f.job_satisfaction }}/5</span></div>{% endif %}
      {% if f.work_life_balance is defined %}<div class="cs-row"><span class="nm">Work-life balance</span><span class="val">{{ f.work_life_balance }}/5</span></div>{% endif %}
      {% if f.performance_rating is defined %}<div class="cs-row"><span class="nm">Performance</span><span class="val">{{ f.performance_rating }}/5</span></div>{% endif %}
      {% if f.years_since_last_promotion is defined %}<div class="cs-row"><span class="nm">Years since promotion</span><span class="val">{{ f.years_since_last_promotion }}</span></div>{% endif %}
      {% if f.training_hours_last_year is defined %}<div class="cs-row"><span class="nm">Training/yr</span><span class="val">{{ f.training_hours_last_year }}</span></div>{% endif %}
    </div>
    <div class="cs-card">
      <h3>📋 Self-Assessment vs HoD</h3>
      {% for d in calib.dims %}
      <div class="cs-row">
        <span class="nm">{{ d.key|title }}</span>
        <span style="display:flex;gap:7px">
          <span class="cs-pill s">S: {{ d.staff if d.staff is not none else '—' }}</span>
          <span class="cs-pill m">H: {{ d.mgr if d.mgr is not none else '—' }}</span>
        </span>
      </div>
      {% endfor %}
    </div>
  </div>

  {# Officer reviews #}
  <div class="cs-card">
    <h3>👥 Officer Reviews ({{ calib.reviews|length }})</h3>
    {% for r in calib.reviews %}
    <div class="cs-officer">
      <div class="top">
        <div><span class="nm">{{ r.officer_type|replace('_',' ')|title }}</span></div>
        <div class="badges"><span class="b">Urgency {{ r.urgency }}/5</span><span class="b">Conf {{ r.confidence }}%</span></div>
      </div>
    </div>
    {% endfor %}
    {% if not calib.reviews %}<div class="cs-empty">No officer reviews.</div>{% endif %}
  </div>

  {# HR Head decision #}
  <div class="cs-decision">
    <h3>⚖️ HR Head Final Decision</h3>
    {% set dec = calib.decision %}
    <span class="cs-dtype">{{ (dec.decision or 'pending')|replace('_',' ')|title }}</span>
    <div class="cs-grid" style="margin-bottom:0">
      <div>
        {% if dec.total_budget %}<div class="cs-row"><span class="nm">Approved budget</span><span class="val">{{ "%.0f"|format(dec.total_budget) }} OMR</span></div>{% endif %}
        {% if dec.timeline_days %}<div class="cs-row"><span class="nm">Timeline</span><span class="val">{{ dec.timeline_days }} days</span></div>{% endif %}
      </div>
      <div>
        <div class="cs-row"><span class="nm">Dept Head notified</span><span class="val">{{ 'Yes' if dec.involve_hod else 'No' }}</span></div>
        <div class="cs-row"><span class="nm">Inst. Manager notified</span><span class="val">{{ 'Yes' if dec.involve_manager else 'No' }}</span></div>
      </div>
    </div>
    {% if dec.action_plan %}<div class="cs-plan">{{ dec.action_plan }}</div>{% endif %}
  </div>

  {# AI recommendations #}
  {% if calib.recommendations %}
  <div class="cs-card">
    <h3>💡 AI Recommendations</h3>
    {% for r in calib.recommendations %}
    <div class="cs-rec"><span class="i">→</span><span class="t">{{ r }}</span></div>
    {% endfor %}
  </div>
  {% endif %}

  {# Workflow timeline #}
  {% if timeline %}
  <div class="cs-card">
    <h3>🔀 Workflow Timeline</h3>
    <div class="cs-tl">
      {% for t in timeline %}
      <div class="cs-tl-item">
        <div class="act">{{ t.action|replace('_',' ')|title }}{% if t.to_status %} → {{ t.to_status|replace('_',' ')|title }}{% endif %}</div>
        <div class="meta">{{ (t.actor_role or '')|replace('_',' ')|title }}{% if t.created_at %} · {{ t.created_at.strftime('%d %b %Y %H:%M') if t.created_at.strftime is defined else t.created_at }}{% endif %}</div>
      </div>
      {% endfor %}
    </div>
  </div>
  {% endif %}

  <div class="cs-actions">
    <a href="{{ url_for('hr_head_dashboard') }}" class="cs-btn primary">← Back to Dashboard</a>
  </div>
</div>
{% endblock %}
'''
with open("templates/hr_head_case_summary.html", "w", encoding="utf-8") as f:
    f.write(TPL)
print("  ✅ created templates/hr_head_case_summary.html")
_for=TPL.count('{% for'); _endfor=TPL.count('{% endfor')
_if=TPL.count('{% if'); _endif=TPL.count('{% endif')
print(f"  {'✅' if _for==_endfor else '⚠️ '} for/endfor ({_for}/{_endfor})")
print(f"  {'✅' if _if==_endif else '⚠️ '} if/endif ({_if}/{_endif})")
print("""
  ✅ DONE. Restart Flask:
     lsof -ti:5002 | xargs kill -9 ; sleep 2 ; python3 app.py
  Test: as HR Head, open the case summary directly:
     /hr-head/case-summary/16
  (or re-run a decision and it will redirect there automatically).
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
