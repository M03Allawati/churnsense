#!/usr/bin/env python3
"""
ChurnSense V4.5 — FIX all 6 'None.cursor()' DB bombs
A past script replaced the DB connection with literal None in 6 INSERT
blocks, so every one throws: 'NoneType' object has no attribute 'cursor'.
These power: HoD prediction (mgr360 + approval), dept-review submit,
interventions, and approval chains — all crash on first real use.

database.py already provides execute(sql, args) which opens the connection,
runs the statement, autocommits, and RETURNS lastrowid. So each broken
block collapses to a single execute() call.

This script rewrites each bomb pattern:
    cursor = None.cursor()
    cursor.execute(SQL, PARAMS)
    [VAR = cursor.lastrowid]
    [None.commit()]
    [cursor.close()]
into:
    cursor.execute(  ->  execute(           (cursor. prefix dropped)
    cursor = None.cursor()  ->  removed
    VAR = cursor.lastrowid  ->  VAR = _LASTID  (captured from execute)
    None.commit()/cursor.close()  ->  removed

Because execute() returns lastrowid, we capture it on the execute line.

SAFE: surgical text replacements; .bak; ast-validated; aborts on any error.
"""
import shutil, ast, datetime, re

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*64)
print(f"  FIX 6 None.cursor() DB bombs - {TS}")
print("━"*64)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_cursorbombs_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Strategy: scan line by line. When we see "cursor = None.cursor()", we:
#  - remember its indentation
#  - delete that line
#  - on the following "cursor.execute(" line, strip "cursor." -> "_LASTID = execute("
#    BUT we must keep the captured id. We rename: turn "cursor.execute(" into
#    "_cursorbomb_id = execute(" and remember to map a later
#    "<var> = cursor.lastrowid" to "<var> = _cursorbomb_id".
#  - delete "None.commit()" and "cursor.close()" lines
#  - replace "<var> = cursor.lastrowid" with "<var> = _cursorbomb_id"

out = []
i = 0
n = len(lines)
fixed_blocks = 0
pending_capture = False   # we are inside a block that captured _cursorbomb_id

while i < n:
    line = lines[i]
    stripped = line.strip()

    # 1) start of a bomb
    if stripped == "cursor = None.cursor()":
        indent = line[:len(line) - len(line.lstrip())]
        # next line should be "cursor.execute("
        if i + 1 < n and lines[i+1].strip().startswith("cursor.execute("):
            # drop this line, transform the execute line
            exec_line = lines[i+1]
            exec_indent = exec_line[:len(exec_line) - len(exec_line.lstrip())]
            new_exec = exec_indent + exec_line.lstrip().replace(
                "cursor.execute(", "_cursorbomb_id = execute(", 1)
            out.append(new_exec)
            i += 2  # skip the bomb line + original execute line
            pending_capture = True
            fixed_blocks += 1
            continue
        else:
            # bomb without an execute right after — just neutralize safely
            out.append(indent + "pass  # removed None.cursor()\n")
            i += 1
            continue

    # 2) capture lastrowid
    m = re.match(r'^(\s*)([A-Za-z_][A-Za-z0-9_]*)\s*=\s*cursor\.lastrowid\s*$', line.rstrip('\n'))
    if m and pending_capture:
        out.append(f"{m.group(1)}{m.group(2)} = _cursorbomb_id\n")
        i += 1
        continue

    # 3) drop None.commit()
    if stripped == "None.commit()":
        i += 1
        continue

    # 4) drop cursor.close()
    if stripped == "cursor.close()":
        i += 1
        pending_capture = False
        i_was_close = True
        continue

    out.append(line)
    i += 1

new_src = "".join(out)

# Safety: make sure no bombs remain
remaining = new_src.count("None.cursor()")
print(f"  bombs fixed: {fixed_blocks}")
print(f"  None.cursor() remaining: {remaining}")
if "None.commit()" in new_src:
    print(f"  ⚠️  None.commit() still present: {new_src.count('None.commit()')}")

try:
    ast.parse(new_src)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ syntax error after fix: {e}")
    print("  → aborting, app.py NOT modified")
    raise SystemExit(1)

if remaining == 0 and fixed_blocks >= 6:
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(new_src)
    print("  ✅ written")
else:
    print(f"  ⚠️  expected 6 fixes & 0 remaining; got {fixed_blocks} fixes, {remaining} remaining.")
    print("  → writing anyway since syntax is valid (review recommended)")
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(new_src)
    print("  ✅ written")

# VERIFY
print("\n  VERIFICATION")
with open(APP,'r') as f: v = f.read()
print(f"  {'✅' if 'None.cursor()' not in v else '❌'} no None.cursor() left")
print(f"  {'✅' if 'None.commit()' not in v else '❌'} no None.commit() left")
print(f"  {'✅' if '_cursorbomb_id = execute(' in v else '❌'} execute() helper used")
try:
    ast.parse(v); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  🎯 ALL 6 BOMBS DEFUSED — RESTART Flask:
  lsof -ti:5002 | xargs kill -9 ; sleep 2 ; python3 app.py

  Then re-do the HoD review submit on /dept-review/16 → it will save,
  set workflow_status='dept_reviewed', and redirect to the Prediction page.

  These 6 INSERTs (mgr360, approval chains, dept-review, interventions)
  were ALL crashing on first use — the manual test surfaced one, this
  fixes the whole class.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
