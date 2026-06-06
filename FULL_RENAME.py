"""
🎯 FULL RENAME SCRIPT — hr_employee → hr_officer, employee → staff_member
=========================================================================

Safety features:
  ✅ Backup before any change
  ✅ AST validation for Python files
  ✅ Word-boundary regex (no false positives)
  ✅ Specific replacements (only role contexts)
  ✅ Comprehensive logging
"""
import re
import ast
import os
import shutil
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()

print("=" * 72)
print("  🎯 FULL RENAME — Role Clarity Migration")
print("=" * 72 + "\n")

# ═══════════════════════════════════════════════════════════════
# STEP 1: Backup
# ═══════════════════════════════════════════════════════════════
backup_stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup_dir = SCRIPT_DIR / f"_backup_rename_{backup_stamp}"
backup_dir.mkdir(exist_ok=True)
print(f"💾 Backup folder: {backup_dir.name}\n")

files_to_modify = [
    'app.py',
    'database.py',
    'email_service.py',
]
for root, dirs, files in os.walk(SCRIPT_DIR / 'templates'):
    for f in files:
        if f.endswith('.html'):
            files_to_modify.append(os.path.relpath(
                os.path.join(root, f), SCRIPT_DIR))

# Backup each file
for f in files_to_modify:
    src = SCRIPT_DIR / f
    if src.exists():
        dst = backup_dir / Path(f).name
        shutil.copy(src, dst)

print(f"   ✅ Backed up {len(files_to_modify)} files\n")

# ═══════════════════════════════════════════════════════════════
# STEP 2: Define replacements with REGEX safety
# ═══════════════════════════════════════════════════════════════

# Smart replacements — using regex word boundaries
# Format: (regex_pattern, replacement, description)
replacements = [
    # === Python role strings (with quotes around standalone value) ===
    # 'hr_employee' → 'hr_officer' (but NOT in hr_employees variable)
    (
        r"'hr_employee'",  # exact match with single quotes
        "'hr_officer'",
        "Python: 'hr_employee' role string"
    ),
    (
        r'"hr_employee"',  # exact match with double quotes
        '"hr_officer"',
        'Python: "hr_employee" role string'
    ),

    # 'employee' → 'staff_member' (only as standalone role value)
    # Must be careful — 'employee' might appear in employee_profile etc.
    # We match 'employee' (single quotes) but NOT 'employee_id' or similar
    (
        r"role['\"]?\s*==\s*['\"]employee['\"]",
        "role == 'staff_member'",
        "Python: role == 'employee' check"
    ),
    (
        r"['\"]employee['\"]:\s",  # in dict: 'employee': ...
        "'staff_member': ",
        "Python: 'employee' as dict key"
    ),

    # Variable: hr_employees → hr_officers (variable naming)
    (
        r'\bhr_employees\b',
        'hr_officers',
        "Variable: hr_employees → hr_officers"
    ),

    # === UI Text labels ===
    (
        r'\bHR Employees?\b',
        lambda m: 'HR Officers' if m.group(0).endswith('s') else 'HR Officer',
        "UI: HR Employee(s) → HR Officer(s)"
    ),
]

# ═══════════════════════════════════════════════════════════════
# STEP 3: Apply replacements file by file
# ═══════════════════════════════════════════════════════════════
print("=" * 72)
print("  🔨 Applying replacements ...")
print("=" * 72 + "\n")

total_changes = 0
per_file_summary = {}

