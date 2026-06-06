"""
🎯 PATCH: Save display_id also in role tables (institution_managers, hr_heads, hr_employees)
"""
import shutil
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

if not APP_PY.exists():
    print(f"❌ app.py not found at {APP_PY}")
    sys.exit(1)

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak5'))
print(f"💾 Backup: app.py.bak5\n")

with open(APP_PY, 'r', encoding='utf-8') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════
# Update sync_role_table to include display_id
# ═══════════════════════════════════════════════════════
old_sync = '''def sync_role_table(user_id, institution_id, full_name, email, role, department=''):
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
        logging.getLogger(__name__).error(f"sync_role_table failed: {e}")'''

new_sync = '''def sync_role_table(user_id, institution_id, full_name, email, role, department=''):
    """Save user to the role-specific table with display_id synchronized."""
    try:
        if role == 'institution_manager':
            execute("DELETE FROM institution_managers WHERE user_id=%s OR email=%s", (user_id, email))
            # Generate display_id based on next IM number
            next_id = query("SELECT COALESCE(MAX(id), 0) + 1 AS n FROM institution_managers", one=True)
            display_id = f"IM-{str(next_id['n']).zfill(3)}"
            execute(
                "INSERT INTO institution_managers (user_id, institution_id, full_name, email, display_id) VALUES (%s,%s,%s,%s,%s)",
                (user_id, institution_id, full_name, email, display_id)
            )
            # Also update users.display_id
            execute("UPDATE users SET display_id=%s WHERE id=%s", (display_id, user_id))
        elif role == 'hr_head':
            execute("DELETE FROM hr_heads WHERE user_id=%s OR email=%s", (user_id, email))
            next_id = query("SELECT COALESCE(MAX(id), 0) + 1 AS n FROM hr_heads", one=True)
            display_id = f"HRH-{str(next_id['n']).zfill(3)}"
            execute(
                "INSERT INTO hr_heads (user_id, institution_id, full_name, email, department, display_id) VALUES (%s,%s,%s,%s,%s,%s)",
                (user_id, institution_id, full_name, email, department or '', display_id)
            )
            execute("UPDATE users SET display_id=%s WHERE id=%s", (display_id, user_id))
        elif role == 'hr_employee':
            execute("DELETE FROM hr_employees WHERE user_id=%s OR email=%s", (user_id, email))
            next_id = query("SELECT COALESCE(MAX(id), 0) + 1 AS n FROM hr_employees", one=True)
            display_id = f"EMP-{str(next_id['n']).zfill(3)}"
            execute(
                "INSERT INTO hr_employees (user_id, institution_id, full_name, email, department, display_id) VALUES (%s,%s,%s,%s,%s,%s)",
                (user_id, institution_id, full_name, email, department or '', display_id)
            )
            execute("UPDATE users SET display_id=%s WHERE id=%s", (display_id, user_id))
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"sync_role_table failed: {e}")'''

if old_sync in code:
    code = code.replace(old_sync, new_sync)
    print("✅ sync_role_table updated — display_id now saved in role tables + users")
else:
    print("⚠️  Could not find sync_role_table (may already be patched)")

with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(code)

print("\n" + "="*60)
print("  ✅ PATCH APPLIED!")
print("="*60)
print("\n⚠️  RESTART FLASK:")
print("   lsof -ti:5001 | xargs kill -9 && python3 app.py")
