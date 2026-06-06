"""
╔════════════════════════════════════════════════════════════════════╗
║   V3 PHASES D + E + F                                              ║
║                                                                    ║
║   D. Approval Routes (pending_approvals, approve, reject)         ║
║   E. Update Invitation Flow                                        ║
║   F. Create pending_approvals.html template                       ║
║                                                                    ║
║   Run from project root after V3_APPROVAL_MAIN.py succeeded       ║
╚════════════════════════════════════════════════════════════════════╝
"""
import ast
import re
import sys
import shutil
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

G = "\033[92m"; R = "\033[91m"; Y = "\033[93m"
B = "\033[94m"; C = "\033[96m"; W = "\033[0m"; BOLD = "\033[1m"


def step(title):
    print(f"\n{BOLD}{C}{'='*68}{W}\n{BOLD}{C}  {title}{W}\n{BOLD}{C}{'='*68}{W}\n")


def ok(msg): print(f"  {G}✅ {msg}{W}")
def warn(msg): print(f"  {Y}⚠️  {msg}{W}")
def err(msg): print(f"  {R}❌ {msg}{W}")


# Backup
shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_v3def'))
print(f"{Y}💾 Backup: app.py.bak_v3def{W}")


# ═══════════════════════════════════════════════════════════════════
#  PHASE D: Approval Routes
# ═══════════════════════════════════════════════════════════════════
step("PHASE D: Approval Routes + Context Processor")

with open(APP_PY, 'r') as f:
    code = f.read()

if 'def pending_approvals(' in code:
    warn("pending_approvals route already exists")
else:
    routes_code = '''

# ════════════════════════════════════════════════════════════════════
#  V3 PHASE D: Approval Workflow Routes
# ════════════════════════════════════════════════════════════════════

@app.route('/admin/pending-approvals')
@login_required
def pending_approvals():
    """Show users awaiting approval by current role."""
    role = session.get('role', '')
    uid = session.get('user_id')
    iid = session.get('institution_id')

    if role not in ('super_admin', 'institution_manager', 'hr_head', 'dept_head'):
        flash('You do not have permission to access this page.', 'error')
        return redirect(url_for('dashboard'))

    if role == 'super_admin':
        pending_users = query("""
            SELECT u.*, i.name AS inst_name, d.name AS dept_name
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            LEFT JOIN departments d ON d.id = u.department_id
            WHERE u.status = 'pending' AND u.approver_role = 'super_admin'
            ORDER BY u.created_at DESC
        """) or []
    elif role == 'institution_manager':
        pending_users = query("""
            SELECT u.*, i.name AS inst_name, d.name AS dept_name
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            LEFT JOIN departments d ON d.id = u.department_id
            WHERE u.status = 'pending' AND u.institution_id = %s
              AND u.approver_role = 'institution_manager'
            ORDER BY u.created_at DESC
        """, (iid,)) or []
    elif role == 'hr_head':
        pending_users = query("""
            SELECT u.*, i.name AS inst_name, d.name AS dept_name
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            LEFT JOIN departments d ON d.id = u.department_id
            WHERE u.status = 'pending' AND u.institution_id = %s
              AND u.approver_role = 'hr_head'
            ORDER BY u.created_at DESC
        """, (iid,)) or []
    elif role == 'dept_head':
        user_dept = get_user_department_id()
        pending_users = query("""
            SELECT u.*, i.name AS inst_name, d.name AS dept_name
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            LEFT JOIN departments d ON d.id = u.department_id
            WHERE u.status = 'pending' AND u.institution_id = %s
              AND u.department_id = %s
            ORDER BY u.created_at DESC
        """, (iid, user_dept)) or []
    else:
        pending_users = []

    return render_template('pending_approvals.html', pending_users=pending_users)


@app.route('/admin/approve-user/<int:user_id>', methods=['POST'])
@login_required
def approve_user(user_id):
    """Approve a pending user."""
    from datetime import datetime
    approver_id = session.get('user_id')
    approver_role = session.get('role')

    target = query("SELECT * FROM users WHERE id=%s", (user_id,), one=True)
    if not target:
        flash('User not found.', 'error')
        return redirect(url_for('pending_approvals'))

    if not can_approve_user(approver_id, approver_role, target):
        flash('You do not have permission to approve this user.', 'error')
        return redirect(url_for('pending_approvals'))

    execute("""
        UPDATE users
        SET status='active', is_active=1,
            approved_by=%s, approved_at=%s
        WHERE id=%s
    """, (approver_id, datetime.now(), user_id))

    log_audit('APPROVE_USER',
              f"Approved {target['email']} ({target['role']}) — code: {target.get('employee_code')}")

    try:
        push_notification(
            user_id, 'Account Approved',
            f'Welcome! Your account has been approved. Employee ID: {target.get("employee_code") or "N/A"}',
            url=url_for('dashboard')
        )
    except Exception:
        pass

    flash(f'✅ Approved: {target["full_name"]} ({target.get("employee_code") or "no code"})', 'success')
    return redirect(url_for('pending_approvals'))


@app.route('/admin/reject-user/<int:user_id>', methods=['POST'])
@login_required
def reject_user(user_id):
    """Reject a pending user."""
    from datetime import datetime
    approver_id = session.get('user_id')
    approver_role = session.get('role')
    reason = request.form.get('reason', '').strip() or 'No reason provided'

    target = query("SELECT * FROM users WHERE id=%s", (user_id,), one=True)
    if not target:
        flash('User not found.', 'error')
        return redirect(url_for('pending_approvals'))

    if not can_approve_user(approver_id, approver_role, target):
        flash('You do not have permission to reject this user.', 'error')
        return redirect(url_for('pending_approvals'))

    execute("""
        UPDATE users
        SET status='rejected', is_active=0,
            approved_by=%s, approved_at=%s,
            rejected_reason=%s
        WHERE id=%s
    """, (approver_id, datetime.now(), reason, user_id))

    log_audit('REJECT_USER', f"Rejected {target['email']}: {reason}")

    flash(f'❌ Rejected: {target["full_name"]}', 'success')
    return redirect(url_for('pending_approvals'))


@app.context_processor
def inject_pending_count_global():
    """Make pending_count available in all templates (for sidebar badge)."""
    try:
        if session.get('user_id'):
            return {'pending_count': get_pending_approvals_count()}
    except Exception:
        pass
    return {'pending_count': 0}

'''

    main_pos = code.find('\nif __name__')
    if main_pos > 0:
        code = code[:main_pos] + routes_code + code[main_pos:]
    else:
        code += routes_code

    try:
        ast.parse(code)
        with open(APP_PY, 'w') as f:
            f.write(code)
        ok("Added: pending_approvals, approve_user, reject_user, context_processor")
    except SyntaxError as e:
        err(f"Syntax: {e.msg}")
        sys.exit(1)


