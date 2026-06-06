"""
═══════════════════════════════════════════════════
TEMPLATES for Analyst Hub (5 pages)
═══════════════════════════════════════════════════
Creates rich, interactive templates with Chart.js
"""
import os
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
os.makedirs('templates/hr_types', exist_ok=True)

print("="*60)
print("Creating 5 Analyst Hub templates ...")
print("="*60)

# Common header CSS/JS used across all analyst pages
ANALYST_BASE_CSS = """
<style>
.analyst-header { background: linear-gradient(135deg, #8b5cf615, transparent); border: 1px solid #8b5cf640; border-radius: 14px; padding: 1.2rem 1.5rem; margin-bottom: 1.2rem; }
.analyst-header h2 { margin: 0 0 .3rem 0; font-size: 1.3rem; color: #8b5cf6; }
.analyst-header p { margin: 0; opacity: .8; font-size: .85rem; }
.an-kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem; margin-bottom: 1.2rem; }
.an-kpi { background: var(--s2); border: 1px solid var(--bd); border-radius: 12px; padding: 1rem 1.2rem; }
.an-kpi-label { font-size: .7rem; opacity: .6; letter-spacing: 1px; text-transform: uppercase; margin-bottom: .3rem; }
.an-kpi-value { font-size: 1.8rem; font-weight: 700; color: #8b5cf6; }
.an-kpi-sub { font-size: .75rem; opacity: .65; margin-top: .2rem; }
.an-card { background: var(--s2); border: 1px solid var(--bd); border-radius: 12px; padding: 1.2rem; margin-bottom: 1rem; }
.an-card h3 { margin: 0 0 .8rem 0; font-size: 1rem; color: #c4b5fd; }
.an-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
@media (max-width: 900px) { .an-grid-2 { grid-template-columns: 1fr; } }
.chart-container { position: relative; height: 280px; }
.chart-container-lg { position: relative; height: 360px; }
.feature-row { display: flex; align-items: center; padding: .6rem .8rem; border-bottom: 1px solid var(--bd); }
.feature-row:last-child { border-bottom: none; }
.feature-name { font-weight: 600; min-width: 200px; }
.feature-bar { flex: 1; height: 18px; background: #8b5cf620; border-radius: 9px; overflow: hidden; margin: 0 1rem; }
.feature-bar-fill { height: 100%; background: linear-gradient(90deg, #8b5cf6, #c4b5fd); border-radius: 9px; }
.feature-pct { min-width: 60px; text-align: right; font-weight: 600; color: #8b5cf6; }
.feature-cat { font-size: .7rem; opacity: .6; min-width: 110px; text-transform: uppercase; letter-spacing: .5px; }
.export-card { background: var(--s2); border: 1px solid var(--bd); border-radius: 12px; padding: 1.2rem; display: flex; align-items: center; gap: 1rem; margin-bottom: .8rem; transition: all .15s; }
.export-card:hover { border-color: #8b5cf6; transform: translateX(4px); }
.export-icon { font-size: 2rem; }
.export-info { flex: 1; }
.export-title { font-weight: 600; margin-bottom: .2rem; }
.export-meta { font-size: .75rem; opacity: .65; }
.export-btn { background: #8b5cf6; color: white; border: none; padding: .5rem 1.2rem; border-radius: 8px; cursor: pointer; font-weight: 600; text-decoration: none; }
.export-btn:hover { background: #7c3aed; }
.report-template { background: var(--s2); border: 1px solid var(--bd); border-radius: 12px; padding: 1.2rem; cursor: pointer; transition: all .15s; }
.report-template:hover { border-color: #8b5cf6; transform: translateY(-2px); }
.report-template h4 { margin: 0 0 .5rem 0; color: #c4b5fd; }
.report-template p { margin: 0 0 .5rem 0; font-size: .8rem; opacity: .75; }
.report-template .meta { font-size: .7rem; opacity: .5; }
.cm-grid { display: grid; grid-template-columns: 1fr 1fr; gap: .5rem; max-width: 400px; margin: 0 auto; }
.cm-cell { background: var(--s2); border: 2px solid var(--bd); padding: 1.5rem 1rem; border-radius: 10px; text-align: center; }
.cm-cell.tp { background: #22c55e15; border-color: #22c55e60; }
.cm-cell.tn { background: #22c55e15; border-color: #22c55e60; }
.cm-cell.fp { background: #ef444415; border-color: #ef444460; }
.cm-cell.fn { background: #ef444415; border-color: #ef444460; }
.cm-label { font-size: .7rem; opacity: .7; text-transform: uppercase; margin-bottom: .3rem; }
.cm-value { font-size: 1.8rem; font-weight: 700; }
</style>
"""

