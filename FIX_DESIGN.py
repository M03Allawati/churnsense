"""
🎨 FIX DESIGN — Match new pages with original ChurnSense design system
=========================================================================
Updates these pages to use the dark theme + design tokens from base.html:
- documents_library.html
- prediction_documents.html
- analytics_by_category.html
- employee_profile.html
- ML breakdown UI (in index.html)

Run from CHURN copy 3/web folder:
    python3 FIX_DESIGN.py
"""
import os
import sys
import shutil
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*65)
print("  🎨 FIX DESIGN — Match ChurnSense original theme")
print("="*65 + "\n")

# ═══════════════════════════════════════════════════════
# documents_library.html
# ═══════════════════════════════════════════════════════
print("🎨 Step 1: Updating documents_library.html ...\n")

documents_library_html = '''{% extends "base.html" %}

{% block title %}Document Library - ChurnSense{% endblock %}

{% block extra_styles %}
.docs-page-head{margin-bottom:1.4rem;}
.docs-page-head h1{font-family:var(--fh);font-size:1.4rem;font-weight:700;margin-bottom:.3rem;}
.docs-page-head .sub{color:var(--muted);font-size:.83rem;}

.docs-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:.9rem;margin-bottom:1.4rem;}
.docs-stat{background:var(--s1);border:1px solid var(--bd);border-radius:var(--r);padding:1rem 1.2rem;display:flex;align-items:center;gap:.85rem;border-left:3px solid var(--ac);}
.docs-stat.s-cv      {border-left-color:#3b82f6;}
.docs-stat.s-cert    {border-left-color:#f59e0b;}
.docs-stat.s-course  {border-left-color:#22c55e;}
.docs-stat.s-task    {border-left-color:#a855f7;}
.docs-stat.s-total   {border-left-color:var(--text);}
.docs-stat-icon{font-size:1.6rem;}
.docs-stat-num{font-family:var(--fh);font-size:1.4rem;font-weight:700;color:var(--text);}
.docs-stat-lbl{font-size:.65rem;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);margin-top:.15rem;}

.docs-filter{background:var(--s1);border:1px solid var(--bd);border-radius:var(--r);padding:.85rem 1rem;display:flex;gap:.6rem;margin-bottom:1.2rem;flex-wrap:wrap;}
.docs-filter input,.docs-filter select{flex:1;min-width:160px;}

.type-badge{display:inline-flex;font-size:.62rem;font-weight:600;letter-spacing:.07em;text-transform:uppercase;padding:.17rem .55rem;border-radius:99px;}
.type-cv          {background:rgba(59,130,246,.12);color:#93c5fd;}
.type-certificate {background:rgba(245,158,11,.12);color:#fbbf24;}
.type-course      {background:rgba(34,197,94,.12);color:#4ade80;}
.type-task_list   {background:rgba(168,85,247,.12);color:#c084fc;}
.type-other       {background:var(--s2);color:var(--label);}

.file-icon{font-size:1.1rem;margin-right:.4rem;}
.file-name{color:var(--text);font-weight:500;}
.muted{color:var(--muted);font-style:italic;}

.actions-cell{white-space:nowrap;display:flex;gap:.3rem;}
.docs-empty{background:var(--s1);border:1px solid var(--bd);border-radius:var(--r);padding:3rem 1rem;text-align:center;}
.docs-empty-icon{font-size:3rem;margin-bottom:.6rem;opacity:.5;}
.docs-empty h3{font-family:var(--fh);font-size:1rem;font-weight:600;margin-bottom:.4rem;}
.docs-empty p{color:var(--muted);font-size:.83rem;margin-bottom:1.2rem;}
{% endblock %}

{% block content %}
<div class="docs-page-head">
    <h1>📚 Document Library</h1>
    <div class="sub">All uploaded documents — CVs, certificates, courses, and KPI files</div>
</div>

<div class="docs-stats">
    <div class="docs-stat s-total">
        <div class="docs-stat-icon">📁</div>
        <div>
            <div class="docs-stat-num">{{ total_docs }}</div>
            <div class="docs-stat-lbl">Total Documents</div>
        </div>
    </div>
    <div class="docs-stat s-cv">
        <div class="docs-stat-icon">📄</div>
        <div>
            <div class="docs-stat-num">{{ stats.cv or 0 }}</div>
            <div class="docs-stat-lbl">CVs / Resumes</div>
        </div>
    </div>
    <div class="docs-stat s-cert">
        <div class="docs-stat-icon">🏆</div>
        <div>
            <div class="docs-stat-num">{{ stats.certificate or 0 }}</div>
            <div class="docs-stat-lbl">Certificates</div>
        </div>
    </div>
    <div class="docs-stat s-course">
        <div class="docs-stat-icon">📚</div>
        <div>
            <div class="docs-stat-num">{{ stats.course or 0 }}</div>
            <div class="docs-stat-lbl">Courses</div>
        </div>
    </div>
    <div class="docs-stat s-task">
        <div class="docs-stat-icon">📋</div>
        <div>
            <div class="docs-stat-num">{{ stats.task_list or 0 }}</div>
            <div class="docs-stat-lbl">Tasks/KPIs</div>
        </div>
    </div>
</div>

<form method="GET" action="{{ url_for('documents_library') }}" class="docs-filter">
    <input type="text" name="search" placeholder="🔍 Search by employee or file name..." value="{{ current_search }}">
    <select name="type">
        <option value="">All Types</option>
        <option value="cv"          {% if current_type == 'cv' %}selected{% endif %}>CV / Resume</option>
        <option value="certificate" {% if current_type == 'certificate' %}selected{% endif %}>Certificates</option>
        <option value="course"      {% if current_type == 'course' %}selected{% endif %}>Course Records</option>
        <option value="task_list"   {% if current_type == 'task_list' %}selected{% endif %}>Tasks / KPIs</option>
    </select>
    <button type="submit" class="btn btn-primary">Filter</button>
    <a href="{{ url_for('documents_library') }}" class="btn btn-outline">Clear</a>
</form>

{% if documents %}
<div class="card">
    <div class="card-title">All Documents</div>
    <div class="tw">
        <table>
            <thead>
                <tr>
                    <th>File</th>
                    <th>Employee</th>
                    <th>Type</th>
                    <th>Job Role</th>
                    {% if role == 'super_admin' %}<th>Institution</th>{% endif %}
                    <th>Uploaded By</th>
                    <th>Date</th>
                    <th>Size</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody>
                {% for doc in documents %}
                <tr>
                    <td>
                        <span class="file-icon">{% if doc.document_type == 'cv' %}📄{% elif doc.document_type == 'certificate' %}🏆{% elif doc.document_type == 'course' %}📚{% elif doc.document_type == 'task_list' %}📋{% else %}📎{% endif %}</span>
                        <span class="file-name">{{ doc.file_name }}</span>
                    </td>
                    <td><strong>{{ doc.employee_name or '—' }}</strong></td>
                    <td><span class="type-badge type-{{ doc.document_type }}">{{ doc.document_type|replace('_', ' ')|title }}</span></td>
                    <td>{% if doc.job_subtype %}{{ doc.job_subtype }}{% else %}<span class="muted">—</span>{% endif %}</td>
                    {% if role == 'super_admin' %}<td>{{ doc.institution_name or '—' }}</td>{% endif %}
                    <td>{{ doc.uploader_name or '—' }}</td>
                    <td>{{ doc.uploaded_at.strftime('%Y-%m-%d %H:%M') if doc.uploaded_at else '—' }}</td>
                    <td>{% if doc.file_size %}{% if doc.file_size > 1048576 %}{{ '%.1f'|format(doc.file_size / 1048576) }} MB{% else %}{{ '%.0f'|format(doc.file_size / 1024) }} KB{% endif %}{% else %}—{% endif %}</td>
                    <td class="actions-cell">
                        <a href="{{ url_for('document_view', doc_id=doc.id) }}" target="_blank" class="btn btn-sm btn-edit" title="View">👁️</a>
                        <a href="{{ url_for('document_download', doc_id=doc.id) }}" class="btn btn-sm btn-pdf" title="Download">⬇️</a>
                        {% if role in ('super_admin', 'institution_manager', 'hr_head') %}
                        <form method="POST" action="{{ url_for('document_delete', doc_id=doc.id) }}" style="display:inline" onsubmit="return confirm('Delete this document permanently?');">
                            <button type="submit" class="btn btn-sm btn-delete" title="Delete">🗑️</button>
                        </form>
                        {% endif %}
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
{% else %}
<div class="docs-empty">
    <div class="docs-empty-icon">📂</div>
    <h3>No documents found</h3>
    <p>Documents uploaded during predictions will appear here.</p>
    <a href="{{ url_for('predict') }}" class="btn btn-primary">Make a Prediction</a>
</div>
{% endif %}
{% endblock %}
'''

