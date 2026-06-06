"""
🎯 REPAIR APP — Fix 'return outside function' at line 1825
============================================================
The dashboard() function got malformed when ULTRA 2 injected code.
This script:
  1. Examines the broken region
  2. Finds the most recent VALID backup
  3. Restores from it
  4. Re-applies ULTRA 6 login tracking SAFELY
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*72)
print("  🎯 REPAIR APP — Fix dashboard() syntax error")
print("="*72 + "\n")

# ═══════════════════════════════════════════════════════════════
# Step 1: Examine broken region
# ═══════════════════════════════════════════════════════════════
print("🔍 Step 1: Examining line 1825 context ...\n")

with open(APP_PY, 'r') as f:
    code = f.read()

lines = code.split('\n')
print(f"  📏 Total lines: {len(lines)}\n")

print("  Lines 1815 to 1835:")
print("  " + "─"*68)
for i in range(max(0, 1815), min(1836, len(lines))):
    marker = ">>>" if i+1 == 1825 else "   "
    line_content = lines[i][:95] if i < len(lines) else ""
    print(f"  {marker} {i+1}: {line_content}")
print("  " + "─"*68 + "\n")

# ═══════════════════════════════════════════════════════════════
# Step 2: Find valid backups
# ═══════════════════════════════════════════════════════════════
print("🔍 Step 2: Searching backups ...\n")

backups = sorted(SCRIPT_DIR.glob('app.py.bak_*'))
working = []

for bak in backups:
    try:
        with open(bak, 'r') as f:
            bcode = f.read()
        ast.parse(bcode)
        working.append((bak, bcode, len(bcode), bak.stat().st_mtime))
        size_kb = len(bcode) // 1024
        print(f"  ✅ {bak.name:40} {size_kb} KB — VALID")
    except SyntaxError as e:
        print(f"  ❌ {bak.name:40} broken (line {e.lineno})")
    except Exception as e:
        print(f"  ⚠️  {bak.name:40} {str(e)[:40]}")

if not working:
    print("\n❌ NO valid backups found!")
    sys.exit(1)

# Pick the BEST: largest file (most features) that's still valid
# Sort: size desc, then mtime desc (newest)
working.sort(key=lambda x: (x[2], x[3]), reverse=True)
best_bak, best_code, best_size, _ = working[0]

print(f"\n  🎯 Selected: {best_bak.name} ({best_size:,} chars)\n")

# ═══════════════════════════════════════════════════════════════
# Step 3: Save broken + restore
# ═══════════════════════════════════════════════════════════════
print(f"🔨 Step 3: Restoring ...\n")

broken_save = APP_PY.with_suffix('.py.broken_keep')
shutil.copy(APP_PY, broken_save)
print(f"  💾 Broken version saved as: {broken_save.name}")

with open(APP_PY, 'w') as f:
    f.write(best_code)
print(f"  ✅ Restored from: {best_bak.name}")

# Verify
ast.parse(best_code)
print("  ✅ Restored code is VALID Python\n")

# ═══════════════════════════════════════════════════════════════
# Step 4: Check what's present
# ═══════════════════════════════════════════════════════════════
print("🔍 Step 4: Feature inventory ...\n")

features = [
    ('ULTRA 2  Dashboard helpers',   'def get_pending_actions('),
    ('ULTRA 4  Search API',          '/api/global-search'),
    ('ULTRA 6  Login tracking',      "login_count = COALESCE"),
    ('ULTRA 7  Notification API',    'def api_notifications():'),
    ('ULTRA 8  push_notification',   'def push_notification('),
    ('ULTRA 8  notify_hr_high_risk', 'def notify_hr_high_risk('),
    ('AUDIT A  Upload role check',   'Audit Fix A: Restrict bulk upload'),
    ('AUDIT B  Employee linking',    'def link_employee_to_user('),
    ('AUDIT C  Dept Heads',          '/admin/dept-heads'),
    ('AUDIT D  Role helpers',        'def can_create_reviews('),
    ('Phase 3  Reviews',             'def review_new():'),
    ('Phase 4  Employee edit',       'def employee_edit('),
]

with open(APP_PY, 'r') as f:
    code = f.read()

missing_critical = []
present_count = 0

for name, marker in features:
    if marker in code:
        print(f"  ✅ {name}")
        present_count += 1
    else:
        print(f"  ❌ MISSING: {name}")
        missing_critical.append(name)

print(f"\n  📊 {present_count}/{len(features)} features present")

# ═══════════════════════════════════════════════════════════════
# Step 5: Re-apply ULTRA 6 login tracking SAFELY
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 5: Re-applying ULTRA 6 login tracking ...\n")

if "execute(\"UPDATE users SET login_count" in code or "execute('UPDATE users SET login_count" in code:
    print("  ℹ️  Already present")
else:
    # Find the EXACT line pattern
    role_pat = re.compile(
        r"^([ \t]+)session\['role'\][ \t]*=[ \t]*user\['role'\]\s*$",
        re.MULTILINE
    )
    m = role_pat.search(code)
    
    if m:
        indent = m.group(1)
        # Place AFTER the matched line
        insert_at = m.end() + 1  # +1 to skip the \n
        
        tracking = (
            f"{indent}# ULTRA 6: track login count\n"
            f"{indent}try:\n"
            f"{indent}    _prev = user.get('login_count') or 0\n"
            f'{indent}    execute("UPDATE users SET login_count = COALESCE(login_count,0)+1, last_login_at=NOW() WHERE id=%s", (user[\'id\'],))\n'
            f"{indent}    session['is_first_login'] = (_prev == 0)\n"
            f"{indent}except Exception as _e:\n"
            f"{indent}    log.error('login tracking: ' + str(_e))\n"
        )
        
        new_code = code[:insert_at] + tracking + code[insert_at:]
        
        try:
            ast.parse(new_code)
            with open(APP_PY, 'w') as f:
                f.write(new_code)
            print(f"  ✅ Tracking added (indent={len(indent)} chars)")
        except SyntaxError as e:
            print(f"  ❌ Tracking broke syntax at line {e.lineno}")
            print("  ℹ️  Keeping restored version WITHOUT tracking — that's OK")
    else:
        print("  ⚠️  Pattern not found")
        print("  ℹ️  ULTRA 6 will be skipped — won't affect other features")

# ═══════════════════════════════════════════════════════════════
# FINAL VALIDATION
# ═══════════════════════════════════════════════════════════════
print("\n🔍 Final check:")
try:
    with open(APP_PY, 'r') as f:
        final = f.read()
    ast.parse(final)
    final_lines = len(final.split('\n'))
    print(f"  ✅ app.py is VALID! ({final_lines} lines, {len(final)//1024} KB)")
except SyntaxError as e:
    print(f"  ❌ FAILED: line {e.lineno}: {e.msg}")
    sys.exit(1)

print("\n" + "="*72)
print("  ✅ REPAIR COMPLETE!")
print("="*72)

if missing_critical:
    print(f"\n  ⚠️  Some features may be missing. To restore them:")
    for name in missing_critical:
        if 'ULTRA 6' in name:
            continue  # already handled
        elif 'ULTRA 7' in name:
            print(f"     • Re-run: python3 ULTRA7_NOTIFICATIONS.py")
        elif 'ULTRA 8' in name:
            print(f"     • Re-run: python3 ULTRA8_AUTO_NOTIFS.py")
        elif 'AUDIT C' in name:
            print(f"     • Re-run: python3 AUDIT_C_DEPT_HEADS.py")
        elif 'AUDIT B' in name:
            print(f"     • Re-run: python3 AUDIT_B_EMPLOYEE_ROLE.py")
        # etc.

print(f"""
🚀 Start Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

✅ Should now start without errors!
""")
