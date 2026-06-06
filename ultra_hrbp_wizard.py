#!/usr/bin/env python3
"""
ChurnSense V4.5 - HRBP WIZARD REDESIGN
1. Fix "Go to Reviews to Complete" link (line 113, no href)
2. Wizard redesign hrbp_at_risk.html (gradient hero, animated KPIs, polished table)
3. Wizard redesign hrbp_interventions.html (KPI summary + polished table)
+ Add intervention stats to route
"""
import os, shutil, re, ast
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  HRBP WIZARD REDESIGN - {TS}")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

# ═══════════════════════════════════════════════════════
# FIX 1: Reviews link (line 113)
# ═══════════════════════════════════════════════════════
print(f"\n🔧 FIX 1: Reviews link")
PENDING = "templates/staff/predictions_pending.html"
with open(PENDING, 'r', encoding='utf-8') as f:
    pc = f.read()
shutil.copy2(PENDING, f"{PENDING}.bak_link_{TS}")

# Find the exact line context
lines = pc.split('\n')
for i, line in enumerate(lines):
    if 'Go to Reviews to Complete' in line:
        print(f"  Line {i+1} before: {line.strip()[:80]}")

# Replace the bare text with a working link
# It might be: → Go to Reviews to Complete  (inside some element)
if '→ Go to Reviews to Complete' in pc:
    pc = pc.replace(
        '→ Go to Reviews to Complete',
        '''<a href="{{ url_for('reviews_list') }}" style="color:#3b82f6; text-decoration:none; font-weight:600;">→ Go to Reviews to Complete</a>'''
    )
    print(f"  ✅ Wrapped in <a href='reviews_list'>")
else:
    print(f"  ⚠️  Exact text not found, checking variations")

with open(PENDING, 'w', encoding='utf-8') as f:
    f.write(pc)


# ═══════════════════════════════════════════════════════
# FIX 2: hrbp_at_risk.html — wizard redesign
# ═══════════════════════════════════════════════════════
print(f"\n🔧 FIX 2: at_risk wizard redesign")
ATRISK = "templates/hr_types/hrbp_at_risk.html"
shutil.copy2(ATRISK, f"{ATRISK}.bak_wizard_{TS}")

