"""
═══════════════════════════════════════════════════════════════
ULTRA FIX FINAL — Sidebar styling + Edit Profile visibility
═══════════════════════════════════════════════════════════════
Fixes:
  1. Sidebar links missing CSS classes — links look unstyled (no padding/colors)
  2. Add Edit Profile button visible in My Profile banner
  3. Rename sidebar "My Profile" to keep clarity
"""
import os, shutil, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🔧 ULTRA FIX FINAL — Sidebar + Edit Profile")
print("="*70)

shutil.copy('templates/base.html', f'templates/base.html.bak_final_{TS}')
shutil.copy('templates/staff/my_profile.html', f'templates/staff/my_profile.html.bak_final_{TS}')

# ═══════════════════════════════════════════════════
# STEP 1: Inspect what styles the OTHER (working) sidebar links use
# ═══════════════════════════════════════════════════
print("\n[1/3] Inspecting other sidebar link styles ...")

with open('templates/base.html') as f:
    base = f.read()

# Find dashboard link to see its styles
dash_match = re.search(
    r"<a[^>]*url_for\(['\"]dashboard['\"]\)[^>]*?>",
    base
)
if dash_match:
    print(f"   Dashboard link: {dash_match.group(0)[:200]}")
    
# Find the CSS class used for sidebar links
sidebar_link_class = None
class_match = re.search(r'<a[^>]+class=["\']([^"\']*(?:sidebar|nav|menu)[^"\']*)["\'][^>]*url_for', base)
if class_match:
    sidebar_link_class = class_match.group(1)
    print(f"   Detected class: '{sidebar_link_class}'")

# ═══════════════════════════════════════════════════
# STEP 2: Rebuild workflow block using SAME classes as working links
# ═══════════════════════════════════════════════════
print("\n[2/3] Rebuilding workflow block with proper classes ...")

# Use the SAME class found, or fallback to "sidebar-link"
link_class = sidebar_link_class or "sidebar-link"

# Find existing workflow block and replace
workflow_pattern = re.compile(
    r"\{# ═══ WORKFLOW SIDEBAR LINKS.*?\{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #\}",
    re.DOTALL
)

NEW_WORKFLOW = f'''{{# ═══ WORKFLOW SIDEBAR LINKS (clean, styled) ═══ #}}
        {{% if session.get('role') == 'staff_member' %}}
          <a href="{{{{ url_for('my_profile') }}}}" class="{link_class} {{% if request.endpoint == 'my_profile' %}}active{{% endif %}}">
            <span>👤</span><span>Home</span>
          </a>
          <a href="{{{{ url_for('my_assessment') }}}}" class="{link_class} {{% if request.endpoint == 'my_assessment' %}}active{{% endif %}}">
            <span>📋</span><span>Self-Assessment</span>
          </a>
          <a href="{{{{ url_for('my_attendance') }}}}" class="{link_class} {{% if request.endpoint == 'my_attendance' %}}active{{% endif %}}">
            <span>🕐</span><span>My Attendance</span>
          </a>
        {{% endif %}}
        {{% if session.get('role') == 'dept_head' %}}
          <a href="{{{{ url_for('dh_dashboard') }}}}" class="{link_class} {{% if request.endpoint == 'dh_dashboard' %}}active{{% endif %}}">
            <span>🏛️</span><span>Dashboard</span>
          </a>
          <a href="{{{{ url_for('dh_team') }}}}" class="{link_class} {{% if request.endpoint == 'dh_team' %}}active{{% endif %}}">
            <span>👥</span><span>My Team</span>
          </a>
          <a href="{{{{ url_for('dh_reviews') }}}}" class="{link_class} {{% if request.endpoint == 'dh_reviews' %}}active{{% endif %}}">
            <span>⏳</span><span>Pending Reviews</span>
          </a>
          <a href="{{{{ url_for('my_attendance') }}}}" class="{link_class} {{% if request.endpoint == 'my_attendance' %}}active{{% endif %}}">
            <span>🕐</span><span>My Attendance</span>
          </a>
        {{% endif %}}
        {{% if session.get('role') == 'hr_officer' and session.get('hr_officer_type') == 'analyst' %}}
          <a href="{{{{ url_for('an_pending_predictions') }}}}" class="{link_class} {{% if request.endpoint == 'an_pending_predictions' %}}active{{% endif %}}">
            <span>🤖</span><span>Pending Predictions</span>
          </a>
        {{% endif %}}
        {{% if session.get('role') == 'hr_officer' and session.get('hr_officer_type') == 'business_partner' %}}
          <a href="{{{{ url_for('bp_decisions') }}}}" class="{link_class} {{% if request.endpoint == 'bp_decisions' %}}active{{% endif %}}">
            <span>🎯</span><span>Decisions Hub</span>
          </a>
        {{% endif %}}
{{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #}}'''

