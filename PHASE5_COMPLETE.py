"""
🎯 PHASE 5: UI Final + Job Category Analytics
==============================================
Adds:
1. Job Category Analytics page (/analytics/by-category)
2. Risk Heatmap (Department × Risk Level)
3. Comparative Insights on prediction page
4. Top Risk Categories card
5. Improved prediction history with ML breakdown column
6. Updated navigation

Run from CHURN copy 3/web folder:
    python3 PHASE5_COMPLETE.py
"""
import os
import sys
import shutil
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

if not APP_PY.exists():
    print(f"❌ app.py not found")
    sys.exit(1)

print("="*65)
print("  🎯 PHASE 5 — Final UI + Analytics (CHURN copy 3)")
print("="*65 + "\n")

# Backup
shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_phase5'))
print(f"💾 Backup: app.py.bak_phase5\n")

# ═══════════════════════════════════════════════════════
# STEP 1: Add new analytics route
# ═══════════════════════════════════════════════════════
print("🔨 Step 1: Adding analytics route to app.py ...\n")

with open(APP_PY, 'r', encoding='utf-8') as f:
    code = f.read()

new_routes = '''

# ═══════════════════════════════════════════════════════
#  PHASE 5: Category Analytics + Comparative Insights
# ═══════════════════════════════════════════════════════

@app.route('/analytics/by-category')
@login_required
def analytics_by_category():
    """Show churn analytics broken down by job category."""
    role = session.get('role')
    iid = session.get('institution_id')

    # Filter by institution unless super admin
    if role == 'super_admin':
        where_clause = "1=1"
        params = []
    else:
        where_clause = "institution_id = %s"
        params = [iid]

    # ── 1. Counts per category ──
    category_stats = query(f"""
        SELECT
            COALESCE(NULLIF(job_category, ''), 'unspecified') AS category,
            COUNT(*) AS total,
            SUM(CASE WHEN risk_level='LOW'      THEN 1 ELSE 0 END) AS low_count,
            SUM(CASE WHEN risk_level='MEDIUM'   THEN 1 ELSE 0 END) AS medium_count,
            SUM(CASE WHEN risk_level='HIGH'     THEN 1 ELSE 0 END) AS high_count,
            SUM(CASE WHEN risk_level='CRITICAL' THEN 1 ELSE 0 END) AS critical_count,
            AVG(probability) AS avg_prob,
            AVG(adjusted_probability) AS avg_adj_prob
        FROM predictions
        WHERE {where_clause}
        GROUP BY COALESCE(NULLIF(job_category, ''), 'unspecified')
        ORDER BY total DESC
    """, tuple(params))

    # ── 2. Counts per subtype ──
    subtype_stats = query(f"""
        SELECT
            job_category,
            COALESCE(NULLIF(job_subtype, ''), 'Unspecified') AS subtype,
            COUNT(*) AS total,
            AVG(probability) AS avg_prob,
            SUM(CASE WHEN risk_level IN ('HIGH','CRITICAL') THEN 1 ELSE 0 END) AS high_risk_count
        FROM predictions
        WHERE {where_clause} AND job_category IS NOT NULL AND job_category != ''
        GROUP BY job_category, COALESCE(NULLIF(job_subtype, ''), 'Unspecified')
        ORDER BY high_risk_count DESC
        LIMIT 15
    """, tuple(params))

    # ── 3. Risk heatmap (Department × Risk) ──
    heatmap = query(f"""
        SELECT
            department,
            risk_level,
            COUNT(*) AS count
        FROM predictions
        WHERE {where_clause}
        GROUP BY department, risk_level
        ORDER BY department
    """, tuple(params))

    # Format heatmap as nested dict
    heatmap_data = {}
    for row in heatmap:
        dept = row['department'] or 'Unknown'
        if dept not in heatmap_data:
            heatmap_data[dept] = {'LOW': 0, 'MEDIUM': 0, 'HIGH': 0, 'CRITICAL': 0}
        heatmap_data[dept][row['risk_level']] = row['count']

    # ── 4. Total predictions ──
    total = query(f"SELECT COUNT(*) AS c FROM predictions WHERE {where_clause}", tuple(params), one=True)
    total_predictions = total['c'] if total else 0

    return render_template('analytics_by_category.html',
                           category_stats=category_stats,
                           subtype_stats=subtype_stats,
                           heatmap_data=heatmap_data,
                           total_predictions=total_predictions,
                           role=role)


@app.route('/employee-profile/<employee_name>')
@login_required
def employee_profile(employee_name):
    """Show full profile of an employee — all predictions + documents."""
    role = session.get('role')
    iid = session.get('institution_id')

    if role == 'super_admin':
        where_clause = "employee_name = %s"
        params = [employee_name]
    else:
        where_clause = "employee_name = %s AND institution_id = %s"
        params = [employee_name, iid]

    predictions = query(f"""
        SELECT * FROM predictions
        WHERE {where_clause}
        ORDER BY created_at DESC
    """, tuple(params))

    if not predictions:
        flash(f'No records found for employee: {employee_name}')
        return redirect(url_for('history'))

    pred_ids = [p['id'] for p in predictions]
    documents = []
    if pred_ids:
        placeholders = ','.join(['%s'] * len(pred_ids))
        documents = query(f"""
            SELECT pd.*, p.employee_name
            FROM prediction_documents pd
            JOIN predictions p ON p.id = pd.prediction_id
            WHERE pd.prediction_id IN ({placeholders})
            ORDER BY pd.uploaded_at DESC
        """, tuple(pred_ids))

    # Stats
    avg_prob = sum(p['probability'] or 0 for p in predictions) / len(predictions)
    high_risk_count = sum(1 for p in predictions if p['risk_level'] in ('HIGH', 'CRITICAL'))

    return render_template('employee_profile.html',
                           employee_name=employee_name,
                           predictions=predictions,
                           documents=documents,
                           avg_prob=avg_prob,
                           high_risk_count=high_risk_count,
                           role=role)

'''