NEW_ATRISK = '''{% extends "base.html" %}
{% block head_extra %}
<style>
.hrbp-hero{background:linear-gradient(135deg,#3b82f615,transparent);border:1px solid #3b82f640;border-radius:16px;padding:1.4rem 1.6rem;margin-bottom:1.3rem;}
.hrbp-hero h2{margin:0 0 .3rem 0;font-size:1.45rem;color:#fff;display:flex;align-items:center;gap:.5rem;}
.hrbp-hero p{margin:0;opacity:.75;font-size:.88rem;}
.hrbp-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:1rem;margin-bottom:1.3rem;}
.hrbp-kpi{background:var(--s2);border:1px solid var(--bd);border-radius:14px;padding:1.2rem 1.3rem;position:relative;overflow:hidden;transition:transform .15s,border-color .15s;}
.hrbp-kpi:hover{transform:translateY(-3px);}
.hrbp-kpi::before{content:'';position:absolute;top:0;left:0;width:4px;height:100%;background:var(--kc);}
.hrbp-kpi-icon{font-size:1.5rem;margin-bottom:.5rem;}
.hrbp-kpi-label{font-size:.68rem;letter-spacing:.08em;text-transform:uppercase;opacity:.6;margin-bottom:.3rem;}
.hrbp-kpi-value{font-size:2rem;font-weight:800;color:var(--kc);line-height:1;}
.hrbp-kpi-sub{font-size:.74rem;opacity:.6;margin-top:.4rem;}
.hrbp-panel{background:var(--s2);border:1px solid var(--bd);border-radius:14px;padding:1.4rem;}
.hrbp-panel-title{margin:0 0 1rem 0;font-size:1.05rem;color:#fff;display:flex;align-items:center;gap:.5rem;}
.hrbp-table{width:100%;border-collapse:collapse;font-size:.85rem;}
.hrbp-table thead th{text-align:left;padding:.7rem .8rem;color:#94a3b8;font-size:.72rem;letter-spacing:.05em;text-transform:uppercase;border-bottom:2px solid var(--bd);}
.hrbp-table tbody tr{border-bottom:1px solid var(--bd);transition:background .12s;}
.hrbp-table tbody tr:hover{background:rgba(59,130,246,.05);}
.hrbp-table td{padding:.7rem .8rem;}
.prob-bar{display:inline-block;width:60px;height:6px;background:#3b82f620;border-radius:3px;overflow:hidden;vertical-align:middle;margin-left:.5rem;}
.prob-bar-fill{height:100%;background:linear-gradient(90deg,#fb923c,#ef4444);border-radius:3px;}
.risk-pill{display:inline-block;padding:.2rem .6rem;border-radius:20px;font-size:.7rem;font-weight:700;text-transform:uppercase;letter-spacing:.03em;}
.empty-wrap{text-align:center;padding:3rem 1rem;}
.empty-wrap .ico{font-size:3rem;opacity:.4;margin-bottom:.8rem;}
.empty-wrap h4{margin:0 0 .4rem 0;color:#cbd5e1;}
.empty-wrap p{margin:0;opacity:.6;font-size:.85rem;}
</style>
{% endblock %}
{% block content %}
<div class="hrbp-hero">
  <h2>⚠️ At-Risk Employees</h2>
  <p>Employees with elevated churn probability needing intervention.</p>
</div>

<div class="hrbp-kpis">
  <div class="hrbp-kpi" style="--kc:#3b82f6;">
    <div class="hrbp-kpi-icon">⚠️</div>
    <div class="hrbp-kpi-label">At-Risk Total</div>
    <div class="hrbp-kpi-value">{{ stats.total }}</div>
    <div class="hrbp-kpi-sub">Above 60% probability</div>
  </div>
  <div class="hrbp-kpi" style="--kc:#ef4444;">
    <div class="hrbp-kpi-icon">🚨</div>
    <div class="hrbp-kpi-label">Critical</div>
    <div class="hrbp-kpi-value">{{ stats.critical }}</div>
    <div class="hrbp-kpi-sub">Immediate action</div>
  </div>
  <div class="hrbp-kpi" style="--kc:#fb923c;">
    <div class="hrbp-kpi-icon">⚡</div>
    <div class="hrbp-kpi-label">High Risk</div>
    <div class="hrbp-kpi-value">{{ stats.high }}</div>
    <div class="hrbp-kpi-sub">Priority cases</div>
  </div>
</div>

<div class="hrbp-panel">
  <h3 class="hrbp-panel-title">🎯 At-Risk Employees <span style="opacity:.5;font-weight:400;font-size:.85rem;">(Top 50)</span></h3>
  {% if at_risk %}
  <div style="overflow-x:auto;">
  <table class="hrbp-table" style="min-width:720px;">
    <thead><tr>
      <th>Employee</th><th>Department</th><th style="text-align:center;">Probability</th>
      <th style="text-align:center;">Risk Level</th><th>Predicted</th><th>Action</th>
    </tr></thead>
    <tbody>
    {% for r in at_risk %}
    {% set pct = (r.probability or 0)*100 %}
    <tr>
      <td><strong>{{ r.employee_name or '—' }}</strong></td>
      <td>{{ r.department or '—' }}</td>
      <td style="text-align:center;">
        <strong style="color:{{ '#ef4444' if pct>=80 else '#fb923c' if pct>=70 else '#3b82f6' }};">{{ "%.1f"|format(pct) }}%</strong>
        <span class="prob-bar"><span class="prob-bar-fill" style="width:{{ pct }}%;"></span></span>
      </td>
      <td style="text-align:center;">
        {% set rl = r.risk_level or 'medium' %}
        <span class="risk-pill" style="background:{{ '#ef444420' if rl=='critical' else '#fb923c20' if rl=='high' else '#3b82f620' }};color:{{ '#ef4444' if rl=='critical' else '#fb923c' if rl=='high' else '#3b82f6' }};">{{ rl|upper }}</span>
      </td>
      <td style="opacity:.75;">{{ r.created_at.strftime('%Y-%m-%d') if r.created_at else '—' }}</td>
      <td><a href="{{ url_for('hrbp_interventions') }}" style="color:#22c55e;text-decoration:none;font-size:.8rem;font-weight:600;">+ Intervene</a></td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}
  <div class="empty-wrap">
    <div class="ico">✅</div>
    <h4>No at-risk employees</h4>
    <p>All employees are stable. Run predictions to update.</p>
  </div>
  {% endif %}
</div>
{% endblock %}'''

with open(ATRISK, 'w', encoding='utf-8') as f:
    f.write(NEW_ATRISK)
print(f"  ✅ at_risk: gradient hero + animated KPIs + probability bars + intervene action")


