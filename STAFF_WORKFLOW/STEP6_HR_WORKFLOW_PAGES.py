"""
═══════════════════════════════════════════════════════════════
STEP 6: HR WORKFLOW PAGES
═══════════════════════════════════════════════════════════════
Creates:
  - an_pending_predictions.html  (Analyst: queue of reviewed assessments)
  - bp_decisions.html            (Business Partner: decision hub)
"""
import os
os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
os.makedirs('templates/staff', exist_ok=True)

print("="*70)
print("📄 STEP 6: HR WORKFLOW PAGES")
print("="*70)

# ═══════════════════════════════════════════════════════════════
# Analyst: Pending Predictions
# ═══════════════════════════════════════════════════════════════
AN_PENDING = '''{% extends "base.html" %}
{% block content %}
{% include 'hr_types/_ultra_helpers.html' %}

<div style="max-width:1100px; margin:0 auto;">
  <div style="background:linear-gradient(135deg, #06b6d415, transparent); border-left:4px solid #06b6d4; border-radius:10px; padding:1.2rem 1.5rem; margin-bottom:1.5rem;">
    <h1 style="margin:0; font-size:1.5rem; color:#06b6d4;">🤖 Pending ML Predictions</h1>
    <p style="margin:.4rem 0 0 0; font-size:.9rem; opacity:.85;">
      Assessments reviewed by department heads, ready for ML churn prediction.
      Click "Run Prediction" to analyze using our Random Forest + Neural Network ensemble.
    </p>
  </div>

  {% if pending %}
  <div style="display:grid; gap:1rem;">
  {% for p in pending %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; border-left:4px solid {% if p.flag_for_hr %}#dc2626{% else %}#06b6d4{% endif %};">
    <div style="display:flex; justify-content:space-between; align-items:start; flex-wrap:wrap; gap:1rem;">
      <div style="flex:1; min-width:300px;">
        <div style="display:flex; align-items:center; gap:.6rem; margin-bottom:.3rem;">
          <strong style="font-size:1.05rem;">{{ p.employee_name }}</strong>
          {% if p.flag_for_hr %}
          <span style="background:#dc262620; color:#dc2626; padding:.15rem .5rem; border-radius:99px; font-size:.65rem; font-weight:700;">🚩 FLAGGED</span>
          {% endif %}
          <span style="padding:.15rem .5rem; border-radius:99px; font-size:.65rem; font-weight:700; background:{% if p.risk_level=='critical' %}#dc262620; color:#dc2626{% elif p.risk_level=='high' %}#ef444420; color:#ef4444{% elif p.risk_level=='medium' %}#f59e0b20; color:#f59e0b{% else %}#22c55e20; color:#22c55e{% endif %};">
            {{ p.risk_level|upper }}
          </span>
        </div>
        <div style="font-size:.78rem; opacity:.7; margin-bottom:.5rem;">
          {{ p.email }} • {{ p.department }} • {{ p.years or 0 }}y tenure • {{ p.salary }} OMR
        </div>
        
        <div style="display:grid; grid-template-columns:repeat(3,1fr); gap:.5rem; margin-bottom:.5rem;">
          <div style="background:var(--s); padding:.5rem; border-radius:6px; font-size:.78rem;">
            <div style="opacity:.6;">Self Score</div>
            <strong style="color:{% if (p.overall_score or 0) >= 4 %}#22c55e{% elif (p.overall_score or 0) >= 3 %}#f59e0b{% else %}#ef4444{% endif %};">{{ "%.1f"|format(p.overall_score or 0) }} / 5</strong>
          </div>
          <div style="background:var(--s); padding:.5rem; border-radius:6px; font-size:.78rem;">
            <div style="opacity:.6;">Manager Rating</div>
            <strong>{{ p.performance_rating or '—' }} / 5</strong>
          </div>
          <div style="background:var(--s); padding:.5rem; border-radius:6px; font-size:.78rem;">
            <div style="opacity:.6;">Submitted</div>
            <strong style="font-size:.85rem;">{{ p.created_at.strftime('%b %d') if p.created_at else '—' }}</strong>
          </div>
        </div>
        
        {% if p.manager_notes %}
        <div style="background:var(--s); padding:.6rem; border-radius:6px; font-size:.75rem; border-left:3px solid #8b5cf6;">
          <strong>Manager Notes:</strong> {{ p.manager_notes[:150] }}{% if p.manager_notes|length > 150 %}...{% endif %}
        </div>
        {% endif %}
      </div>
      
      <div style="display:flex; flex-direction:column; gap:.4rem;">
        <a href="{{ url_for('predict_form_v2', employee_id=p.user_id) if 'predict_form_v2' in url_for.__globals__ else '#' }}" 
           class="ultra-btn" style="background:#06b6d4; color:white; white-space:nowrap;">
          🤖 Run Prediction
        </a>
        <button onclick="markPredicted({{ p.id }})" class="ultra-btn ultra-btn-secondary ultra-btn-sm">
          ✓ Mark as Predicted
        </button>
      </div>
    </div>
  </div>
  {% endfor %}
  </div>
  {% else %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:3rem; text-align:center;">
    <div style="font-size:3rem; margin-bottom:.5rem;">✨</div>
    <h3>All caught up!</h3>
    <p style="opacity:.6;">No assessments waiting for prediction.</p>
  </div>
  {% endif %}
</div>

<script>
async function markPredicted(assessmentId) {
  if (!confirm('Mark this assessment as predicted? (Use after running the ML model)')) return;
  
  const fd = new FormData();
  fd.append('assessment_id', assessmentId);
  
  try {
    const res = await fetch('/api/workflow/predict', { method: 'POST', body: fd });
    const data = await res.json();
    toast(data.message, data.success ? 'success' : 'error');
    if (data.success) setTimeout(() => location.reload(), 800);
  } catch (e) {
    toast('Error: ' + e.message, 'error');
  }
}
</script>
{% endblock %}
'''

