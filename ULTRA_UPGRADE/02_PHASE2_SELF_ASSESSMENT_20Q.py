"""
═══════════════════════════════════════════════════════════════════════
PHASE 2: SELF-ASSESSMENT 12Q → 20Q (Microsoft Viva 6-Elements)
═══════════════════════════════════════════════════════════════════════
Aligned with:
  - Microsoft Viva Glint People Success Elements (Purpose, Clarity, Growth, 
    Empowerment, Connection, Wellbeing)
  - Gallup Q12+ extras (Respect, Feedback)
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("📋 PHASE 2: Self-Assessment Expansion to 20 Questions")
print("="*70)

# Backup
shutil.copy('app.py', f'app.py.bak_ultra_phase2_{TS}')
print(f"📦 Backup: app.py.bak_ultra_phase2_{TS}")

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Update my_assessment.html with new 20Q form
# ═══════════════════════════════════════════════════════════════════
print("\n[1/3] Creating new 20-question my_assessment.html ...")

MY_ASSESSMENT_20Q = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">📋 Self-Assessment</h1>
</div>

<div style="background:linear-gradient(135deg, #22c55e15, transparent); border:1px solid #22c55e40; border-radius:14px; padding:1.5rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .4rem 0; color:#22c55e;">Workplace Wellbeing Assessment</h3>
  <p style="margin:0; opacity:.85; font-size:.9rem;">
    20 questions across 7 dimensions • ~7 minutes • Based on <strong>Microsoft Viva People Success Elements</strong> & <strong>Gallup Q12+</strong>
  </p>
  <p style="margin:.5rem 0 0 0; opacity:.7; font-size:.8rem;">
    Scale: <span style="color:#ef4444;">1</span> Strongly Disagree → <span style="color:#22c55e;">5</span> Strongly Agree
  </p>
</div>

{% if recent %}
<div class="card" style="border-left:3px solid #f59e0b; margin-bottom:1rem;">
  <p style="margin:0; font-size:.85rem;">
    ⏳ <strong>Last submission:</strong> {{ recent.created_at.strftime('%b %d, %Y') }} — Status: <strong>{{ recent.workflow_status|replace('_',' ')|title }}</strong>
  </p>
</div>
{% endif %}

<!-- Progress indicator -->
<div id="progressIndicator" style="position:sticky; top:0; z-index:10; background:var(--s2); border:1px solid var(--bd); border-radius:8px; padding:.6rem 1rem; margin-bottom:1rem; display:flex; justify-content:space-between; align-items:center;">
  <span style="font-size:.85rem;"><strong id="answeredCount">0</strong> / 20 answered</span>
  <div style="flex:1; max-width:300px; margin:0 1rem; background:var(--s); height:6px; border-radius:99px; overflow:hidden;">
    <div id="progressBar" style="background:linear-gradient(90deg, #22c55e, #06b6d4); height:100%; width:0%; transition:width .3s;"></div>
  </div>
  <span id="progressPct" style="font-size:.85rem; font-weight:600;">0%</span>
</div>

<form id="assessmentForm" onsubmit="event.preventDefault(); submitAssessment();">

  {% set dimensions = [
    ('🎯', 'Purpose', '#a855f7', 'How meaningful is your work?', [
      ('purpose_q1', 'My work has meaningful impact'),
      ('purpose_q2', 'I understand how my work contributes to organizational mission')
    ]),
    ('🧭', 'Clarity', '#3b82f6', 'How clear are your role and goals?', [
      ('clarity_q1', 'I understand what success looks like in my role'),
      ('clarity_q2', 'My priorities and goals are clear')
    ]),
    ('📈', 'Growth', '#f59e0b', 'Workday 2025: #1 reason top performers quit', [
      ('growth_q1', 'I see a credible career path here'),
      ('growth_q2', 'I receive opportunities to learn and develop'),
      ('growth_q3', 'Someone has talked to me about my progress recently')
    ]),
    ('💪', 'Empowerment', '#06b6d4', 'Do you have what you need to succeed?', [
      ('empowerment_q1', 'I have the resources to do my best work'),
      ('empowerment_q2', 'I have autonomy in how I do my work'),
      ('empowerment_q3', 'I am trusted to make decisions in my role')
    ]),
    ('🤝', 'Connection', '#ec4899', 'Do you feel connected and valued?', [
      ('connection_q1', 'I feel a sense of belonging at work'),
      ('connection_q2', 'My manager genuinely cares about me'),
      ('connection_q3', 'I have meaningful relationships at work'),
      ('connection_q4', 'I would recommend this institution as a great place to work (eNPS)')
    ]),
    ('🌱', 'Wellbeing', '#22c55e', 'How is your physical and mental wellness?', [
      ('wellbeing_q1', 'I can manage stress effectively at work'),
      ('wellbeing_q2', 'I maintain healthy work-life balance'),
      ('wellbeing_q3', 'I feel physically and mentally well at work'),
      ('wellbeing_q4', 'I feel safe to express concerns')
    ]),
    ('⭐', 'Respect & Feedback', '#eab308', 'Gallup Q12+ enhancements (2024)', [
      ('respect_q1', 'I am treated with respect at work'),
      ('feedback_q1', 'I receive meaningful feedback regularly')
    ])
  ] %}

  {% for icon, title, color, subtitle, questions in dimensions %}
  <div class="card" style="border-left:3px solid {{ color }}; margin-bottom:.8rem;">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:.5rem;">
      <h3 style="margin:0; color:{{ color }}; font-size:.95rem; display:flex; align-items:center; gap:.5rem;">
        <span>{{ icon }}</span> {{ title }}
        <span style="font-size:.7rem; opacity:.5; font-weight:normal;">({{ questions|length }} Q)</span>
      </h3>
      <span style="font-size:.7rem; opacity:.55; font-style:italic;">{{ subtitle }}</span>
    </div>
    
    {% for qkey, qtext in questions %}
    <div style="padding:.6rem 0;{% if not loop.last %} border-bottom:1px dashed var(--bd);{% endif %} display:flex; align-items:center; gap:1rem; flex-wrap:wrap;">
      <label style="flex:1; min-width:240px; font-size:.85rem; opacity:.9;">{{ qtext }}</label>
      <div class="rating-row" data-q="{{ qkey }}">
        {% for val in [1,2,3,4,5] %}
        <label class="rating-box" data-val="{{ val }}">
          <input type="radio" name="{{ qkey }}" value="{{ val }}" required>
          <span>{{ val }}</span>
        </label>
        {% endfor %}
      </div>
    </div>
    {% endfor %}
  </div>
  {% endfor %}

  <!-- Open-ended (Microsoft Viva style) -->
  <div class="card" style="border-left:3px solid #22d3ee; margin-bottom:1rem;">
    <h3 style="margin:0 0 .6rem 0; color:#22d3ee; font-size:.95rem;">
      💬 Improvement Suggestion <span style="font-size:.7rem; opacity:.5; font-weight:normal;">(Optional)</span>
    </h3>
    <p style="margin:0 0 .5rem 0; font-size:.78rem; opacity:.7; font-style:italic;">
      What's the <strong>one thing</strong> we could change to make this a better workplace?
    </p>
    <textarea name="improvement_suggestion" rows="3" placeholder="Share your most impactful suggestion..." style="width:100%; padding:.6rem; background:var(--s); color:var(--text); border:1px solid var(--bd); border-radius:6px; font-family:inherit; font-size:.85rem; box-sizing:border-box; resize:vertical;"></textarea>
  </div>

  <div class="card" style="border-left:3px solid #94a3b8; margin-bottom:1rem;">
    <h3 style="margin:0 0 .6rem 0; opacity:.7; font-size:.9rem;">📝 Additional Feedback <span style="font-size:.7rem; opacity:.5; font-weight:normal;">(Optional)</span></h3>
    <textarea name="open_feedback" rows="2" placeholder="Any other thoughts or concerns..." style="width:100%; padding:.6rem; background:var(--s); color:var(--text); border:1px solid var(--bd); border-radius:6px; font-family:inherit; font-size:.85rem; box-sizing:border-box; resize:vertical;"></textarea>
  </div>

  <div style="display:flex; justify-content:space-between; align-items:center; padding:.5rem 0;">
    <a href="{{ url_for('my_profile') }}" style="padding:.55rem 1.1rem; background:var(--s); border:1px solid var(--bd); color:var(--text); text-decoration:none; border-radius:8px; font-size:.85rem;">← Cancel</a>
    <button type="submit" id="submitBtn" style="padding:.7rem 2rem; background:#22c55e; color:white; border:none; border-radius:8px; font-size:.9rem; font-weight:600; cursor:pointer; opacity:.5;" disabled>
      ✓ Submit Assessment
    </button>
  </div>
</form>

{% if history %}
<div class="card" style="margin-top:1rem;">
  <h3 style="margin:0 0 .7rem 0; opacity:.6; font-size:.9rem;">📅 Assessment History</h3>
  {% for h in history %}
  <div style="display:flex; justify-content:space-between; align-items:center; padding:.4rem 0;{% if not loop.last %} border-bottom:1px solid var(--bd);{% endif %} font-size:.82rem;">
    <span style="opacity:.75;">{{ h.created_at.strftime('%b %d, %Y') }}</span>
    <span style="font-weight:600; color:{% if h.risk_level=='low' %}#22c55e{% elif h.risk_level=='medium' %}#f59e0b{% else %}#ef4444{% endif %};">
      {{ h.risk_level|upper if h.risk_level else '—' }} • {{ "%.1f"|format(h.overall_score or 0) }}
    </span>
    <span style="opacity:.55; font-size:.72rem;">{{ h.workflow_status|replace('_',' ')|title if h.workflow_status else 'New' }}</span>
  </div>
  {% endfor %}
</div>
{% endif %}

<style>
.rating-row {
  display: flex;
  gap: .35rem;
  flex-shrink: 0;
}
.rating-box {
  position: relative;
  cursor: pointer;
  width: 38px;
}
.rating-box input[type="radio"] {
  position: absolute;
  opacity: 0;
  pointer-events: none;
  width: 1px;
  height: 1px;
}
.rating-box > span {
  display: block;
  text-align: center;
  padding: .4rem 0;
  background: var(--s);
  border: 1px solid var(--bd);
  border-radius: 6px;
  font-size: .85rem;
  font-weight: 500;
  transition: all .12s ease;
  user-select: none;
}
.rating-box:hover > span {
  border-color: #3b82f6;
  background: #3b82f615;
}
.rating-box input[type="radio"]:checked + span {
  background: #3b82f6;
  border-color: #3b82f6;
  color: white;
  font-weight: 700;
}
.rating-box[data-val="1"] input:checked + span,
.rating-box[data-val="2"] input:checked + span {
  background: #ef4444;
  border-color: #ef4444;
}
.rating-box[data-val="4"] input:checked + span,
.rating-box[data-val="5"] input:checked + span {
  background: #22c55e;
  border-color: #22c55e;
}
</style>

<script>
// Live progress tracking
function updateProgress() {
  const total = 20;
  const answered = document.querySelectorAll('input[type="radio"]:checked').length;
  const pct = Math.round((answered / total) * 100);
  document.getElementById('answeredCount').textContent = answered;
  document.getElementById('progressBar').style.width = pct + '%';
  document.getElementById('progressPct').textContent = pct + '%';
  
  const btn = document.getElementById('submitBtn');
  if (answered === total) {
    btn.disabled = false;
    btn.style.opacity = '1';
  } else {
    btn.disabled = true;
    btn.style.opacity = '.5';
  }
}
document.addEventListener('change', function(e) {
  if (e.target.type === 'radio') updateProgress();
});

async function submitAssessment() {
  const groups = document.querySelectorAll('.rating-row');
  for (const g of groups) {
    if (!g.querySelector('input:checked')) {
      alert('Please answer all 20 questions');
      g.scrollIntoView({behavior:'smooth', block:'center'});
      g.style.outline = '2px solid #ef4444';
      g.style.outlineOffset = '4px';
      setTimeout(() => g.style.outline = '', 2000);
      return;
    }
  }
  
  const btn = document.getElementById('submitBtn');
  btn.disabled = true;
  btn.innerHTML = '⏳ Submitting...';
  
  const fd = new FormData(document.getElementById('assessmentForm'));
  try {
    const res = await fetch('/api/assessment/submit-v2', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      alert(`✓ Submitted!\\n\\nOverall: ${data.score}/5.0\\nRisk Level: ${data.risk_level.toUpperCase()}\\n\\nTop dimensions:\\n${data.dimension_summary || ''}`);
      location.href = '/my-profile';
    } else {
      alert(data.message || 'Error');
      btn.disabled = false;
      btn.innerHTML = '✓ Submit Assessment';
    }
  } catch (e) {
    alert('Network error: ' + e.message);
    btn.disabled = false;
    btn.innerHTML = '✓ Submit Assessment';
  }
}
</script>
{% endblock %}
'''

os.makedirs('templates/staff', exist_ok=True)
shutil.copy('templates/staff/my_assessment.html', f'templates/staff/my_assessment.html.bak_ultra_{TS}')
with open('templates/staff/my_assessment.html', 'w') as f:
    f.write(MY_ASSESSMENT_20Q)
print("   ✓ templates/staff/my_assessment.html updated (20 questions)")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Add new API endpoint /api/assessment/submit-v2 to app.py
# ═══════════════════════════════════════════════════════════════════
print("\n[2/3] Adding /api/assessment/submit-v2 endpoint ...")

with open('app.py') as f:
    code = f.read()

if 'def api_assessment_submit_v2' not in code:
    NEW_API = '''

@app.route('/api/assessment/submit-v2', methods=['POST'])
@login_required
def api_assessment_submit_v2():
    """
    Submit new 20-question self-assessment (Microsoft Viva 6-Elements + Gallup Q12+)
    """
    uid = session.get('user_id')
    iid = session.get('institution_id')
    
    try:
        # Collect all 20 question responses
        questions = {
            'purpose': ['purpose_q1', 'purpose_q2'],
            'clarity': ['clarity_q1', 'clarity_q2'],
            'growth': ['growth_q1', 'growth_q2', 'growth_q3'],
            'empowerment': ['empowerment_q1', 'empowerment_q2', 'empowerment_q3'],
            'connection': ['connection_q1', 'connection_q2', 'connection_q3', 'connection_q4'],
            'wellbeing': ['wellbeing_q1', 'wellbeing_q2', 'wellbeing_q3', 'wellbeing_q4'],
            'respect_feedback': ['respect_q1', 'feedback_q1']
        }
        
        answers = {}
        dimension_scores = {}
        
        for dim, qs in questions.items():
            dim_total = 0
            for q in qs:
                val = request.form.get(q)
                if not val:
                    return jsonify({'success': False, 'message': f'Missing answer for {q}'}), 400
                val_int = int(val)
                if val_int < 1 or val_int > 5:
                    return jsonify({'success': False, 'message': f'Invalid value for {q}'}), 400
                answers[q] = val_int
                dim_total += val_int
            dimension_scores[f'{dim}_score'] = round(dim_total / len(qs), 2)
        
        # Compute overall score
        overall_score = round(sum(dimension_scores.values()) / len(dimension_scores), 2)
        
        # Determine risk level based on overall
        if overall_score >= 4.0:
            risk_level = 'low'
        elif overall_score >= 3.0:
            risk_level = 'medium'
        elif overall_score >= 2.0:
            risk_level = 'high'
        else:
            risk_level = 'critical'
        
        # Additional: identify weakest dimension as risk amplifier
        weakest_dim = min(dimension_scores, key=dimension_scores.get)
        weakest_score = dimension_scores[weakest_dim]
        if weakest_score < 2.5 and risk_level == 'medium':
            risk_level = 'high'  # Amplify if any dimension critically low
        
        # Open feedback
        improvement_suggestion = request.form.get('improvement_suggestion', '').strip() or None
        open_feedback = request.form.get('open_feedback', '').strip() or None
        
        # Also fill legacy columns for backward compat
        # Legacy mapping: purpose_q1 → js_q1 etc (approximate)
        legacy_map = {
            'js_q1': answers.get('purpose_q1'),
            'js_q2': answers.get('clarity_q1'),
            'js_q3': answers.get('clarity_q2'),
            'wlb_q1': answers.get('wellbeing_q2'),
            'wlb_q2': answers.get('wellbeing_q1'),
            'mgr_q1': answers.get('connection_q2'),
            'mgr_q2': answers.get('feedback_q1'),
            'cg_q1': answers.get('growth_q1'),
            'cg_q2': answers.get('growth_q2'),
            'cf_q1': 3,  # No compensation Q in new survey; default neutral
            'em_q1': answers.get('connection_q1'),
            'em_q2': answers.get('connection_q4'),
        }
        
        legacy_scores = {
            'js_score': round((legacy_map['js_q1'] + legacy_map['js_q2'] + legacy_map['js_q3']) / 3, 2),
            'wlb_score': round((legacy_map['wlb_q1'] + legacy_map['wlb_q2']) / 2, 2),
            'mgr_score': round((legacy_map['mgr_q1'] + legacy_map['mgr_q2']) / 2, 2),
            'cg_score': round((legacy_map['cg_q1'] + legacy_map['cg_q2']) / 2, 2),
            'cf_score': 3.0,
            'em_score': round((legacy_map['em_q1'] + legacy_map['em_q2']) / 2, 2),
        }
        
        # Insert into employee_self_assessments
        execute("""
            INSERT INTO employee_self_assessments (
                user_id, institution_id,
                js_q1, js_q2, js_q3, wlb_q1, wlb_q2, mgr_q1, mgr_q2,
                cg_q1, cg_q2, cf_q1, em_q1, em_q2,
                purpose_q1, purpose_q2, clarity_q1, clarity_q2,
                growth_q1, growth_q2, growth_q3,
                empowerment_q1, empowerment_q2, empowerment_q3,
                connection_q1, connection_q2, connection_q3, connection_q4,
                wellbeing_q1, wellbeing_q2, wellbeing_q3, wellbeing_q4,
                respect_q1, feedback_q1,
                purpose_score, clarity_score, growth_score, empowerment_score,
                connection_score, wellbeing_score, respect_feedback_score,
                js_score, wlb_score, mgr_score, cg_score, cf_score, em_score,
                overall_score, risk_level,
                open_feedback, improvement_suggestion,
                workflow_status, assessment_version, created_at
            ) VALUES (
                %s, %s,
                %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s,
                %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s,
                %s, %s, %s, %s, %s, %s,
                %s, %s,
                %s, %s,
                'submitted', '2.0', NOW()
            )
        """, (
            uid, iid,
            legacy_map['js_q1'], legacy_map['js_q2'], legacy_map['js_q3'],
            legacy_map['wlb_q1'], legacy_map['wlb_q2'],
            legacy_map['mgr_q1'], legacy_map['mgr_q2'],
            legacy_map['cg_q1'], legacy_map['cg_q2'], legacy_map['cf_q1'],
            legacy_map['em_q1'], legacy_map['em_q2'],
            answers['purpose_q1'], answers['purpose_q2'],
            answers['clarity_q1'], answers['clarity_q2'],
            answers['growth_q1'], answers['growth_q2'], answers['growth_q3'],
            answers['empowerment_q1'], answers['empowerment_q2'], answers['empowerment_q3'],
            answers['connection_q1'], answers['connection_q2'], answers['connection_q3'], answers['connection_q4'],
            answers['wellbeing_q1'], answers['wellbeing_q2'], answers['wellbeing_q3'], answers['wellbeing_q4'],
            answers['respect_q1'], answers['feedback_q1'],
            dimension_scores['purpose_score'], dimension_scores['clarity_score'],
            dimension_scores['growth_score'], dimension_scores['empowerment_score'],
            dimension_scores['connection_score'], dimension_scores['wellbeing_score'],
            dimension_scores['respect_feedback_score'],
            legacy_scores['js_score'], legacy_scores['wlb_score'], legacy_scores['mgr_score'],
            legacy_scores['cg_score'], legacy_scores['cf_score'], legacy_scores['em_score'],
            overall_score, risk_level,
            open_feedback, improvement_suggestion
        ))
        
        # Build dimension summary for response
        dim_labels = {
            'purpose_score': '🎯 Purpose',
            'clarity_score': '🧭 Clarity',
            'growth_score': '📈 Growth',
            'empowerment_score': '💪 Empowerment',
            'connection_score': '🤝 Connection',
            'wellbeing_score': '🌱 Wellbeing',
            'respect_feedback_score': '⭐ Respect/Feedback'
        }
        sorted_dims = sorted(dimension_scores.items(), key=lambda x: -x[1])[:3]
        dim_summary = '\\n'.join([f"  {dim_labels.get(k, k)}: {v}" for k, v in sorted_dims])
        
        return jsonify({
            'success': True,
            'message': 'Assessment submitted',
            'score': overall_score,
            'risk_level': risk_level,
            'dimensions': dimension_scores,
            'dimension_summary': dim_summary,
            'weakest_dimension': weakest_dim.replace('_', ' ').title()
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 400

'''
    # Insert before __main__
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + NEW_API + code[main_match.start():]
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("   ✓ /api/assessment/submit-v2 endpoint added")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_ultra_phase2_{TS}', 'app.py')
            exit(1)
else:
    print("   ⏭️  Endpoint already exists")

# ═══════════════════════════════════════════════════════════════════
# STEP 3: Update my_assessment route to pass new context
# ═══════════════════════════════════════════════════════════════════
print("\n[3/3] Verifying my_assessment route exists ...")
# The existing route should still work; just ensure it loads recent/history
with open('app.py') as f:
    code = f.read()

if 'def my_assessment' in code:
    print("   ✓ my_assessment route exists, frontend will use submit-v2 API")
else:
    print("   ⚠️ my_assessment route missing — may need to add it")

print("\n" + "="*70)
print("✅ PHASE 2 COMPLETE")
print("="*70)
print(f"""
📊 What was added:
   • Self-assessment expanded: 12 Q → 20 Q
   • New 7 dimensions (Microsoft Viva 6 + Gallup Q12+)
   • New API: /api/assessment/submit-v2
   • Backward compatible with legacy 12Q schema
   • Live progress indicator
   • Open-ended "improvement suggestion" field

📦 Backups:
   • app.py.bak_ultra_phase2_{TS}
   • templates/staff/my_assessment.html.bak_ultra_{TS}

➡️  Next: Run 03_PHASE3_MANAGER_360_INPUT.py
""")
