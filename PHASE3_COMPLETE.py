"""
🎯 PHASE 3: Document Storage System + Library
==============================================
Adds to CHURN copy 3:
1. Document Library page (/documents)
2. View/Download/Delete document routes
3. Documents shown on prediction details
4. RBAC security (institution-scoped)
5. Search & filter

Run from CHURN copy 3/web folder:
    python3 PHASE3_COMPLETE.py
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
print("  🎯 PHASE 3 — Document Library System (CHURN copy 3)")
print("="*65 + "\n")

# Backup
shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_phase3'))
print(f"💾 Backup: app.py.bak_phase3\n")

# ═══════════════════════════════════════════════════════
# STEP 1: Add document routes to app.py
# ═══════════════════════════════════════════════════════
print("🔨 Step 1: Adding document routes to app.py ...\n")

with open(APP_PY, 'r', encoding='utf-8') as f:
    code = f.read()

# Add `from flask import send_file, abort` if missing
if 'send_file' not in code:
    code = code.replace(
        'from flask import',
        'from flask import',  # we'll handle this differently
        1
    )
    # Replace the entire flask import line to ensure send_file is included
    code = re.sub(
        r'from flask import ([^\n]+)',
        lambda m: f"from flask import {m.group(1)}, send_file, abort" if 'send_file' not in m.group(1) else m.group(0),
        code, count=1
    )
    print("  ✅ Added send_file + abort imports")

document_routes = '''

# ═══════════════════════════════════════════════════════
#  PHASE 3: DOCUMENT LIBRARY ROUTES
# ═══════════════════════════════════════════════════════

@app.route('/documents')
@login_required
def documents_library():
    """Display all documents for the user's institution."""
    role = session.get('role')
    iid = session.get('institution_id')
    uid = session.get('user_id')

    # Filter parameters
    doc_type = request.args.get('type', '').strip()
    search   = request.args.get('search', '').strip()

    # Build query based on role
    if role == 'super_admin':
        # Super Admin sees all documents
        sql = """
            SELECT pd.*, p.employee_name, p.job_category, p.job_subtype,
                   p.created_at AS prediction_date, p.risk_level,
                   u.full_name AS uploader_name, i.name AS institution_name
            FROM prediction_documents pd
            JOIN predictions p ON p.id = pd.prediction_id
            LEFT JOIN users u ON u.id = p.created_by
            LEFT JOIN institutions i ON i.id = p.institution_id
            WHERE 1=1
        """
        params = []
    else:
        # Others see only their institution's documents
        sql = """
            SELECT pd.*, p.employee_name, p.job_category, p.job_subtype,
                   p.created_at AS prediction_date, p.risk_level,
                   u.full_name AS uploader_name
            FROM prediction_documents pd
            JOIN predictions p ON p.id = pd.prediction_id
            LEFT JOIN users u ON u.id = p.created_by
            WHERE p.institution_id = %s
        """
        params = [iid]

    if doc_type:
        sql += " AND pd.document_type = %s"
        params.append(doc_type)
    if search:
        sql += " AND (p.employee_name LIKE %s OR pd.file_name LIKE %s)"
        params.append(f'%{search}%')
        params.append(f'%{search}%')

    sql += " ORDER BY pd.uploaded_at DESC LIMIT 200"

    docs = query(sql, tuple(params))

    # Stats
    stats_sql = """
        SELECT pd.document_type, COUNT(*) AS count
        FROM prediction_documents pd
        JOIN predictions p ON p.id = pd.prediction_id
    """
    if role != 'super_admin':
        stats_sql += " WHERE p.institution_id = %s"
        stats_params = (iid,)
    else:
        stats_params = ()
    stats_sql += " GROUP BY pd.document_type"
    stats = query(stats_sql, stats_params)
    stats_dict = {s['document_type']: s['count'] for s in stats}
    total_docs = sum(stats_dict.values())

    return render_template('documents_library.html',
                           documents=docs,
                           stats=stats_dict,
                           total_docs=total_docs,
                           current_type=doc_type,
                           current_search=search,
                           role=role)


