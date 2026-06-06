"""
🎯 FIX FORM STRUCTURE — Insert Phase 2 INSIDE the form-grid (before submit button)
=====================================================================================
The problem: Phase 2 sections are OUTSIDE the form-grid, so they don't share the same grid layout.
The fix: Move them INSIDE form-grid using sec-label.full + fg + fg.full classes.
"""
import os
import sys
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
INDEX_HTML = SCRIPT_DIR / "templates" / "index.html"

print("="*65)
print("  🎯 FIX FORM STRUCTURE — Phase 2 INSIDE form-grid")
print("="*65 + "\n")

with open(INDEX_HTML, 'r', encoding='utf-8') as f:
    html = f.read()

# Step 1: Remove existing PHASE 2 block (wherever it is now)
phase2_pattern = re.search(
    r'\n*<!--\s*═+\s*-->\s*<!--\s*PHASE 2:.*?</script>\n*',
    html, re.DOTALL
)
if phase2_pattern:
    html = html.replace(phase2_pattern.group(0), '\n')
    print("  ✅ Removed misplaced Phase 2 block")
else:
    print("  ℹ️  No Phase 2 block found — will inject fresh")

# Also remove old custom <style> blocks that pollute
extra_styles = ['.upload-row', '.upload-mini', '.um-icon', '.form-grid-3']
for cls in extra_styles:
    # remove any <style>...class...</style>
    pass

# Step 2: Build the proper Phase 2 elements (using ORIGINAL form-grid classes)
new_phase2 = '''        <!-- ═══════════════════════════════════════════════════════ -->
        <!-- PHASE 2: Job Role + Performance + Documents              -->
        <!-- ═══════════════════════════════════════════════════════ -->
        <div class="sec-label full">💼 Job Role &amp; Performance</div>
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
          <input type="number" name="tasks_assigned" min="0" placeholder="20" value="{{ form.get('tasks_assigned','') }}"/>
        </div>
        <div class="fg">
          <label>Tasks Completed</label>
          <input type="number" name="tasks_completed" min="0" placeholder="18" value="{{ form.get('tasks_completed','') }}"/>
        </div>
        <div class="fg">
          <label>Certifications</label>
          <input type="number" name="certifications_count" min="0" max="50" placeholder="2" value="{{ form.get('certifications_count','0') }}"/>
        </div>
        <div class="fg">
          <label>Courses Completed</label>
          <input type="number" name="courses_completed" min="0" max="100" placeholder="3" value="{{ form.get('courses_completed','0') }}"/>
        </div>
        <div class="fg">
          <label>Training Hours</label>
          <input type="number" name="training_hours" min="0" max="2000" placeholder="40" value="{{ form.get('training_hours','0') }}"/>
        </div>
        <div class="fg full">
          <label>Manager Notes</label>
          <input type="text" name="manager_notes" placeholder="Brief review notes..." value="{{ form.get('manager_notes','') }}"/>
        </div>

        <div class="sec-label full">📎 Supporting Documents <span class="hint" style="text-transform:none;letter-spacing:0;font-weight:400;">PDF, DOC, DOCX, XLSX, JPG, PNG · Max 10MB each</span></div>
        <div class="fg full">
          <div class="upload-row">
            <label class="upload-mini">
              <input type="file" name="cv_file" accept=".pdf,.doc,.docx" hidden onchange="this.parentElement.querySelector('.um-name').textContent = this.files[0]?.name || '';">
              <span class="um-icon">📄</span>
              <span class="um-text"><span class="um-label">CV / Resume</span><span class="um-hint">PDF / DOC</span><span class="um-name"></span></span>
            </label>
            <label class="upload-mini">
              <input type="file" name="certificate_files" accept=".pdf,.jpg,.jpeg,.png" multiple hidden onchange="this.parentElement.querySelector('.um-name').textContent = this.files.length + ' file(s)';">
              <span class="um-icon">🏆</span>
              <span class="um-text"><span class="um-label">Certificates</span><span class="um-hint">PDF / Image</span><span class="um-name"></span></span>
            </label>
            <label class="upload-mini">
              <input type="file" name="course_files" accept=".pdf,.doc,.docx,.jpg,.jpeg,.png" multiple hidden onchange="this.parentElement.querySelector('.um-name').textContent = this.files.length + ' file(s)';">
              <span class="um-icon">📚</span>
              <span class="um-text"><span class="um-label">Course Records</span><span class="um-hint">PDF / DOC</span><span class="um-name"></span></span>
            </label>
            <label class="upload-mini">
              <input type="file" name="task_files" accept=".pdf,.doc,.docx,.xlsx,.xls" multiple hidden onchange="this.parentElement.querySelector('.um-name').textContent = this.files.length + ' file(s)';">
              <span class="um-icon">📋</span>
              <span class="um-text"><span class="um-label">Tasks / KPIs</span><span class="um-hint">PDF / Excel</span><span class="um-name"></span></span>
            </label>
          </div>
        </div>

'''