with open(TEMPLATES_DIR / "documents_library.html", 'w', encoding='utf-8') as f:
    f.write(documents_library_html)
print("  ✅ documents_library.html updated to dark theme")

# ═══════════════════════════════════════════════════════
# prediction_documents.html
# ═══════════════════════════════════════════════════════
print("\n🎨 Step 2: Updating prediction_documents.html ...\n")

prediction_documents_html = '''{% extends "base.html" %}
{% block title %}Prediction Documents{% endblock %}

{% block extra_styles %}
.back-link{display:inline-flex;align-items:center;gap:.4rem;color:var(--ac);font-size:.78rem;font-weight:500;margin-bottom:1rem;}
.back-link:hover{text-decoration:underline;}

.pred-doc-head{margin-bottom:1.4rem;}
.pred-doc-head h1{font-family:var(--fh);font-size:1.4rem;font-weight:700;margin-bottom:.4rem;}
.emp-info{color:var(--muted);font-size:.85rem;display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;}
.emp-info strong{color:var(--text);}

.docs-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:1rem;}
.doc-card{background:var(--s1);border:1px solid var(--bd);border-radius:var(--r);padding:1.2rem;display:flex;flex-direction:column;gap:.85rem;border-top:3px solid var(--ac);}
.doc-card-icon{font-size:2.4rem;}
.doc-card-name{font-family:var(--fh);font-size:.88rem;font-weight:600;color:var(--text);word-break:break-all;}
.doc-card-meta{color:var(--muted);font-size:.7rem;letter-spacing:.05em;text-transform:uppercase;}
.doc-card-date{color:var(--muted);font-size:.68rem;}
.doc-card-actions{display:flex;gap:.4rem;flex-wrap:wrap;margin-top:auto;}

.empty-state{background:var(--s1);border:1px solid var(--bd);border-radius:var(--r);padding:3rem 1rem;text-align:center;}
.empty-state-icon{font-size:3rem;opacity:.5;margin-bottom:.6rem;}
.empty-state h3{font-family:var(--fh);font-size:1rem;font-weight:600;margin-bottom:.4rem;}
.empty-state p{color:var(--muted);font-size:.83rem;}
{% endblock %}

{% block content %}
<a href="{{ url_for('history') }}" class="back-link">← Back to History</a>

<div class="pred-doc-head">
    <h1>📎 Documents for Prediction #{{ prediction.id }}</h1>
    <div class="emp-info">
        <strong>{{ prediction.employee_name or 'Unnamed' }}</strong>
        {% if prediction.job_subtype %}<span>·</span><span>{{ prediction.job_subtype }}</span>{% endif %}
        <span>·</span>
        <span class="rp rp-{{ prediction.risk_level }}">{{ prediction.risk_level }}</span>
    </div>
</div>

{% if documents %}
<div class="docs-grid">
    {% for doc in documents %}
    <div class="doc-card">
        <div class="doc-card-icon">{% if doc.document_type == 'cv' %}📄{% elif doc.document_type == 'certificate' %}🏆{% elif doc.document_type == 'course' %}📚{% elif doc.document_type == 'task_list' %}📋{% else %}📎{% endif %}</div>
        <div>
            <div class="doc-card-name">{{ doc.file_name }}</div>
            <div class="doc-card-meta">{{ doc.document_type|replace('_', ' ')|title }}{% if doc.file_size %} · {% if doc.file_size > 1048576 %}{{ '%.1f'|format(doc.file_size / 1048576) }} MB{% else %}{{ '%.0f'|format(doc.file_size / 1024) }} KB{% endif %}{% endif %}</div>
            <div class="doc-card-date">{{ doc.uploaded_at.strftime('%Y-%m-%d %H:%M') if doc.uploaded_at else '—' }}</div>
        </div>
        <div class="doc-card-actions">
            <a href="{{ url_for('document_view', doc_id=doc.id) }}" target="_blank" class="btn btn-sm btn-edit">👁️ View</a>
            <a href="{{ url_for('document_download', doc_id=doc.id) }}" class="btn btn-sm btn-pdf">⬇️ Download</a>
            {% if role in ('super_admin', 'institution_manager', 'hr_head') %}
            <form method="POST" action="{{ url_for('document_delete', doc_id=doc.id) }}" style="display:inline" onsubmit="return confirm('Delete this document?');">
                <button type="submit" class="btn btn-sm btn-delete">🗑️ Delete</button>
            </form>
            {% endif %}
        </div>
    </div>
    {% endfor %}
</div>
{% else %}
<div class="empty-state">
    <div class="empty-state-icon">📂</div>
    <h3>No documents uploaded</h3>
    <p>This prediction was made without any supporting documents.</p>
</div>
{% endif %}
{% endblock %}
'''

