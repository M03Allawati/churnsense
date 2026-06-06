"""
═══════════════════════════════════════════════════
6 HTML REPORT TEMPLATES
═══════════════════════════════════════════════════
Beautiful, print-ready report pages with Chart.js
"""
import os
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
os.makedirs('templates/hr_types', exist_ok=True)

print("="*60)
print("Creating 6 HTML Report Templates ...")
print("="*60)

# Common report styling + print CSS
REPORT_BASE_CSS = """
<style>
.rep-header { background: linear-gradient(135deg, #8b5cf615, transparent); border: 1px solid #8b5cf640; border-radius: 14px; padding: 1.5rem 2rem; margin-bottom: 1.5rem; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 1rem; }
.rep-header h1 { margin: 0 0 .3rem 0; font-size: 1.5rem; color: #8b5cf6; }
.rep-header .subtitle { font-size: .85rem; opacity: .8; }
.rep-header .meta { font-size: .75rem; opacity: .65; margin-top: .5rem; }
.rep-actions { display: flex; gap: .5rem; }
.rep-btn { background: #8b5cf6; color: white; border: none; padding: .55rem 1.2rem; border-radius: 8px; cursor: pointer; font-weight: 600; text-decoration: none; font-size: .85rem; }
.rep-btn:hover { background: #7c3aed; }
.rep-btn-secondary { background: var(--s2); color: var(--text); border: 1px solid var(--bd); }
.rep-kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 1rem; margin-bottom: 1.5rem; }
.rep-kpi { background: var(--s2); border: 1px solid var(--bd); border-radius: 12px; padding: 1.1rem 1.3rem; }
.rep-kpi-label { font-size: .68rem; opacity: .6; letter-spacing: 1px; text-transform: uppercase; margin-bottom: .3rem; }
.rep-kpi-value { font-size: 1.9rem; font-weight: 700; color: #8b5cf6; }
.rep-kpi-sub { font-size: .73rem; opacity: .65; margin-top: .15rem; }
.rep-section { background: var(--s2); border: 1px solid var(--bd); border-radius: 12px; padding: 1.3rem; margin-bottom: 1rem; }
.rep-section h2 { margin: 0 0 .4rem 0; font-size: 1.05rem; color: #c4b5fd; }
.rep-section .section-sub { font-size: .8rem; opacity: .7; margin: 0 0 1rem 0; }
.rep-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
@media (max-width: 900px) { .rep-grid-2 { grid-template-columns: 1fr; } }
.rep-chart { position: relative; height: 280px; }
.rep-chart-lg { position: relative; height: 340px; }
.rep-table { width: 100%; border-collapse: collapse; font-size: .85rem; }
.rep-table th { text-align: left; padding: .6rem .8rem; border-bottom: 2px solid #8b5cf640; color: #c4b5fd; font-weight: 600; }
.rep-table td { padding: .55rem .8rem; border-bottom: 1px solid var(--bd); }
.rep-table tr:hover { background: var(--s); }
.rep-badge { padding: .15rem .55rem; border-radius: 99px; font-size: .7rem; font-weight: 600; }
.rep-badge.critical { background: #ef444420; color: #ef4444; }
.rep-badge.high { background: #fb923c20; color: #fb923c; }
.rep-badge.medium { background: #fcd34d20; color: #fcd34d; }
.rep-badge.low { background: #22c55e20; color: #22c55e; }
.rep-insight { background: linear-gradient(135deg, #8b5cf610, transparent); border-left: 4px solid #8b5cf6; padding: .9rem 1.2rem; border-radius: 8px; margin-bottom: .8rem; }
.rep-insight strong { color: #c4b5fd; }
.rep-footer { text-align: center; padding: 1rem; opacity: .5; font-size: .75rem; margin-top: 2rem; }

@media print {
  body { background: white !important; color: black !important; }
  .sidebar, .topbar, .rep-actions, .sb-actions, .chat-widget, .nav { display: none !important; }
  .rep-header, .rep-kpi, .rep-section { background: white !important; border: 1px solid #ddd !important; color: black !important; box-shadow: none !important; }
  .rep-kpi-value { color: #8b5cf6 !important; }
  .rep-section h2, .rep-table th { color: #6d28d9 !important; }
  .main { margin-left: 0 !important; padding: 1rem !important; }
}
</style>
"""

# Common header function
def render_header(icon, title, subtitle, institution, generated_at):
    return f'''
<div class="rep-header">
  <div>
    <h1>{icon} {title}</h1>
    <div class="subtitle">{subtitle}</div>
    <div class="meta">{{{{ institution_name }}}} • Generated: {{{{ generated_at.strftime('%B %d, %Y at %H:%M') }}}}</div>
  </div>
  <div class="rep-actions">
    <button onclick="window.print()" class="rep-btn">🖨️ Print / Save PDF</button>
    <a href="{{{{ url_for('an_reports') }}}}" class="rep-btn rep-btn-secondary">← Back</a>
  </div>
</div>
'''