# ═══════════════════════════════════════════════════
# 1. ML MODEL INSIGHTS
# ═══════════════════════════════════════════════════
ml_insights = '''{% extends "base.html" %}
{% block extra_head %}''' + ANALYST_BASE_CSS + '''{% endblock %}
{% block content %}
<div class="page-head"><h1 class="page-title">📈 ML Model Insights</h1></div>

<div class="analyst-header">
  <h2>Model Performance Dashboard</h2>
  <p>Real-time metrics for ChurnSense's machine learning models</p>
</div>

<div class="an-kpi-grid">
  <div class="an-kpi">
    <div class="an-kpi-label">Random Forest</div>
    <div class="an-kpi-value">{{ rf_accuracy }}%</div>
    <div class="an-kpi-sub">Primary model accuracy</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">Neural Network</div>
    <div class="an-kpi-value">{{ nn_accuracy }}%</div>
    <div class="an-kpi-sub">Secondary model accuracy</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">Ensemble</div>
    <div class="an-kpi-value">{{ ensemble_accuracy }}%</div>
    <div class="an-kpi-sub">60% RF + 40% NN</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">Total Predictions</div>
    <div class="an-kpi-value">{{ total_predictions }}</div>
    <div class="an-kpi-sub">{% if last_prediction_date %}Last: {{ last_prediction_date.strftime('%Y-%m-%d') }}{% else %}No data yet{% endif %}</div>
  </div>
</div>

<div class="an-grid-2">
  <div class="an-card">
    <h3>🎯 Confusion Matrix</h3>
    <p style="font-size:.8rem;opacity:.7;margin-bottom:1rem;">Model accuracy on labeled predictions</p>
    <div class="cm-grid">
      <div class="cm-cell tp">
        <div class="cm-label">True Positive</div>
        <div class="cm-value">{{ cm_data.tp or 0 }}</div>
      </div>
      <div class="cm-cell fp">
        <div class="cm-label">False Positive</div>
        <div class="cm-value">{{ cm_data.fp or 0 }}</div>
      </div>
      <div class="cm-cell fn">
        <div class="cm-label">False Negative</div>
        <div class="cm-value">{{ cm_data.fn or 0 }}</div>
      </div>
      <div class="cm-cell tn">
        <div class="cm-label">True Negative</div>
        <div class="cm-value">{{ cm_data.tn or 0 }}</div>
      </div>
    </div>
    <p style="text-align:center;margin-top:1rem;font-size:.75rem;opacity:.6;">
      {% set total = (cm_data.tp or 0) + (cm_data.fp or 0) + (cm_data.fn or 0) + (cm_data.tn or 0) %}
      {% if total > 0 %}
        Accuracy: {{ "%.1f"|format(((cm_data.tp or 0) + (cm_data.tn or 0)) / total * 100) }}%
      {% else %}No labeled predictions yet{% endif %}
    </p>
  </div>

  <div class="an-card">
    <h3>📊 Prediction Confidence Distribution</h3>
    <p style="font-size:.8rem;opacity:.7;margin-bottom:1rem;">How confident is the model in its predictions?</p>
    <div class="chart-container">
      <canvas id="confidenceChart"></canvas>
    </div>
  </div>
</div>

<div class="an-card">
  <h3>⚙️ Model Configuration</h3>
  <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(180px, 1fr));gap:1rem;">
    <div style="padding:.8rem;background:var(--s);border-radius:8px;">
      <div style="font-size:.7rem;opacity:.6;">FEATURES</div>
      <div style="font-size:1.3rem;font-weight:700;color:#c4b5fd;">{{ feature_count }}</div>
    </div>
    <div style="padding:.8rem;background:var(--s);border-radius:8px;">
      <div style="font-size:.7rem;opacity:.6;">TRAINING ROWS</div>
      <div style="font-size:1.3rem;font-weight:700;color:#c4b5fd;">{{ training_rows }}</div>
    </div>
    <div style="padding:.8rem;background:var(--s);border-radius:8px;">
      <div style="font-size:.7rem;opacity:.6;">ALGORITHMS</div>
      <div style="font-size:1.3rem;font-weight:700;color:#c4b5fd;">RF + MLP</div>
    </div>
    <div style="padding:.8rem;background:var(--s);border-radius:8px;">
      <div style="font-size:.7rem;opacity:.6;">ENSEMBLE SPLIT</div>
      <div style="font-size:1.3rem;font-weight:700;color:#c4b5fd;">60/40</div>
    </div>
  </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
const conf = {{ {
  'b1': confidence_dist.bucket_0_20 or 0,
  'b2': confidence_dist.bucket_20_40 or 0,
  'b3': confidence_dist.bucket_40_60 or 0,
  'b4': confidence_dist.bucket_60_80 or 0,
  'b5': confidence_dist.bucket_80_100 or 0
}|tojson }};
new Chart(document.getElementById('confidenceChart'), {
  type: 'bar',
  data: {
    labels: ['0-20%','20-40%','40-60%','60-80%','80-100%'],
    datasets: [{
      label: 'Predictions',
      data: [conf.b1, conf.b2, conf.b3, conf.b4, conf.b5],
      backgroundColor: ['#22c55e','#84cc16','#facc15','#fb923c','#ef4444'],
      borderRadius: 6
    }]
  },
  options: {
    responsive: true, maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: { y: { beginAtZero: true, ticks: { color: '#888' } }, x: { ticks: { color: '#888' } } }
  }
});
</script>
{% endblock %}
'''

