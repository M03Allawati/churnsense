"""
═══════════════════════════════════════════════════════════════════════
PHASE 5: HR OFFICER AUDIT
═══════════════════════════════════════════════════════════════════════
Route: /hr-audit/<assessment_id>
  Read-only full report covering:
    - Self-assessment (7 dimensions + scores)
    - Manager 360 (ratings + recommendations + dimension gaps)
    - Prediction inputs (auto + manual + overrides)
    - Churn % + top drivers
    - Bias flags + anomaly scores
    - Cross-validation results
  
  HR Officer can:
    ✅ Validate → forwards to HR Head
    🔄 Send Back → returns to Dept Head with reason
    ⚠️ Flag Urgent → priority for HR Head

  + Hub page: /hr-audits (list pending audits)
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🔍 PHASE 5: HR Officer Audit")
print("="*70)

shutil.copy('app.py', f'app.py.bak_redesign5_{TS}')
print(f"📦 Backup: app.py.bak_redesign5_{TS}")

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Hub template (list of pending audits)
# ═══════════════════════════════════════════════════════════════════
print("\n[1/4] Creating hr_audits_hub.html ...")

HUB_TEMPLATE = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">🔍 HR Audits</h1>
</div>

<div style="background:linear-gradient(135deg, #8b5cf615, transparent); border:1px solid #8b5cf640; border-radius:14px; padding:1.2rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .3rem 0; color:#8b5cf6;">HR Officer Validation Queue</h3>
  <p style="margin:0; opacity:.85; font-size:.85rem;">
    Audit ML predictions for accuracy, fairness, and completeness. Validate ✓, Send Back 🔄, or Flag Urgent ⚠.
  </p>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  <div class="card" style="border-left:4px solid #f59e0b;">
    <div style="font-size:.7rem; opacity:.6;">PENDING AUDIT</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem;">{{ stats.pending }}</div>
  </div>
  <div class="card" style="border-left:4px solid #ef4444;">
    <div style="font-size:.7rem; opacity:.6;">HIGH RISK</div>
    <div style="font-size:1.8rem; font-weight:700; color:#ef4444; margin-top:.3rem;">{{ stats.high_risk }}</div>
  </div>
  <div class="card" style="border-left:4px solid #dc2626;">
    <div style="font-size:.7rem; opacity:.6;">LET_GO REC</div>
    <div style="font-size:1.8rem; font-weight:700; color:#dc2626; margin-top:.3rem;">{{ stats.let_go }}</div>
  </div>
  <div class="card" style="border-left:4px solid #22c55e;">
    <div style="font-size:.7rem; opacity:.6;">VALIDATED THIS WEEK</div>
    <div style="font-size:1.8rem; font-weight:700; color:#22c55e; margin-top:.3rem;">{{ stats.validated_week }}</div>
  </div>
</div>

<div class="card">
  <h3 style="margin:0 0 .8rem 0; font-size:.95rem;">📋 Pending Audits</h3>
  
  {% if audits %}
    {% for a in audits %}
    <div style="padding:.7rem; margin:.4rem 0; background:var(--s2); border-radius:8px; border-left:3px solid {% if a.risk_level == 'critical' %}#dc2626{% elif a.risk_level == 'high' %}#ef4444{% elif a.risk_level == 'medium' %}#f59e0b{% else %}#22c55e{% endif %};">
      <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:.7rem; align-items:flex-start;">
        <div style="flex:1; min-width:220px;">
          <strong style="font-size:.9rem;">{{ a.full_name }}</strong>
          <span style="margin-left:.5rem; padding:.15rem .5rem; border-radius:99px; font-size:.7rem; font-weight:600;
                background:{% if a.risk_level == 'critical' %}#dc262620; color:#dc2626
                {% elif a.risk_level == 'high' %}#ef444420; color:#ef4444
                {% elif a.risk_level == 'medium' %}#f59e0b20; color:#f59e0b
                {% else %}#22c55e20; color:#22c55e{% endif %};">
            {{ a.risk_level|upper if a.risk_level else 'N/A' }} • {{ '%.0f'|format((a.churn_pct or 0)) }}%
          </span>
          {% if a.has_overrides %}
          <span style="margin-left:.3rem; padding:.15rem .5rem; border-radius:99px; font-size:.7rem; background:#f59e0b20; color:#f59e0b;">⚠ overrides</span>
          {% endif %}
          {% if a.manager_rec == 'let_go' %}
          <span style="margin-left:.3rem; padding:.15rem .5rem; border-radius:99px; font-size:.7rem; font-weight:600; background:#dc262620; color:#dc2626;">🔴 LET_GO</span>
          {% endif %}
          <div style="font-size:.72rem; opacity:.6; margin-top:.2rem;">
            {{ a.department or '—' }} • Predicted {{ a.prediction_locked_at.strftime('%b %d, %H:%M') if a.prediction_locked_at else '—' }}
          </div>
        </div>
        <a href="{{ url_for('hr_officer_audit_page', assessment_id=a.id) }}" 
           style="padding:.5rem 1rem; background:#8b5cf6; color:white; text-decoration:none; border-radius:6px; font-size:.82rem; font-weight:600;">
          🔍 Audit →
        </a>
      </div>
    </div>
    {% endfor %}
  {% else %}
  <p style="text-align:center; opacity:.6; padding:2rem;">No pending audits ✓</p>
  {% endif %}
</div>
{% endblock %}
'''

with open('templates/staff/hr_audits_hub.html', 'w') as f:
    f.write(HUB_TEMPLATE)
print("   ✓ templates/staff/hr_audits_hub.html")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Audit detail template
# ═══════════════════════════════════════════════════════════════════
print("\n[2/4] Creating hr_audit_detail.html ...")

DETAIL_TEMPLATE = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">🔍 HR Officer Audit</h1>
</div>

<!-- Employee header -->
<div class="card" style="margin-bottom:1rem;">
  <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:1rem;">
    <div>
      <h3 style="margin:0; font-size:1.1rem;">{{ employee.full_name }}</h3>
      <div style="font-size:.78rem; opacity:.7; margin-top:.15rem;">
        {{ employee.department or '—' }} • Assessment #{{ assessment.id }}
      </div>
    </div>
    <div style="text-align:right;">
      <div style="font-size:.7rem; opacity:.6;">PREDICTED CHURN RISK</div>
      <div style="font-size:2rem; font-weight:700; color:{% if pred.churn_probability and pred.churn_probability >= 0.75 %}#dc2626{% elif pred.churn_probability and pred.churn_probability >= 0.5 %}#ef4444{% elif pred.churn_probability and pred.churn_probability >= 0.3 %}#f59e0b{% else %}#22c55e{% endif %};">
        {{ '%.0f'|format((pred.churn_probability or 0) * 100) }}%
      </div>
      <span style="padding:.2rem .6rem; border-radius:99px; font-size:.72rem; font-weight:600;
            background:{% if pred.risk_level == 'critical' %}#dc262620; color:#dc2626
            {% elif pred.risk_level == 'high' %}#ef444420; color:#ef4444
            {% elif pred.risk_level == 'medium' %}#f59e0b20; color:#f59e0b
            {% else %}#22c55e20; color:#22c55e{% endif %};">{{ pred.risk_level|upper if pred.risk_level else 'N/A' }}</span>
    </div>
  </div>
</div>

<!-- Audit alerts -->
{% if alerts %}
<div class="card" style="margin-bottom:1rem; border-left:3px solid #ef4444;">
  <h3 style="margin:0 0 .6rem 0; color:#ef4444; font-size:.95rem;">⚠ Audit Alerts</h3>
  {% for alert in alerts %}
  <div style="padding:.4rem; margin:.2rem 0; background:#ef444410; border-radius:6px; font-size:.82rem;">
    <strong>{{ alert.title }}</strong> — {{ alert.detail }}
  </div>
  {% endfor %}
</div>
{% endif %}

<!-- Three columns: Staff | Manager | Prediction -->
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(240px,1fr)); gap:1rem; margin-bottom:1rem;">

  <!-- Staff column -->
  <div class="card" style="border-left:3px solid #94a3b8;">
    <h3 style="margin:0 0 .6rem 0; font-size:.9rem;">👤 Staff Self-Assessment</h3>
    <table style="width:100%; font-size:.78rem;">
      {% for dim in dimensions %}
      <tr><td style="padding:.2rem 0;">{{ dim.label }}</td><td style="text-align:right; font-weight:600; color:{% if dim.staff_score >= 4 %}#22c55e{% elif dim.staff_score >= 3 %}#f59e0b{% else %}#ef4444{% endif %};">{{ '%.1f'|format(dim.staff_score) }}/5</td></tr>
      {% endfor %}
    </table>
    <div style="margin-top:.5rem; padding-top:.5rem; border-top:1px dashed var(--bd); font-size:.75rem;">
      Overall: <strong>{{ '%.2f'|format(assessment.overall_score or 0) }}/5</strong> ({{ assessment.risk_level }})
    </div>
  </div>

  <!-- Manager column -->
  <div class="card" style="border-left:3px solid #3b82f6;">
    <h3 style="margin:0 0 .6rem 0; font-size:.9rem;">👔 Manager 360 Rating</h3>
    <table style="width:100%; font-size:.78rem;">
      {% for dim in dimensions %}
      <tr>
        <td style="padding:.2rem 0;">{{ dim.label }}</td>
        <td style="text-align:right; font-weight:600;">
          {% if dim.mgr_score %}
          <span style="color:{% if dim.mgr_score >= 4 %}#22c55e{% elif dim.mgr_score >= 3 %}#f59e0b{% else %}#ef4444{% endif %};">{{ dim.mgr_score }}/5</span>
          {% if dim.gap > 2 %}<span style="color:#ef4444; font-size:.68rem;">⚠ gap {{ '%.1f'|format(dim.gap) }}</span>{% endif %}
          {% else %}—{% endif %}
        </td>
      </tr>
      {% endfor %}
    </table>
    <div style="margin-top:.5rem; padding-top:.5rem; border-top:1px dashed var(--bd); font-size:.75rem;">
      Recommendation: <strong style="color:{% if mgr360.manager_recommendation == 'let_go' %}#dc2626{% elif mgr360.manager_recommendation == 'high_risk' %}#ef4444{% else %}var(--text){% endif %};">{{ mgr360.manager_recommendation|replace('_',' ')|upper }}</strong>
    </div>
  </div>

  <!-- ML Prediction column -->
  <div class="card" style="border-left:3px solid #06b6d4;">
    <h3 style="margin:0 0 .6rem 0; font-size:.9rem;">🤖 ML Prediction</h3>
    <div style="text-align:center; padding:.4rem 0;">
      <div style="font-size:2.2rem; font-weight:700; color:{% if pred.churn_probability and pred.churn_probability >= 0.7 %}#ef4444{% elif pred.churn_probability and pred.churn_probability >= 0.4 %}#f59e0b{% else %}#22c55e{% endif %};">
        {{ '%.0f'|format((pred.churn_probability or 0) * 100) }}%
      </div>
      <div style="font-size:.7rem; opacity:.6;">Churn Probability</div>
    </div>
    
    {% if pred.top_drivers %}
    <div style="margin-top:.4rem; padding-top:.5rem; border-top:1px dashed var(--bd);">
      <div style="font-size:.7rem; opacity:.7; margin-bottom:.3rem;">TOP DRIVERS:</div>
      {% for d in pred.top_drivers[:3] %}
      <div style="font-size:.72rem; margin:.15rem 0;">
        <strong>{{ d.feature|replace('_',' ')|title }}</strong>: {{ d.value }}
      </div>
      {% endfor %}
    </div>
    {% endif %}
  </div>
</div>

<!-- Prediction inputs (auto + manual) -->
<div class="card" style="margin-bottom:1rem;">
  <h3 style="margin:0 0 .6rem 0; font-size:.95rem;">📋 Prediction Inputs</h3>
  
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px,1fr)); gap:.5rem; font-size:.78rem;">
    {% for key, val in (pred.features or {}).items() %}
    <div style="padding:.4rem .6rem; background:var(--s2); border-radius:6px;">
      <div style="font-size:.65rem; opacity:.6; text-transform:uppercase;">{{ key|replace('_',' ') }}</div>
      <div style="font-weight:600;">{{ val }}</div>
      {% if pred.overrides and key in pred.overrides %}
      <div style="font-size:.65rem; color:#f59e0b; margin-top:.15rem;">⚠ Override: {{ pred.overrides[key][:60] }}</div>
      {% endif %}
    </div>
    {% endfor %}
  </div>
  
  {% if pred.risk_factors_notes %}
  <div style="margin-top:.7rem; padding:.6rem; background:#f59e0b15; border-radius:6px; font-size:.8rem;">
    <strong>Risk Factors Notes:</strong> {{ pred.risk_factors_notes }}
  </div>
  {% endif %}
</div>

<!-- HR Officer Action Panel -->
<div class="card" style="border-left:3px solid #8b5cf6;">
  <h3 style="margin:0 0 .8rem 0; color:#8b5cf6; font-size:1rem;">🎯 Your Audit Decision</h3>
  
  <form id="audit-form" onsubmit="return submitAudit(event)">
    
    <div style="margin-bottom:.8rem;">
      <label style="font-size:.8rem; opacity:.8;">Validation Notes <span style="color:#ef4444;">*</span></label>
      <textarea name="hr_officer_notes" rows="4" required minlength="20"
                placeholder="Audit findings: Is the data complete? Are ratings consistent? Any bias? What does the prediction suggest?"
                style="width:100%; padding:.6rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem; font-size:.85rem;"></textarea>
      <div style="font-size:.7rem; opacity:.55; margin-top:.2rem;">Min 20 chars. Visible to HR Head only.</div>
    </div>
    
    <!-- Decision buttons -->
    <div style="display:flex; gap:.6rem; flex-wrap:wrap;">
      <button type="button" onclick="setDecision('validate')" id="btn-validate"
              style="flex:1; min-width:140px; padding:.7rem 1rem; background:#22c55e; color:white; border:none; border-radius:8px; font-weight:600; cursor:pointer;">
        ✅ Validate → HR Head
      </button>
      <button type="button" onclick="setDecision('flag_urgent')" id="btn-flag"
              style="flex:1; min-width:140px; padding:.7rem 1rem; background:#f59e0b; color:white; border:none; border-radius:8px; font-weight:600; cursor:pointer;">
        ⚠️ Flag Urgent
      </button>
      <button type="button" onclick="setDecision('send_back')" id="btn-send-back"
              style="flex:1; min-width:140px; padding:.7rem 1rem; background:#ef4444; color:white; border:none; border-radius:8px; font-weight:600; cursor:pointer;">
        🔄 Send Back to Dept
      </button>
    </div>
    
    <!-- Send back reason (only shown when send_back) -->
    <div id="send-back-reason-section" style="display:none; margin-top:.7rem; padding:.7rem; background:#ef444410; border-radius:6px;">
      <label style="font-size:.78rem; opacity:.85;">Reason for Sending Back <span style="color:#ef4444;">*</span></label>
      <textarea name="send_back_reason" rows="3" minlength="15"
                placeholder="What needs to be fixed by the Dept Head?"
                style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem; font-size:.82rem;"></textarea>
    </div>
    
    <input type="hidden" name="decision" id="decision-input" value="">
    
    <div style="margin-top:.7rem;">
      <button type="submit" id="submit-btn" disabled
              style="padding:.55rem 1.2rem; background:#8b5cf6; color:white; border:none; border-radius:6px; font-size:.85rem; font-weight:600; cursor:pointer; opacity:.5;">
        Submit Audit
      </button>
      <span id="submit-status" style="font-size:.78rem; opacity:.7; margin-left:.5rem;"></span>
    </div>
  </form>
</div>

<script>
function setDecision(d) {
  document.getElementById('decision-input').value = d;
  
  // Visual feedback
  ['validate', 'flag_urgent', 'send_back'].forEach(k => {
    const btn = document.getElementById('btn-' + (k === 'flag_urgent' ? 'flag' : k.replace('_', '-')));
    if (btn) btn.style.opacity = '0.5';
  });
  
  const activeBtn = document.getElementById('btn-' + (d === 'flag_urgent' ? 'flag' : d.replace('_', '-')));
  if (activeBtn) activeBtn.style.opacity = '1';
  
  // Show/hide send-back reason
  document.getElementById('send-back-reason-section').style.display = (d === 'send_back') ? 'block' : 'none';
  const reasonField = document.querySelector('[name="send_back_reason"]');
  if (reasonField) reasonField.required = (d === 'send_back');
  
  // Enable submit
  const submitBtn = document.getElementById('submit-btn');
  submitBtn.disabled = false;
  submitBtn.style.opacity = '1';
  submitBtn.textContent = `Submit: ${d.replace('_', ' ').toUpperCase()}`;
}

async function submitAudit(e) {
  e.preventDefault();
  const decision = document.getElementById('decision-input').value;
  if (!decision) {
    alert('Please select a decision');
    return false;
  }
  
  const form = document.getElementById('audit-form');
  const fd = new FormData(form);
  fd.append('assessment_id', {{ assessment.id }});
  
  const btn = document.getElementById('submit-btn');
  const status = document.getElementById('submit-status');
  btn.disabled = true;
  status.innerHTML = '⏳ Submitting...';
  
  try {
    const res = await fetch('/api/hr-audit/submit', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      status.innerHTML = '✅ ' + data.message;
      setTimeout(() => {
        location.href = data.next_url || '/hr-audits';
      }, 1000);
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

with open('templates/staff/hr_audit_detail.html', 'w') as f:
    f.write(DETAIL_TEMPLATE)
print("   ✓ templates/staff/hr_audit_detail.html")

# ═══════════════════════════════════════════════════════════════════
# STEP 3: Add routes
# ═══════════════════════════════════════════════════════════════════
print("\n[3/4] Adding HR Officer audit routes ...")

with open('app.py') as f:
    code = f.read()

if 'def hr_audits_hub' not in code:
    ROUTES = '''

# ═══════════════════════════════════════════════════════════════════
# 🔍 PHASE 5: HR OFFICER AUDIT
# ═══════════════════════════════════════════════════════════════════

@app.route('/hr-audits')
@login_required
def hr_audits_hub():
    """List pending HR audits."""
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ Permission denied', 'error')
        return redirect(url_for('dashboard'))
    
    audit_action('sensitive_view', target_resource='hr_audits_hub')
    
    # Fetch predicted assessments awaiting validation
    audits = safe_query("""
        SELECT a.id, a.user_id, a.workflow_status, a.risk_level, a.prediction_locked_at,
               a.prediction_inputs_json,
               u.full_name, u.department, u.email,
               m.manager_recommendation AS manager_rec
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        LEFT JOIN manager_360_inputs m ON m.id = a.active_mgr360_id
        WHERE a.institution_id=%s
          AND a.workflow_status = 'predicted'
          AND (a.hr_officer_decision IS NULL OR a.hr_officer_decision = 'send_back')
        ORDER BY a.prediction_locked_at DESC
        LIMIT 100
    """, (iid,), default=[])
    
    # Parse JSON + extract churn_pct
    for a in audits:
        try:
            pred_data = _json_str.loads(a.get('prediction_inputs_json') or '{}')
            a['churn_pct'] = round(float(pred_data.get('churn_probability', 0)) * 100)
            a['has_overrides'] = bool(pred_data.get('overrides'))
        except Exception:
            a['churn_pct'] = 0
            a['has_overrides'] = False
    
    stats = {
        'pending': len(audits),
        'high_risk': sum(1 for a in audits if a.get('risk_level') in ('high', 'critical')),
        'let_go': sum(1 for a in audits if a.get('manager_rec') == 'let_go'),
        'validated_week': safe_query("""
            SELECT COUNT(*) AS c FROM employee_self_assessments
            WHERE institution_id=%s AND hr_officer_decision='validate'
              AND hr_officer_reviewed_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
        """, (iid,), one=True, default={}).get('c', 0)
    }
    
    return render_template('staff/hr_audits_hub.html', audits=audits, stats=stats)


@app.route('/hr-audit/<int:assessment_id>')
@login_required
def hr_officer_audit_page(assessment_id):
    """HR Officer audit detail page."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ Permission denied', 'error')
        return redirect(url_for('dashboard'))
    
    # Fetch full data
    assessment = safe_query("""
        SELECT a.*, u.full_name, u.email, u.department, u.employee_code,
               u.institution_id AS emp_inst_id
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        WHERE a.id = %s
    """, (assessment_id,), one=True, default=None)
    
    if not assessment:
        flash('⛔ Not found', 'error')
        return redirect(url_for('hr_audits_hub'))
    
    if assessment.get('emp_inst_id') != iid and role != 'super_admin':
        flash('⛔ Cross-institution denied', 'error')
        return redirect(url_for('dashboard'))
    
    # Fetch active manager 360
    mgr360 = safe_query("""
        SELECT * FROM manager_360_inputs WHERE id = %s
    """, (assessment.get('active_mgr360_id'),), one=True, default={}) if assessment.get('active_mgr360_id') else {}
    
    # Parse prediction JSON
    pred = {}
    try:
        pred = _json_str.loads(assessment.get('prediction_inputs_json') or '{}')
    except Exception:
        pass
    
    # Build dimensions comparison
    employee = {
        'id': assessment.get('user_id'),
        'full_name': assessment.get('full_name'),
        'department': assessment.get('department'),
    }
    
    dimensions = []
    for d in DIMENSION_MAP:
        staff_s = float(assessment.get(d['staff_col']) or 3)
        mgr_s = mgr360.get(d['mgr_col']) if mgr360 else None
        mgr_s_num = float(mgr_s) if mgr_s is not None else None
        gap = abs(staff_s - mgr_s_num) if mgr_s_num is not None else 0
        
        dimensions.append({
            'key': d['key'], 'label': d['label'], 'icon': d['icon'],
            'staff_score': staff_s, 'mgr_score': mgr_s_num, 'gap': gap
        })
    
    # Build alerts (auto-detect issues)
    alerts = []
    
    # Alert 1: Large dimension gaps
    big_gaps = [d for d in dimensions if d['gap'] > 2]
    if big_gaps:
        alerts.append({
            'title': f'Large self vs manager gaps detected ({len(big_gaps)} dimensions)',
            'detail': ', '.join(f"{d['label']}: gap {d['gap']:.1f}" for d in big_gaps[:3])
        })
    
    # Alert 2: Manager recommends let_go but staff self-rates high
    if mgr360.get('manager_recommendation') == 'let_go' and float(assessment.get('overall_score') or 0) >= 4:
        alerts.append({
            'title': 'Manager recommends LET_GO but staff self-rating is high',
            'detail': f"Staff overall: {assessment.get('overall_score'):.1f}/5, but manager recommends termination"
        })
    
    # Alert 3: Overrides present
    if pred.get('overrides'):
        alerts.append({
            'title': f'Auto fields were overridden ({len(pred["overrides"])} fields)',
            'detail': 'Review override reasons before validating'
        })
    
    # Alert 4: Anomaly score high in mgr360
    if mgr360.get('anomaly_score') and float(mgr360.get('anomaly_score', 0)) >= 0.4:
        alerts.append({
            'title': f"Manager 360 anomaly score: {float(mgr360.get('anomaly_score')) * 100:.0f}%",
            'detail': 'Suspicious patterns detected - review manager ratings'
        })
    
    # Cross-validation
    try:
        cross_val = cross_validate_self_vs_mgr(assessment.get('user_id'))
        if cross_val and cross_val.get('discrepancy_score', 0) >= 0.3:
            alerts.append({
                'title': f"Cross-validation flag: {cross_val['discrepancy_score'] * 100:.0f}% discrepancy",
                'detail': '; '.join(d['detail'] for d in cross_val.get('discrepancies', [])[:2])
            })
    except Exception:
        pass
    
    audit_action('sensitive_view', target_employee_id=assessment.get('user_id'),
                target_resource=f'hr_audit:{assessment_id}')
    
    return render_template('staff/hr_audit_detail.html',
                          assessment=assessment, employee=employee,
                          mgr360=mgr360, pred=pred,
                          dimensions=dimensions, alerts=alerts)


