"""
═══════════════════════════════════════════════════════════════
ULTRA FINAL — Part 2: Recruiter + HRBP Templates + APIs
═══════════════════════════════════════════════════════════════
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy('app.py', f'app.py.bak_final2_{TS}')

print("="*70)
print("ULTRA FINAL Part 2 — Recruiter + HRBP")
print("="*70)

with open('app.py') as f: code = f.read()

# ═══════════════════════════════════════════════════
# STEP 1: Add APIs for candidates, interviews, recognitions, bonuses, benefits
# ═══════════════════════════════════════════════════
print("\n[1/2] Adding new APIs ...")

NEW_APIS = '''

@app.route('/api/candidate/create', methods=['POST'])
@login_required
def api_candidate_create():
    iid = session.get('institution_id')
    try:
        execute("""
            INSERT INTO candidates (institution_id, job_id, full_name, email, phone, experience_years, expected_salary, source, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (iid, request.form.get('job_id') or None, request.form.get('full_name'),
              request.form.get('email'), request.form.get('phone'),
              int(request.form.get('experience_years') or 0),
              float(request.form.get('expected_salary') or 0),
              request.form.get('source'), request.form.get('notes')))
        return jsonify({'success': True, 'message': 'Candidate added'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/candidate/<int:cid>/stage', methods=['POST'])
@login_required
def api_candidate_stage(cid):
    iid = session.get('institution_id')
    try:
        new_stage = request.form.get('stage')
        execute("UPDATE candidates SET stage=%s WHERE id=%s AND institution_id=%s", (new_stage, cid, iid))
        return jsonify({'success': True, 'message': f'Moved to {new_stage}'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/interview/schedule', methods=['POST'])
@login_required
def api_interview_schedule():
    iid = session.get('institution_id')
    try:
        execute("""
            INSERT INTO interviews (institution_id, candidate_id, interview_date, interviewer_name, interview_type, notes)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (iid, int(request.form.get('candidate_id')),
              request.form.get('interview_date'),
              request.form.get('interviewer_name'),
              request.form.get('interview_type', 'video'),
              request.form.get('notes')))
        return jsonify({'success': True, 'message': 'Interview scheduled'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/interview/<int:iid_>/complete', methods=['POST'])
@login_required
def api_interview_complete(iid_):
    iid = session.get('institution_id')
    try:
        execute("""
            UPDATE interviews SET status='completed', rating=%s, notes=CONCAT(IFNULL(notes,''), '\\n', %s)
            WHERE id=%s AND institution_id=%s
        """, (int(request.form.get('rating') or 0), request.form.get('notes', ''), iid_, iid))
        return jsonify({'success': True, 'message': 'Interview completed'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/recognition/give', methods=['POST'])
@login_required
def api_recognition_give():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        execute("""
            INSERT INTO recognitions (institution_id, employee_id, given_by, award_type, title, message, points)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (iid, int(request.form.get('employee_id')), uid,
              request.form.get('award_type', 'outstanding'),
              request.form.get('title'),
              request.form.get('message'),
              int(request.form.get('points') or 10)))
        return jsonify({'success': True, 'message': 'Recognition given!'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/bonus/grant', methods=['POST'])
@login_required
def api_bonus_grant():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        execute("""
            INSERT INTO bonuses (institution_id, employee_id, bonus_type, amount, reason, approved_by)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (iid, int(request.form.get('employee_id')),
              request.form.get('bonus_type', 'performance'),
              float(request.form.get('amount')),
              request.form.get('reason'), uid))
        return jsonify({'success': True, 'message': 'Bonus granted'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/benefit/enroll', methods=['POST'])
@login_required
def api_benefit_enroll():
    iid = session.get('institution_id')
    try:
        execute("""
            INSERT INTO benefits_enrollment (institution_id, employee_id, benefit_type, plan_name, monthly_cost, employer_contribution)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (iid, int(request.form.get('employee_id')),
              request.form.get('benefit_type'),
              request.form.get('plan_name'),
              float(request.form.get('monthly_cost') or 0),
              float(request.form.get('employer_contribution') or 0)))
        return jsonify({'success': True, 'message': 'Benefit enrolled'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

'''

# Insert before __main__
main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
if main_match and 'api_candidate_create' not in code:
    code = code[:main_match.start()] + NEW_APIS + code[main_match.start():]
    print("   ✅ Added 7 new APIs")

# Validate
try:
    ast.parse(code)
    with open('app.py', 'w') as f: f.write(code)
    print("   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"   ❌ {e}")
    shutil.copy(f'app.py.bak_final2_{TS}', 'app.py')
    exit(1)

# ═══════════════════════════════════════════════════
# STEP 2: Create templates
# ═══════════════════════════════════════════════════
print("\n[2/2] Creating templates ...")

# Helper to wrap template content with standard header
def make_template(icon, title, subtitle, color, body):
    return f'''{{% extends "base.html" %}}
{{% from "hr_types/_macros.html" import hr_page_header, kpi_card, badge, empty_state %}}
{{% block content %}}
{{{{ hr_page_header('{icon}', '{title}', '{subtitle}', '{color}') }}}}

{{% include 'hr_types/_ultra_helpers.html' %}}

{body}
{{% endblock %}}
'''

# ═══════════ rec_candidates - Kanban-style pipeline ═══════════
rec_candidates_body = '''<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
  <div style="display:flex; gap:.5rem; flex-wrap:wrap; font-size:.85rem;">
    <span><strong>{{ candidates|length }}</strong> total candidates</span>
  </div>
  <button class="ultra-btn" style="background:#22c55e; color:white;" onclick="openModal('newCandidateModal')">+ Add Candidate</button>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px,1fr)); gap:.7rem;">
  {% for stage, label, color in [('applied','📝 Applied','#94a3b8'),('screening','🔍 Screening','#3b82f6'),('interview','💬 Interview','#f59e0b'),('offer','📋 Offer','#8b5cf6'),('hired','✓ Hired','#22c55e'),('rejected','✗ Rejected','#ef4444')] %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:10px; padding:.9rem;">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:.6rem; padding-bottom:.5rem; border-bottom:2px solid {{ color }}40;">
      <strong style="color:{{ color }}; font-size:.85rem;">{{ label }}</strong>
      <span style="background:{{ color }}20; color:{{ color }}; padding:.15rem .5rem; border-radius:99px; font-size:.7rem; font-weight:700;">{{ by_stage.get(stage, [])|length }}</span>
    </div>
    {% if by_stage.get(stage) %}
      {% for c in by_stage[stage][:5] %}
      <div style="background:var(--s); padding:.6rem; border-radius:8px; margin-bottom:.4rem; font-size:.8rem; border-left:3px solid {{ color }};">
        <strong>{{ c.full_name }}</strong>
        <div style="opacity:.7; font-size:.7rem; margin-top:.2rem;">{{ c.email or '—' }}</div>
        {% if c.experience_years %}<div style="font-size:.7rem; color:#fbbf24; margin-top:.2rem;">⭐ {{ c.experience_years }} yrs exp</div>{% endif %}
        <div style="display:flex; gap:.3rem; margin-top:.5rem;">
          <select onchange="quickStageChange({{ c.id }}, this.value)" style="font-size:.7rem; background:var(--s2); border:1px solid var(--bd); color:var(--text); padding:.2rem .3rem; border-radius:4px; flex:1;">
            <option value="">Move to...</option>
            <option value="applied">Applied</option>
            <option value="screening">Screening</option>
            <option value="interview">Interview</option>
            <option value="offer">Offer</option>
            <option value="hired">Hired</option>
            <option value="rejected">Rejected</option>
          </select>
        </div>
      </div>
      {% endfor %}
    {% else %}<p style="text-align:center; opacity:.5; font-size:.75rem; padding:.5rem;">Empty</p>{% endif %}
  </div>
  {% endfor %}
</div>

<div id="newCandidateModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header">
      <h2 style="color:#22c55e;">📝 Add New Candidate</h2>
      <button class="ultra-modal-close" onclick="closeModal('newCandidateModal')">×</button>
    </div>
    <form onsubmit="event.preventDefault(); ajaxForm(this);" action="/api/candidate/create">
      <div class="ultra-form-group"><label>Full Name *</label><input type="text" name="full_name" class="ultra-form-control" required></div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:.7rem;">
        <div class="ultra-form-group"><label>Email</label><input type="email" name="email" class="ultra-form-control"></div>
        <div class="ultra-form-group"><label>Phone</label><input type="text" name="phone" class="ultra-form-control"></div>
      </div>
      <div class="ultra-form-group"><label>Applying For</label>
        <select name="job_id" class="ultra-form-control">
          <option value="">-- General Application --</option>
          {% for j in open_jobs %}<option value="{{ j.id }}">{{ j.title }}</option>{% endfor %}
        </select>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:.7rem;">
        <div class="ultra-form-group"><label>Experience (years)</label><input type="number" name="experience_years" class="ultra-form-control" min="0"></div>
        <div class="ultra-form-group"><label>Expected Salary (OMR)</label><input type="number" name="expected_salary" class="ultra-form-control" step="50"></div>
      </div>
      <div class="ultra-form-group"><label>Source</label><input type="text" name="source" class="ultra-form-control" placeholder="LinkedIn, Referral, etc."></div>
      <div class="ultra-form-group"><label>Notes</label><textarea name="notes" class="ultra-form-control"></textarea></div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('newCandidateModal')">Cancel</button>
        <button type="submit" class="ultra-btn" style="background:#22c55e; color:white;">+ Add Candidate</button>
      </div>
    </form>
  </div>
</div>

<script>
async function quickStageChange(cid, stage) {
  if (!stage) return;
  const fd = new FormData(); fd.append('stage', stage);
  const res = await fetch(`/api/candidate/${cid}/stage`, { method: 'POST', body: fd });
  const data = await res.json();
  toast(data.message, data.success ? 'success' : 'error');
  if (data.success) setTimeout(() => location.reload(), 700);
}
</script>'''

# ═══════════ rec_interviews ═══════════
rec_interviews_body = '''<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
  <div style="font-size:.85rem;"><strong>{{ upcoming|length }}</strong> upcoming • <strong>{{ completed|length }}</strong> completed</div>
  <button class="ultra-btn" style="background:#f59e0b; color:white;" onclick="openModal('scheduleInterviewModal')">+ Schedule Interview</button>
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; margin-bottom:1rem;">
  <h3 style="margin:0 0 .8rem 0; color:#22c55e;">📅 Upcoming Interviews ({{ upcoming|length }})</h3>
  {% if upcoming %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">CANDIDATE</th>
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">DATE & TIME</th>
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">TYPE</th>
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">INTERVIEWER</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">ACTION</th>
    </tr></thead>
    <tbody>
    {% for i in upcoming %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .6rem;"><strong>{{ i.candidate_name or 'TBD' }}</strong><br><small style="opacity:.6;">{{ i.candidate_email or '' }}</small></td>
      <td style="padding:.55rem .6rem;">{{ i.interview_date.strftime('%b %d, %Y') if i.interview_date else '' }}<br><small style="color:#fbbf24;">{{ i.interview_date.strftime('%H:%M') if i.interview_date else '' }}</small></td>
      <td style="padding:.55rem .6rem;">{{ i.interview_type.replace('_',' ').title() }}</td>
      <td style="padding:.55rem .6rem;">{{ i.interviewer_name or '—' }}</td>
      <td style="padding:.55rem .6rem; text-align:center;">
        <button class="ultra-btn ultra-btn-sm ultra-btn-success" onclick="openCompleteModal({{ i.id }})">✓ Complete</button>
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('📅', 'No upcoming interviews', 'Click "+ Schedule Interview" to add one.') }}{% endif %}
</div>

{% if completed %}
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#94a3b8;">✓ Recent Completed</h3>
  {% for c in completed %}
  <div style="padding:.6rem 0; border-bottom:1px solid var(--bd); display:flex; justify-content:space-between;">
    <div><strong>{{ c.candidate_name or 'Unknown' }}</strong><br><small style="opacity:.6;">{{ c.interview_date.strftime('%b %d') if c.interview_date else '' }} • {{ c.interview_type|title }}</small></div>
    <div style="text-align:right;">{% if c.rating %}<span style="color:#fbbf24;">{{ '⭐' * c.rating }}</span>{% endif %}</div>
  </div>
  {% endfor %}
</div>
{% endif %}

<div id="scheduleInterviewModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header"><h2 style="color:#f59e0b;">📅 Schedule Interview</h2><button class="ultra-modal-close" onclick="closeModal('scheduleInterviewModal')">×</button></div>
    <form onsubmit="event.preventDefault(); ajaxForm(this);" action="/api/interview/schedule">
      <div class="ultra-form-group"><label>Candidate *</label>
        <select name="candidate_id" class="ultra-form-control" required>
          <option value="">-- Select --</option>
          {% for c in candidates %}<option value="{{ c.id }}">{{ c.full_name }}</option>{% endfor %}
        </select>
      </div>
      <div class="ultra-form-group"><label>Date & Time *</label><input type="datetime-local" name="interview_date" class="ultra-form-control" required></div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:.7rem;">
        <div class="ultra-form-group"><label>Type</label>
          <select name="interview_type" class="ultra-form-control">
            <option value="phone">📞 Phone</option><option value="video" selected>📹 Video</option>
            <option value="in_person">🤝 In-Person</option><option value="technical">💻 Technical</option><option value="final">🎯 Final</option>
          </select>
        </div>
        <div class="ultra-form-group"><label>Interviewer</label><input type="text" name="interviewer_name" class="ultra-form-control" placeholder="Name"></div>
      </div>
      <div class="ultra-form-group"><label>Notes</label><textarea name="notes" class="ultra-form-control"></textarea></div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('scheduleInterviewModal')">Cancel</button>
        <button type="submit" class="ultra-btn" style="background:#f59e0b; color:white;">📅 Schedule</button>
      </div>
    </form>
  </div>
</div>

<div id="completeInterviewModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header"><h2 style="color:#22c55e;">✓ Complete Interview</h2><button class="ultra-modal-close" onclick="closeModal('completeInterviewModal')">×</button></div>
    <form id="completeForm" onsubmit="event.preventDefault(); submitComplete();">
      <div class="ultra-form-group"><label>Rating (1-5)</label>
        <select id="ratingInput" class="ultra-form-control">
          <option value="5">⭐⭐⭐⭐⭐ Excellent</option><option value="4">⭐⭐⭐⭐ Very Good</option>
          <option value="3" selected>⭐⭐⭐ Good</option><option value="2">⭐⭐ Fair</option><option value="1">⭐ Poor</option>
        </select>
      </div>
      <div class="ultra-form-group"><label>Notes</label><textarea id="completeNotes" class="ultra-form-control" rows="3"></textarea></div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('completeInterviewModal')">Cancel</button>
        <button type="submit" class="ultra-btn ultra-btn-success">✓ Complete</button>
      </div>
    </form>
  </div>
</div>

<script>
let _intId = null;
function openCompleteModal(id) { _intId = id; openModal('completeInterviewModal'); }
async function submitComplete() {
  const fd = new FormData();
  fd.append('rating', document.getElementById('ratingInput').value);
  fd.append('notes', document.getElementById('completeNotes').value);
  const res = await fetch(`/api/interview/${_intId}/complete`, { method: 'POST', body: fd });
  const data = await res.json();
  toast(data.message, data.success ? 'success' : 'error');
  if (data.success) { closeModal('completeInterviewModal'); setTimeout(() => location.reload(), 700); }
}
</script>'''

# ═══════════ rec_onboarding ═══════════
rec_onboarding_body = '''<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 1rem 0; color:#22c55e;">📋 Onboarding Checklist Template</h3>
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(280px, 1fr)); gap:.7rem;">
    {% for stage, items in [
      ('Pre-Day 1', ['Send welcome email', 'Prepare workspace', 'Order equipment', 'Setup accounts']),
      ('Day 1', ['Office tour', 'Meet the team', 'IT setup', 'Sign documents']),
      ('Week 1', ['Department training', 'Buddy assigned', 'Initial goals set', 'Tool training']),
      ('Month 1', ['First 1:1 review', 'Probation goals', 'Team integration', 'Skills assessment'])
    ] %}
    <div style="background:var(--s); border:1px solid var(--bd); border-radius:10px; padding:1rem; border-left:4px solid #22c55e;">
      <h4 style="margin:0 0 .6rem 0; color:#22c55e; font-size:.9rem;">{{ stage }}</h4>
      <ul style="margin:0; padding-left:1.2rem; font-size:.82rem;">
        {% for item in items %}<li style="margin-bottom:.3rem; opacity:.9;">{{ item }}</li>{% endfor %}
      </ul>
    </div>
    {% endfor %}
  </div>
</div>

<div style="background:linear-gradient(135deg, #22c55e15, transparent); border-left:4px solid #22c55e; border-radius:8px; padding:1rem 1.5rem; margin-top:1rem;">
  <strong style="color:#22c55e;">💡 Pro Tip:</strong>
  <p style="margin:.4rem 0 0 0; font-size:.85rem; opacity:.85;">A structured onboarding program reduces early turnover by 50% and accelerates productivity by 70%. Follow this checklist for every new hire.</p>
</div>'''

# ═══════════ rec_newhires ═══════════
rec_newhires_body = '''<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('Last 30 Days', stats.last_30d, 'New hires', '#22c55e', '🆕') }}
  {{ kpi_card('Last 90 Days', stats.last_90d, 'New hires', '#3b82f6', '📊') }}
  {{ kpi_card('This Year', stats.this_year, 'Total hires', '#8b5cf6', '📅') }}
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#22c55e;">🎉 Recent New Hires</h3>
  {% if new_hires %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">EMPLOYEE</th>
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">DEPARTMENT</th>
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">ROLE</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">HIRE DATE</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">DAYS</th>
    </tr></thead>
    <tbody>
    {% for h in new_hires %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .6rem;"><strong>{{ h.full_name }}</strong><br><small style="opacity:.6;">{{ h.email }}</small></td>
      <td style="padding:.55rem .6rem;">{{ h.department or '—' }}</td>
      <td style="padding:.55rem .6rem;">{{ h.role.replace('_',' ').title() if h.role else '—' }}</td>
      <td style="padding:.55rem .6rem; text-align:center; font-size:.8rem;">{{ h.hire_date.strftime('%b %d, %Y') if h.hire_date else '—' }}</td>
      <td style="padding:.55rem .6rem; text-align:center;">
        {% if h.days_since_hire <= 7 %}<span style="color:#22c55e; font-weight:700;">{{ h.days_since_hire }} days</span>
        {% elif h.days_since_hire <= 30 %}<span style="color:#3b82f6; font-weight:700;">{{ h.days_since_hire }} days</span>
        {% else %}<span style="color:#94a3b8;">{{ h.days_since_hire }} days</span>{% endif %}
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('🆕', 'No recent hires', 'New employees will appear here within 90 days of hire date.') }}{% endif %}
</div>'''

# ═══════════ HRBP Templates ═══════════
hrbp_dashboard_body = '''<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('Total Workforce', stats.total_emps, 'Active employees', '#3b82f6', '👥') }}
  {{ kpi_card('High Risk', stats.high_risk, stats.risk_rate ~ '% of workforce', '#ef4444', '⚠️') }}
  {{ kpi_card('Active Interventions', stats.interventions_active, 'Last 30 days', '#f59e0b', '🛠️') }}
</div>

<div style="display:grid; grid-template-columns:1fr 1fr; gap:1rem;">
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <h3 style="margin:0 0 .8rem 0; color:#3b82f6;">🚨 Departments by Risk</h3>
    {% if risky_depts %}
      {% for d in risky_depts %}
      <div style="padding:.7rem 0; border-bottom:1px solid var(--bd);">
        <div style="display:flex; justify-content:space-between; margin-bottom:.3rem;">
          <strong style="font-size:.9rem;">{{ d.department or 'Unassigned' }}</strong>
          <span style="color:#ef4444; font-weight:700;">{{ d.at_risk_count }} at-risk</span>
        </div>
        <div style="background:rgba(51,65,85,0.4); height:6px; border-radius:99px; overflow:hidden;">
          <div style="background:#ef4444; width:{{ (d.avg_prob or 0) * 100 }}%; height:100%;"></div>
        </div>
        <small style="font-size:.7rem; opacity:.6;">Avg churn probability: {{ "%.0f"|format((d.avg_prob or 0) * 100) }}%</small>
      </div>
      {% endfor %}
    {% else %}<p style="opacity:.6; text-align:center; padding:1rem;">No risk data yet.</p>{% endif %}
  </div>
  
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <h3 style="margin:0 0 .8rem 0; color:#3b82f6;">🛠️ Recent Interventions</h3>
    {% if recent_interventions %}
      {% for r in recent_interventions %}
      <div style="padding:.6rem 0; border-bottom:1px solid var(--bd);">
        <strong style="font-size:.85rem;">{{ r.employee_name or 'Employee' }}</strong>
        <div style="font-size:.75rem; opacity:.7; margin-top:.2rem;">{{ r.intervention_type.replace('_',' ').title() if r.intervention_type else '—' }}</div>
        <div style="font-size:.7rem; opacity:.5;">{{ r.applied_at.strftime('%b %d, %Y') if r.applied_at else '' }}</div>
      </div>
      {% endfor %}
    {% else %}<p style="opacity:.6; text-align:center; padding:1rem;">No interventions yet.</p>{% endif %}
  </div>
</div>'''

hrbp_atrisk_body = '''<form method="GET" style="background:var(--s2); border:1px solid var(--bd); border-radius:10px; padding:.8rem 1rem; margin-bottom:1rem; display:flex; gap:.5rem; align-items:center;">
  <select name="dept" class="ultra-form-control" style="flex:1; min-width:200px;" onchange="this.form.submit()">
    <option value="">All Departments</option>
    {% for d in departments %}<option value="{{ d.department }}" {% if dept_filter==d.department %}selected{% endif %}>{{ d.department }}</option>{% endfor %}
  </select>
  <span style="font-size:.85rem; opacity:.7;">{{ at_risk|length }} employees</span>
</form>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#ef4444;">⚠️ At-Risk Employees</h3>
  {% if at_risk %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">EMPLOYEE</th>
      <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">DEPARTMENT</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">RISK</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">PROBABILITY</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">ACTION</th>
    </tr></thead>
    <tbody>
    {% for r in at_risk %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .6rem;"><strong>{{ r.employee_name or r.employee_name }}</strong><br><small style="opacity:.6;">{{ r.email or '' }}</small></td>
      <td style="padding:.55rem .6rem;">{{ r.department or '—' }}</td>
      <td style="padding:.55rem .6rem; text-align:center;">
        {% if r.risk_level == 'critical' %}{{ badge('CRITICAL', 'critical') }}
        {% else %}{{ badge('HIGH', 'high') }}{% endif %}
      </td>
      <td style="padding:.55rem .6rem; text-align:center;">
        <strong style="color:#ef4444;">{{ "%.0f"|format((r.probability or 0) * 100) }}%</strong>
      </td>
      <td style="padding:.55rem .6rem; text-align:center;">
        <a href="{{ url_for('review_prediction', pred_id=r.id) if 'review_prediction' in url_for.__globals__ else '#' }}" class="ultra-btn ultra-btn-sm ultra-btn-primary">Review</a>
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('✨', 'No high-risk employees', 'Great! Everyone is in safe zone.') }}{% endif %}
</div>'''

hrbp_departments_body = '''<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#3b82f6;">🏛️ Departments Overview</h3>
  {% if departments %}
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(260px,1fr)); gap:.7rem;">
  {% for d in departments %}
  <div style="background:var(--s); border:1px solid var(--bd); border-radius:10px; padding:1rem; border-left:4px solid #3b82f6;">
    <strong style="color:#3b82f6; font-size:.95rem;">{{ d.department }}</strong>
    <div style="display:flex; justify-content:space-between; margin-top:.5rem; font-size:.85rem;">
      <span>👥 {{ d.emp_count or 0 }} employees</span>
      <span style="color:#ef4444;">⚠️ {{ d.at_risk or 0 }} at-risk</span>
    </div>
    {% if d.avg_salary %}<div style="font-size:.75rem; opacity:.7; margin-top:.3rem;">💰 Avg salary: {{ "%.0f"|format(d.avg_salary) }} OMR</div>{% endif %}
  </div>
  {% endfor %}
  </div>
  {% else %}{{ empty_state('🏛️', 'No departments data', 'Add employees with departments to see overview.') }}{% endif %}
</div>'''

hrbp_insights_body = '''<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('Total Predictions', insights.total_predictions or 0, 'In system', '#3b82f6', '🤖') }}
  {{ kpi_card('High Risk', insights.high_risk_count or 0, 'Need attention', '#ef4444', '⚠️') }}
  {{ kpi_card('Avg Composite', "%.0f"|format(insights.avg_composite or 0), 'Health score', '#22c55e', '📊') }}
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#3b82f6;">🔮 Strategic Insights</h3>
  <div style="display:grid; gap:.8rem;">
    <div style="background:linear-gradient(135deg, #3b82f615, transparent); border-left:4px solid #3b82f6; padding:1rem; border-radius:8px;">
      <strong style="color:#3b82f6;">📈 Workforce Stability</strong>
      <p style="margin:.4rem 0 0 0; font-size:.85rem; opacity:.85;">{{ insights.total_predictions or 0 }} employees have been analyzed. Focus retention efforts on high-risk segments to maximize ROI.</p>
    </div>
    <div style="background:linear-gradient(135deg, #ef444415, transparent); border-left:4px solid #ef4444; padding:1rem; border-radius:8px;">
      <strong style="color:#ef4444;">🚨 Critical Actions Needed</strong>
      <p style="margin:.4rem 0 0 0; font-size:.85rem; opacity:.85;">{{ insights.high_risk_count or 0 }} employees show high churn probability. Schedule 1-on-1 meetings and consider personalized interventions.</p>
    </div>
    <div style="background:linear-gradient(135deg, #22c55e15, transparent); border-left:4px solid #22c55e; padding:1rem; border-radius:8px;">
      <strong style="color:#22c55e;">💡 Recommendation</strong>
      <p style="margin:.4rem 0 0 0; font-size:.85rem; opacity:.85;">Combine ML predictions with self-assessment data for a complete view. Department heads should review at-risk lists weekly.</p>
    </div>
  </div>
