"""
═══════════════════════════════════════════════════════════════════════
PHASE 2: SIDE-BY-SIDE REVIEW (Dept Head)
═══════════════════════════════════════════════════════════════════════
New route: /dept-review/<assessment_id>
  Left side: Staff's self-assessment (read-only)
  Right side: Dept Head's parallel rating (sliders 1-5)
  
  6 core dimensions:
    Purpose, Clarity, Growth, Empowerment, Connection, Wellbeing
  
  + Manager-only fields:
    quality_of_work, reliability_score, goal_achievement_pct,
    visible_disengagement, manager_recommendation, notes
  
  + Discrepancy detection:
    Any gap > 2 points → mandatory dimension_note
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("📊 PHASE 2: Side-by-Side Review")
print("="*70)

shutil.copy('app.py', f'app.py.bak_redesign2_{TS}')
print(f"📦 Backup: app.py.bak_redesign2_{TS}")

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Create the side-by-side template
# ═══════════════════════════════════════════════════════════════════
print("\n[1/3] Creating dept_review.html template ...")

TEMPLATE = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">📊 Side-by-Side Review</h1>
</div>

<!-- Employee header -->
<div class="card" style="margin-bottom:1rem;">
  <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:1rem; align-items:center;">
    <div>
      <h3 style="margin:0; font-size:1.1rem;">{{ employee.full_name }}</h3>
      <div style="font-size:.8rem; opacity:.7; margin-top:.2rem;">
        {{ employee.department or '—' }} • {{ employee.employee_code or employee.email }}
        • Submitted {{ assessment.created_at.strftime('%b %d, %Y') }}
      </div>
    </div>
    <div style="text-align:right;">
      <div style="font-size:.7rem; opacity:.6;">STAFF SELF RISK</div>
      <span style="padding:.3rem .7rem; border-radius:99px; font-weight:600; font-size:.85rem;
            background:{% if assessment.risk_level == 'critical' %}#dc262620; color:#dc2626
            {% elif assessment.risk_level == 'high' %}#ef444420; color:#ef4444
            {% elif assessment.risk_level == 'medium' %}#f59e0b20; color:#f59e0b
            {% else %}#22c55e20; color:#22c55e{% endif %};">
        {{ assessment.risk_level|upper if assessment.risk_level else 'N/A' }}
        • {{ '%.2f'|format(assessment.overall_score or 0) }}/5
      </span>
    </div>
  </div>
</div>

<!-- Info banner -->
<div style="background:linear-gradient(135deg, #3b82f615, transparent); border:1px solid #3b82f640; border-radius:10px; padding:.9rem 1.1rem; margin-bottom:1rem; font-size:.85rem;">
  💡 <strong>Review the staff's 7 dimensions on the left.</strong> 
  Rate each dimension on the right based on your observations.
  <strong style="color:#ef4444;"> If your rating differs by more than 2 points, you must add a note.</strong>
</div>

<form id="dept-review-form" onsubmit="return submitReview(event)">

<!-- Dimension comparison cards -->
<div id="dimensions-container">
  {% for dim in dimensions %}
  <div class="card dim-card" data-dimension="{{ dim.key }}" data-staff-score="{{ dim.staff_score }}" style="margin-bottom:.8rem;">
    <h4 style="margin:0 0 .7rem 0; font-size:.95rem; display:flex; align-items:center; gap:.5rem;">
      <span style="font-size:1.1rem;">{{ dim.icon }}</span>
      {{ dim.label }}
    </h4>
    
    <div style="display:grid; grid-template-columns: 1fr 1fr; gap:1rem;">
      
      <!-- LEFT: Staff -->
      <div style="background:var(--s2); padding:.9rem; border-radius:8px; border-left:3px solid #94a3b8;">
        <div style="font-size:.7rem; opacity:.65; text-transform:uppercase; font-weight:600; margin-bottom:.4rem;">
          👤 Staff Said
        </div>
        <div style="font-size:2rem; font-weight:700; color:{% if dim.staff_score >= 4 %}#22c55e{% elif dim.staff_score >= 3 %}#f59e0b{% else %}#ef4444{% endif %};">
          {{ '%.1f'|format(dim.staff_score) }}<span style="font-size:.9rem; opacity:.5;">/5</span>
        </div>
        {% if dim.staff_questions %}
        <details style="margin-top:.5rem; font-size:.75rem; opacity:.75;">
          <summary style="cursor:pointer;">View {{ dim.staff_questions|length }} answers</summary>
          <ul style="margin:.4rem 0 0 1rem; padding:0;">
            {% for q in dim.staff_questions %}
            <li style="margin:.2rem 0;">{{ q.text }}: <strong>{{ q.value }}/5</strong></li>
            {% endfor %}
          </ul>
        </details>
        {% endif %}
      </div>
      
      <!-- RIGHT: Manager -->
      <div style="background:var(--s2); padding:.9rem; border-radius:8px; border-left:3px solid #3b82f6;">
        <div style="font-size:.7rem; opacity:.65; text-transform:uppercase; font-weight:600; margin-bottom:.4rem;">
          👔 Your Rating
        </div>
        <div style="display:flex; align-items:center; gap:.7rem;">
          <input type="range" min="1" max="5" step="1" value="3" 
                 name="mgr_{{ dim.key }}" 
                 oninput="updateRating('{{ dim.key }}', this.value)"
                 style="flex:1;">
          <div id="rating-display-{{ dim.key }}" style="font-size:2rem; font-weight:700; min-width:60px; text-align:center; color:#f59e0b;">
            3<span style="font-size:.9rem; opacity:.5;">/5</span>
          </div>
        </div>
        <div id="gap-warning-{{ dim.key }}" style="font-size:.75rem; margin-top:.4rem; min-height:1.1rem;"></div>
      </div>
    </div>
    
    <!-- Dimension note (shown if gap > 2) -->
    <div id="note-section-{{ dim.key }}" style="display:none; margin-top:.7rem;">
      <label style="font-size:.78rem; opacity:.85; display:block; margin-bottom:.3rem;">
        🔴 <strong>Large gap detected.</strong> Please explain the difference:
      </label>
      <textarea name="note_{{ dim.key }}" rows="2" 
                placeholder="e.g., Staff overestimated their wellbeing — observed 3 sick leaves recently..."
                style="width:100%; padding:.5rem; background:var(--s2); border:1px solid #ef4444; border-radius:6px; color:var(--text); font-size:.82rem;"></textarea>
    </div>
  </div>
  {% endfor %}
</div>

<!-- Additional manager-only fields -->
<div class="card" style="margin-top:1rem;">
  <h3 style="margin:0 0 .8rem 0; font-size:.95rem;">📋 Additional Manager Evaluation</h3>
  
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:1rem;">
    
    <div>
      <label style="font-size:.78rem; opacity:.8;">Quality of Work <span style="opacity:.5;">(1-5)</span></label>
      <select name="quality_of_work" required style="width:100%; padding:.5rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem;">
        <option value="">Select...</option>
        <option value="5">5 - Excellent</option>
        <option value="4">4 - Above average</option>
        <option value="3" selected>3 - Meets expectations</option>
        <option value="2">2 - Below average</option>
        <option value="1">1 - Poor</option>
      </select>
    </div>
    
    <div>
      <label style="font-size:.78rem; opacity:.8;">Reliability <span style="opacity:.5;">(1-5)</span></label>
      <select name="reliability_score" required style="width:100%; padding:.5rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem;">
        <option value="">Select...</option>
        <option value="5">5 - Always reliable</option>
        <option value="4">4 - Very reliable</option>
        <option value="3" selected>3 - Generally reliable</option>
        <option value="2">2 - Sometimes unreliable</option>
        <option value="1">1 - Often unreliable</option>
      </select>
    </div>
    
    <div>
      <label style="font-size:.78rem; opacity:.8;">Goal Achievement % <span style="opacity:.5;">(0-100)</span></label>
      <input type="number" name="goal_achievement_pct" min="0" max="100" value="70" required 
             style="width:100%; padding:.5rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem;">
    </div>
    
    <div>
      <label style="font-size:.78rem; opacity:.8;">Initiative Shown <span style="opacity:.5;">(1-5)</span></label>
      <select name="initiative_shown" required style="width:100%; padding:.5rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem;">
        <option value="5">5 - Highly proactive</option>
        <option value="4">4 - Proactive</option>
        <option value="3" selected>3 - Average initiative</option>
        <option value="2">2 - Reactive</option>
        <option value="1">1 - Passive</option>
      </select>
    </div>
    
    <div>
      <label style="font-size:.78rem; opacity:.8;">Skills Proficiency <span style="opacity:.5;">(1-5)</span></label>
      <select name="skills_proficiency" required style="width:100%; padding:.5rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem;">
        <option value="5">5 - Expert</option>
        <option value="4">4 - Proficient</option>
        <option value="3" selected>3 - Competent</option>
        <option value="2">2 - Developing</option>
        <option value="1">1 - Needs training</option>
      </select>
    </div>
    
    <div>
      <label style="font-size:.78rem; opacity:.8;">Visible Disengagement?</label>
      <select name="visible_disengagement" style="width:100%; padding:.5rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem;">
        <option value="0" selected>No - Engaged</option>
        <option value="1">Yes - Withdrawn/disengaged</option>
      </select>
    </div>
  </div>
  
  <div style="margin-top:1rem;">
    <label style="font-size:.78rem; opacity:.8;">Manager Recommendation</label>
    <select name="manager_recommendation" required style="width:100%; padding:.55rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem;">
      <option value="retain_priority">🟢 Retain (Priority - High performer)</option>
      <option value="retain_standard" selected>🟢 Retain (Standard)</option>
      <option value="monitor">🟡 Monitor (Watch closely)</option>
      <option value="high_risk">🟠 High Risk (Needs intervention)</option>
      <option value="let_go">🔴 Let Go (Recommend termination)</option>
    </select>
  </div>
  
  <div style="margin-top:.8rem;">
    <label style="font-size:.78rem; opacity:.8;">General Notes <span style="opacity:.5;">(visible to HR Officer + HR Head)</span></label>
    <textarea name="general_notes" rows="3" 
              placeholder="Overall observations about this team member..."
              style="width:100%; padding:.55rem; background:var(--s2); border:1px solid var(--bd); border-radius:6px; color:var(--text); margin-top:.3rem; font-size:.85rem;"></textarea>
  </div>
</div>

<!-- Submit -->
<div style="margin-top:1.3rem; display:flex; gap:.7rem; align-items:center;">
  <button type="submit" id="submit-btn" style="padding:.7rem 1.5rem; background:#3b82f6; color:white; border:none; border-radius:8px; font-weight:600; cursor:pointer; font-size:.9rem;">
    📊 Submit Review & Continue to Prediction →
  </button>
  <span id="submit-status" style="font-size:.8rem; opacity:.7;"></span>
</div>

</form>

<script>
const dimensions = {{ dimensions|tojson }};

function updateRating(key, val) {
  val = parseInt(val);
  const display = document.getElementById('rating-display-' + key);
  const card = document.querySelector(`[data-dimension="${key}"]`);
  const staffScore = parseFloat(card.dataset.staffScore);
  
  // Color
  let color = '#ef4444';
  if (val >= 4) color = '#22c55e';
  else if (val >= 3) color = '#f59e0b';
  display.style.color = color;
  display.innerHTML = val + '<span style="font-size:.9rem; opacity:.5;">/5</span>';
  
  // Gap detection
  const gap = Math.abs(val - staffScore);
  const gapEl = document.getElementById('gap-warning-' + key);
  const noteSection = document.getElementById('note-section-' + key);
  
  if (gap > 2) {
    gapEl.innerHTML = `🔴 <strong style="color:#ef4444;">Large gap: ${gap.toFixed(1)} points</strong> — note required`;
    noteSection.style.display = 'block';
    const textarea = noteSection.querySelector('textarea');
    textarea.required = true;
  } else if (gap > 1) {
    gapEl.innerHTML = `🟡 <strong style="color:#f59e0b;">Moderate gap: ${gap.toFixed(1)} points</strong>`;
    noteSection.style.display = 'none';
    const textarea = noteSection.querySelector('textarea');
    textarea.required = false;
  } else {
    gapEl.innerHTML = `✅ <span style="color:#22c55e;">Aligned (gap: ${gap.toFixed(1)})</span>`;
    noteSection.style.display = 'none';
    const textarea = noteSection.querySelector('textarea');
    textarea.required = false;
  }
}

// Trigger initial update for all dimensions
window.addEventListener('DOMContentLoaded', () => {
  dimensions.forEach(d => updateRating(d.key, 3));
});

async function submitReview(e) {
  e.preventDefault();
  const form = document.getElementById('dept-review-form');
  const fd = new FormData(form);
  fd.append('assessment_id', {{ assessment.id }});
  fd.append('employee_id', {{ employee.id }});
  
  const btn = document.getElementById('submit-btn');
  const status = document.getElementById('submit-status');
  btn.disabled = true;
  status.innerHTML = '⏳ Submitting...';
  
  try {
    const res = await fetch('/api/dept-review/submit', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      status.innerHTML = '✅ Review saved! Redirecting to prediction form...';
      setTimeout(() => {
        location.href = data.next_url || '/dashboard';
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

with open('templates/staff/dept_review.html', 'w') as f:
    f.write(TEMPLATE)
print("   ✓ templates/staff/dept_review.html")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Add route + API to app.py
# ═══════════════════════════════════════════════════════════════════
print("\n[2/3] Adding /dept-review route + API ...")

with open('app.py') as f:
    code = f.read()

if 'def dept_review_page' not in code:
    ROUTES = '''

# ═══════════════════════════════════════════════════════════════════
# 🎯 PHASE 2: SIDE-BY-SIDE DEPT HEAD REVIEW
# ═══════════════════════════════════════════════════════════════════

# Dimension definitions: staff column → manager column → label/icon
DIMENSION_MAP = [
    {'key': 'purpose',     'staff_col': 'purpose_score',     'mgr_col': 'mgr_purpose',     'label': 'Purpose & Meaning',  'icon': '🎯'},
    {'key': 'clarity',     'staff_col': 'clarity_score',     'mgr_col': 'mgr_clarity',     'label': 'Clarity & Direction', 'icon': '🧭'},
    {'key': 'growth',      'staff_col': 'growth_score',      'mgr_col': 'mgr_growth',      'label': 'Growth & Development','icon': '📈'},
    {'key': 'empowerment', 'staff_col': 'empowerment_score', 'mgr_col': 'mgr_empowerment', 'label': 'Empowerment',         'icon': '⚡'},
    {'key': 'connection',  'staff_col': 'connection_score',  'mgr_col': 'mgr_connection',  'label': 'Connection & Belonging','icon': '🤝'},
    {'key': 'wellbeing',   'staff_col': 'wellbeing_score',   'mgr_col': 'mgr_wellbeing',   'label': 'Wellbeing',           'icon': '💚'},
    {'key': 'recognition', 'staff_col': 'recognition_score', 'mgr_col': 'mgr_recognition', 'label': 'Recognition',         'icon': '🏆'},
]


@app.route('/dept-review/<int:assessment_id>')
@login_required
def dept_review_page(assessment_id):
    """Side-by-side review: staff self-assessment vs dept head ratings."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ You do not have permission to review assessments', 'error')
        return redirect(url_for('dashboard'))
    
    # Fetch assessment + employee
    assessment = safe_query("""
        SELECT a.*, u.full_name, u.email, u.department, u.employee_code, u.institution_id AS emp_inst_id
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        WHERE a.id = %s
    """, (assessment_id,), one=True, default=None)
    
    if not assessment:
        flash('⛔ Assessment not found', 'error')
        return redirect(url_for('dashboard'))
    
    # Cross-institution check
    if assessment.get('emp_inst_id') != iid and role != 'super_admin':
        try:
            log_security_incident('cross_dept_access_attempt', 'critical',
                                 f'Cross-institution dept review attempt for assessment {assessment_id}',
                                 target_resource=f'assessment:{assessment_id}')
        except Exception:
            pass
        flash('⛔ Cross-institution access denied', 'error')
        return redirect(url_for('dashboard'))
    
    # Cross-department check for dept_head
    if role == 'dept_head':
        my_dept = safe_query("SELECT department FROM users WHERE id=%s", (uid,),
                            one=True, default={}).get('department')
        if assessment.get('department') != my_dept:
            flash('⛔ You can only review employees in your department', 'error')
            return redirect(url_for('dashboard'))
    
    # Build employee dict
    employee = {
        'id': assessment.get('user_id'),
        'full_name': assessment.get('full_name'),
        'email': assessment.get('email'),
        'department': assessment.get('department'),
        'employee_code': assessment.get('employee_code'),
    }
    
    # Build dimensions list for template
    dimensions = []
    for d in DIMENSION_MAP:
        dimensions.append({
            'key': d['key'],
            'label': d['label'],
            'icon': d['icon'],
            'staff_score': float(assessment.get(d['staff_col']) or 3),
            'staff_questions': [],  # Could be populated from individual Q answers
        })
    
    audit_action('quick_review_view', target_employee_id=assessment.get('user_id'),
                target_resource=f'dept_review:{assessment_id}')
    
    return render_template('staff/dept_review.html',
                          assessment=assessment, employee=employee, dimensions=dimensions)


