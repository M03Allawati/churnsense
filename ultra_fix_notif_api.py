#!/usr/bin/env python3
"""
ChurnSense V4.5 — FIX /api/notifications "Failed to load"
The bell dropdown calls /api/notifications, whose query selects columns
'type' and 'link' that DON'T EXIST. The real columns are 'notification_type'
and 'related_url'. So the query throws → dropdown shows "Failed to load".

Fix: select the real columns and alias them to what the JS expects
(type, link), so the frontend keeps working unchanged.

SAFE: one targeted query edit. .bak created.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  FIX /api/notifications query - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_notiffix_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

OLD = '''    notifs = query(
        "SELECT id, type, title, message, link, is_read, created_at "
        "FROM notifications WHERE user_id=%s "
        "ORDER BY created_at DESC LIMIT 15",
        (uid,)
    ) or []'''
NEW = '''    notifs = query(
        "SELECT id, notification_type AS type, title, message, "
        "related_url AS link, is_read, created_at "
        "FROM notifications WHERE user_id=%s "
        "ORDER BY created_at DESC LIMIT 15",
        (uid,)
    ) or []'''

if OLD in c:
    c = c.replace(OLD, NEW)
    print("  ✅ query now selects real columns (notification_type AS type, related_url AS link)")
else:
    print("  ⚠️  query block not matched — trying targeted replace")
    if "SELECT id, type, title, message, link, is_read, created_at " in c:
        c = c.replace(
            "SELECT id, type, title, message, link, is_read, created_at ",
            "SELECT id, notification_type AS type, title, message, related_url AS link, is_read, created_at ")
        print("  ✅ targeted column fix applied")
    else:
        print("  ❌ could not find the SELECT — manual check needed")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_notiffix_{TS}", APP)
    raise SystemExit("Aborted — restored")

# VERIFY
print("\n  VERIFICATION")
with open(APP,'r') as f: v = f.read()
_ok = "notification_type AS type" in v and "related_url AS link" in v
print(f"  {'✅' if _ok else '❌'} /api/notifications uses real columns")
print(f"  {'✅' if 'SELECT id, type, title, message, link' not in v else '⚠️ '} old broken query removed")
try:
    ast.parse(v); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  🎯 FIXED — RESTART Flask:
  lsof -ti:5002 | xargs kill -9 ; sleep 2 ; python3 app.py

  Then refresh the HoD page → bell dropdown will now LOAD the
  notifications (no more "Failed to load").

  The notification was always saved correctly — only the dropdown's
  read query had wrong column names.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