@app.route('/api/hr-audit/submit', methods=['POST'])
@login_required
def api_hr_audit_submit():
    """Submit HR Officer audit decision."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        return jsonify({'success': False, 'message': 'Permission denied'}), 403
    
    try:
        assessment_id = int(request.form.get('assessment_id'))
        decision = request.form.get('decision', '').strip()
        notes = request.form.get('hr_officer_notes', '').strip()
        send_back_reason = request.form.get('send_back_reason', '').strip()
        
        if decision not in ('validate', 'send_back', 'flag_urgent'):
            return jsonify({'success': False, 'message': 'Invalid decision'}), 400
        
        if len(notes) < 20:
            return jsonify({'success': False, 'message': 'Notes must be at least 20 characters'}), 400
        
        if decision == 'send_back' and len(send_back_reason) < 15:
            return jsonify({'success': False, 'message': 'Send-back reason must be at least 15 characters'}), 400
        
        # Verify assessment
        assess = safe_query("""
            SELECT a.*, u.institution_id AS emp_inst_id, u.id AS user_id_check
            FROM employee_self_assessments a
            JOIN users u ON u.id = a.user_id
            WHERE a.id = %s
        """, (assessment_id,), one=True, default=None)
        
        if not assess:
            return jsonify({'success': False, 'message': 'Not found'}), 404
        
        if assess.get('emp_inst_id') != iid and role != 'super_admin':
            return jsonify({'success': False, 'message': 'Cross-institution denied'}), 403
        
        # Determine new workflow_status
        if decision == 'validate':
            new_status = 'hr_officer_validated'
        elif decision == 'send_back':
            new_status = 'hr_officer_sent_back'
        else:  # flag_urgent
            new_status = 'hr_officer_validated'  # forwards to HR Head with flag
        
        # If send_back, also unfreeze assessment so Dept Head can re-edit
        if decision == 'send_back':
            send_back_count = (assess.get('send_back_count') or 0) + 1
            execute("""
                UPDATE employee_self_assessments
                SET hr_officer_id = %s,
                    hr_officer_decision = %s,
                    hr_officer_notes = %s,
                    hr_officer_send_back_reason = %s,
                    hr_officer_reviewed_at = NOW(),
                    workflow_status = %s,
                    send_back_count = %s,
                    is_frozen = 0,
                    frozen_at = NULL,
                    frozen_reason = NULL
                WHERE id = %s
            """, (uid, decision, notes, send_back_reason, new_status, send_back_count, assessment_id))
        else:
            execute("""
                UPDATE employee_self_assessments
                SET hr_officer_id = %s,
                    hr_officer_decision = %s,
                    hr_officer_notes = %s,
                    hr_officer_reviewed_at = NOW(),
                    workflow_status = %s
                WHERE id = %s
            """, (uid, decision, notes, new_status, assessment_id))
        
        # Audit
        try:
            audit_action('hr_decision', target_employee_id=assess.get('user_id'),
                        target_resource=f'hr_audit:{assessment_id}',
                        metadata={'decision': decision, 'new_status': new_status},
                        risk_level='high' if decision == 'flag_urgent' else 'medium')
        except Exception:
            pass
        
        # Build response
        if decision == 'validate':
            msg = '✅ Validated. Forwarded to HR Head.'
            next_url = url_for('hr_audits_hub')
        elif decision == 'send_back':
            msg = '🔄 Sent back to Dept Head for review.'
            next_url = url_for('hr_audits_hub')
        else:
            msg = '⚠ Flagged as urgent for HR Head priority review.'
            next_url = url_for('hr_audits_hub')
        
        return jsonify({'success': True, 'message': msg, 'next_url': next_url})
    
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
            print("   ✓ HR Officer audit routes added")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_redesign5_{TS}', 'app.py')
            exit(1)
else:
    print("   ⏭️  Routes already exist")

# ═══════════════════════════════════════════════════════════════════
# STEP 4: Sidebar (added in cleanup phase)
# ═══════════════════════════════════════════════════════════════════
print("\n[4/4] Sidebar will be updated in cleanup phase 7")

print("\n" + "="*70)
print("✅ PHASE 5 COMPLETE")
print("="*70)
print(f"""
🔍 HR Officer Audit:
   ✓ Hub: /hr-audits (list of pending audits)
   ✓ Detail: /hr-audit/<assessment_id> (full report + 3 actions)
   ✓ API: /api/hr-audit/submit
   ✓ 3 decisions: Validate / Send Back / Flag Urgent
   ✓ Auto-detects alerts (gaps, anomalies, overrides, cross-validation)
   ✓ Send Back unfreezes assessment + increments counter
   ✓ Templates: hr_audits_hub.html, hr_audit_detail.html

📦 Backup: app.py.bak_redesign5_{TS}

➡️  Next: 06_HR_HEAD_DECISION.py
""")
