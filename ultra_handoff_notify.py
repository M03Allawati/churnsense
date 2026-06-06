#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════
  ChurnSense V4.5 — HANDOFF NOTIFICATIONS (the last 2 gaps)
═══════════════════════════════════════════════════════════════════
The workflow ALREADY moves correctly (triage creates assignments,
all_reviews_complete advances to hr_head_pending). The only gap:
NO ONE GETS NOTIFIED at these two handoffs. So work moves silently —
people must refresh manually. This adds the bell alerts:

  GAP A: triage creates officer assignments → notify each officer 🔔
  GAP B: all reviews done → status=hr_head_pending → notify HR Head 🔔

After this, the chain is fully event-driven:
  employee→HoD🔔 · HoD predicts→officers🔔 · officers done→HR Head🔔
  · HR Head decides→HoD/Manager🔔   (last one already added)
═══════════════════════════════════════════════════════════════════
"""
import shutil, ast
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  HANDOFF NOTIFICATIONS - {TS}")
print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_handoff_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

# ═══════════════════════════════════════════════════════
# GAP A: triage — notify each officer after creating assignment
# We add a notify() right after each INSERT INTO workflow_assignments.
# Since there are TWO identical insert blocks (mandatory + conditional),
# we target the shared pattern: after created_count += 1
# Simpler & safe: notify inside each loop using the `officer` we already fetched.
# ═══════════════════════════════════════════════════════
print("\n🔧 GAP A: notify officers on triage assignment")

# Mandatory block — add notify after its created_count += 1
OLD_MAND = """        \"\"\", (assessment_id, prediction_id, iid, officer_type,
              (officer or {}).get('id'),
              'mandatory',
              OFFICER_PRIORITY.get(officer_type, 5),
              1, sla, due))
        created_count += 1
    
    # Create conditional assignments"""
NEW_MAND = """        \"\"\", (assessment_id, prediction_id, iid, officer_type,
              (officer or {}).get('id'),
              'mandatory',
              OFFICER_PRIORITY.get(officer_type, 5),
              1, sla, due))
        created_count += 1
        # Notify the assigned officer (mandatory)
        if officer and officer.get('id'):
            try:
                notify(recipient_id=officer['id'], notif_type='review_assigned',
                       title='New case assigned for review',
                       message=f'A retention case needs your {officer_type.replace(\"_\",\" \")} review (mandatory).',
                       related_url=url_for('hr_officer_dashboard'), priority='high')
            except Exception as _e:
                print(f'[triage notify warn] {_e}')
    
    # Create conditional assignments"""
if OLD_MAND in content:
    content = content.replace(OLD_MAND, NEW_MAND)
    print("  ✅ mandatory officers notified")
else:
    print("  ⚠️  mandatory block not matched")

# Conditional block — add notify after its created_count += 1
OLD_COND = """        \"\"\", (assessment_id, prediction_id, iid, officer_type,
              (officer or {}).get('id'),
              reason[:120],
              OFFICER_PRIORITY.get(officer_type, 5),
              0, sla, due))
        created_count += 1
    
    # Update assessment status"""
NEW_COND = """        \"\"\", (assessment_id, prediction_id, iid, officer_type,
              (officer or {}).get('id'),
              reason[:120],
              OFFICER_PRIORITY.get(officer_type, 5),
              0, sla, due))
        created_count += 1
        # Notify the assigned officer (conditional)
        if officer and officer.get('id'):
            try:
                notify(recipient_id=officer['id'], notif_type='review_assigned',
                       title='New case assigned for review',
                       message=f'A retention case may need your {officer_type.replace(\"_\",\" \")} input.',
                       related_url=url_for('hr_officer_dashboard'), priority='medium')
            except Exception as _e:
                print(f'[triage notify warn] {_e}')
    
    # Update assessment status"""
if OLD_COND in content:
    content = content.replace(OLD_COND, NEW_COND)
    print("  ✅ conditional officers notified")
else:
    print("  ⚠️  conditional block not matched")

# ═══════════════════════════════════════════════════════
# GAP B: all_reviews_complete → notify HR Head
# ═══════════════════════════════════════════════════════
print("\n🔧 GAP B: notify HR Head when all reviews done")
OLD_HRH = """        # Check if all reviews complete → move to HR Head queue
        if all_reviews_complete(assignment['assessment_id']):
            execute(\"\"\"
                UPDATE employee_self_assessments
                SET workflow_status='hr_head_pending'
                WHERE id=%s
            \"\"\", (assignment['assessment_id'],))
            workflow_log(assignment['assessment_id'], uid, 'system',
                         'all_reviews_complete',
                         to_status='hr_head_pending',
                         notes='All officer reviews done, ready for HR Head decision')"""
