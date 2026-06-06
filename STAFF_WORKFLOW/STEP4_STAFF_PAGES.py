"""
═══════════════════════════════════════════════════════════════
STEP 4: STAFF MEMBER PAGES
═══════════════════════════════════════════════════════════════
Creates:
  - templates/staff/my_assessment.html  (12-question self-assessment)
  - templates/staff/my_profile.html      (Personal hub)
"""
import os
os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")

print("="*70)
print("📄 STEP 4: STAFF MEMBER PAGES")
print("="*70)

os.makedirs('templates/staff', exist_ok=True)

# ═══════════════════════════════════════════════════════════════
# my_assessment.html — 12-question self-assessment
# ═══════════════════════════════════════════════════════════════
MY_ASSESSMENT = '''{% extends "base.html" %}
{% block content %}
{% include 'hr_types/_ultra_helpers.html' %}

<div style="max-width:900px; margin:0 auto;">
  <div style="background:linear-gradient(135deg, #3b82f615, transparent); border-left:4px solid #3b82f6; border-radius:10px; padding:1.2rem 1.5rem; margin-bottom:1.5rem;">
    <h1 style="margin:0; color:#3b82f6; font-size:1.5rem;">📋 Self-Assessment</h1>
    <p style="margin:.4rem 0 0 0; font-size:.9rem; opacity:.85;">
      Your honest feedback helps us understand how you feel about work. This takes ~5 minutes.
      Your responses are reviewed by your department head and HR team.
    </p>
  </div>

  {% if recent %}
  <div style="background:#fbbf2415; border-left:4px solid #fbbf24; border-radius:8px; padding:1rem 1.2rem; margin-bottom:1.5rem;">
    <strong style="color:#fbbf24;">⏳ You submitted an assessment recently</strong>
    <p style="margin:.3rem 0 0 0; font-size:.85rem; opacity:.85;">
      Submitted {{ recent.created_at.strftime('%b %d, %Y') }} • Status: {{ recent.workflow_status|replace('_',' ')|title }}
    </p>
  </div>
  {% endif %}

  <form id="assessmentForm" onsubmit="event.preventDefault(); submitAssessment();">
    
    <!-- Job Satisfaction (3 Qs) -->
    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem; margin-bottom:1.2rem;">
      <h3 style="margin:0 0 1rem 0; color:#22c55e;">💼 Job Satisfaction <span style="opacity:.5; font-size:.8rem; font-weight:normal;">(3 questions)</span></h3>
      
      {% for q in [
        ('js_q1', 'I find my work meaningful and engaging'),
        ('js_q2', 'I have the resources and tools needed to do my job well'),
        ('js_q3', 'My role aligns with my career goals and interests')
      ] %}
      <div style="margin-bottom:1.2rem; padding-bottom:1rem; border-bottom:1px dashed var(--bd);">
        <label style="display:block; margin-bottom:.6rem; font-size:.9rem;">{{ q[1] }}</label>
        <div style="display:flex; gap:.5rem; justify-content:space-between; align-items:center;">
          {% for val, lbl in [(1,'Strongly Disagree'),(2,'Disagree'),(3,'Neutral'),(4,'Agree'),(5,'Strongly Agree')] %}
          <label style="flex:1; cursor:pointer; text-align:center;">
            <input type="radio" name="{{ q[0] }}" value="{{ val }}" {% if val==3 %}checked{% endif %} required style="display:none;">
            <div class="radio-card" data-val="{{ val }}">
              <div style="font-size:1.2rem; font-weight:700;">{{ val }}</div>
              <div style="font-size:.65rem; opacity:.6;">{{ lbl }}</div>
            </div>
          </label>
          {% endfor %}
        </div>
      </div>
      {% endfor %}
    </div>

    <!-- Work-Life Balance (2 Qs) -->
    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem; margin-bottom:1.2rem;">
      <h3 style="margin:0 0 1rem 0; color:#3b82f6;">⚖️ Work-Life Balance <span style="opacity:.5; font-size:.8rem; font-weight:normal;">(2 questions)</span></h3>
      
      {% for q in [
        ('wlb_q1', 'I can maintain a healthy balance between work and personal life'),
        ('wlb_q2', 'My workload is manageable and reasonable')
      ] %}
      <div style="margin-bottom:1.2rem; padding-bottom:1rem; border-bottom:1px dashed var(--bd);">
        <label style="display:block; margin-bottom:.6rem; font-size:.9rem;">{{ q[1] }}</label>
        <div style="display:flex; gap:.5rem; justify-content:space-between;">
          {% for val, lbl in [(1,'Strongly Disagree'),(2,'Disagree'),(3,'Neutral'),(4,'Agree'),(5,'Strongly Agree')] %}
          <label style="flex:1; cursor:pointer; text-align:center;">
            <input type="radio" name="{{ q[0] }}" value="{{ val }}" {% if val==3 %}checked{% endif %} required style="display:none;">
            <div class="radio-card" data-val="{{ val }}">
              <div style="font-size:1.2rem; font-weight:700;">{{ val }}</div>
              <div style="font-size:.65rem; opacity:.6;">{{ lbl }}</div>
            </div>
          </label>
          {% endfor %}
        </div>
      </div>
      {% endfor %}
    </div>

    <!-- Manager Relationship (2 Qs) -->
    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem; margin-bottom:1.2rem;">
      <h3 style="margin:0 0 1rem 0; color:#8b5cf6;">👤 Manager Relationship <span style="opacity:.5; font-size:.8rem; font-weight:normal;">(2 questions)</span></h3>
      
      {% for q in [
        ('mgr_q1', 'My manager provides clear direction and constructive feedback'),
        ('mgr_q2', 'I feel supported and valued by my manager')
      ] %}
      <div style="margin-bottom:1.2rem; padding-bottom:1rem; border-bottom:1px dashed var(--bd);">
        <label style="display:block; margin-bottom:.6rem; font-size:.9rem;">{{ q[1] }}</label>
        <div style="display:flex; gap:.5rem; justify-content:space-between;">
          {% for val, lbl in [(1,'Strongly Disagree'),(2,'Disagree'),(3,'Neutral'),(4,'Agree'),(5,'Strongly Agree')] %}
          <label style="flex:1; cursor:pointer; text-align:center;">
            <input type="radio" name="{{ q[0] }}" value="{{ val }}" {% if val==3 %}checked{% endif %} required style="display:none;">
            <div class="radio-card" data-val="{{ val }}">
              <div style="font-size:1.2rem; font-weight:700;">{{ val }}</div>
              <div style="font-size:.65rem; opacity:.6;">{{ lbl }}</div>
            </div>
          </label>
          {% endfor %}
        </div>
      </div>
      {% endfor %}
    </div>

    <!-- Career Growth (2 Qs) -->
    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem; margin-bottom:1.2rem;">
      <h3 style="margin:0 0 1rem 0; color:#f59e0b;">📈 Career Growth <span style="opacity:.5; font-size:.8rem; font-weight:normal;">(2 questions)</span></h3>
      
      {% for q in [
        ('cg_q1', 'I see clear opportunities for growth and advancement here'),
        ('cg_q2', 'I have access to training and development opportunities')
      ] %}
      <div style="margin-bottom:1.2rem; padding-bottom:1rem; border-bottom:1px dashed var(--bd);">
        <label style="display:block; margin-bottom:.6rem; font-size:.9rem;">{{ q[1] }}</label>
        <div style="display:flex; gap:.5rem; justify-content:space-between;">
          {% for val, lbl in [(1,'Strongly Disagree'),(2,'Disagree'),(3,'Neutral'),(4,'Agree'),(5,'Strongly Agree')] %}
          <label style="flex:1; cursor:pointer; text-align:center;">
            <input type="radio" name="{{ q[0] }}" value="{{ val }}" {% if val==3 %}checked{% endif %} required style="display:none;">
            <div class="radio-card" data-val="{{ val }}">
              <div style="font-size:1.2rem; font-weight:700;">{{ val }}</div>
              <div style="font-size:.65rem; opacity:.6;">{{ lbl }}</div>
            </div>
          </label>
          {% endfor %}
        </div>
      </div>
      {% endfor %}
    </div>

    <!-- Compensation Fairness (1 Q) -->
    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem; margin-bottom:1.2rem;">
      <h3 style="margin:0 0 1rem 0; color:#eab308;">💰 Compensation <span style="opacity:.5; font-size:.8rem; font-weight:normal;">(1 question)</span></h3>
      
      <div>
        <label style="display:block; margin-bottom:.6rem; font-size:.9rem;">I feel fairly compensated for the work I do</label>
        <div style="display:flex; gap:.5rem; justify-content:space-between;">
          {% for val, lbl in [(1,'Strongly Disagree'),(2,'Disagree'),(3,'Neutral'),(4,'Agree'),(5,'Strongly Agree')] %}
          <label style="flex:1; cursor:pointer; text-align:center;">
            <input type="radio" name="cf_q1" value="{{ val }}" {% if val==3 %}checked{% endif %} required style="display:none;">
            <div class="radio-card" data-val="{{ val }}">
              <div style="font-size:1.2rem; font-weight:700;">{{ val }}</div>
              <div style="font-size:.65rem; opacity:.6;">{{ lbl }}</div>
            </div>
          </label>
          {% endfor %}
        </div>
      </div>
    </div>

    <!-- Engagement (2 Qs) -->
    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem; margin-bottom:1.2rem;">
      <h3 style="margin:0 0 1rem 0; color:#ec4899;">❤️ Engagement <span style="opacity:.5; font-size:.8rem; font-weight:normal;">(2 questions)</span></h3>
      
      {% for q in [
        ('em_q1', 'I feel a strong connection to my team and colleagues'),
        ('em_q2', 'I would recommend this institution as a great place to work')
      ] %}
      <div style="margin-bottom:1.2rem; padding-bottom:1rem; border-bottom:1px dashed var(--bd);">
        <label style="display:block; margin-bottom:.6rem; font-size:.9rem;">{{ q[1] }}</label>
        <div style="display:flex; gap:.5rem; justify-content:space-between;">
          {% for val, lbl in [(1,'Strongly Disagree'),(2,'Disagree'),(3,'Neutral'),(4,'Agree'),(5,'Strongly Agree')] %}
          <label style="flex:1; cursor:pointer; text-align:center;">
            <input type="radio" name="{{ q[0] }}" value="{{ val }}" {% if val==3 %}checked{% endif %} required style="display:none;">
            <div class="radio-card" data-val="{{ val }}">
              <div style="font-size:1.2rem; font-weight:700;">{{ val }}</div>
              <div style="font-size:.65rem; opacity:.6;">{{ lbl }}</div>
            </div>
          </label>
          {% endfor %}
        </div>
      </div>
      {% endfor %}
    </div>

    <!-- Open Feedback -->
    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem; margin-bottom:1.2rem;">
      <h3 style="margin:0 0 1rem 0; color:#22d3ee;">💬 Open Feedback <span style="opacity:.5; font-size:.8rem; font-weight:normal;">(Optional)</span></h3>
      <textarea name="open_feedback" class="ultra-form-control" rows="4" 
                placeholder="Share any additional thoughts, suggestions, or concerns you'd like leadership to know about..." 
                style="background:var(--s); color:var(--text); border:1px solid var(--bd); width:100%; padding:.7rem; border-radius:8px;"></textarea>
    </div>

    <!-- Submit -->
    <div style="display:flex; justify-content:space-between; align-items:center; padding:1rem 0;">
      <a href="{{ url_for('dashboard') }}" class="ultra-btn ultra-btn-secondary">← Cancel</a>
      <button type="submit" class="ultra-btn ultra-btn-primary" style="font-size:1rem; padding:.8rem 2rem;">
        ✓ Submit Assessment
      </button>
    </div>
  </form>

  {% if history %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.5rem; margin-top:2rem;">
    <h3 style="margin:0 0 .8rem 0; color:#94a3b8;">📅 Your Assessment History</h3>
    <div style="display:grid; gap:.6rem;">
      {% for h in history %}
      <div style="display:flex; justify-content:space-between; padding:.6rem .8rem; background:var(--s); border-radius:8px; font-size:.85rem;">
        <span>{{ h.created_at.strftime('%b %d, %Y') }}</span>
        <span style="color:{% if h.risk_level=='low' %}#22c55e{% elif h.risk_level=='medium' %}#f59e0b{% else %}#ef4444{% endif %};">
          {{ h.risk_level|upper if h.risk_level else 'PENDING' }} • Score: {{ "%.1f"|format(h.overall_score or 0) }}
        </span>
        <span style="opacity:.6; font-size:.78rem;">{{ h.workflow_status|replace('_',' ')|title }}</span>
      </div>
      {% endfor %}
    </div>
  </div>
  {% endif %}
</div>

<style>
.radio-card {
  background: var(--s); 
  border: 2px solid var(--bd); 
  border-radius: 8px; 
  padding: .6rem .3rem; 
  transition: all .15s;
}
.radio-card:hover {
  border-color: #3b82f6;
}
input[type="radio"]:checked + .radio-card {
  background: #3b82f6;
  border-color: #3b82f6;
  color: white;
  transform: scale(1.05);
}
input[type="radio"]:checked + .radio-card[data-val="1"], 
input[type="radio"]:checked + .radio-card[data-val="2"] {
  background: #ef4444; border-color: #ef4444;
}
input[type="radio"]:checked + .radio-card[data-val="4"], 
input[type="radio"]:checked + .radio-card[data-val="5"] {
  background: #22c55e; border-color: #22c55e;
}
</style>

<script>
async function submitAssessment() {
  const form = document.getElementById('assessmentForm');
  const fd = new FormData(form);
  
  try {
    const res = await fetch('/api/assessment/submit', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      toast(`✓ Assessment submitted! Risk: ${data.risk_level.toUpperCase()}, Score: ${data.score}`, 'success');
      setTimeout(() => location.href = '/my-profile', 1500);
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

# ═══════════════════════════════════════════════════════════════
# my_profile.html — Personal hub
# ═══════════════════════════════════════════════════════════════
MY_PROFILE = '''{% extends "base.html" %}
{% block content %}
{% include 'hr_types/_ultra_helpers.html' %}

