"""
═══════════════════════════════════════════════════════════════
STEP 5: DEPARTMENT HEAD PAGES
═══════════════════════════════════════════════════════════════
Creates:
  - dh_dashboard.html       (Main dashboard with KPIs)
  - dh_team.html            (Team members list)
  - dh_reviews.html         (Pending reviews queue)
  - dh_review_detail.html   (Full assessment + review form)
"""
import os
os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
os.makedirs('templates/staff', exist_ok=True)

print("="*70)
print("📄 STEP 5: DEPARTMENT HEAD PAGES")
print("="*70)

# ═══════════════════════════════════════════════════════════════
# Dashboard
# ═══════════════════════════════════════════════════════════════
DH_DASHBOARD = '''{% extends "base.html" %}
{% from "hr_types/_macros.html" import kpi_card %}
{% block content %}
{% include 'hr_types/_ultra_helpers.html' %}

<div style="max-width:1100px; margin:0 auto;">
  <div style="background:linear-gradient(135deg, #8b5cf615, transparent); border-left:4px solid #8b5cf6; border-radius:10px; padding:1.2rem 1.5rem; margin-bottom:1.5rem;">
    <h1 style="margin:0; font-size:1.5rem; color:#8b5cf6;">🏛️ Department Head Dashboard</h1>
    <p style="margin:.4rem 0 0 0; font-size:.9rem; opacity:.85;">
      Welcome, {{ user.full_name }} • Managing: <strong>{{ stats.department }}</strong>
    </p>
  </div>

  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px,1fr)); gap:1rem; margin-bottom:1.5rem;">
    {{ kpi_card('Team Size', stats.team_size, 'Active members', '#3b82f6', '👥') }}
    {{ kpi_card('Pending Reviews', stats.pending_reviews, 'Awaiting your action', '#f59e0b', '⏳') }}
    {{ kpi_card('At-Risk Team Members', stats.high_risk, 'Last 90 days', '#ef4444', '⚠️') }}
  </div>

  <div style="display:grid; grid-template-columns:1fr 1fr; gap:1rem; margin-bottom:1.5rem;">
    <a href="{{ url_for('dh_reviews') }}" style="text-decoration:none; background:linear-gradient(135deg, #f59e0b, #d97706); padding:1.5rem; border-radius:12px; color:white; display:block;">
      <div style="font-size:2rem; margin-bottom:.3rem;">⏳</div>
      <strong style="font-size:1.1rem;">Review Pending Assessments</strong>
      <div style="font-size:.85rem; opacity:.9; margin-top:.3rem;">{{ stats.pending_reviews }} waiting for your review</div>
    </a>
    <a href="{{ url_for('dh_team') }}" style="text-decoration:none; background:linear-gradient(135deg, #3b82f6, #2563eb); padding:1.5rem; border-radius:12px; color:white; display:block;">
      <div style="font-size:2rem; margin-bottom:.3rem;">👥</div>
      <strong style="font-size:1.1rem;">View My Team</strong>
      <div style="font-size:.85rem; opacity:.9; margin-top:.3rem;">{{ stats.team_size }} team members</div>
    </a>
  </div>

  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
    <h3 style="margin:0 0 .8rem 0; color:#8b5cf6;">📊 Recent Team Assessments</h3>
    {% if recent %}
    <div style="overflow-x:auto;">
    <table style="width:100%; border-collapse:collapse; font-size:.85rem;">
      <thead><tr style="border-bottom:2px solid var(--bd);">
        <th style="text-align:left; padding:.6rem; color:#94a3b8; font-size:.7rem;">EMPLOYEE</th>
        <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">SCORE</th>
        <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">RISK</th>
        <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">STATUS</th>
        <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">DATE</th>
        <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">ACTION</th>
      </tr></thead>
      <tbody>
      {% for r in recent %}
      <tr style="border-bottom:1px solid var(--bd);">
        <td style="padding:.55rem .6rem;"><strong>{{ r.employee_name }}</strong></td>
        <td style="padding:.55rem .6rem; text-align:center; font-weight:700; color:{% if r.overall_score >= 4 %}#22c55e{% elif r.overall_score >= 3 %}#f59e0b{% else %}#ef4444{% endif %};">
          {{ "%.1f"|format(r.overall_score or 0) }}
        </td>
        <td style="padding:.55rem .6rem; text-align:center;">
          <span style="padding:.2rem .6rem; border-radius:99px; font-size:.7rem; font-weight:700; background:{% if r.risk_level=='low' %}#22c55e20; color:#22c55e{% elif r.risk_level=='medium' %}#f59e0b20; color:#f59e0b{% else %}#ef444420; color:#ef4444{% endif %};">
            {{ r.risk_level|upper if r.risk_level else 'N/A' }}
          </span>
        </td>
        <td style="padding:.55rem .6rem; text-align:center; font-size:.78rem;">
          {{ r.workflow_status|replace('_',' ')|title if r.workflow_status else 'New' }}
        </td>
        <td style="padding:.55rem .6rem; text-align:center; font-size:.78rem; opacity:.7;">
          {{ r.created_at.strftime('%b %d') if r.created_at else '—' }}
        </td>
        <td style="padding:.55rem .6rem; text-align:center;">
          <a href="{{ url_for('dh_review_detail', assessment_id=r.id) }}" class="ultra-btn ultra-btn-sm ultra-btn-primary">View</a>
        </td>
      </tr>
      {% endfor %}
      </tbody>
    </table>
    </div>
    {% else %}
    <p style="text-align:center; opacity:.6; padding:2rem;">No team assessments yet.</p>
    {% endif %}
  </div>
</div>
{% endblock %}
'''

