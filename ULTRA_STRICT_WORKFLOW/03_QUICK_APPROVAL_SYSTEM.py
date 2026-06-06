"""
═══════════════════════════════════════════════════════════════════════
PHASE 3: QUICK APPROVAL SYSTEM (Replaces Pending Reviews)
═══════════════════════════════════════════════════════════════════════
Workflow:
  Staff submits → Dept Head opens "Quick Approvals" → 
    [⚡ Quick Approve 2min]  → for routine submissions
    [⚠ Concerned]            → flag for review
    [❌ Disagree]            → auto-prompts Manager 360°
  
  Smart suggestions:
    - If last 360° > 90 days → suggest Deep 360
    - If self-assessment risk = 'critical' → MANDATORY Deep 360
    - Show 360° history link
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("⚡ PHASE 3: Quick Approval System")
print("="*70)

shutil.copy('app.py', f'app.py.bak_strict3_{TS}')
print(f"📦 Backup: app.py.bak_strict3_{TS}")

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Create new template templates/staff/quick_approvals.html
# ═══════════════════════════════════════════════════════════════════
print("\n[1/3] Creating quick_approvals.html template ...")

QUICK_APPROVALS_HTML = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">⚡ Quick Approvals</h1>
</div>

<div style="background:linear-gradient(135deg, #3b82f615, transparent); border:1px solid #3b82f640; border-radius:14px; padding:1.3rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .4rem 0; color:#3b82f6;">Self-Assessment Quick Review</h3>
  <p style="margin:0; opacity:.85; font-size:.85rem;">
    Review staff self-assessments quickly. For deep analysis use <strong>Manager 360°</strong> (quarterly).
  </p>
  <div style="display:flex; gap:1rem; margin-top:.7rem; font-size:.75rem; opacity:.7; flex-wrap:wrap;">
    <span>✅ <strong>Agree:</strong> Self-rating matches reality</span>
    <span>⚠️ <strong>Concerned:</strong> Some misalignment</span>
    <span>❌ <strong>Disagree:</strong> Triggers Deep 360° (mandatory)</span>
  </div>
</div>

<!-- Stats -->
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  <div class="card" style="border-left:4px solid #3b82f6;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">PENDING REVIEWS</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem;">{{ stats.pending }}</div>
  </div>
  <div class="card" style="border-left:4px solid #f59e0b;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">NEED DEEP 360°</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem; color:#f59e0b;">{{ stats.need_360 }}</div>
    <div style="font-size:.7rem; opacity:.55;">no 360 in 90 days OR critical risk</div>
  </div>
  <div class="card" style="border-left:4px solid #ef4444;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">FLAGGED ANOMALIES</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem; color:#ef4444;">{{ stats.anomalies }}</div>
  </div>
  <div class="card" style="border-left:4px solid #22c55e;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">REVIEWED THIS WEEK</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem; color:#22c55e;">{{ stats.reviewed_week }}</div>
  </div>
</div>

<!-- Submissions list -->
<div class="card">
  <h3 style="margin:0 0 .8rem 0; font-size:.95rem;">📋 Submissions Awaiting Review</h3>
  
  {% if submissions %}
    {% for s in submissions %}
    <div class="card" style="margin:.6rem 0; border-left:4px solid {% if s.self_risk == 'critical' %}#dc2626{% elif s.self_risk == 'high' %}#ef4444{% elif s.self_risk == 'medium' %}#f59e0b{% else %}#22c55e{% endif %}; background:var(--s2);">
      
      <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:1rem; flex-wrap:wrap;">
        <div style="flex:1; min-width:200px;">
          <strong style="font-size:.95rem;">{{ s.full_name }}</strong>
          <span style="margin-left:.5rem; padding:.15rem .5rem; border-radius:99px; font-size:.7rem; font-weight:600;
                background:{% if s.self_risk == 'critical' %}#dc262620; color:#dc2626
                {% elif s.self_risk == 'high' %}#ef444420; color:#ef4444
                {% elif s.self_risk == 'medium' %}#f59e0b20; color:#f59e0b
                {% else %}#22c55e20; color:#22c55e{% endif %};">
            {{ s.self_risk|upper if s.self_risk else 'N/A' }} • {{ '%.2f'|format(s.overall_score or 0) }}/5
          </span>
          
          {% if s.anomaly_score and s.anomaly_score >= 0.4 %}
          <span style="margin-left:.4rem; padding:.15rem .5rem; border-radius:99px; font-size:.7rem; font-weight:600; background:#dc262620; color:#dc2626;">
            ⚠ ANOMALY {{ '%.0f'|format(s.anomaly_score * 100) }}%
          </span>
          {% endif %}
          
          <div style="font-size:.72rem; opacity:.6; margin-top:.2rem;">
            {{ s.department or '—' }} • {{ s.employee_code or s.email[:25] }}
          </div>
          <div style="font-size:.72rem; opacity:.55; margin-top:.2rem;">
            Submitted: {{ s.created_at.strftime('%b %d, %Y at %H:%M') }}
            {% if s.last_360_days is not none %}
              • Last 360°: 
              {% if s.last_360_days <= 90 %}
                <span style="color:#22c55e;">{{ s.last_360_days }}d ago ✓</span>
              {% else %}
                <span style="color:#f59e0b;">{{ s.last_360_days }}d ago ⚠</span>
              {% endif %}
            {% else %}
              • <span style="color:#ef4444;">No 360° ever</span>
            {% endif %}
          </div>
        </div>
        
        <div style="display:flex; gap:.4rem; flex-wrap:wrap; align-items:center;">
          
          {# Smart suggestion: Force Deep 360 if needed #}
          {% if s.force_deep_360 %}
          <div style="padding:.5rem .8rem; background:#ef444420; border:2px solid #ef4444; border-radius:6px; font-size:.8rem; color:#ef4444; font-weight:600;">
            🔬 Deep 360° Required
          </div>
          <a href="{{ url_for('mgr360_form', employee_id=s.user_id) }}?from_quick={{ s.id }}" 
             style="padding:.5rem 1rem; background:#ef4444; color:white; text-decoration:none; border-radius:6px; font-size:.82rem; font-weight:600;">
            Open Deep 360° →
          </a>
          {% else %}
          
          <button onclick="quickApprove({{ s.id }}, 'agree')" 
                  style="padding:.5rem .9rem; background:#22c55e; color:white; border:none; border-radius:6px; font-size:.8rem; font-weight:600; cursor:pointer;">
            ✅ Agree
          </button>
          <button onclick="quickApprove({{ s.id }}, 'concerned')" 
                  style="padding:.5rem .9rem; background:#f59e0b; color:white; border:none; border-radius:6px; font-size:.8rem; font-weight:600; cursor:pointer;">
            ⚠ Concerned
          </button>
          <button onclick="quickApprove({{ s.id }}, 'disagree')" 
                  style="padding:.5rem .9rem; background:#ef4444; color:white; border:none; border-radius:6px; font-size:.8rem; font-weight:600; cursor:pointer;">
            ❌ Disagree
          </button>
          
          <a href="{{ url_for('mgr360_form', employee_id=s.user_id) }}?from_quick={{ s.id }}" 
             style="padding:.5rem .8rem; background:transparent; color:#8b5cf6; text-decoration:none; border:1px solid #8b5cf6; border-radius:6px; font-size:.78rem;">
            🔬 Deep 360°
          </a>
          {% endif %}
          
        </div>
      </div>
      
      {# Show top dimension scores #}
      {% if s.dimension_summary %}
      <div style="margin-top:.6rem; padding-top:.5rem; border-top:1px dashed var(--bd); font-size:.72rem; opacity:.75;">
        {{ s.dimension_summary|safe }}
      </div>
      {% endif %}
    </div>
    {% endfor %}
  {% else %}
  <p style="text-align:center; opacity:.6; padding:2rem;">No pending submissions to review.</p>
  {% endif %}
</div>

<script>
async function quickApprove(assessmentId, decision) {
  // Open modal for notes (concerned/disagree require notes)
  let notes = '';
  if (decision === 'concerned' || decision === 'disagree') {
    notes = prompt(decision === 'disagree' 
      ? '❌ DISAGREE — This will trigger a mandatory Deep 360°.\\n\\nPlease provide a reason:' 
      : '⚠ CONCERNED — Please provide context:');
    if (notes === null) return;
    if (notes.trim().length < 10) {
      alert('Notes must be at least 10 characters explaining your concern.');
      return;
    }
  }
  
  const fd = new FormData();
  fd.append('assessment_id', assessmentId);
  fd.append('decision', decision);
  fd.append('notes', notes);
  
  try {
    const res = await fetch('/api/quick-approval/submit', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      if (data.redirect_to_360) {
        if (confirm('✓ Recorded.\\n\\nDisagree decision triggers a mandatory Deep 360°. Open now?')) {
          location.href = data.redirect_to_360;
          return;
        }
      } else {
        alert('✓ ' + (data.message || 'Recorded'));
      }
      location.reload();
    } else {
      alert('❌ ' + (data.message || 'Error'));
    }
  } catch (e) {
    alert('Network error: ' + e.message);
  }
}
</script>
{% endblock %}
'''

with open('templates/staff/quick_approvals.html', 'w') as f:
    f.write(QUICK_APPROVALS_HTML)
print("   ✓ templates/staff/quick_approvals.html")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Add routes + API to app.py
# ═══════════════════════════════════════════════════════════════════
print("\n[2/3] Adding routes + API to app.py ...")

with open('app.py') as f:
    code = f.read()

if 'def quick_approvals_hub' not in code:
    ROUTES = '''

# ═══════════════════════════════════════════════════════════════════
# 🛡️ QUICK APPROVAL SYSTEM (Phase 3 - replaces Pending Reviews)
# ═══════════════════════════════════════════════════════════════════

@app.route('/quick-approvals')
@login_required
@require_role_strict(['dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'])
def quick_approvals_hub():
    """List of submissions awaiting quick review."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    audit_action('quick_review_view', metadata={'page': 'hub'})
    
    # Scope: dept head sees own dept; HR sees institution
    if role == 'dept_head':
        my_dept = safe_query("SELECT department FROM users WHERE id=%s", (uid,), 
                            one=True, default={}).get('department')
        scope_filter = "AND u.department = %s"
        scope_param = (iid, my_dept)
    else:
        scope_filter = ""
        scope_param = (iid,)
    
    base_q = f"""
        SELECT a.id, a.user_id, a.overall_score, a.risk_level AS self_risk,
               a.anomaly_score, a.anomaly_flags,
               a.created_at, a.workflow_status, a.linked_360_id,
               a.purpose_score, a.clarity_score, a.growth_score,
               a.empowerment_score, a.connection_score, a.wellbeing_score,
               u.full_name, u.email, u.employee_code, u.department,
               DATEDIFF(NOW(), (SELECT MAX(created_at) FROM manager_360_inputs 
                                WHERE employee_id=u.id)) AS last_360_days
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        WHERE a.institution_id = %s
          AND a.workflow_status IN ('submitted', 'deep_360_required')
          AND a.is_frozen = 0
          {scope_filter}
        ORDER BY a.created_at DESC
        LIMIT 50
    """
    submissions = safe_query(base_q, scope_param, default=[])
    
    # Process each: determine force_deep_360 + dimension summary
    for s in submissions:
        s['force_deep_360'] = False
        # Mandatory Deep 360 if:
        # 1. self_risk = 'critical'
        # 2. last_360_days is None or > 90
        if s.get('self_risk') == 'critical':
            s['force_deep_360'] = True
        elif s.get('last_360_days') is None:
            s['force_deep_360'] = True
        elif s.get('last_360_days', 0) > 90:
            s['force_deep_360'] = True
        
        # Build dimension summary
        dim_parts = []
        for label, key in [('Purpose', 'purpose_score'), ('Clarity', 'clarity_score'),
                           ('Growth', 'growth_score'), ('Empowerment', 'empowerment_score'),
                           ('Connection', 'connection_score'), ('Wellbeing', 'wellbeing_score')]:
            v = s.get(key)
            if v:
                color = '#22c55e' if v >= 4 else ('#f59e0b' if v >= 3 else '#ef4444')
                dim_parts.append(f'<span style="color:{color}">{label}: {float(v):.1f}</span>')
        s['dimension_summary'] = ' • '.join(dim_parts) if dim_parts else None
    
    # Stats
    stats = {
        'pending': len(submissions),
        'need_360': sum(1 for s in submissions if s.get('force_deep_360')),
        'anomalies': sum(1 for s in submissions if (s.get('anomaly_score') or 0) >= 0.4),
        'reviewed_week': safe_query("""
            SELECT COUNT(*) AS c FROM employee_self_assessments
            WHERE institution_id=%s AND quick_reviewed_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
        """, (iid,), one=True, default={}).get('c', 0)
    }
    
    return render_template('staff/quick_approvals.html', submissions=submissions, stats=stats)