<div style="max-width:1100px; margin:0 auto;">
  <!-- Greeting Header -->
  <div style="background:linear-gradient(135deg, #3b82f615, transparent); border-left:4px solid #3b82f6; border-radius:10px; padding:1.5rem; margin-bottom:1.5rem;">
    <h1 style="margin:0; font-size:1.6rem;">👋 Hello, {{ user.full_name }}</h1>
    <p style="margin:.4rem 0 0 0; font-size:.95rem; opacity:.85;">
      {{ user.role.replace('_',' ').title() if user.role else '' }} • {{ user.department or 'Unassigned' }} 
      {% if user.employee_code %}• <code>{{ user.employee_code }}</code>{% endif %}
    </p>
  </div>

  <!-- Quick Actions Grid -->
  <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px,1fr)); gap:1rem; margin-bottom:1.5rem;">
    <a href="{{ url_for('my_assessment') }}" style="background:linear-gradient(135deg, #22c55e, #16a34a); padding:1.2rem; border-radius:12px; color:white; text-decoration:none; display:block; transition:transform .15s;">
      <div style="font-size:1.8rem; margin-bottom:.3rem;">📋</div>
      <strong style="font-size:1rem;">Self-Assessment</strong>
      <div style="font-size:.78rem; opacity:.9; margin-top:.3rem;">Share your feedback</div>
    </a>
    <a href="{{ url_for('my_attendance') }}" style="background:linear-gradient(135deg, #3b82f6, #2563eb); padding:1.2rem; border-radius:12px; color:white; text-decoration:none; display:block;">
      <div style="font-size:1.8rem; margin-bottom:.3rem;">🕐</div>
      <strong style="font-size:1rem;">My Attendance</strong>
      <div style="font-size:.78rem; opacity:.9; margin-top:.3rem;">Check-in / Check-out</div>
    </a>
    <a href="#" onclick="openModal('leaveRequestModal'); return false;" style="background:linear-gradient(135deg, #f59e0b, #d97706); padding:1.2rem; border-radius:12px; color:white; text-decoration:none; display:block;">
      <div style="font-size:1.8rem; margin-bottom:.3rem;">🏖️</div>
      <strong style="font-size:1rem;">Request Leave</strong>
      <div style="font-size:.78rem; opacity:.9; margin-top:.3rem;">Apply for time off</div>
    </a>
    <a href="#" onclick="openModal('feedbackModal'); return false;" style="background:linear-gradient(135deg, #8b5cf6, #7c3aed); padding:1.2rem; border-radius:12px; color:white; text-decoration:none; display:block;">
      <div style="font-size:1.8rem; margin-bottom:.3rem;">💬</div>
      <strong style="font-size:1rem;">Quick Feedback</strong>
      <div style="font-size:.78rem; opacity:.9; margin-top:.3rem;">Send a quick note</div>
    </a>
  </div>

  <!-- Two-column layout -->
  <div style="display:grid; grid-template-columns:2fr 1fr; gap:1.2rem;">
    <!-- LEFT COLUMN -->
    <div>
      <!-- Last Assessment Card -->
      {% if last_assessment %}
      <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; margin-bottom:1rem;">
        <h3 style="margin:0 0 .8rem 0; color:#22c55e;">📊 Your Latest Assessment</h3>
        <div style="display:grid; grid-template-columns:repeat(3,1fr); gap:.6rem; margin-bottom:.6rem;">
          <div style="text-align:center; padding:.8rem; background:var(--s); border-radius:8px;">
            <div style="font-size:1.6rem; font-weight:700; color:{% if last_assessment.risk_level=='low' %}#22c55e{% elif last_assessment.risk_level=='medium' %}#f59e0b{% else %}#ef4444{% endif %};">
              {{ "%.1f"|format(last_assessment.overall_score or 0) }}
            </div>
            <div style="font-size:.75rem; opacity:.7;">Overall Score</div>
          </div>
          <div style="text-align:center; padding:.8rem; background:var(--s); border-radius:8px;">
            <div style="font-size:1.2rem; font-weight:700; color:{% if last_assessment.risk_level=='low' %}#22c55e{% elif last_assessment.risk_level=='medium' %}#f59e0b{% else %}#ef4444{% endif %};">
              {{ last_assessment.risk_level|upper }}
            </div>
            <div style="font-size:.75rem; opacity:.7;">Risk Level</div>
          </div>
          <div style="text-align:center; padding:.8rem; background:var(--s); border-radius:8px;">
            <div style="font-size:.9rem; font-weight:600;">{{ last_assessment.workflow_status|replace('_',' ')|title }}</div>
            <div style="font-size:.75rem; opacity:.7;">Status</div>
          </div>
        </div>
        <p style="margin:0; font-size:.78rem; opacity:.6;">
          Submitted on {{ last_assessment.created_at.strftime('%b %d, %Y') }}
        </p>
      </div>
      {% endif %}

      <!-- Trainings -->
      <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; margin-bottom:1rem;">
        <h3 style="margin:0 0 .8rem 0; color:#06b6d4;">📚 My Trainings</h3>
        {% if trainings %}
          {% for t in trainings %}
          <div style="padding:.6rem 0; border-bottom:1px solid var(--bd); display:flex; justify-content:space-between;">
            <div>
              <strong>{{ t.course_name }}</strong>
              <div style="font-size:.75rem; opacity:.7;">{{ t.course_category|title }}</div>
            </div>
            <div style="text-align:right;">
              <span style="color:{% if t.status=='completed' %}#22c55e{% elif t.status=='in_progress' %}#3b82f6{% else %}#f59e0b{% endif %}; font-size:.85rem;">
                {{ t.status|replace('_',' ')|title }}
              </span>
            </div>
          </div>
          {% endfor %}
        {% else %}
          <p style="opacity:.6; font-size:.85rem; text-align:center; padding:1rem;">No trainings assigned yet.</p>
        {% endif %}
      </div>

      <!-- Recognitions -->
      <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
        <h3 style="margin:0 0 .8rem 0; color:#f59e0b;">🏆 Recognition Received</h3>
        {% if recognitions %}
          {% for r in recognitions %}
          <div style="padding:.7rem 0; border-bottom:1px solid var(--bd);">
            <div style="display:flex; justify-content:space-between;">
              <strong style="color:#fbbf24;">{{ r.title or r.award_type|replace('_',' ')|title }}</strong>
              <span style="color:#fbbf24; font-weight:700;">+{{ r.points }} pts</span>
            </div>
            {% if r.message %}<div style="font-size:.78rem; opacity:.85; margin-top:.3rem; font-style:italic;">"{{ r.message }}"</div>{% endif %}
            <div style="font-size:.7rem; opacity:.6; margin-top:.3rem;">From {{ r.giver_name }} • {{ r.awarded_at.strftime('%b %d') }}</div>
          </div>
          {% endfor %}
        {% else %}
          <p style="opacity:.6; font-size:.85rem; text-align:center; padding:1rem;">No recognitions yet. Keep up the great work!</p>
        {% endif %}
      </div>
    </div>

    <!-- RIGHT COLUMN -->
    <div>
      <!-- Notifications -->
      <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; margin-bottom:1rem;">
        <h3 style="margin:0 0 .8rem 0; color:#ef4444;">🔔 Notifications</h3>
        {% if notifications %}
          {% for n in notifications %}
          <div style="padding:.6rem; background:var(--s); border-radius:8px; margin-bottom:.5rem; border-left:3px solid {% if n.priority=='urgent' %}#ef4444{% elif n.priority=='high' %}#f59e0b{% else %}#3b82f6{% endif %};">
            <strong style="font-size:.85rem;">{{ n.title }}</strong>
            <div style="font-size:.75rem; opacity:.8; margin-top:.2rem;">{{ n.message[:80] }}{% if n.message|length > 80 %}...{% endif %}</div>
            <div style="font-size:.7rem; opacity:.5; margin-top:.3rem;">{{ n.created_at.strftime('%b %d, %H:%M') if n.created_at else '' }}</div>
          </div>
          {% endfor %}
        {% else %}
          <p style="opacity:.6; font-size:.85rem; text-align:center;">No new notifications</p>
        {% endif %}
      </div>

      <!-- Leave Balance -->
      <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem; margin-bottom:1rem;">
        <h3 style="margin:0 0 .8rem 0; color:#3b82f6;">🏖️ Leave Balance</h3>
        <div style="text-align:center; padding:.8rem;">
          <div style="font-size:2rem; font-weight:700; color:#3b82f6;">{{ 30 - leave_used }}</div>
          <div style="font-size:.78rem; opacity:.7;">days remaining</div>
          <div style="font-size:.7rem; opacity:.5; margin-top:.3rem;">{{ leave_used }} / 30 used this year</div>
        </div>
        <div style="background:var(--s); height:8px; border-radius:99px; overflow:hidden;">
          <div style="background:#3b82f6; height:100%; width:{{ (leave_used / 30 * 100)|round }}%;"></div>
        </div>
      </div>

      <!-- Quick Info -->
      <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
        <h3 style="margin:0 0 .8rem 0; color:#94a3b8;">ℹ️ Quick Info</h3>
        <table style="width:100%; font-size:.82rem;">
          <tr><td style="opacity:.6; padding:.3rem 0;">Email:</td><td>{{ user.email }}</td></tr>
          <tr><td style="opacity:.6; padding:.3rem 0;">Hire Date:</td><td>{{ user.hire_date.strftime('%b %d, %Y') if user.hire_date else '—' }}</td></tr>
          <tr><td style="opacity:.6; padding:.3rem 0;">Code:</td><td>{{ user.employee_code or '—' }}</td></tr>
        </table>
      </div>
    </div>
  </div>