# ═══════════════════════════════════════════════════
# 1. QUARTERLY CHURN REPORT
# ═══════════════════════════════════════════════════
quarterly = '''{% extends "base.html" %}
{% block head_extra %}''' + REPORT_BASE_CSS + '''{% endblock %}
{% block content %}
''' + render_header('📊', 'Quarterly Churn Report', 'Complete employee churn analysis with risk distribution and trends', '', '') + '''

<div class="rep-kpi-grid">
  <div class="rep-kpi">
    <div class="rep-kpi-label">Total Predictions</div>
    <div class="rep-kpi-value">{{ total_predictions }}</div>
    <div class="rep-kpi-sub">Analyzed employees</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">At-Risk (High+Critical)</div>
    <div class="rep-kpi-value" style="color:#ef4444;">{{ total_at_risk }}</div>
    <div class="rep-kpi-sub">{{ ((total_at_risk/total_predictions*100)|round(1)) if total_predictions else 0 }}% of total</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">Critical Risk</div>
    <div class="rep-kpi-value" style="color:#ef4444;">{{ risk_dist.critical or 0 }}</div>
    <div class="rep-kpi-sub">Need immediate action</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">Low Risk</div>
    <div class="rep-kpi-value" style="color:#22c55e;">{{ risk_dist.low or 0 }}</div>
    <div class="rep-kpi-sub">Stable employees</div>
  </div>
</div>

<div class="rep-grid-2">
  <div class="rep-section">
    <h2>🎯 Risk Distribution</h2>
    <p class="section-sub">Breakdown of employees by risk category</p>
    <div class="rep-chart">
      <canvas id="riskPieChart"></canvas>
    </div>
  </div>
  <div class="rep-section">
    <h2>🏛️ At-Risk by Department</h2>
    <p class="section-sub">Total vs at-risk employees per department</p>
    <div class="rep-chart">
      <canvas id="deptBarChart"></canvas>
    </div>
  </div>
</div>

<div class="rep-section">
  <h2>📈 6-Month Prediction Trend</h2>
  <p class="section-sub">Total predictions and high-risk cases over time</p>
  <div class="rep-chart-lg">
    <canvas id="trendChart"></canvas>
  </div>
</div>

<div class="rep-section">
  <h2>⚠️ Top 10 At-Risk Employees</h2>
  <p class="section-sub">Employees with highest churn probability — priority for intervention</p>
  {% if top_risk %}
  <table class="rep-table">
    <thead>
      <tr>
        <th>#</th>
        <th>Employee</th>
        <th>Department</th>
        <th>Risk Level</th>
        <th>Probability</th>
        <th>Predicted On</th>
      </tr>
    </thead>
    <tbody>
      {% for r in top_risk %}
      <tr>
        <td>{{ loop.index }}</td>
        <td><strong>{{ r.employee_name or '—' }}</strong></td>
        <td>{{ r.department or '—' }}</td>
        <td><span class="rep-badge {{ r.risk_level }}">{{ r.risk_level|upper if r.risk_level else 'N/A' }}</span></td>
        <td><strong>{{ "%.1f"|format((r.probability or 0)*100) }}%</strong></td>
        <td>{{ r.created_at.strftime('%Y-%m-%d') if r.created_at else '—' }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  {% else %}
  <p style="text-align:center;opacity:.6;padding:1.5rem;">No predictions yet. Run predictions to populate this report.</p>
  {% endif %}
</div>

<div class="rep-section">
  <h2>💡 Executive Summary</h2>
  <div class="rep-insight">
    <strong>Overall Health:</strong> Out of {{ total_predictions }} analyzed employees, {{ total_at_risk }} ({{ ((total_at_risk/total_predictions*100)|round(1)) if total_predictions else 0 }}%) are at high or critical risk.
  </div>
  {% if (risk_dist.critical or 0) > 0 %}
  <div class="rep-insight" style="border-left-color:#ef4444;">
    <strong>Urgent Attention:</strong> {{ risk_dist.critical or 0 }} employees are in critical risk — recommend immediate 1-on-1 meetings.
  </div>
  {% endif %}
  {% if dept_data and dept_data|length > 0 %}
  <div class="rep-insight">
    <strong>Top Department:</strong> "{{ dept_data[0].dept }}" has the most predictions ({{ dept_data[0].total }}) with {{ dept_data[0].at_risk }} at-risk.
  </div>
  {% endif %}
</div>

<div class="rep-footer">
  ChurnSense Predictive Analytics Platform • Confidential
</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
const rd = {{ risk_dist|tojson }};
new Chart(document.getElementById('riskPieChart'), {
  type: 'doughnut',
  data: {
    labels: ['Critical','High','Medium','Low'],
    datasets: [{
      data: [rd.critical || 0, rd.high || 0, rd.medium || 0, rd.low || 0],
      backgroundColor: ['#ef4444','#fb923c','#fcd34d','#22c55e'],
      borderWidth: 2, borderColor: '#0f172a'
    }]
  },
  options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position:'bottom', labels:{color:'#ddd'} } } }
});

const dd = {{ dept_data|tojson }};
new Chart(document.getElementById('deptBarChart'), {
  type: 'bar',
  data: {
    labels: dd.map(d => d.dept),
    datasets: [
      { label: 'Total', data: dd.map(d => d.total), backgroundColor: '#8b5cf6', borderRadius: 6 },
      { label: 'At-Risk', data: dd.map(d => d.at_risk), backgroundColor: '#ef4444', borderRadius: 6 }
    ]
  },
  options: { responsive: true, maintainAspectRatio: false,
    plugins: { legend: {labels:{color:'#ddd'}} },
    scales: { y: { beginAtZero: true, ticks:{color:'#888'} }, x: { ticks:{color:'#888'} } }
  }
});

const tt = {{ monthly|tojson }};
new Chart(document.getElementById('trendChart'), {
  type: 'line',
  data: {
    labels: tt.map(t => t.month),
    datasets: [
      { label: 'Total Predictions', data: tt.map(t => t.total), borderColor: '#8b5cf6', backgroundColor: '#8b5cf620', tension: 0.3, fill: true },
      { label: 'At-Risk', data: tt.map(t => t.at_risk), borderColor: '#ef4444', backgroundColor: '#ef444420', tension: 0.3, fill: true }
    ]
  },
  options: { responsive: true, maintainAspectRatio: false,
    plugins: { legend: {labels:{color:'#ddd'}} },
    scales: { y: { beginAtZero: true, ticks:{color:'#888'} }, x: { ticks:{color:'#888'} } }
  }
});
</script>
{% endblock %}
'''
with open('templates/hr_types/report_quarterly_churn.html', 'w') as f: f.write(quarterly)
print("   ✅ report_quarterly_churn.html")


