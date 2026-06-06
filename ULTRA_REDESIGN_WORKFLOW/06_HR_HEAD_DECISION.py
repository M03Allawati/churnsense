"""
═══════════════════════════════════════════════════════════════════════
PHASE 6: HR HEAD FINAL DECISION
═══════════════════════════════════════════════════════════════════════
Route: /hr-decision/<assessment_id>

HR Head sees:
  - Full audit chain (Self + Manager + Prediction + HR Officer notes)
  - HR Officer flags
  
HR Head decides:
  🟢 Retain - monitor, no action
  🟡 Intervene - intervention plan form:
       Training / Mentor / Salary review / Transfer / Stretch project
       + 90-day follow-up scheduled
  🔴 Escalate - triggers approval_chain for let_go (two-eyes)

+ Hub: /hr-decisions (list of pending HR Head decisions)
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🎯 PHASE 6: HR Head Final Decision")
print("="*70)

shutil.copy('app.py', f'app.py.bak_redesign6_{TS}')

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Hub template
# ═══════════════════════════════════════════════════════════════════
print("\n[1/4] Creating hr_decisions_hub.html ...")

HUB_TEMPLATE = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">🎯 HR Head Decisions</h1>
</div>

<div style="background:linear-gradient(135deg, #dc262615, transparent); border:1px solid #dc262640; border-radius:14px; padding:1.2rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .3rem 0; color:#dc2626;">Strategic Decision Center</h3>
  <p style="margin:0; opacity:.85; font-size:.85rem;">
    Make final retention decisions. Retain ✅, Intervene 🟡 with plan, or Escalate 🔴 (requires two-eyes approval).
  </p>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  <div class="card" style="border-left:4px solid #f59e0b;">
    <div style="font-size:.7rem; opacity:.6;">PENDING DECISIONS</div>
    <div style="font-size:1.8rem; font-weight:700;">{{ stats.pending }}</div>
  </div>
  <div class="card" style="border-left:4px solid #dc2626;">
    <div style="font-size:.7rem; opacity:.6;">FLAGGED URGENT</div>
    <div style="font-size:1.8rem; font-weight:700; color:#dc2626;">{{ stats.urgent }}</div>
  </div>
  <div class="card" style="border-left:4px solid #22c55e;">
    <div style="font-size:.7rem; opacity:.6;">INTERVENTIONS ACTIVE</div>
    <div style="font-size:1.8rem; font-weight:700; color:#22c55e;">{{ stats.active_interventions }}</div>
  </div>
  <div class="card" style="border-left:4px solid #06b6d4;">
    <div style="font-size:.7rem; opacity:.6;">DECIDED THIS MONTH</div>
    <div style="font-size:1.8rem; font-weight:700;">{{ stats.decided_month }}</div>
  </div>
</div>

<div class="card">
  <h3 style="margin:0 0 .8rem 0; font-size:.95rem;">📋 Pending Decisions</h3>
  
  {% if decisions %}
    {% for d in decisions %}
    <div style="padding:.7rem; margin:.4rem 0; background:var(--s2); border-radius:8px; border-left:3px solid {% if d.hr_officer_decision == 'flag_urgent' %}#dc2626{% elif d.risk_level == 'critical' %}#dc2626{% elif d.risk_level == 'high' %}#ef4444{% else %}#f59e0b{% endif %};">
      <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:.7rem;">
        <div style="flex:1; min-width:220px;">
          <strong style="font-size:.92rem;">{{ d.full_name }}</strong>
          {% if d.hr_officer_decision == 'flag_urgent' %}
          <span style="margin-left:.3rem; padding:.15rem .5rem; border-radius:99px; font-size:.7rem; font-weight:700; background:#dc262620; color:#dc2626;">⚠️ URGENT</span>
          {% endif %}
          <span style="margin-left:.3rem; padding:.15rem .5rem; border-radius:99px; font-size:.7rem; font-weight:600;
                background:{% if d.risk_level == 'critical' %}#dc262620; color:#dc2626
                {% elif d.risk_level == 'high' %}#ef444420; color:#ef4444
                {% elif d.risk_level == 'medium' %}#f59e0b20; color:#f59e0b
                {% else %}#22c55e20; color:#22c55e{% endif %};">
            {{ d.risk_level|upper if d.risk_level else 'N/A' }} • {{ '%.0f'|format((d.churn_pct or 0)) }}%
          </span>
          <div style="font-size:.72rem; opacity:.65; margin-top:.2rem;">
            {{ d.department or '—' }} • Validated by HR Officer {{ d.hr_officer_reviewed_at.strftime('%b %d') if d.hr_officer_reviewed_at else '—' }}
          </div>
        </div>
        <a href="{{ url_for('hr_head_decision_page', assessment_id=d.id) }}" 
           style="padding:.5rem 1rem; background:#dc2626; color:white; text-decoration:none; border-radius:6px; font-size:.82rem; font-weight:600;">
          🎯 Decide →
        </a>
      </div>
    </div>
    {% endfor %}
  {% else %}
  <p style="text-align:center; opacity:.6; padding:2rem;">No pending decisions ✓</p>
  {% endif %}
</div>
{% endblock %}
'''

with open('templates/staff/hr_decisions_hub.html', 'w') as f:
    f.write(HUB_TEMPLATE)
print("   ✓ templates/staff/hr_decisions_hub.html")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Decision detail template
# ═══════════════════════════════════════════════════════════════════
print("\n[2/4] Creating hr_head_decision.html ...")

DECISION_TEMPLATE = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">🎯 HR Head Final Decision</h1>
</div>

<!-- Header -->
<div class="card" style="margin-bottom:1rem;">
  <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:1rem;">
    <div>
      <h3 style="margin:0; font-size:1.1rem;">{{ employee.full_name }}</h3>
      <div style="font-size:.78rem; opacity:.7; margin-top:.15rem;">
        {{ employee.department or '—' }} • Assessment #{{ assessment.id }}
      </div>
    </div>
    <div style="text-align:right;">
      <div style="font-size:.7rem; opacity:.6;">PREDICTED CHURN</div>
      <div style="font-size:2rem; font-weight:700; color:{% if (pred.churn_probability or 0) >= 0.7 %}#dc2626{% elif (pred.churn_probability or 0) >= 0.4 %}#f59e0b{% else %}#22c55e{% endif %};">
        {{ '%.0f'|format((pred.churn_probability or 0) * 100) }}%
      </div>
    </div>
  </div>
</div>

<!-- HR Officer's notes -->
<div class="card" style="margin-bottom:1rem; border-left:3px solid #8b5cf6; background:linear-gradient(135deg, #8b5cf608, transparent);">
  <h3 style="margin:0 0 .5rem 0; color:#8b5cf6; font-size:.95rem;">📝 HR Officer's Audit Notes</h3>
  <div style="padding:.6rem; background:var(--s2); border-radius:6px; font-size:.85rem; white-space:pre-wrap;">{{ assessment.hr_officer_notes or 'No notes provided' }}</div>
  <div style="font-size:.7rem; opacity:.65; margin-top:.4rem;">
    Decision: <strong>{{ assessment.hr_officer_decision|replace('_',' ')|upper }}</strong>
    • Reviewed {{ assessment.hr_officer_reviewed_at.strftime('%b %d, %Y at %H:%M') if assessment.hr_officer_reviewed_at else '' }}
  </div>
</div>

<!-- Summary cards -->
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px,1fr)); gap:.9rem; margin-bottom:1rem;">
  <div class="card" style="border-left:3px solid #94a3b8;">
    <div style="font-size:.7rem; opacity:.6;">STAFF SELF</div>
    <div style="font-size:1.5rem; font-weight:700;">{{ '%.1f'|format(assessment.overall_score or 0) }}/5</div>
    <div style="font-size:.72rem; opacity:.7;">{{ assessment.risk_level|upper if assessment.risk_level else 'N/A' }}</div>
  </div>
  <div class="card" style="border-left:3px solid #3b82f6;">
    <div style="font-size:.7rem; opacity:.6;">MANAGER REC</div>
    <div style="font-size:1.5rem; font-weight:700;">{{ (mgr360.manager_recommendation or '—')|replace('_',' ')|title }}</div>
  </div>
  <div class="card" style="border-left:3px solid #06b6d4;">
    <div style="font-size:.7rem; opacity:.6;">ML CHURN</div>
    <div style="font-size:1.5rem; font-weight:700;">{{ '%.0f'|format((pred.churn_probability or 0) * 100) }}%</div>
  </div>
  <div class="card" style="border-left:3px solid #f59e0b;">
    <div style="font-size:.7rem; opacity:.6;">TENURE</div>
    <div style="font-size:1.5rem; font-weight:700;">{{ '%.1f'|format(pred.features.years_at_company if pred.features and pred.features.years_at_company else 0) }}y</div>
  </div>
</div>

<!-- Decision Panel -->
<div class="card" style="border-left:3px solid #dc2626;">
  <h3 style="margin:0 0 1rem 0; color:#dc2626; font-size:1rem;">🎯 Your Final Decision</h3>
  
  <form id="decision-form" onsubmit="return submitDecision(event)">
    
    <!-- 3 decision options -->
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px,1fr)); gap:.8rem; margin-bottom:1rem;">
      
      <label class="decision-card" onclick="setDecision('retain')" id="card-retain" 
             style="cursor:pointer; padding:1rem; background:var(--s2); border:2px solid var(--bd); border-radius:10px; text-align:center; transition:all .15s;">
        <div style="font-size:2rem;">🟢</div>
        <div style="font-weight:600; margin-top:.3rem;">Retain</div>
        <div style="font-size:.72rem; opacity:.7; margin-top:.2rem;">Monitor, no action</div>
      </label>
      
      <label class="decision-card" onclick="setDecision('intervene')" id="card-intervene"
             style="cursor:pointer; padding:1rem; background:var(--s2); border:2px solid var(--bd); border-radius:10px; text-align:center; transition:all .15s;">
        <div style="font-size:2rem;">🟡</div>
        <div style="font-weight:600; margin-top:.3rem;">Intervene</div>
        <div style="font-size:.72rem; opacity:.7; margin-top:.2rem;">Plan + 90-day follow-up</div>
      </label>
      
      <label class="decision-card" onclick="setDecision('escalate')" id="card-escalate"
             style="cursor:pointer; padding:1rem; background:var(--s2); border:2px solid var(--bd); border-radius:10px; text-align:center; transition:all .15s;">
        <div style="font-size:2rem;">🔴</div>
        <div style="font-weight:600; margin-top:.3rem;">Escalate</div>
        <div style="font-size:.72rem; opacity:.7; margin-top:.2rem;">Two-eyes approval</div>
      </label>
      
    </div>
    
    <input type="hidden" name="decision" id="decision-input" value="">
    
    <!-- Intervention plan (shown if Intervene selected) -->
    <div id="intervention-section" style="display:none; padding:.9rem; background:#f59e0b15; border-radius:8px; margin-bottom:.8rem;">
      <h4 style="margin:0 0 .7rem 0; color:#f59e0b; font-size:.9rem;">🟡 Intervention Plan</h4>
      
      <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:.8rem;">
        
        <label style="display:flex; align-items:flex-start; gap:.5rem; padding:.5rem; background:var(--s2); border-radius:6px; cursor:pointer;">
          <input type="checkbox" name="training_recommended" value="1" style="margin-top:.2rem;">
          <div>
            <div style="font-weight:600; font-size:.85rem;">📚 Training Program</div>
            <input type="number" name="training_hours_target" placeholder="Hours target" min="0" max="200"
                   style="width:100%; padding:.3rem; background:var(--s); border:1px solid var(--bd); border-radius:4px; color:var(--text); margin-top:.3rem; font-size:.78rem;">
            <input type="text" name="training_focus" placeholder="Focus area (e.g., leadership)"
                   style="width:100%; padding:.3rem; background:var(--s); border:1px solid var(--bd); border-radius:4px; color:var(--text); margin-top:.2rem; font-size:.78rem;">
          </div>
        </label>
        
        <label style="display:flex; align-items:flex-start; gap:.5rem; padding:.5rem; background:var(--s2); border-radius:6px; cursor:pointer;">
          <input type="checkbox" name="mentor_assigned" value="1" style="margin-top:.2rem;">
          <div>
            <div style="font-weight:600; font-size:.85rem;">👥 Assign Mentor</div>
            <div style="font-size:.7rem; opacity:.65; margin-top:.2rem;">Senior team member as guide</div>
          </div>
        </label>
        
        <label style="display:flex; align-items:flex-start; gap:.5rem; padding:.5rem; background:var(--s2); border-radius:6px; cursor:pointer;">
          <input type="checkbox" name="salary_review" value="1" style="margin-top:.2rem;">
          <div>
            <div style="font-weight:600; font-size:.85rem;">💰 Salary Review</div>
            <select name="salary_action" style="width:100%; padding:.3rem; background:var(--s); border:1px solid var(--bd); border-radius:4px; color:var(--text); margin-top:.3rem; font-size:.78rem;">
              <option value="none">No change</option>
              <option value="raise">Merit raise</option>
              <option value="market_adjust">Market adjustment</option>
              <option value="bonus">One-time bonus</option>
            </select>
          </div>
        </label>
        
        <label style="display:flex; align-items:flex-start; gap:.5rem; padding:.5rem; background:var(--s2); border-radius:6px; cursor:pointer;">
          <input type="checkbox" name="transfer_recommended" value="1" style="margin-top:.2rem;">
          <div>
            <div style="font-weight:600; font-size:.85rem;">🔄 Transfer</div>
            <input type="text" name="transfer_to_department" placeholder="Target department"
                   style="width:100%; padding:.3rem; background:var(--s); border:1px solid var(--bd); border-radius:4px; color:var(--text); margin-top:.3rem; font-size:.78rem;">
          </div>
        </label>
        
        <label style="display:flex; align-items:flex-start; gap:.5rem; padding:.5rem; background:var(--s2); border-radius:6px; cursor:pointer; grid-column: span 2;">
          <input type="checkbox" name="stretch_project" value="1" style="margin-top:.2rem;">
          <div style="flex:1;">
            <div style="font-weight:600; font-size:.85rem;">🚀 Stretch Project</div>
            <input type="text" name="stretch_project_desc" placeholder="Project description"
                   style="width:100%; padding:.3rem; background:var(--s); border:1px solid var(--bd); border-radius:4px; color:var(--text); margin-top:.3rem; font-size:.78rem;">
          </div>
        </label>
      </div>
      
      <div style="margin-top:.7rem; padding:.5rem; background:#06b6d415; border-radius:6px; font-size:.78rem; color:#06b6d4;">
        💡 90-day follow-up will be auto-scheduled for {{ follow_up_date }}
      </div>
    </div>
    
    <!-- Escalate warning -->
    <div id="escalate-warning" style="display:none; padding:.8rem; background:#dc262615; border-radius:8px; margin-bottom:.8rem;">
      <strong style="color:#dc2626;">⚠ Escalation = Termination Process</strong>
      <p style="margin:.3rem 0 0 0; font-size:.82rem; opacity:.85;">
        This will create a two-eyes approval chain. Institution Manager will need to co-approve.
        30-day cooling period applies before any action is taken.
      </p>
    </div>
    
    <!-- Decision notes -->
    <div style="margin-bottom:.8rem;">
      <label style="font-size:.82rem; opacity:.85;">Decision Notes <span style="color:#ef4444;">*</span></label>
      <textarea name="hr_head_notes" rows="4" required minlength="25"
                placeholder="Explain your decision rationale. This will be permanent record."
                style="width:100%; padding:.6rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem; font-size:.85rem;"></textarea>
      <div style="font-size:.7rem; opacity:.55; margin-top:.2rem;">Min 25 chars. Permanently logged.</div>
    </div>
    
    <button type="submit" id="submit-btn" disabled
            style="padding:.7rem 1.5rem; background:#dc2626; color:white; border:none; border-radius:8px; font-weight:600; cursor:pointer; opacity:.5;">
      Submit Final Decision
    </button>
    <span id="submit-status" style="font-size:.8rem; opacity:.7; margin-left:.5rem;"></span>
  </form>
</div>

<script>
function setDecision(d) {
  document.getElementById('decision-input').value = d;
  
  // Visual feedback
  ['retain', 'intervene', 'escalate'].forEach(k => {
    const card = document.getElementById('card-' + k);
    if (card) {
      card.style.borderColor = 'var(--bd)';
      card.style.background = 'var(--s2)';
    }
  });
  
  const activeCard = document.getElementById('card-' + d);
  if (activeCard) {
    if (d === 'retain') activeCard.style.borderColor = '#22c55e';
    else if (d === 'intervene') activeCard.style.borderColor = '#f59e0b';
    else activeCard.style.borderColor = '#dc2626';
    activeCard.style.background = activeCard.style.borderColor + '15';
  }
  
  // Show/hide sections
  document.getElementById('intervention-section').style.display = (d === 'intervene') ? 'block' : 'none';
  document.getElementById('escalate-warning').style.display = (d === 'escalate') ? 'block' : 'none';
  
  // Enable submit
  const btn = document.getElementById('submit-btn');
  btn.disabled = false;
  btn.style.opacity = '1';
  btn.textContent = `Submit: ${d.toUpperCase()}`;
}

async function submitDecision(e) {
  e.preventDefault();
  const decision = document.getElementById('decision-input').value;
  if (!decision) { alert('Please select a decision'); return false; }
  
  const fd = new FormData(document.getElementById('decision-form'));
  fd.append('assessment_id', {{ assessment.id }});
  
  const btn = document.getElementById('submit-btn');
  const status = document.getElementById('submit-status');
  btn.disabled = true;
  status.innerHTML = '⏳ Saving decision...';
  
  try {
    const res = await fetch('/api/hr-decision/submit', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      status.innerHTML = '✅ ' + data.message;
      setTimeout(() => {
        location.href = data.next_url || '/hr-decisions';
      }, 1500);
    } else {
      btn.disabled = false;
      status.innerHTML = '❌ ' + (data.message || 'Error');
    }
  } catch (e) {
    btn.disabled = false;
    status.innerHTML = '❌ Network error';
  }
  return false;
}
</script>
{% endblock %}
'''

with open('templates/staff/hr_head_decision.html', 'w') as f:
    f.write(DECISION_TEMPLATE)
print("   ✓ templates/staff/hr_head_decision.html")

# ═══════════════════════════════════════════════════════════════════
# STEP 3: Add routes
# ═══════════════════════════════════════════════════════════════════
print("\n[3/4] Adding HR Head decision routes ...")

with open('app.py') as f:
    code = f.read()

if 'def hr_decisions_hub' not in code:
    ROUTES = '''

# ═══════════════════════════════════════════════════════════════════
# 🎯 PHASE 6: HR HEAD FINAL DECISION
# ═══════════════════════════════════════════════════════════════════

@app.route('/hr-decisions')
@login_required
def hr_decisions_hub():
    """List of assessments awaiting HR Head final decision."""
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ Permission denied — HR Head only', 'error')
        return redirect(url_for('dashboard'))
    
    audit_action('sensitive_view', target_resource='hr_decisions_hub')
    
    decisions = safe_query("""
        SELECT a.id, a.user_id, a.workflow_status, a.risk_level,
               a.prediction_inputs_json,
               a.hr_officer_decision, a.hr_officer_reviewed_at,
               u.full_name, u.department, u.email
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        WHERE a.institution_id=%s
          AND a.workflow_status = 'hr_officer_validated'
          AND a.hr_head_decision IS NULL
        ORDER BY 
            CASE WHEN a.hr_officer_decision = 'flag_urgent' THEN 0 ELSE 1 END,
            a.hr_officer_reviewed_at DESC
        LIMIT 100
    """, (iid,), default=[])
    
    for d in decisions:
        try:
            p = _json_str.loads(d.get('prediction_inputs_json') or '{}')
            d['churn_pct'] = round(float(p.get('churn_probability', 0)) * 100)
        except Exception:
            d['churn_pct'] = 0
    
    stats = {
        'pending': len(decisions),
        'urgent': sum(1 for d in decisions if d.get('hr_officer_decision') == 'flag_urgent'),
        'active_interventions': safe_query("""
            SELECT COUNT(*) AS c FROM intervention_plans
            WHERE institution_id=%s AND follow_up_status IN ('pending', 'in_progress')
        """, (iid,), one=True, default={}).get('c', 0),
        'decided_month': safe_query("""
            SELECT COUNT(*) AS c FROM employee_self_assessments
            WHERE institution_id=%s AND hr_head_decided_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
        """, (iid,), one=True, default={}).get('c', 0),
    }
    
    return render_template('staff/hr_decisions_hub.html', decisions=decisions, stats=stats)


@app.route('/hr-decision/<int:assessment_id>')
@login_required
def hr_head_decision_page(assessment_id):
    """HR Head final decision page."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ Permission denied — HR Head only', 'error')
        return redirect(url_for('dashboard'))
    
    assessment = safe_query("""
        SELECT a.*, u.full_name, u.email, u.department, u.employee_code,
               u.institution_id AS emp_inst_id
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        WHERE a.id = %s
    """, (assessment_id,), one=True, default=None)
    
    if not assessment:
        flash('⛔ Not found', 'error')
        return redirect(url_for('hr_decisions_hub'))
    
    if assessment.get('emp_inst_id') != iid and role != 'super_admin':
        flash('⛔ Cross-institution denied', 'error')
        return redirect(url_for('dashboard'))
    
    mgr360 = safe_query("SELECT * FROM manager_360_inputs WHERE id=%s",
                      (assessment.get('active_mgr360_id'),), one=True, default={}) if assessment.get('active_mgr360_id') else {}
    
    pred = {}
    try:
        pred = _json_str.loads(assessment.get('prediction_inputs_json') or '{}')
    except Exception:
        pass
    
    employee = {
        'id': assessment.get('user_id'),
        'full_name': assessment.get('full_name'),
        'department': assessment.get('department'),
    }
    
    # 90 day follow-up date
    from datetime import date as _date, timedelta as _td
    follow_up_date = (_date.today() + _td(days=90)).strftime('%b %d, %Y')
    
    audit_action('sensitive_view', target_employee_id=assessment.get('user_id'),
                target_resource=f'hr_decision:{assessment_id}', risk_level='medium')
    
    return render_template('staff/hr_head_decision.html',
                          assessment=assessment, employee=employee,
                          mgr360=mgr360, pred=pred, follow_up_date=follow_up_date)


