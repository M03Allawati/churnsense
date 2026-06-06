#!/bin/bash
# ════════════════════════════════════════════════════════════════════
# PHASE A + B v2: Fixed login_required regex pattern
# ════════════════════════════════════════════════════════════════════

set -e

PROJECT_DIR="/Users/mohsinallawati/Documents/CHURN copy 3/web"
cd "$PROJECT_DIR"

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
APP_BAK="app.py.bak_manageusers_v2_${TIMESTAMP}"
BASE_BAK="templates/base.html.bak_manageusers_v2_${TIMESTAMP}"

echo "═══════════════════════════════════════════════════════════════"
echo "  🚀 PHASE A + B v2: Fixed regex"
echo "═══════════════════════════════════════════════════════════════"
echo ""
echo "🕒 Timestamp: $TIMESTAMP"

# ════════════════════════════════════════════════════════════════════
# STEP 0: BACKUP
# ════════════════════════════════════════════════════════════════════
echo ""
echo "📦 [Step 0/8] Creating backups..."

cp app.py "$APP_BAK"
echo "  ✅ $APP_BAK"

cp templates/base.html "$BASE_BAK"
echo "  ✅ $BASE_BAK"

# ════════════════════════════════════════════════════════════════════
# STEP 1: ADD @role_required DECORATOR (FIXED REGEX)
# ════════════════════════════════════════════════════════════════════
echo ""
echo "🔑 [Step 1/8] Adding @role_required decorator..."

python3 << 'PYEOF'
import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

if 'def role_required(' in content:
    print("  ⚠️  role_required already exists, skipping")
