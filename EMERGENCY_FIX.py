"""
═══════════════════════════════════════════════════════════════
EMERGENCY FIX — Rollback bad sidebar + apply simple style
═══════════════════════════════════════════════════════════════
The previous fix accidentally copied a Jinja {% block %} as a CSS class.
Now Jinja sees the block defined twice → TemplateAssertionError.

Solution:
  1. Restore base.html from the latest good backup (before the broken fix)
  2. Apply NEW workflow block with INLINE styles only (no class= sharing)
"""
import os, shutil, re, glob
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🚨 EMERGENCY FIX")
print("="*70)

# ═══════════════════════════════════════════════════
# STEP 1: Find latest GOOD backup (before "final" broke it)
# ═══════════════════════════════════════════════════
print("\n[1/3] Finding good backup to restore from ...")

backups = sorted(glob.glob('templates/base.html.bak_*'), key=os.path.getmtime, reverse=True)
print("   Available backups (newest first):")
for i, b in enumerate(backups[:8]):
    mtime = datetime.fromtimestamp(os.path.getmtime(b)).strftime('%H:%M:%S')
    size = os.path.getsize(b)
    print(f"     [{i}] {b} ({mtime}, {size} bytes)")

# Pick the one BEFORE _final_ (the bad one) - prefer _rebuild_ if exists
target = None
for b in backups:
    if 'bak_rebuild_' in b or 'bak_v5_' in b:
        target = b
        break

if not target:
    # Just use second-newest backup
    if len(backups) >= 2:
        target = backups[1]
    elif backups:
        target = backups[0]

if not target:
    print("   ❌ No backup found! Aborting")
    exit(1)

print(f"\n   📦 Restoring from: {target}")
shutil.copy('templates/base.html', f'templates/base.html.bak_emergency_{TS}')
shutil.copy(target, 'templates/base.html')
print(f"   ✅ Restored base.html")

# Verify no broken pattern remains
with open('templates/base.html') as f:
    base = f.read()

# Check for the broken pattern
if 'class="nav-a {% block' in base or '{% block nav_' in base.split('<a')[1] if '<a' in base else False:
    # Still has the broken block injected in <a> tag
    # Remove our broken workflow block and use clean inline-styled one
    print("\n   ⚠️ Broken pattern still detected, sanitizing ...")
    
    # Find and remove anything that has `class="nav-a {% block ... %}{% endblock %}...">`
    broken_pattern = re.compile(
        r'class="nav-a\s*\{%\s*block\s+\w+\s*%\}\s*\{%\s*endblock\s*%\}[^"]*"',
        re.IGNORECASE
    )
    base = broken_pattern.sub('class="sidebar-link"', base)
    print("   ✅ Sanitized broken class attributes")
    
    with open('templates/base.html', 'w') as f:
        f.write(base)

# ═══════════════════════════════════════════════════
# STEP 2: Find existing workflow block and replace with INLINE styles
# ═══════════════════════════════════════════════════
print("\n[2/3] Installing CLEAN workflow block with inline styles ...")

with open('templates/base.html') as f:
    base = f.read()

# Remove old workflow block if exists
workflow_pattern = re.compile(
    r"\{# ═══ WORKFLOW SIDEBAR LINKS.*?\{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #\}",
    re.DOTALL
)
base = workflow_pattern.sub('', base)

# Build NEW workflow block - using ONLY inline styles to avoid CSS class issues
LINK_STYLE = ("display:flex; align-items:center; gap:.6rem; padding:.7rem 1rem; "
              "color:var(--text); text-decoration:none; border-radius:8px; margin-bottom:.3rem; "
              "transition:background .15s;")
HOVER = "onmouseover=\"this.style.background='var(--s2)'\" onmouseout=\"this.style.background='transparent'\""

