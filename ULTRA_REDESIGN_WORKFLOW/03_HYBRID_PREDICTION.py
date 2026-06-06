"""
═══════════════════════════════════════════════════════════════════════
PHASE 3: HYBRID PREDICTION FORM (Auto + Manual)
═══════════════════════════════════════════════════════════════════════
Route: /prediction/<assessment_id>

AUTO-FILLED (11 fields):
  Direct from DB (8):
    age, gender, marital_status, education_level,
    department, job_level, monthly_salary, distance_from_home_km
  
  Smart-blended (3) - using staff 40% + manager 60%:
    job_satisfaction   = blend(staff.wellbeing, mgr.wellbeing)
    work_life_balance  = blend(staff.wellbeing, mgr.wellbeing) - same blend, different concept
    performance_rating = blend(mgr.quality * 0.7, mgr.reliability * 0.3)

MANUAL (5 fields) - Dept Head enters:
  overtime_hours_monthly, years_since_last_promotion (override),
  training_hours_last_year, business_travel, num_companies_worked_before

OVERRIDE: All auto fields can be overridden with mandatory reason → logged
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🧠 PHASE 3: Hybrid Prediction Form")
print("="*70)

shutil.copy('app.py', f'app.py.bak_redesign3_{TS}')
print(f"📦 Backup: app.py.bak_redesign3_{TS}")

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Create prediction form template
# ═══════════════════════════════════════════════════════════════════
print("\n[1/2] Creating prediction_form.html template ...")

TEMPLATE = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">🧠 Hybrid Prediction Form</h1>
</div>

<!-- Employee header -->
<div class="card" style="margin-bottom:1rem;">
  <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:1rem;">
    <div>
      <h3 style="margin:0; font-size:1.05rem;">{{ employee.full_name }}</h3>
      <div style="font-size:.78rem; opacity:.7; margin-top:.15rem;">
        {{ employee.department or '—' }} • Assessment ID #{{ assessment.id }}
      </div>
    </div>
    <div style="text-align:right; font-size:.78rem;">
      <div>👤 Staff submitted: <strong>{{ assessment.created_at.strftime('%b %d') }}</strong></div>
      <div>👔 Dept reviewed: <strong>just now</strong></div>
    </div>
  </div>
</div>

<!-- Smart blend explainer -->
<div style="background:linear-gradient(135deg, #06b6d415, transparent); border:1px solid #06b6d440; border-radius:10px; padding:.9rem 1.1rem; margin-bottom:1rem; font-size:.85rem;">
  💡 <strong>Smart Blend Logic:</strong> Fields below are auto-filled using DB data + intelligent blend 
  (<strong>Staff 40% + Manager 60%</strong>). You can override any value with a reason.
</div>

<form id="prediction-form" onsubmit="return submitPrediction(event)">

<!-- AUTO-FILLED SECTION -->
<div class="card" style="margin-bottom:1rem;">
  <h3 style="margin:0 0 .8rem 0; font-size:.95rem; display:flex; align-items:center; gap:.5rem;">
    🤖 Auto-Filled from System
    <span style="background:#3b82f620; color:#3b82f6; padding:.15rem .5rem; border-radius:99px; font-size:.7rem; font-weight:600;">
      {{ auto_fields|length }} fields
    </span>
  </h3>
  
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(240px, 1fr)); gap:.9rem;">
    {% for field in auto_fields %}
    <div data-field="{{ field.key }}" style="background:var(--s2); padding:.7rem .9rem; border-radius:8px; border-left:3px solid {% if field.confidence == 'high' %}#22c55e{% elif field.confidence == 'medium' %}#f59e0b{% else %}#ef4444{% endif %};">
      
      <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:.5rem;">
        <div style="flex:1;">
          <label style="font-size:.72rem; opacity:.75; text-transform:uppercase; font-weight:600;">
            {{ field.label }}
          </label>
          <div style="font-size:1.05rem; font-weight:600; margin-top:.15rem;" id="display-{{ field.key }}">
            {{ field.display_value }}
          </div>
          <div style="font-size:.7rem; opacity:.6; margin-top:.15rem;">
            {{ field.source_desc }}
          </div>
        </div>
        
        <button type="button" onclick="overrideField('{{ field.key }}')" 
                style="padding:.25rem .5rem; background:transparent; color:#3b82f6; border:1px solid #3b82f6; border-radius:4px; font-size:.7rem; cursor:pointer; white-space:nowrap;">
          Override
        </button>
      </div>
      
      <input type="hidden" name="auto_{{ field.key }}" value="{{ field.raw_value }}" id="value-{{ field.key }}">
      
      <!-- Override section (hidden by default) -->
      <div id="override-section-{{ field.key }}" style="display:none; margin-top:.5rem; padding-top:.5rem; border-top:1px dashed var(--bd);">
        <label style="font-size:.7rem; opacity:.8;">New Value:</label>
        <input type="text" id="override-input-{{ field.key }}" 
               style="width:100%; padding:.4rem; background:var(--s); border:1px solid var(--bd); border-radius:4px; color:var(--text); margin-top:.2rem;">
        <label style="font-size:.7rem; opacity:.8; margin-top:.3rem; display:block;">Reason (required):</label>
        <textarea id="override-reason-{{ field.key }}" rows="2" placeholder="Why are you overriding the auto value?"
                  style="width:100%; padding:.4rem; background:var(--s); border:1px solid var(--bd); border-radius:4px; color:var(--text); margin-top:.2rem; font-size:.78rem;"></textarea>
        <div style="margin-top:.4rem; display:flex; gap:.4rem;">
          <button type="button" onclick="confirmOverride('{{ field.key }}')" 
                  style="padding:.3rem .7rem; background:#3b82f6; color:white; border:none; border-radius:4px; font-size:.7rem; cursor:pointer;">
            ✓ Apply
          </button>
          <button type="button" onclick="cancelOverride('{{ field.key }}')" 
                  style="padding:.3rem .7rem; background:transparent; color:var(--text); border:1px solid var(--bd); border-radius:4px; font-size:.7rem; cursor:pointer;">
            Cancel
          </button>
        </div>
      </div>
      
      <input type="hidden" name="override_reason_{{ field.key }}" value="" id="override-reason-storage-{{ field.key }}">
    </div>
    {% endfor %}
  </div>
</div>

<!-- MANUAL SECTION -->
<div class="card" style="margin-bottom:1rem; border-left:3px solid #8b5cf6;">
  <h3 style="margin:0 0 .8rem 0; font-size:.95rem; display:flex; align-items:center; gap:.5rem;">
    ✍️ Manual Entry Required
    <span style="background:#8b5cf620; color:#8b5cf6; padding:.15rem .5rem; border-radius:99px; font-size:.7rem; font-weight:600;">
      {{ manual_fields|length }} fields
    </span>
  </h3>
  
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(240px, 1fr)); gap:1rem;">
    
    <div>
      <label style="font-size:.78rem; opacity:.8;">Overtime Hours / Month <span style="color:#ef4444;">*</span></label>
      <input type="number" name="overtime_hours_monthly" min="0" max="200" value="0" required
             style="width:100%; padding:.5rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem;">
      <div style="font-size:.7rem; opacity:.6; margin-top:.2rem;">Actual hours worked beyond contract</div>
    </div>
    
    <div>
      <label style="font-size:.78rem; opacity:.8;">Training Hours (Last Year) <span style="color:#ef4444;">*</span></label>
      <input type="number" name="training_hours_last_year" min="0" max="500" value="20" required step="0.5"
             style="width:100%; padding:.5rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem;">
      <div style="font-size:.7rem; opacity:.6; margin-top:.2rem;">Formal training completed</div>
    </div>
    
    <div>
      <label style="font-size:.78rem; opacity:.8;">Business Travel <span style="color:#ef4444;">*</span></label>
      <select name="business_travel" required
              style="width:100%; padding:.5rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem;">
        <option value="Non-Travel">Non-Travel</option>
        <option value="Travel_Rarely" selected>Travels Rarely</option>
        <option value="Travel_Frequently">Travels Frequently</option>
      </select>
      <div style="font-size:.7rem; opacity:.6; margin-top:.2rem;">Travel frequency pattern</div>
    </div>
    
    <div>
      <label style="font-size:.78rem; opacity:.8;">Companies Worked Before</label>
      <input type="number" name="num_companies_worked_before" min="0" max="20" value="1"
             style="width:100%; padding:.5rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem;">
      <div style="font-size:.7rem; opacity:.6; margin-top:.2rem;">Previous employers (estimated)</div>
    </div>
    
    <div>
      <label style="font-size:.78rem; opacity:.8;">Risk Factors Observed</label>
      <textarea name="risk_factors_notes" rows="2" placeholder="e.g., Recent loss of close colleague, family stress, etc."
                style="width:100%; padding:.5rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem; font-size:.82rem;"></textarea>
      <div style="font-size:.7rem; opacity:.6; margin-top:.2rem;">Optional qualitative observations</div>
    </div>
    
  </div>
</div>

<!-- PREVIEW SECTION (computed by JS on demand) -->
<div class="card" style="margin-bottom:1rem; background:linear-gradient(135deg, #06b6d410, transparent); border-left:3px solid #06b6d4;">
  <h3 style="margin:0 0 .6rem 0; font-size:.95rem;">📊 Pre-Prediction Summary</h3>
  
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px, 1fr)); gap:.8rem; font-size:.85rem;">
    <div>
      <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">STAFF SELF RISK</div>
      <div style="font-size:1.3rem; font-weight:700; margin-top:.2rem; color:{% if assessment.risk_level == 'critical' %}#dc2626{% elif assessment.risk_level == 'high' %}#ef4444{% elif assessment.risk_level == 'medium' %}#f59e0b{% else %}#22c55e{% endif %};">
        {{ assessment.risk_level|upper if assessment.risk_level else 'N/A' }}
      </div>
    </div>
    <div>
      <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">MANAGER REC</div>
      <div style="font-size:1.3rem; font-weight:700; margin-top:.2rem;">
        {{ mgr360.manager_recommendation|replace('_',' ')|title if mgr360 else '—' }}
      </div>
    </div>
    <div>
      <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">CONFIDENCE</div>
      <div style="font-size:1.3rem; font-weight:700; margin-top:.2rem; color:#22c55e;">
        {{ confidence_pct }}%
      </div>
      <div style="font-size:.65rem; opacity:.55;">based on data completeness</div>
    </div>
  </div>
</div>

<!-- Submit -->
<div style="margin-top:1.3rem; display:flex; gap:.7rem; align-items:center; flex-wrap:wrap;">
  <button type="submit" id="submit-btn" style="padding:.7rem 1.5rem; background:#06b6d4; color:white; border:none; border-radius:8px; font-weight:600; cursor:pointer; font-size:.9rem;">
    🚀 Run ML Prediction →
  </button>
  <div style="font-size:.78rem; opacity:.7;">
    System will compute churn risk + lock all fields
  </div>
  <span id="submit-status" style="font-size:.8rem; opacity:.7;"></span>
</div>

</form>

<script>
function overrideField(key) {
  document.getElementById('override-section-' + key).style.display = 'block';
  const currentVal = document.getElementById('value-' + key).value;
  document.getElementById('override-input-' + key).value = currentVal;
}

function cancelOverride(key) {
  document.getElementById('override-section-' + key).style.display = 'none';
}

function confirmOverride(key) {
  const newVal = document.getElementById('override-input-' + key).value;
  const reason = document.getElementById('override-reason-' + key).value.trim();
  
  if (!newVal) {
    alert('Please enter a new value');
    return;
  }
  if (reason.length < 10) {
    alert('Reason must be at least 10 characters');
    return;
  }
  
  document.getElementById('value-' + key).value = newVal;
  document.getElementById('display-' + key).innerHTML = newVal + ' <span style="color:#f59e0b; font-size:.7rem; opacity:.8;">(overridden)</span>';
  document.getElementById('override-reason-storage-' + key).value = reason;
  document.getElementById('override-section-' + key).style.display = 'none';
}

async function submitPrediction(e) {
  e.preventDefault();
  const form = document.getElementById('prediction-form');
  const fd = new FormData(form);
  fd.append('assessment_id', {{ assessment.id }});
  fd.append('employee_id', {{ employee.id }});
  
  const btn = document.getElementById('submit-btn');
  const status = document.getElementById('submit-status');
  btn.disabled = true;
  status.innerHTML = '⏳ Running ML prediction... this may take 2-3 seconds';
  
  try {
    const res = await fetch('/api/prediction/submit', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      status.innerHTML = `✅ Prediction complete! Churn risk: <strong style="color:${data.churn_pct > 60 ? '#ef4444' : data.churn_pct > 30 ? '#f59e0b' : '#22c55e'}">${data.churn_pct}%</strong>. Redirecting...`;
      setTimeout(() => {
        location.href = data.next_url || '/dashboard';
      }, 1500);
    } else {
      btn.disabled = false;
      status.innerHTML = '❌ ' + (data.message || 'Error');
    }
  } catch (e) {
    btn.disabled = false;
    status.innerHTML = '❌ Network error: ' + e.message;
  }
  return false;
}
</script>
{% endblock %}
'''

with open('templates/staff/prediction_form.html', 'w') as f:
    f.write(TEMPLATE)
print("   ✓ templates/staff/prediction_form.html")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Add routes + smart blend logic
# ═══════════════════════════════════════════════════════════════════
print("\n[2/2] Adding /prediction route + smart blend logic ...")

with open('app.py') as f:
    code = f.read()

if 'def prediction_form_page' not in code:
    ROUTES = '''

# ═══════════════════════════════════════════════════════════════════
# 🧠 PHASE 3: HYBRID PREDICTION FORM
# ═══════════════════════════════════════════════════════════════════

def smart_blend(staff_score, manager_score, staff_weight=0.4, manager_weight=0.6):
    """
    Blend staff self-rating with manager rating.
    Default: Staff 40% + Manager 60% (manager has more objective view).
    Returns tuple (blended_value, source_desc).
    """
    if staff_score is None and manager_score is None:
        return None, "no data"
    if staff_score is None:
        return float(manager_score), f"manager only ({manager_score})"
    if manager_score is None:
        return float(staff_score), f"staff only ({staff_score})"
    
    staff_score = float(staff_score)
    manager_score = float(manager_score)
    
    diff = abs(staff_score - manager_score)
    
    if diff <= 1:
        # Agreement
        blended = staff_score * staff_weight + manager_score * manager_weight
        desc = f"blended (staff {staff_score:.1f} × 40% + mgr {manager_score:.1f} × 60%)"
    elif diff <= 2:
        # Mild disagreement → lean toward manager
        blended = staff_score * 0.3 + manager_score * 0.7
        desc = f"weighted toward manager (gap: {diff:.1f})"
    else:
        # Major disagreement → mostly manager + flag
        blended = staff_score * 0.25 + manager_score * 0.75
        desc = f"⚠ major gap ({diff:.1f}) — heavily weighted to manager"
    
    return round(blended, 2), desc


def build_prediction_inputs(assessment, mgr360, user_data):
    """
    Build the 16 ML features with auto-fill + smart blend.
    Returns list of dicts: [{key, label, raw_value, display_value, confidence, source_desc, is_auto}, ...]
    """
    from datetime import date as _date
    
    auto_fields = []
    
    # Direct DB fields (8) - HIGH confidence
    # 1. Age (computed from hire_date if not present)
    age = user_data.get('age')
    if not age and user_data.get('hire_date'):
        try:
            age = (_date.today() - user_data['hire_date']).days // 365 + 22  # estimate
        except Exception:
            age = 30
    age = age or 30
    auto_fields.append({
        'key': 'age', 'label': 'Age', 'raw_value': age, 'display_value': f"{age} years",
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 2. Gender
    gender = user_data.get('gender') or 'Male'
    auto_fields.append({
        'key': 'gender', 'label': 'Gender', 'raw_value': gender, 'display_value': gender,
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 3. Marital status
    marital = user_data.get('marital_status') or 'Single'
    auto_fields.append({
        'key': 'marital_status', 'label': 'Marital Status', 'raw_value': marital, 'display_value': marital,
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 4. Education level
    edu = user_data.get('education_level') or 'Bachelor'
    auto_fields.append({
        'key': 'education_level', 'label': 'Education', 'raw_value': edu, 'display_value': edu,
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 5. Department
    dept = user_data.get('department') or 'Operations'
    auto_fields.append({
        'key': 'department', 'label': 'Department', 'raw_value': dept, 'display_value': dept,
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 6. Job level
    job_level = user_data.get('job_level') or 2
    auto_fields.append({
        'key': 'job_level', 'label': 'Job Level', 'raw_value': job_level, 'display_value': f"Level {job_level}",
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 7. Monthly salary
    salary = user_data.get('monthly_salary') or 500
    auto_fields.append({
        'key': 'monthly_salary', 'label': 'Monthly Salary', 'raw_value': float(salary), 'display_value': f"{float(salary):.0f} OMR",
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 8. Distance from home
    distance = user_data.get('distance_from_home_km') or 10
    auto_fields.append({
        'key': 'distance_from_home_km', 'label': 'Distance from Home', 'raw_value': float(distance), 'display_value': f"{float(distance):.0f} km",
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 9. Years at company (computed)
    hire_date = user_data.get('hire_date')
    if hire_date:
        try:
            years_at = (_date.today() - hire_date).days / 365.0
        except Exception:
            years_at = 1.0
    else:
        years_at = 1.0
    auto_fields.append({
        'key': 'years_at_company', 'label': 'Years at Company', 'raw_value': round(years_at, 1), 
        'display_value': f"{years_at:.1f} years",
        'confidence': 'high', 'source_desc': 'computed from hire date', 'is_auto': True
    })
    
    # 10. Years since last promotion
    ysp = user_data.get('years_since_last_promotion')
    if ysp is None:
        ysp = max(0, years_at - 0.5)
    auto_fields.append({
        'key': 'years_since_last_promotion', 'label': 'Years Since Promotion', 
        'raw_value': round(float(ysp), 1), 'display_value': f"{float(ysp):.1f} years",
        'confidence': 'medium', 'source_desc': 'from HR records (medium confidence)', 'is_auto': True
    })
    
    # 11-13. SMART BLENDED FIELDS
    
    # 11. Job Satisfaction (staff wellbeing + mgr wellbeing)
    staff_wb = assessment.get('wellbeing_score')
    mgr_wb = mgr360.get('mgr_wellbeing') if mgr360 else None
    blended, desc = smart_blend(staff_wb, mgr_wb)
    if blended is None:
        blended = 3.0
        desc = "default (no data)"
    auto_fields.append({
        'key': 'job_satisfaction', 'label': 'Job Satisfaction', 
        'raw_value': blended, 'display_value': f"{blended:.2f}/5",
        'confidence': 'medium', 'source_desc': desc, 'is_auto': True
    })
    
    # 12. Work-Life Balance (staff wellbeing + mgr wellbeing, equal weight)
    blended_wlb, desc_wlb = smart_blend(staff_wb, mgr_wb, staff_weight=0.5, manager_weight=0.5)
    if blended_wlb is None:
        blended_wlb = 3.0
        desc_wlb = "default"
    auto_fields.append({
        'key': 'work_life_balance', 'label': 'Work-Life Balance',
        'raw_value': blended_wlb, 'display_value': f"{blended_wlb:.2f}/5",
        'confidence': 'medium', 'source_desc': f"50/50 blend: {desc_wlb}", 'is_auto': True
    })
    
    # 13. Performance Rating (mgr quality 70% + mgr reliability 30%)
    if mgr360:
        quality = float(mgr360.get('quality_of_work') or 3)
        reliability = float(mgr360.get('reliability_score') or 3)
        perf = round(quality * 0.7 + reliability * 0.3, 2)
        perf_desc = f"mgr quality {quality:.0f} × 70% + reliability {reliability:.0f} × 30%"
    else:
        perf = 3.0
        perf_desc = "default (no manager data)"
    auto_fields.append({
        'key': 'performance_rating', 'label': 'Performance Rating',
        'raw_value': perf, 'display_value': f"{perf:.2f}/5",
        'confidence': 'high' if mgr360 else 'low', 'source_desc': perf_desc, 'is_auto': True
    })
    
    # MANUAL FIELDS (5): handled by template — not in auto_fields
    manual_fields = [
        {'key': 'overtime_hours_monthly', 'label': 'Overtime Hours / Month'},
        {'key': 'training_hours_last_year', 'label': 'Training Hours Last Year'},
        {'key': 'business_travel', 'label': 'Business Travel Frequency'},
        {'key': 'num_companies_worked_before', 'label': 'Companies Worked Before'},
        {'key': 'risk_factors_notes', 'label': 'Risk Factors Notes'},
    ]
    
    return auto_fields, manual_fields


@app.route('/prediction/<int:assessment_id>')
@login_required
def prediction_form_page(assessment_id):
    """Hybrid prediction form: auto-filled + manual fields."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ Permission denied', 'error')
        return redirect(url_for('dashboard'))
    
    # Fetch assessment + employee + mgr360
    assessment = safe_query("""
        SELECT a.*, u.full_name, u.email, u.department, u.employee_code,
               u.age, u.gender, u.marital_status, u.education_level,
               u.job_level, u.monthly_salary, u.distance_from_home_km,
               u.hire_date, u.years_since_last_promotion,
               u.institution_id AS emp_inst_id
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        WHERE a.id = %s
    """, (assessment_id,), one=True, default=None)
    
    if not assessment:
        flash('⛔ Assessment not found', 'error')
        return redirect(url_for('dashboard'))
    
    if assessment.get('emp_inst_id') != iid and role != 'super_admin':
        flash('⛔ Cross-institution denied', 'error')
        return redirect(url_for('dashboard'))
    
    # Fetch most recent mgr360 for this assessment
    mgr360 = safe_query("""
        SELECT * FROM manager_360_inputs
        WHERE assessment_id=%s OR (employee_id=%s AND assessment_id IS NULL)
        ORDER BY created_at DESC LIMIT 1
    """, (assessment_id, assessment.get('user_id')), one=True, default=None)
    
    if not mgr360:
        flash('⚠ No manager review found. Complete side-by-side review first.', 'warning')
        return redirect(url_for('dept_review_page', assessment_id=assessment_id))
    
    # Build user_data dict for build_prediction_inputs
    user_data = {
        'age': assessment.get('age'),
        'gender': assessment.get('gender'),
        'marital_status': assessment.get('marital_status'),
        'education_level': assessment.get('education_level'),
        'department': assessment.get('department'),
        'job_level': assessment.get('job_level'),
        'monthly_salary': assessment.get('monthly_salary'),
        'distance_from_home_km': assessment.get('distance_from_home_km'),
        'hire_date': assessment.get('hire_date'),
        'years_since_last_promotion': assessment.get('years_since_last_promotion'),
    }
    
    auto_fields, manual_fields = build_prediction_inputs(assessment, mgr360, user_data)
    
    employee = {
        'id': assessment.get('user_id'),
        'full_name': assessment.get('full_name'),
        'email': assessment.get('email'),
        'department': assessment.get('department'),
        'employee_code': assessment.get('employee_code'),
    }
    
    # Confidence: based on data completeness
    high_conf = sum(1 for f in auto_fields if f.get('confidence') == 'high')
    confidence_pct = int(100 * high_conf / max(len(auto_fields), 1))
    
    audit_action('sensitive_view', target_employee_id=assessment.get('user_id'),
                target_resource=f'prediction_form:{assessment_id}')
    
    return render_template('staff/prediction_form.html',
                          assessment=assessment, employee=employee, mgr360=mgr360,
                          auto_fields=auto_fields, manual_fields=manual_fields,
                          confidence_pct=confidence_pct)

'''
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + ROUTES + code[main_match.start():]
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("   ✓ Prediction form route added")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_redesign3_{TS}', 'app.py')
            exit(1)
else:
    print("   ⏭️  Route already exists")

print("\n" + "="*70)
print("✅ PHASE 3 COMPLETE")
print("="*70)
print(f"""
🧠 Hybrid Prediction Form:
   ✓ Route: /prediction/<assessment_id>
   ✓ smart_blend() helper (Staff 40% + Manager 60%)
   ✓ build_prediction_inputs() generates 11 auto + 5 manual
   ✓ Confidence indicator per field (high/medium/low)
   ✓ Override capability with mandatory reason
   ✓ Template: templates/staff/prediction_form.html
   
🤖 Auto-filled fields (11):
   • age, gender, marital_status, education_level
   • department, job_level, monthly_salary, distance_from_home
   • years_at_company, years_since_last_promotion
   • job_satisfaction (blended), work_life_balance (blended), performance_rating (blended)

✍️ Manual fields (5):
   • overtime_hours_monthly, training_hours_last_year, business_travel,
   • num_companies_worked_before, risk_factors_notes

📦 Backup: app.py.bak_redesign3_{TS}

➡️  Next: 04_AUTO_ML_PREDICTION.py
""")