@app.route('/documents/<int:doc_id>/view')
@login_required
def document_view(doc_id):
    """View a document inline (browser-renderable)."""
    role = session.get('role')
    iid = session.get('institution_id')

    doc = query("""
        SELECT pd.*, p.institution_id
        FROM prediction_documents pd
        JOIN predictions p ON p.id = pd.prediction_id
        WHERE pd.id = %s
    """, (doc_id,), one=True)

    if not doc:
        abort(404)
    # Security: non-super-admins can only view their institution's docs
    if role != 'super_admin' and doc['institution_id'] != iid:
        abort(403)

    if not os.path.exists(doc['file_path']):
        abort(404)

    log_audit('VIEW_DOCUMENT', f"Doc #{doc_id}: {doc['file_name']}")
    return send_file(doc['file_path'],
                     mimetype=doc.get('mime_type'),
                     as_attachment=False,
                     download_name=doc['file_name'])


@app.route('/documents/<int:doc_id>/download')
@login_required
def document_download(doc_id):
    """Force download a document."""
    role = session.get('role')
    iid = session.get('institution_id')

    doc = query("""
        SELECT pd.*, p.institution_id
        FROM prediction_documents pd
        JOIN predictions p ON p.id = pd.prediction_id
        WHERE pd.id = %s
    """, (doc_id,), one=True)

    if not doc:
        abort(404)
    if role != 'super_admin' and doc['institution_id'] != iid:
        abort(403)
    if not os.path.exists(doc['file_path']):
        abort(404)

    log_audit('DOWNLOAD_DOCUMENT', f"Doc #{doc_id}: {doc['file_name']}")
    return send_file(doc['file_path'],
                     as_attachment=True,
                     download_name=doc['file_name'])


@app.route('/documents/<int:doc_id>/delete', methods=['POST'])
@login_required
def document_delete(doc_id):
    """Delete a document (file + DB record)."""
    role = session.get('role')
    iid = session.get('institution_id')

    if role not in ('super_admin', 'institution_manager', 'hr_head'):
        abort(403)

    doc = query("""
        SELECT pd.*, p.institution_id
        FROM prediction_documents pd
        JOIN predictions p ON p.id = pd.prediction_id
        WHERE pd.id = %s
    """, (doc_id,), one=True)

    if not doc:
        abort(404)
    if role != 'super_admin' and doc['institution_id'] != iid:
        abort(403)

    # Delete physical file
    try:
        if os.path.exists(doc['file_path']):
            os.remove(doc['file_path'])
    except Exception as e:
        log.error(f"Failed to delete file {doc['file_path']}: {e}")

    # Delete DB record
    execute("DELETE FROM prediction_documents WHERE id=%s", (doc_id,))
    log_audit('DELETE_DOCUMENT', f"Doc #{doc_id}: {doc['file_name']}")

    return redirect(request.referrer or url_for('documents_library'))


@app.route('/predictions/<int:pred_id>/documents')
@login_required
def prediction_documents(pred_id):
    """View all documents associated with a specific prediction."""
    role = session.get('role')
    iid = session.get('institution_id')

    pred = query("SELECT * FROM predictions WHERE id=%s", (pred_id,), one=True)
    if not pred:
        abort(404)
    if role != 'super_admin' and pred['institution_id'] != iid:
        abort(403)

    docs = query("""
        SELECT * FROM prediction_documents
        WHERE prediction_id = %s
        ORDER BY uploaded_at DESC
    """, (pred_id,))

    return render_template('prediction_documents.html',
                           prediction=pred,
                           documents=docs,
                           role=role)

'''

if 'def documents_library' not in code:
    # Insert before the if __name__ == '__main__' block
    if "if __name__ == '__main__':" in code:
        code = code.replace("if __name__ == '__main__':",
                            document_routes + "\nif __name__ == '__main__':", 1)
        print("  ✅ Added 5 document routes (library, view, download, delete, prediction_documents)")
    else:
        # Append at the end
        code += "\n" + document_routes
        print("  ✅ Appended document routes at end")
else:
    print("  ℹ️  Document routes already exist")

with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(code)

# ═══════════════════════════════════════════════════════
# STEP 2: Create documents_library.html template
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 2: Creating documents_library.html ...")

documents_library_html = '''{% extends "base.html" %}

