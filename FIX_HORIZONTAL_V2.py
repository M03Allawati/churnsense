"""
🎯 FIX V2 — Use ORIGINAL .form-grid (2 columns) like rest of form
====================================================================
"""
import os
import sys
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
INDEX_HTML = SCRIPT_DIR / "templates" / "index.html"

print("="*65)
print("  🎯 FIX V2 — Match original form-grid layout")
print("="*65 + "\n")

with open(INDEX_HTML, 'r', encoding='utf-8') as f:
    html = f.read()

# Find existing PHASE 2 block
phase2_pattern = re.search(
    r'(<!--\s*═+\s*-->\s*<!--\s*PHASE 2:.*?</script>)',
    html, re.DOTALL
)

if not phase2_pattern:
    print("  ❌ Phase 2 block not found")
    sys.exit(1)

# NEW: Use .form-grid (existing 2-column) + .fg.full for full-width
new_block = '''
<!-- ═══════════════════════════════════════════════════════ -->
<!-- PHASE 2: Compact (uses original .form-grid)              -->
<!-- ═══════════════════════════════════════════════════════ -->

<div class="sec-label">💼 Job Role &amp; Performance</div>
<div class="form-grid">
    <div class="fg">
        <label>Job Category</label>
        <select name="job_category" id="job_category" onchange="updateSubtypes()">
            <option value="">— Select —</option>
            {% for key, cat in job_categories.items() %}
            <option value="{{ key }}">{{ cat.label }}</option>
            {% endfor %}
        </select>
    </div>
    <div class="fg">
        <label>Specific Role</label>
        <select name="job_subtype" id="job_subtype">
            <option value="">— Pick category first —</option>
        </select>
    </div>
    <div class="fg">
        <label>Skills Rating (1–5)</label>
        <select name="skills_score">
            <option value="">— Optional —</option>
            <option value="1">1 — Beginner</option>
            <option value="2">2 — Below Average</option>
            <option value="3">3 — Average</option>
            <option value="4">4 — Good</option>
            <option value="5">5 — Excellent</option>
        </select>
    </div>
    <div class="fg">
        <label>Tasks Assigned</label>
        <input type="number" name="tasks_assigned" min="0" placeholder="20" value="{{ form.tasks_assigned or '' }}">
    </div>
    <div class="fg">
        <label>Tasks Completed</label>
        <input type="number" name="tasks_completed" min="0" placeholder="18" value="{{ form.tasks_completed or '' }}">
    </div>
    <div class="fg">
        <label>Certifications</label>
        <input type="number" name="certifications_count" min="0" max="50" placeholder="2" value="{{ form.certifications_count or '0' }}">
    </div>
    <div class="fg">
        <label>Courses Completed</label>
        <input type="number" name="courses_completed" min="0" max="100" placeholder="3" value="{{ form.courses_completed or '0' }}">
    </div>
    <div class="fg">
        <label>Training Hours</label>
        <input type="number" name="training_hours" min="0" max="2000" placeholder="40" value="{{ form.training_hours or '0' }}">
    </div>
    <div class="fg full">
        <label>Manager Notes</label>
        <input type="text" name="manager_notes" placeholder="Brief review notes..." value="{{ form.manager_notes or '' }}">
    </div>
</div>

<div class="sec-label">📎 Supporting Documents <span class="hint">PDF, DOC, DOCX, XLSX, JPG, PNG · Max 10MB each</span></div>
<div class="upload-row">
    <label class="upload-mini">
        <input type="file" name="cv_file" accept=".pdf,.doc,.docx" hidden onchange="this.parentElement.querySelector('.um-name').textContent = this.files[0]?.name || '';">
        <span class="um-icon">📄</span>
        <span class="um-text">
            <span class="um-label">CV / Resume</span>
            <span class="um-hint">PDF / DOC</span>
            <span class="um-name"></span>
        </span>
    </label>
    <label class="upload-mini">
        <input type="file" name="certificate_files" accept=".pdf,.jpg,.jpeg,.png" multiple hidden onchange="this.parentElement.querySelector('.um-name').textContent = this.files.length + ' file(s)';">
        <span class="um-icon">🏆</span>
        <span class="um-text">
            <span class="um-label">Certificates</span>
            <span class="um-hint">PDF / Image</span>
            <span class="um-name"></span>
        </span>
    </label>
    <label class="upload-mini">
        <input type="file" name="course_files" accept=".pdf,.doc,.docx,.jpg,.jpeg,.png" multiple hidden onchange="this.parentElement.querySelector('.um-name').textContent = this.files.length + ' file(s)';">
        <span class="um-icon">📚</span>
        <span class="um-text">
            <span class="um-label">Course Records</span>
            <span class="um-hint">PDF / DOC</span>
            <span class="um-name"></span>
        </span>
    </label>
    <label class="upload-mini">
        <input type="file" name="task_files" accept=".pdf,.doc,.docx,.xlsx,.xls" multiple hidden onchange="this.parentElement.querySelector('.um-name').textContent = this.files.length + ' file(s)';">
        <span class="um-icon">📋</span>
        <span class="um-text">
            <span class="um-label">Tasks / KPIs</span>
            <span class="um-hint">PDF / Excel</span>
            <span class="um-name"></span>
        </span>
    </label>
</div>

<script>
const SUBTYPES = {
    {% for key, cat in job_categories.items() %}
    "{{ key }}": [{% for st in cat.subtypes %}"{{ st }}"{% if not loop.last %}, {% endif %}{% endfor %}],
    {% endfor %}
};
function updateSubtypes() {
    const cat = document.getElementById('job_category').value;
    const sub = document.getElementById('job_subtype');
    sub.innerHTML = '<option value="">— Select role —</option>';
    if (cat && SUBTYPES[cat]) {
        SUBTYPES[cat].forEach(s => {
            const opt = document.createElement('option');
            opt.value = s; opt.textContent = s;
            sub.appendChild(opt);
        });
    }
}
</script>
'''

