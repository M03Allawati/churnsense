#!/bin/bash
# ════════════════════════════════════════════════════════════════════
# PHASE E.2 — COMPLETE IMPLEMENTATION SCRIPT
# Run from: /Users/mohsinallawati/Documents/CHURN copy 3/web
# ════════════════════════════════════════════════════════════════════

set -e  # Exit on error

PROJECT_DIR="/Users/mohsinallawati/Documents/CHURN copy 3/web"
cd "$PROJECT_DIR"

echo "═══════════════════════════════════════════════════════════════"
echo "  🚀 PHASE E.2 ULTRA IMPLEMENTATION"
echo "═══════════════════════════════════════════════════════════════"

# ════════════════════════════════════════════════════════════════════
# STEP 0: BACKUP
# ════════════════════════════════════════════════════════════════════
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="app.py.bak_phaseE2_gencode_${TIMESTAMP}"

echo ""
echo "📦 [Step 0] Creating backup: ${BACKUP_FILE}"
cp app.py "${BACKUP_FILE}"
echo "✅ Backup created: $(ls -lh ${BACKUP_FILE} | awk '{print $5, $9}')"

# ════════════════════════════════════════════════════════════════════
# STEP 1: SQL — ALTER TABLE users ADD generation_code
# ════════════════════════════════════════════════════════════════════
echo ""
echo "🔧 [Step 1] ALTER TABLE: Adding generation_code column..."

docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 <<'SQL_EOF'
-- Check if column already exists
SET @col_exists = (
  SELECT COUNT(*) FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='churn_db_v2' 
  AND TABLE_NAME='users' 
  AND COLUMN_NAME='generation_code'
);

-- Only ALTER if not exists
SET @sql = IF(@col_exists = 0,
  'ALTER TABLE users ADD COLUMN generation_code VARCHAR(30) DEFAULT NULL UNIQUE AFTER employee_code',
  'SELECT "Column generation_code already exists, skipping" AS status'
);

PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Verify
SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_KEY, COLUMN_DEFAULT
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA='churn_db_v2' 
AND TABLE_NAME='users' 
AND COLUMN_NAME='generation_code';
SQL_EOF

echo "✅ ALTER TABLE done"

# ════════════════════════════════════════════════════════════════════
# STEP 2: PYTHON — Add generate_generation_code() helper
# ════════════════════════════════════════════════════════════════════
echo ""
echo "🐍 [Step 2] Adding generate_generation_code() helper to app.py..."

# Find line number of generate_invitation_code function
HELPER_LINE=$(grep -n "^def generate_invitation_code" app.py | cut -d: -f1)
echo "   Found generate_invitation_code at line: $HELPER_LINE"

# Find end of generate_invitation_code (next def or @app.route)
END_LINE=$(awk -v start=$HELPER_LINE 'NR > start && /^(def |@app\.route)/ {print NR; exit}' app.py)
echo "   Function ends near line: $END_LINE"

# Check if generate_generation_code already exists
if grep -q "^def generate_generation_code" app.py; then
    echo "⚠️  generate_generation_code already exists, skipping insertion"
else
    # Create temp file with new function
    cat > /tmp/new_helper.py <<'PYEOF'


def generate_generation_code(institution_id):
    """
    Generate unique ML-tracking code for staff_member ONLY.
    
    Format: <INST_CODE>-CHURN-<SEQ:04d>
    Examples: TEST-CHURN-0001, SQU-CHURN-0042
    
    Args:
        institution_id (int): The institution ID
    
    Returns:
        str: Unique generation_code, or None if institution invalid
    """
    if not institution_id:
        return None
    
    inst = query(
        "SELECT code FROM institutions WHERE id=%s",
        (institution_id,), one=True
    )
    
    if not inst:
        return None
    
    inst_code = (inst.get('code') or 'INST').upper().strip()
    inst_code = ''.join(c for c in inst_code if c.isalnum())[:10] or 'INST'
    
    max_retries = 5
    for attempt in range(max_retries):
        last = query(
            """SELECT generation_code FROM users 
               WHERE institution_id=%s 
               AND generation_code IS NOT NULL 
               AND generation_code LIKE %s
               ORDER BY id DESC LIMIT 1""",
            (institution_id, f"{inst_code}-CHURN-%"), one=True
        )
        
        if last and last.get('generation_code'):
            try:
                last_seq = int(last['generation_code'].split('-')[-1])
                next_seq = last_seq + 1
            except (ValueError, IndexError):
                next_seq = 1
        else:
            next_seq = 1
        
        candidate = f"{inst_code}-CHURN-{next_seq:04d}"
        
        exists = query(
            "SELECT id FROM users WHERE generation_code=%s",
            (candidate,), one=True
        )
        
        if not exists:
            return candidate
    
    import time
    return f"{inst_code}-CHURN-{int(time.time()) % 10000:04d}"

