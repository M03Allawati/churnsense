#!/bin/bash
# ════════════════════════════════════════════════════════════════════
# FIX: Add missing /manager/users route
# (Previous script skipped it due to false-positive in docstring detection)
# ════════════════════════════════════════════════════════════════════

set -e

PROJECT_DIR="/Users/mohsinallawati/Documents/CHURN copy 3/web"
cd "$PROJECT_DIR"

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
APP_BAK="app.py.bak_routefix_${TIMESTAMP}"

echo "═══════════════════════════════════════════════════════════════"
echo "  🔧 FIX: Add /manager/users route"
echo "═══════════════════════════════════════════════════════════════"

# Backup
echo ""
echo "📦 Creating backup..."
cp app.py "$APP_BAK"
echo "  ✅ $APP_BAK"

# Verify route is actually missing (check for the FUNCTION not the docstring)
echo ""
echo "🔍 Verifying current state..."
ROUTE_EXISTS=$(grep -c "^def manager_manage_users" app.py || echo "0")

if [ "$ROUTE_EXISTS" -gt "0" ]; then
    echo "  ⚠️  Function manager_manage_users already exists at:"
    grep -n "^def manager_manage_users" app.py
    echo "  Aborting - nothing to do."
    exit 0
fi

echo "  ✓ Function does NOT exist, proceeding to add route"

# Add the route at the END of the file
echo ""
echo "🛣️  Appending /manager/users route to end of app.py..."

python3 << 'PYEOF'
with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Double-check using function definition (not docstring text)
if '\ndef manager_manage_users(' in content:
    print("  ⚠️  Function already exists, skipping")
    exit(0)

new_route = '''

# ════════════════════════════════════════════════════════════
#  MANAGER: Manage Users (HR Heads + Dept Heads)
# ════════════════════════════════════════════════════════════
@app.route('/manager/users')
@login_required
@role_required('institution_manager')
def manager_manage_users():
    """Institution Manager: manage HR Heads and Dept Heads in their institution."""
    iid = session.get('institution_id')
    
    users = query("""
        SELECT u.*, d.name as dept_name
        FROM users u
        LEFT JOIN departments d ON d.id = u.department_id
        WHERE u.institution_id = %s 
        AND u.role IN ('hr_head', 'dept_head')
        ORDER BY u.role DESC, u.full_name
    """, (iid,)) or []
    
    pending_invites = query("""
        SELECT i.*, u.full_name as inviter_name
        FROM invitations i
        LEFT JOIN users u ON u.id = i.invited_by
        WHERE i.institution_id = %s 
        AND i.used = 0
        AND i.role IN ('hr_head', 'dept_head')
        AND i.expires_at > NOW()
        ORDER BY i.id DESC
    """, (iid,)) or []
    
    stats = {
        'total': len(users),
        'active': sum(1 for u in users if u.get('status') == 'active'),
        'pending': sum(1 for u in users if u.get('status') == 'pending'),
        'hr_heads': sum(1 for u in users if u.get('role') == 'hr_head'),
        'dept_heads': sum(1 for u in users if u.get('role') == 'dept_head'),
        'pending_invites': len(pending_invites),
    }
    
    departments = query(
        "SELECT id, name, code FROM departments WHERE institution_id=%s AND is_active=1 ORDER BY name",
        (iid,)
    ) or []
    
    return render_template('manage_users_manager.html',
                         users=users,
                         pending_invites=pending_invites,
                         stats=stats,
                         departments=departments)
'''

content = content.rstrip() + '\n' + new_route + '\n'

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("  ✅ Route appended to end of app.py")
PYEOF

# Validate
echo ""
echo "✔️  Validating Python syntax..."
python3 -c "
import ast
with open('app.py') as f:
    ast.parse(f.read())
print('  ✅ Python syntax VALID')
"

# Verify route now exists (function definition, not docstring)
echo ""
echo "🔍 Final verification:"
echo ""
echo "▶ Function definition (should show line number):"
grep -n "^def manager_manage_users" app.py

echo ""
echo "▶ Route decorator (should show line number):"
grep -n "^@app.route('/manager/users')" app.py

echo ""
echo "═══════════════════════════════════════════════════════════════"
echo "  ✅ ROUTE FIX COMPLETE!"
echo "═══════════════════════════════════════════════════════════════"
echo ""
echo "🧪 Test now:"
echo "  1. Flask should auto-reload"
echo "  2. Login: m03allawati@gmail.com / Demo@2026"  
echo "  3. Visit: http://localhost:5002/manager/users"
echo ""
echo "↩️  Rollback if needed:"
echo "  cp $APP_BAK app.py"
echo ""