@app.route('/api/quick-approval/submit', methods=['POST'])
@login_required
@require_role_strict(['dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'])
def api_quick_approval_submit():
    """Submit a quick approval decision."""
    reviewer_id = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    try:
        assessment_id = int(request.form.get('assessment_id'))
        decision = request.form.get('decision', '').strip()
        notes = request.form.get('notes', '').strip()
        
        if decision not in ('agree', 'concerned', 'disagree'):
            return jsonify({'success': False, 'message': 'Invalid decision'}), 400
        
        if decision in ('concerned', 'disagree') and len(notes) < 10:
            return jsonify({'success': False, 'message': 'Notes required (min 10 chars) for concerned/disagree'}), 400
        
        # Rate limit
        ok, reason = check_rate_limit(reviewer_id, 'quick_review', min_seconds_between=5, max_per_24h=200)
        if not ok:
            return jsonify({'success': False, 'message': reason}), 429
        
        # Fetch assessment + verify scope
        assess = safe_query("""
            SELECT a.id, a.user_id, a.institution_id, a.is_frozen, a.workflow_status,
                   a.risk_level, u.department
            FROM employee_self_assessments a
            JOIN users u ON u.id = a.user_id
            WHERE a.id = %s
        """, (assessment_id,), one=True, default=None)
        
        if not assess:
            log_security_incident('role_mismatch_request', 'medium', f'Tried to review non-existent assessment {assessment_id}')
            return jsonify({'success': False, 'message': 'Not found'}), 404
        
        # Cross-institution check
        if assess.get('institution_id') != iid and role != 'super_admin':
            log_security_incident('cross_dept_access_attempt', 'critical',
                                 f'Reviewer from inst {iid} tried to approve assessment from inst {assess.get("institution_id")}',
                                 target_resource=f'assessment:{assessment_id}')
            return jsonify({'success': False, 'message': 'Cross-institution denied'}), 403
        
        # Cross-dept check for dept_head
        if role == 'dept_head':
            my_dept = safe_query("SELECT department FROM users WHERE id=%s", (reviewer_id,), 
                                one=True, default={}).get('department')
            if assess.get('department') != my_dept:
                log_security_incident('cross_dept_access_attempt', 'high',
                                     f'Dept head from {my_dept} tried to approve assessment in {assess.get("department")}',
                                     target_resource=f'assessment:{assessment_id}')
                return jsonify({'success': False, 'message': 'Cross-department denied'}), 403
        
        # Frozen check
        if assess.get('is_frozen'):
            return jsonify({'success': False, 'message': 'This assessment is frozen and cannot be modified'}), 403
        
        if assess.get('workflow_status') not in ('submitted', 'deep_360_required'):
            return jsonify({'success': False, 'message': f'Assessment is in status {assess.get("workflow_status")}, cannot quick-review'}), 400
        
        # Determine next workflow_status
        if decision == 'disagree':
            new_status = 'deep_360_required'
        elif decision == 'concerned':
            new_status = 'deep_360_required' if assess.get('risk_level') in ('high', 'critical') else 'quick_reviewed'
        else:
            new_status = 'quick_reviewed'
        
        # Update
        execute("""
            UPDATE employee_self_assessments SET
                quick_review_decision = %s,
                quick_review_notes = %s,
                quick_reviewed_by = %s,
                quick_reviewed_at = NOW(),
                workflow_status = %s
            WHERE id = %s
        """, (decision, notes or None, reviewer_id, new_status, assessment_id))
        
        # Audit
        audit_action('quick_review_submit', target_employee_id=assess.get('user_id'),
                    target_resource=f'assessment:{assessment_id}',
                    metadata={'decision': decision, 'has_notes': bool(notes), 'new_status': new_status},
                    risk_level='medium' if decision == 'disagree' else 'low')
        
        # Response
        resp = {'success': True, 'message': f'Decision recorded: {decision}'}
        if new_status == 'deep_360_required':
            resp['redirect_to_360'] = url_for('mgr360_form', employee_id=assess.get('user_id'))
        return jsonify(resp)
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 400