# ═══════════════════════════════════════════════════════════════
# Team
# ═══════════════════════════════════════════════════════════════
DH_TEAM = '''{% extends "base.html" %}
{% block content %}
{% include 'hr_types/_ultra_helpers.html' %}

<div style="max-width:1100px; margin:0 auto;">
  <div style="background:linear-gradient(135deg, #3b82f615, transparent); border-left:4px solid #3b82f6; border-radius:10px; padding:1.2rem 1.5rem; margin-bottom:1.5rem;">
    <h1 style="margin:0; font-size:1.5rem; color:#3b82f6;">👥 My Team</h1>
    <p style="margin:.4rem 0 0 0; font-size:.9rem; opacity:.85;">{{ dept }} • {{ team|length }} members</p>
  </div>

  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(320px,1fr)); gap:1rem;">
  {% for m in team %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; border-left:4px solid {% if m.latest_risk=='critical' %}#dc2626{% elif m.latest_risk=='high' %}#ef4444{% elif m.latest_risk=='medium' %}#f59e0b{% elif m.latest_risk=='low' %}#22c55e{% else %}#94a3b8{% endif %};">
    <div style="display:flex; justify-content:space-between; align-items:start;">
      <div>
        <strong style="font-size:1.05rem;">{{ m.full_name }}</strong>
        <div style="font-size:.75rem; opacity:.7;">{{ m.email }}</div>
        <div style="font-size:.7rem; opacity:.6;">{{ m.employee_code or '—' }} • {{ m.years or 0 }}y tenure</div>
      </div>
      {% if m.latest_risk %}
      <div style="text-align:right;">
        <div style="font-size:1.4rem; font-weight:700; color:{% if m.latest_risk=='critical' or m.latest_risk=='high' %}#ef4444{% elif m.latest_risk=='medium' %}#f59e0b{% else %}#22c55e{% endif %};">
          {{ "%.1f"|format(m.latest_score or 0) }}
        </div>
        <div style="font-size:.7rem; opacity:.6;">Score</div>
      </div>
      {% endif %}
    </div>
    
    {% if m.latest_risk %}
    <div style="margin-top:.7rem; padding-top:.7rem; border-top:1px solid var(--bd); display:flex; justify-content:space-between; font-size:.78rem;">
      <span style="color:{% if m.latest_risk=='critical' or m.latest_risk=='high' %}#ef4444{% elif m.latest_risk=='medium' %}#f59e0b{% else %}#22c55e{% endif %};">
        {{ m.latest_risk|upper }} risk
      </span>
      <span style="opacity:.6;">Last: {{ m.last_assessment.strftime('%b %d, %Y') if m.last_assessment else '—' }}</span>
    </div>
    {% else %}
    <div style="margin-top:.7rem; padding-top:.7rem; border-top:1px solid var(--bd); text-align:center; font-size:.78rem; opacity:.5;">
      No assessment yet
    </div>
    {% endif %}
  </div>
  {% endfor %}
  </div>
</div>
{% endblock %}
'''

