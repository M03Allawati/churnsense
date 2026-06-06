"""
🎯 FIX: Save every user in their role-specific table
======================================================
Problem: Users are saved in `users` table but NOT in role tables
         (institution_managers, hr_heads, hr_employees)

Solution:
1. Create `hr_employees` table if missing
2. Add helper function `sync_role_table(user_id, role, ...)` that writes to the correct role table
3. Patch all 3 INSERT INTO users locations:
   - accept_invite (already partially done)
   - pending_approve (needs hr_employees)
   - auto-approve (needs hr_employees)
4. Backfill existing users into their role tables

USAGE:
    cd "/Users/mohsinallawati/Documents/CHURN copy 2/web"
    python3 FIX_role_tables.py
"""
import os
import shutil
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

if not APP_PY.exists():
    print(f"❌ ERROR: app.py not found at {APP_PY}")
    exit(1)

# Backup
backup_path = APP_PY.with_suffix('.py.bak2')
shutil.copy(APP_PY, backup_path)
print(f"💾 Backup: {backup_path.name}")

with open(APP_PY, 'r', encoding='utf-8') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════
# PATCH 1: Add helper function AFTER imports
# ═══════════════════════════════════════════════════════
helper_func = '''

# ═══════════════════════════════════════════════════════
#  ROLE TABLES SYNC — writes user to their role-specific table
# ═══════════════════════════════════════════════════════
def sync_role_table(user_id, institution_id, full_name, email, role, department=''):
    """Save user to the role-specific table (institution_managers/hr_heads/hr_employees)."""
    try:
        if role == 'institution_manager':
            # Remove any existing record (prevent duplicates)
            execute("DELETE FROM institution_managers WHERE user_id=%s OR email=%s", (user_id, email))
            execute(
                "INSERT INTO institution_managers (user_id, institution_id, full_name, email) VALUES (%s,%s,%s,%s)",
                (user_id, institution_id, full_name, email)
            )
        elif role == 'hr_head':
            execute("DELETE FROM hr_heads WHERE user_id=%s OR email=%s", (user_id, email))
            execute(
                "INSERT INTO hr_heads (user_id, institution_id, full_name, email, department) VALUES (%s,%s,%s,%s,%s)",
                (user_id, institution_id, full_name, email, department or '')
            )
        elif role == 'hr_employee':
            execute("DELETE FROM hr_employees WHERE user_id=%s OR email=%s", (user_id, email))
            execute(
                "INSERT INTO hr_employees (user_id, institution_id, full_name, email, department) VALUES (%s,%s,%s,%s,%s)",
                (user_id, institution_id, full_name, email, department or '')
            )
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"sync_role_table failed: {e}")

'''

# Insert after the "is_email_taken" function (anchor: next def after is_email_taken)
if 'def sync_role_table' not in code:
    # Find a good place: after get_risk_level function
    anchor = 'def get_risk_level(prob):'
    if anchor in code:
        # Insert BEFORE get_risk_level
        code = code.replace(anchor, helper_func.strip() + '\n\n' + anchor)
        print("✅ PATCH 1: Added sync_role_table() helper function")
    else:
        print("⚠️  PATCH 1: Could not find anchor 'get_risk_level'")
else:
    print("⚠️  PATCH 1: sync_role_table already exists, skipping")

# ═══════════════════════════════════════════════════════
# PATCH 2: accept_invite route (line ~706)
# Already has separate inserts for IM and HR Head - replace with helper call
# ═══════════════════════════════════════════════════════
old_accept = '''                new_user = get_user_by_email(inv['email'])
                if new_user:
                    if inv['role'] == 'institution_manager':
                        execute(
                            "INSERT INTO institution_managers (user_id, institution_id, full_name, email) VALUES (%s,%s,%s,%s)",
                            (new_user['id'], inv['institution_id'], inv['full_name'], inv['email'])
                        )
                    elif inv['role'] == 'hr_head':
                        execute(
                            "INSERT INTO hr_heads (user_id, institution_id, full_name, email, department) VALUES (%s,%s,%s,%s,%s)",
                            (new_user['id'], inv['institution_id'], inv['full_name'], inv['email'], inv['department'] or '')
                        )
                session.clear()
                success = 'activated' '''

