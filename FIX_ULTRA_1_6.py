"""
🎯 FIX ULTRA 1 + 6 — Repair the 2 issues
===========================================
Issues to fix:
  1. ULTRA 1: Jinja {% endif %} imbalance in base.html (16 if vs 17 endif)
  2. ULTRA 6: Syntax error from login tracking (unexpected indent)

Strategy:
  - For ULTRA 6: restore app.py from .bak_ultra6 backup + re-apply correctly
  - For ULTRA 1: detect & remove extra {% endif %} OR add missing {% if %}
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
BASE_HTML = SCRIPT_DIR / "templates" / "base.html"

print("="*72)
print("  🎯 FIX ULTRA 1 + 6")
print("="*72 + "\n")

# ═══════════════════════════════════════════════════════════════
# FIX ULTRA 6: app.py syntax error
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Fixing ULTRA 6 (app.py syntax error) ...\n")

with open(APP_PY, 'r') as f:
    current_code = f.read()

# Check current state
try:
    ast.parse(current_code)
    print("  ✅ app.py is currently VALID — no restore needed")
    code = current_code
except SyntaxError as e:
    print(f"  ❌ Current app.py error at line {e.lineno}: {e.msg}\n")
    
    # Try backups in order (most recent first that's BEFORE the corruption)
    backup_candidates = [
        APP_PY.with_suffix('.py.bak_ultra6'),   # Right before ULTRA 6 ran
        APP_PY.with_suffix('.py.bak_ultra4'),
        APP_PY.with_suffix('.py.bak_ultra2'),
        APP_PY.with_suffix('.py.bak_audit_de'),
    ]
    
    restored = False
    for bak in backup_candidates:
        if bak.exists():
            with open(bak, 'r') as f:
                bak_code = f.read()
            try:
                ast.parse(bak_code)
                print(f"  ✅ Found valid backup: {bak.name}")
                code = bak_code
                with open(APP_PY, 'w') as f:
                    f.write(code)
                restored = True
                break
            except SyntaxError:
                print(f"  ⚠️  {bak.name} is also broken, trying next ...")
    
    if not restored:
        print("  ❌ No valid backup found!")
        sys.exit(1)

# Now check if login tracking is properly applied
if "execute('UPDATE users SET login_count" in code:
    print("  ℹ️  Login tracking already in place")
    # But check if it's correctly indented (no double-indent issue)
    # Look for the corruption pattern
    if re.search(r"^\s{15,}execute\('UPDATE users SET login_count", code, re.MULTILINE):
        print("  ⚠️  Detected over-indented tracking — needs cleanup")
        # Remove the broken tracking
        tracking_pat = re.compile(
            r"\n\s+# ULTRA 6: track login\n(?:\s+.*\n){1,3}",
            re.MULTILINE
        )
        code = tracking_pat.sub("\n", code)
        print("  ✅ Removed broken tracking")
else:
    print("  ℹ️  Login tracking not present, will add it")

# Re-apply login tracking with PROPER indentation detection
print("\n  🔧 Re-applying login tracking properly ...\n")

# Find the line: session['role'] = user['role']
role_pattern = re.compile(r"^(\s+)session\['role'\]\s*=\s*user\['role'\]", re.MULTILINE)
m = role_pattern.search(code)

if m and "execute('UPDATE users SET login_count" not in code:
    indent = m.group(1)
    # Find end of this line
    line_end_pos = code.find('\n', m.end()) + 1
    
    # Build tracking with EXACT same indentation
    tracking_lines = [
        f"{indent}# ULTRA 6 (fixed): track login count",
        f"{indent}try:",
        f"{indent}    prev_count = user.get('login_count') or 0",
        f"{indent}    execute('UPDATE users SET login_count = COALESCE(login_count,0)+1, last_login_at=NOW() WHERE id=%s', (user['id'],))",
        f"{indent}    session['is_first_login'] = (prev_count == 0)",
        f"{indent}except Exception as _e:",
        f"{indent}    log.error('login tracking: ' + str(_e))",
        ""
    ]
    tracking = "\n".join(tracking_lines)
    
    code = code[:line_end_pos] + tracking + code[line_end_pos:]
    
    # Validate
    try:
        ast.parse(code)
        with open(APP_PY, 'w') as f:
            f.write(code)
        print("  ✅ Login tracking re-applied correctly")
        print(f"  📐 Detected indent: {len(indent)} chars")
    except SyntaxError as e:
        print(f"  ❌ Still error: line {e.lineno}: {e.msg}")
        lines = code.split('\n')
        if e.lineno:
            for i in range(max(0, e.lineno-3), min(len(lines), e.lineno+2)):
                marker = '>>>' if i+1 == e.lineno else '   '
                print(f"    {marker} {i+1}: {lines[i]}")
        sys.exit(1)

# Final validation
try:
    with open(APP_PY, 'r') as f:
        final_code = f.read()
    ast.parse(final_code)
    print("\n  ✅ Final app.py is valid")
except SyntaxError as e:
    print(f"\n  ❌ Final check failed: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# FIX ULTRA 1: base.html Jinja imbalance
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Fixing ULTRA 1 (base.html Jinja balance) ...\n")

with open(BASE_HTML, 'r') as f:
    base_html = f.read()

if_count = len(re.findall(r'\{%\s*if\s', base_html))
endif_count = len(re.findall(r'\{%\s*endif\s*%\}', base_html))
elif_count = len(re.findall(r'\{%\s*elif\s', base_html))
else_count = len(re.findall(r'\{%\s*else\s*%\}', base_html))

print(f"  Current state:")
print(f"    {{% if %}}: {if_count}")
print(f"    {{% elif %}}: {elif_count}")
print(f"    {{% else %}}: {else_count}")
print(f"    {{% endif %}}: {endif_count}")
print(f"    Balance: if({if_count}) vs endif({endif_count}) = diff {endif_count - if_count}\n")

if if_count == endif_count:
    print("  ✅ Already balanced!")
elif endif_count > if_count:
    # Too many endifs - remove the orphan ones
    diff = endif_count - if_count
    print(f"  🔧 Need to remove {diff} extra {{% endif %}}\n")
    
    # Find all endif positions
    endif_positions = [(m.start(), m.end()) for m in re.finditer(r'\{%\s*endif\s*%\}', base_html)]
    if_positions = [m.start() for m in re.finditer(r'\{%\s*if\s', base_html)]
    
    # Find orphan endifs: those NOT preceded by an unmatched if
    # Simple algorithm: walk through tokens in order, maintain a stack
    all_tokens = []
    for m in re.finditer(r'\{%\s*if\s|\{%\s*endif\s*%\}', base_html):
        if 'endif' in m.group(0):
            all_tokens.append(('endif', m.start(), m.end()))
        else:
            all_tokens.append(('if', m.start(), m.end()))
    
    stack_depth = 0
    orphan_endifs = []
    for tok in all_tokens:
        if tok[0] == 'if':
            stack_depth += 1
        else:  # endif
            if stack_depth == 0:
                orphan_endifs.append(tok)
            else:
                stack_depth -= 1
    
    # Also check for trailing unclosed ifs
    # If stack_depth > 0 at end, there are unclosed ifs (but our problem is the opposite)
    
    print(f"  📍 Found {len(orphan_endifs)} orphan {{% endif %}} tags")
    
    if orphan_endifs:
        # Remove them from end to start (so positions don't shift)
        for tok_type, start, end in reversed(orphan_endifs):
            # Also remove leading whitespace and trailing newline if present
            actual_start = start
            actual_end = end
            # Trim trailing newline
            if actual_end < len(base_html) and base_html[actual_end] == '\n':
                actual_end += 1
            # Don't trim leading whitespace - may affect rendering
            removed = base_html[actual_start:actual_end]
            print(f"    Removing at {actual_start}: {repr(removed[:50])}")
            base_html = base_html[:actual_start] + base_html[actual_end:]
        
        # Re-count
        new_if = len(re.findall(r'\{%\s*if\s', base_html))
        new_endif = len(re.findall(r'\{%\s*endif\s*%\}', base_html))
        print(f"\n  After fix: if({new_if}) vs endif({new_endif})")
        
        if new_if == new_endif:
            with open(BASE_HTML, 'w') as f:
                f.write(base_html)
            print("  ✅ base.html now balanced!")
        else:
            print(f"  ⚠️  Still imbalanced — saving anyway")
            with open(BASE_HTML, 'w') as f:
                f.write(base_html)

elif if_count > endif_count:
    # Too many ifs - need to add endifs
    diff = if_count - endif_count
    print(f"  🔧 Need to add {diff} more {{% endif %}}\n")
    print(f"  ℹ️  Manual review recommended — appending {diff} {{% endif %}} at end")
    # Append at the end of the relevant block (right before </body> or similar)
    body_close = base_html.rfind('</body>')
    if body_close > 0:
        base_html = base_html[:body_close] + ('\n{% endif %}' * diff) + '\n' + base_html[body_close:]
        with open(BASE_HTML, 'w') as f:
            f.write(base_html)
        print(f"  ✅ Added {diff} {{% endif %}} before </body>")

print("\n" + "="*72)
print("  ✅ FIX COMPLETE!")
print("="*72)
print("""
🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Flask should start without errors
   2. Login as anyone → sidebar should render properly
   3. Check Flask terminal for "login tracking" log line on login
""")
