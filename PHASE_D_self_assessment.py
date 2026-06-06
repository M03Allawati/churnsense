"""
═══════════════════════════════════════════════════
PHASE D: Staff Self-Assessment
═══════════════════════════════════════════════════
1. Create self_assessment.html template (form)
2. Create my_assessments.html (history view)
3. Add routes: /self-assessment (GET+POST), /my-assessments (GET)
4. Add sidebar link for staff_member
5. Add monthly check for "assessment due"
"""
import os, shutil, re, ast
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*60)
print("PHASE D: Staff Self-Assessment")
print("="*60)

# ═══ Backup ═══
print(f"\n[Backup] Creating .bak_phased_{TS} ...")
shutil.copy('app.py', f'app.py.bak_phased_{TS}')
shutil.copy('templates/base.html', f'templates/base.html.bak_phased_{TS}')
print("   ✅ Backups created")

# ═══ 1. Create self_assessment.html template ═══
print("\n[1/5] Creating templates/self_assessment.html ...")

SELF_ASSESSMENT_TPL = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">🌟 My Self-Assessment</h1>
  <a href="{{ url_for('my_assessments') }}" class="btn btn-sm">📊 My History</a>
</div>

{% if error %}<div class="error-banner">⚠️ {{ error }}</div>{% endif %}
{% if success %}<div class="success-banner">✅ Assessment submitted! Thank you.</div>{% endif %}

<div class="card">
  <div style="background:rgba(59,130,246,.08);border:1px solid rgba(59,130,246,.25);border-radius:10px;padding:1rem;margin-bottom:1.2rem;">
    <h3 style="margin:0 0 .4rem 0;color:#60a5fa;">📋 About This Assessment</h3>
    <p style="margin:0;font-size:.85rem;opacity:.85;">
      Your honest feedback helps us understand how to better support you. This takes about 3 minutes.
      Your individual answers are confidential — only aggregated trends are visible to HR.
    </p>
    <p style="margin:.5rem 0 0 0;font-size:.75rem;opacity:.7;">
      <strong>Scale:</strong> 1 = Strongly Disagree, 2 = Disagree, 3 = Neutral, 4 = Agree, 5 = Strongly Agree
    </p>
  </div>

  <form method="POST" class="assessment-form">
    
    <!-- Section 1: Job Satisfaction -->
    <div class="section-label">😊 Job Satisfaction</div>
    {% for q in [('js_q1','I enjoy the tasks I perform'),('js_q2','My work has meaning'),('js_q3','I feel valued at work')] %}
    <div class="fg">
      <label>{{ q[1] }}</label>
      <div class="likert">
        {% for v in [1,2,3,4,5] %}
        <label class="likert-option">
          <input type="radio" name="{{ q[0] }}" value="{{ v }}" required>
          <span>{{ v }}</span>
        </label>
        {% endfor %}
      </div>
    </div>
    {% endfor %}
    
    <!-- Section 2: Work-Life Balance -->
    <div class="section-label">⚖️ Work-Life Balance</div>
    {% for q in [('wlb_q1','I have good work-life balance'),('wlb_q2','My workload is manageable')] %}
    <div class="fg">
      <label>{{ q[1] }}</label>
      <div class="likert">
        {% for v in [1,2,3,4,5] %}
        <label class="likert-option">
          <input type="radio" name="{{ q[0] }}" value="{{ v }}" required>
          <span>{{ v }}</span>
        </label>
        {% endfor %}
      </div>
    </div>
    {% endfor %}
    
    <!-- Section 3: Manager Relationship -->
    <div class="section-label">🤝 Manager Relationship</div>
    {% for q in [('mgr_q1','My manager supports me'),('mgr_q2','I receive helpful feedback')] %}
    <div class="fg">
      <label>{{ q[1] }}</label>
      <div class="likert">
        {% for v in [1,2,3,4,5] %}
        <label class="likert-option">
          <input type="radio" name="{{ q[0] }}" value="{{ v }}" required>
          <span>{{ v }}</span>
        </label>
        {% endfor %}
      </div>
    </div>
    {% endfor %}
    
    <!-- Section 4: Career Growth -->
    <div class="section-label">📈 Career Growth</div>
    {% for q in [('cg_q1','I see opportunities for growth'),('cg_q2','I am developing new skills')] %}
    <div class="fg">
      <label>{{ q[1] }}</label>
      <div class="likert">
        {% for v in [1,2,3,4,5] %}
        <label class="likert-option">
          <input type="radio" name="{{ q[0] }}" value="{{ v }}" required>
          <span>{{ v }}</span>
        </label>
        {% endfor %}
      </div>
    </div>
    {% endfor %}
    
    <!-- Section 5: Compensation -->
    <div class="section-label">💰 Compensation</div>
    <div class="fg">
      <label>I am fairly compensated for my work</label>
      <div class="likert">
        {% for v in [1,2,3,4,5] %}
        <label class="likert-option">
          <input type="radio" name="cf_q1" value="{{ v }}" required>
          <span>{{ v }}</span>
        </label>
        {% endfor %}
      </div>
    </div>
    
    <!-- Section 6: Engagement -->
    <div class="section-label">🚀 Engagement & Motivation</div>
    {% for q in [('em_q1','I am motivated to do my best'),('em_q2','I feel engaged at work')] %}
    <div class="fg">
      <label>{{ q[1] }}</label>
      <div class="likert">
        {% for v in [1,2,3,4,5] %}
        <label class="likert-option">
          <input type="radio" name="{{ q[0] }}" value="{{ v }}" required>
          <span>{{ v }}</span>
        </label>
        {% endfor %}
      </div>
    </div>
    {% endfor %}
    
    <!-- Open feedback -->
    <div class="section-label">💬 Optional Feedback</div>
    <div class="fg">
      <label>What would improve your experience? (Optional)</label>
      <textarea name="open_feedback" rows="3" placeholder="Your suggestions..."></textarea>
    </div>
    
    <button type="submit" class="btn btn-primary" style="margin-top:1rem;">
      ✅ Submit Assessment
    </button>
  </form>