for filepath in files_to_modify:
    abs_path = SCRIPT_DIR / filepath
    if not abs_path.exists():
        continue

    with open(abs_path, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content
    file_changes = 0

    for pattern, replacement, description in replacements:
        if callable(replacement):
            # Use callable replacement (for HR Employee/Employees)
            new_content, n = re.subn(pattern, replacement, content)
        else:
            new_content, n = re.subn(pattern, replacement, content)
        if n > 0:
            file_changes += n
            content = new_content

    # === Special handling for ENUM declarations ===
    # MySQL/users.role ENUM: 'super_admin','institution_manager','hr_head','hr_employee','employee'
    # These appear in SQL strings — already covered by the quote patterns

    # === Validate Python files ===
    if filepath.endswith('.py') and content != original:
        try:
            ast.parse(content)
        except SyntaxError as e:
            print(f"  ❌ {filepath}: Syntax error after rename — REVERTING")
            print(f"     Line {e.lineno}: {e.msg}")
            content = original
            file_changes = 0

    if content != original:
        with open(abs_path, 'w', encoding='utf-8') as f:
            f.write(content)
        per_file_summary[filepath] = file_changes
        total_changes += file_changes
        print(f"  ✅ {filepath:<45} {file_changes:>4} changes")

# ═══════════════════════════════════════════════════════════════
# STEP 4: Special — update SQL ENUM values via migration script
# ═══════════════════════════════════════════════════════════════
print("\n" + "=" * 72)
print("  🔨 Database ENUM migration ...")
print("=" * 72 + "\n")

import pymysql
DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit': False,
}

conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        # Check current ENUM
        cur.execute("SHOW COLUMNS FROM users WHERE Field='role'")
        col = cur.fetchone()
        print(f"  📊 Current ENUM: {col['Type']}")

        # Step 1: Add new values WHILE keeping old ones (transition)
        cur.execute("""
            ALTER TABLE users MODIFY role
            ENUM('super_admin','institution_manager','hr_head',
                 'hr_employee','hr_officer','dept_head',
                 'employee','staff_member')
            NOT NULL DEFAULT 'staff_member'
        """)
        print("  ✅ Extended ENUM with new values")

        # Step 2: Migrate existing data
        cur.execute("UPDATE users SET role='hr_officer' WHERE role='hr_employee'")
        n1 = cur.rowcount
        cur.execute("UPDATE users SET role='staff_member' WHERE role='employee'")
        n2 = cur.rowcount
        print(f"  ✅ Migrated {n1} hr_employee → hr_officer, {n2} employee → staff_member")

        # Step 3: Remove old values from ENUM (final state)
        cur.execute("""
            ALTER TABLE users MODIFY role
            ENUM('super_admin','institution_manager','hr_head',
                 'hr_officer','dept_head','staff_member')
            NOT NULL DEFAULT 'staff_member'
        """)
        print("  ✅ Cleaned ENUM — old values removed")

        # Same for invitations.role if it's an ENUM
        # (it's VARCHAR(50) so we just update values)
        cur.execute("UPDATE invitations SET role='hr_officer' WHERE role='hr_employee'")
        n3 = cur.rowcount
        cur.execute("UPDATE invitations SET role='staff_member' WHERE role='employee'")
        n4 = cur.rowcount
        if n3 + n4 > 0:
            print(f"  ✅ Updated {n3+n4} pending invitations")

        conn.commit()
        print("  💾 DB migration committed")

except Exception as e:
    conn.rollback()
    print(f"  ❌ DB ERROR — rolled back: {e}")
    raise
finally:
    conn.close()

# ═══════════════════════════════════════════════════════════════
# SUMMARY
# ═══════════════════════════════════════════════════════════════
print("\n" + "=" * 72)
print("  ✅ RENAME COMPLETE!")
print("=" * 72)
print(f"\n  📊 Total file changes: {total_changes}")
print(f"  📊 Files modified: {len(per_file_summary)}")
print(f"  💾 Backups in: {backup_dir.name}")
print(f"""
🎯 What changed:
  • DB: users.role ENUM no longer has 'hr_employee' or 'employee'
  • DB: 'hr_employee' migrated → 'hr_officer'
  • DB: 'employee' migrated → 'staff_member'
  • Code: ~{total_changes} references updated
  • UI: "HR Employee" → "HR Officer" everywhere

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

⚠️  Test thoroughly:
  1. Login as Super Admin
  2. Visit /admin/users
  3. Tab "HR Employees" should now show "HR Officers"
  4. Try inviting a new HR Officer
""")