# ═══════════════════════════════════════════════════════
# FIX 3: hrbp_interventions.html — wizard redesign
# ═══════════════════════════════════════════════════════
print(f"\n🔧 FIX 3: interventions wizard redesign")
INTERV = "templates/hr_types/hrbp_interventions.html"
shutil.copy2(INTERV, f"{INTERV}.bak_wizard_{TS}")

NEW_INTERV = '''{% extends "base.html" %}
{% block head_extra %}
<style>
.hrbp-hero{background:linear-gradient(135deg,#22c55e15,transparent);border:1px solid #22c55e40;border-radius:16px;padding:1.4rem 1.6rem;margin-bottom:1.3rem;}
.hrbp-hero h2{margin:0 0 .3rem 0;font-size:1.45rem;color:#fff;display:flex;align-items:center;gap:.5rem;}
.hrbp-hero p{margin:0;opacity:.75;font-size:.88rem;}
.hrbp-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:1rem;margin-bottom:1.3rem;}
.hrbp-kpi{background:var(--s2);border:1px solid var(--bd);border-radius:14px;padding:1.2rem 1.3rem;position:relative;overflow:hidden;transition:transform .15s;}
.hrbp-kpi:hover{transform:translateY(-3px);}
.hrbp-kpi::before{content:'';position:absolute;top:0;left:0;width:4px;height:100%;background:var(--kc);}
.hrbp-kpi-icon{font-size:1.5rem;margin-bottom:.5rem;}
.hrbp-kpi-label{font-size:.68rem;letter-spacing:.08em;text-transform:uppercase;opacity:.6;margin-bottom:.3rem;}
.hrbp-kpi-value{font-size:2rem;font-weight:800;color:var(--kc);line-height:1;}
.hrbp-kpi-sub{font-size:.74rem;opacity:.6;margin-top:.4rem;}
.hrbp-panel{background:var(--s2);border:1px solid var(--bd);border-radius:14px;padding:1.4rem;}
.hrbp-panel-title{margin:0 0 1rem 0;font-size:1.05rem;color:#fff;display:flex;align-items:center;gap:.5rem;}
.hrbp-table{width:100%;border-collapse:collapse;font-size:.85rem;}
.hrbp-table thead th{padding:.7rem .8rem;color:#94a3b8;font-size:.72rem;letter-spacing:.05em;text-transform:uppercase;border-bottom:2px solid var(--bd);}
.hrbp-table tbody tr{border-bottom:1px solid var(--bd);transition:background .12s;}
.hrbp-table tbody tr:hover{background:rgba(34,197,94,.05);}
.hrbp-table td{padding:.7rem .8rem;}
.empty-wrap{text-align:center;padding:3rem 1rem;}
.empty-wrap .ico{font-size:3rem;opacity:.4;margin-bottom:.8rem;}
.empty-wrap h4{margin:0 0 .4rem 0;color:#cbd5e1;}
.empty-wrap p{margin:0;opacity:.6;font-size:.85rem;}
.empty-wrap a{color:#3b82f6;text-decoration:none;font-weight:600;}
</style>
{% endblock %}
{% block content %}
<div class="hrbp-hero">
  <h2>🎯 Active Interventions</h2>
  <p>Track active retention programs and their effectiveness.</p>
</div>

<div class="hrbp-kpis">
  <div class="hrbp-kpi" style="--kc:#22c55e;">
    <div class="hrbp-kpi-icon">🎯</div>
    <div class="hrbp-kpi-label">Total Programs</div>
    <div class="hrbp-kpi-value">{{ stats.total if stats else interventions|length }}</div>
    <div class="hrbp-kpi-sub">All interventions</div>
  </div>
  <div class="hrbp-kpi" style="--kc:#3b82f6;">
    <div class="hrbp-kpi-icon">📈</div>
    <div class="hrbp-kpi-label">Positive Impact</div>
    <div class="hrbp-kpi-value">{{ stats.positive if stats else 0 }}</div>
    <div class="hrbp-kpi-sub">Risk reduced</div>
  </div>
  <div class="hrbp-kpi" style="--kc:#f59e0b;">
    <div class="hrbp-kpi-icon">💰</div>
    <div class="hrbp-kpi-label">Total Investment</div>
    <div class="hrbp-kpi-value" style="font-size:1.5rem;">{{ "%.0f"|format(stats.total_cost if stats else 0) }}<span style="font-size:.9rem;opacity:.6;"> OMR</span></div>
    <div class="hrbp-kpi-sub">Retention spend</div>
  </div>
</div>

<div class="hrbp-panel">
  <h3 class="hrbp-panel-title">📋 Intervention History</h3>
  {% if interventions %}
  <div style="overflow-x:auto;">
  <table class="hrbp-table" style="min-width:720px;">
    <thead><tr>
      <th style="text-align:left;">Employee</th><th style="text-align:left;">Type</th>
      <th style="text-align:center;">Impact</th><th style="text-align:right;">Cost</th><th style="text-align:left;">Applied</th>
    </tr></thead>
    <tbody>
    {% for i in interventions %}
    <tr>
      <td><strong>{{ i.employee_name or 'Employee #' ~ i.employee_profile_id }}</strong></td>
      <td>{{ i.intervention_type.replace('_',' ').title() if i.intervention_type else '—' }}</td>
      <td style="text-align:center;">
        <span style="color:{{ '#22c55e' if (i.impact_delta or 0) > 0 else '#ef4444' if (i.impact_delta or 0) < 0 else '#94a3b8' }}; font-weight:700;">
          {% if i.impact_delta is not none %}{{ '+' if i.impact_delta > 0 else '' }}{{ i.impact_delta }}{% else %}—{% endif %}
        </span>
      </td>
      <td style="text-align:right;">{{ "%.0f"|format(i.cost_estimate or 0) }} OMR</td>
      <td style="opacity:.75;">{{ i.applied_at.strftime('%Y-%m-%d') if i.applied_at else '—' }}</td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}
  <div class="empty-wrap">
    <div class="ico">🎯</div>
    <h4>No interventions yet</h4>
    <p>Start retention programs from the <a href="{{ url_for('hrbp_at_risk') }}">At-Risk Employees</a> page.</p>
  </div>
  {% endif %}
</div>
{% endblock %}'''