# ═══════════════════════════════════════════════════════════════
# Reviews queue
# ═══════════════════════════════════════════════════════════════
DH_REVIEWS = '''{% extends "base.html" %}
{% block content %}
{% include 'hr_types/_ultra_helpers.html' %}

<div style="max-width:1100px; margin:0 auto;">
  <div style="background:linear-gradient(135deg, #f59e0b15, transparent); border-left:4px solid #f59e0b; border-radius:10px; padding:1.2rem 1.5rem; margin-bottom:1.5rem;">
    <h1 style="margin:0; font-size:1.5rem; color:#f59e0b;">⏳ Pending Reviews</h1>
    <p style="margin:.4rem 0 0 0; font-size:.9rem; opacity:.85;">
      {{ dept }} • {{ pending|length }} assessments awaiting your review
    </p>
  </div>

  {% if pending %}
  <div style="display:grid; gap:1rem;">
  {% for p in pending %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; border-left:4px solid {% if p.risk_level=='critical' %}#dc2626{% elif p.risk_level=='high' %}#ef4444{% elif p.risk_level=='medium' %}#f59e0b{% else %}#22c55e{% endif %};">
    <div style="display:flex; justify-content:space-between; align-items:start;">
      <div style="flex:1;">
        <div style="display:flex; align-items:center; gap:.7rem; margin-bottom:.3rem;">
          <strong style="font-size:1.05rem;">{{ p.employee_name }}</strong>
          <span style="padding:.15rem .5rem; border-radius:99px; font-size:.65rem; font-weight:700; background:{% if p.risk_level=='critical' %}#dc262620; color:#dc2626{% elif p.risk_level=='high' %}#ef444420; color:#ef4444{% elif p.risk_level=='medium' %}#f59e0b20; color:#f59e0b{% else %}#22c55e20; color:#22c55e{% endif %};">
            {{ p.risk_level|upper }}
          </span>
        </div>
        <div style="font-size:.78rem; opacity:.7;">
          {{ p.email }} • {{ p.employee_code or '—' }} • {{ p.years or 0 }}y tenure
        </div>
        <div style="display:flex; gap:1rem; margin-top:.7rem;">
          <div style="font-size:.85rem;">
            <span style="opacity:.6;">Score:</span> 
            <strong style="color:{% if (p.overall_score or 0) >= 4 %}#22c55e{% elif (p.overall_score or 0) >= 3 %}#f59e0b{% else %}#ef4444{% endif %};">
              {{ "%.1f"|format(p.overall_score or 0) }} / 5.0
            </strong>
          </div>
          <div style="font-size:.85rem;">
            <span style="opacity:.6;">Submitted:</span> {{ p.created_at.strftime('%b %d, %Y') if p.created_at else '' }}
          </div>
        </div>
      </div>
      <a href="{{ url_for('dh_review_detail', assessment_id=p.id) }}" class="ultra-btn" style="background:#8b5cf6; color:white;">
        📝 Review Now
      </a>
    </div>
  </div>
  {% endfor %}
  </div>
  {% else %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:3rem; text-align:center;">
    <div style="font-size:3rem; margin-bottom:.5rem;">✨</div>
    <h3>All caught up!</h3>
    <p style="opacity:.6;">No pending reviews. Your team's assessments are up to date.</p>
  </div>
  {% endif %}
</div>
{% endblock %}
'''

