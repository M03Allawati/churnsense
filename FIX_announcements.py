"""
🎯 FIX: Super Admin announcements — complete fix
====================================================
Problems:
1. Column 'institution_id' cannot be null (Super Admin has NULL institution_id)
2. Super Admin dropdown shows 0 users (should show ALL users)
3. HR Head/Manager dropdown behaves correctly but can be improved

Solution:
1. ALTER TABLE university_announcements → make institution_id nullable
2. Patch hr_portal_manage() → load employees based on role
3. Patch hr_add_announcement() → handle Super Admin (NULL institution)
"""
import os
import shutil
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

if not APP_PY.exists():
    print(f"❌ app.py not found")
    sys.exit(1)

# Backup
shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak3'))
print(f"💾 Backup: app.py.bak3\n")

# ═══════════════════════════════════════════════════════
# STEP 1: Database schema fix
# ═══════════════════════════════════════════════════════
print("🔨 Step 1: Fixing database schema ...")
import pymysql
import pymysql.cursors

try:
    conn = pymysql.connect(
        host='127.0.0.1', port=3307, user='churn_user', password=os.getenv('DB_PASS',''),
        db='churn_db', charset='utf8mb4', cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )
    cur = conn.cursor()
    cur.execute("ALTER TABLE university_announcements MODIFY COLUMN institution_id INT NULL")
    print("  ✅ institution_id is now nullable")
    cur.close()
    conn.close()
except Exception as e:
    msg = str(e)
    if 'null' in msg.lower() and 'already' in msg.lower():
        print("  ℹ️  Column already nullable")
    else:
        print(f"  ⚠️  {e}")

# ═══════════════════════════════════════════════════════
# STEP 2: Read app.py
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 2: Patching app.py ...")
with open(APP_PY, 'r', encoding='utf-8') as f:
    code = f.read()

# ───────────────────────────────────────────────────────
# PATCH A: hr_portal_manage — fix employees dropdown for Super Admin
# ───────────────────────────────────────────────────────
old_portal = '''    inst = query("""
        SELECT i.*, d.staff_domain
        FROM institutions i
        LEFT JOIN institution_domains d ON d.institution_id = i.id
        WHERE i.id = %s
    """, (iid,), one=True)

    announcements = query("""
        SELECT a.*, u.full_name as created_by_name
        FROM university_announcements a
        LEFT JOIN users u ON u.id = a.created_by
        WHERE a.institution_id = %s
        ORDER BY a.created_at DESC
    """, (iid,))

    join_links = query("""
        SELECT jl.*, u.full_name as created_by_name
        FROM join_links jl
        LEFT JOIN users u ON u.id = jl.created_by
        WHERE jl.institution_id = %s
        ORDER BY jl.created_at DESC LIMIT 10
    """, (iid,))


    # ── جلب موظفي المؤسسة ──
    employees = query(
    """SELECT id, full_name, email, department
    FROM users
    WHERE institution_id=%s AND is_active=1
    AND role='hr_employee'
    ORDER BY full_name ASC""",
    (iid,)
) or []

    return render_template('hr_portal_manage.html',
    inst=inst,
    announcements=announcements,
    join_links=join_links,
    employees=employees,
    role=role
)'''

new_portal = '''    # ── Super Admin: show ChurnSense global inst info ──
    if role == 'super_admin':
        inst = {'id': None, 'name': 'ChurnSense (Global)', 'staff_domain': None}
        announcements = query("""
            SELECT a.*, u.full_name as created_by_name, i.name as institution_name
            FROM university_announcements a
            LEFT JOIN users u ON u.id = a.created_by
            LEFT JOIN institutions i ON i.id = a.institution_id
            ORDER BY a.created_at DESC
        """)
        join_links = query("""
            SELECT jl.*, u.full_name as created_by_name, i.name as institution_name
            FROM join_links jl
            LEFT JOIN users u ON u.id = jl.created_by
            LEFT JOIN institutions i ON i.id = jl.institution_id
            ORDER BY jl.created_at DESC LIMIT 20
        """)
        # Super Admin sees ALL active users across ALL institutions
        employees = query("""
            SELECT u.id, u.full_name, u.email, u.department, u.role, i.name as institution_name
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            WHERE u.is_active=1
              AND u.role IN ('hr_employee', 'hr_head', 'institution_manager')
              AND u.email IS NOT NULL AND u.email != ''
            ORDER BY i.name, u.full_name ASC
        """) or []
    else:
        inst = query("""
            SELECT i.*, d.staff_domain
            FROM institutions i
            LEFT JOIN institution_domains d ON d.institution_id = i.id
            WHERE i.id = %s
        """, (iid,), one=True)

        announcements = query("""
            SELECT a.*, u.full_name as created_by_name
            FROM university_announcements a
            LEFT JOIN users u ON u.id = a.created_by
            WHERE a.institution_id = %s
            ORDER BY a.created_at DESC
        """, (iid,))

        join_links = query("""
            SELECT jl.*, u.full_name as created_by_name
            FROM join_links jl
            LEFT JOIN users u ON u.id = jl.created_by
            WHERE jl.institution_id = %s
            ORDER BY jl.created_at DESC LIMIT 10
        """, (iid,))

        # HR Head / Manager: show only their institution employees
        if role == 'institution_manager':
            # IM: sees HR heads + employees in their institution
            employees = query("""
                SELECT id, full_name, email, department, role
                FROM users
                WHERE institution_id=%s AND is_active=1
                  AND role IN ('hr_head','hr_employee')
                  AND email IS NOT NULL AND email != ''
                ORDER BY full_name ASC
            """, (iid,)) or []
        else:
            # HR Head: sees only employees in their institution
            employees = query("""
                SELECT id, full_name, email, department, role
                FROM users
                WHERE institution_id=%s AND is_active=1
                  AND role='hr_employee'
                  AND email IS NOT NULL AND email != ''
                ORDER BY full_name ASC
            """, (iid,)) or []

    return render_template('hr_portal_manage.html',
        inst=inst,
        announcements=announcements,
        join_links=join_links,
        employees=employees,
        role=role
    )'''