# ═══════════════════════════════════════════════════
# 2. WORKFORCE DEMOGRAPHICS
# ═══════════════════════════════════════════════════
workforce = '''{% extends "base.html" %}
{% block head_extra %}''' + REPORT_BASE_CSS + '''{% endblock %}
{% block content %}
''' + render_header('👥', 'Workforce Demographics', 'Comprehensive breakdown of your employee base', '', '') + '''

<div class="rep-kpi-grid">
  <div class="rep-kpi">
    <div class="rep-kpi-label">Total Employees</div>
    <div class="rep-kpi-value">{{ total_employees }}</div>
    <div class="rep-kpi-sub">Active staff</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">Gender Diversity</div>
    <div class="rep-kpi-value" style="font-size:1.4rem;">
      {{ ((gender.female or 0) / total_employees * 100)|round(0)|int if total_employees else 0 }}% F / {{ ((gender.male or 0) / total_employees * 100)|round(0)|int if total_employees else 0 }}% M
    </div>
    <div class="rep-kpi-sub">Female / Male ratio</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">Avg Tenure</div>
    <div class="rep-kpi-value">
      {% set total_t = (tenure.lt_1 or 0) + (tenure.y_1_3 or 0) + (tenure.y_3_5 or 0) + (tenure.y_5_10 or 0) + (tenure.gt_10 or 0) %}
      {% set weighted = (tenure.lt_1 or 0)*0.5 + (tenure.y_1_3 or 0)*2 + (tenure.y_3_5 or 0)*4 + (tenure.y_5_10 or 0)*7 + (tenure.gt_10 or 0)*12 %}
      {{ (weighted / total_t)|round(1) if total_t else 0 }}
    </div>
    <div class="rep-kpi-sub">Years (estimated)</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">Departments</div>
    <div class="rep-kpi-value">{{ dept_count|length }}</div>
    <div class="rep-kpi-sub">Org units</div>
  </div>
</div>

<div class="rep-grid-2">
  <div class="rep-section">
    <h2>⚧ Gender Distribution</h2>
    <div class="rep-chart">
      <canvas id="genderChart"></canvas>
    </div>
  </div>
  <div class="rep-section">
    <h2>📅 Age Distribution</h2>
    <div class="rep-chart">
      <canvas id="ageChart"></canvas>
    </div>
  </div>
</div>

<div class="rep-grid-2">
  <div class="rep-section">
    <h2>⏱️ Tenure Breakdown</h2>
    <div class="rep-chart">
      <canvas id="tenureChart"></canvas>
    </div>
  </div>
  <div class="rep-section">
    <h2>🏛️ Department Headcount (Top 10)</h2>
    <div class="rep-chart">
      <canvas id="deptChart"></canvas>
    </div>
  </div>
</div>

<div class="rep-section">
  <h2>📋 Department Details</h2>
  {% if dept_count %}
  <table class="rep-table">
    <thead>
      <tr><th>Department</th><th>Employees</th><th>% of Total</th></tr>
    </thead>
    <tbody>
    {% for d in dept_count %}
      <tr>
        <td><strong>{{ d.dept }}</strong></td>
        <td>{{ d.c }}</td>
        <td>{{ ((d.c / total_employees * 100)|round(1)) if total_employees else 0 }}%</td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
  {% else %}
  <p style="text-align:center;opacity:.6;padding:1.5rem;">No department data available.</p>
  {% endif %}
</div>

<div class="rep-footer">ChurnSense Workforce Analytics</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
const g = {{ gender|tojson }};
new Chart(document.getElementById('genderChart'), {
  type: 'pie',
  data: { labels: ['Female','Male','Other/Unspecified'], datasets: [{ data: [g.female || 0, g.male || 0, g.other || 0], backgroundColor: ['#ec4899','#3b82f6','#94a3b8'] }] },
  options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position:'bottom', labels:{color:'#ddd'} } } }
});

const a = {{ age_dist|tojson }};
new Chart(document.getElementById('ageChart'), {
  type: 'bar',
  data: { labels: ['<25','25-34','35-44','45-54','55+'], datasets: [{ data: [a.under_25 || 0, a.a25_34 || 0, a.a35_44 || 0, a.a45_54 || 0, a.over_55 || 0], backgroundColor: '#8b5cf6', borderRadius: 6 }] },
  options: { responsive: true, maintainAspectRatio: false, plugins: { legend: {display: false} }, scales: { y: { beginAtZero: true, ticks:{color:'#888'} }, x: { ticks:{color:'#888'} } } }
});

const t = {{ tenure|tojson }};
new Chart(document.getElementById('tenureChart'), {
  type: 'doughnut',
  data: { labels: ['<1 yr','1-3 yrs','3-5 yrs','5-10 yrs','10+ yrs'], datasets: [{ data: [t.lt_1 || 0, t.y_1_3 || 0, t.y_3_5 || 0, t.y_5_10 || 0, t.gt_10 || 0], backgroundColor: ['#fca5a5','#fcd34d','#86efac','#7dd3fc','#c4b5fd'], borderWidth: 2, borderColor: '#0f172a' }] },
  options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position:'bottom', labels:{color:'#ddd'} } } }
});

const dc = {{ dept_count|tojson }};
new Chart(document.getElementById('deptChart'), {
  type: 'bar', data: { labels: dc.map(d => d.dept), datasets: [{ data: dc.map(d => d.c), backgroundColor: '#8b5cf6', borderRadius: 6 }] },
  options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { legend: {display: false} }, scales: { x: { beginAtZero: true, ticks:{color:'#888'} }, y: { ticks:{color:'#888'} } } }
});
</script>
{% endblock %}
'''
with open('templates/hr_types/report_workforce.html', 'w') as f: f.write(workforce)
print("   ✅ report_workforce.html")


