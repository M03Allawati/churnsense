"""
🎯 SURGERY — Fix dashboard() indentation in place
====================================================
The issue: ULTRA 2 injected code with WRONG indentation.
The 'else:' branch + the new ULTRA 2 lines are at module level (0 indent)
when they should be inside dashboard() function (4 spaces indent).

Strategy: Find the dashboard() function and fix indentation surgically.
Don't restore — fix the current file.
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*72)
print("  🎯 SURGERY — Dashboard Function Repair")
print("="*72 + "\n")

# Backup
shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_surgery'))
print("💾 Backup: app.py.bak_surgery\n")

with open(APP_PY, 'r') as f:
    code = f.read()

lines = code.split('\n')
print(f"📏 Total lines: {len(lines)}\n")

# ═══════════════════════════════════════════════════════════════
# Step 1: Find dashboard() function
# ═══════════════════════════════════════════════════════════════
print("🔍 Step 1: Locating dashboard() function ...\n")

dashboard_start = None
for i, line in enumerate(lines):
    if re.match(r'^def\s+dashboard\s*\(', line):
        dashboard_start = i
        print(f"  📍 def dashboard() found at line {i+1}")
        break

if dashboard_start is None:
    print("  ❌ dashboard() function not found!")
    sys.exit(1)

# Find end of dashboard function — next @app.route or next def at module level
dashboard_end = None
for i in range(dashboard_start + 1, len(lines)):
    line = lines[i]
    # Function ends when we hit another decorator or def at column 0
    if line.startswith('@app.route') or (line.startswith('def ') and not line.startswith('    def ')):
        dashboard_end = i
        break

if dashboard_end is None:
    dashboard_end = len(lines)

print(f"  📍 dashboard() function spans lines {dashboard_start+1} to {dashboard_end}\n")

# ═══════════════════════════════════════════════════════════════
# Step 2: Examine indentation
# ═══════════════════════════════════════════════════════════════
print("🔍 Step 2: Analyzing indentation issues ...\n")

# Look for the issue: 'return render_template' at column 0 inside dashboard
issue_lines = []
for i in range(dashboard_start, dashboard_end):
    line = lines[i]
    stripped = line.lstrip()
    indent = len(line) - len(stripped)
    
    # Inside a function, ALL code lines should have indent >= 4
    # Empty lines and comments are OK
    if stripped and not stripped.startswith('#'):
        if indent == 0 and i > dashboard_start:
            issue_lines.append((i, indent, line[:100]))

print(f"  📊 Lines with 0 indent inside dashboard(): {len(issue_lines)}")
if issue_lines:
    print(f"\n  First 5 problematic lines:")
    for ln, ind, content in issue_lines[:5]:
        print(f"    Line {ln+1} (indent={ind}): {content}")

# ═══════════════════════════════════════════════════════════════
# Step 3: Show context around line 1804 (the error)
# ═══════════════════════════════════════════════════════════════
print("\n🔍 Step 3: Context around error line 1804 ...\n")
print("  " + "─"*68)
for i in range(max(0, 1790), min(1820, len(lines))):
    indent = len(lines[i]) - len(lines[i].lstrip()) if lines[i] else 0
    marker = ">>>" if i+1 == 1804 else "   "
    print(f"  {marker} {i+1} [i={indent:2}]: {lines[i][:90]}")
print("  " + "─"*68 + "\n")

# ═══════════════════════════════════════════════════════════════
# Step 4: Fix by removing the ULTRA 2 injection if it caused issues
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 4: Identifying ULTRA 2 injection point ...\n")

# Strategy: find the broken section and add proper indentation
# The pattern is usually:
#   else:
#       avg_health_score = 0
#       # ULTRA 2: smart dashboard data  ← wrong indent!
#   pending_actions = get_pending_actions(...)  ← wrong, at module level
#   ...
# return render_template(...)  ← wrong, at module level

# Look for "# ULTRA 2: smart dashboard data" comment
ultra2_marker_line = None
for i in range(dashboard_start, dashboard_end):
    if 'ULTRA 2: smart dashboard data' in lines[i]:
        ultra2_marker_line = i
        print(f"  📍 ULTRA 2 marker at line {i+1}")
        break

# Find the end pattern: a `return render_template('dashboard.html'` line
return_line = None
for i in range(dashboard_start, dashboard_end):
    if 'return render_template' in lines[i] and 'dashboard.html' in lines[i]:
        return_line = i
        print(f"  📍 return statement at line {i+1}")
        break

if return_line is None:
    print("  ❌ Could not find return statement")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# Step 5: Surgical fix — re-indent the broken section
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 5: Applying surgical fix ...\n")

# Find the LAST properly-indented line before the broken section
# Walk backward from the error line
last_good_indent = None
for i in range(return_line - 1, dashboard_start, -1):
    line = lines[i]
    stripped = line.lstrip()
    if stripped and not stripped.startswith('#'):
        indent = len(line) - len(stripped)
        if indent >= 4:
            last_good_indent = indent
            print(f"  📐 Last properly indented line: {i+1} (indent={indent})")
            print(f"     Content: {lines[i][:80]}")
            break

# The standard function body indent should be 4 spaces
target_indent = '    '  # 4 spaces

# Find the BROKEN region: from the first 0-indent line to (and including) the return + its continuation
broken_start = None
for i in range(dashboard_start + 1, return_line + 1):
    line = lines[i]
    stripped = line.lstrip()
    if stripped and not stripped.startswith('#'):
        indent = len(line) - len(stripped)
        if indent == 0:
            broken_start = i
            break

if broken_start is None:
    print("  ⚠️  No broken lines found before return — checking return itself")
    broken_start = return_line

print(f"\n  🔧 Broken region: lines {broken_start+1} to {return_line+1}")

# Now find the END of the return statement (it spans multiple lines)
# A return ends when we hit a closing ) at proper indent, OR a blank line, OR @app.route
return_end = return_line
paren_depth = 0
for i in range(return_line, min(return_line + 20, len(lines))):
    line = lines[i]
    paren_depth += line.count('(') - line.count(')')
    if paren_depth <= 0 and i > return_line:
        return_end = i
        break
    elif paren_depth <= 0 and lines[i].rstrip().endswith(')'):
        return_end = i
        break

print(f"  🔧 Return statement spans: lines {return_line+1} to {return_end+1}")

# Now fix: re-indent all lines from broken_start to return_end
fixed_count = 0
for i in range(broken_start, return_end + 1):
    line = lines[i]
    stripped = line.lstrip()
    if not stripped:
        continue  # leave blank lines
    
    current_indent = len(line) - len(stripped)
    
    if current_indent == 0:
        # Module-level line that should be in function — add 4 spaces
        lines[i] = target_indent + stripped
        fixed_count += 1
    elif current_indent == 1 or current_indent == 2 or current_indent == 3:
        # Weird indent — normalize to 4
        lines[i] = target_indent + stripped
        fixed_count += 1
    # else: already properly indented, leave it

print(f"\n  ✅ Re-indented {fixed_count} lines")

# Reconstruct code
new_code = '\n'.join(lines)

# Validate
try:
    ast.parse(new_code)
    with open(APP_PY, 'w') as f:
        f.write(new_code)
    print("  ✅ Syntax now valid!\n")
except SyntaxError as e:
    print(f"  ❌ Still invalid at line {e.lineno}: {e.msg}")
    # Show context
    err_lines = new_code.split('\n')
    print("\n  Context around error:")
    for i in range(max(0, e.lineno - 3), min(len(err_lines), e.lineno + 3)):
        marker = ">>>" if i+1 == e.lineno else "   "
        print(f"    {marker} {i+1}: {err_lines[i][:100]}")
    
    print("\n  💡 Fallback: trying to find LATEST backup that's PURE (before ULTRA 2 corruption)")
    
    # The ULTRA 2 corruption started with bak_ultra2 or after
    # Try backups in order: audit_de (newest before ultra2), then older
    fallback_order = [
        'app.py.bak_audit_de',
        'app.py.bak_audit_c',
        'app.py.bak_audit_b',
        'app.py.bak_audit_a',
        'app.py.bak_fixedit',
        'app.py.bak_phase4',
        'app.py.bak_phase3',
    ]
    
    for fb_name in fallback_order:
        fb_path = SCRIPT_DIR / fb_name
        if fb_path.exists():
            with open(fb_path, 'r') as f:
                fb_code = f.read()
            try:
                ast.parse(fb_code)
                # Also check it has dashboard function intact
                if 'def dashboard():' in fb_code:
                    # Check no '0-indent return inside dashboard' issue
                    fb_lines = fb_code.split('\n')
                    fb_dash_start = next((i for i, l in enumerate(fb_lines) if 'def dashboard()' in l), None)
                    if fb_dash_start:
                        # Find next def or @app.route after dashboard
                        fb_dash_end = next(
                            (i for i in range(fb_dash_start+1, len(fb_lines)) 
                             if fb_lines[i].startswith('@app.route') or (fb_lines[i].startswith('def ') and not fb_lines[i].startswith('    '))),
                            len(fb_lines)
                        )
                        # Check no zero-indent return in this range
                        bad = False
                        for j in range(fb_dash_start+1, fb_dash_end):
                            stripped = fb_lines[j].lstrip()
                            if stripped.startswith('return') and not fb_lines[j].startswith(' '):
                                bad = True
                                break
                        
                        if not bad:
                            shutil.copy(fb_path, APP_PY)
                            print(f"  ✅ Used clean fallback: {fb_name}")
                            print(f"  ⚠️  Some ULTRA features will be missing — re-apply ULTRA 2, 4, 7, 8")
                            break
            except SyntaxError:
                continue
    else:
        print("\n  ❌ No clean fallback found")
        sys.exit(1)

# Final validation
print("\n🔍 Final validation:")
with open(APP_PY, 'r') as f:
    final = f.read()
try:
    ast.parse(final)
    print(f"  ✅ VALID! ({len(final.split(chr(10)))} lines)")
except SyntaxError as e:
    print(f"  ❌ {e.msg} at line {e.lineno}")
    sys.exit(1)

print("\n" + "="*72)
print("  ✅ SURGERY COMPLETE!")
print("="*72)
print("""
🚀 Run Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py
""")