else:
    # FIXED: The actual function uses `def decorated(...)` not `def decorated_function`
    # Match pattern: def login_required... return decorated
    pattern = r'(def login_required\(f\):.*?return decorated\n)'
    match = re.search(pattern, content, re.DOTALL)
    
    if not match:
        # Fallback: try alternative patterns
        pattern_alt = r'(def login_required\(f\):.*?\n    return [a-z_]+\n)'
        match = re.search(pattern_alt, content, re.DOTALL)
    
    if not match:
        print("  ❌ ERROR: Could not find login_required function ending")
        print("  📝 Check manually around line 396")
        exit(1)
    
    insert_pos = match.end()
    
    new_decorator = '''
def role_required(*allowed_roles):
    """
    Decorator: restrict access to specific roles only.
    Use AFTER @login_required.
    
    Usage:
        @app.route('/manager/users')
        @login_required
        @role_required('institution_manager')
        def my_route(): ...
    """
    from functools import wraps
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            user_role = session.get('role', '')
            if user_role not in allowed_roles:
                flash('You do not have permission to access this page.', 'error')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return wrapper
    return decorator
'''
    
    content = content[:insert_pos] + new_decorator + content[insert_pos:]
    
    with open('app.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("  ✅ @role_required decorator added (after login_required)")
PYEOF

# Validate immediately after Step 1
python3 -c "
import ast
with open('app.py') as f:
    ast.parse(f.read())
print('  ✓ Syntax valid after Step 1')
"

# ════════════════════════════════════════════════════════════════════
# STEP 2: EXTEND /admin/users/add TO SUPPORT dept_head INVITES
# ════════════════════════════════════════════════════════════════════
echo ""
echo "🔧 [Step 2/8] Extending /admin/users/add to support dept_head..."

python3 << 'PYEOF'
with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

if "role not in ('super_admin', 'institution_manager', 'hr_head', 'dept_head')" in content:
    print("  ⚠️  Already extended for dept_head, skipping")
else:
    OLD = "if role not in ('super_admin', 'institution_manager', 'hr_head'):\n        return redirect(url_for('dashboard'))"
    
    NEW = """if role not in ('super_admin', 'institution_manager', 'hr_head', 'dept_head'):
        return redirect(url_for('dashboard'))
    # Dept Head can only invite staff_member in their own department
    if role == 'dept_head':
        user_role = 'staff_member'
        inst_id = iid"""
    
    if OLD in content:
        content = content.replace(OLD, NEW)
        with open('app.py', 'w', encoding='utf-8') as f:
            f.write(content)
        print("  ✅ /admin/users/add extended for dept_head")
    else:
        print("  ⚠️  Could not find exact OLD block — keeping admin_add_user unchanged")
        print("  📝 (Non-critical: Dept Head invites can be added in Phase D)")
PYEOF

python3 -c "
import ast
with open('app.py') as f:
    ast.parse(f.read())
print('  ✓ Syntax valid after Step 2')
"

# ════════════════════════════════════════════════════════════════════
# STEP 3: ADD ROUTE /manager/users
# ════════════════════════════════════════════════════════════════════
echo ""
echo "🛣️  [Step 3/8] Adding route /manager/users..."

python3 << 'PYEOF'
with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

if "@app.route('/manager/users')" in content or "def manager_manage_users" in content:
    print("  ⚠️  /manager/users route already exists, skipping")
else:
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
    
    # Get HR Heads + Dept Heads in this institution
    users = query("""
        SELECT u.*, d.name as dept_name
        FROM users u
        LEFT JOIN departments d ON d.id = u.department_id
        WHERE u.institution_id = %s 
        AND u.role IN ('hr_head', 'dept_head')
        ORDER BY u.role DESC, u.full_name
    """, (iid,)) or []
    
    # Pending invitations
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
    
    print("  ✅ /manager/users route added")
PYEOF

# ════════════════════════════════════════════════════════════════════
# STEP 4: VALIDATE PYTHON SYNTAX
# ════════════════════════════════════════════════════════════════════
echo ""
echo "✔️  [Step 4/8] Validating Python syntax..."

python3 -c "
import ast
with open('app.py', 'r', encoding='utf-8') as f:
    ast.parse(f.read())
print('  ✅ Python syntax VALID')
"

# ════════════════════════════════════════════════════════════════════
# STEP 5: CREATE TEMPLATE
# ════════════════════════════════════════════════════════════════════
echo ""
echo "🎨 [Step 5/8] Creating manage_users_manager.html template..."

if [ -f "templates/manage_users_manager.html" ]; then
    cp templates/manage_users_manager.html "templates/manage_users_manager.html.bak_${TIMESTAMP}"
    echo "  ⚠️  Template existed, backed up"
fi

cat > templates/manage_users_manager.html << 'TEMPLATE_EOF'
{% extends "base.html" %}
{% block title %}Manage Users — Manager{% endblock %}

{% block content %}
<div style="padding: 24px; max-width: 1400px; margin: 0 auto;">

    <!-- Header -->
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; flex-wrap: wrap; gap: 16px;">
        <div>
            <h1 style="margin: 0; font-size: 28px;">👥 Manage Users</h1>
            <p style="margin: 6px 0 0 0; opacity: 0.7;">Manage HR Heads and Department Heads in your institution</p>
        </div>
        <button onclick="document.getElementById('inviteModal').style.display='flex'"
                style="padding: 10px 20px; background: #4f46e5; color: white; border: none; border-radius: 8px; cursor: pointer; font-weight: 600;">
            + Invite User
        </button>
    </div>

    <!-- Stats -->
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 14px; margin-bottom: 24px;">
        <div style="background: rgba(255,255,255,0.04); padding: 18px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.08);">
            <div style="opacity: 0.6; font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px;">Total</div>
            <div style="font-size: 30px; font-weight: 700; margin-top: 4px;">{{ stats.total }}</div>
        </div>
        <div style="background: rgba(34,197,94,0.08); padding: 18px; border-radius: 12px; border: 1px solid rgba(34,197,94,0.2);">
            <div style="opacity: 0.7; font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px; color: #4ade80;">Active</div>
            <div style="font-size: 30px; font-weight: 700; margin-top: 4px;">{{ stats.active }}</div>
        </div>
        <div style="background: rgba(251,191,36,0.08); padding: 18px; border-radius: 12px; border: 1px solid rgba(251,191,36,0.2);">
            <div style="opacity: 0.7; font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px; color: #fbbf24;">Pending</div>
            <div style="font-size: 30px; font-weight: 700; margin-top: 4px;">{{ stats.pending }}</div>
        </div>
        <div style="background: rgba(139,92,246,0.08); padding: 18px; border-radius: 12px; border: 1px solid rgba(139,92,246,0.2);">
            <div style="opacity: 0.7; font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px; color: #a78bfa;">HR Heads</div>
            <div style="font-size: 30px; font-weight: 700; margin-top: 4px;">{{ stats.hr_heads }}</div>
        </div>
        <div style="background: rgba(6,182,212,0.08); padding: 18px; border-radius: 12px; border: 1px solid rgba(6,182,212,0.2);">
            <div style="opacity: 0.7; font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px; color: #67e8f9;">Dept Heads</div>
            <div style="font-size: 30px; font-weight: 700; margin-top: 4px;">{{ stats.dept_heads }}</div>
        </div>
        <div style="background: rgba(249,115,22,0.08); padding: 18px; border-radius: 12px; border: 1px solid rgba(249,115,22,0.2);">
            <div style="opacity: 0.7; font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px; color: #fb923c;">Invites</div>
            <div style="font-size: 30px; font-weight: 700; margin-top: 4px;">{{ stats.pending_invites }}</div>
        </div>
    </div>

    <!-- Tabs -->
    <div style="display: flex; gap: 16px; margin-bottom: 16px; border-bottom: 1px solid rgba(255,255,255,0.1);">
        <button onclick="showTab('active')" id="tab-active-btn"
                style="background: none; border: none; padding: 12px 20px; color: inherit; cursor: pointer; border-bottom: 2px solid #4f46e5; font-weight: 600;">
            Active Users ({{ users|length }})
        </button>
        <button onclick="showTab('invites')" id="tab-invites-btn"
                style="background: none; border: none; padding: 12px 20px; color: inherit; opacity: 0.6; cursor: pointer; border-bottom: 2px solid transparent;">
            Pending Invites ({{ pending_invites|length }})
        </button>
    </div>

    <!-- Active Users -->
    <div id="tab-active">
        {% if users %}
        <div style="background: rgba(255,255,255,0.03); border-radius: 12px; overflow: auto; border: 1px solid rgba(255,255,255,0.08);">
            <table style="width: 100%; border-collapse: collapse; min-width: 700px;">
                <thead>
                    <tr style="background: rgba(255,255,255,0.05);">
                        <th style="padding: 14px; text-align: left; font-size: 12px; text-transform: uppercase; opacity: 0.7;">Name</th>
                        <th style="padding: 14px; text-align: left; font-size: 12px; text-transform: uppercase; opacity: 0.7;">Email</th>
                        <th style="padding: 14px; text-align: left; font-size: 12px; text-transform: uppercase; opacity: 0.7;">Role</th>
                        <th style="padding: 14px; text-align: left; font-size: 12px; text-transform: uppercase; opacity: 0.7;">Department</th>
                        <th style="padding: 14px; text-align: left; font-size: 12px; text-transform: uppercase; opacity: 0.7;">Status</th>
                        <th style="padding: 14px; text-align: left; font-size: 12px; text-transform: uppercase; opacity: 0.7;">Joined</th>
                    </tr>
                </thead>
                <tbody>
                    {% for u in users %}
                    <tr style="border-top: 1px solid rgba(255,255,255,0.05);">
                        <td style="padding: 14px;"><strong>{{ u.full_name }}</strong></td>
                        <td style="padding: 14px; opacity: 0.85;">{{ u.email }}</td>
                        <td style="padding: 14px;">
                            {% if u.role == 'hr_head' %}
                                <span style="background: rgba(139,92,246,0.15); color: #a78bfa; padding: 4px 10px; border-radius: 6px; font-size: 12px; font-weight: 600;">HR Head</span>
                            {% elif u.role == 'dept_head' %}
                                <span style="background: rgba(6,182,212,0.15); color: #67e8f9; padding: 4px 10px; border-radius: 6px; font-size: 12px; font-weight: 600;">Dept Head</span>
                            {% endif %}
                        </td>
                        <td style="padding: 14px; opacity: 0.85;">{{ u.dept_name or u.department or '—' }}</td>
                        <td style="padding: 14px;">
                            {% if u.status == 'active' %}
                                <span style="background: rgba(34,197,94,0.15); color: #4ade80; padding: 4px 10px; border-radius: 6px; font-size: 12px;">✓ Active</span>
                            {% elif u.status == 'pending' %}
                                <span style="background: rgba(251,191,36,0.15); color: #fbbf24; padding: 4px 10px; border-radius: 6px; font-size: 12px;">⏳ Pending</span>
                            {% else %}
                                <span style="background: rgba(239,68,68,0.15); color: #f87171; padding: 4px 10px; border-radius: 6px; font-size: 12px;">✗ Rejected</span>
                            {% endif %}
                        </td>
                        <td style="padding: 14px; opacity: 0.7; font-size: 13px;">
                            {{ u.created_at.strftime('%Y-%m-%d') if u.created_at else '—' }}
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        {% else %}
        <div style="text-align: center; padding: 60px 20px; opacity: 0.6;">
            <div style="font-size: 48px; margin-bottom: 12px;">👥</div>
            <p>No users yet. Invite your first HR Head or Department Head!</p>
        </div>
        {% endif %}
    </div>

    <!-- Pending Invites -->
    <div id="tab-invites" style="display: none;">
        {% if pending_invites %}
        <div style="background: rgba(255,255,255,0.03); border-radius: 12px; overflow: auto; border: 1px solid rgba(255,255,255,0.08);">
            <table style="width: 100%; border-collapse: collapse; min-width: 700px;">
                <thead>
                    <tr style="background: rgba(255,255,255,0.05);">
                        <th style="padding: 14px; text-align: left; font-size: 12px; text-transform: uppercase; opacity: 0.7;">Name</th>
                        <th style="padding: 14px; text-align: left; font-size: 12px; text-transform: uppercase; opacity: 0.7;">Email</th>
                        <th style="padding: 14px; text-align: left; font-size: 12px; text-transform: uppercase; opacity: 0.7;">Role</th>
                        <th style="padding: 14px; text-align: left; font-size: 12px; text-transform: uppercase; opacity: 0.7;">Department</th>
                        <th style="padding: 14px; text-align: left; font-size: 12px; text-transform: uppercase; opacity: 0.7;">Expires</th>
                    </tr>
                </thead>
                <tbody>
                    {% for inv in pending_invites %}
                    <tr style="border-top: 1px solid rgba(255,255,255,0.05);">
                        <td style="padding: 14px;"><strong>{{ inv.full_name }}</strong></td>
                        <td style="padding: 14px; opacity: 0.85;">{{ inv.email }}</td>
                        <td style="padding: 14px;">
                            <span style="background: rgba(139,92,246,0.15); color: #a78bfa; padding: 4px 10px; border-radius: 6px; font-size: 12px;">
                                {{ inv.role.replace('_', ' ').title() }}
                            </span>
                        </td>
                        <td style="padding: 14px; opacity: 0.85;">{{ inv.department or '—' }}</td>
                        <td style="padding: 14px; opacity: 0.7; font-size: 13px;">
                            {{ inv.expires_at.strftime('%Y-%m-%d %H:%M') if inv.expires_at else '—' }}
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        {% else %}
        <div style="text-align: center; padding: 60px 20px; opacity: 0.6;">
            <div style="font-size: 48px; margin-bottom: 12px;">📨</div>
            <p>No pending invitations.</p>
        </div>
        {% endif %}
    </div>

    <!-- Invite Modal -->
    <div id="inviteModal" style="display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.7); z-index: 1000; justify-content: center; align-items: center; padding: 20px;">
        <div style="background: #1f2937; padding: 28px; border-radius: 12px; max-width: 500px; width: 100%; border: 1px solid rgba(255,255,255,0.1);">
            <h2 style="margin: 0 0 20px 0; color: white;">Invite New User</h2>
            <form method="POST" action="{{ url_for('admin_add_user') }}">
                <div style="margin-bottom: 16px;">
                    <label style="display: block; margin-bottom: 6px; font-weight: 500; color: white;">Full Name</label>
                    <input type="text" name="full_name" required
                           style="width: 100%; padding: 10px; background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; color: white; box-sizing: border-box;">
                </div>
                <div style="margin-bottom: 16px;">
                    <label style="display: block; margin-bottom: 6px; font-weight: 500; color: white;">Email</label>
                    <input type="email" name="email" required
                           style="width: 100%; padding: 10px; background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; color: white; box-sizing: border-box;">
                </div>
                <div style="margin-bottom: 16px;">
                    <label style="display: block; margin-bottom: 6px; font-weight: 500; color: white;">Role</label>
                    <select name="role" required
                            style="width: 100%; padding: 10px; background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; color: white; box-sizing: border-box;">
                        <option value="hr_head">HR Head</option>
                        <option value="dept_head">Department Head</option>
                    </select>
                </div>
                <div style="margin-bottom: 20px;">
                    <label style="display: block; margin-bottom: 6px; font-weight: 500; color: white;">Department</label>
                    <select name="department"
                            style="width: 100%; padding: 10px; background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; color: white; box-sizing: border-box;">
                        <option value="">— Select Department —</option>
                        {% for d in departments %}
                        <option value="{{ d.name }}">{{ d.name }} ({{ d.code }})</option>
                        {% endfor %}
                    </select>
                </div>
                <div style="display: flex; gap: 12px; justify-content: flex-end;">
                    <button type="button" onclick="document.getElementById('inviteModal').style.display='none'"
                            style="padding: 10px 20px; background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); color: white; border-radius: 8px; cursor: pointer;">
                        Cancel
                    </button>
                    <button type="submit"
                            style="padding: 10px 20px; background: #4f46e5; color: white; border: none; border-radius: 8px; cursor: pointer; font-weight: 600;">
                        Send Invitation
                    </button>
                </div>
            </form>
        </div>
    </div>

</div>

<script>
function showTab(name) {
    document.getElementById('tab-active').style.display = (name === 'active') ? 'block' : 'none';
    document.getElementById('tab-invites').style.display = (name === 'invites') ? 'block' : 'none';
    document.getElementById('tab-active-btn').style.borderBottom = (name === 'active') ? '2px solid #4f46e5' : '2px solid transparent';
    document.getElementById('tab-active-btn').style.opacity = (name === 'active') ? '1' : '0.6';
    document.getElementById('tab-invites-btn').style.borderBottom = (name === 'invites') ? '2px solid #4f46e5' : '2px solid transparent';
    document.getElementById('tab-invites-btn').style.opacity = (name === 'invites') ? '1' : '0.6';
}
</script>
{% endblock %}
TEMPLATE_EOF

echo "  ✅ templates/manage_users_manager.html created"

# ════════════════════════════════════════════════════════════════════
# STEP 6: ADD SIDEBAR LINK
# ════════════════════════════════════════════════════════════════════
echo ""
echo "🧭 [Step 6/8] Adding sidebar link for institution_manager..."

python3 << 'PYEOF'
import re

with open('templates/base.html', 'r', encoding='utf-8') as f:
    content = f.read()

SIDEBAR_MARKER = '<!-- MANAGE_USERS_MANAGER_LINK -->'

if SIDEBAR_MARKER in content:
    print("  ⚠️  Sidebar link already present, skipping")
else:
    # Search for any session.role check involving institution_manager
    matches = list(re.finditer(
        r"\{%\s*if\s+(?:session\.role|session\['role'\]|session\.get\(['\"]role['\"]\))\s*==\s*['\"]institution_manager['\"][^%]*%\}",
        content
    ))
    
    if matches:
        m = matches[0]
        end_of_if = m.end()
        
        sidebar_link = f'''
        {SIDEBAR_MARKER}
        <a href="{{{{ url_for('manager_manage_users') }}}}" class="sidebar-link" style="display: flex; align-items: center; padding: 10px 16px; color: inherit; text-decoration: none; border-radius: 8px; margin: 4px 0;">
            <span style="margin-right: 10px;">👥</span> Manage Users
        </a>'''
        
        content = content[:end_of_if] + sidebar_link + content[end_of_if:]
        
        with open('templates/base.html', 'w', encoding='utf-8') as f:
            f.write(content)
        print("  ✅ Sidebar link added after institution_manager check")
    else:
        print("  ⚠️  Could not find institution_manager sidebar block automatically")
        print("  📝 Add manually to base.html (anywhere in sidebar):")
        print("     ─────────────────────────────────────────────────")
        print("     {% if session.role == 'institution_manager' %}")
        print("     <a href=\"{{ url_for('manager_manage_users') }}\" class=\"sidebar-link\">")
        print("       👥 Manage Users")
        print("     </a>")
        print("     {% endif %}")
        print("     ─────────────────────────────────────────────────")
        print("  ⚠️  You can still test the route directly: /manager/users")
PYEOF

# ════════════════════════════════════════════════════════════════════
# STEP 7: FINAL VALIDATION
# ════════════════════════════════════════════════════════════════════
echo ""
echo "✔️  [Step 7/8] Final validation..."

python3 -c "
import ast
with open('app.py', 'r', encoding='utf-8') as f:
    ast.parse(f.read())
print('  ✅ Python syntax VALID')
"

echo ""
echo "▶ Helpers in app.py:"
grep -n "^def role_required\|^def login_required" app.py

echo ""
echo "▶ Route registered:"
grep -n "@app.route('/manager/users')" app.py

# ════════════════════════════════════════════════════════════════════
# STEP 8: SUMMARY
# ════════════════════════════════════════════════════════════════════
echo ""
echo "═══════════════════════════════════════════════════════════════"
echo "  ✅ PHASE A + B COMPLETE!"
echo "═══════════════════════════════════════════════════════════════"
echo ""
echo "📋 What was done:"
echo "  ✓ Backups: $APP_BAK"
echo "             $BASE_BAK"
echo "  ✓ @role_required decorator → after login_required"
echo "  ✓ /admin/users/add → supports dept_head (if pattern matched)"
echo "  ✓ /manager/users route added"
echo "  ✓ templates/manage_users_manager.html created"
echo "  ✓ Sidebar link added (if pattern matched)"
echo ""
echo "🧪 Test:"
echo "  1. Flask should auto-reload"
echo "  2. Login: m03allawati@gmail.com / Demo@2026"
echo "  3. Visit: http://localhost:5002/manager/users"
echo ""
echo "↩️  Rollback:"
echo "  cp $APP_BAK app.py"
echo "  cp $BASE_BAK templates/base.html"
echo "  rm templates/manage_users_manager.html"
echo ""