PYEOF

    # Insert new helper AFTER generate_invitation_code
    # Using awk for precise insertion
    awk -v insert_line=$END_LINE -v new_file="/tmp/new_helper.py" '
    NR == insert_line - 1 {
        print
        while ((getline line < new_file) > 0) print line
        close(new_file)
        next
    }
    { print }
    ' app.py > app.py.tmp && mv app.py.tmp app.py
    
    echo "✅ generate_generation_code() added"
fi

# ════════════════════════════════════════════════════════════════════
# STEP 3: PYTHON — Update accept_invite to use generation_code
# ════════════════════════════════════════════════════════════════════
echo ""
echo "🔄 [Step 3] Updating accept_invite() to insert generation_code..."

# Use Python for precise str_replace (more reliable than sed for multiline)
python3 <<'PYEOF'
import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

OLD = '''            # Step 3: Auto-generate employee_code
            emp_code = generate_employee_code(user_role, inv['institution_id'], dept_id)
            
            # Step 4: INSERT user with pending status
            execute(
                """INSERT INTO users 
                 (institution_id, full_name, email, password_hash, role,
                 department, department_id, employee_id, employee_code,
                 status, is_active, approver_role)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (inv['institution_id'], inv['full_name'], inv['email'],
                 generate_password_hash(password), user_role,
                 inv['department'] or '', dept_id,
                 employee_id or emp_code, emp_code,
                 initial_status, initial_active, approver_role)
            )'''

NEW = '''            # Step 3: Auto-generate employee_code
            emp_code = generate_employee_code(user_role, inv['institution_id'], dept_id)
            
            # Step 3.5: Auto-generate generation_code ONLY for staff_member (ML tracking)
            gen_code = None
            if user_role == 'staff_member':
                gen_code = generate_generation_code(inv['institution_id'])
            
            # Step 4: INSERT user with pending status + generation_code
            execute(
                """INSERT INTO users 
                 (institution_id, full_name, email, password_hash, role,
                 department, department_id, employee_id, employee_code, generation_code,
                 status, is_active, approver_role)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (inv['institution_id'], inv['full_name'], inv['email'],
                 generate_password_hash(password), user_role,
                 inv['department'] or '', dept_id,
                 employee_id or emp_code, emp_code, gen_code,
                 initial_status, initial_active, approver_role)
            )'''

if OLD in content:
    content = content.replace(OLD, NEW)
    with open('app.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ accept_invite INSERT updated successfully")
elif 'generation_code' in content and 'gen_code = generate_generation_code' in content:
    print("⚠️  accept_invite already updated, skipping")
else:
    print("❌ ERROR: Could not find exact OLD block in app.py")
    print("   Manual inspection required. Check lines 2300-2330.")
    exit(1)
PYEOF

# ════════════════════════════════════════════════════════════════════
# STEP 4: VALIDATION — ast.parse() check
# ════════════════════════════════════════════════════════════════════
echo ""
echo "✔️  [Step 4] Validating Python syntax with ast.parse()..."

python3 -c "
import ast
import sys
try:
    with open('app.py', 'r', encoding='utf-8') as f:
        ast.parse(f.read())
    print('✅ Python syntax VALID')
except SyntaxError as e:
    print(f'❌ Syntax error: {e}')
    sys.exit(1)
"

# ════════════════════════════════════════════════════════════════════
# STEP 5: VERIFICATION — Confirm changes
# ════════════════════════════════════════════════════════════════════
echo ""
echo "🔍 [Step 5] Final verification..."

echo ""
echo "▶ Helpers in app.py:"
grep -n "^def generate_" app.py

echo ""
echo "▶ generation_code in app.py:"
grep -c "generation_code" app.py
echo "(expected: 5+ occurrences)"

echo ""
echo "▶ DB schema:"
chmysql -e "SHOW COLUMNS FROM users LIKE 'generation_code';"

echo ""
echo "▶ accept_invite Step 3.5 check:"
grep -A2 "Step 3.5: Auto-generate generation_code" app.py | head -6

echo ""
echo "═══════════════════════════════════════════════════════════════"
echo "  ✅ PHASE E.2 ULTRA IMPLEMENTATION COMPLETE!"
echo "═══════════════════════════════════════════════════════════════"
echo ""
echo "📋 Summary:"
echo "  ✓ Backup: ${BACKUP_FILE}"
echo "  ✓ DB:     users.generation_code column added"
echo "  ✓ App:    generate_generation_code() helper added"
echo "  ✓ App:    accept_invite() now sets generation_code for staff"
echo "  ✓ Syntax: validated with ast.parse()"
echo ""
echo "🎯 Next steps:"
echo "  1. Flask يجب يكون auto-reloaded (لو شغال)"
echo "  2. Test invitation flow مع staff_member"
echo "  3. تأكد generation_code يطلع في DB بصيغة <INST>-CHURN-NNNN"
echo ""