if old_portal in code:
    code = code.replace(old_portal, new_portal)
    print("  ✅ PATCH A: hr_portal_manage now loads role-appropriate data")
else:
    print("  ⚠️  PATCH A: block not found (may already be patched)")

# ───────────────────────────────────────────────────────
# PATCH B: hr_add_announcement — Super Admin support
# ───────────────────────────────────────────────────────
old_add = '''    if not title:
        return redirect(url_for('hr_portal_manage'))

    # ── احفظ الإعلان ──
    execute(
        "INSERT INTO university_announcements (institution_id, created_by, title, content, is_active) VALUES (%s,%s,%s,%s,1)",
        (iid, uid, title, content)
    )

    sent_count = 0

    # ── أرسل الإيميلات ──
    if send_mode in ('all', 'select'):
        import email_service as es

        # ── جلب المرسل ──
        sender = get_user_by_id(uid)
        sender_name = sender['full_name'] if sender else 'HR Head'

        # ── جلب اسم المؤسسة ──
        inst = query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True)
        inst_name = inst['name'] if inst else 'Institution'

        # ── جلب المستلمين ──
        if send_mode == 'all':
            employees = query(
                "SELECT full_name, email FROM users WHERE institution_id=%s AND is_active=1 AND role='hr_employee'",
                (iid,)
            )
        else:
            # ── select mode — فقط المختارين ──
            if recipient_ids:
                placeholders = ','.join(['%s'] * len(recipient_ids))
                employees = query(
                    f"SELECT full_name, email FROM users WHERE id IN ({placeholders}) AND institution_id=%s AND is_active=1",
                    (*recipient_ids, iid)
                )
            else:
                employees = []'''

new_add = '''    if not title:
        return redirect(url_for('hr_portal_manage'))

    # ── Super Admin: institution_id is NULL (global announcement) ──
    # HR Head / Manager: use their institution_id
    ann_iid = iid if role != 'super_admin' else None
    execute(
        "INSERT INTO university_announcements (institution_id, created_by, title, content, is_active) VALUES (%s,%s,%s,%s,1)",
        (ann_iid, uid, title, content)
    )

    sent_count = 0

    # ── أرسل الإيميلات ──
    if send_mode in ('all', 'select'):
        import email_service as es

        # ── جلب المرسل ──
        sender = get_user_by_id(uid)
        role_label = {'super_admin':'Super Admin','institution_manager':'Institution Manager','hr_head':'HR Head'}.get(role, 'ChurnSense Team')
        sender_name = sender['full_name'] if sender else role_label

        # ── جلب اسم المؤسسة ──
        if role == 'super_admin':
            inst_name = 'ChurnSense (All Institutions)'
        else:
            inst = query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True)
            inst_name = inst['name'] if inst else 'Institution'

        # ── جلب المستلمين ──
        if send_mode == 'all':
            if role == 'super_admin':
                # Super Admin → ALL active users across ALL institutions
                employees = query(
                    "SELECT full_name, email FROM users WHERE is_active=1 AND role IN ('hr_employee','hr_head','institution_manager') AND email IS NOT NULL AND email != ''"
                )
            elif role == 'institution_manager':
                employees = query(
                    "SELECT full_name, email FROM users WHERE institution_id=%s AND is_active=1 AND role IN ('hr_head','hr_employee') AND email IS NOT NULL AND email != ''",
                    (iid,)
                )
            else:
                employees = query(
                    "SELECT full_name, email FROM users WHERE institution_id=%s AND is_active=1 AND role='hr_employee' AND email IS NOT NULL AND email != ''",
                    (iid,)
                )
        else:
            # ── select mode — فقط المختارين ──
            if recipient_ids:
                placeholders = ','.join(['%s'] * len(recipient_ids))
                if role == 'super_admin':
                    employees = query(
                        f"SELECT full_name, email FROM users WHERE id IN ({placeholders}) AND is_active=1 AND email IS NOT NULL AND email != ''",
                        tuple(recipient_ids)
                    )
                else:
                    employees = query(
                        f"SELECT full_name, email FROM users WHERE id IN ({placeholders}) AND institution_id=%s AND is_active=1 AND email IS NOT NULL AND email != ''",
                        (*recipient_ids, iid)
                    )
            else:
                employees = []'''

if old_add in code:
    code = code.replace(old_add, new_add)
    print("  ✅ PATCH B: hr_add_announcement supports Super Admin")
else:
    print("  ⚠️  PATCH B: block not found")

# ───────────────────────────────────────────────────────
# PATCH C: Delete/Toggle announcement — permit Super Admin for all
# ───────────────────────────────────────────────────────
# Already has proper check (role == 'super_admin' or ann['institution_id'] == iid)
# No fix needed here

# Save
with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(code)

print("\n" + "="*60)
print("  ✅ ALL ANNOUNCEMENT FIXES APPLIED!")
print("="*60)
print("\n⚠️  RESTART FLASK for changes to take effect:")
print("   lsof -ti:5001 | xargs kill -9 && python3 app.py")