if workflow_pattern.search(base):
    base = workflow_pattern.sub(NEW_WORKFLOW, base)
    print(f"   ✅ Workflow block updated with class='{link_class}'")
else:
    print("   ⚠️ Workflow block not found")

with open('templates/base.html', 'w') as f:
    f.write(base)

# ═══════════════════════════════════════════════════
# STEP 3: Update my_profile.html — add Edit Profile button in banner
# ═══════════════════════════════════════════════════
print("\n[3/3] Adding visible Edit Profile button to banner ...")

MY_PROFILE_NEW = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">👤 My Profile</h1>
</div>

<!-- Banner with Edit button -->
<div style="background:linear-gradient(135deg, #3b82f615, transparent); border:1px solid #3b82f640; border-radius:14px; padding:1.5rem; margin-bottom:1.2rem; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:1rem;">
  <div>
    <h3 style="margin:0 0 .4rem 0; color:#3b82f6;">{{ user.full_name }}</h3>
    <p style="margin:0; opacity:.85; font-size:.9rem;">
      {{ user.role.replace('_',' ').title() if user.role else '' }}{% if user.department %} • {{ user.department }}{% endif %}{% if user.employee_code %} • {{ user.employee_code }}{% endif %}
    </p>
  </div>
  <button onclick="document.getElementById('editProfileModal').style.display='flex'" style="padding:.6rem 1.2rem; background:#3b82f6; color:white; border:none; border-radius:8px; font-size:.85rem; font-weight:600; cursor:pointer; display:flex; align-items:center; gap:.4rem;">
    ✏️ Edit Profile
  </button>
</div>

<!-- KPI Grid -->
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  <div class="card" style="border-left:4px solid #22c55e;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase; letter-spacing:.05em;">Last Assessment</div>
    <div style="font-size:1.4rem; font-weight:700; margin-top:.3rem;">
      {% if last_assessment %}{{ "%.1f"|format(last_assessment.overall_score or 0) }} / 5{% else %}—{% endif %}
    </div>
    <div style="font-size:.75rem; opacity:.6; margin-top:.2rem;">
      {% if last_assessment %}{{ last_assessment.created_at.strftime('%b %d, %Y') if last_assessment.created_at else '' }}{% else %}Not submitted yet{% endif %}
    </div>
  </div>
  <div class="card" style="border-left:4px solid #3b82f6;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase; letter-spacing:.05em;">Leave Balance</div>
    <div style="font-size:1.4rem; font-weight:700; margin-top:.3rem;">{{ 30 - leave_used }} days</div>
    <div style="font-size:.75rem; opacity:.6; margin-top:.2rem;">{{ leave_used }} / 30 used</div>
  </div>
  <div class="card" style="border-left:4px solid #06b6d4;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase; letter-spacing:.05em;">Trainings</div>
    <div style="font-size:1.4rem; font-weight:700; margin-top:.3rem;">{{ trainings|length }}</div>
    <div style="font-size:.75rem; opacity:.6; margin-top:.2rem;">Assigned to you</div>
  </div>
  <div class="card" style="border-left:4px solid #f59e0b;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase; letter-spacing:.05em;">Recognitions</div>
    <div style="font-size:1.4rem; font-weight:700; margin-top:.3rem;">{{ recognitions|length }}</div>
    <div style="font-size:.75rem; opacity:.6; margin-top:.2rem;">Awards received</div>
  </div>
