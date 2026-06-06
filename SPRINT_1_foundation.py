"""
═══════════════════════════════════════════════════
SPRINT 1: FOUNDATION
═══════════════════════════════════════════════════
Builds the infrastructure for type-specific pages:
1. HR_TYPE_PROFILES constant (mission, tasks, metrics, sidebar items)
2. Helper functions (get_type_profile, get_type_sidebar_items)
3. Dashboard welcome banner (renders per-type message)
4. Quick Actions cards (4-5 buttons specific to each type)
5. Type-aware context processor (templates can access type info)
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*60)
print("SPRINT 1: Foundation for Type-Specific Pages")
print("="*60)

# ═══ Backup ═══
shutil.copy('app.py', f'app.py.bak_sprint1_{TS}')
shutil.copy('templates/base.html', f'templates/base.html.bak_sprint1_{TS}')
print(f"\n✅ Backups: .bak_sprint1_{TS}")

# ═══════════════════════════════════════════════════
# 1. Add HR_TYPE_PROFILES constant to app.py
# ═══════════════════════════════════════════════════
print("\n[1/4] Adding HR_TYPE_PROFILES constant ...")

with open('app.py') as f: code = f.read()

PROFILES_CODE = '''
# ═══════════════════════════════════════════════════
# HR_TYPE_PROFILES: Complete blueprint for each HR Officer type
# Aligned with Workday, SAP, AIHR global standards
# ═══════════════════════════════════════════════════
HR_TYPE_PROFILES = {
    'operations': {
        'mission': 'Manage daily operations and employee records accurately',
        'welcome_msg': "Welcome back! You have records to maintain and data to process.",
        'tagline': 'Records & Operations Hub',
        'theme_color': '#64748b',  # slate
        'quick_actions': [
            {'icon': '📂', 'label': 'Employee Records', 'url_endpoint': 'ops_records', 'desc': 'View and update records'},
            {'icon': '🕐', 'label': 'Attendance', 'url_endpoint': 'ops_attendance', 'desc': "Today's attendance"},
            {'icon': '🏖️', 'label': 'Leave Requests', 'url_endpoint': 'ops_leave', 'desc': 'Pending leave'},
            {'icon': '📜', 'label': 'Documents', 'url_endpoint': 'ops_documents', 'desc': 'Letters & certificates'},
        ],
        'sidebar_items': [
            {'icon': '📂', 'label': 'Employee Records', 'endpoint': 'ops_records'},
            {'icon': '🕐', 'label': 'Attendance', 'endpoint': 'ops_attendance'},
            {'icon': '🏖️', 'label': 'Leave Management', 'endpoint': 'ops_leave'},
            {'icon': '📜', 'label': 'Documents', 'endpoint': 'ops_documents'},
        ],
    },
    'recruiter': {
        'mission': 'Attract and hire top talent for the institution',
        'welcome_msg': "Let's find the next great hire today!",
        'tagline': 'Talent Acquisition Hub',
        'theme_color': '#22c55e',  # green
        'quick_actions': [
            {'icon': '📢', 'label': 'Post Job', 'url_endpoint': 'rec_jobs', 'desc': 'New job posting'},
            {'icon': '👥', 'label': 'Candidates', 'url_endpoint': 'rec_candidates', 'desc': 'Review applications'},
            {'icon': '📅', 'label': 'Interviews', 'url_endpoint': 'rec_interviews', 'desc': "This week's schedule"},
            {'icon': '🎓', 'label': 'Onboarding', 'url_endpoint': 'rec_onboarding', 'desc': 'New hire setup'},
        ],
        'sidebar_items': [
            {'icon': '📢', 'label': 'Job Postings', 'endpoint': 'rec_jobs'},
            {'icon': '👥', 'label': 'Candidates', 'endpoint': 'rec_candidates'},
            {'icon': '📅', 'label': 'Interviews', 'endpoint': 'rec_interviews'},
            {'icon': '🎓', 'label': 'Onboarding', 'endpoint': 'rec_onboarding'},
            {'icon': '🌟', 'label': 'New Hires', 'endpoint': 'rec_new_hires'},
        ],
    },
    'business_partner': {
        'mission': 'Strategic partner connecting HR with business departments',
        'welcome_msg': "Your departments need your strategic insight today.",
        'tagline': 'Strategic HR Partnership',
        'theme_color': '#3b82f6',  # blue
        'quick_actions': [
            {'icon': '🏛️', 'label': 'My Departments', 'url_endpoint': 'hrbp_departments', 'desc': 'Departments you support'},
            {'icon': '🧠', 'label': 'New Prediction', 'url_endpoint': 'predict', 'desc': 'Analyze employee risk'},
            {'icon': '⚠️', 'label': 'At-Risk', 'url_endpoint': 'hrbp_at_risk', 'desc': 'High-risk employees'},
            {'icon': '🎯', 'label': 'Interventions', 'url_endpoint': 'hrbp_interventions', 'desc': 'Active programs'},
        ],
        'sidebar_items': [
            {'icon': '🏛️', 'label': 'My Departments', 'endpoint': 'hrbp_departments'},
            {'icon': '⚠️', 'label': 'At-Risk Employees', 'endpoint': 'hrbp_at_risk'},
            {'icon': '🎯', 'label': 'Active Interventions', 'endpoint': 'hrbp_interventions'},
            {'icon': '💬', 'label': 'Department Insights', 'endpoint': 'hrbp_insights'},
            {'icon': '📈', 'label': 'Strategic Reports', 'endpoint': 'hrbp_reports'},
        ],
    },
    'analyst': {
        'mission': 'Transform HR data into strategic insights',
        'welcome_msg': "Data is ready for your analysis.",
        'tagline': 'People Analytics Hub',
        'theme_color': '#8b5cf6',  # purple
        'quick_actions': [
            {'icon': '🧠', 'label': 'New Prediction', 'url_endpoint': 'predict', 'desc': 'Run ML model'},
            {'icon': '📈', 'label': 'ML Insights', 'url_endpoint': 'an_ml_insights', 'desc': 'Model performance'},
            {'icon': '📊', 'label': 'Reports', 'url_endpoint': 'an_reports', 'desc': 'Build reports'},
            {'icon': '📤', 'label': 'Data Exports', 'url_endpoint': 'an_exports', 'desc': 'Download data'},
        ],
        'sidebar_items': [
            {'icon': '📊', 'label': 'Advanced Analytics', 'endpoint': 'analytics'},
            {'icon': '📈', 'label': 'ML Model Insights', 'endpoint': 'an_ml_insights'},
            {'icon': '📤', 'label': 'Reports Builder', 'endpoint': 'an_reports'},
            {'icon': '📁', 'label': 'Data Exports', 'endpoint': 'an_exports'},
            {'icon': '🔬', 'label': 'Feature Analysis', 'endpoint': 'an_features'},
        ],
    },
    'talent_management': {
        'mission': 'Retain top talent and build career growth paths',
        'welcome_msg': "High performers are counting on you to develop them.",
        'tagline': 'Talent Excellence Hub',
        'theme_color': '#f59e0b',  # amber
        'quick_actions': [
            {'icon': '🌟', 'label': 'Talent Pool', 'url_endpoint': 'tm_pool', 'desc': 'View top talent'},
            {'icon': '✅', 'label': 'Approvals', 'url_endpoint': 'tm_approvals', 'desc': 'Approve interventions'},
            {'icon': '🚀', 'label': 'Career Paths', 'url_endpoint': 'tm_career_paths', 'desc': 'Growth tracks'},
            {'icon': '👑', 'label': 'Succession', 'url_endpoint': 'tm_succession', 'desc': 'Plan replacements'},
        ],
        'sidebar_items': [
            {'icon': '🌟', 'label': 'Talent Pool', 'endpoint': 'tm_pool'},
            {'icon': '✅', 'label': 'Approve Interventions', 'endpoint': 'tm_approvals'},
            {'icon': '🎖️', 'label': 'Recognition', 'endpoint': 'tm_recognition'},
            {'icon': '🚀', 'label': 'Career Paths', 'endpoint': 'tm_career_paths'},
            {'icon': '👑', 'label': 'Succession Planning', 'endpoint': 'tm_succession'},
        ],
    },
    'compensation_benefits': {
        'mission': 'Design fair and competitive compensation packages',
        'welcome_msg': "Pay equity needs your attention today.",
        'tagline': 'Compensation & Benefits Hub',
        'theme_color': '#eab308',  # yellow
        'quick_actions': [
            {'icon': '💵', 'label': 'Salary Overview', 'url_endpoint': 'cb_salary', 'desc': 'Pay distribution'},
            {'icon': '⚖️', 'label': 'Pay Equity', 'url_endpoint': 'cb_equity', 'desc': 'Gap analysis'},
            {'icon': '🎁', 'label': 'Benefits', 'url_endpoint': 'cb_benefits', 'desc': 'Benefits admin'},
            {'icon': '🏆', 'label': 'Bonuses', 'url_endpoint': 'cb_bonuses', 'desc': 'Distribution'},
        ],
        'sidebar_items': [
            {'icon': '💵', 'label': 'Salary Overview', 'endpoint': 'cb_salary'},
            {'icon': '⚖️', 'label': 'Pay Equity Analysis', 'endpoint': 'cb_equity'},
            {'icon': '🎁', 'label': 'Benefits Admin', 'endpoint': 'cb_benefits'},
            {'icon': '🏆', 'label': 'Bonus Distribution', 'endpoint': 'cb_bonuses'},
            {'icon': '📈', 'label': 'Market Benchmarks', 'endpoint': 'cb_benchmarks'},
        ],
    },
    'employee_relations': {
        'mission': 'Resolve conflicts and ensure a healthy workplace',
        'welcome_msg': "Build trust. Resolve issues. Make workplace better.",
        'tagline': 'Employee Relations Hub',
        'theme_color': '#ec4899',  # pink
        'quick_actions': [
            {'icon': '🚨', 'label': 'Active Cases', 'url_endpoint': 'er_cases', 'desc': 'Urgent issues'},
            {'icon': '💬', 'label': 'Grievances', 'url_endpoint': 'er_grievances', 'desc': 'Complaint inbox'},
            {'icon': '🚪', 'label': 'Exit Interviews', 'url_endpoint': 'er_exits', 'desc': 'Departures'},
            {'icon': '⚖️', 'label': 'Investigations', 'url_endpoint': 'er_investigations', 'desc': 'Open cases'},
        ],
        'sidebar_items': [
            {'icon': '🚨', 'label': 'Active Cases', 'endpoint': 'er_cases'},
            {'icon': '💬', 'label': 'Grievance Inbox', 'endpoint': 'er_grievances'},
            {'icon': '⚖️', 'label': 'Investigations', 'endpoint': 'er_investigations'},
            {'icon': '🚪', 'label': 'Exit Interviews', 'endpoint': 'er_exits'},
            {'icon': '📋', 'label': 'Policies', 'endpoint': 'er_policies'},
        ],
    },
    'learning_development': {
        'mission': 'Develop employee skills and build growth paths',
        'welcome_msg': "Empower your people with new skills today.",
        'tagline': 'Learning & Development Hub',
        'theme_color': '#06b6d4',  # cyan
        'quick_actions': [
            {'icon': '📚', 'label': 'Training Catalog', 'url_endpoint': 'ld_catalog', 'desc': 'All programs'},
            {'icon': '🎓', 'label': 'Skill Matrix', 'url_endpoint': 'ld_skills', 'desc': 'Employee skills'},
            {'icon': '🏅', 'label': 'Certifications', 'url_endpoint': 'ld_certifications', 'desc': 'Track certs'},
            {'icon': '🎯', 'label': 'Skill Gaps', 'url_endpoint': 'ld_gaps', 'desc': 'Find gaps'},
        ],
        'sidebar_items': [
            {'icon': '📚', 'label': 'Training Catalog', 'endpoint': 'ld_catalog'},
            {'icon': '🎓', 'label': 'Skill Matrix', 'endpoint': 'ld_skills'},
            {'icon': '📝', 'label': 'Course Assignments', 'endpoint': 'ld_assignments'},
            {'icon': '🏅', 'label': 'Certifications', 'endpoint': 'ld_certifications'},
            {'icon': '🎯', 'label': 'Skill Gap Analysis', 'endpoint': 'ld_gaps'},
        ],
    },
    'generalist': {
        'mission': 'Wear many hats - the all-rounder HR professional',
        'welcome_msg': "Everything in one place. Let's tackle today's priorities.",
        'tagline': 'All-in-One HR Hub',
        'theme_color': '#10b981',  # emerald
        'quick_actions': [
            {'icon': '🧠', 'label': 'New Prediction', 'url_endpoint': 'predict', 'desc': 'Run analysis'},
            {'icon': '👥', 'label': 'Manage Users', 'url_endpoint': 'admin_users', 'desc': 'User management'},
            {'icon': '📊', 'label': 'Analytics', 'url_endpoint': 'analytics', 'desc': 'View insights'},
            {'icon': '📤', 'label': 'Bulk Upload', 'url_endpoint': 'upload_csv', 'desc': 'Import data'},
        ],
        'sidebar_items': [],  # Uses standard sidebar
    },
}

def get_hr_type_profile(officer_type):
    """Return the profile dict for a given HR officer type"""
    return HR_TYPE_PROFILES.get(officer_type, {})

def get_current_hr_type_profile():
    """Get profile for currently logged-in HR Officer (template helper)"""
    if session.get('role') != 'hr_officer':
        return {}
    officer_type = session.get('hr_officer_type')
    return get_hr_type_profile(officer_type)

# End HR_TYPE_PROFILES
'''

# Insert after HR_OFFICER_TYPES block
anchor = '# End HR Officer types'
if anchor in code:
    anchor_pos = code.find(anchor)
    insert_pos = code.find('\n', anchor_pos) + 1
    code = code[:insert_pos] + PROFILES_CODE + code[insert_pos:]
    print("   ✅ HR_TYPE_PROFILES added after HR_OFFICER_TYPES")
else:
    print("   ❌ Anchor '# End HR Officer types' not found")

# ═══════════════════════════════════════════════════
# 2. Add context processor for templates
# ═══════════════════════════════════════════════════
print("\n[2/4] Adding template context processor ...")

CTX_PROCESSOR = '''
@app.context_processor
def inject_hr_type_profile():
    """Make HR type profile available in all templates as `hr_type_profile`"""
    profile = get_current_hr_type_profile() if session.get('role') == 'hr_officer' else {}
    return {'hr_type_profile': profile, 'hr_type_profiles_all': HR_TYPE_PROFILES}
'''

if 'inject_hr_type_profile' not in code:
    # Insert after inject_permissions
    if 'def inject_permissions():' in code:
        anchor = "return {'can_user_do': can_user_do}"
        if anchor in code:
            insert_pos = code.find(anchor) + len(anchor)
            insert_pos = code.find('\n', insert_pos) + 1
            code = code[:insert_pos] + CTX_PROCESSOR + code[insert_pos:]
            print("   ✅ Context processor added")
    else:
        print("   ⚠️ inject_permissions not found")
else:
    print("   ⏭️ Already present")

# Validate
try:
    ast.parse(code)
    with open('app.py', 'w') as f: f.write(code)
    print("   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"   ❌ SYNTAX ERROR: {e}")
    shutil.copy(f'app.py.bak_sprint1_{TS}', 'app.py')
    exit(1)

# ═══════════════════════════════════════════════════
# 3. Add Welcome Banner to dashboard.html
# ═══════════════════════════════════════════════════
print("\n[3/4] Adding Welcome Banner to dashboard ...")

with open('templates/dashboard.html') as f: dash = f.read()
shutil.copy('templates/dashboard.html', f'templates/dashboard.html.bak_sprint1_{TS}')

WELCOME_BANNER = '''
{# ═══════════════════════════════════════════════════ #}
{# HR Type-Specific Welcome Banner + Quick Actions    #}
{# ═══════════════════════════════════════════════════ #}
{% if session.get('role') == 'hr_officer' and hr_type_profile %}
<div class="hr-type-banner" style="background:linear-gradient(135deg, {{ hr_type_profile.theme_color }}15, transparent); border:1px solid {{ hr_type_profile.theme_color }}40; border-radius:14px; padding:1.2rem 1.5rem; margin-bottom:1.2rem;">
  <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:1rem;">
    <div>
      <div style="font-size:.7rem; opacity:.7; letter-spacing:1px; text-transform:uppercase; margin-bottom:.3rem;">
        {{ hr_type_profiles_all[session.get('hr_officer_type')].get('tagline', '') if session.get('hr_officer_type') else '' }}
      </div>
      <h2 style="margin:0 0 .3rem 0; font-size:1.2rem;">{{ hr_type_profile.welcome_msg }}</h2>
      <p style="margin:0; font-size:.85rem; opacity:.8;">{{ hr_type_profile.mission }}</p>
    </div>
    <div style="font-size:2.5rem; opacity:.4;">
      {% set t = session.get('hr_officer_type') %}
      {% if t == 'operations' %}📋
      {% elif t == 'recruiter' %}🎯
      {% elif t == 'business_partner' %}🤝
      {% elif t == 'analyst' %}📊
      {% elif t == 'talent_management' %}⭐
      {% elif t == 'compensation_benefits' %}💰
      {% elif t == 'employee_relations' %}🤲
      {% elif t == 'learning_development' %}📚
      {% elif t == 'generalist' %}🌐
      {% endif %}
    </div>
  </div>

  {% if hr_type_profile.quick_actions %}
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px, 1fr)); gap:.7rem; margin-top:1rem;">
    {% for action in hr_type_profile.quick_actions %}
    <a href="{{ url_for(action.url_endpoint) if action.url_endpoint in ['predict','analytics','admin_users','upload_csv'] else '#' }}" 
       class="quick-action-card" 
       style="background:var(--s2); border:1px solid var(--bd); border-radius:10px; padding:.7rem .9rem; text-decoration:none; color:var(--text); display:flex; align-items:center; gap:.6rem; transition:all .15s;"
       onmouseover="this.style.borderColor='{{ hr_type_profile.theme_color }}'; this.style.transform='translateY(-2px)';"
       onmouseout="this.style.borderColor='var(--bd)'; this.style.transform='translateY(0)';">
      <div style="font-size:1.5rem;">{{ action.icon }}</div>
      <div>
        <div style="font-weight:600; font-size:.85rem;">{{ action.label }}</div>
        <div style="font-size:.7rem; opacity:.6;">{{ action.desc }}</div>
      </div>
    </a>
    {% endfor %}
  </div>
  {% endif %}
</div>
{% endif %}
'''

# Insert at the start of {% block content %} or after page-head
if 'hr-type-banner' not in dash:
    # Try to insert after the page heading
    page_head_match = re.search(r'(<div class="page-head"[^>]*>.*?</div>)', dash, re.DOTALL)
    if page_head_match:
        insert_pos = page_head_match.end()
        dash = dash[:insert_pos] + '\n' + WELCOME_BANNER + dash[insert_pos:]
        print("   ✅ Welcome banner added after page-head")
    else:
        # Try to insert at start of block content
        block_match = re.search(r'(\{%\s*block content\s*%\})', dash)
        if block_match:
            insert_pos = block_match.end()
            dash = dash[:insert_pos] + '\n' + WELCOME_BANNER + dash[insert_pos:]
            print("   ✅ Welcome banner added at start of content block")
        else:
            print("   ⚠️ Could not find insertion point - inserting at top")
            dash = WELCOME_BANNER + dash
else:
    print("   ⏭️ Already present")

with open('templates/dashboard.html', 'w') as f: f.write(dash)

# ═══════════════════════════════════════════════════
# 4. Add type-specific sidebar items to base.html
# ═══════════════════════════════════════════════════
print("\n[4/4] Adding type-specific sidebar items to base.html ...")

with open('templates/base.html') as f: base = f.read()

TYPE_SIDEBAR = '''
{# ═══════════════════════════════════════════════════ #}
{# HR Type-Specific Sidebar Items                      #}
{# ═══════════════════════════════════════════════════ #}
{% if session.get('role') == 'hr_officer' and hr_type_profile and hr_type_profile.sidebar_items %}
<div class="nav-section" style="color: {{ hr_type_profile.theme_color }};">
  {{ hr_type_profile.tagline if hr_type_profile.tagline else 'My Tools' }}
</div>
{% for item in hr_type_profile.sidebar_items %}
{% set safe_endpoints = ['analytics', 'predict', 'history', 'upload_csv', 'admin_users', 'employees_list', 'reviews_list'] %}
<a href="{% if item.endpoint in safe_endpoints %}{{ url_for(item.endpoint) }}{% else %}#{{ item.endpoint }}{% endif %}" class="nav-a" 
   title="{{ item.label }}"
   {% if item.endpoint not in safe_endpoints %}onclick="alert('🚧 Coming soon: {{ item.label }}'); return false;"{% endif %}>
  <span style="margin-right:.4rem;">{{ item.icon }}</span> {{ item.label }}
</a>
{% endfor %}
{% endif %}
'''

if 'HR Type-Specific Sidebar Items' not in base:
    # Find a good insertion point - after the {# HR STAFF: Prediction tools #} block
    anchor = '{# ============ HR STAFF: Prediction tools ============ #}'
    if anchor in base:
        # Find the {% endif %} of that section (after Analytics link)
        anchor_pos = base.find(anchor)
        # Find the next big {% if %} or {% endif %} block end
        analytics_end = base.find('📈 Analytics\n</a>\n{% endif %}', anchor_pos)
        if analytics_end == -1:
            analytics_end = base.find('📈 Analytics', anchor_pos)
            if analytics_end > -1:
                analytics_end = base.find('{% endif %}', analytics_end)
        if analytics_end > -1:
            insert_pos = base.find('{% endif %}', analytics_end) + len('{% endif %}')
            base = base[:insert_pos] + '\n' + TYPE_SIDEBAR + base[insert_pos:]
            print("   ✅ Type-specific sidebar added after Analytics link")
        else:
            # Fallback: insert before the closing of is_hr block
            print("   ⚠️ Trying fallback insertion ...")
            # Find ADMINISTRATION section
            admin_match = re.search(r'(\{%\s*if\s+is_mgr\s+or\s+is_sa)', base)
            if admin_match:
                base = base[:admin_match.start()] + TYPE_SIDEBAR + '\n' + base[admin_match.start():]
                print("   ✅ Type-specific sidebar added before ADMINISTRATION")
    else:
        print("   ⚠️ Anchor not found - manual review needed")
else:
    print("   ⏭️ Already present")

with open('templates/base.html', 'w') as f: f.write(base)

print("\n" + "="*60)
print(f"✅ SPRINT 1 COMPLETE")
print(f"↩️  Rollback: cp app.py.bak_sprint1_{TS} app.py")
print(f"             cp templates/base.html.bak_sprint1_{TS} templates/base.html")
print(f"             cp templates/dashboard.html.bak_sprint1_{TS} templates/dashboard.html")
print("="*60)
print("\n🧪 TEST NOW:")
print("1. Restart Flask")
print("2. Login as flower (HR Generalist)")
print("3. Expected:")
print("   ✅ Welcome banner with green theme + 4 quick actions")
print("   ✅ Sidebar shows type-specific items (will show 'Coming soon' for new pages)")
print("4. Change type via DB and re-login to see different welcomes:")
print("""
   docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 \\
     -e "UPDATE users SET hr_officer_type='analyst' WHERE email='flowerallawati3@gmail.com';"
""")
print("\n👉 Next: PHASE_S2_pages.py (creates 38 new pages)")