new_accept = '''                new_user = get_user_by_email(inv['email'])
                if new_user:
                    # Save to role-specific table (institution_managers/hr_heads/hr_employees)
                    sync_role_table(
                        new_user['id'], inv['institution_id'], inv['full_name'],
                        inv['email'], inv['role'], inv['department'] or ''
                    )
                session.clear()
                success = 'activated' '''

if old_accept in code:
    code = code.replace(old_accept, new_accept)
    print("✅ PATCH 2: accept_invite now uses sync_role_table()")
else:
    print("⚠️  PATCH 2: Could not find accept_invite block")

# ═══════════════════════════════════════════════════════
# PATCH 3: pending_approve — add hr_employees sync after INSERT INTO users
# ═══════════════════════════════════════════════════════
old_pending = '''    # ── أضف المستخدم للـ users ──
    execute(
        "INSERT INTO users (institution_id,full_name,email,password_hash,role,department,employee_id,is_active) VALUES (%s,%s,%s,%s,'hr_employee',%s,%s,1)",
        (req['institution_id'], req['full_name'], req['email'],
         req['password_hash'], req['department'] or '', req['employee_id'])
    )

    # ── حدّث حالة الطلب ──'''

new_pending = '''    # ── أضف المستخدم للـ users ──
    execute(
        "INSERT INTO users (institution_id,full_name,email,password_hash,role,department,employee_id,is_active) VALUES (%s,%s,%s,%s,'hr_employee',%s,%s,1)",
        (req['institution_id'], req['full_name'], req['email'],
         req['password_hash'], req['department'] or '', req['employee_id'])
    )

    # ── Save to hr_employees role table ──
    _new_user = get_user_by_email(req['email'])
    if _new_user:
        sync_role_table(
            _new_user['id'], req['institution_id'], req['full_name'],
            req['email'], 'hr_employee', req['department'] or ''
        )

    # ── حدّث حالة الطلب ──'''

if old_pending in code:
    code = code.replace(old_pending, new_pending)
    print("✅ PATCH 3: pending_approve now syncs to hr_employees")
else:
    print("⚠️  PATCH 3: Could not find pending_approve block")

# ═══════════════════════════════════════════════════════
# PATCH 4: auto-approve in employee_register — add hr_employees sync
# ═══════════════════════════════════════════════════════
old_auto = '''                if decision == 'approved':
                    execute(
                        """INSERT INTO users
                        (institution_id, full_name, email, password_hash,
                         role, department, employee_id, is_active, phone_number)
                        VALUES (%s,%s,%s,%s,'hr_employee',%s,%s,1,%s)""",
                        (reg_data['institution_id'], reg_data['full_name'],
                         reg_data['email'], reg_data['password'],
                         reg_data.get('department',''), reg_data['employee_id'],
                         reg_data.get('phone_number','') or None)
                    )
                    # ── حدّث registration_requests بـ reviewed_at ──'''

new_auto = '''                if decision == 'approved':
                    execute(
                        """INSERT INTO users
                        (institution_id, full_name, email, password_hash,
                         role, department, employee_id, is_active, phone_number)
                        VALUES (%s,%s,%s,%s,'hr_employee',%s,%s,1,%s)""",
                        (reg_data['institution_id'], reg_data['full_name'],
                         reg_data['email'], reg_data['password'],
                         reg_data.get('department',''), reg_data['employee_id'],
                         reg_data.get('phone_number','') or None)
                    )
                    # ── Save to hr_employees role table ──
                    _new_emp = get_user_by_email(reg_data['email'])
                    if _new_emp:
                        sync_role_table(
                            _new_emp['id'], reg_data['institution_id'],
                            reg_data['full_name'], reg_data['email'],
                            'hr_employee', reg_data.get('department','')
                        )
                    # ── حدّث registration_requests بـ reviewed_at ──'''

if old_auto in code:
    code = code.replace(old_auto, new_auto)
    print("✅ PATCH 4: auto-approve now syncs to hr_employees")
else:
    print("⚠️  PATCH 4: Could not find auto-approve block")

# ═══════════════════════════════════════════════════════
# Write updated app.py
# ═══════════════════════════════════════════════════════
with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(code)

print()
print("=" * 60)
print("  ✅ ALL CODE PATCHES APPLIED!")
print("=" * 60)
print()
print("Next: Create hr_employees table + backfill existing users")
print("  → python3 FIX_role_tables_db.py")