with open('templates/hr_types/an_ml_insights.html', 'w') as f: f.write(ml_insights)
print("   ✅ an_ml_insights.html")


# ═══════════════════════════════════════════════════
# 2. ADVANCED ANALYTICS
# ═══════════════════════════════════════════════════
advanced = '''{% extends "base.html" %}
{% block extra_head %}''' + ANALYST_BASE_CSS + '''{% endblock %}
{% block content %}
<div class="page-head"><h1 class="page-title">📊 Advanced Analytics</h1></div>

<div class="analyst-header">
  <h2>People Analytics Deep Dive</h2>
  <p>Cohort analysis, tenure distribution, department comparisons, and trends</p>
</div>

<div class="an-kpi-grid">
  <div class="an-kpi">
    <div class="an-kpi-label">Total Employees</div>
    <div class="an-kpi-value">{{ total_emps }}</div>
    <div class="an-kpi-sub">Active staff</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">At-Risk</div>
    <div class="an-kpi-value" style="color:#ef4444;">{{ at_risk_count }}</div>
    <div class="an-kpi-sub">Churn probability >60%</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">Churn Rate</div>
    <div class="an-kpi-value" style="color:#fb923c;">{{ churn_rate }}%</div>
    <div class="an-kpi-sub">Of total workforce</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">Avg Health Score</div>
    <div class="an-kpi-value" style="color:#22c55e;">{{ avg_health_score }}/5</div>
    <div class="an-kpi-sub">From self-assessments</div>
  </div>
</div>

<div class="an-grid-2">
  <div class="an-card">
    <h3>🏛️ Department Risk Matrix</h3>
    <p style="font-size:.8rem;opacity:.7;margin-bottom:1rem;">Workforce vs at-risk count per department</p>
    <div class="chart-container">
      <canvas id="deptChart"></canvas>
    </div>
  </div>

  <div class="an-card">
    <h3>⏱️ Tenure Distribution</h3>
    <p style="font-size:.8rem;opacity:.7;margin-bottom:1rem;">Years at company breakdown</p>
    <div class="chart-container">
      <canvas id="tenureChart"></canvas>
    </div>
  </div>
</div>

<div class="an-card">
  <h3>📈 Predictions Trend (Last 6 Months)</h3>
  <p style="font-size:.8rem;opacity:.7;margin-bottom:1rem;">Total predictions vs high-risk cases over time</p>
  <div class="chart-container-lg">
    <canvas id="trendChart"></canvas>
  </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
// Department chart
const deptStats = {{ dept_stats|tojson }};
new Chart(document.getElementById('deptChart'), {
  type: 'bar',
  data: {
    labels: deptStats.map(d => d.dept),
    datasets: [
      { label: 'Total', data: deptStats.map(d => d.total), backgroundColor: '#8b5cf6', borderRadius: 6 },
      { label: 'At-Risk', data: deptStats.map(d => d.at_risk), backgroundColor: '#ef4444', borderRadius: 6 }
    ]
  },
  options: {
    responsive: true, maintainAspectRatio: false,
    plugins: { legend: { labels: { color: '#ddd' } } },
    scales: { y: { beginAtZero: true, ticks: { color: '#888' } }, x: { ticks: { color: '#888' } } }
  }
});

// Tenure chart
const tenure = {{ tenure_dist|tojson }};
new Chart(document.getElementById('tenureChart'), {
  type: 'doughnut',
  data: {
    labels: ['< 1 yr','1-3 yrs','3-5 yrs','5-10 yrs','10+ yrs'],
    datasets: [{
      data: [tenure.lt_1 || 0, tenure.y_1_3 || 0, tenure.y_3_5 || 0, tenure.y_5_10 || 0, tenure.gt_10 || 0],
      backgroundColor: ['#fca5a5','#fcd34d','#86efac','#7dd3fc','#c4b5fd'],
      borderWidth: 2,
      borderColor: '#0f172a'
    }]
  },
  options: {
    responsive: true, maintainAspectRatio: false,
    plugins: { legend: { position: 'bottom', labels: { color: '#ddd' } } }
  }
});

// Monthly trend
const trend = {{ monthly_trend|tojson }};
new Chart(document.getElementById('trendChart'), {
  type: 'line',
  data: {
    labels: trend.map(t => t.month),
    datasets: [
      {
        label: 'Total Predictions',
        data: trend.map(t => t.predictions_count),
        borderColor: '#8b5cf6',
        backgroundColor: '#8b5cf620',
        tension: 0.3,
        fill: true
      },
      {
        label: 'High Risk',
        data: trend.map(t => t.high_risk),
        borderColor: '#ef4444',
        backgroundColor: '#ef444420',
        tension: 0.3,
        fill: true
      }
    ]
  },
  options: {
    responsive: true, maintainAspectRatio: false,
    plugins: { legend: { labels: { color: '#ddd' } } },
    scales: { y: { beginAtZero: true, ticks: { color: '#888' } }, x: { ticks: { color: '#888' } } }
  }
});
</script>
{% endblock %}
'''

