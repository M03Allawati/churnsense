"""
🎯 SMART VALIDATION — Department/Job Role/Specific Role Consistency Check
=============================================================================
- Department stays as a manual dropdown (kept as-is)
- Job Category dropdown (manual)
- Specific Role dropdown (filtered by Category)
- VALIDATION: Live check if Department matches expected for chosen Role

Behavior:
- ✅ Match: Green checkmark + "Looks consistent"
- ⚠️ Mismatch: RED warning showing expected department + suggestion to edit
- User can still submit (warning is informational)
"""
import os
import sys
import shutil
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
INDEX_HTML = SCRIPT_DIR / "templates" / "index.html"

print("="*65)
print("  🎯 SMART VALIDATION — Department vs Job Role consistency")
print("="*65 + "\n")

# Backups
shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_validation'))
shutil.copy(INDEX_HTML, INDEX_HTML.with_suffix('.html.bak_validation'))
print("💾 Backups created\n")

# ═══════════════════════════════════════════════════════
# STEP 1: Restore original Department dropdown in HTML
# ═══════════════════════════════════════════════════════
print("🔨 Step 1: Restoring Department dropdown ...\n")

with open(INDEX_HTML, 'r', encoding='utf-8') as f:
    html = f.read()

# Look for the read-only display version we created before
old_dept_display = re.search(
    r'<div class="fg">\s*<label>Department\s*<span class="hint"[^>]*>\(auto-set from role\)</span></label>\s*<input type="text" id="dept_display"[^>]*>\s*<input type="hidden" name="dept" id="dept_hidden"[^>]*>\s*</div>',
    html, re.DOTALL
)

restored_dept = '''<div class="fg">
          <label>Department</label>
          <select name="dept" id="dept_select" required onchange="checkDeptMatch()">
            <option value="" disabled {% if not form.get('dept') %}selected{% endif %}>Select</option>
            <option value="0" {% if form.get('dept')=='0' %}selected{% endif %}>Finance</option>
            <option value="1" {% if form.get('dept')=='1' %}selected{% endif %}>HR</option>
            <option value="2" {% if form.get('dept')=='2' %}selected{% endif %}>IT</option>
            <option value="3" {% if form.get('dept')=='3' %}selected{% endif %}>Sales</option>
            <option value="4" {% if form.get('dept')=='4' %}selected{% endif %}>Education</option>
            <option value="5" {% if form.get('dept')=='5' %}selected{% endif %}>Administration</option>
            <option value="6" {% if form.get('dept')=='6' %}selected{% endif %}>Operations</option>
            <option value="7" {% if form.get('dept')=='7' %}selected{% endif %}>Marketing</option>
          </select>
          <div id="dept_match_msg" class="dept-msg" style="display:none;"></div>
        </div>'''

if old_dept_display:
    html = html.replace(old_dept_display.group(0), restored_dept)
    print("  ✅ Restored Department dropdown (now with 8 options + validation msg)")
else:
    # Maybe Department dropdown still exists from original — just expand its options
    old_dept_simple = re.search(
        r'<div class="fg">\s*<label>Department</label>\s*<select name="dept"[^>]*>.*?</select>\s*</div>',
        html, re.DOTALL
    )
    if old_dept_simple:
        html = html.replace(old_dept_simple.group(0), restored_dept)
        print("  ✅ Expanded original Department dropdown to 8 options + added validation msg")
    else:
        print("  ⚠️  Could not find Department dropdown")

# ═══════════════════════════════════════════════════════
# STEP 2: Update the JavaScript to handle validation
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 2: Adding validation JavaScript ...\n")

# Find the current SUBTYPES script
script_pattern = re.search(
    r"const ROLE_DEPT_MAP = \{.*?\}\)",
    html, re.DOTALL
)
if not script_pattern:
    script_pattern = re.search(
        r"const SUBTYPES = \{.*?function updateSubtypes\(\) \{.*?\}\s*\}",
        html, re.DOTALL
    )

new_script = '''const ROLE_EXPECTED_DEPT = {
    {% for cat_key, cat_data in job_categories.items() %}
    {% for st in cat_data.subtypes %}
    "{{ st.value }}": "{{ st.department }}",
    {% endfor %}
    {% endfor %}
};
const DEPT_VALUE_TO_NAME = {
    '0':'Finance','1':'HR','2':'IT','3':'Sales',
    '4':'Education','5':'Administration','6':'Operations','7':'Marketing'
};
const DEPT_NAME_TO_VALUE = {
    'Finance':'0','HR':'1','IT':'2','Sales':'3',
    'Education':'4','Administration':'5','Operations':'6','Marketing':'7','Library':'7'
};
const SUBTYPES = {
    {% for cat_key, cat_data in job_categories.items() %}
    "{{ cat_key }}": [{% for st in cat_data.subtypes %}"{{ st.value }}"{% if not loop.last %}, {% endif %}{% endfor %}],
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
    checkDeptMatch();
}

function checkDeptMatch() {
    const role = document.getElementById('job_subtype')?.value;
    const deptSelect = document.getElementById('dept_select');
    const msgDiv = document.getElementById('dept_match_msg');
    if (!msgDiv || !deptSelect) return;

    const selectedDeptValue = deptSelect.value;
    const expectedDept = ROLE_EXPECTED_DEPT[role];

    // Hide if role not selected yet or department not selected yet
    if (!role || selectedDeptValue === '') {
        msgDiv.style.display = 'none';
        return;
    }

    const selectedDeptName = DEPT_VALUE_TO_NAME[selectedDeptValue];
    const expectedValue = DEPT_NAME_TO_VALUE[expectedDept];

    msgDiv.style.display = 'block';
    if (selectedDeptValue === expectedValue) {
        msgDiv.className = 'dept-msg dept-ok';
        msgDiv.innerHTML = '✅ Department matches the selected role';
    } else {
        msgDiv.className = 'dept-msg dept-warn';
        msgDiv.innerHTML = `⚠️ <strong>Mismatch:</strong> Role <em>"${role}"</em> usually fits <strong>${expectedDept}</strong>, but you selected <strong>${selectedDeptName}</strong>. <a href="#" onclick="autoFixDept('${expectedValue}'); return false;" style="color:var(--ac);text-decoration:underline;">Auto-fix?</a>`;
    }
}

function autoFixDept(value) {
    const deptSelect = document.getElementById('dept_select');
    if (deptSelect) {
        deptSelect.value = value;
        checkDeptMatch();
    }
}

document.addEventListener('DOMContentLoaded', function() {
    const subtypeSelect = document.getElementById('job_subtype');
    if (subtypeSelect) {
        subtypeSelect.addEventListener('change', checkDeptMatch);
    }
    const deptSelect = document.getElementById('dept_select');
    if (deptSelect) {
        deptSelect.addEventListener('change', checkDeptMatch);
    }
})'''

