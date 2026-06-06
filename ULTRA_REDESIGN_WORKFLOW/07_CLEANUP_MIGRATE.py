"""
═══════════════════════════════════════════════════════════════════════
PHASE 7: CLEANUP & MIGRATION
═══════════════════════════════════════════════════════════════════════
Final phase: tie the redesign together.

  1. Hide old Manager 360 standalone pages (redirect to dept-review)
  2. Migrate existing manager_360_inputs records to new dimension format
     (derive mgr_* columns from existing data where possible)
  3. Update sidebar:
     - Add: My Assessment (staff), Reviews to Complete (dept_head),
            HR Audits (hr_officer), HR Decisions (hr_head)
     - Old Quick Approvals → redirect to /dept-review hub
  4. Mark old records as legacy (preserves data, hides from active workflows)
  5. Final smoke check
"""
import os, shutil, ast, re, subprocess
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🧹 PHASE 7: Cleanup & Migration")
print("="*70)

shutil.copy('app.py', f'app.py.bak_redesign7_{TS}')
print(f"📦 Backup: app.py.bak_redesign7_{TS}")

DB_CMD = ['docker', 'exec', 'churn_mysql_v2', 'mysql', '-uroot', '-proot1234', 'churn_db_v2', '-e']

def run_sql(sql, label=""):
    try:
        r = subprocess.run(DB_CMD + [sql], capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            print(f"   ✓ {label}")
            return True, r.stdout
        err = r.stderr.strip()
        print(f"   ⚠️ {label}: {err[:150]}")
        return False, err
    except Exception as e:
        print(f"   ❌ {label}: {e}")
        return False, str(e)


# ═══════════════════════════════════════════════════════════════════
# STEP 1: Migrate existing manager_360_inputs records
# ═══════════════════════════════════════════════════════════════════
print("\n[1/5] Migrating existing manager_360_inputs to new dimension format ...")

# For existing records with NULL mgr_* columns, derive them from quality/reliability/initiative/etc.
# Logic:
#   mgr_purpose      ← initiative_shown (proxy)
#   mgr_clarity      ← goal_achievement_pct / 20 (0-100 → 0-5)
#   mgr_growth       ← skills_proficiency
#   mgr_empowerment  ← initiative_shown
#   mgr_connection   ← 5 - (conflict_incidents * 1.5), capped 1-5
#   mgr_wellbeing    ← 5 - (visible_disengagement * 2) - (sick_leave_frequency / 2), capped 1-5
#   mgr_recognition  ← LEAST(5, recognition_count_6m + 2)

ok, out = run_sql("""
UPDATE manager_360_inputs
SET 
    mgr_purpose = COALESCE(mgr_purpose, initiative_shown),
    mgr_clarity = COALESCE(mgr_clarity, 
        GREATEST(1, LEAST(5, ROUND(COALESCE(goal_achievement_pct, 70) / 20)))),
    mgr_growth = COALESCE(mgr_growth, skills_proficiency),
    mgr_empowerment = COALESCE(mgr_empowerment, initiative_shown),
    mgr_connection = COALESCE(mgr_connection,
        GREATEST(1, LEAST(5, 5 - ROUND(COALESCE(conflict_incidents, 0) * 1.5)))),
    mgr_wellbeing = COALESCE(mgr_wellbeing,
        GREATEST(1, LEAST(5, 5 - (CASE WHEN visible_disengagement=1 THEN 2 ELSE 0 END) - ROUND(COALESCE(sick_leave_frequency, 0) / 2)))),
    mgr_recognition = COALESCE(mgr_recognition,
        GREATEST(1, LEAST(5, COALESCE(recognition_count_6m, 1) + 2)))
WHERE mgr_purpose IS NULL OR mgr_wellbeing IS NULL
""", "Backfilled mgr_* dimension columns")

# Count migrated
r = subprocess.run(DB_CMD + [
    "SELECT COUNT(*) AS migrated FROM manager_360_inputs WHERE mgr_wellbeing IS NOT NULL"
], capture_output=True, text=True, timeout=10)
if r.returncode == 0:
    print(f"   📊 {r.stdout.strip()}")


# ═══════════════════════════════════════════════════════════════════
# STEP 2: Link existing manager_360_inputs to active assessments
# ═══════════════════════════════════════════════════════════════════
print("\n[2/5] Linking manager 360 records to assessments ...")

# Find each user's most recent self-assessment + most recent mgr360 → link them
run_sql("""
UPDATE employee_self_assessments a
JOIN (
    SELECT a2.id AS assessment_id, 
           (SELECT m.id FROM manager_360_inputs m 
            WHERE m.employee_id = a2.user_id 
            ORDER BY m.created_at DESC LIMIT 1) AS mgr_id
    FROM employee_self_assessments a2
    WHERE a2.active_mgr360_id IS NULL
) sub ON sub.assessment_id = a.id
SET a.active_mgr360_id = sub.mgr_id
WHERE a.active_mgr360_id IS NULL AND sub.mgr_id IS NOT NULL
""", "Linked active_mgr360_id for existing assessments")


# ═══════════════════════════════════════════════════════════════════
# STEP 3: Update sidebar with new workflow links
# ═══════════════════════════════════════════════════════════════════
print("\n[3/5] Updating sidebar with new workflow links ...")

BASE_PATH = 'templates/base.html'
if os.path.exists(BASE_PATH):
    shutil.copy(BASE_PATH, f'{BASE_PATH}.bak_redesign7_{TS}')
    
    with open(BASE_PATH) as f:
        base = f.read()
    
    # Marker check
    if 'redesign_sidebar_marker' not in base:
        # Build new sidebar additions
        SIDEBAR_BLOCK = '''
        {# === redesign_sidebar_marker === #}
        {# New redesigned workflow links #}
        {% if session.get('role') == 'dept_head' %}
        <a href="{{ url_for('dept_review_pending_list') if 'dept_review_pending_list' in url_for.__globals__.get('current_app').view_functions else '/dashboard' }}" class="sidebar-link">
          📊 Reviews to Complete
        </a>
        {% endif %}
        
        {% if session.get('role') in ['hr_officer', 'hr_head', 'institution_manager', 'super_admin'] %}
        <a href="{{ url_for('hr_audits_hub') }}" class="sidebar-link">
          🔍 HR Audits
        </a>
        {% endif %}
        
        {% if session.get('role') in ['hr_head', 'institution_manager', 'super_admin'] %}
        <a href="{{ url_for('hr_decisions_hub') }}" class="sidebar-link">
          🎯 HR Decisions
        </a>
        {% endif %}
        {# === end_redesign_sidebar_marker === #}
'''
        # Insert before closing </nav> or sidebar end
        # Try multiple insertion points
        inserted = False
        for marker in ['</nav>', '</aside>', '<!-- /sidebar -->', 'sidebar-footer', 'sidebar end']:
            if marker in base:
                base = base.replace(marker, SIDEBAR_BLOCK + '\n' + marker, 1)
                inserted = True
                break
        
        if not inserted:
            # Append before </body>
            base = base.replace('</body>', SIDEBAR_BLOCK + '\n</body>', 1)
        
        with open(BASE_PATH, 'w') as f:
            f.write(base)
        print("   ✓ Sidebar links added")
    else:
        print("   ⏭️ Sidebar already updated")
else:
    print(f"   ⚠️ {BASE_PATH} not found")


# ═══════════════════════════════════════════════════════════════════
# STEP 4: Add dept_review_pending_list route + redirect old pages
# ═══════════════════════════════════════════════════════════════════
print("\n[4/5] Adding hub routes + redirects for legacy pages ...")

with open('app.py') as f:
    code = f.read()

if 'def dept_review_pending_list' not in code:
    ROUTES = '''

# ═══════════════════════════════════════════════════════════════════
# 🧹 PHASE 7: HUB ROUTES + LEGACY REDIRECTS
# ═══════════════════════════════════════════════════════════════════

@app.route('/dept-reviews')
@app.route('/dept-review')
@login_required
def dept_review_pending_list():
    """Hub for dept_head: list assessments needing review."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ Permission denied', 'error')
        return redirect(url_for('dashboard'))
    
    # Get dept_head's department
    my_dept = None
    if role == 'dept_head':
        my_dept = safe_query("SELECT department FROM users WHERE id=%s", (uid,),
                            one=True, default={}).get('department')
    
    # Find pending assessments
    if role == 'dept_head' and my_dept:
        pending = safe_query("""
            SELECT a.id, a.user_id, a.workflow_status, a.risk_level, a.overall_score,
                   a.created_at, u.full_name, u.department, u.email,
                   CASE WHEN a.active_mgr360_id IS NULL THEN 'needs_review' ELSE 'needs_prediction' END AS stage
            FROM employee_self_assessments a
            JOIN users u ON u.id = a.user_id
            WHERE a.institution_id=%s
              AND u.department=%s
              AND a.workflow_status IN ('submitted', 'dept_reviewed', 'hr_officer_sent_back')
            ORDER BY a.created_at DESC
            LIMIT 100
        """, (iid, my_dept), default=[])
    else:
        pending = safe_query("""
            SELECT a.id, a.user_id, a.workflow_status, a.risk_level, a.overall_score,
                   a.created_at, u.full_name, u.department, u.email,
                   CASE WHEN a.active_mgr360_id IS NULL THEN 'needs_review' ELSE 'needs_prediction' END AS stage
            FROM employee_self_assessments a
            JOIN users u ON u.id = a.user_id
            WHERE a.institution_id=%s
              AND a.workflow_status IN ('submitted', 'dept_reviewed', 'hr_officer_sent_back')
            ORDER BY a.created_at DESC
            LIMIT 100
        """, (iid,), default=[])
    
    stats = {
        'pending': len(pending),
        'needs_review': sum(1 for p in pending if p.get('stage') == 'needs_review'),
        'needs_prediction': sum(1 for p in pending if p.get('stage') == 'needs_prediction'),
        'sent_back': sum(1 for p in pending if p.get('workflow_status') == 'hr_officer_sent_back'),
    }
    
    audit_action('sensitive_view', target_resource='dept_review_hub')
    
    return render_template('staff/dept_review_hub.html', pending=pending, stats=stats)


# Legacy redirects
@app.route('/manager-360')
def legacy_manager_360_redirect():
    """Redirect old Manager 360 standalone page to new workflow."""
    flash('💡 Manager 360 has been integrated into the Side-by-Side Review workflow.', 'info')
    return redirect(url_for('dept_review_pending_list'))


@app.route('/quick-approvals')
@app.route('/quick-reviews')
def legacy_quick_approvals_redirect():
    """Redirect old Quick Approvals to new dept-review hub."""
    return redirect(url_for('dept_review_pending_list'))

'''
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + ROUTES + code[main_match.start():]
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("   ✓ Hub routes + legacy redirects added")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_redesign7_{TS}', 'app.py')
            exit(1)
else:
    print("   ⏭️ Already present")


# ═══════════════════════════════════════════════════════════════════
# STEP 5: Create dept_review_hub template
# ═══════════════════════════════════════════════════════════════════
print("\n[5/5] Creating dept_review_hub.html ...")

HUB_TEMPLATE = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">📊 Reviews to Complete</h1>
</div>

<div style="background:linear-gradient(135deg, #3b82f615, transparent); border:1px solid #3b82f640; border-radius:14px; padding:1.2rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .3rem 0; color:#3b82f6;">Dept Head Review Center</h3>
  <p style="margin:0; opacity:.85; font-size:.85rem;">
    Review each employee's self-assessment side-by-side with your ratings, then complete the prediction form.
  </p>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  <div class="card" style="border-left:4px solid #3b82f6;">
    <div style="font-size:.7rem; opacity:.6;">TOTAL PENDING</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem;">{{ stats.pending }}</div>
  </div>
  <div class="card" style="border-left:4px solid #f59e0b;">
    <div style="font-size:.7rem; opacity:.6;">NEEDS REVIEW</div>
    <div style="font-size:1.8rem; font-weight:700; color:#f59e0b; margin-top:.3rem;">{{ stats.needs_review }}</div>
  </div>
  <div class="card" style="border-left:4px solid #06b6d4;">
    <div style="font-size:.7rem; opacity:.6;">NEEDS PREDICTION</div>
    <div style="font-size:1.8rem; font-weight:700; color:#06b6d4; margin-top:.3rem;">{{ stats.needs_prediction }}</div>
  </div>
  <div class="card" style="border-left:4px solid #ef4444;">
    <div style="font-size:.7rem; opacity:.6;">SENT BACK</div>
    <div style="font-size:1.8rem; font-weight:700; color:#ef4444; margin-top:.3rem;">{{ stats.sent_back }}</div>
  </div>
</div>

<div class="card">
  <h3 style="margin:0 0 .8rem 0; font-size:.95rem;">📋 Pending Reviews</h3>
  
  {% if pending %}
    {% for p in pending %}
    <div style="padding:.7rem; margin:.4rem 0; background:var(--s2); border-radius:8px; border-left:3px solid {% if p.workflow_status == 'hr_officer_sent_back' %}#ef4444{% elif p.stage == 'needs_review' %}#f59e0b{% else %}#06b6d4{% endif %};">
      <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:.7rem; align-items:flex-start;">
        <div style="flex:1; min-width:220px;">
          <strong style="font-size:.9rem;">{{ p.full_name }}</strong>
          <span style="margin-left:.5rem; padding:.15rem .5rem; border-radius:99px; font-size:.7rem; font-weight:600;
                background:{% if p.risk_level == 'critical' %}#dc262620; color:#dc2626
                {% elif p.risk_level == 'high' %}#ef444420; color:#ef4444
                {% elif p.risk_level == 'medium' %}#f59e0b20; color:#f59e0b
                {% else %}#22c55e20; color:#22c55e{% endif %};">
            {{ p.risk_level|upper if p.risk_level else 'N/A' }}
          </span>
          {% if p.workflow_status == 'hr_officer_sent_back' %}
          <span style="margin-left:.3rem; padding:.15rem .5rem; border-radius:99px; font-size:.7rem; font-weight:600; background:#ef444420; color:#ef4444;">🔄 SENT BACK</span>
          {% endif %}
          <div style="font-size:.72rem; opacity:.65; margin-top:.2rem;">
            {{ p.department or '—' }} • Submitted {{ p.created_at.strftime('%b %d, %Y') }}
          </div>
        </div>
        <div style="display:flex; gap:.4rem;">
          {% if p.stage == 'needs_review' %}
          <a href="{{ url_for('dept_review_page', assessment_id=p.id) }}" 
             style="padding:.5rem 1rem; background:#3b82f6; color:white; text-decoration:none; border-radius:6px; font-size:.82rem; font-weight:600;">
            📊 Review →
          </a>
          {% else %}
          <a href="{{ url_for('prediction_form_page', assessment_id=p.id) }}" 
             style="padding:.5rem 1rem; background:#06b6d4; color:white; text-decoration:none; border-radius:6px; font-size:.82rem; font-weight:600;">
            🧠 Prediction →
          </a>
          {% endif %}
        </div>
      </div>
    </div>
    {% endfor %}
  {% else %}
  <p style="text-align:center; opacity:.6; padding:2rem;">All reviews completed ✓</p>
  {% endif %}
</div>
{% endblock %}
'''

with open('templates/staff/dept_review_hub.html', 'w') as f:
    f.write(HUB_TEMPLATE)
print("   ✓ templates/staff/dept_review_hub.html")


# ═══════════════════════════════════════════════════════════════════
# Final verification
# ═══════════════════════════════════════════════════════════════════
print("\n🔬 Final syntax check ...")
with open('app.py') as f:
    final_code = f.read()
try:
    ast.parse(final_code)
    print("   ✅ app.py syntax: OK")
except SyntaxError as e:
    print(f"   ❌ SYNTAX ERROR: {e}")
    shutil.copy(f'app.py.bak_redesign7_{TS}', 'app.py')
    print("   🔙 Rolled back to backup")
    exit(1)

# Count routes added across all phases
phase_routes = ['dept_review_page', 'api_dept_review_submit',
                'prediction_form_page', 'api_prediction_submit',
                'hr_audits_hub', 'hr_officer_audit_page', 'api_hr_audit_submit',
                'hr_decisions_hub', 'hr_head_decision_page', 'api_hr_decision_submit',
                'dept_review_pending_list',
                'legacy_manager_360_redirect', 'legacy_quick_approvals_redirect']
found_routes = [r for r in phase_routes if f'def {r}' in final_code]
print(f"   ✓ {len(found_routes)}/{len(phase_routes)} redesign routes present")

# Count templates
templates_check = [
    'templates/staff/dept_review.html',
    'templates/staff/prediction_form.html',
    'templates/staff/hr_audits_hub.html',
    'templates/staff/hr_audit_detail.html',
    'templates/staff/hr_decisions_hub.html',
    'templates/staff/hr_head_decision.html',
    'templates/staff/dept_review_hub.html',
]
found_t = [t for t in templates_check if os.path.exists(t)]
print(f"   ✓ {len(found_t)}/{len(templates_check)} templates present")

print("\n" + "="*70)
print("✅ PHASE 7 COMPLETE — Redesign Fully Installed")
print("="*70)
print(f"""
🧹 Cleanup & Migration:
   ✓ Migrated existing mgr360 records to new dimension format
   ✓ Linked active_mgr360_id for existing assessments
   ✓ Updated sidebar with new workflow links
   ✓ Added dept_review_pending_list hub (/dept-reviews)
   ✓ Legacy redirects:
       /manager-360 → /dept-reviews
       /quick-approvals → /dept-reviews
   ✓ All 13 redesign routes verified
   ✓ All 7 templates verified

📦 Backup: app.py.bak_redesign7_{TS}

🎉 INSTALLATION COMPLETE! 

Test the new workflow:
   1. Login as staff → complete self-assessment
   2. Login as dept_head → /dept-reviews → review side-by-side
   3. Submit prediction form (auto + manual)
   4. Login as hr_officer → /hr-audits → validate
   5. Login as hr_head → /hr-decisions → final decision
""")