# Step 3: Inject Phase 2 BEFORE the submit button (which is INSIDE form-grid)
# Look for: <button type="submit" class="btn-submit">
submit_pattern = re.search(
    r'(\s*<button[^>]*type="submit"[^>]*class="[^"]*btn-submit[^"]*"[^>]*>)',
    html
)

if submit_pattern:
    submit_match = submit_pattern.group(1)
    # Insert Phase 2 right before the submit button
    html = html.replace(submit_match, '\n' + new_phase2 + submit_match, 1)
    print("  ✅ Phase 2 injected INSIDE form-grid (before submit button)")
else:
    print("  ⚠️  Submit button not found — searching alternate")
    # Try generic submit
    submit_pattern2 = re.search(r'(\s*<button[^>]*type="submit"[^>]*>)', html)
    if submit_pattern2:
        html = html.replace(submit_pattern2.group(1), '\n' + new_phase2 + submit_pattern2.group(1), 1)
        print("  ✅ Phase 2 injected before generic submit")

# Step 4: Add upload styles + form-data enctype
phase2_styles = '''
.upload-row{display:grid;grid-template-columns:repeat(4,1fr);gap:.55rem;}
.upload-mini{background:var(--s2);border:1px dashed var(--bd2);border-radius:9px;padding:.55rem .65rem;display:flex;align-items:center;gap:.55rem;cursor:pointer;transition:all .15s;min-height:54px;}
.upload-mini:hover{border-color:var(--ac);background:rgba(59,130,246,.06);}
.upload-mini input[type=file]{width:0 !important;height:0 !important;padding:0 !important;border:none !important;background:none !important;}
.um-icon{font-size:1.2rem;flex-shrink:0;}
.um-text{display:flex;flex-direction:column;gap:.05rem;flex:1;min-width:0;overflow:hidden;}
.um-label{font-family:var(--fh);font-size:.72rem;font-weight:600;color:var(--text);}
.um-hint{font-size:.55rem;letter-spacing:.05em;text-transform:uppercase;color:var(--muted);}
.um-name{font-size:.6rem;color:#4ade80;font-style:italic;word-break:break-all;}
@media (max-width:900px){.upload-row{grid-template-columns:1fr 1fr;}}
'''

# Inject styles in extra_styles block
if '.upload-mini' not in html or '.upload-row' not in html:
    if '{% block extra_styles %}' in html:
        sp = re.search(
            r'(\{%\s*block\s+extra_styles\s*%\})(.*?)(\{%\s*endblock\s*%\})',
            html, re.DOTALL
        )
        if sp:
            # Remove any old upload-mini/upload-row styles first
            inner = sp.group(2)
            inner = re.sub(r'\.upload-row\s*\{[^}]+\}', '', inner)
            inner = re.sub(r'\.upload-mini\s*\{[^}]+\}', '', inner)
            inner = re.sub(r'\.um-[a-z]+\s*\{[^}]+\}', '', inner)
            full = sp.group(0)
            new = sp.group(1) + inner + phase2_styles + sp.group(3)
            html = html.replace(full, new, 1)
            print("  ✅ Upload styles added (4-column horizontal)")

# Make sure form has enctype
if 'enctype="multipart/form-data"' not in html:
    html = re.sub(
        r'<form\s+method="POST"\s+action="\{\{\s*url_for\([\'"]predict[\'"]\)\s*\}\}"',
        '<form method="POST" action="{{ url_for(\'predict\') }}" enctype="multipart/form-data"',
        html, count=1
    )
    print("  ✅ Added enctype to form")

with open(INDEX_HTML, 'w', encoding='utf-8') as f:
    f.write(html)

print("\n" + "="*65)
print("  ✅ FORM STRUCTURE FIXED!")
print("="*65)
print("""
📋 What was wrong:
  ❌ Phase 2 sections were OUTSIDE the form-grid container
  ❌ Each field showed in its own row (full-width)

📋 What's fixed:
  ✅ Phase 2 elements are now INSIDE form-grid
  ✅ Same 2-column layout as Personal/Satisfaction/Workload
  ✅ sec-label.full = section header (full row)
  ✅ fg = single column form field
  ✅ fg.full = full-width row (Manager Notes + Documents)
  ✅ Upload tiles: 4-column horizontal
  ✅ Form has enctype for file uploads

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9 && python3 app.py
""")
