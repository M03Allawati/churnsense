#!/usr/bin/env python3
"""Create remaining 5 print templates with consistent DARK theme"""
import os

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")

# Shared CSS for all dark-theme print pages
SHARED_CSS = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{TITLE} - ChurnSense</title>
<style>
* { box-sizing: border-box; }
body { font-family: -apple-system, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 20px 30px; line-height: 1.5; -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important; }
.toolbar { background: linear-gradient(135deg, #8b5cf6, #6d28d9); color: white; padding: 10px 20px; margin: -20px -30px 25px; display: flex; justify-content: space-between; align-items: center; border-radius: 0 0 12px 12px; }
.toolbar h2 { margin: 0; font-size: 1rem; }
.toolbar button { background: white; color: #6d28d9; border: none; padding: 8px 18px; border-radius: 6px; cursor: pointer; font-weight: 700; font-size: .85rem; }
.title-block { background: linear-gradient(135deg, rgba(139, 92, 246, 0.15), transparent); border: 1px solid rgba(139, 92, 246, 0.4); border-radius: 14px; padding: 1.5rem 2rem; margin-bottom: 25px; }
.title-block h1 { color: #c4b5fd; font-size: 1.8rem; margin: 0 0 6px 0; }
.title-block .subtitle { color: #94a3b8; font-size: .95rem; }
.title-block .meta { color: #64748b; font-size: .8rem; margin-top: 6px; }
.title-block .meta strong { color: #c4b5fd; }
.kpi-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 25px; }
.kpi { background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 14px 16px; }
.kpi-label { color: #94a3b8; font-size: .68rem; text-transform: uppercase; letter-spacing: .8px; margin-bottom: 6px; }
.kpi-value { color: #8b5cf6; font-size: 1.8rem; font-weight: 700; line-height: 1.1; }
.kpi-sub { color: #64748b; font-size: .72rem; margin-top: 4px; }
.section { background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 1.3rem; margin-bottom: 1rem; page-break-inside: avoid; }
.section h2 { color: #c4b5fd; font-size: 1.05rem; margin: 0 0 4px 0; padding-bottom: 8px; border-bottom: 1px solid rgba(139, 92, 246, 0.3); }
.section .desc { color: #94a3b8; font-size: .82rem; margin: 4px 0 12px 0; }
table { width: 100%; border-collapse: collapse; font-size: .82rem; margin-top: 8px; }
th { background: rgba(139, 92, 246, 0.1); color: #c4b5fd; text-align: left; padding: 10px 12px; border-bottom: 2px solid rgba(139, 92, 246, 0.4); font-weight: 700; font-size: .78rem; }
td { padding: 9px 12px; border-bottom: 1px solid #334155; color: #cbd5e1; }
tr:nth-child(even) td { background: rgba(30, 41, 59, 0.5); }
.badge { display: inline-block; padding: 3px 10px; border-radius: 99px; font-size: .68rem; font-weight: 600; }
.badge.critical { background: rgba(239, 68, 68, 0.2); color: #fca5a5; }
.badge.high { background: rgba(251, 146, 60, 0.2); color: #fdba74; }
.badge.medium { background: rgba(252, 211, 77, 0.2); color: #fde68a; }
.badge.low { background: rgba(34, 197, 94, 0.2); color: #86efac; }
.insight { background: linear-gradient(135deg, rgba(139, 92, 246, 0.1), transparent); border-left: 4px solid #8b5cf6; padding: 14px 18px; border-radius: 6px; margin-bottom: 10px; font-size: .88rem; color: #cbd5e1; }
.insight strong { color: #c4b5fd; }
.insight.danger { background: linear-gradient(135deg, rgba(239, 68, 68, 0.1), transparent); border-left-color: #ef4444; }
.insight.danger strong { color: #fca5a5; }
.insight.warning { background: linear-gradient(135deg, rgba(245, 158, 11, 0.1), transparent); border-left-color: #f59e0b; }
.insight.warning strong { color: #fde68a; }
.insight.success { background: linear-gradient(135deg, rgba(34, 197, 94, 0.1), transparent); border-left-color: #22c55e; }
.insight.success strong { color: #86efac; }
.bar-chart { margin: 12px 0; }
.bar-row { display: flex; align-items: center; margin-bottom: 10px; font-size: .82rem; }
.bar-label { min-width: 160px; color: #cbd5e1; font-weight: 500; }
.bar-track { flex: 1; height: 24px; background: rgba(51, 65, 85, 0.5); border-radius: 6px; overflow: hidden; margin: 0 12px; }
.bar-fill { height: 100%; border-radius: 6px; display: flex; align-items: center; padding-left: 10px; color: white; font-weight: 600; font-size: .72rem; }
.bar-value { min-width: 55px; text-align: right; color: #c4b5fd; font-weight: 700; }
.two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; }
.footer { margin-top: 35px; padding-top: 12px; border-top: 1px solid #334155; text-align: center; color: #64748b; font-size: .75rem; }
@page { size: A4; margin: 12mm 10mm; background: #0f172a; }
@media print { html, body { background: #0f172a !important; color: #e2e8f0 !important; -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important; } body { padding: 0; } .toolbar { display: none !important; } .section, .kpi, .title-block { page-break-inside: avoid; background: #1e293b !important; -webkit-print-color-adjust: exact !important; } }
</style>
</head>
<body>
<div class="toolbar">
  <h2>📄 {TITLE} — Ready for printing or saving as PDF</h2>
  <button onclick="window.print()">🖨️ Print / Save PDF</button>
</div>
"""

# ═══ 2. WORKFORCE ═══
workforce = SHARED_CSS.replace('{TITLE}', 'Workforce Demographics') + '''
<div class="title-block">
  <h1>👥 Workforce Demographics</h1>
  <div class="subtitle">Comprehensive breakdown of your employee base across multiple dimensions</div>
  <div class="meta"><strong>{{ institution_name }}</strong> &nbsp;•&nbsp; Generated: {{ generated_at.strftime('%B %d, %Y at %H:%M') }}</div>
</div>

<div class="kpi-row">
  <div class="kpi"><div class="kpi-label">Total Employees</div><div class="kpi-value">{{ total_employees }}</div><div class="kpi-sub">Active workforce</div></div>
  <div class="kpi"><div class="kpi-label">Departments</div><div class="kpi-value">{{ dept_count|length }}</div><div class="kpi-sub">Org units</div></div>
  <div class="kpi"><div class="kpi-label">Avg Tenure</div><div class="kpi-value">{{ avg_tenure }}</div><div class="kpi-sub">Years</div></div>
  <div class="kpi"><div class="kpi-label">Gender Mix</div><div class="kpi-value" style="font-size:1.2rem;">{{ ((gender.female or 0) / total_employees * 100)|round(0)|int if total_employees else 0 }}F/{{ ((gender.male or 0) / total_employees * 100)|round(0)|int if total_employees else 0 }}M</div><div class="kpi-sub">Diversity %</div></div>
</div>

<div class="section">
  <h2>⚧ Gender Distribution</h2>
  <div class="desc">Breakdown of workforce by gender</div>
  {% set total_g = (gender.male or 0) + (gender.female or 0) + (gender.other or 0) %}
  {% if total_g == 0 %}{% set total_g = 1 %}{% endif %}
  <div class="bar-chart">
    <div class="bar-row"><div class="bar-label">Female</div><div class="bar-track"><div class="bar-fill" style="width:{{ ((gender.female or 0)/total_g*100)|round }}%; background:#ec4899;">{{ gender.female or 0 }}</div></div><div class="bar-value">{{ ((gender.female or 0)/total_g*100)|round(1) }}%</div></div>
    <div class="bar-row"><div class="bar-label">Male</div><div class="bar-track"><div class="bar-fill" style="width:{{ ((gender.male or 0)/total_g*100)|round }}%; background:#3b82f6;">{{ gender.male or 0 }}</div></div><div class="bar-value">{{ ((gender.male or 0)/total_g*100)|round(1) }}%</div></div>
    <div class="bar-row"><div class="bar-label">Other/Unspecified</div><div class="bar-track"><div class="bar-fill" style="width:{{ ((gender.other or 0)/total_g*100)|round }}%; background:#94a3b8;">{{ gender.other or 0 }}</div></div><div class="bar-value">{{ ((gender.other or 0)/total_g*100)|round(1) }}%</div></div>
  </div>
</div>

<div class="section">
  <h2>⏱️ Tenure Breakdown</h2>
  <div class="desc">Distribution of employees by years at company</div>
  {% set total_t = (tenure.lt_1 or 0) + (tenure.y_1_3 or 0) + (tenure.y_3_5 or 0) + (tenure.y_5_10 or 0) + (tenure.gt_10 or 0) %}
  {% if total_t == 0 %}{% set total_t = 1 %}{% endif %}
  <div class="bar-chart">
    <div class="bar-row"><div class="bar-label">&lt; 1 year</div><div class="bar-track"><div class="bar-fill" style="width:{{ ((tenure.lt_1 or 0)/total_t*100)|round }}%; background:#fca5a5;">{{ tenure.lt_1 or 0 }}</div></div><div class="bar-value">{{ ((tenure.lt_1 or 0)/total_t*100)|round(1) }}%</div></div>
    <div class="bar-row"><div class="bar-label">1-3 years</div><div class="bar-track"><div class="bar-fill" style="width:{{ ((tenure.y_1_3 or 0)/total_t*100)|round }}%; background:#fcd34d;">{{ tenure.y_1_3 or 0 }}</div></div><div class="bar-value">{{ ((tenure.y_1_3 or 0)/total_t*100)|round(1) }}%</div></div>
    <div class="bar-row"><div class="bar-label">3-5 years</div><div class="bar-track"><div class="bar-fill" style="width:{{ ((tenure.y_3_5 or 0)/total_t*100)|round }}%; background:#86efac;">{{ tenure.y_3_5 or 0 }}</div></div><div class="bar-value">{{ ((tenure.y_3_5 or 0)/total_t*100)|round(1) }}%</div></div>
    <div class="bar-row"><div class="bar-label">5-10 years</div><div class="bar-track"><div class="bar-fill" style="width:{{ ((tenure.y_5_10 or 0)/total_t*100)|round }}%; background:#7dd3fc;">{{ tenure.y_5_10 or 0 }}</div></div><div class="bar-value">{{ ((tenure.y_5_10 or 0)/total_t*100)|round(1) }}%</div></div>
    <div class="bar-row"><div class="bar-label">10+ years</div><div class="bar-track"><div class="bar-fill" style="width:{{ ((tenure.gt_10 or 0)/total_t*100)|round }}%; background:#c4b5fd;">{{ tenure.gt_10 or 0 }}</div></div><div class="bar-value">{{ ((tenure.gt_10 or 0)/total_t*100)|round(1) }}%</div></div>
  </div>
</div>

<div class="section">
  <h2>🏛️ Department Headcount</h2>
  <div class="desc">Top departments by number of employees</div>
  {% if dept_count %}
  <table>
    <thead><tr><th>Department</th><th style="text-align:center;">Employees</th><th style="text-align:center;">% of Total</th></tr></thead>
    <tbody>
    {% for d in dept_count %}
      <tr>
        <td><strong style="color:#e2e8f0;">{{ d.dept }}</strong></td>
        <td style="text-align:center;">{{ d.c }}</td>
        <td style="text-align:center; color:#c4b5fd;">{{ ((d.c / total_employees * 100)|round(1)) if total_employees else 0 }}%</td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
  {% else %}<p style="color:#64748b; text-align:center; padding:1rem;">No department data available.</p>{% endif %}
</div>

<div class="footer">ChurnSense Workforce Analytics</div>
</body></html>
'''

with open('templates/hr_types/print_workforce.html', 'w') as f: f.write(workforce)
print("✅ print_workforce.html")


# ═══ 3. ENGAGEMENT ═══
engagement = SHARED_CSS.replace('{TITLE}', 'Employee Engagement Report') + '''
<div class="title-block">
  <h1>💬 Employee Engagement Report</h1>
  <div class="subtitle">Self-assessment results across 6 key engagement dimensions</div>
  <div class="meta"><strong>{{ institution_name }}</strong> &nbsp;•&nbsp; Generated: {{ generated_at.strftime('%B %d, %Y at %H:%M') }}</div>
</div>

<div class="kpi-row">
  <div class="kpi"><div class="kpi-label">Total Assessments</div><div class="kpi-value">{{ total_assessments }}</div><div class="kpi-sub">Submitted</div></div>
  <div class="kpi"><div class="kpi-label">Average Score</div><div class="kpi-value">{{ "%.2f"|format(avg_scores.overall or 0) }}<span style="font-size:.9rem;color:#64748b;">/5</span></div><div class="kpi-sub">Overall engagement</div></div>
  <div class="kpi" style="border-color: rgba(239,68,68,0.4);"><div class="kpi-label">Critical Risk</div><div class="kpi-value" style="color:#fca5a5;">{{ risk_dist.critical or 0 }}</div><div class="kpi-sub">Need intervention</div></div>
  <div class="kpi" style="border-color: rgba(34,197,94,0.4);"><div class="kpi-label">Engaged</div><div class="kpi-value" style="color:#86efac;">{{ risk_dist.low or 0 }}</div><div class="kpi-sub">Low risk employees</div></div>
</div>

<div class="section">
  <h2>📊 Average Scores by Category</h2>
  <div class="desc">Each category rated on a 1-5 scale; higher scores indicate better engagement</div>
  <div class="bar-chart">
    {% set categories = [
      ('Job Satisfaction', avg_scores.js or 0, '#8b5cf6'),
      ('Work-Life Balance', avg_scores.wlb or 0, '#3b82f6'),
      ('Manager Relationship', avg_scores.mgr or 0, '#06b6d4'),
      ('Career Growth', avg_scores.cg or 0, '#10b981'),
      ('Compensation Fairness', avg_scores.cf or 0, '#f59e0b'),
      ('Engagement', avg_scores.em or 0, '#ec4899')
    ] %}
    {% for name, score, color in categories %}
    <div class="bar-row">
      <div class="bar-label">{{ name }}</div>
      <div class="bar-track"><div class="bar-fill" style="width:{{ (score/5*100)|round }}%; background:{{ color }};">{{ "%.2f"|format(score) }}</div></div>
      <div class="bar-value">{{ "%.0f"|format(score/5*100) }}%</div>
    </div>
    {% endfor %}
  </div>
</div>

<div class="section">
  <h2>🎯 Risk Level Distribution</h2>
  <table>
    <thead><tr><th>Risk Level</th><th style="text-align:center;">Count</th><th>Indicator</th></tr></thead>
    <tbody>
      <tr><td>🔴 Critical</td><td style="text-align:center; font-weight:700; color:#fca5a5;">{{ risk_dist.critical or 0 }}</td><td><span class="badge critical">URGENT</span></td></tr>
      <tr><td>🟠 High</td><td style="text-align:center; font-weight:700; color:#fdba74;">{{ risk_dist.high or 0 }}</td><td><span class="badge high">PRIORITY</span></td></tr>
      <tr><td>🟡 Medium</td><td style="text-align:center; font-weight:700; color:#fde68a;">{{ risk_dist.medium or 0 }}</td><td><span class="badge medium">MONITOR</span></td></tr>
      <tr><td>🟢 Low</td><td style="text-align:center; font-weight:700; color:#86efac;">{{ risk_dist.low or 0 }}</td><td><span class="badge low">HEALTHY</span></td></tr>
    </tbody>
  </table>
</div>

<div class="section">
  <h2>📋 Recent Assessments</h2>
  {% if recent %}
  <table>
    <thead><tr><th>Employee</th><th>Department</th><th style="text-align:center;">Score</th><th style="text-align:center;">Risk</th><th>Date</th></tr></thead>
    <tbody>
    {% for r in recent %}
      <tr>
        <td><strong style="color:#e2e8f0;">{{ r.full_name or '—' }}</strong></td>
        <td>{{ r.department or '—' }}</td>
        <td style="text-align:center; font-weight:600; color:#c4b5fd;">{{ "%.2f"|format(r.overall_score or 0) }}/5</td>
        <td style="text-align:center;"><span class="badge {{ r.risk_level }}">{{ r.risk_level|upper }}</span></td>
        <td>{{ r.created_at.strftime('%Y-%m-%d') if r.created_at else '—' }}</td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
  {% else %}<p style="color:#64748b; text-align:center; padding:1rem;">No assessments submitted yet.</p>{% endif %}
</div>

<div class="footer">ChurnSense Engagement Analytics</div>
</body></html>
'''

with open('templates/hr_types/print_engagement.html', 'w') as f: f.write(engagement)
print("✅ print_engagement.html")


# ═══ 4. RETENTION ═══
retention = SHARED_CSS.replace('{TITLE}', 'Retention Programs') + '''
<div class="title-block">
  <h1>🎯 Retention Programs Report</h1>
  <div class="subtitle">Active interventions, impact metrics, and program effectiveness</div>
  <div class="meta"><strong>{{ institution_name }}</strong> &nbsp;•&nbsp; Generated: {{ generated_at.strftime('%B %d, %Y at %H:%M') }}</div>
</div>

<div class="kpi-row">
  <div class="kpi"><div class="kpi-label">Total Interventions</div><div class="kpi-value">{{ total_interventions }}</div><div class="kpi-sub">All-time</div></div>
  <div class="kpi" style="border-color: {{ 'rgba(34,197,94,0.4)' if avg_impact > 0 else 'rgba(239,68,68,0.4)' }};">
    <div class="kpi-label">Avg Impact</div>
    <div class="kpi-value" style="color: {{ '#86efac' if avg_impact > 0 else '#fca5a5' }};">{{ '+' if avg_impact > 0 else '' }}{{ avg_impact }}</div>
    <div class="kpi-sub">Health score delta</div>
  </div>
  <div class="kpi"><div class="kpi-label">Investment</div><div class="kpi-value">{{ "%.0f"|format(total_cost) }}</div><div class="kpi-sub">OMR total</div></div>
  <div class="kpi"><div class="kpi-label">Program Types</div><div class="kpi-value">{{ types_breakdown|length }}</div><div class="kpi-sub">Active programs</div></div>
</div>

<div class="section">
  <h2>📊 Program Effectiveness</h2>
  <div class="desc">Comparison of intervention types by frequency, impact, and cost</div>
  {% if types_breakdown %}
  <table>
    <thead><tr><th>Type</th><th style="text-align:center;">Count</th><th style="text-align:center;">Avg Impact</th><th style="text-align:center;">Avg Cost</th></tr></thead>
    <tbody>
    {% for t in types_breakdown %}
      <tr>
        <td><strong style="color:#e2e8f0;">{{ t.intervention_type.replace('_', ' ').title() }}</strong></td>
        <td style="text-align:center;">{{ t.c }}</td>
        <td style="text-align:center; color: {{ '#86efac' if (t.avg_impact or 0) > 0 else '#fca5a5' }}; font-weight:600;">
          {{ '+' if (t.avg_impact or 0) > 0 else '' }}{{ "%.1f"|format(t.avg_impact or 0) }}
        </td>
        <td style="text-align:center;">{{ "%.2f"|format(t.avg_cost or 0) }} OMR</td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
  {% else %}<p style="color:#64748b; text-align:center; padding:1rem;">No interventions logged yet.</p>{% endif %}
</div>

<div class="section">
  <h2>🕐 Recent Interventions</h2>
  {% if recent %}
  <table>
    <thead><tr><th>Type</th><th>Description</th><th style="text-align:center;">Before</th><th style="text-align:center;">After</th><th style="text-align:center;">Δ</th></tr></thead>
    <tbody>
    {% for r in recent %}
      <tr>
        <td><strong style="color:#e2e8f0;">{{ r.intervention_type.replace('_', ' ').title() }}</strong></td>
        <td style="max-width:200px;">{{ (r.description[:50] + '...') if r.description and r.description|length > 50 else (r.description or '—') }}</td>
        <td style="text-align:center;">{{ r.health_score_before or '—' }}</td>
        <td style="text-align:center;">{{ r.health_score_after or '—' }}</td>
        <td style="text-align:center; font-weight:700; color: {{ '#86efac' if (r.impact_delta or 0) > 0 else '#fca5a5' }};">
          {% if r.impact_delta %}{{ '+' if r.impact_delta > 0 else '' }}{{ r.impact_delta }}{% else %}—{% endif %}
        </td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
  {% else %}<p style="color:#64748b; text-align:center; padding:1rem;">No interventions recorded.</p>{% endif %}
</div>

<div class="section">
  <h2>💡 Strategic Insights</h2>
  {% if avg_impact > 0 %}
  <div class="insight success"><strong>✅ Positive Impact:</strong> Your retention programs show an average improvement of +{{ avg_impact }} points on employee health scores.</div>
  {% elif total_interventions > 0 %}
  <div class="insight warning"><strong>⚠️ Impact Review:</strong> Current intervention impact is {{ avg_impact }}. Consider reviewing program effectiveness.</div>
  {% endif %}
  {% if total_interventions == 0 %}
  <div class="insight warning"><strong>📊 No Programs Active:</strong> No retention interventions have been logged. Consider starting structured programs for at-risk employees.</div>
  {% endif %}
</div>

<div class="footer">ChurnSense Retention Analytics</div>
</body></html>
'''

with open('templates/hr_types/print_retention.html', 'w') as f: f.write(retention)
print("✅ print_retention.html")


# ═══ 5. DEPARTMENT SNAPSHOT ═══
department = SHARED_CSS.replace('{TITLE}', 'Department Snapshot') + '''
<div class="title-block">
  <h1>🏛️ Department Snapshot</h1>
  <div class="subtitle">Comprehensive view of all departments with health metrics</div>
  <div class="meta"><strong>{{ institution_name }}</strong> &nbsp;•&nbsp; Generated: {{ generated_at.strftime('%B %d, %Y at %H:%M') }}</div>
</div>

<div class="kpi-row">
  <div class="kpi"><div class="kpi-label">Departments</div><div class="kpi-value">{{ total_departments }}</div><div class="kpi-sub">Org units</div></div>
  <div class="kpi"><div class="kpi-label">Total Employees</div><div class="kpi-value">{{ total_employees }}</div><div class="kpi-sub">All depts</div></div>
  <div class="kpi" style="border-color: rgba(239,68,68,0.4);"><div class="kpi-label">At-Risk</div><div class="kpi-value" style="color:#fca5a5;">{{ total_at_risk }}</div><div class="kpi-sub">Cross-org</div></div>
  <div class="kpi" style="border-color: rgba(34,197,94,0.4);"><div class="kpi-label">Health Rate</div><div class="kpi-value" style="color:#86efac;">{{ ((1 - total_at_risk/total_employees)*100)|round(1) if total_employees else 100 }}%</div><div class="kpi-sub">Stable</div></div>
</div>

<div class="section">
  <h2>📋 All Departments</h2>
  <div class="desc">Complete department health overview with risk indicators</div>
  {% if departments %}
  <table>
    <thead><tr><th>Department</th><th>Code</th><th>Category</th><th style="text-align:center;">Employees</th><th style="text-align:center;">At Risk</th><th>Health</th></tr></thead>
    <tbody>
    {% for d in departments %}
      {% set risk_pct = ((d.at_risk_count or 0) / (d.employee_count or 1) * 100) if d.employee_count else 0 %}
      <tr>
        <td><strong style="color:#e2e8f0;">{{ d.name }}</strong></td>
        <td><code style="color:#c4b5fd; font-size:.75rem;">{{ d.code or '—' }}</code></td>
        <td>{{ (d.category or 'general')|upper }}</td>
        <td style="text-align:center;">{{ d.employee_count or 0 }}</td>
        <td style="text-align:center; color: {{ '#fca5a5' if (d.at_risk_count or 0) > 0 else '#86efac' }}; font-weight:600;">{{ d.at_risk_count or 0 }}</td>
        <td>
          {% if risk_pct < 20 %}<span class="badge low">EXCELLENT</span>
          {% elif risk_pct < 40 %}<span class="badge medium">GOOD</span>
          {% elif risk_pct < 60 %}<span class="badge high">CAUTION</span>
          {% else %}<span class="badge critical">URGENT</span>{% endif %}
        </td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
  {% else %}<p style="color:#64748b; text-align:center; padding:1rem;">No departments configured.</p>{% endif %}
</div>

<div class="footer">ChurnSense Department Analytics</div>
</body></html>
'''

with open('templates/hr_types/print_department.html', 'w') as f: f.write(department)
print("✅ print_department.html")


# ═══ 6. EXECUTIVE DASHBOARD ═══
executive = SHARED_CSS.replace('{TITLE}', 'Executive Dashboard') + '''
<div class="title-block">
  <h1>📈 Executive Dashboard</h1>
  <div class="subtitle">Strategic overview for leadership decision-making</div>
  <div class="meta"><strong>{{ institution_name }}</strong> &nbsp;•&nbsp; Generated: {{ generated_at.strftime('%B %d, %Y at %H:%M') }}</div>
</div>

<div class="insight">
  <strong>Strategic Overview:</strong> Your organization has <strong>{{ kpis.total_employees }} employees</strong> across <strong>{{ kpis.departments }} departments</strong>.
  {% if kpis.total_predictions > 0 %}Out of {{ kpis.total_predictions }} predictions, <strong style="color:#fca5a5;">{{ kpis.at_risk }} ({{ churn_rate }}%)</strong> employees are at high risk.{% endif %}
  {% if kpis.interventions > 0 %}Your team has implemented <strong style="color:#86efac;">{{ kpis.interventions }} retention interventions</strong>.{% endif %}
</div>

<div class="kpi-row">
  <div class="kpi"><div class="kpi-label">Employees</div><div class="kpi-value">{{ kpis.total_employees }}</div></div>
  <div class="kpi"><div class="kpi-label">Departments</div><div class="kpi-value">{{ kpis.departments }}</div></div>
  <div class="kpi"><div class="kpi-label">Predictions</div><div class="kpi-value">{{ kpis.total_predictions }}</div></div>
  <div class="kpi" style="border-color: rgba(239,68,68,0.4);"><div class="kpi-label">At Risk</div><div class="kpi-value" style="color:#fca5a5;">{{ kpis.at_risk }}</div></div>
</div>

<div class="kpi-row" style="grid-template-columns:repeat(3, 1fr);">
  <div class="kpi"><div class="kpi-label">Assessments</div><div class="kpi-value">{{ kpis.assessments }}</div></div>
  <div class="kpi"><div class="kpi-label">Interventions</div><div class="kpi-value">{{ kpis.interventions }}</div></div>
  <div class="kpi" style="border-color: {{ 'rgba(239,68,68,0.4)' if churn_rate > 20 else 'rgba(252,211,77,0.4)' if churn_rate > 10 else 'rgba(34,197,94,0.4)' }};">
    <div class="kpi-label">Churn Rate</div>
    <div class="kpi-value" style="color: {{ '#fca5a5' if churn_rate > 20 else '#fde68a' if churn_rate > 10 else '#86efac' }};">{{ churn_rate }}%</div>
  </div>
</div>

<div class="section">
  <h2>🎯 Risk Profile</h2>
  <div class="desc">Distribution of employees across risk levels</div>
  <div class="bar-chart">
    {% set max_v = [risk_dist.critical or 0, risk_dist.high or 0, risk_dist.medium or 0, risk_dist.low or 0]|max %}
    {% if max_v == 0 %}{% set max_v = 1 %}{% endif %}
    <div class="bar-row"><div class="bar-label">🔴 Critical</div><div class="bar-track"><div class="bar-fill" style="width:{{ ((risk_dist.critical or 0)/max_v*100)|round }}%; background:#ef4444;">{{ risk_dist.critical or 0 }}</div></div><div class="bar-value">{{ risk_dist.critical or 0 }}</div></div>
    <div class="bar-row"><div class="bar-label">🟠 High</div><div class="bar-track"><div class="bar-fill" style="width:{{ ((risk_dist.high or 0)/max_v*100)|round }}%; background:#fb923c;">{{ risk_dist.high or 0 }}</div></div><div class="bar-value">{{ risk_dist.high or 0 }}</div></div>
    <div class="bar-row"><div class="bar-label">🟡 Medium</div><div class="bar-track"><div class="bar-fill" style="width:{{ ((risk_dist.medium or 0)/max_v*100)|round }}%; background:#fcd34d;">{{ risk_dist.medium or 0 }}</div></div><div class="bar-value">{{ risk_dist.medium or 0 }}</div></div>
    <div class="bar-row"><div class="bar-label">🟢 Low</div><div class="bar-track"><div class="bar-fill" style="width:{{ ((risk_dist.low or 0)/max_v*100)|round }}%; background:#22c55e;">{{ risk_dist.low or 0 }}</div></div><div class="bar-value">{{ risk_dist.low or 0 }}</div></div>
  </div>
</div>

{% if dept_health %}
<div class="section">
  <h2>🏛️ Department Health</h2>
  <table>
    <thead><tr><th>Department</th><th style="text-align:center;">Total</th><th style="text-align:center;">At Risk</th><th style="text-align:center;">Risk %</th></tr></thead>
    <tbody>
    {% for d in dept_health %}
      {% set pct = ((d.at_risk or 0)/(d.total or 1)*100)|round %}
      <tr>
        <td><strong style="color:#e2e8f0;">{{ d.dept }}</strong></td>
        <td style="text-align:center;">{{ d.total }}</td>
        <td style="text-align:center; color:#fca5a5; font-weight:600;">{{ d.at_risk or 0 }}</td>
        <td style="text-align:center; color: {{ '#fca5a5' if pct > 50 else '#fde68a' if pct > 20 else '#86efac' }};">{{ pct }}%</td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
</div>
{% endif %}

<div class="section">
  <h2>💡 Strategic Recommendations</h2>
  {% if churn_rate > 20 %}
  <div class="insight danger"><strong>🚨 Critical:</strong> Your churn rate of {{ churn_rate }}% is significantly above industry average (10-15%). Immediate action required: invest in retention programs, conduct exit interviews, and review compensation structure.</div>
  {% elif churn_rate > 10 %}
  <div class="insight warning"><strong>⚠️ Watch:</strong> Your churn rate of {{ churn_rate }}% is at industry average. Focus on employee engagement and career development.</div>
  {% else %}
  <div class="insight success"><strong>✅ Healthy:</strong> Your churn rate of {{ churn_rate }}% is below industry average. Continue current retention strategies.</div>
  {% endif %}
  
  {% if kpis.total_employees > 0 and kpis.assessments < kpis.total_employees * 0.5 %}
  <div class="insight"><strong>📊 Data Gap:</strong> Only {{ kpis.assessments }} self-assessments out of {{ kpis.total_employees }} employees. Encourage participation.</div>
  {% endif %}
  
  {% if kpis.interventions == 0 and kpis.at_risk > 0 %}
  <div class="insight danger"><strong>🎯 Action Needed:</strong> {{ kpis.at_risk }} at-risk employees but no interventions logged. Start retention programs.</div>
  {% endif %}
</div>

<div class="footer">ChurnSense Executive Intelligence • Confidential — For Internal Use Only</div>

</body></html>
'''

with open('templates/hr_types/print_executive.html', 'w') as f: f.write(executive)
print("✅ print_executive.html")

print("\n" + "="*60)
print("✅ ALL 5 REMAINING PRINT TEMPLATES CREATED")
print("="*60)
print("\nNow ALL 6 reports have print versions with dark theme!")