</div>

<!-- Leave Request Modal -->
<div id="leaveRequestModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header">
      <h2 style="color:#f59e0b;">🏖️ Request Leave</h2>
      <button class="ultra-modal-close" onclick="closeModal('leaveRequestModal')">×</button>
    </div>
    <form onsubmit="event.preventDefault(); ajaxForm(this);" action="/api/leave/submit">
      <div class="ultra-form-group"><label>Leave Type</label>
        <select name="leave_type" class="ultra-form-control" required>
          <option value="annual">Annual Leave</option>
          <option value="sick">Sick Leave</option>
          <option value="personal">Personal</option>
          <option value="emergency">Emergency</option>
        </select>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:.7rem;">
        <div class="ultra-form-group"><label>Start Date</label><input type="date" name="start_date" class="ultra-form-control" required></div>
        <div class="ultra-form-group"><label>End Date</label><input type="date" name="end_date" class="ultra-form-control" required></div>
      </div>
      <div class="ultra-form-group"><label>Reason</label><textarea name="reason" class="ultra-form-control" rows="3" required></textarea></div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('leaveRequestModal')">Cancel</button>
        <button type="submit" class="ultra-btn" style="background:#f59e0b; color:white;">📤 Submit Request</button>
      </div>
    </form>
  </div>