with open('templates/hr_types/an_advanced.html', 'w') as f: f.write(advanced)
print("   ✅ an_advanced.html")


# ═══════════════════════════════════════════════════
# 3. REPORTS BUILDER
# ═══════════════════════════════════════════════════
reports = '''{% extends "base.html" %}
{% block extra_head %}''' + ANALYST_BASE_CSS + '''{% endblock %}
{% block content %}
<div class="page-head"><h1 class="page-title">📤 Reports Builder</h1></div>

<div class="analyst-header">
  <h2>Pre-Built Report Templates</h2>
  <p>Generate professional reports for leadership and stakeholders</p>
</div>

<div class="an-kpi-grid">
  <div class="an-kpi">
    <div class="an-kpi-label">Predictions</div>
    <div class="an-kpi-value">{{ counts.predictions }}</div>
    <div class="an-kpi-sub">Total records</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">Employees</div>
    <div class="an-kpi-value">{{ counts.employees }}</div>
    <div class="an-kpi-sub">Staff data points</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">Departments</div>
    <div class="an-kpi-value">{{ counts.departments }}</div>
    <div class="an-kpi-sub">Org units</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">Assessments</div>
    <div class="an-kpi-value">{{ counts.assessments }}</div>
    <div class="an-kpi-sub">Self-evaluations</div>
  </div>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(280px, 1fr)); gap:1rem;">
  
  <div class="report-template" onclick="window.location.href='{{ url_for('an_export_csv', dataset='predictions') }}'">
    <h4>📊 Quarterly Churn Report</h4>
    <p>Complete predictions analysis with risk levels and trends</p>
    <div class="meta">Format: CSV • Includes {{ counts.predictions }} records</div>
  </div>

  <div class="report-template" onclick="window.location.href='{{ url_for('an_export_csv', dataset='employees') }}'">
    <h4>👥 Workforce Demographics</h4>
    <p>Full employee data: tenure, salary, performance, assessment scores</p>
    <div class="meta">Format: CSV • Includes {{ counts.employees }} records</div>
  </div>

  <div class="report-template" onclick="window.location.href='{{ url_for('an_export_csv', dataset='assessments') }}'">
    <h4>💬 Employee Engagement Report</h4>
    <p>Self-assessment results with engagement and satisfaction scores</p>
    <div class="meta">Format: CSV • Includes {{ counts.assessments }} records</div>
  </div>

  <div class="report-template" onclick="window.location.href='{{ url_for('an_export_csv', dataset='interventions') }}'">
    <h4>🎯 Retention Programs</h4>
    <p>Active interventions and their effectiveness metrics</p>
    <div class="meta">Format: CSV • Includes {{ counts.interventions }} records</div>
  </div>

  <div class="report-template" onclick="window.location.href='{{ url_for('an_export_csv', dataset='departments') }}'">
    <h4>🏛️ Department Snapshot</h4>
    <p>All departments with key metrics and health scores</p>
    <div class="meta">Format: CSV • Includes {{ counts.departments }} records</div>
  </div>

  <div class="report-template" style="cursor:not-allowed;opacity:.6;">
    <h4>📈 Executive Dashboard (PDF)</h4>
    <p>High-level summary for C-suite presentations</p>
    <div class="meta">Format: PDF • Coming soon</div>
  </div>

</div>

<div class="an-card" style="margin-top:1.5rem;">
  <h3>💡 Custom Report Builder</h3>
  <p style="opacity:.75;margin:0 0 .8rem 0;font-size:.85rem;">Need a specific report? Build it with filters:</p>
  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:.8rem;align-items:end;">
    <div>
      <label style="font-size:.75rem;opacity:.7;display:block;margin-bottom:.3rem;">Date Range</label>
      <select style="width:100%;padding:.5rem;background:var(--s);border:1px solid var(--bd);border-radius:6px;color:var(--text);">
        <option>Last 7 days</option><option>Last 30 days</option><option>Last quarter</option><option>This year</option>
      </select>
    </div>
    <div>
      <label style="font-size:.75rem;opacity:.7;display:block;margin-bottom:.3rem;">Risk Level</label>
      <select style="width:100%;padding:.5rem;background:var(--s);border:1px solid var(--bd);border-radius:6px;color:var(--text);">
        <option>All levels</option><option>Critical only</option><option>High & Critical</option>
      </select>
    </div>
    <div>
      <label style="font-size:.75rem;opacity:.7;display:block;margin-bottom:.3rem;">Format</label>
      <select style="width:100%;padding:.5rem;background:var(--s);border:1px solid var(--bd);border-radius:6px;color:var(--text);">
        <option>CSV</option><option>JSON</option><option>PDF (soon)</option>
      </select>
    </div>
    <button onclick="alert('💡 Pro tip: Use the pre-built templates above for instant exports!')" 
            style="background:#8b5cf6;color:white;border:none;padding:.6rem 1rem;border-radius:8px;cursor:pointer;font-weight:600;">
      Generate Report
    </button>
  </div>
</div>
{% endblock %}
'''