# ═══════════════════════════════════════════════════
# 3. ENGAGEMENT REPORT
# ═══════════════════════════════════════════════════
engagement = '''{% extends "base.html" %}
{% block head_extra %}''' + REPORT_BASE_CSS + '''{% endblock %}
{% block content %}
''' + render_header('💬', 'Employee Engagement Report', 'Self-assessment results across 6 key engagement categories', '', '') + '''

<div class="rep-kpi-grid">
  <div class="rep-kpi">
    <div class="rep-kpi-label">Total Assessments</div>
    <div class="rep-kpi-value">{{ total_assessments }}</div>
    <div class="rep-kpi-sub">Submitted</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">Avg Overall Score</div>
    <div class="rep-kpi-value">{{ "%.2f"|format(avg_scores.overall or 0) }}<span style="font-size:1rem;opacity:.5;">/5</span></div>
    <div class="rep-kpi-sub">Self-reported</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">Critical Risk</div>
    <div class="rep-kpi-value" style="color:#ef4444;">{{ risk_dist.critical or 0 }}</div>
    <div class="rep-kpi-sub">Need intervention</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">Low Risk</div>
    <div class="rep-kpi-value" style="color:#22c55e;">{{ risk_dist.low or 0 }}</div>
    <div class="rep-kpi-sub">Engaged employees</div>
  </div>
</div>

<div class="rep-section">
  <h2>📊 Average Scores by Category</h2>
  <p class="section-sub">Each category rated on 1-5 scale; higher is better</p>
  <div class="rep-chart-lg">
    <canvas id="categoryRadar"></canvas>
  </div>
</div>

<div class="rep-grid-2">
  <div class="rep-section">
    <h2>🎯 Risk Level Distribution</h2>
    <div class="rep-chart">
      <canvas id="riskChart"></canvas>
    </div>
  </div>
  <div class="rep-section">
    <h2>💡 Key Insights</h2>
    {% set scores = [
      ('Job Satisfaction', avg_scores.js or 0),
      ('Work-Life Balance', avg_scores.wlb or 0),
      ('Manager Relationship', avg_scores.mgr or 0),
      ('Career Growth', avg_scores.cg or 0),
      ('Compensation Fairness', avg_scores.cf or 0),
      ('Engagement', avg_scores.em or 0)
    ] %}
    {% set sorted_scores = scores|sort(attribute=1) %}
    {% if sorted_scores|length > 0 %}
    <div class="rep-insight">
      <strong>Weakest Area:</strong> {{ sorted_scores[0][0] }} ({{ "%.2f"|format(sorted_scores[0][1]) }}/5) — needs urgent attention.
    </div>
    <div class="rep-insight" style="border-left-color:#22c55e;">
      <strong>Strongest Area:</strong> {{ sorted_scores[-1][0] }} ({{ "%.2f"|format(sorted_scores[-1][1]) }}/5) — keep building on this.
    </div>
    {% endif %}
    <div class="rep-insight">
      <strong>Response Rate:</strong> {{ total_assessments }} employees completed self-assessments.
    </div>
  </div>
</div>

<div class="rep-section">
  <h2>📋 Recent Assessments</h2>
  {% if recent %}
  <table class="rep-table">
    <thead>
      <tr><th>Employee</th><th>Department</th><th>Score</th><th>Risk Level</th><th>Date</th></tr>
    </thead>
    <tbody>
    {% for r in recent %}
      <tr>
        <td><strong>{{ r.full_name or '—' }}</strong></td>
        <td>{{ r.department or '—' }}</td>
        <td>{{ "%.2f"|format(r.overall_score or 0) }}/5</td>
        <td><span class="rep-badge {{ r.risk_level }}">{{ r.risk_level|upper }}</span></td>
        <td>{{ r.created_at.strftime('%Y-%m-%d') if r.created_at else '—' }}</td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
  {% else %}
  <p style="text-align:center;opacity:.6;padding:1.5rem;">No assessments submitted yet.</p>
  {% endif %}
</div>

<div class="rep-footer">ChurnSense Engagement Analytics</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
const s = {{ avg_scores|tojson }};
new Chart(document.getElementById('categoryRadar'), {
  type: 'radar',
  data: { labels: ['Job Satisfaction','Work-Life Balance','Manager Relationship','Career Growth','Compensation Fairness','Engagement'],
    datasets: [{ label: 'Average Score', data: [s.js || 0, s.wlb || 0, s.mgr || 0, s.cg || 0, s.cf || 0, s.em || 0], backgroundColor: '#8b5cf640', borderColor: '#8b5cf6', borderWidth: 2 }] },
  options: { responsive: true, maintainAspectRatio: false,
    plugins: { legend: {labels:{color:'#ddd'}} },
    scales: { r: { min: 0, max: 5, ticks:{color:'#888', backdropColor:'transparent'}, grid:{color:'#33333366'}, pointLabels: {color:'#ddd'} } } }
});

const rd = {{ risk_dist|tojson }};
new Chart(document.getElementById('riskChart'), {
  type: 'doughnut',
  data: { labels: ['Critical','High','Medium','Low'], datasets: [{ data: [rd.critical || 0, rd.high || 0, rd.medium || 0, rd.low || 0], backgroundColor: ['#ef4444','#fb923c','#fcd34d','#22c55e'], borderWidth: 2, borderColor: '#0f172a' }] },
  options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position:'bottom', labels:{color:'#ddd'} } } }
});
</script>
{% endblock %}
'''
with open('templates/hr_types/report_engagement.html', 'w') as f: f.write(engagement)
print("   ✅ report_engagement.html")