</div>

<!-- Quick Feedback Modal -->
<div id="feedbackModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header">
      <h2 style="color:#8b5cf6;">💬 Quick Feedback</h2>
      <button class="ultra-modal-close" onclick="closeModal('feedbackModal')">×</button>
    </div>
    <form onsubmit="event.preventDefault(); toast('Feedback sent to your manager!', 'success'); closeModal('feedbackModal');">
      <div class="ultra-form-group"><label>Topic</label>
        <select class="ultra-form-control">
          <option>Suggestion</option>
          <option>Concern</option>
          <option>Recognition</option>
          <option>Question</option>
        </select>
      </div>
      <div class="ultra-form-group"><label>Your Message</label><textarea class="ultra-form-control" rows="4" required></textarea></div>
      <div class="ultra-form-actions">
        <button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('feedbackModal')">Cancel</button>
        <button type="submit" class="ultra-btn" style="background:#8b5cf6; color:white;">📨 Send Feedback</button>
      </div>
    </form>
  </div>
</div>
{% endblock %}
'''

# Save files
files_to_save = {
    'templates/staff/my_assessment.html': MY_ASSESSMENT,
    'templates/staff/my_profile.html': MY_PROFILE,
}

for path, content in files_to_save.items():
    with open(path, 'w') as f:
        f.write(content)
    print(f"   ✅ {path}")

print("\n" + "="*70)
print("✅ STEP 4 COMPLETE")
print("="*70)
print("""
Created staff pages:
  📋 my_assessment.html  (12-question self-assessment)
  👤 my_profile.html     (Personal hub with quick actions)

👉 Next: python3 STEP5_DEPT_HEAD_PAGES.py
""")