</div>'''

hrbp_reports_body = '''<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(260px,1fr)); gap:1rem;">
  {% for icon, title, desc, color in [
    ('📊', 'Quarterly Review', 'Comprehensive workforce snapshot', '#3b82f6'),
    ('📈', 'Risk Trends', 'Churn risk evolution over time', '#ef4444'),
    ('🎯', 'Intervention Impact', 'ROI of retention programs', '#22c55e'),
    ('🏛️', 'Department Comparison', 'Cross-department analysis', '#8b5cf6'),
    ('💼', 'Executive Summary', 'High-level brief for leadership', '#f59e0b'),
    ('📅', 'Annual Outlook', 'Year-end workforce report', '#06b6d4')
  ] %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; border-left:4px solid {{ color }}; cursor:pointer;" onclick="toast('Report generation coming soon', 'info')">
    <div style="font-size:2rem; margin-bottom:.4rem;">{{ icon }}</div>
    <h4 style="margin:.3rem 0; color:{{ color }};">{{ title }}</h4>
    <p style="font-size:.8rem; opacity:.7; margin:0;">{{ desc }}</p>
    <button style="margin-top:.7rem; background:{{ color }}; color:white; border:none; padding:.4rem .9rem; border-radius:6px; font-size:.78rem; font-weight:600; cursor:pointer;">📄 Generate</button>
  </div>
  {% endfor %}
</div>'''

# Save all templates
templates = {
    'rec_candidates.html': make_template('👥', 'Candidate Pipeline', 'Manage candidates through hiring stages', '#22c55e', rec_candidates_body),
    'rec_interviews.html': make_template('📅', 'Interview Scheduler', 'Schedule and track interviews', '#f59e0b', rec_interviews_body),
    'rec_onboarding.html': make_template('📋', 'Onboarding Hub', 'Welcome new employees properly', '#22c55e', rec_onboarding_body),
    'rec_newhires.html': make_template('🎉', 'New Hires', 'Track recently hired employees', '#22c55e', rec_newhires_body),
    'hrbp_dashboard.html': make_template('🤝', 'Business Partner Dashboard', 'Strategic workforce overview', '#3b82f6', hrbp_dashboard_body),
    'hrbp_atrisk.html': make_template('⚠️', 'At-Risk Employees', 'Employees needing immediate attention', '#ef4444', hrbp_atrisk_body),
    'hrbp_departments.html': make_template('🏛️', 'Departments', 'Department-wise insights', '#3b82f6', hrbp_departments_body),
    'hrbp_insights.html': make_template('🔮', 'Strategic Insights', 'Data-driven workforce insights', '#3b82f6', hrbp_insights_body),
    'hrbp_reports.html': make_template('📊', 'Reports Library', 'Generate strategic reports', '#3b82f6', hrbp_reports_body),
}

for name, content in templates.items():
    path = f'templates/hr_types/{name}'
    if os.path.exists(path):
        shutil.copy(path, f'{path}.bak_final2_{TS}')
    with open(path, 'w') as f: f.write(content)
    print(f"   ✅ {name}")

print("\n" + "="*70)
print("✅ PART 2 COMPLETE")
print("="*70)
print(f"""
Updated: 9 templates (4 Recruiter + 5 HRBP)
Added: 7 new APIs

👉 Next: Run ULTRA_FINAL_3.py (Talent + Comp + ER + L&D = 16 pages)
""")
print(f"↩️ Rollback: cp app.py.bak_final2_{TS} app.py")
