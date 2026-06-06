"""
🎨 FIX File Upload Design — Match ChurnSense dark theme
==========================================================
The Phase 2 file upload section was added with light-theme inline styles.
This fixes:
1. Performance Data section (form fields)
2. File Upload section (CV, Certificates, etc.)
3. Job Role section
"""
import os
import sys
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
INDEX_HTML = SCRIPT_DIR / "templates" / "index.html"

print("="*65)
print("  🎨 FIX File Upload + Performance Sections Design")
print("="*65 + "\n")

with open(INDEX_HTML, 'r', encoding='utf-8') as f:
    html = f.read()

# ═══════════════════════════════════════════════════════
# Remove the old light-theme Phase 2 sections + their inline <style>
# ═══════════════════════════════════════════════════════

# Find and remove the old light-theme inline <style> for Phase 2
old_style_pattern = re.search(
    r'<style>\s*\.section-divider\s*\{.*?</style>',
    html, re.DOTALL
)
if old_style_pattern:
    html = html.replace(old_style_pattern.group(0), '')
    print("  ✅ Removed old inline light-theme styles")

# Remove all PHASE 2 section markers and rebuild them properly
# We'll find the existing PHASE 2 sections and replace them
# Markers: "<!-- PHASE 2: Job Role Section" through end of script

phase2_pattern = re.search(
    r'<!--\s*═+\s*-->\s*<!--\s*PHASE 2: Job Role Section.*?</script>',
    html, re.DOTALL
)
if phase2_pattern:
    print(f"  ℹ️  Found old Phase 2 sections — replacing with dark-theme version")
    old_block = phase2_pattern.group(0)
else:
    print("  ⚠️  Phase 2 sections not found in expected format — searching alternate")
    # Try simpler pattern: from "Job Role" header to end of subtypes script
    phase2_pattern = re.search(
        r'(<div\s+class="section-divider".*?</script>)',
        html, re.DOTALL
    )
    if phase2_pattern:
        old_block = phase2_pattern.group(0)
    else:
        old_block = None

# Build the NEW dark-theme version
new_phase2_block = '''
<!-- ═══════════════════════════════════════════════════════ -->
<!-- PHASE 2: Job Role + Performance + Files (Dark Theme)     -->
<!-- ═══════════════════════════════════════════════════════ -->

<!-- Job Role Section -->
<div class="form-section">
    <div class="form-section-head">
        <span class="form-section-icon">💼</span>
        <div>
            <div class="form-section-title">Job Role</div>
            <div class="form-section-sub">Specify the employee's role for accurate analysis</div>
        </div>
    </div>
    <div class="form-grid-2">
        <div class="fg">
            <label>Job Category <span class="req">*</span></label>
            <select name="job_category" id="job_category" onchange="updateSubtypes()">
                <option value="">— Select category —</option>
                {% for key, cat in job_categories.items() %}
                <option value="{{ key }}">{{ cat.label }}</option>
                {% endfor %}
            </select>
        </div>
        <div class="fg">
            <label>Specific Role <span class="req">*</span></label>
            <select name="job_subtype" id="job_subtype">
                <option value="">— Select category first —</option>
            </select>
        </div>
    </div>
</div>

<!-- Performance Data Section -->
<div class="form-section">
    <div class="form-section-head">
        <span class="form-section-icon">📊</span>
        <div>
            <div class="form-section-title">Annual Performance Data</div>
            <div class="form-section-sub">Helps refine prediction accuracy (optional)</div>
        </div>
    </div>
    <div class="form-grid-2">
        <div class="fg">
            <label>Annual Tasks Assigned</label>
            <input type="number" name="tasks_assigned" min="0" placeholder="e.g. 20" value="{{ form.tasks_assigned or '' }}">
        </div>
        <div class="fg">
            <label>Annual Tasks Completed</label>
            <input type="number" name="tasks_completed" min="0" placeholder="e.g. 18" value="{{ form.tasks_completed or '' }}">
        </div>
        <div class="fg">
            <label>Certifications (this year)</label>
            <input type="number" name="certifications_count" min="0" max="50" placeholder="e.g. 2" value="{{ form.certifications_count or '0' }}">
        </div>
        <div class="fg">
            <label>Courses Completed</label>
            <input type="number" name="courses_completed" min="0" max="100" placeholder="e.g. 3" value="{{ form.courses_completed or '0' }}">
        </div>
        <div class="fg">
            <label>Training Hours</label>
            <input type="number" name="training_hours" min="0" max="2000" placeholder="e.g. 40" value="{{ form.training_hours or '0' }}">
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
    </div>
    <div class="fg" style="margin-top:.6rem;">
        <label>Manager Notes</label>
        <textarea name="manager_notes" rows="2" placeholder="Optional review notes from the manager...">{{ form.manager_notes or '' }}</textarea>
    </div>
</div>

<!-- File Uploads Section -->
<div class="form-section">
    <div class="form-section-head">
        <span class="form-section-icon">📎</span>
        <div>
            <div class="form-section-title">Supporting Documents</div>
            <div class="form-section-sub">PDF / DOC / Images — Max 10MB each</div>
        </div>
    </div>
    <div class="upload-grid">
        <label class="upload-tile">
            <input type="file" name="cv_file" accept=".pdf,.doc,.docx" hidden onchange="this.parentElement.querySelector('.upload-name').textContent = this.files[0]?.name || '';">
            <div class="upload-icon">📄</div>
            <div class="upload-label">CV / Resume</div>
            <div class="upload-hint">PDF, DOC, DOCX</div>
            <div class="upload-name"></div>
        </label>
        <label class="upload-tile">
            <input type="file" name="certificate_files" accept=".pdf,.jpg,.jpeg,.png" multiple hidden onchange="this.parentElement.querySelector('.upload-name').textContent = this.files.length + ' file(s) selected';">
            <div class="upload-icon">🏆</div>
            <div class="upload-label">Certificates</div>
            <div class="upload-hint">Multiple allowed</div>
            <div class="upload-name"></div>
        </label>
        <label class="upload-tile">
            <input type="file" name="course_files" accept=".pdf,.doc,.docx,.jpg,.jpeg,.png" multiple hidden onchange="this.parentElement.querySelector('.upload-name').textContent = this.files.length + ' file(s) selected';">
            <div class="upload-icon">📚</div>
            <div class="upload-label">Course Records</div>
            <div class="upload-hint">Multiple allowed</div>
            <div class="upload-name"></div>
        </label>
        <label class="upload-tile">
            <input type="file" name="task_files" accept=".pdf,.doc,.docx,.xlsx,.xls" multiple hidden onchange="this.parentElement.querySelector('.upload-name').textContent = this.files.length + ' file(s) selected';">
            <div class="upload-icon">📋</div>
            <div class="upload-label">Task / KPIs</div>
            <div class="upload-hint">Multiple allowed</div>
            <div class="upload-name"></div>
        </label>
    </div>
</div>

<script>
const SUBTYPES = {
    {% for key, cat in job_categories.items() %}
    "{{ key }}": [{% for st in cat.subtypes %}"{{ st }}"{% if not loop.last %}, {% endif %}{% endfor %}],
    {% endfor %}
};
function updateSubtypes() {
    const cat = document.getElementById('job_category').value;
    const subSelect = document.getElementById('job_subtype');
    subSelect.innerHTML = '<option value="">— Select role —</option>';
    if (cat && SUBTYPES[cat]) {
        SUBTYPES[cat].forEach(s => {
            const opt = document.createElement('option');
            opt.value = s;
            opt.textContent = s;
            subSelect.appendChild(opt);
        });
    }
}
</script>
'''