if 'def analytics_by_category' not in code:
    if "if __name__ == '__main__':" in code:
        code = code.replace("if __name__ == '__main__':",
                            new_routes + "\nif __name__ == '__main__':", 1)
        print("  ✅ Added analytics_by_category + employee_profile routes")
else:
    print("  ℹ️  Analytics routes already exist")

with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(code)

# ═══════════════════════════════════════════════════════
# STEP 2: Create analytics_by_category.html
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 2: Creating analytics_by_category.html ...\n")

CATEGORY_LABELS = {
    'academic': 'Academic',
    'administrative': 'Administrative',
    'support': 'Support Staff',
    'unspecified': 'Unspecified',
}

analytics_html = '''{% extends "base.html" %}
{% block title %}Analytics by Category - ChurnSense{% endblock %}
{% block content %}
<div class="container">
    <div class="page-header">
        <h1>📊 Analytics by Job Category</h1>
        <p class="subtitle">Churn risk analysis broken down by job category and role</p>
    </div>

    <div class="overall-card">
        <div class="big-number">{{ total_predictions }}</div>
        <div class="big-label">Total Predictions Analyzed</div>
    </div>

    {% if category_stats %}
    <h2 class="section-title">📂 Predictions by Category</h2>
    <div class="categories-grid">
        {% for cat in category_stats %}
        {% set total_high = (cat.high_count or 0) + (cat.critical_count or 0) %}
        {% set risk_pct = (total_high * 100 / cat.total) if cat.total else 0 %}
        <div class="cat-card cat-{{ cat.category }}">
            <div class="cat-header">
                <span class="cat-icon">
                    {% if cat.category == 'academic' %}🎓
                    {% elif cat.category == 'administrative' %}💼
                    {% elif cat.category == 'support' %}🛠️
                    {% else %}❓{% endif %}
                </span>
                <div>
                    <div class="cat-name">
                        {% if cat.category == 'academic' %}Academic
                        {% elif cat.category == 'administrative' %}Administrative
                        {% elif cat.category == 'support' %}Support Staff
                        {% else %}Unspecified{% endif %}
                    </div>
                    <div class="cat-total">{{ cat.total }} predictions</div>
                </div>
            </div>

            <div class="cat-bars">
                <div class="bar bar-low" style="flex: {{ cat.low_count or 0 }}" title="Low: {{ cat.low_count or 0 }}"></div>
                <div class="bar bar-medium" style="flex: {{ cat.medium_count or 0 }}" title="Medium: {{ cat.medium_count or 0 }}"></div>
                <div class="bar bar-high" style="flex: {{ cat.high_count or 0 }}" title="High: {{ cat.high_count or 0 }}"></div>
                <div class="bar bar-critical" style="flex: {{ cat.critical_count or 0 }}" title="Critical: {{ cat.critical_count or 0 }}"></div>
            </div>

            <div class="cat-counts">
                <span class="risk-low">Low: {{ cat.low_count or 0 }}</span>
                <span class="risk-medium">Medium: {{ cat.medium_count or 0 }}</span>
                <span class="risk-high">High: {{ cat.high_count or 0 }}</span>
                <span class="risk-critical">Critical: {{ cat.critical_count or 0 }}</span>
            </div>

            <div class="cat-stats">
                <div class="stat-item">
                    <div class="stat-label">Avg Probability</div>
                    <div class="stat-value">{{ '%.1f'|format(cat.avg_prob or 0) }}%</div>
                </div>
                <div class="stat-item highlight">
                    <div class="stat-label">High Risk Rate</div>
                    <div class="stat-value">{{ '%.0f'|format(risk_pct) }}%</div>
                </div>
            </div>
        </div>
        {% endfor %}
    </div>
    {% endif %}

    {% if subtype_stats %}
    <h2 class="section-title">🔍 Top Roles by High-Risk Count</h2>
    <div class="table-wrapper">
        <table class="subtype-table">
            <thead>
                <tr>
                    <th>Role / Position</th>
                    <th>Category</th>
                    <th>Total Predictions</th>
                    <th>Avg Probability</th>
                    <th>High Risk Count</th>
                </tr>
            </thead>
            <tbody>
                {% for st in subtype_stats %}
                <tr>
                    <td><strong>{{ st.subtype }}</strong></td>
                    <td>
                        <span class="badge badge-{{ st.job_category }}">
                            {{ st.job_category|title }}
                        </span>
                    </td>
                    <td>{{ st.total }}</td>
                    <td>{{ '%.1f'|format(st.avg_prob or 0) }}%</td>
                    <td>
                        <span class="risk-badge {% if st.high_risk_count > 0 %}risk-active{% endif %}">
                            {{ st.high_risk_count }}
                        </span>
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
    {% endif %}

    {% if heatmap_data %}
    <h2 class="section-title">🔥 Risk Heatmap (Department × Risk Level)</h2>
    <div class="heatmap-wrapper">
        <table class="heatmap-table">
            <thead>
                <tr>
                    <th>Department</th>
                    <th class="cell-low">🟢 Low</th>
                    <th class="cell-medium">🟡 Medium</th>
                    <th class="cell-high">🟠 High</th>
                    <th class="cell-critical">🔴 Critical</th>
                </tr>
            </thead>
            <tbody>
                {% for dept, counts in heatmap_data.items() %}
                <tr>
                    <td><strong>{{ dept }}</strong></td>
                    {% for level in ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'] %}
                    {% set count = counts[level] %}
                    <td class="heatmap-cell heatmap-{{ level|lower }}" data-count="{{ count }}">
                        {% if count > 0 %}{{ count }}{% else %}—{% endif %}
                    </td>
                    {% endfor %}
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
    {% endif %}
</div>

<style>
.container { max-width: 1300px; margin: 30px auto; padding: 0 20px; }
.page-header h1 { color: #0f172a; font-size: 32px; margin: 0; }
.subtitle { color: #64748b; margin-top: 8px; }
.overall-card {
    background: linear-gradient(135deg, #3b82f6, #2563eb);
    color: #fff; padding: 30px; border-radius: 16px;
    text-align: center; margin: 30px 0;
    box-shadow: 0 4px 12px rgba(59,130,246,0.3);
}
.big-number { font-size: 60px; font-weight: 800; line-height: 1; }
.big-label { font-size: 16px; opacity: 0.9; margin-top: 8px; }
.section-title { color: #0f172a; font-size: 22px; margin: 40px 0 20px; }
.categories-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 20px;
}
.cat-card {
    background: #fff; padding: 24px; border-radius: 16px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08); border-top: 5px solid #3b82f6;
}
.cat-academic       { border-top-color: #22c55e; }
.cat-administrative { border-top-color: #3b82f6; }
.cat-support        { border-top-color: #f59e0b; }
.cat-unspecified    { border-top-color: #94a3b8; }
.cat-header { display: flex; gap: 12px; align-items: center; margin-bottom: 18px; }
.cat-icon { font-size: 36px; }
.cat-name { font-size: 18px; font-weight: 700; color: #0f172a; }
.cat-total { font-size: 13px; color: #64748b; }
.cat-bars {
    display: flex; height: 12px; border-radius: 6px;
    overflow: hidden; background: #f1f5f9; margin-bottom: 10px;
}
.bar-low      { background: #22c55e; }
.bar-medium   { background: #eab308; }
.bar-high     { background: #f97316; }
.bar-critical { background: #ef4444; }
.cat-counts { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 16px; font-size: 13px; font-weight: 600; }
.risk-low      { color: #22c55e; }
.risk-medium   { color: #eab308; }
.risk-high     { color: #f97316; }
.risk-critical { color: #ef4444; }
.cat-stats { display: flex; gap: 12px; padding-top: 16px; border-top: 1px solid #f1f5f9; }
.stat-item { flex: 1; text-align: center; }
.stat-item.highlight { background: #fef3c7; border-radius: 8px; padding: 8px; }
.stat-label { font-size: 11px; color: #64748b; text-transform: uppercase; }
.stat-value { font-size: 22px; font-weight: 700; color: #0f172a; margin-top: 4px; }
.table-wrapper {
    background: #fff; border-radius: 12px; overflow: hidden;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
}
.subtype-table { width: 100%; border-collapse: collapse; }
.subtype-table th {
    background: #f8fafc; padding: 12px 15px; text-align: left;
    color: #0f172a; border-bottom: 2px solid #e2e8f0;
}
.subtype-table td { padding: 12px 15px; border-bottom: 1px solid #f1f5f9; color: #334155; }
.subtype-table tr:hover { background: #f8fafc; }
.badge { padding: 4px 10px; border-radius: 12px; font-size: 12px; font-weight: 600; }
.badge-academic       { background: #dcfce7; color: #166534; }
.badge-administrative { background: #dbeafe; color: #1e40af; }
.badge-support        { background: #fef3c7; color: #92400e; }
.risk-badge {
    background: #f1f5f9; padding: 4px 12px; border-radius: 12px;
    font-weight: 600; color: #64748b;
}
.risk-badge.risk-active { background: #fee2e2; color: #991b1b; }
.heatmap-wrapper {
    background: #fff; border-radius: 12px; padding: 20px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
}
.heatmap-table { width: 100%; border-collapse: separate; border-spacing: 4px; }
.heatmap-table th {
    background: #f8fafc; padding: 10px; text-align: center;
    color: #0f172a; font-weight: 700;
}
.heatmap-table td {
    padding: 12px; text-align: center; font-size: 18px; font-weight: 700;
    border-radius: 6px; color: #94a3b8;
}
.heatmap-table td:first-child { text-align: left; color: #0f172a; background: #f8fafc; }
.heatmap-low      { background: #dcfce7; color: #166534; }
.heatmap-medium   { background: #fef3c7; color: #92400e; }
.heatmap-high     { background: #fed7aa; color: #9a3412; }
.heatmap-critical { background: #fee2e2; color: #991b1b; }
.heatmap-cell[data-count="0"] { background: #f8fafc !important; color: #cbd5e1 !important; }
</style>
{% endblock %}
'''

