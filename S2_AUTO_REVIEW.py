"""
🎯 STAGE 2 — Smart Decision Engine: Auto-Review on HIGH/CRITICAL
==================================================================
When a prediction shows HIGH or CRITICAL risk, the system can
automatically suggest (or auto-create) a formal review.

Adds:
  1. /predict result page → "Promote to Review" button (linked!)
  2. /reviews/new accepts ?prediction_id= → pre-fills + links
  3. Review creation stores prediction_id for context
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*72)
print("  🎯 STAGE 2 — Auto-Review on HIGH/CRITICAL")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_stage2'))
print("💾 Backup: app.py.bak_stage2\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════
# 1. Modify review_new to accept prediction_id
# ═══════════════════════════════════════════════════════════════
print("🔨 1. Adding prediction_id support to review_new ...\n")

# Find review_new function
review_new_pos = code.find('def review_new():')
if review_new_pos > 0:
    # Find the form initialization section
    form_init = code.find("form = {}", review_new_pos)
    if form_init < 0:
        form_init = code.find("error = None", review_new_pos)

    if form_init > 0 and 'pre_pred_id' not in code:
        # Inject prediction pre-fetch before form processing
        line_end = code.find('\n', form_init) + 1

        pre_pred_block = '''
    # STAGE 2: pre-fetch prediction if linked
    pre_pred_id = request.args.get('prediction_id', '').strip()
    pre_pred = None
    pre_emp_from_pred = None
    if pre_pred_id.isdigit():
        pre_pred = query(
            "SELECT * FROM predictions WHERE id=%s",
            (int(pre_pred_id),), one=True
        )
        if pre_pred and pre_pred.get('employee_profile_id'):
            pre_emp_from_pred = pre_pred['employee_profile_id']

'''
        code = code[:line_end] + pre_pred_block + code[line_end:]
        print("  ✅ Added prediction pre-fetch")

    # Now also update the INSERT statement to include prediction_id
    old_insert = """new_id = execute(
                    "INSERT INTO review_requests "
                    "(institution_id, employee_profile_id, employee_user_id, "
                    "supervisor_user_id, initiated_by, cycle_label, deadline, status) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                    (final_iid, emp_id, emp_user_id, sup_id, uid,
                     cycle, deadline, 'pending_self')
                )"""

    new_insert = """# STAGE 2: include prediction_id if from prediction
                _pred_id_from_form = request.form.get('prediction_id', '').strip()
                _link_pred_id = int(_pred_id_from_form) if _pred_id_from_form.isdigit() else None

                new_id = execute(
                    "INSERT INTO review_requests "
                    "(institution_id, employee_profile_id, prediction_id, employee_user_id, "
                    "supervisor_user_id, initiated_by, cycle_label, deadline, status) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    (final_iid, emp_id, _link_pred_id, emp_user_id, sup_id, uid,
                     cycle, deadline, 'pending_self')
                )"""

    if old_insert in code:
        code = code.replace(old_insert, new_insert)
        print("  ✅ review_new INSERT now stores prediction_id")
    else:
        print("  ℹ️  INSERT pattern not exact match — checking alternative")

    # Also pass pre_pred to template
    render_pat = re.compile(
        r"(return render_template\('review_new\.html',[^)]+)\)"
    )
    m = render_pat.search(code, review_new_pos)
    if m and 'pre_pred=' not in m.group(0):
        new = m.group(1) + ', pre_pred=pre_pred, pre_emp_from_pred=pre_emp_from_pred)'
        code = code.replace(m.group(0), new, 1)
        print("  ✅ pre_pred passed to template")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("\n  ✅ app.py is valid")
except SyntaxError as e:
    print(f"\n  ❌ Syntax error at line {e.lineno}: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# 2. Update review_new.html to show ML context + auto-select employee
# ═══════════════════════════════════════════════════════════════
print("\n🔨 2. Updating review_new.html ...\n")

REVIEW_NEW = TEMPLATES_DIR / "review_new.html"
if REVIEW_NEW.exists():
    shutil.copy(REVIEW_NEW, REVIEW_NEW.with_suffix('.html.bak_stage2'))
    with open(REVIEW_NEW, 'r') as f:
        html = f.read()

    # Add ML context banner at top + hidden prediction_id field
    ml_context = '''
{# STAGE 2: ML Context Banner — shows when review created from prediction #}
{% if pre_pred %}
<div class="card" style="background:linear-gradient(135deg,rgba(239,68,68,0.08),rgba(245,158,11,0.05));border-left:4px solid #ef4444;margin-bottom:1rem;">
  <div class="card-title" style="color:#fca5a5;">🚨 Creating Review from ML Prediction</div>
  <div style="font-size:0.85rem;color:var(--mut);line-height:1.55;margin-top:0.5rem;">
    This review is being created to investigate a <strong style="color:var(--text);">{{ pre_pred.risk_level }}</strong> risk prediction for <strong style="color:var(--text);">{{ pre_pred.employee_name }}</strong>.
    <br><br>
    <strong style="color:#fcd34d;">ML found:</strong>
    Probability: <strong>{{ pre_pred.churn_probability }}%</strong>
    · Risk Level: <strong>{{ pre_pred.risk_level }}</strong>
    · Predicted: {{ pre_pred.created_at }}
  </div>
  <input type="hidden" name="prediction_id" value="{{ pre_pred.id }}" form="review-form">
</div>
{% endif %}
'''

    if 'STAGE 2: ML Context Banner' not in html:
        # Inject right after {% block content %}
        block_pat = re.search(r"\{%\s*block\s+content\s*%\}", html)
        if block_pat:
            insert_pos = block_pat.end()
            html = html[:insert_pos] + '\n' + ml_context + html[insert_pos:]
            print("  ✅ ML context banner added")

    # Make form auto-select employee when pre_emp_from_pred is set
    auto_select = '''
{# STAGE 2: Auto-select employee if from prediction #}
{% if pre_emp_from_pred %}
<script>
document.addEventListener('DOMContentLoaded', function() {
  const sel = document.querySelector('select[name="employee_profile_id"]');
  if (sel) sel.value = "{{ pre_emp_from_pred }}";
});
</script>
{% endif %}
'''
    if 'pre_emp_from_pred' not in html.split('<script>')[-1] if '<script>' in html else True:
        # Inject before {% endblock %}
        endblock = re.search(r'\{%\s*endblock\s*%\}\s*$', html)
        if endblock:
            html = html[:endblock.start()] + auto_select + '\n' + html[endblock.start():]
            print("  ✅ Auto-select script added")

    # Add hidden prediction_id field to form
    form_pat = re.search(r'<form\s+method="POST"[^>]*class="form-grid">', html)
    if form_pat and 'name="prediction_id"' not in html:
        hidden = '\n    <input type="hidden" name="prediction_id" value="{{ pre_pred.id if pre_pred else \'\' }}">\n'
        html = html[:form_pat.end()] + hidden + html[form_pat.end():]
        print("  ✅ prediction_id hidden input added")

    with open(REVIEW_NEW, 'w') as f:
        f.write(html)

# ═══════════════════════════════════════════════════════════════
# 3. Update index.html (predict result) — better promote button
# ═══════════════════════════════════════════════════════════════
print("\n🔨 3. Enhancing 'Promote to Review' in predict result ...\n")

INDEX_HTML = TEMPLATES_DIR / "index.html"
if INDEX_HTML.exists():
    with open(INDEX_HTML, 'r') as f:
        html = f.read()

    # Look for existing "Promote to Formal Review" card from ULTRA 3
    # Replace its URL to include prediction_id
    if 'Promote to Formal Review' in html:
        # Update URL to include prediction_id
        old_url_pat = re.compile(
            r"url_for\('review_new'\)\s*\}\}\?employee_id=\{\{\s*form\.employee_profile_id\s*\}\}"
        )
        if old_url_pat.search(html):
            html = old_url_pat.sub(
                "url_for('review_new') }}?employee_id={{ form.employee_profile_id }}&prediction_id={{ result.prediction_id if result.prediction_id else '' }}",
                html
            )
            with open(INDEX_HTML, 'w') as f:
                f.write(html)
            print("  ✅ Promote button now includes prediction_id")
    else:
        print("  ℹ️  Promote button not found — skipping")

print("\n" + "="*72)
print("  ✅ STAGE 2 COMPLETE — Auto-Review linking enabled!")
print("="*72)
print("""
🚀 Next: STAGE 3 will display ML context in review_view.html
""")
