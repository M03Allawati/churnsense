#!/usr/bin/env python3
"""
ChurnSense V4.5 — FIX: officer routes were appended AFTER `app.run()`
The new routes (hr_officer_submitted/view/edit/delete/pdf) were added at the
end of app.py, which is BELOW `if __name__ == '__main__': app.run(...)`.
When you run `python3 app.py`, execution stops at app.run() and never reaches
those defs, so Flask never registers them → BuildError.

Fix: relocate the whole appended block to just BEFORE the `if __name__`
guard, so it executes during import/startup and the routes register.

SAFE: .bak; ast.parse; verifies block moved exactly once.
"""
import shutil, ast, datetime, re

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60); print(f"  relocate officer routes - {TS}"); print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_relocate_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    src = f.read()

# The appended block starts at this exact banner comment we inserted earlier.
BANNER = "# ═══════════════════════ OFFICER REVIEW: post-submit + actions ═══════════════════════"
if BANNER not in src:
    print("  ❌ banner marker not found — block may differ. Aborting.")
    raise SystemExit(1)

guard_idx = src.find("if __name__ == '__main__':")
banner_idx = src.find(BANNER)

if guard_idx == -1:
    print("  ❌ `if __name__` guard not found. Aborting.")
    raise SystemExit(1)

if banner_idx < guard_idx:
    print("  ⏭️  block already BEFORE the guard — nothing to move.")
    # still verify syntax and exit
    try:
        ast.parse(src); print("  ✅ syntax OK")
    except SyntaxError as e:
        print(f"  ❌ {e}")
    raise SystemExit(0)

# Extract from banner to end-of-file (the appended block).
block = src[banner_idx:].rstrip() + "\n"
# Remove it from the tail.
head = src[:banner_idx].rstrip() + "\n"

# head now ends right where the block used to begin. The `if __name__` guard
# is inside head (before banner). Insert the block just BEFORE that guard.
g = head.find("if __name__ == '__main__':")
before_guard = head[:g].rstrip() + "\n\n"
guard_and_after = head[g:]

new_src = before_guard + block + "\n\n" + guard_and_after

# sanity: only one app.run and one guard, banner now before guard
checks = {
    "one guard": new_src.count("if __name__ == '__main__':") == 1,
    "banner before guard": new_src.find(BANNER) < new_src.find("if __name__ == '__main__':"),
    "routes present": new_src.count("def hr_officer_submitted") == 1,
}
for k,v in checks.items():
    print(f"  {'✅' if v else '❌'} {k}")

try:
    ast.parse(new_src)
    if all(checks.values()):
        with open(APP, 'w', encoding='utf-8') as f:
            f.write(new_src)
        print("  ✅ app.py syntax OK — block relocated before app.run()")
    else:
        print("  ⚠️  a check failed — NOT written. Restored backup stays intact.")
        raise SystemExit(1)
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_relocate_{TS}", APP)
    raise SystemExit("Aborted — restored")

print("""
  ✅ DONE. Now restart Flask cleanly:
     lsof -ti:5002 | xargs kill -9 ; sleep 2 ; python3 app.py
  Then hard-refresh /hr-officer/history — the Action buttons should work.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