# ═══════════════════════════════════════════════════════════════
# Review detail
# ═══════════════════════════════════════════════════════════════
DH_REVIEW_DETAIL = '''{% extends "base.html" %}
{% block content %}
{% include 'hr_types/_ultra_helpers.html' %}

<div style="max-width:1100px; margin:0 auto;">
  <div style="background:linear-gradient(135deg, #8b5cf615, transparent); border-left:4px solid #8b5cf6; border-radius:10px; padding:1.2rem 1.5rem; margin-bottom:1.5rem;">
    <h1 style="margin:0; font-size:1.5rem; color:#8b5cf6;">📝 Review Assessment</h1>
    <p style="margin:.4rem 0 0 0; font-size:.9rem; opacity:.85;">
      Employee: <strong>{{ assessment.employee_name }}</strong> • {{ assessment.employee_code or '—' }} • {{ assessment.department }}
    </p>
  </div>

  <div style="display:grid; grid-template-columns:2fr 1fr; gap:1.2rem;">
    <div>
      <!-- Self-Assessment Scores -->
      <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem; margin-bottom:1rem;">
        <h3 style="margin:0 0 1rem 0; color:#3b82f6;">📊 Self-Assessment Scores</h3>
        
        <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:.6rem; margin-bottom:1.2rem;">
          {% for dim, label, color in [
            ('js_score','Job Satisfaction','#22c55e'),
            ('wlb_score','Work-Life Balance','#3b82f6'),
            ('mgr_score','Manager','#8b5cf6'),
            ('cg_score','Career Growth','#f59e0b'),
            ('cf_score','Compensation','#eab308'),
            ('em_score','Engagement','#ec4899')
          ] %}
          {% set score = assessment[dim] %}
          <div style="background:var(--s); padding:.7rem; border-radius:8px; border-left:3px solid {{ color }};">
            <div style="font-size:1.2rem; font-weight:700; color:{{ color }};">
              {{ "%.1f"|format(score or 0) }}
            </div>
            <div style="font-size:.7rem; opacity:.7;">{{ label }}</div>
          </div>
          {% endfor %}
        </div>
        
        <div style="padding:.7rem; background:var(--s); border-radius:8px; text-align:center; border:2px solid {% if assessment.risk_level=='critical' %}#dc2626{% elif assessment.risk_level=='high' %}#ef4444{% elif assessment.risk_level=='medium' %}#f59e0b{% else %}#22c55e{% endif %};">
          <div style="font-size:1.5rem; font-weight:700;">{{ "%.2f"|format(assessment.overall_score or 0) }} / 5.0</div>
          <div style="font-size:.8rem; opacity:.7;">Overall Score • {{ assessment.risk_level|upper }} risk</div>
        </div>
      </div>

      <!-- Open Feedback -->
      {% if assessment.open_feedback %}
      <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem; margin-bottom:1rem;">
        <h3 style="margin:0 0 .8rem 0; color:#22d3ee;">💬 Open Feedback</h3>
        <div style="padding:1rem; background:var(--s); border-left:4px solid #22d3ee; border-radius:6px; font-style:italic;">
          "{{ assessment.open_feedback }}"
        </div>
      </div>
      {% endif %}

      <!-- Review Form -->
      <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem;">
        <h3 style="margin:0 0 1rem 0; color:#8b5cf6;">📝 Your Review</h3>
        
        <form id="reviewForm" onsubmit="event.preventDefault(); submitReview();">
          <input type="hidden" name="assessment_id" value="{{ assessment.id }}">
          <input type="hidden" name="employee_id" value="{{ assessment.user_id }}">
          
          <div class="ultra-form-group">
            <label style="font-weight:600;">Overall Performance Rating *</label>
            <select name="performance_rating" class="ultra-form-control" required>
              <option value="5">⭐⭐⭐⭐⭐ Excellent</option>
              <option value="4">⭐⭐⭐⭐ Very Good</option>
              <option value="3" selected>⭐⭐⭐ Meets Expectations</option>
              <option value="2">⭐⭐ Needs Improvement</option>
              <option value="1">⭐ Below Expectations</option>
            </select>
          </div>
          
          <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:.7rem;">
            <div class="ultra-form-group"><label>Productivity</label>
              <select name="productivity_score" class="ultra-form-control">
                {% for i in range(1,6) %}<option value="{{ i }}" {% if i==3 %}selected{% endif %}>{{ i }}/5</option>{% endfor %}
              </select>
            </div>
            <div class="ultra-form-group"><label>Teamwork</label>
              <select name="teamwork_score" class="ultra-form-control">
                {% for i in range(1,6) %}<option value="{{ i }}" {% if i==3 %}selected{% endif %}>{{ i }}/5</option>{% endfor %}
              </select>
            </div>
            <div class="ultra-form-group"><label>Initiative</label>
              <select name="initiative_score" class="ultra-form-control">
                {% for i in range(1,6) %}<option value="{{ i }}" {% if i==3 %}selected{% endif %}>{{ i }}/5</option>{% endfor %}
              </select>
            </div>
          </div>
          
          <div class="ultra-form-group">
            <label>Manager Notes (visible to HR)</label>
            <textarea name="manager_notes" class="ultra-form-control" rows="4" placeholder="Your observations, comments, context..."></textarea>
          </div>
          
          <div class="ultra-form-group" style="background:#f59e0b15; padding:1rem; border-radius:8px; border:1px solid #f59e0b40;">
            <label style="display:flex; align-items:center; gap:.5rem; cursor:pointer;">
              <input type="checkbox" name="flag_for_hr" id="flagCheck" onchange="toggleFlagReason()">
              <strong style="color:#f59e0b;">🚩 Flag for urgent HR attention</strong>
            </label>
            <div id="flagReasonDiv" style="display:none; margin-top:.7rem;">
              <textarea name="flag_reason" class="ultra-form-control" rows="2" placeholder="Why this employee needs urgent HR attention?"></textarea>
            </div>
          </div>
          
          <div class="ultra-form-actions">
            <a href="{{ url_for('dh_reviews') }}" class="ultra-btn ultra-btn-secondary">← Back</a>
            <button type="submit" class="ultra-btn" style="background:#8b5cf6; color:white;">✓ Submit Review</button>
          </div>
        </form>
      </div>
    </div>

    <!-- RIGHT: Employee Info -->
    <div>
      <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; margin-bottom:1rem;">
        <h3 style="margin:0 0 .8rem 0; color:#94a3b8;">👤 Employee Info</h3>
        <table style="width:100%; font-size:.82rem;">
          <tr><td style="opacity:.6; padding:.3rem 0;">Email:</td><td>{{ assessment.email }}</td></tr>
          <tr><td style="opacity:.6; padding:.3rem 0;">Code:</td><td>{{ assessment.employee_code or '—' }}</td></tr>
          <tr><td style="opacity:.6; padding:.3rem 0;">Hire Date:</td><td>{{ assessment.hire_date.strftime('%b %Y') if assessment.hire_date else '—' }}</td></tr>
          <tr><td style="opacity:.6; padding:.3rem 0;">Tenure:</td><td>{{ assessment.years or 0 }} years</td></tr>
          <tr><td style="opacity:.6; padding:.3rem 0;">Salary:</td><td>{{ assessment.salary }} OMR</td></tr>
          <tr><td style="opacity:.6; padding:.3rem 0;">Role:</td><td>{{ assessment.role.replace('_',' ').title() if assessment.role else '' }}</td></tr>
        </table>
      </div>
      
      <div style="background:linear-gradient(135deg, #3b82f615, transparent); border-left:4px solid #3b82f6; border-radius:8px; padding:1rem;">
        <strong style="color:#3b82f6; font-size:.85rem;">💡 Tip</strong>
        <p style="margin:.4rem 0 0 0; font-size:.78rem; opacity:.85;">
          After your review, the HR Analyst will run an ML prediction. 
          If risk is high/critical, the Business Partner will design an intervention plan.
        </p>
      </div>
    </div>
  </div>
</div>

<script>
function toggleFlagReason() {
  const checked = document.getElementById('flagCheck').checked;
  document.getElementById('flagReasonDiv').style.display = checked ? 'block' : 'none';
}

async function submitReview() {
  const form = document.getElementById('reviewForm');
  const fd = new FormData(form);
  
  try {
    const res = await fetch('/api/dept-head/review', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      toast('✓ Review submitted! HR Analyst notified.', 'success');
      setTimeout(() => location.href = '/dept-head/reviews', 1200);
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
    'templates/staff/dh_dashboard.html': DH_DASHBOARD,
    'templates/staff/dh_team.html': DH_TEAM,
    'templates/staff/dh_reviews.html': DH_REVIEWS,
    'templates/staff/dh_review_detail.html': DH_REVIEW_DETAIL,
}

for path, content in files.items():
    with open(path, 'w') as f:
        f.write(content)
    print(f"   ✅ {path}")

print("\n" + "="*70)
print("✅ STEP 5 COMPLETE")
print("="*70)
print("""
Created 4 department head pages:
  🏛️  dh_dashboard.html      (Main hub with KPIs)
  👥 dh_team.html            (Team grid with risk indicators)
  ⏳ dh_reviews.html         (Pending reviews queue)
  📝 dh_review_detail.html   (Full review form)

👉 Next: python3 STEP6_HR_WORKFLOW_PAGES.py
""")