html = html.replace(phase2_pattern.group(0), new_block, 1)
print("  ✅ Replaced with .form-grid (2-col) layout matching original")

# Replace upload styles to be horizontal grid (4 columns)
new_styles = '''
.upload-row{display:grid;grid-template-columns:repeat(4,1fr);gap:.55rem;}
.upload-mini{background:var(--s2);border:1px dashed var(--bd2);border-radius:9px;padding:.6rem .7rem;display:flex;align-items:center;gap:.6rem;cursor:pointer;transition:all .15s;}
.upload-mini:hover{border-color:var(--ac);background:rgba(59,130,246,.06);}
.um-icon{font-size:1.2rem;flex-shrink:0;}
.um-text{display:flex;flex-direction:column;gap:.05rem;flex:1;min-width:0;overflow:hidden;}
.um-label{font-family:var(--fh);font-size:.72rem;font-weight:600;color:var(--text);}
.um-hint{font-size:.55rem;letter-spacing:.05em;text-transform:uppercase;color:var(--muted);}
.um-name{font-size:.6rem;color:#4ade80;font-style:italic;word-break:break-all;}
@media (max-width:900px){.upload-row{grid-template-columns:1fr 1fr;}}
'''

# Remove old phase 2 styles and inject new ones
old_styles_pattern = re.search(
    r'\.form-grid-3\s*\{[^}]+\}.*?\.um-name\s*\{[^}]+\}',
    html, re.DOTALL
)
if old_styles_pattern:
    html = html.replace(old_styles_pattern.group(0), new_styles)
    print("  ✅ Old styles replaced with horizontal 4-column upload grid")
elif '.upload-row' not in html:
    if '{% block extra_styles %}' in html:
        sp = re.search(
            r'(\{%\s*block\s+extra_styles\s*%\})(.*?)(\{%\s*endblock\s*%\})',
            html, re.DOTALL
        )
        if sp:
            full = sp.group(0)
            new = sp.group(1) + sp.group(2) + new_styles + sp.group(3)
            html = html.replace(full, new, 1)
            print("  ✅ Styles added")

with open(INDEX_HTML, 'w', encoding='utf-8') as f:
    f.write(html)

print("\n" + "="*65)
print("  ✅ HORIZONTAL LAYOUT APPLIED!")
print("="*65)
print("""
📋 New layout:
  ✅ Form fields: 2 columns (matching original)
  ✅ Upload tiles: 4 columns horizontal row
  ✅ Manager Notes: full-width row (using .fg.full)
  ✅ Section headers: .sec-label (matching original blue underline)
  ✅ All compact and aligned

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9 && python3 app.py
""")