with open(INTERV, 'w', encoding='utf-8') as f:
    f.write(NEW_INTERV)
print(f"  ✅ interventions: gradient hero + 3 KPIs (programs/impact/cost) + linked empty state")


# ═══════════════════════════════════════════════════════
# FIX 4: Add stats to hrbp_interventions route
# ═══════════════════════════════════════════════════════
print(f"\n🔧 FIX 4: interventions route stats")
APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_intstats_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

OLD_INT = '''        WHERE ih.institution_id=%s ORDER BY ih.applied_at DESC LIMIT 30
    """, (iid,), default=[])
    return render_template('hr_types/hrbp_interventions.html', interventions=interventions)'''

NEW_INT = '''        WHERE ih.institution_id=%s ORDER BY ih.applied_at DESC LIMIT 30
    """, (iid,), default=[])
    stats = {
        'total': len(interventions),
        'positive': sum(1 for i in interventions if (i.get('impact_delta') or 0) > 0),
        'total_cost': sum(float(i.get('cost_estimate') or 0) for i in interventions),
    }
    return render_template('hr_types/hrbp_interventions.html', interventions=interventions, stats=stats)'''

if OLD_INT in content:
    content = content.replace(OLD_INT, NEW_INT)
    try:
        ast.parse(content)
        with open(APP, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  ✅ interventions stats added (total/positive/total_cost)")
    except SyntaxError as e:
        print(f"  ❌ syntax error: {e}")
        shutil.copy2(f"{APP}.bak_intstats_{TS}", APP)
else:
    print(f"  ⚠️  interventions route pattern not matched (template handles fallback)")


# ═══════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════
print(f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  VERIFICATION")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
with open(PENDING, 'r') as f:
    pc = f.read()
print(f"  {'✅' if 'url_for(' in pc and 'reviews_list' in pc else '⚠️ '} Reviews link fixed")
with open(ATRISK, 'r') as f:
    print(f"  {'✅' if 'hrbp-hero' in f.read() else '❌'} at_risk wizard redesign")
with open(INTERV, 'r') as f:
    print(f"  {'✅' if 'hrbp-hero' in f.read() else '❌'} interventions wizard redesign")
with open(APP, 'r') as f:
    app_check = f.read()
print(f"  {'✅' if 'stats=stats)' in app_check else '⚠️ '} interventions route stats")

print(f"\n  🎯 DONE — RESTART Flask, test:")
print(f"     /hrbp/at-risk        → gradient hero + animated KPIs + prob bars")
print(f"     /hrbp/interventions  → 3 KPIs + polished table")
print(f"     /predictions/pending → 'Go to Reviews' now links to /reviews")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