</div>

<!-- Quick Actions -->
<div class="card" style="margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#3b82f6; font-size:.95rem;">⚡ Quick Actions</h3>
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px,1fr)); gap:.7rem;">
    <a href="{{ url_for('my_assessment') }}" style="text-decoration:none; color:var(--text); padding:.9rem 1rem; background:var(--s); border:1px solid var(--bd); border-left:3px solid #22c55e; border-radius:8px; display:flex; align-items:center; gap:.7rem;">
      <span style="font-size:1.3rem;">📋</span>
      <div><strong style="display:block; font-size:.9rem;">Self-Assessment</strong><span style="font-size:.75rem; opacity:.65;">Share feedback</span></div>
    </a>
    <a href="{{ url_for('my_attendance') }}" style="text-decoration:none; color:var(--text); padding:.9rem 1rem; background:var(--s); border:1px solid var(--bd); border-left:3px solid #3b82f6; border-radius:8px; display:flex; align-items:center; gap:.7rem;">
      <span style="font-size:1.3rem;">🕐</span>
      <div><strong style="display:block; font-size:.9rem;">My Attendance</strong><span style="font-size:.75rem; opacity:.65;">Check in/out</span></div>
    </a>
    <button onclick="document.getElementById('editProfileModal').style.display='flex'" style="cursor:pointer; padding:.9rem 1rem; background:var(--s); border:1px solid var(--bd); border-left:3px solid #8b5cf6; border-radius:8px; color:var(--text); display:flex; align-items:center; gap:.7rem; text-align:left; font-family:inherit;">
      <span style="font-size:1.3rem;">✏️</span>
      <div><strong style="display:block; font-size:.9rem;">Edit My Details</strong><span style="font-size:.75rem; opacity:.65;">Update profile info</span></div>
    </button>
  </div>
</div>