# ═══════════════════════════════════════════════════
# 4. RETENTION PROGRAMS
# ═══════════════════════════════════════════════════
retention = '''{% extends "base.html" %}
{% block head_extra %}''' + REPORT_BASE_CSS + '''{% endblock %}
{% block content %}
''' + render_header('🎯', 'Retention Programs Report', 'Active interventions, impact metrics, and program effectiveness', '', '') + '''

<div class="rep-kpi-grid">
  <div class="rep-kpi">
    <div class="rep-kpi-label">Total Interventions</div>
    <div class="rep-kpi-value">{{ total_interventions }}</div>
    <div class="rep-kpi-sub">All-time</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">Avg Impact</div>
    <div class="rep-kpi-value" style="color:{{ '#22c55e' if avg_impact > 0 else '#ef4444' }};">
      {{ '+' if avg_impact > 0 else '' }}{{ avg_impact }}
    </div>
    <div class="rep-kpi-sub">Health score delta</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">Total Investment</div>
    <div class="rep-kpi-value">{{ "%.0f"|format(total_cost or 0) }}</div>
    <div class="rep-kpi-sub">OMR</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">Active Types</div>
    <div class="rep-kpi-value">{{ types_breakdown|length }}</div>
    <div class="rep-kpi-sub">Distinct programs</div>
  </div>
</div>

<div class="rep-section">
  <h2>📊 Intervention Types Breakdown</h2>
  <p class="section-sub">Frequency, average impact, and cost per intervention type</p>
  <div class="rep-chart-lg">
    <canvas id="typesChart"></canvas>
  </div>
</div>

<div class="rep-section">
  <h2>📋 Program Performance</h2>
  {% if types_breakdown %}
  <table class="rep-table">
    <thead>
      <tr><th>Type</th><th>Count</th><th>Avg Impact</th><th>Avg Cost (OMR)</th></tr>
    </thead>
    <tbody>
    {% for t in types_breakdown %}
      <tr>
        <td><strong>{{ t.intervention_type.replace('_', ' ').title() }}</strong></td>
        <td>{{ t.c }}</td>
        <td style="color:{{ '#22c55e' if (t.avg_impact or 0) > 0 else '#ef4444' }};">
          {{ '+' if (t.avg_impact or 0) > 0 else '' }}{{ "%.1f"|format(t.avg_impact or 0) }}
        </td>
        <td>{{ "%.2f"|format(t.avg_cost or 0) }}</td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
  {% else %}
  <p style="text-align:center;opacity:.6;padding:1.5rem;">No interventions logged yet.</p>
  {% endif %}
</div>

<div class="rep-section">
  <h2>🕐 Recent Interventions</h2>
  {% if recent %}
  <table class="rep-table">
    <thead>
      <tr><th>Type</th><th>Description</th><th>Before</th><th>After</th><th>Δ</th><th>Cost</th><th>Date</th></tr>
    </thead>
    <tbody>
    {% for r in recent %}
      <tr>
        <td><strong>{{ r.intervention_type.replace('_', ' ').title() }}</strong></td>
        <td style="max-width:240px;">{{ (r.description[:60] + '...') if r.description and r.description|length > 60 else (r.description or '—') }}</td>
        <td>{{ r.health_score_before or '—' }}</td>
        <td>{{ r.health_score_after or '—' }}</td>
        <td style="color:{{ '#22c55e' if (r.impact_delta or 0) > 0 else '#ef4444' }};font-weight:600;">
          {% if r.impact_delta %}{{ '+' if r.impact_delta > 0 else '' }}{{ r.impact_delta }}{% else %}—{% endif %}
        </td>
        <td>{{ "%.0f"|format(r.cost_estimate or 0) }}</td>
        <td>{{ r.applied_at.strftime('%Y-%m-%d') if r.applied_at else '—' }}</td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
  {% else %}
  <p style="text-align:center;opacity:.6;padding:1.5rem;">No interventions logged.</p>
  {% endif %}
</div>

<div class="rep-footer">ChurnSense Retention Analytics</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
const tb = {{ types_breakdown|tojson }};
new Chart(document.getElementById('typesChart'), {
  type: 'bar',
  data: { labels: tb.map(t => t.intervention_type.replace(/_/g,' ')),
    datasets: [{ label: 'Count', data: tb.map(t => t.c), backgroundColor: '#8b5cf6', borderRadius: 6, yAxisID: 'y' },
               { label: 'Avg Impact', data: tb.map(t => t.avg_impact || 0), type: 'line', borderColor: '#22c55e', backgroundColor: '#22c55e40', tension: 0.3, yAxisID: 'y1' }] },
  options: { responsive: true, maintainAspectRatio: false,
    plugins: { legend: {labels:{color:'#ddd'}} },
    scales: { y: { beginAtZero: true, position:'left', ticks:{color:'#888'} }, y1: { beginAtZero: true, position:'right', ticks:{color:'#22c55e'}, grid:{drawOnChartArea:false} }, x: { ticks:{color:'#888'} } } }
});
</script>
{% endblock %}
'''
with open('templates/hr_types/report_retention.html', 'w') as f: f.write(retention)
print("   ✅ report_retention.html")