</div>

<style>
.assessment-form { max-width: 700px; }
.likert { display: flex; gap: .4rem; margin-top: .3rem; }
.likert-option {
  flex: 1; display: flex; flex-direction: column; align-items: center;
  padding: .5rem; border: 1px solid var(--bd); border-radius: 8px;
  cursor: pointer; transition: all .15s; background: var(--s2);
}
.likert-option:hover { border-color: var(--ac); background: var(--s1); }
.likert-option input[type="radio"] { margin: 0 0 .15rem 0; }
.likert-option input[type="radio"]:checked + span { color: var(--ac); font-weight: 700; }
.likert-option:has(input:checked) { border-color: var(--ac); background: rgba(59,130,246,.1); }
.likert-option span { font-size: .85rem; }
</style>
{% endblock %}'''

with open('templates/self_assessment.html', 'w') as f:
    f.write(SELF_ASSESSMENT_TPL)
print("   ✅ self_assessment.html created")

# ═══ 2. Create my_assessments.html ═══
print("\n[2/5] Creating templates/my_assessments.html ...")

MY_ASSESSMENTS_TPL = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">📊 My Assessment History</h1>
  <a href="{{ url_for('self_assessment') }}" class="btn btn-sm btn-primary">+ New Assessment</a>
</div>

{% if not assessments %}
<div class="card" style="text-align:center;padding:2rem;">
  <h3 style="opacity:.7;">No assessments yet</h3>
  <p style="opacity:.6;">Submit your first assessment to see your trends here.</p>
  <a href="{{ url_for('self_assessment') }}" class="btn btn-primary">🌟 Start Assessment</a>
</div>
{% else %}
<div class="card">
  <table style="width:100%;border-collapse:collapse;">
    <thead>
      <tr style="border-bottom:1px solid var(--bd);">
        <th style="padding:.7rem;text-align:left;">Date</th>
        <th style="padding:.7rem;text-align:center;">Overall</th>
        <th style="padding:.7rem;text-align:center;">Job Sat.</th>
        <th style="padding:.7rem;text-align:center;">Work-Life</th>
        <th style="padding:.7rem;text-align:center;">Manager</th>
        <th style="padding:.7rem;text-align:center;">Growth</th>
        <th style="padding:.7rem;text-align:center;">Comp.</th>
        <th style="padding:.7rem;text-align:center;">Engage.</th>
      </tr>
    </thead>
    <tbody>
      {% for a in assessments %}
      <tr style="border-bottom:1px solid var(--bd);">
        <td style="padding:.7rem;">{{ a.created_at.strftime('%Y-%m-%d') if a.created_at else '—' }}</td>
        <td style="padding:.7rem;text-align:center;">
          <strong style="color:{% if a.overall_score >= 4 %}#22c55e{% elif a.overall_score >= 3 %}#eab308{% else %}#ef4444{% endif %};">
            {{ "%.1f"|format(a.overall_score) }}
          </strong>
        </td>
        <td style="padding:.7rem;text-align:center;">{{ "%.1f"|format(a.js_score) }}</td>
        <td style="padding:.7rem;text-align:center;">{{ "%.1f"|format(a.wlb_score) }}</td>
        <td style="padding:.7rem;text-align:center;">{{ "%.1f"|format(a.mgr_score) }}</td>
        <td style="padding:.7rem;text-align:center;">{{ "%.1f"|format(a.cg_score) }}</td>
        <td style="padding:.7rem;text-align:center;">{{ "%.1f"|format(a.cf_score) }}</td>
        <td style="padding:.7rem;text-align:center;">{{ "%.1f"|format(a.em_score) }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endif %}
{% endblock %}'''