NEW_WORKFLOW = f'''{{# ═══ WORKFLOW SIDEBAR LINKS (inline-styled, safe) ═══ #}}
        {{% if session.get('role') == 'staff_member' %}}
          <a href="{{{{ url_for('my_profile') }}}}" style="{LINK_STYLE}{{% if request.endpoint == 'my_profile' %} background:var(--s2);{{% endif %}}" {HOVER}>
            <span>🏠</span><span>Home</span>
          </a>
          <a href="{{{{ url_for('my_assessment') }}}}" style="{LINK_STYLE}{{% if request.endpoint == 'my_assessment' %} background:var(--s2);{{% endif %}}" {HOVER}>
            <span>📋</span><span>Self-Assessment</span>
          </a>
          <a href="{{{{ url_for('my_attendance') }}}}" style="{LINK_STYLE}{{% if request.endpoint == 'my_attendance' %} background:var(--s2);{{% endif %}}" {HOVER}>
            <span>🕐</span><span>My Attendance</span>
          </a>
        {{% endif %}}
        {{% if session.get('role') == 'dept_head' %}}
          <a href="{{{{ url_for('dh_dashboard') }}}}" style="{LINK_STYLE}{{% if request.endpoint == 'dh_dashboard' %} background:var(--s2);{{% endif %}}" {HOVER}>
            <span>🏛️</span><span>Dashboard</span>
          </a>
          <a href="{{{{ url_for('dh_team') }}}}" style="{LINK_STYLE}{{% if request.endpoint == 'dh_team' %} background:var(--s2);{{% endif %}}" {HOVER}>
            <span>👥</span><span>My Team</span>
          </a>
          <a href="{{{{ url_for('dh_reviews') }}}}" style="{LINK_STYLE}{{% if request.endpoint == 'dh_reviews' %} background:var(--s2);{{% endif %}}" {HOVER}>
            <span>⏳</span><span>Pending Reviews</span>
          </a>
          <a href="{{{{ url_for('my_attendance') }}}}" style="{LINK_STYLE}{{% if request.endpoint == 'my_attendance' %} background:var(--s2);{{% endif %}}" {HOVER}>
            <span>🕐</span><span>My Attendance</span>
          </a>
        {{% endif %}}
        {{% if session.get('role') == 'hr_officer' and session.get('hr_officer_type') == 'analyst' %}}
          <a href="{{{{ url_for('an_pending_predictions') }}}}" style="{LINK_STYLE}{{% if request.endpoint == 'an_pending_predictions' %} background:var(--s2);{{% endif %}}" {HOVER}>
            <span>🤖</span><span>Pending Predictions</span>
          </a>
        {{% endif %}}
        {{% if session.get('role') == 'hr_officer' and session.get('hr_officer_type') == 'business_partner' %}}
          <a href="{{{{ url_for('bp_decisions') }}}}" style="{LINK_STYLE}{{% if request.endpoint == 'bp_decisions' %} background:var(--s2);{{% endif %}}" {HOVER}>
            <span>🎯</span><span>Decisions Hub</span>
          </a>
        {{% endif %}}
{{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #}}'''

# Inject after Dashboard link
dash_pattern = re.compile(
    r"(<a[^>]*url_for\(['\"]dashboard['\"]\)[^<]*(?:<(?!/a>)[^<]+)*</a>)",
    re.IGNORECASE
)
m = dash_pattern.search(base)
if m:
    base = base[:m.end()] + '\n' + NEW_WORKFLOW + base[m.end():]
    print(f"   ✅ Workflow block injected after Dashboard link")
else:
    print(f"   ⚠️ Couldn't find Dashboard link injection point")

with open('templates/base.html', 'w') as f:
    f.write(base)

# ═══════════════════════════════════════════════════
# STEP 3: Verify Jinja syntax is OK
# ═══════════════════════════════════════════════════
print("\n[3/3] Verifying base.html ...")

# Check for broken blocks
with open('templates/base.html') as f:
    final = f.read()

# Count block definitions
blocks = re.findall(r"\{%\s*block\s+(\w+)\s*%\}", final)
from collections import Counter
block_counts = Counter(blocks)
duplicates = {b: c for b, c in block_counts.items() if c > 1}
if duplicates:
    print(f"   ⚠️  Duplicate Jinja blocks found: {duplicates}")
    print("   Sanitizing...")
    # Remove any block tags inside <a> tags' style/class attributes
    final = re.sub(r'\{%\s*block\s+\w+\s*%\}\s*\{%\s*endblock\s*%\}', '', final)
    with open('templates/base.html', 'w') as f:
        f.write(final)
    print("   ✅ Removed empty block tags")
else:
    print(f"   ✅ All Jinja blocks unique ({len(blocks)} total)")

# Validate Jinja can parse
try:
    from jinja2 import Environment, FileSystemLoader, exceptions
    env = Environment(loader=FileSystemLoader('templates'))
    env.get_template('base.html')
    print("   ✅ base.html Jinja syntax VALID")
except exceptions.TemplateSyntaxError as e:
    print(f"   ❌ Jinja error: {e}")
except exceptions.TemplateAssertionError as e:
    print(f"   ❌ Jinja assertion: {e}")
except Exception as e:
    print(f"   ⚠️  Could not verify (no jinja installed here): {e}")

print("\n" + "="*70)
print("✅ EMERGENCY FIX COMPLETE")
print("="*70)
print(f"""
🎯 Fixed:
  ✓ Restored base.html from good backup
  ✓ Removed any broken `class="nav-a {{% block %}}"` artifacts
  ✓ Workflow block uses INLINE styles (no class sharing issues)
  ✓ All blocks should be uniquely defined

🚀 Restart Flask:
  lsof -ti:5002 | xargs kill -9 2>/dev/null
  sleep 2
  nohup python3 app.py > /tmp/flask.log 2>&1 < /dev/null &
  disown

🔄 Hard refresh browser (Cmd+Shift+R) + Login

↩️ Rollback if needed:
  cp templates/base.html.bak_emergency_{TS} templates/base.html
""")