{% block title %}Document Library - ChurnSense{% endblock %}

{% block content %}
<div class="container">
    <div class="page-header">
        <h1>📚 Document Library</h1>
        <p class="subtitle">All uploaded documents — CV, certificates, courses, and KPI files</p>
    </div>

    <!-- Stats Cards -->
    <div class="stats-grid">
        <div class="stat-card stat-total">
            <div class="stat-icon">📁</div>
            <div class="stat-info">
                <div class="stat-value">{{ total_docs }}</div>
                <div class="stat-label">Total Documents</div>
            </div>
        </div>
        <div class="stat-card stat-cv">
            <div class="stat-icon">📄</div>
            <div class="stat-info">
                <div class="stat-value">{{ stats.cv or 0 }}</div>
                <div class="stat-label">CVs / Resumes</div>
            </div>
        </div>
        <div class="stat-card stat-cert">
            <div class="stat-icon">🏆</div>
            <div class="stat-info">
                <div class="stat-value">{{ stats.certificate or 0 }}</div>
                <div class="stat-label">Certificates</div>
            </div>
        </div>
        <div class="stat-card stat-course">
            <div class="stat-icon">📚</div>
            <div class="stat-info">
                <div class="stat-value">{{ stats.course or 0 }}</div>
                <div class="stat-label">Courses</div>
            </div>
        </div>
        <div class="stat-card stat-task">
            <div class="stat-icon">📋</div>
            <div class="stat-info">
                <div class="stat-value">{{ stats.task_list or 0 }}</div>
                <div class="stat-label">Tasks/KPIs</div>
            </div>
        </div>
    </div>

    <!-- Filters -->
    <form method="GET" action="{{ url_for('documents_library') }}" class="filter-bar">
        <input type="text" name="search" placeholder="🔍 Search by employee or file name..." value="{{ current_search }}">
        <select name="type">
            <option value="">All Types</option>
            <option value="cv"          {% if current_type == 'cv' %}selected{% endif %}>CV / Resume</option>
            <option value="certificate" {% if current_type == 'certificate' %}selected{% endif %}>Certificates</option>
            <option value="course"      {% if current_type == 'course' %}selected{% endif %}>Course Records</option>
            <option value="task_list"   {% if current_type == 'task_list' %}selected{% endif %}>Tasks / KPIs</option>
        </select>
        <button type="submit" class="btn-primary">Filter</button>
        <a href="{{ url_for('documents_library') }}" class="btn-clear">Clear</a>
    </form>

    <!-- Documents Table -->
    {% if documents %}
    <div class="table-wrapper">
        <table class="docs-table">
            <thead>
                <tr>
                    <th>📎 File</th>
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
                        <span class="file-icon">
                            {% if doc.document_type == 'cv' %}📄
                            {% elif doc.document_type == 'certificate' %}🏆
                            {% elif doc.document_type == 'course' %}📚
                            {% elif doc.document_type == 'task_list' %}📋
                            {% else %}📎{% endif %}
                        </span>
                        <span class="file-name">{{ doc.file_name }}</span>
                    </td>
                    <td><strong>{{ doc.employee_name or '—' }}</strong></td>
                    <td>
                        <span class="type-badge type-{{ doc.document_type }}">
                            {{ doc.document_type|replace('_', ' ')|title }}
                        </span>
                    </td>
                    <td>
                        {% if doc.job_subtype %}
                            {{ doc.job_subtype }}
                        {% else %}
                            <span class="muted">—</span>
                        {% endif %}
                    </td>
                    {% if role == 'super_admin' %}
                    <td>{{ doc.institution_name or '—' }}</td>
                    {% endif %}
                    <td>{{ doc.uploader_name or '—' }}</td>
                    <td>{{ doc.uploaded_at.strftime('%Y-%m-%d %H:%M') if doc.uploaded_at else '—' }}</td>
                    <td>
                        {% if doc.file_size %}
                            {% if doc.file_size > 1048576 %}
                                {{ '%.1f'|format(doc.file_size / 1048576) }} MB
                            {% else %}
                                {{ '%.0f'|format(doc.file_size / 1024) }} KB
                            {% endif %}
                        {% else %}—{% endif %}
                    </td>
                    <td class="actions">
                        <a href="{{ url_for('document_view', doc_id=doc.id) }}" target="_blank" class="btn-action btn-view" title="View">👁️</a>
                        <a href="{{ url_for('document_download', doc_id=doc.id) }}" class="btn-action btn-download" title="Download">⬇️</a>
                        {% if role in ('super_admin', 'institution_manager', 'hr_head') %}
                        <form method="POST" action="{{ url_for('document_delete', doc_id=doc.id) }}" style="display:inline" onsubmit="return confirm('Delete this document permanently?');">
                            <button type="submit" class="btn-action btn-delete" title="Delete">🗑️</button>
                        </form>
                        {% endif %}
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
    {% else %}
    <div class="empty-state">
        <div class="empty-icon">📂</div>
        <h3>No documents found</h3>
        <p>Documents uploaded during predictions will appear here.</p>
        <a href="{{ url_for('predict') }}" class="btn-primary">Make a Prediction</a>
    </div>
    {% endif %}