@app.route('/api/dept-review/submit', methods=['POST'])
@login_required
def api_dept_review_submit():
    """Save the dept head review with side-by-side ratings."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        return jsonify({'success': False, 'message': 'Permission denied'}), 403
    
    try:
        assessment_id = int(request.form.get('assessment_id'))
        employee_id = int(request.form.get('employee_id'))
        
        # Rate limit
        try:
            ok, reason = check_rate_limit(uid, 'dept_review', min_seconds_between=10, max_per_24h=100)
            if not ok:
                return jsonify({'success': False, 'message': reason}), 429
        except Exception:
            pass
        
        # Verify assessment
        assess = safe_query("""
            SELECT a.id, a.user_id, a.institution_id, a.workflow_status, a.is_frozen,
                   u.department, u.institution_id AS emp_inst_id
            FROM employee_self_assessments a
            JOIN users u ON u.id = a.user_id
            WHERE a.id = %s
        """, (assessment_id,), one=True, default=None)
        
        if not assess:
            return jsonify({'success': False, 'message': 'Assessment not found'}), 404
        
        if assess.get('emp_inst_id') != iid and role != 'super_admin':
            return jsonify({'success': False, 'message': 'Cross-institution denied'}), 403
        
        if assess.get('is_frozen'):
            return jsonify({'success': False, 'message': 'Assessment is frozen'}), 403
        
        # Collect dimension ratings + notes
        dim_ratings = {}
        dim_notes_combined = []
        for d in DIMENSION_MAP:
            val = request.form.get(f"mgr_{d['key']}")
            note = request.form.get(f"note_{d['key']}", '').strip()
            if val:
                try:
                    dim_ratings[d['mgr_col']] = int(val)
                except ValueError:
                    dim_ratings[d['mgr_col']] = 3
            if note:
                dim_notes_combined.append(f"[{d['label']}]: {note}")
        
        dim_notes_text = "\\n".join(dim_notes_combined) if dim_notes_combined else None
        
        # Collect manager fields
        try:
            quality = int(request.form.get('quality_of_work', 3))
            reliability = int(request.form.get('reliability_score', 3))
            initiative = int(request.form.get('initiative_shown', 3))
            skills = int(request.form.get('skills_proficiency', 3))
            goal_pct = int(request.form.get('goal_achievement_pct', 70))
            disengagement = request.form.get('visible_disengagement', '0') == '1'
            recommendation = request.form.get('manager_recommendation', 'retain_standard')
            general_notes = request.form.get('general_notes', '').strip() or None
        except ValueError as e:
            return jsonify({'success': False, 'message': f'Invalid input: {e}'}), 400
        
        # Detect anomalies
        try:
            values_for_anomaly = {
                'quality_of_work': quality, 'reliability_score': reliability,
                'manager_recommendation': recommendation,
                'visible_disengagement': disengagement,
            }
            anomaly_score, anomaly_flags = detect_mgr360_anomalies(values_for_anomaly, uid, iid)
        except Exception:
            anomaly_score, anomaly_flags = 0.0, []
        
        # Compute review cycle
        from datetime import datetime as _dt
        now = _dt.now()
        quarter = (now.month - 1) // 3 + 1
        review_cycle = f"{now.year}-Q{quarter}"
        
        # Compute hash
        try:
            all_values = dict(dim_ratings)
            all_values.update({'quality': quality, 'reliability': reliability,
                              'recommendation': recommendation})
            content_hash = compute_content_hash(all_values)
        except Exception:
            content_hash = None
        
        # Insert into manager_360_inputs
        cursor = get_db().cursor()
        cursor.execute("""
            INSERT INTO manager_360_inputs (
                employee_id, institution_id, manager_id, assessment_id,
                quality_of_work, skills_proficiency, initiative_shown,
                reliability_score, goal_achievement_pct,
                visible_disengagement, manager_recommendation,
                confidential_notes,
                mgr_purpose, mgr_clarity, mgr_growth, mgr_empowerment,
                mgr_connection, mgr_wellbeing, mgr_recognition,
                dimension_notes,
                content_hash, submission_ip, anomaly_score, anomaly_flags,
                review_cycle
            ) VALUES (
                %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s,
                %s,
                %s, %s, %s, %s,
                %s
            )
        """, (
            employee_id, iid, uid, assessment_id,
            quality, skills, initiative, reliability, goal_pct,
            disengagement, recommendation, general_notes,
            dim_ratings.get('mgr_purpose'), dim_ratings.get('mgr_clarity'),
            dim_ratings.get('mgr_growth'), dim_ratings.get('mgr_empowerment'),
            dim_ratings.get('mgr_connection'), dim_ratings.get('mgr_wellbeing'),
            dim_ratings.get('mgr_recognition'),
            dim_notes_text,
            content_hash, request.remote_addr, anomaly_score,
            _json_str.dumps(anomaly_flags) if anomaly_flags else None,
            review_cycle
        ))
        new_mgr360_id = cursor.lastrowid
        get_db().commit()
        cursor.close()
        
        # Update assessment status + link
        execute("""
            UPDATE employee_self_assessments
            SET workflow_status = 'dept_reviewed',
                active_mgr360_id = %s
            WHERE id = %s
        """, (new_mgr360_id, assessment_id))
        
        # Audit
        try:
            audit_action('mgr360_submit', target_employee_id=employee_id,
                        target_resource=f'mgr360:{new_mgr360_id}',
                        metadata={
                            'recommendation': recommendation,
                            'review_cycle': review_cycle,
                            'anomaly_score': anomaly_score,
                            'has_notes': bool(dim_notes_text),
                        },
                        risk_level='high' if recommendation == 'let_go' else 'low')
        except Exception:
            pass
        
        # Determine next URL
        next_url = url_for('prediction_form_page', assessment_id=assessment_id)
        
        return jsonify({
            'success': True,
            'mgr360_id': new_mgr360_id,
            'next_url': next_url,
            'message': 'Review saved'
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
            print("   ✓ Routes added")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_redesign2_{TS}', 'app.py')
            exit(1)
else:
    print("   ⏭️  Already present")

# ═══════════════════════════════════════════════════════════════════
# STEP 3: Update sidebar - add link
# ═══════════════════════════════════════════════════════════════════
print("\n[3/3] Sidebar will be updated in cleanup phase 7 ...")

print("\n" + "="*70)
print("✅ PHASE 2 COMPLETE")
print("="*70)
print(f"""
📊 Side-by-Side Review:
   ✓ Route: /dept-review/<assessment_id>
   ✓ API: /api/dept-review/submit
   ✓ Template: templates/staff/dept_review.html
   ✓ 7 dimensions side-by-side comparison
   ✓ Discrepancy detection (>2 gap = mandatory note)
   ✓ Auto-redirects to prediction form after submit
   ✓ Sets workflow_status: dept_reviewed

📦 Backup: app.py.bak_redesign2_{TS}

➡️  Next: 03_HYBRID_PREDICTION.py
""")