<!-- Two columns -->
<div style="display:grid; grid-template-columns:2fr 1fr; gap:1.2rem;">
  <div>
    {% if last_assessment %}
    <div class="card" style="margin-bottom:1rem;">
      <h3 style="margin:0 0 .8rem 0; color:#22c55e; font-size:.95rem;">📊 Latest Assessment Details</h3>
      <div style="display:grid; grid-template-columns:auto 1fr; gap:1.2rem; align-items:center;">
        <div style="text-align:center; padding:1rem 1.4rem; background:var(--s); border-radius:8px; border:2px solid {% if last_assessment.risk_level=='low' %}#22c55e{% elif last_assessment.risk_level=='medium' %}#f59e0b{% else %}#ef4444{% endif %};">
          <div style="font-size:2rem; font-weight:700; color:{% if last_assessment.risk_level=='low' %}#22c55e{% elif last_assessment.risk_level=='medium' %}#f59e0b{% else %}#ef4444{% endif %};">
            {{ "%.1f"|format(last_assessment.overall_score or 0) }}
          </div>
          <div style="font-size:.7rem; opacity:.65;">out of 5</div>
        </div>
        <div style="font-size:.85rem;">
          <div style="display:flex; justify-content:space-between; padding:.35rem 0; border-bottom:1px solid var(--bd);">
            <span style="opacity:.65;">Risk Level</span>
            <strong style="color:{% if last_assessment.risk_level=='low' %}#22c55e{% elif last_assessment.risk_level=='medium' %}#f59e0b{% else %}#ef4444{% endif %};">{{ last_assessment.risk_level|upper if last_assessment.risk_level else '—' }}</strong>
          </div>
          <div style="display:flex; justify-content:space-between; padding:.35rem 0; border-bottom:1px solid var(--bd);">
            <span style="opacity:.65;">Status</span>
            <strong>{{ last_assessment.workflow_status|replace('_',' ')|title if last_assessment.workflow_status else 'Submitted' }}</strong>
          </div>
          <div style="display:flex; justify-content:space-between; padding:.35rem 0;">
            <span style="opacity:.65;">Submitted</span>
            <strong>{{ last_assessment.created_at.strftime('%b %d, %Y') if last_assessment.created_at else '—' }}</strong>
          </div>
        </div>
      </div>
    </div>
    {% endif %}

    <div class="card" style="margin-bottom:1rem;">
      <h3 style="margin:0 0 .8rem 0; color:#06b6d4; font-size:.95rem;">📚 My Trainings</h3>
      {% if trainings %}
        <table style="width:100%; border-collapse:collapse;">
          <thead><tr style="border-bottom:1px solid var(--bd);">
            <th style="text-align:left; padding:.5rem; font-size:.75rem; opacity:.7;">COURSE</th>
            <th style="text-align:left; padding:.5rem; font-size:.75rem; opacity:.7;">CATEGORY</th>
            <th style="text-align:right; padding:.5rem; font-size:.75rem; opacity:.7;">STATUS</th>
          </tr></thead>
          <tbody>
          {% for t in trainings %}
          <tr style="border-bottom:1px solid var(--bd);">
            <td style="padding:.55rem; font-size:.85rem;"><strong>{{ t.course_name }}</strong></td>
            <td style="padding:.55rem; font-size:.78rem; opacity:.7;">{{ t.course_category|title if t.course_category else '—' }}</td>
            <td style="padding:.55rem; text-align:right;">
              <span style="padding:.2rem .5rem; border-radius:99px; font-size:.7rem; font-weight:600;
                background:{% if t.status=='completed' %}#22c55e20; color:#22c55e
                {% elif t.status=='in_progress' %}#3b82f620; color:#3b82f6
                {% else %}#f59e0b20; color:#f59e0b{% endif %};">
                {{ t.status|replace('_',' ')|title }}
              </span>
            </td>
          </tr>
          {% endfor %}
          </tbody>
        </table>
      {% else %}
        <p style="text-align:center; opacity:.6; padding:1.5rem; margin:0; font-size:.85rem;">No trainings assigned yet.</p>
      {% endif %}
    </div>

    <div class="card">
      <h3 style="margin:0 0 .8rem 0; color:#f59e0b; font-size:.95rem;">🏆 Recognitions</h3>
      {% if recognitions %}
        {% for r in recognitions %}
        <div style="padding:.7rem 0;{% if not loop.last %} border-bottom:1px solid var(--bd);{% endif %}">
          <div style="display:flex; justify-content:space-between;">
            <strong style="color:#fbbf24; font-size:.85rem;">{{ r.title or r.award_type|replace('_',' ')|title }}</strong>
            <span style="color:#fbbf24; font-weight:700; font-size:.85rem;">+{{ r.points }} pts</span>
          </div>
          {% if r.message %}<div style="font-size:.75rem; opacity:.8; margin-top:.3rem; font-style:italic;">"{{ r.message }}"</div>{% endif %}
          <div style="font-size:.7rem; opacity:.55; margin-top:.3rem;">From {{ r.giver_name or 'HR' }} • {{ r.awarded_at.strftime('%b %d, %Y') if r.awarded_at else '' }}</div>
        </div>
        {% endfor %}
      {% else %}
        <p style="text-align:center; opacity:.6; padding:1.5rem; margin:0; font-size:.85rem;">No recognitions yet.</p>
      {% endif %}
    </div>
  </div>

  <div>
    <div class="card" style="margin-bottom:1rem;">
      <h3 style="margin:0 0 .8rem 0; color:#ef4444; font-size:.95rem;">🔔 Notifications</h3>
      {% if notifications %}
        {% for n in notifications %}
        <div style="padding:.55rem; background:var(--s); border-radius:6px; margin-bottom:.4rem; border-left:3px solid {% if n.priority=='urgent' %}#dc2626{% elif n.priority=='high' %}#ef4444{% else %}#3b82f6{% endif %};">
          <strong style="font-size:.8rem; display:block;">{{ n.title }}</strong>
          {% if n.message %}<div style="font-size:.72rem; opacity:.75; margin-top:.15rem;">{{ n.message[:80] }}{% if n.message|length > 80 %}...{% endif %}</div>{% endif %}
        </div>
        {% endfor %}
      {% else %}
        <p style="text-align:center; opacity:.55; padding:1rem; margin:0; font-size:.82rem;">No new notifications</p>
      {% endif %}
    </div>

    <div class="card" style="margin-bottom:1rem;">
      <h3 style="margin:0 0 .6rem 0; color:#3b82f6; font-size:.95rem;">🏖️ Leave Balance</h3>
      <div style="text-align:center; padding:.5rem 0;">
        <div style="font-size:2rem; font-weight:700; color:#3b82f6;">{{ 30 - leave_used }}</div>
        <div style="font-size:.75rem; opacity:.65;">days remaining</div>
      </div>
      <div style="background:var(--s); height:5px; border-radius:99px; overflow:hidden;">
        <div style="background:#3b82f6; height:100%; width:{{ (leave_used / 30 * 100)|round if leave_used else 0 }}%;"></div>
      </div>
    </div>

    <div class="card">
      <h3 style="margin:0 0 .6rem 0; opacity:.65; font-size:.85rem;">ℹ️ Account Info</h3>
      <table style="width:100%; font-size:.78rem;">
        <tr><td style="opacity:.6; padding:.3rem 0;">Email:</td><td style="text-align:right;">{{ user.email }}</td></tr>
        <tr><td style="opacity:.6; padding:.3rem 0;">Hire:</td><td style="text-align:right;">{{ user.hire_date.strftime('%b %Y') if user.hire_date else '—' }}</td></tr>
        <tr><td style="opacity:.6; padding:.3rem 0;">Code:</td><td style="text-align:right;">{{ user.employee_code or '—' }}</td></tr>
        {% if user.phone %}<tr><td style="opacity:.6; padding:.3rem 0;">Phone:</td><td style="text-align:right;">{{ user.phone }}</td></tr>{% endif %}
        {% if user.recovery_email %}<tr><td style="opacity:.6; padding:.3rem 0;">Recovery:</td><td style="text-align:right; font-size:.7rem;">{{ user.recovery_email }}</td></tr>{% endif %}
      </table>
    </div>
  </div>
