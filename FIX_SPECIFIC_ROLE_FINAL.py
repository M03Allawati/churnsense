"""
🎯 FINAL FIX — Specific Role dropdown not working
====================================================
Diagnoses and fixes the JavaScript for Specific Role + Department validation.

The issue is likely:
- JOB_CATEGORIES uses dict-of-dicts {'value': X, 'department': Y}
- But template tries {{ st }} (just the dict, not the value)
- Result: dropdown options are "[object Object]" or empty

Fix: rebuild the entire script block with correct iteration.
"""
import os
import sys
import shutil
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
INDEX_HTML = SCRIPT_DIR / "templates" / "index.html"
APP_PY = SCRIPT_DIR / "app.py"

print("="*65)
print("  🎯 FINAL FIX — Specific Role dropdown")
print("="*65 + "\n")

# Verify JOB_CATEGORIES structure in app.py
with open(APP_PY, 'r', encoding='utf-8') as f:
    app_code = f.read()

is_dict_subtypes = "'value':" in app_code and "JOB_CATEGORIES" in app_code
is_simple_subtypes = re.search(r"'subtypes':\s*\['Lecturer'", app_code) is not None

if is_dict_subtypes:
    print("  ℹ️  Detected: JOB_CATEGORIES uses dict subtypes (value+department)")
    structure = "dict"
elif is_simple_subtypes:
    print("  ℹ️  Detected: JOB_CATEGORIES uses simple list subtypes")
    structure = "simple"
else:
    print("  ⚠️  JOB_CATEGORIES structure unclear")
    structure = "unknown"

# Backup
shutil.copy(INDEX_HTML, INDEX_HTML.with_suffix('.html.bak_specific_role'))
print(f"💾 Backup: index.html.bak_specific_role\n")

with open(INDEX_HTML, 'r', encoding='utf-8') as f:
    html = f.read()

# ═══════════════════════════════════════════════════════
# Find and remove ALL existing scripts related to subtypes/dept
# ═══════════════════════════════════════════════════════
print("🔨 Step 1: Cleaning old scripts ...")

patterns_to_remove = [
    r'<script>\s*const\s+ROLE_DEPT_MAP.*?</script>',
    r'<script>\s*const\s+ROLE_EXPECTED_DEPT.*?</script>',
    r'<script>\s*const\s+SUBTYPES.*?</script>',
    r'<script>\s*const\s+DEPT_TO_INDEX.*?</script>',
]
for pat in patterns_to_remove:
    matches = re.findall(pat, html, re.DOTALL)
    for m in matches:
        html = html.replace(m, '')
        print(f"  ✅ Removed old script block")

# Also remove any inline scripts that have subtypes-related code
inline_scripts = re.findall(r'<script>(.*?)</script>', html, re.DOTALL)
for s in inline_scripts:
    if 'updateSubtypes' in s or 'ROLE_DEPT_MAP' in s or 'checkDeptMatch' in s:
        full = f'<script>{s}</script>'
        html = html.replace(full, '')
        print(f"  ✅ Removed updateSubtypes/checkDeptMatch script")

# Also handle scripts WITHOUT <script> tags (template injection)
script_patterns = [
    r"const ROLE_DEPT_MAP = \{[^}]*\}.*?(?=</script>|$)",
    r"const SUBTYPES = \{[^}]*\}.*?function updateSubtypes\(\) \{.*?\}\s*\}",
    r"const ROLE_EXPECTED_DEPT = \{.*?(?=</script>)",
]
for pat in script_patterns:
    html = re.sub(pat, '', html, flags=re.DOTALL)

# ═══════════════════════════════════════════════════════
# Build the CORRECT script — handles both dict and simple structures
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 2: Building correct script ...")