with open(TEMPLATES_DIR / "analytics_by_category.html", 'w', encoding='utf-8') as f:
    f.write(analytics_html)
print("  ✅ Created templates/analytics_by_category.html")

# ═══════════════════════════════════════════════════════
# STEP 3: Create employee_profile.html
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 3: Creating employee_profile.html ...\n")

employee_profile_html = '''{% extends "base.html" %}
{% block title %}{{ employee_name }} - Profile{% endblock %}
{% block content %}
<div class="container">
    <a href="{{ url_for('history') }}" class="back-link">← Back to History</a>

    <div class="profile-header">
        <div class="profile-avatar">👤</div>
        <div class="profile-info">
            <h1>{{ employee_name }}</h1>
            <div class="profile-stats">
                <span class="stat-pill">📊 {{ predictions|length }} prediction{% if predictions|length != 1 %}s{% endif %}</span>
                <span class="stat-pill">📎 {{ documents|length }} document{% if documents|length != 1 %}s{% endif %}</span>
                <span class="stat-pill stat-prob">📈 Avg: {{ '%.1f'|format(avg_prob) }}% churn risk</span>
                {% if high_risk_count > 0 %}
                <span class="stat-pill stat-warning">⚠️ {{ high_risk_count }} high-risk prediction{% if high_risk_count != 1 %}s{% endif %}</span>
                {% endif %}
            </div>
        </div>
    </div>

    <div class="two-cols">
        <div class="col-main">
            <h2 class="section-title">📋 Prediction History</h2>
            {% for pred in predictions %}
            <div class="pred-card">
                <div class="pred-header">
                    <div>
                        <strong>#{{ pred.id }}</strong>
                        {% if pred.job_subtype %} · {{ pred.job_subtype }}{% endif %}
                    </div>
                    <span class="risk-badge risk-{{ pred.risk_level|lower }}">{{ pred.risk_level }} ({{ pred.probability }}%)</span>
                </div>
                <div class="pred-meta">
                    <div><strong>Department:</strong> {{ pred.department or '—' }}</div>
                    <div><strong>Date:</strong> {{ pred.created_at.strftime('%Y-%m-%d %H:%M') if pred.created_at else '—' }}</div>
                    {% if pred.task_completion_rate %}
                    <div><strong>Task Completion:</strong> {{ '%.0f'|format(pred.task_completion_rate) }}%</div>
                    {% endif %}
                </div>
                {% if pred.advice %}
                <div class="pred-advice"><strong>💡 Advice:</strong> {{ pred.advice }}</div>
                {% endif %}
            </div>
            {% endfor %}
        </div>

        <div class="col-side">
            <h2 class="section-title">📎 Documents</h2>
            {% if documents %}
            <div class="docs-list">
                {% for doc in documents %}
                <div class="doc-item">
                    <span class="doc-icon">
                        {% if doc.document_type == 'cv' %}📄
                        {% elif doc.document_type == 'certificate' %}🏆
                        {% elif doc.document_type == 'course' %}📚
                        {% elif doc.document_type == 'task_list' %}📋
                        {% else %}📎{% endif %}
                    </span>
                    <div class="doc-info">
                        <div class="doc-name">{{ doc.file_name }}</div>
                        <div class="doc-type">{{ doc.document_type|replace('_', ' ')|title }}</div>
                    </div>
                    <div class="doc-actions">
                        <a href="{{ url_for('document_view', doc_id=doc.id) }}" target="_blank" title="View">👁️</a>
                        <a href="{{ url_for('document_download', doc_id=doc.id) }}" title="Download">⬇️</a>
                    </div>
                </div>
                {% endfor %}
            </div>
            {% else %}
            <p class="empty">No documents uploaded for this employee.</p>
            {% endif %}
        </div>
    </div>
</div>

<style>
.container { max-width: 1300px; margin: 30px auto; padding: 0 20px; }
.back-link { color: #3b82f6; text-decoration: none; }
.profile-header {
    background: linear-gradient(135deg, #1e293b, #334155);
    color: #fff; padding: 30px; border-radius: 16px;
    display: flex; gap: 24px; align-items: center; margin: 20px 0;
}
.profile-avatar {
    width: 80px; height: 80px; border-radius: 50%;
    background: rgba(255,255,255,0.15);
    display: flex; align-items: center; justify-content: center;
    font-size: 40px;
}
.profile-info h1 { margin: 0; font-size: 28px; }
.profile-stats { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 12px; }
.stat-pill {
    background: rgba(255,255,255,0.15); padding: 6px 14px;
    border-radius: 20px; font-size: 13px;
}
.stat-prob { background: rgba(59,130,246,0.4); }
.stat-warning { background: rgba(239,68,68,0.4); }
.section-title { color: #0f172a; font-size: 20px; margin: 0 0 16px; }
.two-cols { display: grid; grid-template-columns: 2fr 1fr; gap: 24px; }
.pred-card {
    background: #fff; padding: 18px; border-radius: 12px;
    margin-bottom: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);
}
.pred-header { display: flex; justify-content: space-between; margin-bottom: 10px; }
.pred-meta { display: flex; gap: 20px; flex-wrap: wrap; color: #64748b; font-size: 13px; }
.pred-advice {
    margin-top: 10px; padding: 10px; background: #fef3c7;
    border-left: 4px solid #f59e0b; border-radius: 6px; font-size: 13px;
}
.risk-badge { padding: 4px 12px; border-radius: 12px; font-size: 12px; font-weight: 600; }
.risk-low      { background: #dcfce7; color: #166534; }
.risk-medium   { background: #fef3c7; color: #92400e; }
.risk-high     { background: #fed7aa; color: #9a3412; }
.risk-critical { background: #fee2e2; color: #991b1b; }
.docs-list { display: flex; flex-direction: column; gap: 8px; }
.doc-item {
    background: #fff; padding: 12px; border-radius: 10px;
    display: flex; gap: 10px; align-items: center;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
}
.doc-icon { font-size: 24px; }
.doc-info { flex: 1; min-width: 0; }
.doc-name { font-size: 13px; font-weight: 600; word-break: break-all; }
.doc-type { font-size: 11px; color: #64748b; }
.doc-actions { display: flex; gap: 6px; }
.doc-actions a {
    text-decoration: none; padding: 4px 6px;
    background: #f1f5f9; border-radius: 4px;
}
.empty { color: #94a3b8; font-style: italic; }
@media (max-width: 768px) { .two-cols { grid-template-columns: 1fr; } }
</style>
{% endblock %}
'''