# ═══════════════════════════════════════════════════════════════
# Business Partner: Decisions
# ═══════════════════════════════════════════════════════════════
BP_DECISIONS = '''{% extends "base.html" %}
{% block content %}
{% include 'hr_types/_ultra_helpers.html' %}

<div style="max-width:1100px; margin:0 auto;">
  <div style="background:linear-gradient(135deg, #3b82f615, transparent); border-left:4px solid #3b82f6; border-radius:10px; padding:1.2rem 1.5rem; margin-bottom:1.5rem;">
    <h1 style="margin:0; font-size:1.5rem; color:#3b82f6;">🎯 Retention Decisions</h1>
    <p style="margin:.4rem 0 0 0; font-size:.9rem; opacity:.85;">
      Employees with completed assessments + ML predictions awaiting your strategic decision.
      Sorted by risk level (critical first).
    </p>
  </div>

  {% if pending %}
  <div style="display:grid; gap:1rem;">
  {% for p in pending %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem; border-left:4px solid {% if p.risk_level=='critical' %}#dc2626{% elif p.risk_level=='high' %}#ef4444{% else %}#3b82f6{% endif %};">
    
    <!-- Header -->
    <div style="display:flex; justify-content:space-between; align-items:start; margin-bottom:1rem;">
      <div>
        <div style="display:flex; align-items:center; gap:.6rem;">
          <strong style="font-size:1.1rem;">{{ p.employee_name }}</strong>
          <span style="padding:.2rem .6rem; border-radius:99px; font-size:.7rem; font-weight:700; background:{% if p.risk_level=='critical' %}#dc262620; color:#dc2626{% elif p.risk_level=='high' %}#ef444420; color:#ef4444{% else %}#f59e0b20; color:#f59e0b{% endif %};">
            {{ p.risk_level|upper }} RISK
          </span>
          {% if p.probability %}
          <span style="background:#06b6d420; color:#06b6d4; padding:.2rem .5rem; border-radius:99px; font-size:.7rem; font-weight:700;">
            🤖 ML: {{ "%.0f"|format((p.probability or 0) * 100) }}%
          </span>
          {% endif %}
        </div>
        <div style="font-size:.78rem; opacity:.7; margin-top:.3rem;">
          {{ p.email }} • {{ p.department }} • {{ p.years or 0 }}y tenure • {{ p.salary }} OMR
        </div>
      </div>
    </div>

    <!-- 4 columns: Self | Manager | ML | Decision -->
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px,1fr)); gap:.7rem; margin-bottom:1rem;">
      <div style="background:var(--s); padding:.7rem; border-radius:8px; border-left:3px solid #22c55e;">
        <div style="font-size:.7rem; opacity:.6;">SELF ASSESSMENT</div>
        <div style="font-size:1.3rem; font-weight:700; margin-top:.2rem;">{{ "%.1f"|format(p.overall_score or 0) }}</div>
        <div style="font-size:.7rem; opacity:.7;">out of 5.0</div>
      </div>
      <div style="background:var(--s); padding:.7rem; border-radius:8px; border-left:3px solid #8b5cf6;">
        <div style="font-size:.7rem; opacity:.6;">MANAGER RATING</div>
        <div style="font-size:1.3rem; font-weight:700; margin-top:.2rem;">{{ p.performance_rating or '—' }} / 5</div>
        <div style="font-size:.7rem; opacity:.7;">Performance</div>
      </div>
      <div style="background:var(--s); padding:.7rem; border-radius:8px; border-left:3px solid #06b6d4;">
        <div style="font-size:.7rem; opacity:.6;">ML PREDICTION</div>
        <div style="font-size:1.3rem; font-weight:700; margin-top:.2rem; color:{% if p.probability and p.probability > 0.7 %}#ef4444{% elif p.probability and p.probability > 0.4 %}#f59e0b{% else %}#22c55e{% endif %};">
          {{ "%.0f"|format((p.probability or 0) * 100) }}%
        </div>
        <div style="font-size:.7rem; opacity:.7;">Churn probability</div>
      </div>
      <div style="background:var(--s); padding:.7rem; border-radius:8px; border-left:3px solid {% if p.flag_for_hr %}#dc2626{% else %}#94a3b8{% endif %};">
        <div style="font-size:.7rem; opacity:.6;">URGENCY</div>
        <div style="font-size:1.1rem; font-weight:700; margin-top:.2rem; color:{% if p.flag_for_hr %}#dc2626{% else %}#94a3b8{% endif %};">
          {{ '🚩 FLAGGED' if p.flag_for_hr else 'Normal' }}
        </div>
        <div style="font-size:.7rem; opacity:.7;">By manager</div>
      </div>
    </div>

    {% if p.manager_notes %}
    <div style="background:var(--s); padding:.7rem; border-radius:8px; font-size:.78rem; margin-bottom:1rem; border-left:3px solid #8b5cf6;">
      <strong>Manager Notes:</strong> {{ p.manager_notes }}
    </div>
    {% endif %}

    {% if p.advice %}
    <div style="background:linear-gradient(135deg, #06b6d415, transparent); padding:.8rem; border-radius:8px; font-size:.82rem; margin-bottom:1rem; border-left:4px solid #06b6d4;">
      <strong style="color:#06b6d4;">🤖 ML Recommendation:</strong>
      <div style="margin-top:.3rem;">{{ p.advice }}</div>
    </div>
    {% endif %}

    <!-- Decision Form -->
    <button onclick="openDecisionForm({{ p.id }}, {{ p.user_id }}, '{{ p.employee_name }}')" 
            class="ultra-btn" style="background:#3b82f6; color:white; width:100%;">
      🎯 Take Decision & Assign Action
    </button>
  </div>
  {% endfor %}
  </div>
  {% else %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:3rem; text-align:center;">
    <div style="font-size:3rem; margin-bottom:.5rem;">✨</div>
    <h3>No decisions needed</h3>
    <p style="opacity:.6;">All predictions have been acted upon.</p>
  </div>
  {% endif %}
</div>

<!-- Decision Modal -->
<div id="decisionModal" class="ultra-modal">
  <div class="ultra-modal-content" style="max-width:600px;">
    <div class="ultra-modal-header">
      <h2 style="color:#3b82f6;">🎯 Decision: <span id="decisionEmpName"></span></h2>
      <button class="ultra-modal-close" onclick="closeModal('decisionModal')">×</button>
    </div>
    <form id="decisionForm" onsubmit="event.preventDefault(); submitDecision();">
      <input type="hidden" name="assessment_id" id="modal_assessment_id">
      <input type="hidden" name="employee_id" id="modal_employee_id">
      
      <div class="ultra-form-group">
        <label style="font-weight:600;">Action Type *</label>
        <select name="action_type" class="ultra-form-control" required>
          <option value="">-- Select --</option>
          <option value="salary_review">💰 Salary Review</option>
          <option value="training">📚 Training Assignment</option>
          <option value="career_discussion">📈 Career Discussion</option>
          <option value="recognition">🏆 Recognition / Reward</option>
          <option value="workload_adjustment">⚖️ Workload Adjustment</option>
          <option value="manager_intervention">👤 Manager 1-on-1</option>
          <option value="retention_bonus">💵 Retention Bonus</option>
          <option value="role_change">🔄 Role Change Discussion</option>
          <option value="exit_interview">👋 Exit Interview Prep</option>
        </select>
      </div>
      
      <div class="ultra-form-group">
        <label style="font-weight:600;">Assign To *</label>
        <select name="assigned_to_type" class="ultra-form-control" required>
          <option value="">-- Select --</option>
          <option value="compensation_benefits">💰 Comp & Benefits</option>
          <option value="learning_development">📚 Learning & Development</option>
          <option value="talent_management">⭐ Talent Management</option>
          <option value="employee_relations">🤲 Employee Relations</option>
          <option value="operations">⚙️ HR Operations</option>
        </select>
      </div>
      
      <div class="ultra-form-group">
        <label>Decision Notes</label>
        <textarea name="notes" class="ultra-form-control" rows="4" 
                  placeholder="Strategic rationale, expected outcomes, deadline..." required></textarea>
      </div>
      
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('decisionModal')">Cancel</button>
        <button type="submit" class="ultra-btn" style="background:#3b82f6; color:white;">🎯 Submit Decision</button>
      </div>
    </form>
  </div>
</div>

<script>
function openDecisionForm(assessmentId, employeeId, name) {
  document.getElementById('modal_assessment_id').value = assessmentId;
  document.getElementById('modal_employee_id').value = employeeId;
  document.getElementById('decisionEmpName').textContent = name;
  openModal('decisionModal');
}

async function submitDecision() {
  const form = document.getElementById('decisionForm');
  const fd = new FormData(form);
  
  try {
    const res = await fetch('/api/workflow/decide', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      toast('✓ Decision submitted! Specialist notified.', 'success');
      closeModal('decisionModal');
      setTimeout(() => location.reload(), 1000);
    } else {
      toast(data.message || 'Error', 'error');
    }
  } catch (e) {
    toast('Network error: ' + e.message, 'error');
  }
}
</script>
{% endblock %}
'''

files = {
    'templates/staff/an_pending_predictions.html': AN_PENDING,
    'templates/staff/bp_decisions.html': BP_DECISIONS,
}

for path, content in files.items():
    with open(path, 'w') as f:
        f.write(content)
    print(f"   ✅ {path}")

print("\n" + "="*70)
print("✅ STEP 6 COMPLETE")
print("="*70)
print("""
Created HR workflow pages:
  🤖 an_pending_predictions.html  (Analyst queue)
  🎯 bp_decisions.html            (Business Partner decisions)

👉 Next: python3 STEP7_SIDEBAR_UPDATES.py
""")