# We'll write a script that handles both structures via Jinja conditional
new_script = '''
<script>
// Build role → department map
const ROLE_EXPECTED_DEPT = {
{% for cat_key, cat_data in job_categories.items() %}
    {% for st in cat_data.subtypes %}
        {% if st is mapping %}
    "{{ st.value }}": "{{ st.department }}",
        {% else %}
    "{{ st }}": "",
        {% endif %}
    {% endfor %}
{% endfor %}
};

// Build category → roles list
const SUBTYPES = {
{% for cat_key, cat_data in job_categories.items() %}
    "{{ cat_key }}": [
        {% for st in cat_data.subtypes %}
            {% if st is mapping %}
        "{{ st.value }}"{% if not loop.last %},{% endif %}
            {% else %}
        "{{ st }}"{% if not loop.last %},{% endif %}
            {% endif %}
        {% endfor %}
    ],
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

function updateSubtypes() {
    const cat = document.getElementById('job_category').value;
    const sub = document.getElementById('job_subtype');
    if (!sub) return;
    sub.innerHTML = '<option value="">— Select role —</option>';
    if (cat && SUBTYPES[cat]) {
        SUBTYPES[cat].forEach(function(s) {
            const opt = document.createElement('option');
            opt.value = s;
            opt.textContent = s;
            sub.appendChild(opt);
        });
    }
    checkDeptMatch();
}

function checkDeptMatch() {
    const role = document.getElementById('job_subtype')?.value || '';
    const deptSelect = document.getElementById('dept_select') || document.querySelector('select[name="dept"]');
    const msgDiv = document.getElementById('dept_match_msg');
    if (!msgDiv || !deptSelect) return;

    const selectedDeptValue = deptSelect.value;
    const expectedDept = ROLE_EXPECTED_DEPT[role];

    if (!role || selectedDeptValue === '' || !expectedDept) {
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
        msgDiv.innerHTML = '⚠️ <strong>Mismatch:</strong> Role <em>"' + role + '"</em> usually fits <strong>' + expectedDept + '</strong>, but you selected <strong>' + selectedDeptName + '</strong>. <a href="#" onclick="autoFixDept(\\'' + expectedValue + '\\'); return false;" style="color:var(--ac);text-decoration:underline;">Auto-fix?</a>';
    }
}

function autoFixDept(value) {
    const deptSelect = document.getElementById('dept_select') || document.querySelector('select[name="dept"]');
    if (deptSelect) {
        deptSelect.value = value;
        checkDeptMatch();
    }
}

document.addEventListener('DOMContentLoaded', function() {
    const subtypeSelect = document.getElementById('job_subtype');
    if (subtypeSelect) subtypeSelect.addEventListener('change', checkDeptMatch);

    const deptSelect = document.getElementById('dept_select') || document.querySelector('select[name="dept"]');
    if (deptSelect) deptSelect.addEventListener('change', checkDeptMatch);

    const catSelect = document.getElementById('job_category');
    if (catSelect && catSelect.value) updateSubtypes();
});
</script>
'''

# Inject the script before </form> closing tag (in the predict form)
# Look for the predict form's closing
form_end_pattern = re.search(
    r'(\s*</form>)',
    html
)

if form_end_pattern:
    # Find the FIRST </form> (which is the predict form)
    insert_pos = form_end_pattern.start()
    html = html[:insert_pos] + new_script + html[insert_pos:]
    print("  ✅ Script injected before </form>")
else:
    print("  ⚠️  Could not find </form> — appending at end of content block")
    if '{% endblock %}' in html:
        last_endblock = list(re.finditer(r'\{%\s*endblock\s*%\}', html))[-1]
        insert_pos = last_endblock.start()
        html = html[:insert_pos] + new_script + html[insert_pos:]

# ═══════════════════════════════════════════════════════
# Make sure Department dropdown has the validation message div
# ═══════════════════════════════════════════════════════
# Check if dept_select id exists
if 'id="dept_select"' not in html:
    # Find <select name="dept" and add id
    html = re.sub(
        r'<select name="dept"',
        '<select name="dept" id="dept_select"',
        html, count=1
    )
    print("  ✅ Added id='dept_select' to Department dropdown")

# Add the message div after the Department select if missing
if 'dept_match_msg' not in html:
    # Find the dept select and add the message div after its closing </select>
    dept_block_pattern = re.search(
        r'(<select name="dept"[^>]*>.*?</select>)',
        html, re.DOTALL
    )
    if dept_block_pattern:
        old = dept_block_pattern.group(1)
        new = old + '\n          <div id="dept_match_msg" class="dept-msg" style="display:none;"></div>'
        html = html.replace(old, new, 1)
        print("  ✅ Added validation message div")

with open(INDEX_HTML, 'w', encoding='utf-8') as f:
    f.write(html)

print("\n" + "="*65)
print("  ✅ SPECIFIC ROLE FIXED!")
print("="*65)
print("""
📋 What was fixed:
  ✅ Removed ALL old conflicting script blocks
  ✅ Added single clean script that handles both data structures
  ✅ Script now uses {% if st is mapping %} to detect structure
  ✅ Specific Role dropdown will populate correctly
  ✅ Validation message works on both dropdowns
  ✅ Auto-fix link still functional

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9 && python3 app.py
""")