</div>

<style>
.container {
    max-width: 1400px;
    margin: 30px auto;
    padding: 0 20px;
}
.page-header {
    margin-bottom: 30px;
}
.page-header h1 {
    color: #0f172a;
    font-size: 32px;
    margin: 0;
}
.subtitle {
    color: #64748b;
    margin-top: 8px;
}
.stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 16px;
    margin-bottom: 30px;
}
.stat-card {
    background: #fff;
    padding: 20px;
    border-radius: 12px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    display: flex;
    align-items: center;
    gap: 15px;
    border-left: 4px solid #3b82f6;
}
.stat-cv      { border-left-color: #3b82f6; }
.stat-cert    { border-left-color: #f59e0b; }
.stat-course  { border-left-color: #22c55e; }
.stat-task    { border-left-color: #8b5cf6; }
.stat-total   { border-left-color: #0f172a; }
.stat-icon    { font-size: 36px; }
.stat-value   { font-size: 28px; font-weight: 700; color: #0f172a; }
.stat-label   { font-size: 13px; color: #64748b; margin-top: 4px; }
.filter-bar {
    display: flex;
    gap: 10px;
    margin-bottom: 20px;
    background: #fff;
    padding: 15px;
    border-radius: 12px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
}
.filter-bar input[type="text"] {
    flex: 1;
    padding: 10px 14px;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    font-size: 14px;
}
.filter-bar select {
    padding: 10px 14px;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    background: #fff;
    cursor: pointer;
}
.btn-primary {
    background: #3b82f6;
    color: #fff;
    padding: 10px 20px;
    border: none;
    border-radius: 8px;
    cursor: pointer;
    text-decoration: none;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    gap: 8px;
}
.btn-primary:hover { background: #2563eb; }
.btn-clear {
    background: #e2e8f0;
    color: #64748b;
    padding: 10px 20px;
    border-radius: 8px;
    text-decoration: none;
}
.table-wrapper {
    background: #fff;
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    overflow-x: auto;
}
.docs-table {
    width: 100%;
    border-collapse: collapse;
}
.docs-table th {
    background: #f8fafc;
    color: #0f172a;
    text-align: left;
    padding: 12px 15px;
    font-weight: 700;
    border-bottom: 2px solid #e2e8f0;
}
.docs-table td {
    padding: 12px 15px;
    border-bottom: 1px solid #f1f5f9;
    color: #334155;
}
.docs-table tr:hover {
    background: #f8fafc;
}
.file-icon {
    font-size: 20px;
    margin-right: 8px;
}
.file-name {
    font-weight: 500;
    color: #0f172a;
}
.type-badge {
    padding: 4px 10px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: 600;
    background: #eff6ff;
    color: #1e40af;
}
.type-cv          { background: #dbeafe; color: #1e40af; }
.type-certificate { background: #fef3c7; color: #92400e; }
.type-course      { background: #dcfce7; color: #166534; }
.type-task_list   { background: #f3e8ff; color: #6b21a8; }
.muted { color: #94a3b8; font-style: italic; }
.actions {
    white-space: nowrap;
}
.btn-action {
    background: none;
    border: 1px solid #e2e8f0;
    padding: 6px 10px;
    border-radius: 6px;
    cursor: pointer;
    text-decoration: none;
    margin-right: 4px;
    font-size: 14px;
}
.btn-action:hover { background: #f1f5f9; }
.btn-delete:hover { background: #fee2e2; border-color: #ef4444; }
.empty-state {
    text-align: center;
    padding: 60px 20px;
    background: #fff;
    border-radius: 12px;
}
.empty-icon { font-size: 64px; margin-bottom: 20px; }
.empty-state h3 { color: #0f172a; margin: 10px 0; }
.empty-state p { color: #64748b; margin-bottom: 20px; }
</style>
{% endblock %}
'''

with open(TEMPLATES_DIR / "documents_library.html", 'w', encoding='utf-8') as f:
    f.write(documents_library_html)
print(f"  ✅ Created templates/documents_library.html")

# ═══════════════════════════════════════════════════════
# STEP 3: Create prediction_documents.html
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 3: Creating prediction_documents.html ...")

prediction_documents_html = '''{% extends "base.html" %}
{% block title %}Prediction Documents{% endblock %}
{% block content %}
<div class="container">
    <a href="{{ url_for('history') }}" class="back-link">← Back to History</a>

    <div class="page-header">
        <h1>📎 Documents for Prediction #{{ prediction.id }}</h1>
        <div class="emp-info">
            <strong>{{ prediction.employee_name or 'Unnamed' }}</strong>
            {% if prediction.job_subtype %}
                · <span class="muted">{{ prediction.job_subtype }}</span>
            {% endif %}
            · <span class="risk-badge risk-{{ prediction.risk_level|lower }}">{{ prediction.risk_level }}</span>
        </div>
    </div>

    {% if documents %}
    <div class="docs-grid">
        {% for doc in documents %}
        <div class="doc-card">
            <div class="doc-icon">
                {% if doc.document_type == 'cv' %}📄
                {% elif doc.document_type == 'certificate' %}🏆
                {% elif doc.document_type == 'course' %}📚
                {% elif doc.document_type == 'task_list' %}📋
                {% else %}📎{% endif %}
            </div>
            <div class="doc-info">
                <div class="doc-name">{{ doc.file_name }}</div>
                <div class="doc-meta">
                    {{ doc.document_type|replace('_', ' ')|title }}
                    {% if doc.file_size %}
                        ·
                        {% if doc.file_size > 1048576 %}{{ '%.1f'|format(doc.file_size / 1048576) }} MB
                        {% else %}{{ '%.0f'|format(doc.file_size / 1024) }} KB{% endif %}
                    {% endif %}
                </div>
                <div class="doc-date">{{ doc.uploaded_at.strftime('%Y-%m-%d %H:%M') if doc.uploaded_at else '—' }}</div>
            </div>
            <div class="doc-actions">
                <a href="{{ url_for('document_view', doc_id=doc.id) }}" target="_blank" class="btn-icon btn-view">👁️ View</a>
                <a href="{{ url_for('document_download', doc_id=doc.id) }}" class="btn-icon btn-download">⬇️ Download</a>
                {% if role in ('super_admin', 'institution_manager', 'hr_head') %}
                <form method="POST" action="{{ url_for('document_delete', doc_id=doc.id) }}" style="display:inline" onsubmit="return confirm('Delete this document?');">
                    <button type="submit" class="btn-icon btn-delete">🗑️ Delete</button>
                </form>
                {% endif %}
            </div>
        </div>
        {% endfor %}
    </div>
    {% else %}
    <div class="empty-state">
        <div class="empty-icon">📂</div>
        <h3>No documents uploaded</h3>
        <p>This prediction was made without any supporting documents.</p>
    </div>
    {% endif %}
</div>

<style>
.container { max-width: 1200px; margin: 30px auto; padding: 0 20px; }
.back-link { color: #3b82f6; text-decoration: none; font-weight: 500; }
.back-link:hover { text-decoration: underline; }
.page-header { margin: 20px 0 30px; }
.page-header h1 { color: #0f172a; margin: 0; }
.emp-info { color: #64748b; margin-top: 8px; font-size: 16px; }
.risk-badge {
    padding: 4px 12px; border-radius: 12px; font-weight: 600;
    font-size: 13px; margin-left: 4px;
}
.risk-low      { background: #dcfce7; color: #166534; }
.risk-medium   { background: #fef3c7; color: #92400e; }
.risk-high     { background: #fed7aa; color: #9a3412; }
.risk-critical { background: #fee2e2; color: #991b1b; }
.docs-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
    gap: 20px;
}
.doc-card {
    background: #fff;
    padding: 20px;
    border-radius: 12px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    display: flex;
    flex-direction: column;
    gap: 15px;
    border-left: 4px solid #3b82f6;
}
.doc-icon { font-size: 48px; }
.doc-name { font-weight: 600; color: #0f172a; word-break: break-all; }
.doc-meta { color: #64748b; font-size: 13px; margin-top: 4px; }
.doc-date { color: #94a3b8; font-size: 12px; margin-top: 2px; }
.doc-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.btn-icon {
    background: #f1f5f9;
    color: #0f172a;
    padding: 8px 14px;
    border-radius: 6px;
    text-decoration: none;
    font-size: 13px;
    border: none;
    cursor: pointer;
    font-weight: 500;
}
.btn-icon:hover { background: #e2e8f0; }
.btn-delete:hover { background: #fee2e2; color: #991b1b; }
.empty-state {
    text-align: center;
    padding: 60px 20px;
    background: #fff;
    border-radius: 12px;
}
.empty-icon { font-size: 64px; }
</style>
{% endblock %}
'''

with open(TEMPLATES_DIR / "prediction_documents.html", 'w', encoding='utf-8') as f:
    f.write(prediction_documents_html)
print(f"  ✅ Created templates/prediction_documents.html")

# ═══════════════════════════════════════════════════════
# STEP 4: Add navigation link in base.html
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 4: Adding navigation link in base.html ...")

base_html = TEMPLATES_DIR / "base.html"
if base_html.exists():
    with open(base_html, 'r', encoding='utf-8') as f:
        base_code = f.read()

    if 'documents_library' not in base_code:
        # Find a good place to insert — after Predictions/History link
        # Look for href="history" or similar
        if "url_for('history')" in base_code:
            old_history = re.search(r'<a[^>]*href="\{\{\s*url_for\([\'"]history[\'"]\)\s*\}\}"[^>]*>[^<]*</a>', base_code)
            if old_history:
                history_link = old_history.group(0)
                # Add documents link AFTER history link
                docs_link = '\n            <a href="{{ url_for(\'documents_library\') }}" class="nav-link">📚 Documents</a>'
                base_code = base_code.replace(history_link, history_link + docs_link, 1)
                print("  ✅ Added 'Documents' link in navigation")

        with open(base_html, 'w', encoding='utf-8') as f:
            f.write(base_code)
    else:
        print("  ℹ️  Navigation link already exists")
else:
    print("  ⚠️  base.html not found — skip navigation link")

# ═══════════════════════════════════════════════════════
# Done
# ═══════════════════════════════════════════════════════
print("\n" + "="*65)
print("  ✅ PHASE 3 COMPLETE!")
print("="*65)
print("""
📋 Summary:
  ✅ 5 new routes added to app.py:
     • /documents              → Library page
     • /documents/<id>/view    → View inline
     • /documents/<id>/download → Force download
     • /documents/<id>/delete  → Delete (with confirm)
     • /predictions/<id>/documents → Per-prediction view
  ✅ documents_library.html    → Full library page
  ✅ prediction_documents.html → Per-prediction docs page
  ✅ Navigation link added (📚 Documents)
  ✅ RBAC: institution-scoped (Super Admin sees all)

🚀 Next:
   lsof -ti:5002 | xargs kill -9 && python3 app.py
   Then open: http://127.0.0.1:5002/documents
""")