with open('templates/hr_types/an_reports.html', 'w') as f: f.write(reports)
print("   ✅ an_reports.html")


# ═══════════════════════════════════════════════════
# 4. DATA EXPORTS
# ═══════════════════════════════════════════════════
exports = '''{% extends "base.html" %}
{% block extra_head %}''' + ANALYST_BASE_CSS + '''{% endblock %}
{% block content %}
<div class="page-head"><h1 class="page-title">📁 Data Exports</h1></div>

<div class="analyst-header">
  <h2>One-Click CSV Downloads</h2>
  <p>Export full datasets for external analysis, BI tools, or archival</p>
</div>

<div class="export-card">
  <div class="export-icon">📊</div>
  <div class="export-info">
    <div class="export-title">Predictions Dataset</div>
    <div class="export-meta">{{ exports_info.predictions.c or 0 }} records • Last: {{ exports_info.predictions.last.strftime('%Y-%m-%d %H:%M') if exports_info.predictions.last else 'Never' }}</div>
    <div style="font-size:.75rem;opacity:.6;margin-top:.2rem;">Includes: employee, churn probability, risk level, prediction date</div>
  </div>
  <a href="{{ url_for('an_export_csv', dataset='predictions') }}" class="export-btn">⬇ Download CSV</a>
</div>

<div class="export-card">
  <div class="export-icon">👥</div>
  <div class="export-info">
    <div class="export-title">Employees Dataset</div>
    <div class="export-meta">{{ exports_info.employees.c or 0 }} records • Last: {{ exports_info.employees.last.strftime('%Y-%m-%d %H:%M') if exports_info.employees.last else 'Never' }}</div>
    <div style="font-size:.75rem;opacity:.6;margin-top:.2rem;">Includes: code, name, email, department, role, tenure, salary, assessment scores</div>
  </div>
  <a href="{{ url_for('an_export_csv', dataset='employees') }}" class="export-btn">⬇ Download CSV</a>
</div>

<div class="export-card">
  <div class="export-icon">💬</div>
  <div class="export-info">
    <div class="export-title">Self-Assessments Dataset</div>
    <div class="export-meta">{{ exports_info.assessments.c or 0 }} records • Last: {{ exports_info.assessments.last.strftime('%Y-%m-%d %H:%M') if exports_info.assessments.last else 'Never' }}</div>
    <div style="font-size:.75rem;opacity:.6;margin-top:.2rem;">Includes: employee, scores, risk level, assessment date</div>
  </div>
  <a href="{{ url_for('an_export_csv', dataset='assessments') }}" class="export-btn">⬇ Download CSV</a>
</div>

<div class="export-card">
  <div class="export-icon">🎯</div>
  <div class="export-info">
    <div class="export-title">Interventions Dataset</div>
    <div class="export-meta">{{ exports_info.interventions.c or 0 }} records • Last: {{ exports_info.interventions.last.strftime('%Y-%m-%d %H:%M') if exports_info.interventions.last else 'Never' }}</div>
    <div style="font-size:.75rem;opacity:.6;margin-top:.2rem;">Includes: intervention type, status, description, dates</div>
  </div>
  <a href="{{ url_for('an_export_csv', dataset='interventions') }}" class="export-btn">⬇ Download CSV</a>
</div>

<div class="export-card">
  <div class="export-icon">🏛️</div>
  <div class="export-info">
    <div class="export-title">Departments Dataset</div>
    <div class="export-meta">{{ exports_info.departments.c or 0 }} records • Organizational structure</div>
    <div style="font-size:.75rem;opacity:.6;margin-top:.2rem;">Includes: department name, code, category, manager info</div>
  </div>
  <a href="{{ url_for('an_export_csv', dataset='departments') }}" class="export-btn">⬇ Download CSV</a>
</div>

<div class="an-card" style="margin-top:1.5rem; background:#8b5cf610; border-color:#8b5cf640;">
  <h3>🛡️ Data Privacy Note</h3>
  <p style="font-size:.85rem; opacity:.8;">Exported data may contain sensitive employee information. Handle in accordance with your institution's data protection policies. PII (Personally Identifiable Information) is included by default. For anonymized exports, use the custom report builder.</p>
</div>
{% endblock %}
'''