# ═══════════════════════════════════════════════════
# 5. DEPARTMENT SNAPSHOT
# ═══════════════════════════════════════════════════
department = '''{% extends "base.html" %}
{% block head_extra %}''' + REPORT_BASE_CSS + '''{% endblock %}
{% block content %}
''' + render_header('🏛️', 'Department Snapshot', 'Comprehensive view of all departments with health metrics', '', '') + '''

<div class="rep-kpi-grid">
  <div class="rep-kpi">
    <div class="rep-kpi-label">Total Departments</div>
    <div class="rep-kpi-value">{{ total_departments }}</div>
    <div class="rep-kpi-sub">Org units</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">Total Employees</div>
    <div class="rep-kpi-value">{{ total_employees }}</div>
    <div class="rep-kpi-sub">All departments</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">At Risk</div>
    <div class="rep-kpi-value" style="color:#ef4444;">{{ total_at_risk }}</div>
    <div class="rep-kpi-sub">Cross-org</div>
  </div>
  <div class="rep-kpi">
    <div class="rep-kpi-label">Health Rate</div>
    <div class="rep-kpi-value" style="color:#22c55e;">
      {{ ((1 - total_at_risk/total_employees)*100)|round(1) if total_employees else 100 }}%
    </div>
    <div class="rep-kpi-sub">Stable employees</div>
  </div>
</div>

<div class="rep-section">
  <h2>📊 Department Health Comparison</h2>
  <div class="rep-chart-lg">
    <canvas id="deptHealthChart"></canvas>
  </div>
</div>

<div class="rep-section">
  <h2>📋 All Departments Detail</h2>
  {% if departments %}
  <table class="rep-table">
    <thead>
      <tr><th>Department</th><th>Code</th><th>Category</th><th>Employees</th><th>At Risk</th><th>Avg Risk Score</th><th>Health</th></tr>
    </thead>
    <tbody>
    {% for d in departments %}
      {% set risk_pct = ((d.at_risk_count or 0) / (d.employee_count or 1) * 100) if d.employee_count else 0 %}
      <tr>
        <td><strong>{{ d.name }}</strong></td>
        <td><code style="font-size:.75rem;">{{ d.code or '—' }}</code></td>
        <td>{{ (d.category or 'general')|upper }}</td>
        <td>{{ d.employee_count or 0 }}</td>
        <td style="color:{{ '#ef4444' if (d.at_risk_count or 0) > 0 else '#22c55e' }};font-weight:600;">{{ d.at_risk_count or 0 }}</td>
        <td>{{ "%.2f"|format(d.avg_risk or 0) }}</td>
        <td>
          {% if risk_pct < 20 %}<span class="rep-badge low">EXCELLENT</span>
          {% elif risk_pct < 40 %}<span class="rep-badge medium">GOOD</span>
          {% elif risk_pct < 60 %}<span class="rep-badge high">CAUTION</span>
          {% else %}<span class="rep-badge critical">URGENT</span>{% endif %}
        </td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
  {% else %}
  <p style="text-align:center;opacity:.6;padding:1.5rem;">No departments configured.</p>
  {% endif %}
</div>

<div class="rep-footer">ChurnSense Department Analytics</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
const depts = {{ departments|tojson }};
new Chart(document.getElementById('deptHealthChart'), {
  type: 'bar',
  data: { labels: depts.map(d => d.name),
    datasets: [
      { label: 'Total Employees', data: depts.map(d => d.employee_count || 0), backgroundColor: '#8b5cf6', borderRadius: 6 },
      { label: 'At Risk', data: depts.map(d => d.at_risk_count || 0), backgroundColor: '#ef4444', borderRadius: 6 }
    ] },
  options: { responsive: true, maintainAspectRatio: false,
    plugins: { legend: {labels:{color:'#ddd'}} },
    scales: { y: { beginAtZero: true, ticks:{color:'#888'} }, x: { ticks:{color:'#888'} } } }
});
</script>
{% endblock %}
'''
with open('templates/hr_types/report_department.html', 'w') as f: f.write(department)
print("   ✅ report_department.html")


