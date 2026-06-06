"""
🎯 SHOW BULK ERRORS — Display per-row failure reasons in the UI
==================================================================
Updates upload.html to show detailed error breakdown for each failed row.
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
TEMPLATES_DIR = SCRIPT_DIR / "templates"
UPLOAD_HTML = TEMPLATES_DIR / "upload.html"

print("="*70)
print("  🎯 SHOW BULK ERRORS — Display detailed failure reasons")
print("="*70 + "\n")

if not UPLOAD_HTML.exists():
    print(f"❌ {UPLOAD_HTML} not found")
    sys.exit(1)

shutil.copy(UPLOAD_HTML, UPLOAD_HTML.with_suffix('.html.bak_errors'))
print("💾 Backup saved\n")

with open(UPLOAD_HTML, 'r') as f:
    html = f.read()

# Build the error display block
error_block = '''
{% if error_rows %}
<div class="card" style="border-left:3px solid #ef4444;background:rgba(239,68,68,0.05);margin-top:1rem;">
  <div class="card-title" style="color:#fca5a5;">⚠️ Failed Rows ({{ error_rows|length }})</div>
  <div style="max-height:400px;overflow-y:auto;margin-top:0.7rem;">
    <table style="width:100%;font-size:0.78rem;">
      <thead>
        <tr style="background:var(--s2);position:sticky;top:0;">
          <th style="padding:0.5rem;text-align:left;">Row</th>
          <th style="padding:0.5rem;text-align:left;">Employee</th>
          <th style="padding:0.5rem;text-align:left;">Reason</th>
        </tr>
      </thead>
      <tbody>
        {% for er in error_rows %}
        <tr style="border-bottom:1px solid var(--bd);">
          <td style="padding:0.5rem;color:var(--mut);">{{ er.row }}</td>
          <td style="padding:0.5rem;font-weight:500;">{{ er.name }}</td>
          <td style="padding:0.5rem;color:#fca5a5;">{{ er.reason }}</td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
</div>
{% endif %}
'''

# Inject the error block - look for the success message area or end of content
if 'error_rows' in html and '{% if error_rows %}' in html:
    print("  ℹ️  Error display block already present")
else:
    # Find a good injection point - after the form or after success message
    # Try to inject before {% endblock %} of content block
    endblock_pattern = re.compile(r'(\{%\s*endblock\s*%\})\s*$', re.MULTILINE)
    matches = list(endblock_pattern.finditer(html))
    if matches:
        # Insert before the LAST endblock (which is the content block)
        last_endblock = matches[-1]
        # Try to inject inside the {% block content %} or similar
        # Look for {% if results %} or {% if success %} which is the last result block
        result_pattern = re.search(
            r'(\{%\s*if\s+(?:results|success)\s*%\}.*?\{%\s*endif\s*%\})',
            html, re.DOTALL
        )
        if result_pattern:
            # Inject right after this block
            insert_pos = result_pattern.end()
            html = html[:insert_pos] + '\n' + error_block + html[insert_pos:]
            print("  ✅ Error block injected after results")
        else:
            # Inject before the last endblock
            html = html[:last_endblock.start()] + error_block + '\n' + html[last_endblock.start():]
            print("  ✅ Error block injected before endblock")

with open(UPLOAD_HTML, 'w') as f:
    f.write(html)

print("\n" + "="*70)
print("  ✅ DONE!")
print("="*70)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Go to /upload
   2. Upload sample_employees.csv again
   3. Now you should see DETAILED error reasons for each row
""")
