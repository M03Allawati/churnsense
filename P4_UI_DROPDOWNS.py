"""
🎯 PHASE 4 — UI Templates for Dynamic Departments
======================================================
Updates:
  1. /employees/new — department becomes dropdown from DB
  2. /employees/edit — same
  3. Updates app.py routes to pass available_departments

Adds the dropdown logic with optgroups (Academic/Administrative/Support).
"""
import ast
import re
import sys
import shutil
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*72)
print("  🎯 PHASE 4 — UI Departments Dropdown")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_p4_ui'))
print("💾 Backup: app.py.bak_p4_ui\n")

# ═══════════════════════════════════════════════════════════════
# STEP 1: Update /employees/new route to pass departments
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Updating /employees/new route ...\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# Find employee_new function
emp_new_pos = code.find('def employee_new(')
if emp_new_pos > 0:
    # Find render_template call
    render_match = re.search(
        r"return render_template\(['\"]employee_new\.html['\"][^)]+\)",
        code[emp_new_pos:emp_new_pos+5000]
    )
    if render_match:
        absolute_pos = emp_new_pos + render_match.start()

        # Get indent of return
        line_start = code.rfind('\n', 0, absolute_pos) + 1
        indent = code[line_start:absolute_pos]

        # Check if not already injected
        chunk = code[emp_new_pos:emp_new_pos+5000]
        if 'available_departments' not in chunk:
            injection = (
                f"# Get departments for dropdown\n"
                f"{indent}available_departments = get_departments_for_institution(iid)\n"
                f"{indent}"
            )
            code = code[:absolute_pos] + injection + code[absolute_pos:]

            # Add to render_template
            code = re.sub(
                r"(return render_template\(['\"]employee_new\.html['\"][^)]+)\)",
                r"\1, available_departments=available_departments)",
                code, count=1
            )
            print("  ✅ /employees/new now passes available_departments")
        else:
            print("  ℹ️  Already updated")

# ═══════════════════════════════════════════════════════════════
# STEP 2: Update /employees/edit route similarly
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Updating /employees/<id>/edit route ...\n")

emp_edit_pos = code.find('def employee_edit(')
if emp_edit_pos > 0:
    render_match = re.search(
        r"return render_template\(['\"]employee_edit\.html['\"][^)]+\)",
        code[emp_edit_pos:emp_edit_pos+5000]
    )
    if render_match:
        absolute_pos = emp_edit_pos + render_match.start()
        line_start = code.rfind('\n', 0, absolute_pos) + 1
        indent = code[line_start:absolute_pos]

        chunk = code[emp_edit_pos:emp_edit_pos+5000]
        if 'available_departments' not in chunk:
            injection = (
                f"# Get departments for dropdown\n"
                f"{indent}available_departments = get_departments_for_institution(iid)\n"
                f"{indent}"
            )
            code = code[:absolute_pos] + injection + code[absolute_pos:]

            code = re.sub(
                r"(return render_template\(['\"]employee_edit\.html['\"][^)]+)\)",
                r"\1, available_departments=available_departments)",
                code, count=1
            )
            print("  ✅ /employees/edit now passes available_departments")
        else:
            print("  ℹ️  Already updated")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("\n  ✅ app.py is VALID")