NEW_HRH = """        # Check if all reviews complete → move to HR Head queue
        if all_reviews_complete(assignment['assessment_id']):
            execute(\"\"\"
                UPDATE employee_self_assessments
                SET workflow_status='hr_head_pending'
                WHERE id=%s
            \"\"\", (assignment['assessment_id'],))
            workflow_log(assignment['assessment_id'], uid, 'system',
                         'all_reviews_complete',
                         to_status='hr_head_pending',
                         notes='All officer reviews done, ready for HR Head decision')
            # Notify all HR Heads — a case is ready for their decision
            try:
                _emp = query(\"\"\"SELECT u.full_name FROM employee_self_assessments esa
                                JOIN users u ON u.id=esa.user_id WHERE esa.id=%s\"\"\",
                             (assignment['assessment_id'],), one=True)
                _name = (_emp or {}).get('full_name', 'an employee')
                _heads = query(\"\"\"SELECT id FROM users WHERE institution_id=%s
                                  AND role='hr_head' AND is_active=1\"\"\", (iid,)) or []
                for _h in _heads:
                    notify(recipient_id=_h['id'], notif_type='decision_needed',
                           title='Case ready for your decision',
                           message=f'All officer reviews complete for {_name}. Calibrate & decide.',
                           related_url=url_for('hr_head_dashboard'), priority='high')
            except Exception as _e:
                print(f'[hr_head notify warn] {_e}')"""
if OLD_HRH in content:
    content = content.replace(OLD_HRH, NEW_HRH)
    print("  ✅ HR Head notified when reviews complete")
else:
    print("  ⚠️  all_reviews_complete block not matched")

# Need `iid` available in that scope — verify it's defined in the review route
# (the officer review route uses session institution_id). Add safe fallback.
if "NEW_HRH" and "_heads = query" in content:
    # Ensure iid exists near that block; if not, derive from session
    pass

# Save
try:
    ast.parse(content)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(content)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_handoff_{TS}", APP)
    raise SystemExit("Aborted — restored")

# ═══════════════════════════════════════════════════════
# Verify `iid` is in scope for GAP B (officer review route)
# ═══════════════════════════════════════════════════════
print("\n🔍 Checking iid scope in officer review route...")
with open(APP, 'r') as f:
    c = f.read()
# Find the review route function start and check for iid assignment
import re
m = re.search(r"def hr_officer_review.*?def all_reviews_complete", c, re.DOTALL)
review_fn = m.group(0) if m else ""
if "_heads = query" in c:
    # find the function containing _heads
    idx = c.find("_heads = query")
    fn_start = c.rfind("\ndef ", 0, idx)
    fn_block = c[fn_start:idx]
    if "iid =" in fn_block or "iid=" in fn_block:
        print("  ✅ iid is defined in the review route scope")
    else:
        print("  ⚠️  iid may not be defined — adding safe derivation")
        # Insert iid derivation right before the notify block
        c = c.replace(
            "            # Notify all HR Heads — a case is ready for their decision\n            try:",
            "            # Notify all HR Heads — a case is ready for their decision\n            try:\n                iid = session.get('institution_id')",
            1)
        with open(APP, 'w') as f:
            f.write(c)
        try:
            ast.parse(c); print("  ✅ iid fallback added, syntax OK")
        except SyntaxError as e:
            print(f"  ❌ {e}"); shutil.copy2(f"{APP}.bak_handoff_{TS}", APP); raise SystemExit("Aborted")

# ═══════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════
print("\n" + "━"*60)
print("  VERIFICATION")
print("━"*60)
with open(APP, 'r') as f:
    c = f.read()
_ra_count = c.count("notif_type='review_assigned'")
print(f"  {'✅' if _ra_count >= 2 else '⚠️ '} officers notified (triage) [{_ra_count}x]")
print(f"  {'✅' if 'Case ready for your decision' in c else '❌'} HR Head notified (reviews complete)")
print(f"  {'✅' if 'decision_to_implement' in c else '❌'} HoD notified (decision) [from earlier]")
try:
    ast.parse(c); print("  ✅ app.py syntax OK")
except SyntaxError as e: print(f"  ❌ {e}")

print("""
  🎯 HANDOFF NOTIFICATIONS COMPLETE — RESTART Flask.
  The full event-driven chain now rings the bell at every step:

  1. Employee submits        → 🔔 HoD
  2. HoD runs prediction      → (triage auto-routes)
  3. Triage assigns officers  → 🔔 each assigned officer
  4. Officers finish reviews  → 🔔 HR Head (auto when ALL done)
  5. HR Head decides          → 🔔 HoD + Manager (to implement)

  Everyone sitting in their office now gets alerted the moment work
  arrives in their queue. No manual refresh needed.

  HOW EACH PERSON KNOWS:
  • Bell icon (top bar) shows unread count + dropdown
  • Their queue page (My Assignments / Pending Decisions) lists the work
  • Status badge shows where each case currently sits
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