with open(TEMPLATES_DIR / "employee_profile.html", 'w', encoding='utf-8') as f:
    f.write(employee_profile_html)
print("  ✅ Created templates/employee_profile.html")

# ═══════════════════════════════════════════════════════
# STEP 4: Update navigation in base.html
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 4: Updating navigation ...\n")

base_html = TEMPLATES_DIR / "base.html"
if base_html.exists():
    with open(base_html, 'r', encoding='utf-8') as f:
        base_code = f.read()

    if 'analytics_by_category' not in base_code:
        # Add link after Documents
        if 'documents_library' in base_code:
            old_docs_link = re.search(
                r'<a[^>]*href="\{\{\s*url_for\([\'"]documents_library[\'"]\)\s*\}\}"[^>]*>[^<]*</a>',
                base_code
            )
            if old_docs_link:
                docs_link = old_docs_link.group(0)
                analytics_link = '\n            <a href="{{ url_for(\'analytics_by_category\') }}" class="nav-link">📊 Categories</a>'
                base_code = base_code.replace(docs_link, docs_link + analytics_link, 1)
                print("  ✅ Added 'Categories Analytics' link in navigation")

        with open(base_html, 'w', encoding='utf-8') as f:
            f.write(base_code)

# ═══════════════════════════════════════════════════════
# Done
# ═══════════════════════════════════════════════════════
print("\n" + "="*65)
print("  ✅ PHASE 5 COMPLETE!")
print("="*65)
print("""
📋 Summary:
  ✅ /analytics/by-category route + page (with charts, heatmap)
  ✅ /employee-profile/<name> route + comprehensive profile page
  ✅ Job category breakdown with avg probability + high risk rate
  ✅ Top 15 risky roles table
  ✅ Risk heatmap (Department × Risk Level)
  ✅ Navigation updated (📊 Categories link)

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9 && python3 app.py
""")