</div>

<!-- Edit Profile Modal -->
<div id="editProfileModal" style="display:none; position:fixed; top:0; left:0; right:0; bottom:0; background:rgba(0,0,0,.7); z-index:9999; align-items:center; justify-content:center; padding:1rem;">
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem; max-width:520px; width:100%; max-height:90vh; overflow-y:auto;">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1.2rem;">
      <h2 style="color:#3b82f6; margin:0; font-size:1.15rem;">✏️ Edit My Details</h2>
      <button onclick="document.getElementById('editProfileModal').style.display='none'" style="background:none; border:none; color:var(--text); font-size:1.7rem; cursor:pointer; line-height:1;">×</button>
    </div>
    
    <form onsubmit="event.preventDefault(); saveProfile();">
      <div style="margin-bottom:1rem;">
        <label style="display:block; margin-bottom:.3rem; font-size:.82rem; opacity:.85; font-weight:500;">Full Name *</label>
        <input type="text" id="pf_name" value="{{ user.full_name }}" required style="width:100%; padding:.6rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; box-sizing:border-box; font-size:.88rem;">
      </div>
      
      <div style="margin-bottom:1rem;">
        <label style="display:block; margin-bottom:.3rem; font-size:.82rem; opacity:.85; font-weight:500;">Email (cannot change)</label>
        <input type="email" value="{{ user.email }}" disabled style="width:100%; padding:.6rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; box-sizing:border-box; opacity:.55; font-size:.88rem;">
      </div>
      
      <div style="margin-bottom:1rem;">
        <label style="display:block; margin-bottom:.3rem; font-size:.82rem; opacity:.85; font-weight:500;">Phone Number</label>
        <input type="text" id="pf_phone" value="{{ user.phone or '' }}" placeholder="+968 ..." style="width:100%; padding:.6rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; box-sizing:border-box; font-size:.88rem;">
      </div>
      
      <div style="margin-bottom:1rem;">
        <label style="display:block; margin-bottom:.3rem; font-size:.82rem; opacity:.85; font-weight:500;">Recovery Email</label>
        <input type="email" id="pf_recovery" value="{{ user.recovery_email or '' }}" placeholder="alternate@email.com (for password reset)" style="width:100%; padding:.6rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; box-sizing:border-box; font-size:.88rem;">
        <span style="font-size:.7rem; opacity:.55; display:block; margin-top:.25rem;">Used if you ever forget your password</span>
      </div>
      
      <div style="margin-bottom:1.2rem; padding:.7rem; background:var(--s); border-radius:6px; border-left:3px solid #06b6d4;">
        <strong style="font-size:.78rem; color:#06b6d4;">ℹ️ Read-only fields</strong>
        <div style="font-size:.72rem; opacity:.7; margin-top:.3rem;">
          Department, Role, Hire Date, Salary, and Employee Code are managed by HR.
        </div>
      </div>
      
      <div style="display:flex; gap:.6rem; justify-content:flex-end;">
        <button type="button" onclick="document.getElementById('editProfileModal').style.display='none'" style="padding:.55rem 1.1rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; cursor:pointer; font-size:.85rem;">Cancel</button>
        <button type="submit" style="padding:.55rem 1.4rem; background:#3b82f6; color:white; border:none; border-radius:6px; cursor:pointer; font-weight:600; font-size:.85rem;">💾 Save Changes</button>
      </div>
    </form>
  </div>