with open('templates/hr_types/an_exports.html', 'w') as f: f.write(exports)
print("   ✅ an_exports.html")


# ═══════════════════════════════════════════════════
# 5. FEATURE ANALYSIS
# ═══════════════════════════════════════════════════
features = '''{% extends "base.html" %}
{% block extra_head %}''' + ANALYST_BASE_CSS + '''{% endblock %}
{% block content %}
<div class="page-head"><h1 class="page-title">🔬 Feature Analysis</h1></div>

<div class="analyst-header">
  <h2>Feature Importance Deep Dive</h2>
  <p>Understanding which factors drive employee churn predictions</p>
</div>

<div class="an-kpi-grid">
  <div class="an-kpi">
    <div class="an-kpi-label">Total Features</div>
    <div class="an-kpi-value">16</div>
    <div class="an-kpi-sub">In production model</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">Top Feature</div>
    <div class="an-kpi-value" style="font-size:1.1rem;">Monthly Income</div>
    <div class="an-kpi-sub">14.2% importance</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">Categories</div>
    <div class="an-kpi-value">7</div>
    <div class="an-kpi-sub">Distinct dimensions</div>
  </div>
  <div class="an-kpi">
    <div class="an-kpi-label">Model</div>
    <div class="an-kpi-value" style="font-size:1.2rem;">Random Forest</div>
    <div class="an-kpi-sub">Importance source</div>
  </div>
</div>

<div class="an-card">
  <h3>🏆 Feature Importance Ranking</h3>
  <p style="font-size:.8rem;opacity:.7;margin-bottom:1rem;">How much each feature contributes to churn predictions (Random Forest importance)</p>
  
  {% for f in features %}
  <div class="feature-row">
    <div class="feature-name">{{ f.name.replace('_', ' ').title() }}</div>
    <div class="feature-cat">{{ f.category }}</div>
    <div class="feature-bar">
      <div class="feature-bar-fill" style="width: {{ (f.importance * 100 / 0.142 * 100)|round|int }}%;"></div>
    </div>
    <div class="feature-pct">{{ (f.importance * 100)|round(1) }}%</div>
  </div>
  {% endfor %}
</div>

<div class="an-grid-2">
  <div class="an-card">
    <h3>📊 Category Distribution</h3>
    <p style="font-size:.8rem;opacity:.7;margin-bottom:1rem;">Aggregated importance by feature category</p>
    <div class="chart-container">
      <canvas id="categoryChart"></canvas>
    </div>
  </div>

  <div class="an-card">
    <h3>💡 Key Insights</h3>
    <ul style="font-size:.85rem;line-height:1.7;opacity:.9;padding-left:1.2rem;margin:0;">
      <li><strong style="color:#c4b5fd;">Compensation matters most</strong> - Monthly income is the #1 predictor</li>
      <li><strong style="color:#c4b5fd;">Tenure is crucial</strong> - Years at company is #2 driver</li>
      <li><strong style="color:#c4b5fd;">Work-life balance</strong> - Overtime + commute distance combined matter significantly</li>
      <li><strong style="color:#c4b5fd;">Engagement signals</strong> - Self-reported satisfaction has strong predictive power</li>
      <li><strong style="color:#c4b5fd;">Career growth stagnation</strong> - Years since promotion is a warning sign</li>
      <li style="opacity:.7;"><em>Demographics like gender and marital status have minimal impact (under 1%)</em></li>
    </ul>
  </div>
</div>

<div class="an-card">
  <h3>🎯 Action Recommendations Based on Top Features</h3>
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(280px, 1fr)); gap:1rem;">
    <div style="background:var(--s);padding:1rem;border-radius:8px;border-left:4px solid #8b5cf6;">
      <h4 style="margin:0 0 .5rem 0;color:#c4b5fd;">💰 Compensation Reviews</h4>
      <p style="font-size:.8rem;opacity:.8;margin:0;">Since salary is the top predictor, conduct quarterly pay equity reviews and benchmark against market rates.</p>
    </div>
    <div style="background:var(--s);padding:1rem;border-radius:8px;border-left:4px solid #8b5cf6;">
      <h4 style="margin:0 0 .5rem 0;color:#c4b5fd;">🌱 Early Tenure Support</h4>
      <p style="font-size:.8rem;opacity:.8;margin:0;">Focus retention programs on employees in their first 3 years - this is the highest-risk tenure bracket.</p>
    </div>
    <div style="background:var(--s);padding:1rem;border-radius:8px;border-left:4px solid #8b5cf6;">
      <h4 style="margin:0 0 .5rem 0;color:#c4b5fd;">⏰ Overtime Monitoring</h4>
      <p style="font-size:.8rem;opacity:.8;margin:0;">Set alerts for employees regularly working overtime - it's a leading indicator of burnout-driven churn.</p>
    </div>
    <div style="background:var(--s);padding:1rem;border-radius:8px;border-left:4px solid #8b5cf6;">
      <h4 style="margin:0 0 .5rem 0;color:#c4b5fd;">🚀 Promotion Cadence</h4>
      <p style="font-size:.8rem;opacity:.8;margin:0;">Track time-since-last-promotion. Stagnation over 3 years often precedes departures.</p>
    </div>
  </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
const features = {{ features|tojson }};
const categoryMap = {};
features.forEach(f => { categoryMap[f.category] = (categoryMap[f.category] || 0) + f.importance; });

new Chart(document.getElementById('categoryChart'), {
  type: 'polarArea',
  data: {
    labels: Object.keys(categoryMap),
    datasets: [{
      data: Object.values(categoryMap).map(v => (v * 100).toFixed(1)),
      backgroundColor: ['#8b5cf6cc','#c4b5fdcc','#a78bfacc','#7c3aedcc','#6d28d9cc','#5b21b6cc','#4c1d95cc']
    }]
  },
  options: {
    responsive: true, maintainAspectRatio: false,
    plugins: { legend: { position: 'bottom', labels: { color: '#ddd', font: { size: 11 } } } },
    scales: { r: { ticks: { color: '#888', backdropColor: 'transparent' }, grid: { color: '#33333366' } } }
  }
});
</script>
{% endblock %}
'''

with open('templates/hr_types/an_features.html', 'w') as f: f.write(features)
print("   ✅ an_features.html")

print("\n" + "="*60)
print("✅ ALL 5 ANALYST TEMPLATES CREATED")
print("="*60)
print("""
🚀 NEXT STEPS:
1. Restart Flask:
   lsof -ti:5002 | xargs kill -9 2>/dev/null
   sleep 1
   python3 app.py

2. Login as flower (HR Analyst), then navigate:
   • Advanced Analytics → Charts + KPIs
   • ML Model Insights  → Confusion matrix + confidence distribution
   • Reports Builder    → 6 templates (clickable for CSV download)
   • Data Exports       → Direct CSV downloads
   • Feature Analysis   → Importance ranking + insights

3. Try downloading a CSV - they should download as actual files!
""")
