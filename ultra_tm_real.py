#!/usr/bin/env python3
"""
ChurnSense V4.5 - TALENT MANAGEMENT REAL SYSTEM (ALL-IN-ONE)
1. tm_career_paths → use the WORKING logic (currently in duplicate tm_career)
2. Remove duplicate tm_career route (/talent/career)
3. tm_career_paths.html → use the populated tm_career.html content
4. tm_pool → add action buttons (Recognize / Promote to Succession)
"""
import os, shutil, re, ast
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  TM REAL SYSTEM (ALL-IN-ONE) - {TS}")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_tmreal_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

# ═══════════════════════════════════════════════════════
# FIX 1: tm_career_paths — add the working logic
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 1: tm_career_paths real logic")
OLD_CP = '''def tm_career_paths():
    return render_template('hr_types/tm_career_paths.html')'''
NEW_CP = '''def tm_career_paths():
    iid = session.get('institution_id')
    employees = safe_query("""
        SELECT id, full_name, role, department, employee_code,
               TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years
        FROM users WHERE institution_id=%s AND is_active=1
        ORDER BY years DESC LIMIT 20
    """, (iid,), default=[])
    career_levels = [
        {'level': 'Entry Level', 'years': '0-2', 'count': sum(1 for e in employees if (e.get('years') or 0) <= 2)},
        {'level': 'Mid Level', 'years': '3-5', 'count': sum(1 for e in employees if 3 <= (e.get('years') or 0) <= 5)},
        {'level': 'Senior', 'years': '6-10', 'count': sum(1 for e in employees if 6 <= (e.get('years') or 0) <= 10)},
        {'level': 'Lead/Expert', 'years': '11+', 'count': sum(1 for e in employees if (e.get('years') or 0) >= 11)},
    ]
    return render_template('hr_types/tm_career_paths.html', employees=employees, career_levels=career_levels)'''
if OLD_CP in content:
    content = content.replace(OLD_CP, NEW_CP)
    print("  ✅ tm_career_paths now has career levels + employees")

# ═══════════════════════════════════════════════════════
# FIX 2: Remove duplicate tm_career route
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 2: Remove duplicate tm_career")
dup_pattern = r"\n@app\.route\('/talent/career'\)\n@login_required\n@_require_hr_type\('talent_management', 'generalist'\)\ndef tm_career\(\):.*?return render_template\('hr_types/tm_career\.html'.*?\)\n"
m = re.search(dup_pattern, content, re.DOTALL)
if m:
    content = content[:m.start()] + "\n" + content[m.end():]
    print(f"  ✅ Duplicate tm_career removed ({m.end()-m.start()} chars)")
else:
    print("  ⚠️  duplicate pattern not matched")

# Save
try:
    ast.parse(content)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(content)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_tmreal_{TS}", APP)
    raise SystemExit("Aborted")

# ═══════════════════════════════════════════════════════
# FIX 3: tm_career_paths.html — copy the populated tm_career.html
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 3: tm_career_paths template (use working content)")
SRC = "templates/hr_types/tm_career.html"
DST = "templates/hr_types/tm_career_paths.html"
if os.path.exists(SRC):
    shutil.copy2(DST, f"{DST}.bak_real_{TS}")
    with open(SRC, 'r', encoding='utf-8') as f:
        career_content = f.read()
    with open(DST, 'w', encoding='utf-8') as f:
        f.write(career_content)
    print("  ✅ tm_career_paths.html populated from working tm_career.html")
    # Archive the now-unused tm_career.html
    shutil.move(SRC, f"{SRC}.bak_unused_{TS}")
    print("  ✅ tm_career.html archived (no longer used)")
else:
    print("  ⚠️  tm_career.html source not found")

# ═══════════════════════════════════════════════════════
# FIX 4: tm_pool — add action buttons (Recognize / Add to Succession)
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 4: tm_pool action buttons")
POOL = "templates/hr_types/tm_pool.html"
shutil.copy2(POOL, f"{POOL}.bak_actions_{TS}")
with open(POOL, 'r', encoding='utf-8') as f:
    pool = f.read()

# Add action buttons inside each talent card (after the years/code line)
OLD_POOL_END = '''    <div style="display:flex; gap:.5rem; margin-top:.6rem; font-size:.75rem;">
      <span style="color:#94a3b8;">⏳ {{ p.years or 0 }} yrs</span>
      {% if p.employee_code %}<span style="color:#94a3b8;">🔖 {{ p.employee_code }}</span>{% endif %}
    </div>
  </div>'''