with open(TEMPLATES_DIR / "prediction_documents.html", 'w', encoding='utf-8') as f:
    f.write(prediction_documents_html)
print("  ✅ prediction_documents.html updated to dark theme")

# ═══════════════════════════════════════════════════════
# analytics_by_category.html
# ═══════════════════════════════════════════════════════
print("\n🎨 Step 3: Updating analytics_by_category.html ...\n")

analytics_html = '''{% extends "base.html" %}
{% block title %}Analytics by Category - ChurnSense{% endblock %}

{% block extra_styles %}
.ana-head{margin-bottom:1.4rem;}
.ana-head h1{font-family:var(--fh);font-size:1.4rem;font-weight:700;margin-bottom:.3rem;}
.ana-head .sub{color:var(--muted);font-size:.83rem;}

.overall-card{background:linear-gradient(135deg,rgba(59,130,246,.18),rgba(59,130,246,.05));border:1px solid rgba(59,130,246,.3);border-radius:var(--r);padding:1.4rem;text-align:center;margin-bottom:1.4rem;}
.overall-num{font-family:var(--fh);font-size:2.4rem;font-weight:800;color:var(--ac);line-height:1;}
.overall-lbl{font-size:.7rem;letter-spacing:.09em;text-transform:uppercase;color:var(--label);margin-top:.4rem;}

.section-title{font-family:var(--fh);font-size:.95rem;font-weight:700;color:var(--text);margin:1.6rem 0 .9rem;}

.cats-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:1rem;margin-bottom:1.4rem;}
.cat-card{background:var(--s1);border:1px solid var(--bd);border-radius:var(--r);padding:1.2rem;border-top:3px solid var(--ac);}
.cat-card.cat-academic       {border-top-color:#22c55e;}
.cat-card.cat-administrative {border-top-color:#3b82f6;}
.cat-card.cat-support        {border-top-color:#f59e0b;}
.cat-card.cat-unspecified    {border-top-color:#64748b;}
.cat-head{display:flex;align-items:center;gap:.7rem;margin-bottom:1rem;}
.cat-icon{font-size:1.8rem;}
.cat-name{font-family:var(--fh);font-size:1rem;font-weight:700;color:var(--text);}
.cat-total{font-size:.7rem;color:var(--muted);}
.cat-bars{display:flex;height:8px;border-radius:4px;overflow:hidden;background:var(--s2);margin-bottom:.55rem;}
.cb-low{background:#22c55e;}.cb-medium{background:#eab308;}.cb-high{background:#f97316;}.cb-critical{background:#ef4444;}
.cat-counts{display:flex;flex-wrap:wrap;gap:.6rem;font-size:.7rem;font-weight:600;margin-bottom:.85rem;}
.cc-low{color:#4ade80;}.cc-medium{color:#fde047;}.cc-high{color:#fb923c;}.cc-critical{color:#f87171;}
.cat-stats{display:flex;gap:.7rem;padding-top:.85rem;border-top:1px solid var(--bd);}
.cat-stat-item{flex:1;text-align:center;padding:.5rem;background:var(--s2);border-radius:8px;}
.cat-stat-item.high{background:rgba(245,158,11,.12);}
.cat-stat-lbl{font-size:.6rem;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);}
.cat-stat-num{font-family:var(--fh);font-size:1.1rem;font-weight:700;color:var(--text);margin-top:.2rem;}

.badge-academic       {background:rgba(34,197,94,.12);color:#4ade80;}
.badge-administrative {background:rgba(59,130,246,.12);color:#93c5fd;}
.badge-support        {background:rgba(245,158,11,.12);color:#fbbf24;}

.heatmap{width:100%;border-collapse:separate;border-spacing:3px;}
.heatmap th{background:var(--s2);padding:.55rem;text-align:center;color:var(--text);font-weight:600;font-size:.72rem;border:none;border-radius:6px;}
.heatmap td{padding:.85rem;text-align:center;font-size:1rem;font-weight:700;border-radius:6px;color:var(--muted);background:var(--s2);}
.heatmap td:first-child{text-align:left;color:var(--text);background:var(--s2);font-size:.81rem;font-family:var(--fb);font-weight:500;}
.hm-low      {background:rgba(34,197,94,.18) !important;color:#4ade80 !important;}
.hm-medium   {background:rgba(234,179,8,.18) !important;color:#fde047 !important;}
.hm-high     {background:rgba(249,115,22,.18) !important;color:#fb923c !important;}
.hm-critical {background:rgba(239,68,68,.18) !important;color:#f87171 !important;}
.heatmap td[data-count="0"]{background:var(--s2) !important;color:var(--muted) !important;opacity:.5;}

.risk-active{background:rgba(239,68,68,.12);color:#f87171;}
{% endblock %}

{% block content %}
<div class="ana-head">
    <h1>📊 Analytics by Job Category</h1>
    <div class="sub">Churn risk analysis broken down by job category and role</div>
</div>

<div class="overall-card">
    <div class="overall-num">{{ total_predictions }}</div>
    <div class="overall-lbl">Total Predictions Analyzed</div>
</div>

{% if category_stats %}
<div class="section-title">📂 Predictions by Category</div>
<div class="cats-grid">
    {% for cat in category_stats %}
    {% set total_high = (cat.high_count or 0) + (cat.critical_count or 0) %}
    {% set risk_pct = (total_high * 100 / cat.total) if cat.total else 0 %}
    <div class="cat-card cat-{{ cat.category }}">
        <div class="cat-head">
            <span class="cat-icon">{% if cat.category == 'academic' %}🎓{% elif cat.category == 'administrative' %}💼{% elif cat.category == 'support' %}🛠️{% else %}❓{% endif %}</span>
            <div>
                <div class="cat-name">{% if cat.category == 'academic' %}Academic{% elif cat.category == 'administrative' %}Administrative{% elif cat.category == 'support' %}Support Staff{% else %}Unspecified{% endif %}</div>
                <div class="cat-total">{{ cat.total }} predictions</div>
            </div>
        </div>
        <div class="cat-bars">
            <div class="cb-low" style="flex:{{ cat.low_count or 0 }}"></div>
            <div class="cb-medium" style="flex:{{ cat.medium_count or 0 }}"></div>
            <div class="cb-high" style="flex:{{ cat.high_count or 0 }}"></div>
            <div class="cb-critical" style="flex:{{ cat.critical_count or 0 }}"></div>
        </div>
        <div class="cat-counts">
            <span class="cc-low">Low: {{ cat.low_count or 0 }}</span>
            <span class="cc-medium">Medium: {{ cat.medium_count or 0 }}</span>
            <span class="cc-high">High: {{ cat.high_count or 0 }}</span>
            <span class="cc-critical">Critical: {{ cat.critical_count or 0 }}</span>
        </div>
        <div class="cat-stats">
            <div class="cat-stat-item">
                <div class="cat-stat-lbl">Avg Probability</div>
                <div class="cat-stat-num">{{ '%.1f'|format(cat.avg_prob or 0) }}%</div>
            </div>
            <div class="cat-stat-item high">
                <div class="cat-stat-lbl">High Risk Rate</div>
                <div class="cat-stat-num">{{ '%.0f'|format(risk_pct) }}%</div>
            </div>
        </div>
    </div>
    {% endfor %}
</div>
{% endif %}

{% if subtype_stats %}
<div class="section-title">🔍 Top Roles by High-Risk Count</div>
<div class="card">
    <div class="tw">
        <table>
            <thead>
                <tr>
                    <th>Role / Position</th>
                    <th>Category</th>
                    <th>Total</th>
                    <th>Avg Probability</th>
                    <th>High Risk</th>
                </tr>
            </thead>
            <tbody>
                {% for st in subtype_stats %}
                <tr>
                    <td><strong>{{ st.subtype }}</strong></td>
                    <td><span class="rp badge-{{ st.job_category }}">{{ st.job_category|title }}</span></td>
                    <td>{{ st.total }}</td>
                    <td>{{ '%.1f'|format(st.avg_prob or 0) }}%</td>
                    <td><span class="rp {% if st.high_risk_count > 0 %}risk-active{% else %}rp-LOW{% endif %}">{{ st.high_risk_count }}</span></td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
{% endif %}

{% if heatmap_data %}
<div class="section-title">🔥 Risk Heatmap (Department × Risk Level)</div>
<div class="card">
    <table class="heatmap">
        <thead>
            <tr>
                <th>Department</th>
                <th>🟢 Low</th>
                <th>🟡 Medium</th>
                <th>🟠 High</th>
                <th>🔴 Critical</th>
            </tr>
        </thead>
        <tbody>
            {% for dept, counts in heatmap_data.items() %}
            <tr>
                <td><strong>{{ dept }}</strong></td>
                {% for level in ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'] %}
                {% set count = counts[level] %}
                <td class="hm-{{ level|lower }}" data-count="{{ count }}">{% if count > 0 %}{{ count }}{% else %}—{% endif %}</td>
                {% endfor %}
            </tr>
            {% endfor %}
        </tbody>
    </table>
</div>
{% endif %}
{% endblock %}
'''