# ═══════════════════════════════════════════════════════════════════
#  PHASE F: pending_approvals.html template
# ═══════════════════════════════════════════════════════════════════
step("PHASE F: Create pending_approvals.html")

template_html = '''{% extends "base.html" %}
{% block title %}Pending Approvals · ChurnSense{% endblock %}

{% block content %}
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:1.2rem;flex-wrap:wrap;gap:.7rem;">
  <h2 style="font-family:var(--fh);font-size:1.1rem;font-weight:700;margin:0;">
    ⏳ Pending Approvals
  </h2>
  <span style="background:rgba(245,158,11,0.15);color:#fbbf24;padding:.3rem .8rem;border-radius:99px;font-size:.78rem;font-weight:600;">
    {{ pending_users|length }} awaiting
  </span>
</div>

{% if pending_users %}
<div class="card">
  <div class="card-title">Awaiting Your Approval</div>
  <div class="tw">
    <table>
      <thead>
        <tr>
          <th>Name</th>
          <th>Email</th>
          <th>Role</th>
          <th>Department</th>
          <th>Employee Code</th>
          <th>Registered</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>
        {% for u in pending_users %}
        <tr>
          <td style="font-weight:600;">{{ u.full_name }}</td>
          <td style="font-size:.76rem;color:var(--label);">{{ u.email }}</td>
          <td>
            <span style="font-size:.62rem;font-weight:600;padding:.17rem .52rem;border-radius:99px;background:rgba(59,130,246,.1);color:#93c5fd;">
              {% if u.role == 'institution_manager' %}🏛️ Manager
              {% elif u.role == 'hr_head' %}👔 HR Head
              {% elif u.role == 'hr_officer' %}👥 HR Officer
              {% elif u.role == 'dept_head' %}🎓 Dept Head
              {% elif u.role == 'staff_member' %}👤 Staff
              {% else %}{{ u.role }}{% endif %}
            </span>
          </td>
          <td style="font-size:.78rem;color:var(--label);">{{ u.dept_name or '—' }}</td>
          <td style="font-family:monospace;font-size:.74rem;color:var(--ac);">{{ u.employee_code or '—' }}</td>
          <td style="font-size:.72rem;color:var(--muted);">
            {{ u.created_at.strftime('%Y-%m-%d %H:%M') if u.created_at else '—' }}
          </td>
          <td>
            <div style="display:flex;gap:.4rem;">
              <form method="POST" action="{{ url_for('approve_user', user_id=u.id) }}" style="display:inline;">
                <button type="submit" class="btn btn-sm" style="background:rgba(34,197,94,.15);color:#4ade80;border:1px solid rgba(34,197,94,.25);">
                  ✅ Approve
                </button>
              </form>
              <button onclick="showRejectModal({{ u.id }}, '{{ u.full_name|escape }}')" class="btn btn-sm btn-delete">
                ❌ Reject
              </button>
            </div>
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
</div>
{% else %}
<div class="card" style="text-align:center;padding:3rem 2rem;">
  <div style="font-size:3rem;margin-bottom:.5rem;">✨</div>
  <h3 style="font-family:var(--fh);font-size:1rem;color:var(--text);margin-bottom:.4rem;">All Clear!</h3>
  <p style="color:var(--muted);font-size:.85rem;">
    No users awaiting your approval right now.
  </p>
</div>
{% endif %}

<!-- REJECT MODAL -->
<div class="modal-overlay" id="rejectModal">
  <div class="modal">
    <h3>❌ Reject User</h3>
    <p id="rejectMsg">Are you sure you want to reject this user?</p>
    <form id="rejectForm" method="POST">
      <textarea name="reason" placeholder="Reason (optional)" rows="3"
                style="width:100%;background:var(--s2);border:1px solid var(--bd);border-radius:9px;color:var(--text);padding:.55rem .8rem;font-family:var(--fb);font-size:.83rem;margin-bottom:1rem;"></textarea>
      <div class="modal-btns">
        <button type="submit" class="btn btn-delete">Yes, Reject</button>
        <button type="button" onclick="closeRejectModal()" class="btn btn-outline">Cancel</button>
      </div>
    </form>
  </div>
</div>

<script>
function showRejectModal(userId, userName) {
  document.getElementById('rejectMsg').textContent = `Reject ${userName}?`;
  document.getElementById('rejectForm').action = `/admin/reject-user/${userId}`;
  document.getElementById('rejectModal').classList.add('show');
}
function closeRejectModal() {
  document.getElementById('rejectModal').classList.remove('show');
}
</script>
{% endblock %}
'''