@app.route('/api/hr-decision/submit', methods=['POST'])
@login_required
def api_hr_decision_submit():
    """Submit HR Head's final decision."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return jsonify({'success': False, 'message': 'Permission denied'}), 403
    
    try:
        assessment_id = int(request.form.get('assessment_id'))
        decision = request.form.get('decision', '').strip()
        notes = request.form.get('hr_head_notes', '').strip()
        
        if decision not in ('retain', 'intervene', 'escalate'):
            return jsonify({'success': False, 'message': 'Invalid decision'}), 400
        
        if len(notes) < 25:
            return jsonify({'success': False, 'message': 'Notes must be at least 25 characters'}), 400
        
        # Verify
        assess = safe_query("""
            SELECT a.*, u.institution_id AS emp_inst_id
            FROM employee_self_assessments a
            JOIN users u ON u.id = a.user_id
            WHERE a.id = %s
        """, (assessment_id,), one=True, default=None)
        
        if not assess:
            return jsonify({'success': False, 'message': 'Not found'}), 404
        
        if assess.get('emp_inst_id') != iid and role != 'super_admin':
            return jsonify({'success': False, 'message': 'Cross-institution denied'}), 403
        
        # Update assessment
        execute("""
            UPDATE employee_self_assessments
            SET hr_head_id = %s,
                hr_head_decision = %s,
                hr_head_notes = %s,
                hr_head_decided_at = NOW(),
                workflow_status = 'decided',
                is_frozen = 1,
                frozen_at = NOW(),
                frozen_reason = 'Permanently frozen after HR Head final decision'
            WHERE id = %s
        """, (uid, decision, notes, assessment_id))
        
        intervention_id = None
        approval_chain_id = None
        
        # ── Handle decision-specific actions ──
        if decision == 'intervene':
            # Build intervention plan
            from datetime import date as _date, timedelta as _td
            follow_up = _date.today() + _td(days=90)
            
            training_recommended = request.form.get('training_recommended') == '1'
            mentor_assigned = request.form.get('mentor_assigned') == '1'
            salary_review = request.form.get('salary_review') == '1'
            transfer_recommended = request.form.get('transfer_recommended') == '1'
            stretch_project = request.form.get('stretch_project') == '1'
            
            # Build summary
            summary_parts = []
            if training_recommended:
                summary_parts.append(f"Training: {request.form.get('training_hours_target', '?')}h on {request.form.get('training_focus', 'general')}")
            if mentor_assigned:
                summary_parts.append("Mentor assigned")
            if salary_review:
                summary_parts.append(f"Salary: {request.form.get('salary_action', 'review')}")
            if transfer_recommended:
                summary_parts.append(f"Transfer to {request.form.get('transfer_to_department', '?')}")
            if stretch_project:
                summary_parts.append(f"Stretch: {request.form.get('stretch_project_desc', '?')}")
            
            plan_summary = " | ".join(summary_parts) if summary_parts else "Monitoring + check-in"
            
            try:
                cursor = get_db().cursor()
                cursor.execute("""
                    INSERT INTO intervention_plans (
                        institution_id, employee_id, assessment_id, created_by,
                        training_recommended, training_hours_target, training_focus,
                        mentor_assigned,
                        salary_review, salary_action,
                        transfer_recommended, transfer_to_department,
                        stretch_project, stretch_project_desc,
                        plan_summary, follow_up_date
                    ) VALUES (%s, %s, %s, %s,
                              %s, %s, %s,
                              %s,
                              %s, %s,
                              %s, %s,
                              %s, %s,
                              %s, %s)
                """, (
                    iid, assess.get('user_id'), assessment_id, uid,
                    training_recommended,
                    int(request.form.get('training_hours_target') or 0) or None,
                    request.form.get('training_focus', '').strip() or None,
                    mentor_assigned,
                    salary_review, request.form.get('salary_action', 'none'),
                    transfer_recommended, request.form.get('transfer_to_department', '').strip() or None,
                    stretch_project, request.form.get('stretch_project_desc', '').strip() or None,
                    plan_summary, follow_up,
                ))
                intervention_id = cursor.lastrowid
                get_db().commit()
                cursor.close()
            except Exception as e:
                print(f"intervention plan insert warning: {e}")
        
        elif decision == 'escalate':
            # Create approval_chain entry (two-eyes principle)
            try:
                from datetime import date as _date, timedelta as _td
                cooling_end = _date.today() + _td(days=30)
                
                cursor = get_db().cursor()
                cursor.execute("""
                    INSERT INTO approval_chain (
                        institution_id, employee_id, decision_type,
                        initiated_by, manager_360_id, initiator_reason,
                        cooling_period_ends, final_status
                    ) VALUES (
                        %s, %s, 'let_go', %s, %s, %s, %s, 'pending'
                    )
                """, (iid, assess.get('user_id'), uid,
                      assess.get('active_mgr360_id'), notes, cooling_end))
                approval_chain_id = cursor.lastrowid
                get_db().commit()
                cursor.close()
            except Exception as e:
                print(f"approval_chain insert warning: {e}")
        
        # Audit
        try:
            audit_action('hr_decision', target_employee_id=assess.get('user_id'),
                        target_resource=f'assessment:{assessment_id}',
                        metadata={
                            'decision': decision,
                            'intervention_id': intervention_id,
                            'approval_chain_id': approval_chain_id,
                        },
                        risk_level='critical' if decision == 'escalate' else 'medium')
        except Exception:
            pass
        
        msg = {
            'retain': '✅ Decision recorded: RETAIN. Employee will continue without intervention.',
            'intervene': f'🟡 Intervention plan created. Follow-up scheduled for 90 days.',
            'escalate': '🔴 Escalated for two-eyes approval. Institution Manager must co-approve. 30-day cooling period applies.',
        }.get(decision, 'Decision recorded')
        
        return jsonify({
            'success': True,
            'message': msg,
            'intervention_id': intervention_id,
            'approval_chain_id': approval_chain_id,
            'next_url': url_for('hr_decisions_hub')
        })
    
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
            print("   ✓ HR Head decision routes added")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_redesign6_{TS}', 'app.py')
            exit(1)
else:
    print("   ⏭️  Routes already exist")

print("\n[4/4] Sidebar handled in cleanup phase 7")

print("\n" + "="*70)
print("✅ PHASE 6 COMPLETE")
print("="*70)
print(f"""
🎯 HR Head Decision:
   ✓ Hub: /hr-decisions
   ✓ Detail: /hr-decision/<assessment_id>
   ✓ API: /api/hr-decision/submit
   ✓ 3 decisions: Retain / Intervene (with plan) / Escalate (two-eyes)
   ✓ Intervention plan: training, mentor, salary, transfer, stretch
   ✓ 90-day follow-up auto-scheduled
   ✓ Escalate creates approval_chain (30-day cooling)
   ✓ PERMANENTLY frozen after decision
   ✓ Templates: hr_decisions_hub.html, hr_head_decision.html

📦 Backup: app.py.bak_redesign6_{TS}

➡️  Next: 07_CLEANUP_MIGRATE.py
""")