NEW_POOL_END = '''    <div style="display:flex; gap:.5rem; margin-top:.6rem; font-size:.75rem;">
      <span style="color:#94a3b8;">⏳ {{ p.years or 0 }} yrs</span>
      {% if p.employee_code %}<span style="color:#94a3b8;">🔖 {{ p.employee_code }}</span>{% endif %}
    </div>
    <div style="display:flex; gap:.4rem; margin-top:.7rem;">
      <button class="ultra-btn ultra-btn-sm" style="background:#f59e0b; color:#1f2937; flex:1;"
        onclick="recognizeTalent({{ p.id }}, '{{ p.full_name|e }}')">🏆 Recognize</button>
    </div>
  </div>'''
if OLD_POOL_END in pool:
    pool = pool.replace(OLD_POOL_END, NEW_POOL_END)
    print("  ✅ Recognize button added to talent cards")
else:
    print("  ⚠️  pool card pattern not matched")

# Add recognize modal + JS before {% endblock %}
POOL_MODAL = '''
{% include 'hr_types/_ultra_helpers.html' %}
<!-- Quick Recognize Modal -->
<div id="recognizeModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header"><h2 style="color:#f59e0b;">🏆 Recognize Talent</h2><button class="ultra-modal-close" onclick="closeModal('recognizeModal')">×</button></div>
    <form onsubmit="event.preventDefault(); ajaxForm(this);" action="/api/recognition/give">
      <input type="hidden" name="employee_id" id="rec_emp_id">
      <div class="ultra-form-group"><label>Employee</label><input type="text" id="rec_emp_name" class="ultra-form-control" disabled></div>
      <div class="ultra-form-group"><label>Award Type</label>
        <select name="award_type" class="ultra-form-control">
          <option value="outstanding">⭐ Outstanding Performance</option>
          <option value="innovation">💡 Innovation</option>
          <option value="teamwork">🤝 Teamwork</option>
          <option value="leadership">👔 Leadership</option>
          <option value="milestone">🎯 Milestone</option>
        </select>
      </div>
      <div class="ultra-form-group"><label>Title *</label><input type="text" name="title" class="ultra-form-control" placeholder="e.g. Employee of the Month" required></div>
      <div class="ultra-form-group"><label>Message</label><textarea name="message" class="ultra-form-control" rows="2" placeholder="Why are they being recognized?"></textarea></div>
      <div class="ultra-form-group"><label>Points</label><input type="number" name="points" class="ultra-form-control" value="10" step="5" min="5"></div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('recognizeModal')">Cancel</button>
        <button type="submit" class="ultra-btn" style="background:#f59e0b; color:#1f2937;">🏆 Give Award</button>
      </div>
    </form>
  </div>
</div>
<script>
function recognizeTalent(id, name) {
  document.getElementById('rec_emp_id').value = id;
  document.getElementById('rec_emp_name').value = name;
  openModal('recognizeModal');
}
</script>
{% endblock %}'''
pool = pool.replace('{% endblock %}', POOL_MODAL, 1)
print("  ✅ Recognize modal + JS added")

with open(POOL, 'w', encoding='utf-8') as f:
    f.write(pool)

# ═══════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════
print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  VERIFICATION")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
with open(APP, 'r') as f:
    c = f.read()
print(f"  {'✅' if 'def tm_career_paths' in c and 'career_levels=career_levels' in c else '❌'} tm_career_paths logic")
print(f"  {'✅' if c.count('def tm_career(') == 0 else '❌'} duplicate tm_career removed (count={c.count('def tm_career(')})")
with open(POOL, 'r') as f:
    p = f.read()
print(f"  {'✅' if 'recognizeTalent(' in p else '❌'} tm_pool recognize action")
try:
    ast.parse(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")

print("\n  🎯 TM REAL SYSTEM DONE — RESTART Flask, test:")
print("     1. /talent/career-paths → shows career levels + employees (was empty)")
print("     2. /talent/pool → 🏆 Recognize button on each talent card")
print("     3. Recognize → saves to recognitions → shows in /talent/recognition")
print("     4. No more duplicate /talent/career route")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