# ═══════════════════════════════════════════════════
# 6. EXECUTIVE DASHBOARD
# ═══════════════════════════════════════════════════
executive = '''{% extends "base.html" %}
{% block head_extra %}''' + REPORT_BASE_CSS + '''{% endblock %}
{% block content %}
''' + render_header('📈', 'Executive Dashboard', 'Strategic overview for leadership decision-making', '', '') + '''

<div class="rep-section" style="background:linear-gradient(135deg, #8b5cf615, transparent);">
  <h2 style="font-size:1.2rem;">🎯 Strategic Overview</h2>
  <p style="font-size:.9rem; line-height:1.6;">
    Your organization currently has <strong style="color:#c4b5fd;">{{ kpis.total_employees }} employees</strong> across <strong style="color:#c4b5fd;">{{ kpis.departments }} departments</strong>.
    {% if kpis.total_predictions > 0 %}
    Out of <strong>{{ kpis.total_predictions }}</strong> predictions made, <strong style="color:#ef4444;">{{ kpis.at_risk }} ({{ churn_rate }}%)</strong> employees are at high risk of leaving.
    {% endif %}
    {% if kpis.interventions > 0 %}
    Your team has implemented <strong style="color:#22c55e;">{{ kpis.interventions }} retention interventions</strong>.
    {% endif %}
  </p>
</div>

<div class="rep-kpi-grid">
  <div class="rep-kpi"><div class="rep-kpi-label">Employees</div><div class="rep-kpi-value">{{ kpis.total_employees }}</div></div>
  <div class="rep-kpi"><div class="rep-kpi-label">Departments</div><div class="rep-kpi-value">{{ kpis.departments }}</div></div>
  <div class="rep-kpi"><div class="rep-kpi-label">Predictions</div><div class="rep-kpi-value">{{ kpis.total_predictions }}</div></div>
  <div class="rep-kpi"><div class="rep-kpi-label">At Risk</div><div class="rep-kpi-value" style="color:#ef4444;">{{ kpis.at_risk }}</div></div>
  <div class="rep-kpi"><div class="rep-kpi-label">Assessments</div><div class="rep-kpi-value">{{ kpis.assessments }}</div></div>
  <div class="rep-kpi"><div class="rep-kpi-label">Interventions</div><div class="rep-kpi-value">{{ kpis.interventions }}</div></div>
  <div class="rep-kpi"><div class="rep-kpi-label">Churn Rate</div><div class="rep-kpi-value" style="color:{{ '#ef4444' if churn_rate > 20 else '#fcd34d' if churn_rate > 10 else '#22c55e' }};">{{ churn_rate }}%</div></div>
</div>

<div class="rep-grid-2">
  <div class="rep-section">
    <h2>🎯 Risk Profile</h2>
    <div class="rep-chart">
      <canvas id="riskChart"></canvas>
    </div>
  </div>
  <div class="rep-section">
    <h2>🏛️ Department Health</h2>
    <div class="rep-chart">
      <canvas id="deptChart"></canvas>
    </div>
  </div>
</div>

<div class="rep-section">
  <h2>📈 Prediction Volume Trend</h2>
  <p class="section-sub">Last 6 months of predictive analysis</p>
  <div class="rep-chart-lg">
    <canvas id="trendChart"></canvas>
  </div>
</div>

<div class="rep-section">
  <h2>💡 Strategic Recommendations</h2>
  {% if churn_rate > 20 %}
  <div class="rep-insight" style="border-left-color:#ef4444;">
    <strong>🚨 Critical:</strong> Your churn rate of {{ churn_rate }}% is significantly above the industry average (10-15%). Immediate action required: invest in retention programs, conduct exit interviews, and review compensation structure.
  </div>
  {% elif churn_rate > 10 %}
  <div class="rep-insight" style="border-left-color:#fcd34d;">
    <strong>⚠️ Watch:</strong> Your churn rate of {{ churn_rate }}% is at industry average but trending upward. Focus on employee engagement programs and career development paths.
  </div>
  {% else %}
  <div class="rep-insight" style="border-left-color:#22c55e;">
    <strong>✅ Healthy:</strong> Your churn rate of {{ churn_rate }}% is below industry average. Continue current retention strategies and benchmark practices.
  </div>
  {% endif %}
  
  {% if kpis.assessments < kpis.total_employees * 0.5 %}
  <div class="rep-insight">
    <strong>📊 Data Gap:</strong> Only {{ kpis.assessments }} self-assessments completed out of {{ kpis.total_employees }} employees. Encourage participation for better predictions.
  </div>
  {% endif %}
  
  {% if kpis.interventions == 0 and kpis.at_risk > 0 %}
  <div class="rep-insight" style="border-left-color:#ef4444;">
    <strong>🎯 Action Needed:</strong> You have {{ kpis.at_risk }} at-risk employees but no interventions logged. Time to start retention programs.
  </div>
  {% endif %}
</div>

<div class="rep-footer">
  ChurnSense Executive Intelligence • Confidential — For Internal Use Only
</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
const rd = {{ risk_dist|tojson }};
new Chart(document.getElementById('riskChart'), {
  type: 'doughnut',
  data: { labels: ['Critical','High','Medium','Low'], datasets: [{ data: [rd.critical || 0, rd.high || 0, rd.medium || 0, rd.low || 0], backgroundColor: ['#ef4444','#fb923c','#fcd34d','#22c55e'], borderWidth: 2, borderColor: '#0f172a' }] },
  options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position:'bottom', labels:{color:'#ddd'} } } }
});

const dh = {{ dept_health|tojson }};
new Chart(document.getElementById('deptChart'), {
  type: 'bar',
  data: { labels: dh.map(d => d.dept),
    datasets: [
      { label: 'Total', data: dh.map(d => d.total), backgroundColor: '#8b5cf6', borderRadius: 6 },
      { label: 'At Risk', data: dh.map(d => d.at_risk), backgroundColor: '#ef4444', borderRadius: 6 }
    ] },
  options: { responsive: true, maintainAspectRatio: false, plugins: { legend: {labels:{color:'#ddd'}} }, scales: { y: { beginAtZero: true, ticks:{color:'#888'} }, x: { ticks:{color:'#888'} } } }
});

const mt = {{ monthly_trend|tojson }};
new Chart(document.getElementById('trendChart'), {
  type: 'line',
  data: { labels: mt.map(t => t.month),
    datasets: [{ label: 'Predictions per Month', data: mt.map(t => t.c), borderColor: '#8b5cf6', backgroundColor: '#8b5cf620', tension: 0.3, fill: true }] },
  options: { responsive: true, maintainAspectRatio: false, plugins: { legend: {labels:{color:'#ddd'}} }, scales: { y: { beginAtZero: true, ticks:{color:'#888'} }, x: { ticks:{color:'#888'} } } }
});
</script>
{% endblock %}
'''
with open('templates/hr_types/report_executive.html', 'w') as f: f.write(executive)
print("   ✅ report_executive.html")

print("\n" + "="*60)
print("✅ ALL 6 HTML REPORT TEMPLATES CREATED")
print("="*60)
print("""
🚀 RESTART FLASK:
   lsof -ti:5002 | xargs kill -9 2>/dev/null
   sleep 1
   python3 app.py

🧪 THEN TEST:
   1. Login as flower (HR Analyst)
   2. Click "Reports Builder" in sidebar
   3. Click ANY of the 6 report cards
   4. See beautiful page with charts!
   5. Click "🖨️ Print / Save PDF" button to save as PDF
""")