with open(TEMPLATES_DIR / "analytics_by_category.html", 'w', encoding='utf-8') as f:
    f.write(analytics_html)
print("  ✅ analytics_by_category.html updated to dark theme")

# ═══════════════════════════════════════════════════════
# employee_profile.html
# ═══════════════════════════════════════════════════════
print("\n🎨 Step 4: Updating employee_profile.html ...\n")

employee_profile_html = '''{% extends "base.html" %}
{% block title %}{{ employee_name }} - Profile{% endblock %}

{% block extra_styles %}
.back-link{display:inline-flex;align-items:center;gap:.4rem;color:var(--ac);font-size:.78rem;font-weight:500;margin-bottom:1rem;}
.back-link:hover{text-decoration:underline;}

.profile-head{background:linear-gradient(135deg,var(--s1),var(--s2));border:1px solid var(--bd2);border-radius:var(--r);padding:1.6rem;display:flex;gap:1.2rem;align-items:center;margin-bottom:1.4rem;}
.profile-avatar{width:64px;height:64px;border-radius:14px;background:rgba(59,130,246,.18);display:flex;align-items:center;justify-content:center;font-size:1.8rem;}
.profile-info h1{font-family:var(--fh);font-size:1.3rem;font-weight:700;margin-bottom:.5rem;}
.profile-stats{display:flex;flex-wrap:wrap;gap:.5rem;}
.stat-pill{background:rgba(255,255,255,.06);border:1px solid var(--bd);padding:.3rem .8rem;border-radius:99px;font-size:.7rem;color:var(--label);}
.stat-pill.s-prob{background:rgba(59,130,246,.15);border-color:rgba(59,130,246,.25);color:#93c5fd;}
.stat-pill.s-warn{background:rgba(239,68,68,.15);border-color:rgba(239,68,68,.25);color:#f87171;}

.section-title{font-family:var(--fh);font-size:.95rem;font-weight:700;color:var(--text);margin:0 0 .9rem;}
.two-cols{display:grid;grid-template-columns:2fr 1fr;gap:1.2rem;}

.pred-card{background:var(--s1);border:1px solid var(--bd);border-radius:var(--r);padding:1rem 1.2rem;margin-bottom:.7rem;}
.pred-card-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:.6rem;font-size:.85rem;}
.pred-card-meta{display:flex;flex-wrap:wrap;gap:.9rem;color:var(--muted);font-size:.72rem;}
.pred-card-meta strong{color:var(--label);font-weight:500;}
.pred-card-advice{margin-top:.7rem;padding:.55rem .85rem;background:rgba(245,158,11,.08);border-left:3px solid #f59e0b;border-radius:6px;font-size:.74rem;color:var(--label);}

.docs-list{display:flex;flex-direction:column;gap:.5rem;}
.doc-item{background:var(--s1);border:1px solid var(--bd);border-radius:8px;padding:.7rem;display:flex;gap:.6rem;align-items:center;}
.doc-item-icon{font-size:1.4rem;}
.doc-item-info{flex:1;min-width:0;}
.doc-item-name{font-size:.74rem;font-weight:500;color:var(--text);word-break:break-all;}
.doc-item-type{font-size:.62rem;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);margin-top:.15rem;}
.doc-item-actions{display:flex;gap:.3rem;}
.doc-item-actions a{padding:.3rem .5rem;background:var(--s2);border:1px solid var(--bd);border-radius:6px;font-size:.72rem;color:var(--label);text-decoration:none;transition:all .15s;}
.doc-item-actions a:hover{border-color:var(--bd2);color:var(--text);}

.empty{color:var(--muted);font-style:italic;font-size:.78rem;}
@media (max-width:768px){.two-cols{grid-template-columns:1fr;}}
{% endblock %}

{% block content %}
<a href="{{ url_for('history') }}" class="back-link">← Back to History</a>

<div class="profile-head">
    <div class="profile-avatar">👤</div>
    <div class="profile-info">
        <h1>{{ employee_name }}</h1>
        <div class="profile-stats">
            <span class="stat-pill">📊 {{ predictions|length }} prediction{% if predictions|length != 1 %}s{% endif %}</span>
            <span class="stat-pill">📎 {{ documents|length }} document{% if documents|length != 1 %}s{% endif %}</span>
            <span class="stat-pill s-prob">📈 Avg: {{ '%.1f'|format(avg_prob) }}% churn risk</span>
            {% if high_risk_count > 0 %}
            <span class="stat-pill s-warn">⚠️ {{ high_risk_count }} high-risk</span>
            {% endif %}
        </div>
    </div>
</div>

<div class="two-cols">
    <div>
        <div class="section-title">📋 Prediction History</div>
        {% for pred in predictions %}
        <div class="pred-card">
            <div class="pred-card-head">
                <div><strong>#{{ pred.id }}</strong>{% if pred.job_subtype %} · {{ pred.job_subtype }}{% endif %}</div>
                <span class="rp rp-{{ pred.risk_level }}">{{ pred.risk_level }} ({{ pred.probability }}%)</span>
            </div>
            <div class="pred-card-meta">
                <span><strong>Department:</strong> {{ pred.department or '—' }}</span>
                <span><strong>Date:</strong> {{ pred.created_at.strftime('%Y-%m-%d %H:%M') if pred.created_at else '—' }}</span>
                {% if pred.task_completion_rate %}
                <span><strong>Tasks:</strong> {{ '%.0f'|format(pred.task_completion_rate) }}%</span>
                {% endif %}
            </div>
            {% if pred.advice %}<div class="pred-card-advice"><strong>💡 Advice:</strong> {{ pred.advice }}</div>{% endif %}
        </div>
        {% endfor %}
    </div>

    <div>
        <div class="section-title">📎 Documents</div>
        {% if documents %}
        <div class="docs-list">
            {% for doc in documents %}
            <div class="doc-item">
                <span class="doc-item-icon">{% if doc.document_type == 'cv' %}📄{% elif doc.document_type == 'certificate' %}🏆{% elif doc.document_type == 'course' %}📚{% elif doc.document_type == 'task_list' %}📋{% else %}📎{% endif %}</span>
                <div class="doc-item-info">
                    <div class="doc-item-name">{{ doc.file_name }}</div>
                    <div class="doc-item-type">{{ doc.document_type|replace('_', ' ')|title }}</div>
                </div>
                <div class="doc-item-actions">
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
{% endblock %}
'''

