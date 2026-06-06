#!/bin/bash
set -e
cd "/Users/mohsinallawati/Documents/CHURN copy 3/web"
TS=$(date +%Y%m%d_%H%M%S)

echo "🔧 SIDEBAR FIX"
cp templates/base.html templates/base.html.bak_sidebarfix_${TS}
cp app.py app.py.bak_sidebarfix_${TS}

# 1. توسيع Manage Users لـ dept_head
python3 << 'PYEOF'
with open('templates/base.html', 'r') as f: c = f.read()
OLD = "{% if session.get('role') in ['super_admin', 'institution_manager', 'hr_head'] %}\n<a href=\"{{ url_for('admin_users') }}\" class=\"nav-a {% block nav_users %}{% endblock %}\">\n  👤 Manage Users\n</a>"
NEW = "{% if session.get('role') in ['super_admin', 'institution_manager', 'hr_head', 'dept_head'] %}\n<a href=\"{{ url_for('admin_users') }}\" class=\"nav-a {% block nav_users %}{% endblock %}\">\n  👤 Manage Users\n</a>"
if OLD in c:
    c = c.replace(OLD, NEW)
    with open('templates/base.html', 'w') as f: f.write(c)
    print("  ✅ Manage Users → added dept_head")
else:
    print("  ⚠️ Manage Users pattern not found")
PYEOF

# 2. توسيع Pending Approvals لـ institution_manager
python3 << 'PYEOF'
with open('templates/base.html', 'r') as f: c = f.read()
OLD = "{% if session.get('role') in ['hr_head', 'dept_head'] %}\n<a href=\"{{ url_for('pending_approvals') }}\""
NEW = "{% if session.get('role') in ['hr_head', 'dept_head', 'institution_manager'] %}\n<a href=\"{{ url_for('pending_approvals') }}\""
if OLD in c:
    c = c.replace(OLD, NEW)
    with open('templates/base.html', 'w') as f: f.write(c)
    print("  ✅ Pending Approvals → added institution_manager")
else:
    print("  ⚠️ Pending Approvals pattern not found")
PYEOF

# 3. حذف الـ /manager/users route المكرر (آخر الملف)
python3 << 'PYEOF'
with open('app.py', 'r') as f: c = f.read()
import re
# Remove from "# MANAGER: Manage Users" comment to end of manager_manage_users function
pattern = r'\n\n# ═+\n#  MANAGER: Manage Users.*?(?=\n@app\.route|\Z)'
new_c, n = re.subn(pattern, '', c, flags=re.DOTALL)
if n > 0:
    with open('app.py', 'w') as f: f.write(new_c)
    print(f"  ✅ Removed duplicate /manager/users route ({n} block)")
else:
    print("  ⚠️ /manager/users route not found (already clean?)")
PYEOF

# 4. حذف template المكرر
if [ -f templates/manage_users_manager.html ]; then
    rm templates/manage_users_manager.html
    echo "  ✅ Deleted templates/manage_users_manager.html"
fi

# 5. التحقق
python3 -c "import ast; ast.parse(open('app.py').read()); print('  ✅ Syntax OK')"

echo ""
echo "✅ DONE. Backups: *_${TS}"
echo "Test: Login as HR Head → see 'Manage Users' + 'Pending Approvals'"
echo "      Login as Dept Head → see 'Manage Users' + 'Pending Approvals'"
echo "      Login as Manager → see both"
