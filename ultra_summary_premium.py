#!/usr/bin/env python3
"""
ChurnSense V4.5 — Case Summary PREMIUM redesign (no gaps, clean)
Root fix for the gaps: paired cards now STRETCH to equal height
(align-items:stretch + height:100% on cards), so a shorter card no longer
leaves a void beside a taller one. Plus a cleaner visual system:
  • soft section headers with accent bar
  • equal-height paired cards
  • verdict band up top (hero + 4 metrics fused into one elegant strip)
  • officer reviews show full text (not just badges) in balanced columns
  • decision card full width with inline plan
  • recommendations + timeline balanced at the end
No data removed. Template-only rewrite. .bak kept.
"""
import datetime, shutil, os

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60); print(f"  case summary PREMIUM - {TS}"); print("━"*60)

TPL = "templates/hr_head_case_summary.html"
if os.path.exists(TPL):
    shutil.copy2(TPL, f"{TPL}.bak_premium_{TS}")

NEW = '''{% extends "base.html" %}
{% block title %}Case Decision Summary — ChurnSense{% endblock %}
{% block content %}
<style>
  .cs-wrap{max-width:1200px;margin:0 auto;padding:10px 6px 40px;color:#e2e8f0}
  /* hero band: identity + verdict metrics together */
  .cs-band{background:linear-gradient(135deg,#1e1b4b,#0f172a 60%);border:1px solid #4f46e555;border-radius:16px;padding:18px 22px;margin-bottom:14px}
  .cs-band .top{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-bottom:16px}
  .cs-band .who{display:flex;align-items:center;gap:13px}
  .cs-band .av{width:46px;height:46px;border-radius:50%;background:linear-gradient(135deg,#818cf8,#4f46e5);display:flex;align-items:center;justify-content:center;font-size:1.25rem;font-weight:700;color:#fff;flex-shrink:0}
  .cs-band h1{margin:0;font-size:1.18rem;letter-spacing:-.01em}
  .cs-band .sub{color:#a5b4fc;font-size:.8rem;margin-top:2px}
  .cs-badge{padding:5px 13px;border-radius:20px;font-size:.75rem;font-weight:700;background:#312e81;color:#c7d2fe;border:1px solid #6366f1}
  .cs-mrow{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:#4f46e522;border-radius:12px;overflow:hidden}
  @media(max-width:760px){.cs-mrow{grid-template-columns:repeat(2,1fr)}}
  .cs-m{background:#0b1120;padding:14px 12px;text-align:center}
  .cs-m .v{font-size:1.75rem;font-weight:800;line-height:1;letter-spacing:-.02em}
  .cs-m .k{font-size:.68rem;color:#94a3b8;text-transform:uppercase;letter-spacing:.05em;margin-top:6px}
  .cs-m .h{font-size:.64rem;color:#64748b;margin-top:2px}
  /* grid with equal-height cards */
  .cs-grid{display:grid;grid-template-columns:1fr 1fr;gap:13px;margin-bottom:13px;align-items:stretch}
  @media(max-width:900px){.cs-grid{grid-template-columns:1fr}}
  .cs-card{background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:16px 18px;height:100%;box-sizing:border-box;display:flex;flex-direction:column}
  .cs-card h3{margin:0 0 12px;font-size:.9rem;color:#f1f5f9;display:flex;align-items:center;gap:8px;padding-bottom:9px;border-bottom:1px solid #1e293b}
  .cs-card h3 .bar{width:3px;height:14px;background:#6366f1;border-radius:2px}
  .cs-body{flex:1}
  .cs-row{display:flex;justify-content:space-between;align-items:center;padding:5px 0;border-bottom:1px solid #16203a;font-size:.83rem}
  .cs-row:last-child{border-bottom:none}
  .cs-row .nm{color:#94a3b8}.cs-row .val{color:#e2e8f0;font-weight:600}
  .cs-pill{font-size:.71rem;padding:2px 8px;border-radius:20px;font-weight:600}
  .cs-pill.s{background:#1e3a8a40;color:#93c5fd}.cs-pill.m{background:#78350f40;color:#fbbf24}
  .cs-cause{display:flex;gap:9px;align-items:flex-start;padding:6px 0;border-bottom:1px solid #16203a}
  .cs-cause:last-child{border-bottom:none}
  .cs-cause .dot{width:7px;height:7px;border-radius:50%;background:#f87171;margin-top:5px;flex-shrink:0}
  .cs-cause .t{color:#fca5a5;font-weight:600;font-size:.83rem}
  .cs-cause .d{color:#94a3b8;font-size:.75rem;margin-top:1px}
  .cs-note{font-size:.71rem;color:#64748b;margin-top:auto;padding-top:9px;line-height:1.45;border-top:1px dashed #1e293b}
  .cs-offgrid{display:grid;grid-template-columns:1fr 1fr;gap:11px}
  @media(max-width:760px){.cs-offgrid{grid-template-columns:1fr}}
  .cs-officer{background:#0b1120;border:1px solid #283449;border-radius:11px;padding:13px 15px;display:flex;flex-direction:column}
  .cs-officer .top{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px}
  .cs-officer .nm{font-weight:700;font-size:.85rem;color:#c7d2fe}
  .cs-officer .badges{display:flex;gap:5px}
  .cs-officer .b{font-size:.67rem;padding:2px 7px;border-radius:12px;background:#312e81;color:#c7d2fe;white-space:nowrap}
  .cs-officer .lbl{font-size:.68rem;color:#64748b;text-transform:uppercase;letter-spacing:.04em;margin:6px 0 2px}
  .cs-officer .txt{font-size:.77rem;color:#cbd5e1;line-height:1.5}
  .cs-decision{background:linear-gradient(135deg,#064e3b30,#0f172a 70%);border:1px solid #10b98155;border-radius:14px;padding:16px 18px;margin-bottom:13px}
  .cs-decision h3{color:#6ee7b7;margin:0 0 12px;font-size:.9rem;display:flex;align-items:center;gap:8px;padding-bottom:9px;border-bottom:1px solid #10b98122}
  .cs-decision h3 .bar{width:3px;height:14px;background:#10b981;border-radius:2px}
  .cs-dtype{display:inline-block;font-size:.85rem;font-weight:700;color:#6ee7b7;padding:5px 14px;background:#064e3b;border:1px solid #10b981;border-radius:20px;margin-bottom:10px}
  .cs-dgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:4px}
  @media(max-width:760px){.cs-dgrid{grid-template-columns:repeat(2,1fr)}}
  .cs-dbox{background:#0b1120;border:1px solid #1e293b;border-radius:10px;padding:10px 12px}
  .cs-dbox .k{font-size:.68rem;color:#94a3b8;text-transform:uppercase}
  .cs-dbox .v{font-size:.95rem;color:#e2e8f0;font-weight:700;margin-top:3px}
  .cs-plan{white-space:pre-wrap;font-size:.8rem;color:#cbd5e1;line-height:1.55;background:#0b1120;border:1px solid #1e293b;border-radius:10px;padding:12px 14px;margin-top:11px}
  .cs-rec{display:flex;gap:9px;align-items:flex-start;padding:6px 0;border-bottom:1px solid #16203a}
  .cs-rec:last-child{border-bottom:none}
  .cs-rec .i{color:#818cf8;flex-shrink:0;font-size:.85rem;margin-top:1px}
  .cs-rec .t{font-size:.81rem;color:#cbd5e1;line-height:1.45}
  .cs-tl{position:relative;padding-left:19px}
  .cs-tl::before{content:"";position:absolute;left:5px;top:5px;bottom:5px;width:2px;background:#1e293b}
  .cs-tl-item{position:relative;padding:5px 0 5px 3px}
  .cs-tl-item::before{content:"";position:absolute;left:-17px;top:9px;width:8px;height:8px;border-radius:50%;background:#6366f1;border:2px solid #0f172a}
  .cs-tl .act{color:#e2e8f0;font-weight:600;font-size:.79rem}
  .cs-tl .meta{color:#64748b;font-size:.69rem}
  .cs-actions{display:flex;gap:10px;margin-top:4px;flex-wrap:wrap}
  .cs-btn{padding:9px 18px;border-radius:9px;font-size:.85rem;font-weight:600;text-decoration:none;border:1px solid #334155;color:#e2e8f0;background:#1e293b}
  .cs-btn.primary{background:#4f46e5;border-color:#4f46e5;color:#fff}
  .cs-empty{color:#64748b;font-size:.82rem;text-align:center;padding:8px}
</style>
<div class="cs-wrap">
  {# HERO BAND: identity + verdict metrics #}
  {% set fcol = '#ef4444' if calib.final_pct > 60 else ('#f59e0b' if calib.final_pct > 30 else '#22c55e') %}
  <div class="cs-band">
    <div class="top">
      <div class="who">
        <div class="av">{{ (staff.full_name or 'E')[0]|upper }}</div>
        <div>
          <h1>{{ staff.full_name }} — Case Resolution Report</h1>
          <div class="sub">{{ staff.department }}{% if staff.employee_code %} · {{ staff.employee_code }}{% endif %} · Assessment #{{ aid }}</div>
        </div>
      </div>
      <span class="cs-badge">✓ Decision Sent</span>
    </div>
    <div class="cs-mrow">
      <div class="cs-m"><div class="v" style="color:{{ fcol }}">{{ calib.final_pct }}%</div><div class="k">Final Calibrated Risk</div><div class="h">ML + officers + HoD + decision</div></div>
      <div class="cs-m"><div class="v" style="color:#a5b4fc">{{ calib.process_conf }}%</div><div class="k">Process Confidence</div><div class="h">workflow reliability</div></div>
      <div class="cs-m"><div class="v" style="color:#6ee7b7">{{ calib.model_acc }}%</div><div class="k">Model Accuracy</div><div class="h">RF + Neural Net</div></div>
      <div class="cs-m"><div class="v" style="color:#fbbf24">{{ calib.consensus_lbl }}</div><div class="k">Consensus</div><div class="h">{{ calib.agreement_pct }}% agreement</div></div>
    </div>
  </div>

  {# Calibration | Root Causes — equal height #}
  <div class="cs-grid">
    <div class="cs-card">
      <h3><span class="bar"></span>🤖 Calibration Analysis</h3>
      <div class="cs-body">
        <div class="cs-row"><span class="nm">Base ML churn</span><span class="val">{{ calib.ml_churn_pct }}%</span></div>
        <div class="cs-row"><span class="nm">Avg officer urgency</span><span class="val">{{ calib.avg_urgency }}/5</span></div>
        <div class="cs-row"><span class="nm">Avg officer confidence</span><span class="val">{{ calib.avg_confidence }}%</span></div>
        <div class="cs-row"><span class="nm">Staff–HoD perception gap</span><span class="val">{{ calib.dim_gap_pts }} pts</span></div>
        <div class="cs-row"><span class="nm">Reviews fused</span><span class="val">{{ calib.reviews|length }} officers</span></div>
      </div>
      <div class="cs-note">Weighted fusion: 40% ML · 25% urgency · 20% staff-manager gap · 15% decision weight. Confidence blends model accuracy, officer agreement &amp; reviewer confidence.</div>
    </div>
    <div class="cs-card">
      <h3><span class="bar"></span>🎯 Root Causes of Churn Risk</h3>
      <div class="cs-body">
        {% for c in calib.root_causes %}
        <div class="cs-cause"><span class="dot"></span><div><div class="t">{{ c[0] }}</div><div class="d">{{ c[1] }}</div></div></div>
        {% endfor %}
      </div>
    </div>
  </div>

  {# ML Features | Staff vs HoD — equal height #}
  <div class="cs-grid">
    <div class="cs-card">
      <h3><span class="bar"></span>🧮 ML Features Used</h3>
      <div class="cs-body">
        {% set f = calib.features %}
        {% if f.monthly_salary is defined %}<div class="cs-row"><span class="nm">Monthly salary</span><span class="val">{{ f.monthly_salary }}</span></div>{% endif %}
        {% if f.job_satisfaction is defined %}<div class="cs-row"><span class="nm">Job satisfaction</span><span class="val">{{ f.job_satisfaction }}/5</span></div>{% endif %}
        {% if f.work_life_balance is defined %}<div class="cs-row"><span class="nm">Work-life balance</span><span class="val">{{ f.work_life_balance }}/5</span></div>{% endif %}
        {% if f.performance_rating is defined %}<div class="cs-row"><span class="nm">Performance rating</span><span class="val">{{ f.performance_rating }}/5</span></div>{% endif %}
        {% if f.years_since_last_promotion is defined %}<div class="cs-row"><span class="nm">Years since promotion</span><span class="val">{{ f.years_since_last_promotion }}</span></div>{% endif %}
        {% if f.training_hours_last_year is defined %}<div class="cs-row"><span class="nm">Training hours/yr</span><span class="val">{{ f.training_hours_last_year }}</span></div>{% endif %}
        {% if f.distance_from_home_km is defined %}<div class="cs-row"><span class="nm">Distance from home</span><span class="val">{{ f.distance_from_home_km }} km</span></div>{% endif %}
        {% if f.overtime_hours_monthly is defined %}<div class="cs-row"><span class="nm">Overtime (hrs/mo)</span><span class="val">{{ f.overtime_hours_monthly }}</span></div>{% endif %}
      </div>
    </div>
    <div class="cs-card">
      <h3><span class="bar"></span>📋 Self-Assessment vs HoD</h3>
      <div class="cs-body">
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
  </div>

  {# Officer Reviews — full width, full text in 2 columns #}
  <div class="cs-card" style="margin-bottom:13px">
    <h3><span class="bar"></span>👥 Officer Reviews ({{ calib.reviews|length }})</h3>
    {% if calib.reviews %}
    <div class="cs-offgrid">
      {% for r in calib.reviews %}
      <div class="cs-officer">
        <div class="top">
          <span class="nm">{{ r.officer_type|replace('_',' ')|title }}</span>
          <div class="badges"><span class="b">Urgency {{ r.urgency }}/5</span><span class="b">{{ r.confidence }}%</span></div>
        </div>
        {% if r.recommendation %}<div class="lbl">Recommendation</div><div class="txt">{{ r.recommendation }}</div>{% endif %}
      </div>
      {% endfor %}
    </div>
    {% else %}<div class="cs-empty">No officer reviews.</div>{% endif %}
  </div>

  {# HR Head Decision — full width #}
  <div class="cs-decision">
    <h3><span class="bar"></span>⚖️ HR Head Final Decision</h3>
    {% set dec = calib.decision %}
    <span class="cs-dtype">{{ (dec.decision or 'pending')|replace('_',' ')|title }}</span>
    <div class="cs-dgrid">
      <div class="cs-dbox"><div class="k">Budget</div><div class="v">{% if dec.total_budget %}{{ "%.0f"|format(dec.total_budget) }} OMR{% else %}—{% endif %}</div></div>
      <div class="cs-dbox"><div class="k">Timeline</div><div class="v">{% if dec.timeline_days %}{{ dec.timeline_days }} days{% else %}—{% endif %}</div></div>
      <div class="cs-dbox"><div class="k">Dept Head</div><div class="v">{{ 'Notified' if dec.involve_hod else 'No' }}</div></div>
      <div class="cs-dbox"><div class="k">Inst. Manager</div><div class="v">{{ 'Notified' if dec.involve_manager else 'No' }}</div></div>
    </div>
    {% if dec.action_plan %}<div class="cs-plan">{{ dec.action_plan }}</div>{% endif %}
  </div>

  {# Recommendations | Timeline — equal height #}
  <div class="cs-grid">
    <div class="cs-card">
      <h3><span class="bar"></span>💡 AI Recommendations</h3>
      <div class="cs-body">
        {% if calib.recommendations %}
          {% for r in calib.recommendations %}
          <div class="cs-rec"><span class="i">→</span><span class="t">{{ r }}</span></div>
          {% endfor %}
        {% else %}<div class="cs-empty">No recommendations.</div>{% endif %}
      </div>
    </div>
    <div class="cs-card">
      <h3><span class="bar"></span>🔀 Workflow Timeline</h3>
      <div class="cs-body">
        {% if timeline %}
        <div class="cs-tl">
          {% for t in timeline %}
          <div class="cs-tl-item">
            <div class="act">{{ t.action|replace('_',' ')|title }}{% if t.to_status %} → {{ t.to_status|replace('_',' ')|title }}{% endif %}</div>
            <div class="meta">{{ (t.actor_role or '')|replace('_',' ')|title }}{% if t.created_at %} · {{ t.created_at.strftime('%d %b %H:%M') if t.created_at.strftime is defined else t.created_at }}{% endif %}</div>
          </div>
          {% endfor %}
        </div>
        {% else %}<div class="cs-empty">No timeline entries.</div>{% endif %}
      </div>
    </div>
  </div>

  <div class="cs-actions">
    <a href="{{ url_for('hr_head_dashboard') }}" class="cs-btn primary">← Back to Dashboard</a>
  </div>
</div>
{% endblock %}
'''
with open(TPL, "w", encoding="utf-8") as f:
    f.write(NEW)
print(f"  ✅ rewrote {TPL} (premium, equal-height cards, no gaps)")
_for=NEW.count('{% for'); _endfor=NEW.count('{% endfor')
_if=NEW.count('{% if'); _endif=NEW.count('{% endif')
print(f"  {'✅' if _for==_endfor else '⚠️ '} for/endfor ({_for}/{_endfor})")
print(f"  {'✅' if _if==_endif else '⚠️ '} if/endif ({_if}/{_endif})")
print("""
  ✅ DONE. Hard-refresh /hr-head/case-summary/16 (Cmd+Shift+R).
  Paired cards now stretch to equal height → gaps gone. Officer reviews show
  full recommendation text. Decision metrics in clean boxes.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