except SyntaxError as e:
    print(f"\n  ❌ Syntax: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# STEP 3: Update employee_new.html
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 3: Updating employee_new.html ...\n")

EMP_NEW = TEMPLATES_DIR / "employee_new.html"
if EMP_NEW.exists():
    shutil.copy(EMP_NEW, EMP_NEW.with_suffix('.html.bak_p4'))
    with open(EMP_NEW, 'r') as f:
        html = f.read()

    # Find department field — could be <input> or <select>
    patterns = [
        # Pattern: <input ... name="department" ...>
        (
            re.compile(r'<input([^>]*?)name=["\']department["\']([^>]*?)>', re.IGNORECASE),
            'input'
        ),
        # Pattern: <select name="department" ...> ... </select>
        (
            re.compile(r'<select([^>]*?)name=["\']department["\']([^>]*?)>.*?</select>', re.DOTALL | re.IGNORECASE),
            'select'
        ),
    ]

    new_field = '''<select name="department" required onchange="document.getElementById('dept_id_hidden_new').value=this.options[this.selectedIndex].dataset.deptId||'';">
        <option value="" disabled {% if not form.department %}selected{% endif %}>— Select Department —</option>
        {% if available_departments %}
          {%- set ns = namespace(current_cat='') -%}
          {% for d in available_departments %}
            {% if d.category != ns.current_cat %}
              {% if ns.current_cat %}</optgroup>{% endif %}
              <optgroup label="{{ d.category|upper }}">
              {%- set ns.current_cat = d.category -%}
            {% endif %}
            <option value="{{ d.name }}" data-dept-id="{{ d.id }}" {% if form.department == d.name %}selected{% endif %}>{{ d.name }} ({{ d.code }})</option>
          {% endfor %}
          {% if ns.current_cat %}</optgroup>{% endif %}
        {% endif %}
      </select>
      <input type="hidden" name="department_id" id="dept_id_hidden_new" value="{{ form.department_id or '' }}">'''

    replaced = False
    for pat, kind in patterns:
        m = pat.search(html)
        if m:
            html = html.replace(m.group(0), new_field, 1)
            print(f"  ✅ Replaced {kind} with dropdown in employee_new.html")
            replaced = True
            break

    if replaced:
        with open(EMP_NEW, 'w') as f:
            f.write(html)
    else:
        print("  ⚠️  Could not find department field in employee_new.html")

# ═══════════════════════════════════════════════════════════════
# STEP 4: Update employee_edit.html (same logic)
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 4: Updating employee_edit.html ...\n")

EMP_EDIT = TEMPLATES_DIR / "employee_edit.html"
if EMP_EDIT.exists():
    shutil.copy(EMP_EDIT, EMP_EDIT.with_suffix('.html.bak_p4'))
    with open(EMP_EDIT, 'r') as f:
        html = f.read()

    new_field_edit = '''<select name="department" required onchange="document.getElementById('dept_id_hidden_edit').value=this.options[this.selectedIndex].dataset.deptId||'';">
        <option value="" disabled>— Select Department —</option>
        {% if available_departments %}
          {%- set ns = namespace(current_cat='') -%}
          {% for d in available_departments %}
            {% if d.category != ns.current_cat %}
              {% if ns.current_cat %}</optgroup>{% endif %}
              <optgroup label="{{ d.category|upper }}">
              {%- set ns.current_cat = d.category -%}
            {% endif %}
            <option value="{{ d.name }}" data-dept-id="{{ d.id }}" {% if emp.department == d.name %}selected{% endif %}>{{ d.name }} ({{ d.code }})</option>
          {% endfor %}
          {% if ns.current_cat %}</optgroup>{% endif %}
        {% endif %}
      </select>
      <input type="hidden" name="department_id" id="dept_id_hidden_edit" value="{{ emp.department_id or '' }}">'''

    replaced = False
    for pat, kind in patterns:
        m = pat.search(html)
        if m:
            html = html.replace(m.group(0), new_field_edit, 1)
            print(f"  ✅ Replaced {kind} with dropdown in employee_edit.html")
            replaced = True
            break

    if replaced:
        with open(EMP_EDIT, 'w') as f:
            f.write(html)
    else:
        print("  ⚠️  Could not find department field in employee_edit.html")

print("\n" + "="*72)
print("  ✅ PHASE 4 COMPLETE — UI dropdowns ready!")
print("="*72)
print("""
🎯 What's updated:
  • /employees/new → department dropdown from DB
  • /employees/<id>/edit → same dropdown

🎯 Test:
  1. Restart Flask
  2. Login as HR / Manager
  3. Go to Employees → Add Employee
  4. Department field should be a dropdown!

🎯 Next: Phase 5 will add backend save logic for department_id
""")