if old_block:
    html = html.replace(old_block, new_phase2_block, 1)
    print("  ✅ Phase 2 sections replaced with dark-theme version")
elif 'PHASE 2' not in html:
    print("  ⚠️  No Phase 2 block found — please re-run PHASE2_COMPLETE.py first")

# ═══════════════════════════════════════════════════════
# Inject styles in extra_styles block
# ═══════════════════════════════════════════════════════
phase2_styles = '''
.form-section{background:var(--s2);border:1px solid var(--bd);border-radius:var(--r);padding:1.1rem 1.2rem;margin:1rem 0;}
.form-section-head{display:flex;align-items:center;gap:.85rem;margin-bottom:1rem;padding-bottom:.85rem;border-bottom:1px solid var(--bd);}
.form-section-icon{font-size:1.4rem;width:38px;height:38px;background:rgba(59,130,246,.15);border-radius:9px;display:flex;align-items:center;justify-content:center;}
.form-section-title{font-family:var(--fh);font-size:.92rem;font-weight:700;color:var(--text);}
.form-section-sub{font-size:.7rem;color:var(--muted);margin-top:.15rem;}
.form-grid-2{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:.7rem 1rem;}
.req{color:#f87171;}
textarea{background:var(--s2);border:1px solid var(--bd);border-radius:9px;color:var(--text);font-family:var(--fb);font-size:.83rem;padding:.55rem .8rem;outline:none;width:100%;resize:vertical;min-height:60px;}
textarea:focus{border-color:var(--ac);}
textarea::placeholder{color:var(--muted);}

.upload-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:.85rem;}
.upload-tile{background:var(--s1);border:2px dashed var(--bd);border-radius:var(--r);padding:1.2rem .85rem;text-align:center;cursor:pointer;transition:all .15s;}
.upload-tile:hover{border-color:var(--ac);background:rgba(59,130,246,.05);}
.upload-icon{font-size:1.8rem;margin-bottom:.4rem;}
.upload-label{font-family:var(--fh);font-size:.78rem;font-weight:600;color:var(--text);margin-bottom:.2rem;}
.upload-hint{font-size:.62rem;letter-spacing:.05em;text-transform:uppercase;color:var(--muted);}
.upload-name{font-size:.7rem;color:#4ade80;margin-top:.55rem;font-style:italic;word-break:break-all;}
'''

# Add styles inside the extra_styles block (or at end of head_extra)
if '.upload-tile' not in html:
    if '{% block extra_styles %}' in html:
        styles_pattern = re.search(
            r'(\{%\s*block\s+extra_styles\s*%\})(.*?)(\{%\s*endblock\s*%\})',
            html, re.DOTALL
        )
        if styles_pattern:
            full_match = styles_pattern.group(0)
            new_match = (styles_pattern.group(1) + 
                        styles_pattern.group(2) + 
                        phase2_styles + 
                        styles_pattern.group(3))
            html = html.replace(full_match, new_match, 1)
            print("  ✅ Phase 2 styles added to extra_styles block")
        else:
            print("  ⚠️  extra_styles block not found")
    else:
        # Inject in <style> in head_extra
        if '{% block head_extra %}' in html:
            html = html.replace(
                '{% block head_extra %}',
                f'{{% block head_extra %}}\n<style>\n{phase2_styles}\n</style>',
                1
            )
            print("  ✅ Phase 2 styles added to head_extra")

# Save
with open(INDEX_HTML, 'w', encoding='utf-8') as f:
    f.write(html)

print("\n" + "="*65)
print("  ✅ FILE UPLOAD DESIGN FIXED!")
print("="*65)
print("""
📋 New design:
  ✅ Dark theme cards (.form-section)
  ✅ Icon badges (matches sidebar style)
  ✅ Upload tiles with hover effect
  ✅ Selected file name shown in green
  ✅ Consistent typography (Syne + DM Sans)

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9 && python3 app.py
""")