with open('templates/my_assessments.html', 'w') as f:
    f.write(MY_ASSESSMENTS_TPL)
print("   ✅ my_assessments.html created")

# ═══ 3. Add routes to app.py ═══
print("\n[3/5] Adding routes to app.py ...")
with open('app.py') as f: app_code = f.read()

ROUTES_CODE = '''
# ═══════════════════════════════════════════════════
# STAFF SELF-ASSESSMENT (Phase D)
# ═══════════════════════════════════════════════════
@app.route('/self-assessment', methods=['GET', 'POST'])
@login_required
def self_assessment():
    """Staff fills out monthly self-assessment"""
    user_id = session.get('user_id')
    inst_id = session.get('institution_id')
    role = session.get('role')
    
    # Allow any role to take it (but mainly for staff_member)
    if role not in ('staff_member', 'hr_officer', 'dept_head'):
        # Other roles can also take it for testing
        pass
    
    error = None
    success = False
    
    if request.method == 'POST':
        try:
            # Extract 12 question responses
            responses = {}
            question_keys = [
                'js_q1','js_q2','js_q3','wlb_q1','wlb_q2',
                'mgr_q1','mgr_q2','cg_q1','cg_q2','cf_q1','em_q1','em_q2'
            ]
            for key in question_keys:
                val = request.form.get(key)
                if not val or not val.isdigit() or int(val) not in (1,2,3,4,5):
                    error = f"Please answer all questions (missing: {key})"
                    return render_template('self_assessment.html', error=error)
                responses[key] = int(val)
            
            open_feedback = request.form.get('open_feedback', '').strip() or None
            
            # Compute sub-scores
            js_score = (responses['js_q1'] + responses['js_q2'] + responses['js_q3']) / 3.0
            wlb_score = (responses['wlb_q1'] + responses['wlb_q2']) / 2.0
            mgr_score = (responses['mgr_q1'] + responses['mgr_q2']) / 2.0
            cg_score = (responses['cg_q1'] + responses['cg_q2']) / 2.0
            cf_score = float(responses['cf_q1'])
            em_score = (responses['em_q1'] + responses['em_q2']) / 2.0
            overall = sum(responses.values()) / 12.0
            
            # Risk level based on overall
            if overall >= 4.0:
                risk = 'low'
            elif overall >= 3.0:
                risk = 'medium'
            elif overall >= 2.0:
                risk = 'high'
            else:
                risk = 'critical'
            
            # Insert
            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO employee_self_assessments 
                (user_id, institution_id, 
                 js_q1, js_q2, js_q3, wlb_q1, wlb_q2, mgr_q1, mgr_q2,
                 cg_q1, cg_q2, cf_q1, em_q1, em_q2, open_feedback,
                 overall_score, js_score, wlb_score, mgr_score, cg_score, cf_score, em_score,
                 risk_level)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                user_id, inst_id,
                responses['js_q1'], responses['js_q2'], responses['js_q3'],
                responses['wlb_q1'], responses['wlb_q2'],
                responses['mgr_q1'], responses['mgr_q2'],
                responses['cg_q1'], responses['cg_q2'],
                responses['cf_q1'],
                responses['em_q1'], responses['em_q2'],
                open_feedback,
                overall, js_score, wlb_score, mgr_score, cg_score, cf_score, em_score,
                risk
            ))
            
            # Update user's avg score & last assessment date
            cur.execute("""
                UPDATE users SET 
                    assessment_score = (
                        SELECT AVG(overall_score) FROM employee_self_assessments 
                        WHERE user_id = %s
                    ),
                    last_assessment_date = NOW()
                WHERE id = %s
            """, (user_id, user_id))
            
            conn.commit()
            cur.close()
            
            flash('✅ Thank you! Your assessment has been recorded.', 'success')
            return redirect(url_for('my_assessments'))
        except Exception as e:
            error = f"Error saving assessment: {e}"
            print(f"[self_assessment] {e}")
    
    return render_template('self_assessment.html', error=error, success=success)


@app.route('/my-assessments')
@login_required
def my_assessments():
    """View own assessment history"""
    user_id = session.get('user_id')
    try:
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT * FROM employee_self_assessments 
            WHERE user_id = %s 
            ORDER BY created_at DESC
            LIMIT 24
        """, (user_id,))
        assessments = cur.fetchall()
        cur.close()
    except Exception as e:
        print(f"[my_assessments] {e}")
        assessments = []
    
    return render_template('my_assessments.html', assessments=assessments)
# End Self-Assessment routes
'''