if script_pattern:
    html = html.replace(script_pattern.group(0), new_script)
    print("  ✅ Validation JavaScript added")
else:
    # Inject before </form> or end of phase 2 block
    if '</script>' in html:
        # Find the last script tag in our phase 2 area
        html = html.replace('</script>', '</script>\n<script>\n' + new_script + '\n</script>', 1)
        print("  ✅ Validation script injected")

# ═══════════════════════════════════════════════════════
# STEP 3: Add CSS for the validation messages
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 3: Adding validation styles ...\n")

validation_css = '''
.dept-msg{margin-top:.4rem;padding:.5rem .7rem;border-radius:7px;font-size:.7rem;line-height:1.4;}
.dept-msg.dept-ok{background:rgba(34,197,94,.1);border:1px solid rgba(34,197,94,.25);color:#4ade80;}
.dept-msg.dept-warn{background:rgba(239,68,68,.1);border:1px solid rgba(239,68,68,.3);color:#fca5a5;animation:shake .3s ease;}
.dept-msg.dept-warn strong{color:#f87171;}
.dept-msg.dept-warn em{color:#fef3c7;font-style:normal;font-weight:600;}
@keyframes shake{0%,100%{transform:translateX(0);}25%{transform:translateX(-3px);}75%{transform:translateX(3px);}}
'''

if '.dept-msg' not in html:
    if '{% block extra_styles %}' in html:
        sp = re.search(
            r'(\{%\s*block\s+extra_styles\s*%\})(.*?)(\{%\s*endblock\s*%\})',
            html, re.DOTALL
        )
        if sp:
            full = sp.group(0)
            new = sp.group(1) + sp.group(2) + validation_css + sp.group(3)
            html = html.replace(full, new, 1)
            print("  ✅ Validation CSS added")

with open(INDEX_HTML, 'w', encoding='utf-8') as f:
    f.write(html)

# ═══════════════════════════════════════════════════════
# STEP 4: Update app.py — remove auto-derivation, accept user's dept
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 4: Reverting auto-derivation in app.py ...\n")

with open(APP_PY, 'r', encoding='utf-8') as f:
    code = f.read()

# Revert the auto-derive block back to manual department
old_auto = '''# ── Department auto-derived from Specific Role ──
            job_subtype_temp = form.get('job_subtype', '').strip()
            if job_subtype_temp:
                dept_name = get_department_from_role(job_subtype_temp)
                dept = get_department_index(dept_name)
            else:
                dept = int(form.get('dept', 5))  # fallback
                dept_name = None'''

new_manual = "dept        = int(form['dept'])"

if old_auto in code:
    code = code.replace(old_auto, new_manual)
    print("  ✅ Reverted to manual Department selection (user's choice)")

# Revert the dept_name conditional back to original
old_dept_name_cond = """if not dept_name:
            dept_name = DEPT_LABELS.get(dept, '')"""
new_dept_name_orig = "dept_name       = DEPT_LABELS.get(dept, '')"
if old_dept_name_cond in code:
    code = code.replace(old_dept_name_cond, new_dept_name_orig)
    print("  ✅ dept_name uses DEPT_LABELS directly")

with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(code)

print("\n" + "="*65)
print("  ✅ SMART VALIDATION APPLIED!")
print("="*65)
print("""
📋 How it works:

  1. User selects Job Category (e.g., Academic)
  2. User selects Specific Role (e.g., Professor)
  3. User selects Department (e.g., Education)

  4. Live validation:
     ✅ Match     → Green: "Department matches the selected role"
     ⚠️ Mismatch → Red: "Role 'Professor' usually fits Education,
                          but you selected HR. [Auto-fix?]"

  5. User can:
     - Click "Auto-fix?" to switch Department automatically
     - Or keep their choice and submit anyway
     - Form does NOT block submission (just informational)

📋 Department options expanded to 8:
  Finance · HR · IT · Sales · Education · Administration · Operations · Marketing

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9 && python3 app.py
""")