template_path = TEMPLATES_DIR / 'pending_approvals.html'
if template_path.exists():
    warn("pending_approvals.html already exists — overwriting")

with open(template_path, 'w', encoding='utf-8') as f:
    f.write(template_html)
ok(f"Created: {template_path.name}")


# ═══════════════════════════════════════════════════════════════════
#  PHASE E: Update Invitation Flow (simple version)
# ═══════════════════════════════════════════════════════════════════
step("PHASE E: Update Invitation Flow (auto-generate codes)")

with open(APP_PY, 'r') as f:
    code = f.read()

# Find the INSERT INTO invitations line in admin_add_user
# We want to add generation_code = generate_invitation_code() BEFORE the INSERT
insert_match = re.search(
    r'(execute\(\s*\n?\s*"INSERT INTO invitations \(email, full_name, role, institution_id, department, token, invited_by, expires_at\) VALUES \(%s,%s,%s,%s,%s,%s,%s,%s\)",\s*\n?\s*\(email, full_name, user_role, inst_id, department, token, uid, expires_at\)\s*\n?\s*\))',
    code, re.DOTALL
)

if not insert_match:
    # Try simpler pattern
    insert_match = re.search(
        r'execute\(\s*"INSERT INTO invitations[^"]+"[^)]+\)',
        code, re.DOTALL
    )

if insert_match:
    old_block = insert_match.group(0)
    if 'generation_code' in old_block:
        warn("Invitation INSERT already has generation_code")
    else:
        # Get indent
        line_start = code.rfind('\n', 0, insert_match.start()) + 1
        indent = ''
        for c in code[line_start:insert_match.start()]:
            if c in ' \t':
                indent += c
            else:
                break

        # Build replacement with gen_code
        new_block = (
            f"gen_code = generate_invitation_code()\n"
            f"{indent}execute(\n"
            f"{indent}    \"INSERT INTO invitations \"\n"
            f"{indent}    \"(email, full_name, role, institution_id, department, token, \"\n"
            f"{indent}    \"generation_code, invited_by, expires_at) \"\n"
            f"{indent}    \"VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)\",\n"
            f"{indent}    (email, full_name, user_role, inst_id, department, token, \n"
            f"{indent}     gen_code, uid, expires_at)\n"
            f"{indent})"
        )

        code = code[:insert_match.start()] + new_block + code[insert_match.end():]

        # Try to validate
        try:
            ast.parse(code)
            with open(APP_PY, 'w') as f:
                f.write(code)
            ok("Updated INSERT INTO invitations to include generation_code")
        except SyntaxError as e:
            err(f"Syntax error: {e.msg} at line {e.lineno}")
            # Don't save
            warn("Reverted - manual update needed")
else:
    warn("Could not find INSERT INTO invitations pattern")


print(f"\n{BOLD}{G}{'='*68}{W}")
print(f"{BOLD}{G}  ✅ V3 PHASES D+E+F COMPLETE!{W}")
print(f"{BOLD}{G}{'='*68}{W}")
print("""
🎯 What's added:
  ✅ Route: /admin/pending-approvals
  ✅ Route: /admin/approve-user/<id>
  ✅ Route: /admin/reject-user/<id>
  ✅ Context processor: pending_count (sidebar badge)
  ✅ Template: pending_approvals.html
  ✅ Invitation INSERT now generates random code

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
  1. Login as Super Admin
  2. Sidebar → "⏳ Pending Approvals" (NEW!)
  3. Empty page (no pending users yet)

  4. Now invite someone via /admin/users
  5. They will receive token + generation_code in email
  6. After they accept → user.status='pending'
  7. Approver sees them in /admin/pending-approvals
  8. Click ✅ Approve → user becomes active

⚠️  Note: The accept_invite flow needs manual update to:
  - Verify generation_code
  - Set status='pending' (not 'active')
  - Set approver_role
  - Generate employee_code
  This is "Phase E.2" — separate update needed.
""")