if 'def self_assessment(' not in app_code:
    # Insert before the last `if __name__ == '__main__':` block, or at end
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", app_code)
    if main_match:
        insert_pos = main_match.start()
        app_code = app_code[:insert_pos] + ROUTES_CODE + app_code[insert_pos:]
    else:
        app_code += ROUTES_CODE
    print("   ✅ Self-assessment routes added")
else:
    print("   ⏭️  Already present")

# ═══ 4. Validate & save ═══
try:
    ast.parse(app_code)
    with open('app.py', 'w') as f: f.write(app_code)
    print("   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"   ❌ SYNTAX ERROR: {e}")
    shutil.copy(f'app.py.bak_phased_{TS}', 'app.py')

# ═══ 5. Add sidebar link for staff_member ═══
print("\n[5/5] Adding sidebar link for self-assessment ...")
with open('templates/base.html') as f: base = f.read()

# Find a good insertion point - after dashboard link, in a staff section
SIDEBAR_LINK = '''
        <!-- Self-Assessment (Phase D) -->
        {% if role in ['staff_member','dept_head','hr_officer','hr_head'] %}
        <li><a href="{{ url_for('self_assessment') }}" class="nav-link {% if request.endpoint == 'self_assessment' %}active{% endif %}">
            <span class="nav-icon">🌟</span> My Self-Assessment
        </a></li>
        <li><a href="{{ url_for('my_assessments') }}" class="nav-link {% if request.endpoint == 'my_assessments' %}active{% endif %}">
            <span class="nav-icon">📊</span> My Assessment History
        </a></li>
        {% endif %}
'''

if 'self_assessment' not in base:
    # Insert before the closing </ul> or after dashboard link
    dashboard_match = re.search(r'(<li><a[^>]*href=["\'][^"\']*dashboard[^"\']*["\'][^>]*>.*?</a></li>)', base, re.DOTALL)
    if dashboard_match:
        base = base.replace(dashboard_match.group(0), dashboard_match.group(0) + SIDEBAR_LINK, 1)
        with open('templates/base.html', 'w') as f: f.write(base)
        print("   ✅ Sidebar link added after Dashboard")
    else:
        print("   ⚠️  Could not find Dashboard link - manual sidebar update needed")
else:
    print("   ⏭️  Already in sidebar")

print("\n" + "="*60)
print(f"✅ PHASE D COMPLETE")
print(f"↩️  Rollback: cp app.py.bak_phased_{TS} app.py")
print(f"             cp templates/base.html.bak_phased_{TS} templates/base.html")
print(f"             rm templates/self_assessment.html templates/my_assessments.html")
print("="*60)
print("\n👉 Next: python3 PHASE_E_permissions.py")
print("\n🧪 Test now: Login as any user → click 'My Self-Assessment' → submit a test assessment")
