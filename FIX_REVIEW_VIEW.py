"""
🎯 FIX REVIEW VIEW — Restore review_view() indentation
========================================================
S7 (Action Recommendations) injected code with wrong indent
into review_view() function, breaking its structure.

Strategy:
  1. Show the broken region
  2. Find review_view function bounds
  3. Re-indent the malformed section
  4. Validate
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*72)
print("  🎯 FIX REVIEW VIEW — Re-indent broken section")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_fixreview'))
print("💾 Backup: app.py.bak_fixreview\n")

with open(APP_PY, 'r') as f:
    code = f.read()

lines = code.split('\n')
print(f"📏 Total lines: {len(lines)}\n")

# ═══════════════════════════════════════════════════════════════
# Show context around error line 6300
# ═══════════════════════════════════════════════════════════════
print("🔍 Context around line 6300:")
print("─" * 68)
for i in range(max(0, 6285), min(6320, len(lines))):
    indent = len(lines[i]) - len(lines[i].lstrip()) if lines[i] else 0
    marker = ">>>" if i+1 == 6300 else "   "
    print(f"  {marker} {i+1} [i={indent:2}]: {lines[i][:90]}")
print("─" * 68 + "\n")

# ═══════════════════════════════════════════════════════════════
# Find review_view function
# ═══════════════════════════════════════════════════════════════
print("🔍 Locating review_view function ...\n")

rv_start = None
for i, line in enumerate(lines):
    if re.match(r'^def\s+review_view\s*\(', line):
        rv_start = i
        print(f"  📍 def review_view found at line {i+1}")
        break

if rv_start is None:
    print("  ❌ review_view not found")
    sys.exit(1)

# Find end of review_view
rv_end = None
for i in range(rv_start + 1, len(lines)):
    line = lines[i]
    if line.startswith('@app.route') or (line.startswith('def ') and not line.startswith('    def ')):
        rv_end = i
        break

if rv_end is None:
    rv_end = len(lines)

print(f"  📍 review_view spans lines {rv_start+1} to {rv_end}\n")

# ═══════════════════════════════════════════════════════════════
# Find the broken section: action_recommendations line at wrong indent
# ═══════════════════════════════════════════════════════════════
print("🔍 Finding broken lines ...\n")

# Walk through review_view and find lines with indent=0 that shouldn't be
broken_lines = []
for i in range(rv_start, rv_end):
    line = lines[i]
    stripped = line.lstrip()
    if not stripped or stripped.startswith('#'):
        continue
    indent = len(line) - len(stripped)
    # All lines inside function should have indent > 0
    # Exception: the def line itself (i == rv_start)
    if indent == 0 and i > rv_start:
        broken_lines.append(i)

print(f"  📊 Found {len(broken_lines)} broken lines in review_view")
if broken_lines:
    print("  First few:")
    for i in broken_lines[:5]:
        print(f"    Line {i+1}: {lines[i][:80]}")

# ═══════════════════════════════════════════════════════════════
# Re-indent the broken section
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Re-indenting broken section ...\n")

# Standard function body indent is 4 spaces
target_indent = '    '

# Find which lines belong to the action_recommendations injection + the return
# These should all be at 4-space indent

# Find the start of the broken region
if broken_lines:
    first_broken = broken_lines[0]
    
    # Find the END of the return statement (multi-line return_template)
    # Walk forward from first broken line
    end_of_return = first_broken
    paren_depth = 0
    in_return = False
    
    for i in range(first_broken, rv_end):
        line = lines[i]
        stripped = line.lstrip()
        
        # Start tracking when we hit "return"
        if 'return ' in stripped:
            in_return = True
        
        if in_return:
            paren_depth += line.count('(') - line.count(')')
            end_of_return = i
            
            # Check if this line is the LAST line of return
            if paren_depth <= 0 and line.rstrip().endswith(')'):
                break
    
    print(f"  📍 Broken region: lines {first_broken+1} to {end_of_return+1}")
    
    # Re-indent ALL lines from first_broken to end_of_return
    fixed = 0
    for i in range(first_broken, end_of_return + 1):
        line = lines[i]
        stripped = line.lstrip()
        if not stripped:
            continue
        
        current_indent = len(line) - len(stripped)
        
        # If indent is 0, prepend 4 spaces
        if current_indent == 0:
            lines[i] = target_indent + stripped
            fixed += 1
        # If indent is less than 4 (1, 2, 3), normalize to 4
        elif current_indent < 4:
            lines[i] = target_indent + stripped
            fixed += 1
        # Else: keep as is (might be continuation with proper indent)
    
    print(f"  ✅ Re-indented {fixed} lines")
else:
    print("  ℹ️  No broken lines found at indent=0")

# Reconstruct
new_code = '\n'.join(lines)

# Validate
try:
    ast.parse(new_code)
    with open(APP_PY, 'w') as f:
        f.write(new_code)
    print("\n  ✅ Syntax now VALID!")
except SyntaxError as e:
    print(f"\n  ❌ Still invalid at line {e.lineno}: {e.msg}")
    err_lines = new_code.split('\n')
    print("\n  Context:")
    for i in range(max(0, e.lineno - 3), min(len(err_lines), e.lineno + 3)):
        marker = ">>>" if i+1 == e.lineno else "   "
        print(f"    {marker} {i+1}: {err_lines[i][:100]}")
    sys.exit(1)

print("\n" + "="*72)
print("  ✅ FIX COMPLETE!")
print("="*72)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

✅ Flask should now start without errors!
""")