with open(TEMPLATES_DIR / "employee_profile.html", 'w', encoding='utf-8') as f:
    f.write(employee_profile_html)
print("  ✅ employee_profile.html updated to dark theme")

# ═══════════════════════════════════════════════════════
# Update ML Breakdown UI in index.html (replace the old light theme version)
# ═══════════════════════════════════════════════════════
print("\n🎨 Step 5: Updating ML Breakdown UI in index.html ...\n")

INDEX_HTML = TEMPLATES_DIR / "index.html"
if INDEX_HTML.exists():
    with open(INDEX_HTML, 'r', encoding='utf-8') as f:
        html = f.read()

    # Find and remove the old ml-breakdown-card block
    old_pattern = re.search(
        r'\n?\{%\s*if\s+result\s+and\s+result\.ml_results\s*%\}.*?\{%\s*endif\s*%\}\n?',
        html, re.DOTALL
    )
    
    new_ml_block = '''
{% if result and result.ml_results %}
<style>
.ml-card{background:var(--s1);border:1px solid rgba(59,130,246,.3);border-radius:var(--r);padding:1.2rem;margin:1rem 0;}
.ml-card-head{display:flex;align-items:center;gap:.7rem;margin-bottom:1rem;flex-wrap:wrap;}
.ml-card-title{font-family:var(--fh);font-size:.95rem;font-weight:700;color:var(--text);}
.agree-badge{margin-left:auto;padding:.2rem .65rem;border-radius:99px;font-size:.6rem;letter-spacing:.07em;text-transform:uppercase;font-weight:600;}
.agree-high{background:rgba(34,197,94,.12);color:#4ade80;}
.agree-medium{background:rgba(234,179,8,.12);color:#fde047;}
.agree-low{background:rgba(239,68,68,.12);color:#f87171;}
.agree-single_model{background:rgba(168,85,247,.12);color:#c084fc;}
.ml-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:.7rem;margin-bottom:.85rem;}
.ml-box{background:var(--s2);border:1px solid var(--bd);border-radius:9px;padding:.85rem;text-align:center;border-top:3px solid var(--ac);}
.ml-box.b-rf       {border-top-color:#22c55e;}
.ml-box.b-nn       {border-top-color:#a855f7;}
.ml-box.b-ensemble {border-top-color:#3b82f6;background:linear-gradient(180deg,rgba(59,130,246,.1),var(--s2));}
.ml-box.b-adj      {border-top-color:#f59e0b;}
.ml-box-icon{font-size:1.4rem;margin-bottom:.3rem;}
.ml-box-name{font-size:.65rem;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);margin-bottom:.3rem;}
.ml-box-prob{font-family:var(--fh);font-size:1.4rem;font-weight:800;color:var(--text);margin-bottom:.15rem;}
.ml-box-weight{font-size:.6rem;color:var(--muted);font-style:italic;}
.ml-info{background:var(--s2);border-left:3px solid var(--ac);padding:.6rem .85rem;border-radius:6px;color:var(--label);font-size:.74rem;}
</style>
<div class="ml-card">
    <div class="ml-card-head">
        <span style="font-size:1.4rem;">🧠</span>
        <span class="ml-card-title">ML Models Breakdown</span>
        <span class="agree-badge agree-{{ result.ml_results.agreement|lower }}">{{ result.ml_results.agreement }} Agreement</span>
    </div>
    <div class="ml-grid">
        {% if result.ml_results.rf_prob is not none %}
        <div class="ml-box b-rf">
            <div class="ml-box-icon">🌲</div>
            <div class="ml-box-name">Random Forest</div>
            <div class="ml-box-prob">{{ '%.1f'|format(result.ml_results.rf_prob * 100) }}%</div>
            <div class="ml-box-weight">Weight: 60%</div>
        </div>
        {% endif %}
        {% if result.ml_results.mlp_prob is not none %}
        <div class="ml-box b-nn">
            <div class="ml-box-icon">🧠</div>
            <div class="ml-box-name">Neural Network</div>
            <div class="ml-box-prob">{{ '%.1f'|format(result.ml_results.mlp_prob * 100) }}%</div>
            <div class="ml-box-weight">Weight: 40%</div>
        </div>
        {% endif %}
        <div class="ml-box b-ensemble">
            <div class="ml-box-icon">⚖️</div>
            <div class="ml-box-name">Ensemble</div>
            <div class="ml-box-prob">{{ '%.1f'|format(result.ml_results.ensemble_prob * 100) }}%</div>
            <div class="ml-box-weight">Conf: {{ '%.0f'|format(result.ml_results.confidence * 100) }}%</div>
        </div>
        {% if result.job_multiplier and result.job_multiplier != 1.0 %}
        <div class="ml-box b-adj">
            <div class="ml-box-icon">🎯</div>
            <div class="ml-box-name">Job Adj.</div>
            <div class="ml-box-prob">×{{ '%.2f'|format(result.job_multiplier) }}</div>
            <div class="ml-box-weight">{% if result.job_multiplier > 1 %}↑ Higher{% else %}↓ Lower{% endif %}</div>
        </div>
        {% endif %}
    </div>
    <div class="ml-info">
        {% if result.ml_results.agreement == 'HIGH' %}✅ Both models strongly agree — high confidence
        {% elif result.ml_results.agreement == 'MEDIUM' %}⚠️ Models partially agree — moderate confidence
        {% elif result.ml_results.agreement == 'LOW' %}⚠️ Models disagree — review additional context
        {% elif result.ml_results.agreement == 'SINGLE_MODEL' %}ℹ️ Single-model prediction
        {% endif %}
    </div>
</div>
{% endif %}
'''

    if old_pattern:
        html = html.replace(old_pattern.group(0), new_ml_block, 1)
        print("  ✅ ML Breakdown UI replaced (dark theme)")
    else:
        # No existing block — insert after `{% if result %}`
        if '{% if result %}' in html and 'ml-card' not in html:
            html = html.replace('{% if result %}', '{% if result %}\n' + new_ml_block, 1)
            print("  ✅ ML Breakdown UI added (dark theme)")
        else:
            print("  ℹ️  ML breakdown already in dark theme")

    with open(INDEX_HTML, 'w', encoding='utf-8') as f:
        f.write(html)

# ═══════════════════════════════════════════════════════
# Done
# ═══════════════════════════════════════════════════════
print("\n" + "="*65)
print("  ✅ DESIGN FIXED!")
print("="*65)
print("""
📋 Pages updated to match original ChurnSense dark theme:
  ✅ documents_library.html       (Dark + uses --bg, --s1, --s2 tokens)
  ✅ prediction_documents.html    (Dark theme + .btn classes)
  ✅ analytics_by_category.html   (Dark + heatmap + cat cards)
  ✅ employee_profile.html        (Dark profile + history)
  ✅ ML Breakdown UI in index.html (Dark theme)

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9 && python3 app.py
""")