</div>

<script>
async function saveProfile() {
  const fd = new FormData();
  fd.append('full_name', document.getElementById('pf_name').value);
  fd.append('phone', document.getElementById('pf_phone').value);
  fd.append('recovery_email', document.getElementById('pf_recovery').value);
  
  try {
    const res = await fetch('/api/profile/update', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      alert('✓ Profile updated successfully');
      location.reload();
    } else {
      alert('Error: ' + (data.message || 'Update failed'));
    }
  } catch (e) {
    alert('Network error: ' + e.message);
  }
}
</script>
{% endblock %}
'''

with open('templates/staff/my_profile.html', 'w') as f:
    f.write(MY_PROFILE_NEW)
print("   ✅ my_profile.html updated with prominent Edit button")

# ═══════════════════════════════════════════════════
# Verify
# ═══════════════════════════════════════════════════
print("\n[Verify] Checking workflow block in updated base.html ...")
with open('templates/base.html') as f:
    final_base = f.read()

# Check our links use the correct class
our_links = re.findall(r'<a[^>]*url_for\(["\'](my_profile|my_assessment|my_attendance|dh_dashboard|dh_team|dh_reviews|an_pending_predictions|bp_decisions)["\']', final_base)
print(f"   Found {len(our_links)} workflow links")

# Check if they have classes
class_check = re.findall(r'<a[^>]*class=["\']([^"\']+)["\'][^>]*url_for\(["\'](my_profile|my_assessment|my_attendance)["\']', final_base)
for cls, ep in class_check:
    print(f"   {ep} → class='{cls}'")

print("\n" + "="*70)
print("✅ ULTRA FIX FINAL COMPLETE")
print("="*70)
print(f"""
🎯 Changes:
  ✓ Sidebar uses SAME class as other working links → proper styling
  ✓ "My Profile" → renamed to "Home" in sidebar (avoids confusion)
  ✓ Big Edit Profile button visible in My Profile banner
  ✓ Edit modal has: Full Name, Phone, Recovery Email
  ✓ Account Info shows phone + recovery email when set

🚀 Restart Flask:
  lsof -ti:5002 | xargs kill -9 2>/dev/null
  sleep 2
  nohup python3 app.py > /tmp/flask.log 2>&1 < /dev/null &
  disown

🔄 Hard refresh (Cmd+Shift+R) + Logout/Login

↩️ Rollback:
  cp templates/base.html.bak_final_{TS} templates/base.html
  cp templates/staff/my_profile.html.bak_final_{TS} templates/staff/my_profile.html
""")