'''
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + ROUTES + code[main_match.start():]
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("   ✓ Quick Approvals routes added")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_strict3_{TS}', 'app.py')
            exit(1)
else:
    print("   ⏭️  Routes already present")

# ═══════════════════════════════════════════════════════════════════
# STEP 3: Update sidebar — rename "Pending Reviews" to "Quick Approvals"
# ═══════════════════════════════════════════════════════════════════
print("\n[3/3] Updating sidebar link ...")

with open('templates/base.html') as f:
    base = f.read()

# Rename existing "Pending Reviews" link to point to new endpoint
# Look for url_for('pending_reviews') or similar and switch to quick_approvals_hub
if 'quick_approvals_hub' not in base:
    # Find any sidebar link mentioning Pending Reviews
    pending_review_pattern = re.compile(
        r"<a[^>]*url_for\(['\"]([\w_]+)['\"]\)[^>]*>([^<]*Pending Reviews[^<]*)</a>",
        re.IGNORECASE | re.DOTALL
    )
    m = pending_review_pattern.search(base)
    if m:
        old_link = m.group(0)
        # Build new link
        new_link = re.sub(
            r"url_for\(['\"][\w_]+['\"]\)",
            "url_for('quick_approvals_hub')",
            old_link
        )
        new_link = new_link.replace('Pending Reviews', '⚡ Quick Approvals')
        # Adjust active class endpoint check too
        new_link = re.sub(
            r"request\.endpoint\s*==\s*['\"][\w_]+['\"]",
            "request.endpoint == 'quick_approvals_hub'",
            new_link
        )
        base = base.replace(old_link, new_link)
        with open('templates/base.html', 'w') as f:
            f.write(base)
        print("   ✓ Sidebar: 'Pending Reviews' → '⚡ Quick Approvals'")
    else:
        # Add a new link if Pending Reviews isn't there
        # Find workflow block and add link
        workflow_end = base.find('{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #}')
        if workflow_end > 0:
            new_link = '''
        {% if session.get('role') in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin') %}
          <a href="{{ url_for('quick_approvals_hub') }}" class="nav-a {% if request.endpoint == 'quick_approvals_hub' %}active{% endif %}">
            ⚡ Quick Approvals
          </a>
        {% endif %}
'''
            base = base[:workflow_end] + new_link + base[workflow_end:]
            with open('templates/base.html', 'w') as f:
                f.write(base)
            print("   ✓ Sidebar: added new '⚡ Quick Approvals' link")
        else:
            print("   ⚠️ Could not find sidebar workflow block")
else:
    print("   ⏭️  Sidebar link already updated")

print("\n" + "="*70)
print("✅ PHASE 3 COMPLETE")
print("="*70)
print(f"""
📊 Quick Approvals System:
   ✓ New route: /quick-approvals (replaces old pending reviews)
   ✓ API: /api/quick-approval/submit
   ✓ Template: templates/staff/quick_approvals.html
   ✓ Sidebar link: ⚡ Quick Approvals

🛡️ Built-in protections:
   ✓ require_role_strict decorator
   ✓ Cross-institution check (security_incidents logged)
   ✓ Cross-dept check for dept_head
   ✓ Frozen record check
   ✓ Rate limiting (200/day)
   ✓ Audit log entry per action
   ✓ Mandatory notes for concerned/disagree
   ✓ Auto-trigger Deep 360 on disagree/critical/90d+

📦 Backup: app.py.bak_strict3_{TS}

➡️  Next: 04_MGR360_QUARTERLY_CADENCE.py
""")
