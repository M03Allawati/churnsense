"""
═══════════════════════════════════════════════════════════════════════
PHASE 3: MANAGER 360° INPUT SYSTEM
═══════════════════════════════════════════════════════════════════════
Adds Manager/HR input page with:
  - Performance Metrics (quality, goals, skills, initiative, reliability)
  - Behavioral Indicators (absences, lateness, engagement)
  - Compensation Context (raises, bonuses, market position)
  - Career Indicators (promotion gap, training, mobility, skills gaps)
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("👔 PHASE 3: Manager 360° Input System")
print("="*70)

shutil.copy('app.py', f'app.py.bak_ultra_phase3_{TS}')
shutil.copy('templates/base.html', f'templates/base.html.bak_ultra_phase3_{TS}')
print(f"📦 Backups created")

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Create Manager 360 Hub page (list of team members)
# ═══════════════════════════════════════════════════════════════════
print("\n[1/5] Creating Manager 360 Hub template ...")

MGR360_HUB = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">👔 Manager 360° Input</h1>
</div>

<div style="background:linear-gradient(135deg, #8b5cf615, transparent); border:1px solid #8b5cf640; border-radius:14px; padding:1.5rem; margin-bottom:1.2rem;">
  <h3 style="margin:0 0 .4rem 0; color:#8b5cf6;">Manager Performance Input</h3>
  <p style="margin:0; opacity:.85; font-size:.9rem;">
    Submit comprehensive performance & behavioral data per team member. This enriches ML predictions with manager-observed signals that self-assessments miss.
  </p>
  <p style="margin:.5rem 0 0 0; font-size:.78rem; opacity:.7;">
    💡 Best practice: Update quarterly, after 1:1 meetings, or when significant changes occur.
  </p>
</div>

<!-- Stats -->
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  <div class="card" style="border-left:4px solid #3b82f6;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">TEAM MEMBERS</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem;">{{ stats.total }}</div>
  </div>
  <div class="card" style="border-left:4px solid #22c55e;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">UP-TO-DATE</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem; color:#22c55e;">{{ stats.recent }}</div>
    <div style="font-size:.72rem; opacity:.55;">last 90 days</div>
  </div>
  <div class="card" style="border-left:4px solid #f59e0b;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">NEEDS UPDATE</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem; color:#f59e0b;">{{ stats.stale }}</div>
  </div>
  <div class="card" style="border-left:4px solid #ef4444;">
    <div style="font-size:.7rem; opacity:.6; text-transform:uppercase;">NEVER ASSESSED</div>
    <div style="font-size:1.8rem; font-weight:700; margin-top:.3rem; color:#ef4444;">{{ stats.never }}</div>
  </div>
</div>

<!-- Team table -->
<div class="card">
  <h3 style="margin:0 0 .8rem 0; font-size:.95rem;">👥 Team Roster</h3>
  {% if team %}
  <table style="width:100%; border-collapse:collapse;">
    <thead><tr style="border-bottom:1px solid var(--bd);">
      <th style="text-align:left; padding:.55rem; font-size:.72rem; opacity:.7;">EMPLOYEE</th>
      <th style="text-align:left; padding:.55rem; font-size:.72rem; opacity:.7;">DEPT</th>
      <th style="text-align:center; padding:.55rem; font-size:.72rem; opacity:.7;">LAST 360</th>
      <th style="text-align:center; padding:.55rem; font-size:.72rem; opacity:.7;">RECOMMENDATION</th>
      <th style="text-align:center; padding:.55rem; font-size:.72rem; opacity:.7;">SELF-RISK</th>
      <th style="text-align:right; padding:.55rem; font-size:.72rem; opacity:.7;">ACTION</th>
    </tr></thead>
    <tbody>
    {% for m in team %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem;">
        <strong style="font-size:.85rem;">{{ m.full_name }}</strong>
        <div style="font-size:.7rem; opacity:.55;">{{ m.employee_code or m.email[:30] }}</div>
      </td>
      <td style="padding:.55rem; font-size:.8rem;">{{ m.department or '—' }}</td>
      <td style="padding:.55rem; text-align:center;">
        {% if m.last_360 %}
          <span style="font-size:.78rem;">{{ m.last_360.strftime('%b %d') }}</span>
          {% if m.days_since_360 and m.days_since_360 > 90 %}
            <div style="font-size:.65rem; color:#f59e0b;">⚠ {{ m.days_since_360 }}d ago</div>
          {% else %}
            <div style="font-size:.65rem; color:#22c55e;">✓ Recent</div>
          {% endif %}
        {% else %}
          <span style="color:#ef4444; font-size:.78rem;">Never</span>
        {% endif %}
      </td>
      <td style="padding:.55rem; text-align:center;">
        {% if m.last_recommendation %}
          {% set rec_colors = {
            'retain_priority': '#22c55e',
            'retain_standard': '#3b82f6',
            'monitor': '#f59e0b',
            'high_risk': '#ef4444',
            'let_go': '#94a3b8'
          } %}
          <span style="padding:.2rem .55rem; border-radius:99px; font-size:.7rem; font-weight:600;
                background:{{ rec_colors.get(m.last_recommendation, '#94a3b8') }}20;
                color:{{ rec_colors.get(m.last_recommendation, '#94a3b8') }};">
            {{ m.last_recommendation|replace('_',' ')|title }}
          </span>
        {% else %}
          <span style="opacity:.4; font-size:.72rem;">—</span>
        {% endif %}
      </td>
      <td style="padding:.55rem; text-align:center;">
        {% if m.self_risk %}
        <span style="padding:.15rem .4rem; border-radius:99px; font-size:.7rem; font-weight:600;
              background:{% if m.self_risk=='critical' %}#dc262620; color:#dc2626
              {% elif m.self_risk=='high' %}#ef444420; color:#ef4444
              {% elif m.self_risk=='medium' %}#f59e0b20; color:#f59e0b
              {% else %}#22c55e20; color:#22c55e{% endif %};">
          {{ m.self_risk|upper }}
        </span>
        {% else %}
          <span style="opacity:.4; font-size:.72rem;">No data</span>
        {% endif %}
      </td>
      <td style="padding:.55rem; text-align:right;">
        <a href="{{ url_for('mgr360_form', employee_id=m.id) }}" style="padding:.35rem .8rem; background:#8b5cf6; color:white; text-decoration:none; border-radius:5px; font-size:.78rem; font-weight:600;">
          {% if m.last_360 %}🔄 Update{% else %}➕ Assess{% endif %}
        </a>
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  {% else %}
  <p style="text-align:center; opacity:.6; padding:2rem;">No team members found.</p>
  {% endif %}
</div>
{% endblock %}
'''

with open('templates/staff/mgr360_hub.html', 'w') as f:
    f.write(MGR360_HUB)
print("   ✓ templates/staff/mgr360_hub.html")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Create Manager 360 Form (single employee)
# ═══════════════════════════════════════════════════════════════════
print("\n[2/5] Creating Manager 360 Form template ...")

MGR360_FORM = '''{% extends "base.html" %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">📝 Manager 360° Input — {{ emp.full_name }}</h1>
</div>

<div style="background:linear-gradient(135deg, #8b5cf615, transparent); border:1px solid #8b5cf640; border-radius:14px; padding:1.2rem 1.5rem; margin-bottom:1rem;">
  <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:.8rem;">
    <div>
      <h3 style="margin:0 0 .3rem 0; color:#8b5cf6;">{{ emp.full_name }}</h3>
      <div style="font-size:.82rem; opacity:.8;">
        {{ emp.role.replace('_',' ').title() if emp.role else '' }} • {{ emp.department or '—' }} • {{ emp.employee_code or '—' }}
      </div>
      <div style="font-size:.75rem; opacity:.65; margin-top:.2rem;">
        {{ emp.years_at_company or 0 }} years tenure • {{ emp.email }}
      </div>
    </div>
    {% if last %}
    <div style="text-align:right; font-size:.78rem; opacity:.7;">
      Last 360: <strong>{{ last.created_at.strftime('%b %d, %Y') }}</strong>
    </div>
    {% endif %}
  </div>
</div>

<form id="mgr360Form" onsubmit="event.preventDefault(); submitForm();">
  <input type="hidden" name="employee_id" value="{{ emp.id }}">

  <!-- SECTION A: Performance Metrics -->
  <div class="card" style="border-left:3px solid #22c55e; margin-bottom:.8rem;">
    <h3 style="margin:0 0 .8rem 0; color:#22c55e; font-size:.95rem;">📊 A. Performance Metrics</h3>
    
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px,1fr)); gap:.7rem;">
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Quality of Work *</label>
        <select name="quality_of_work" required style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
          <option value="5" {% if last and last.quality_of_work==5 %}selected{% endif %}>⭐⭐⭐⭐⭐ Excellent</option>
          <option value="4" {% if last and last.quality_of_work==4 %}selected{% endif %}>⭐⭐⭐⭐ Very Good</option>
          <option value="3" {% if not last or last.quality_of_work==3 %}selected{% endif %}>⭐⭐⭐ Meets Expectations</option>
          <option value="2" {% if last and last.quality_of_work==2 %}selected{% endif %}>⭐⭐ Below Expectations</option>
          <option value="1" {% if last and last.quality_of_work==1 %}selected{% endif %}>⭐ Poor</option>
        </select>
      </div>
      
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Goal Achievement % *</label>
        <input type="number" name="goal_achievement_pct" min="0" max="100" value="{{ last.goal_achievement_pct if last else 70 }}" required style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
      </div>
      
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Skills Proficiency *</label>
        <select name="skills_proficiency" required style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
          {% for i in range(5,0,-1) %}
          <option value="{{ i }}" {% if (last and last.skills_proficiency==i) or (not last and i==3) %}selected{% endif %}>{{ i }}/5</option>
          {% endfor %}
        </select>
      </div>
      
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Initiative Shown *</label>
        <select name="initiative_shown" required style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
          {% for i in range(5,0,-1) %}
          <option value="{{ i }}" {% if (last and last.initiative_shown==i) or (not last and i==3) %}selected{% endif %}>{{ i }}/5</option>
          {% endfor %}
        </select>
      </div>
      
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Reliability *</label>
        <select name="reliability_score" required style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
          {% for i in range(5,0,-1) %}
          <option value="{{ i }}" {% if (last and last.reliability_score==i) or (not last and i==3) %}selected{% endif %}>{{ i }}/5</option>
          {% endfor %}
        </select>
      </div>
    </div>
  </div>

  <!-- SECTION B: Behavioral Indicators -->
  <div class="card" style="border-left:3px solid #f59e0b; margin-bottom:.8rem;">
    <h3 style="margin:0 0 .8rem 0; color:#f59e0b; font-size:.95rem;">⚡ B. Behavioral Indicators (Last 30 Days)</h3>
    
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px,1fr)); gap:.7rem;">
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Absences (days)</label>
        <input type="number" name="absences_last_30d" min="0" max="30" value="{{ last.absences_last_30d if last else 0 }}" style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
      </div>
      
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Late Arrivals</label>
        <input type="number" name="late_arrivals_last_30d" min="0" max="30" value="{{ last.late_arrivals_last_30d if last else 0 }}" style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
      </div>
      
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Sick Leave Pattern</label>
        <select name="sick_leave_frequency" style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
          <option value="low" {% if last and last.sick_leave_frequency=='low' %}selected{% endif %}>Low (rare)</option>
          <option value="normal" {% if not last or last.sick_leave_frequency=='normal' %}selected{% endif %}>Normal</option>
          <option value="high" {% if last and last.sick_leave_frequency=='high' %}selected{% endif %}>High (frequent)</option>
        </select>
      </div>
      
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Conflict Incidents</label>
        <input type="number" name="conflict_incidents" min="0" max="20" value="{{ last.conflict_incidents if last else 0 }}" style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
      </div>
    </div>
    
    <div style="margin-top:.7rem;">
      <label style="display:flex; align-items:center; gap:.4rem; cursor:pointer; font-size:.85rem;">
        <input type="checkbox" name="visible_disengagement" value="1" {% if last and last.visible_disengagement %}checked{% endif %}>
        <strong style="color:#f59e0b;">⚠ Visible disengagement signs observed</strong>
        <span style="font-size:.7rem; opacity:.6;">(reduced participation, withdrawn, etc.)</span>
      </label>
    </div>
  </div>

  <!-- SECTION C: Compensation Context -->
  <div class="card" style="border-left:3px solid #eab308; margin-bottom:.8rem;">
    <h3 style="margin:0 0 .8rem 0; color:#eab308; font-size:.95rem;">💰 C. Compensation Context</h3>
    
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px,1fr)); gap:.7rem;">
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Months Since Last Raise</label>
        <input type="number" name="months_since_last_raise_obs" min="0" max="240" value="{{ last.months_since_last_raise_obs if last else '' }}" placeholder="e.g., 18" style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
      </div>
      
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Last Bonus (OMR)</label>
        <input type="number" name="last_bonus_amount" min="0" step="0.01" value="{{ last.last_bonus_amount if last else 0 }}" style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
      </div>
      
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Recognitions (last 6m)</label>
        <input type="number" name="recognition_count_6m_obs" min="0" max="50" value="{{ last.recognition_count_6m_obs if last else 0 }}" style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
      </div>
      
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Salary vs Market</label>
        <select name="salary_vs_market" style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
          <option value="unknown" {% if not last or last.salary_vs_market=='unknown' %}selected{% endif %}>Unknown</option>
          <option value="below" {% if last and last.salary_vs_market=='below' %}selected{% endif %}>Below market ⚠</option>
          <option value="at" {% if last and last.salary_vs_market=='at' %}selected{% endif %}>At market ✓</option>
          <option value="above" {% if last and last.salary_vs_market=='above' %}selected{% endif %}>Above market ⭐</option>
        </select>
      </div>
    </div>
  </div>

  <!-- SECTION D: Career Indicators -->
  <div class="card" style="border-left:3px solid #06b6d4; margin-bottom:.8rem;">
    <h3 style="margin:0 0 .8rem 0; color:#06b6d4; font-size:.95rem;">🚀 D. Career Indicators</h3>
    <p style="margin:0 0 .7rem 0; font-size:.75rem; opacity:.65; font-style:italic;">
      💡 Workday 2025: Stalled career growth is the #1 reason top performers quit.
    </p>
    
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px,1fr)); gap:.7rem;">
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Months Since Last Promotion</label>
        <input type="number" name="months_since_last_promotion_obs" min="0" max="240" value="{{ last.months_since_last_promotion_obs if last else '' }}" placeholder="e.g., 24" style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
      </div>
      
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Training Hours (last year)</label>
        <input type="number" name="training_hours_completed_obs" min="0" max="500" step="0.5" value="{{ last.training_hours_completed_obs if last else 0 }}" style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
      </div>
      
      <div>
        <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Internal Mobility Offered</label>
        <input type="number" name="internal_mobility_offered" min="0" max="20" value="{{ last.internal_mobility_offered if last else 0 }}" placeholder="opportunities last year" style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem;">
      </div>
    </div>
    
    <div style="margin-top:.7rem;">
      <label style="display:flex; align-items:center; gap:.4rem; cursor:pointer; font-size:.85rem; margin-bottom:.4rem;">
        <input type="checkbox" name="skills_gap_identified" id="skillsGapCheck" value="1" {% if last and last.skills_gap_identified %}checked{% endif %} onchange="document.getElementById('skillsGapDiv').style.display = this.checked ? 'block' : 'none'">
        <strong style="color:#06b6d4;">🎯 Skills gap identified</strong>
      </label>
      <div id="skillsGapDiv" style="display:{% if last and last.skills_gap_identified %}block{% else %}none{% endif %};">
        <textarea name="skills_gap_notes" rows="2" placeholder="What skills need development?" style="width:100%; padding:.5rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.82rem; box-sizing:border-box; font-family:inherit;">{{ last.skills_gap_notes if last else '' }}</textarea>
      </div>
    </div>
  </div>

  <!-- SECTION E: Manager Recommendation -->
  <div class="card" style="border-left:3px solid #8b5cf6; margin-bottom:1rem;">
    <h3 style="margin:0 0 .8rem 0; color:#8b5cf6; font-size:.95rem;">🎯 E. Manager Recommendation</h3>
    
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(160px,1fr)); gap:.5rem; margin-bottom:.8rem;">
      {% set recs = [
        ('retain_priority', '⭐ Retain - Priority', '#22c55e', 'Top performer, invest heavily'),
        ('retain_standard', '✓ Retain - Standard', '#3b82f6', 'Solid performer, standard care'),
        ('monitor', '👀 Monitor', '#f59e0b', 'Watch closely, identify issues'),
        ('high_risk', '⚠ High Risk', '#ef4444', 'Immediate intervention needed'),
        ('let_go', '🚪 Let Go', '#94a3b8', 'Performance management track')
      ] %}
      {% for val, label, color, desc in recs %}
      <label style="cursor:pointer; padding:.7rem; background:var(--s); border:2px solid {% if (last and last.manager_recommendation==val) or (not last and val=='retain_standard') %}{{ color }}{% else %}var(--bd){% endif %}; border-radius:8px; display:block;">
        <input type="radio" name="manager_recommendation" value="{{ val }}" {% if (last and last.manager_recommendation==val) or (not last and val=='retain_standard') %}checked{% endif %} style="margin-right:.4rem;">
        <strong style="font-size:.82rem; color:{{ color }};">{{ label }}</strong>
        <div style="font-size:.7rem; opacity:.65; margin-top:.2rem;">{{ desc }}</div>
      </label>
      {% endfor %}
    </div>
    
    <div>
      <label style="display:block; font-size:.78rem; opacity:.8; margin-bottom:.25rem;">Confidential Notes (HR-only)</label>
      <textarea name="confidential_notes" rows="3" placeholder="Manager observations, retention concerns, action items..." style="width:100%; padding:.55rem; background:var(--s); border:1px solid var(--bd); color:var(--text); border-radius:6px; font-size:.85rem; box-sizing:border-box; font-family:inherit;">{{ last.confidential_notes if last else '' }}</textarea>
    </div>
  </div>

  <div style="display:flex; justify-content:space-between; align-items:center; padding:.5rem 0;">
    <a href="{{ url_for('mgr360_hub') }}" style="padding:.55rem 1.1rem; background:var(--s); border:1px solid var(--bd); color:var(--text); text-decoration:none; border-radius:8px; font-size:.85rem;">← Back to Team</a>
    <button type="submit" style="padding:.7rem 2rem; background:#8b5cf6; color:white; border:none; border-radius:8px; font-size:.9rem; font-weight:600; cursor:pointer;">
      💾 Submit 360° Input
    </button>
  </div>
</form>

<script>
async function submitForm() {
  const fd = new FormData(document.getElementById('mgr360Form'));
  // Convert checkbox values
  fd.set('visible_disengagement', document.querySelector('[name=visible_disengagement]').checked ? '1' : '0');
  fd.set('skills_gap_identified', document.getElementById('skillsGapCheck').checked ? '1' : '0');
  
  try {
    const res = await fetch('/api/manager-360/submit', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      alert('✓ 360° Input submitted for ' + '{{ emp.full_name }}');
      location.href = '/manager-360';
    } else {
      alert(data.message || 'Error');
    }
  } catch (e) {
    alert('Network error: ' + e.message);
  }
}
</script>
{% endblock %}
'''

with open('templates/staff/mgr360_form.html', 'w') as f:
    f.write(MGR360_FORM)
print("   ✓ templates/staff/mgr360_form.html")

# ═══════════════════════════════════════════════════════════════════
# STEP 3: Add routes + API to app.py
# ═══════════════════════════════════════════════════════════════════
print("\n[3/5] Adding routes + API to app.py ...")

with open('app.py') as f:
    code = f.read()

if 'def mgr360_hub' not in code:
    NEW_ROUTES = '''

# ═══════════════════════════════════════════════════════════════════
# MANAGER 360° INPUT SYSTEM (Phase 3)
# ═══════════════════════════════════════════════════════════════════

def _require_manager_role(f):
    """Decorator: only allow managers, HR officers, HR head"""
    from functools import wraps
    @wraps(f)
    def wrapper(*args, **kwargs):
        role = session.get('role')
        if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
            flash('⛔ Manager role required', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return wrapper


@app.route('/manager-360')
@login_required
@_require_manager_role
def mgr360_hub():
    """Manager 360 Hub - list of team members to assess"""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    # Determine team scope based on role
    if role == 'dept_head':
        # Dept head sees their department
        my_dept_row = safe_query("SELECT department FROM users WHERE id=%s", (uid,), one=True, default={})
        my_dept = my_dept_row.get('department')
        team = safe_query("""
            SELECT id, full_name, email, employee_code, department, role,
                   (SELECT MAX(created_at) FROM manager_360_inputs WHERE employee_id=u.id) AS last_360,
                   (SELECT manager_recommendation FROM manager_360_inputs WHERE employee_id=u.id ORDER BY created_at DESC LIMIT 1) AS last_recommendation,
                   (SELECT risk_level FROM employee_self_assessments WHERE user_id=u.id ORDER BY created_at DESC LIMIT 1) AS self_risk,
                   DATEDIFF(NOW(), (SELECT MAX(created_at) FROM manager_360_inputs WHERE employee_id=u.id)) AS days_since_360
            FROM users u
            WHERE u.institution_id=%s AND u.department=%s AND u.role='staff_member' AND u.is_active=1
            ORDER BY u.full_name
        """, (iid, my_dept), default=[])
    else:
        # HR/Manager sees institution-wide
        team = safe_query("""
            SELECT id, full_name, email, employee_code, department, role,
                   (SELECT MAX(created_at) FROM manager_360_inputs WHERE employee_id=u.id) AS last_360,
                   (SELECT manager_recommendation FROM manager_360_inputs WHERE employee_id=u.id ORDER BY created_at DESC LIMIT 1) AS last_recommendation,
                   (SELECT risk_level FROM employee_self_assessments WHERE user_id=u.id ORDER BY created_at DESC LIMIT 1) AS self_risk,
                   DATEDIFF(NOW(), (SELECT MAX(created_at) FROM manager_360_inputs WHERE employee_id=u.id)) AS days_since_360
            FROM users u
            WHERE u.institution_id=%s AND u.role='staff_member' AND u.is_active=1
            ORDER BY u.department, u.full_name
            LIMIT 100
        """, (iid,), default=[])
    
    stats = {
        'total': len(team),
        'recent': sum(1 for m in team if m.get('days_since_360') is not None and m.get('days_since_360') <= 90),
        'stale': sum(1 for m in team if m.get('days_since_360') is not None and m.get('days_since_360') > 90),
        'never': sum(1 for m in team if m.get('last_360') is None),
    }
    
    return render_template('staff/mgr360_hub.html', team=team, stats=stats)


@app.route('/manager-360/employee/<int:employee_id>')
@login_required
@_require_manager_role
def mgr360_form(employee_id):
    """Manager 360 input form for a specific employee"""
    iid = session.get('institution_id')
    
    emp = safe_query("""
        SELECT id, full_name, email, employee_code, department, role, hire_date,
               TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years_at_company
        FROM users WHERE id=%s AND institution_id=%s
    """, (employee_id, iid), one=True, default=None)
    
    if not emp:
        flash('Employee not found', 'error')
        return redirect(url_for('mgr360_hub'))
    
    last = safe_query("""
        SELECT * FROM manager_360_inputs WHERE employee_id=%s
        ORDER BY created_at DESC LIMIT 1
    """, (employee_id,), one=True, default=None)
    
    return render_template('staff/mgr360_form.html', emp=emp, last=last)


@app.route('/api/manager-360/submit', methods=['POST'])
@login_required
@_require_manager_role
def api_mgr360_submit():
    """Save manager 360 input"""
    manager_id = session.get('user_id')
    iid = session.get('institution_id')
    
    try:
        employee_id = int(request.form.get('employee_id'))
        
        # Get latest self-assessment to link
        latest_assess = safe_query("""
            SELECT id FROM employee_self_assessments WHERE user_id=%s
            ORDER BY created_at DESC LIMIT 1
        """, (employee_id,), one=True, default=None)
        assessment_id = latest_assess['id'] if latest_assess else None
        
        # Collect all form data
        execute("""
            INSERT INTO manager_360_inputs (
                employee_id, institution_id, manager_id, assessment_id,
                quality_of_work, goal_achievement_pct, skills_proficiency,
                initiative_shown, reliability_score,
                absences_last_30d, late_arrivals_last_30d, sick_leave_frequency,
                visible_disengagement, conflict_incidents,
                months_since_last_raise_obs, last_bonus_amount,
                recognition_count_6m_obs, salary_vs_market,
                months_since_last_promotion_obs, training_hours_completed_obs,
                internal_mobility_offered, skills_gap_identified, skills_gap_notes,
                manager_recommendation, confidential_notes
            ) VALUES (
                %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s
            )
        """, (
            employee_id, iid, manager_id, assessment_id,
            int(request.form.get('quality_of_work', 3)),
            int(request.form.get('goal_achievement_pct', 70)),
            int(request.form.get('skills_proficiency', 3)),
            int(request.form.get('initiative_shown', 3)),
            int(request.form.get('reliability_score', 3)),
            int(request.form.get('absences_last_30d', 0)),
            int(request.form.get('late_arrivals_last_30d', 0)),
            request.form.get('sick_leave_frequency', 'normal'),
            request.form.get('visible_disengagement') == '1',
            int(request.form.get('conflict_incidents', 0)),
            int(request.form.get('months_since_last_raise_obs') or 0) or None,
            float(request.form.get('last_bonus_amount', 0)),
            int(request.form.get('recognition_count_6m_obs', 0)),
            request.form.get('salary_vs_market', 'unknown'),
            int(request.form.get('months_since_last_promotion_obs') or 0) or None,
            float(request.form.get('training_hours_completed_obs', 0)),
            int(request.form.get('internal_mobility_offered', 0)),
            request.form.get('skills_gap_identified') == '1',
            request.form.get('skills_gap_notes', '').strip() or None,
            request.form.get('manager_recommendation', 'retain_standard'),
            request.form.get('confidential_notes', '').strip() or None
        ))
        
        # Also update users table with observed values
        try:
            mths_raise = request.form.get('months_since_last_raise_obs')
            mths_promo = request.form.get('months_since_last_promotion_obs')
            train_hrs = request.form.get('training_hours_completed_obs')
            rec_count = request.form.get('recognition_count_6m_obs')
            market_pos = request.form.get('salary_vs_market')
            
            execute("""
                UPDATE users SET 
                    months_since_last_raise = COALESCE(%s, months_since_last_raise),
                    years_since_last_promotion = CASE WHEN %s IS NOT NULL AND %s > 0 THEN %s/12.0 ELSE years_since_last_promotion END,
                    training_hours_last_year = COALESCE(%s, training_hours_last_year),
                    recognition_count_6m = COALESCE(%s, recognition_count_6m),
                    salary_market_position = COALESCE(%s, salary_market_position)
                WHERE id=%s
            """, (
                int(mths_raise) if mths_raise else None,
                int(mths_promo) if mths_promo else None,
                int(mths_promo) if mths_promo else None,
                int(mths_promo) if mths_promo else None,
                float(train_hrs) if train_hrs else None,
                int(rec_count) if rec_count else None,
                market_pos if market_pos and market_pos != 'unknown' else None,
                employee_id
            ))
        except Exception as e:
            print(f"Warning: could not update users table fields: {e}")
        
        return jsonify({'success': True, 'message': 'Manager 360 input saved'})
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 400

'''
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + NEW_ROUTES + code[main_match.start():]
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("   ✓ Routes + API added")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_ultra_phase3_{TS}', 'app.py')
            exit(1)
else:
    print("   ⏭️  Routes already exist")

# ═══════════════════════════════════════════════════════════════════
# STEP 4: Add sidebar link
# ═══════════════════════════════════════════════════════════════════
print("\n[4/5] Adding sidebar link for Manager 360 ...")

with open('templates/base.html') as f:
    base = f.read()

if "url_for('mgr360_hub')" not in base:
    # Find workflow block and add the link
    wf_pattern = re.compile(
        r"(\{# ═══ WORKFLOW SIDEBAR LINKS.*?\{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #\})",
        re.DOTALL
    )
    m = wf_pattern.search(base)
    if m:
        new_link = '''
        {% if session.get('role') in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin') %}
          <a href="{{ url_for('mgr360_hub') }}" class="nav-a {% if request.endpoint in ('mgr360_hub', 'mgr360_form') %}active{% endif %}">
            👔 Manager 360°
          </a>
        {% endif %}
'''
        # Insert just before "END WORKFLOW SIDEBAR LINKS"
        old_block = m.group(1)
        new_block = old_block.replace(
            '{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #}',
            new_link + '{# ═══ END WORKFLOW SIDEBAR LINKS ═══ #}'
        )
        base = base.replace(old_block, new_block)
        
        with open('templates/base.html', 'w') as f:
            f.write(base)
        print("   ✓ Sidebar link added")
    else:
        print("   ⚠️ Workflow block not found in sidebar")
else:
    print("   ⏭️  Link already exists")

# ═══════════════════════════════════════════════════════════════════
# STEP 5: Verify
# ═══════════════════════════════════════════════════════════════════
print("\n[5/5] Verification ...")
with open('templates/base.html') as f:
    base = f.read()
if "url_for('mgr360_hub')" in base:
    print("   ✓ Sidebar link verified")
if os.path.exists('templates/staff/mgr360_hub.html') and os.path.exists('templates/staff/mgr360_form.html'):
    print("   ✓ Templates verified")

print("\n" + "="*70)
print("✅ PHASE 3 COMPLETE")
print("="*70)
print(f"""
📊 What was added:
   • New routes:
       /manager-360            (hub - team list)
       /manager-360/employee/<id> (form - per employee)
       /api/manager-360/submit (save endpoint)
   • Templates:
       templates/staff/mgr360_hub.html
       templates/staff/mgr360_form.html
   • Sidebar link: 👔 Manager 360° (managers/HR only)
   • Auto-syncs observed values back to users table

🎯 Who can use:
   • Department Heads (their dept)
   • HR Officers (institution-wide)
   • HR Head, Institution Manager (institution-wide)

➡️  Next: Run 04_PHASE4_RISK_DECOMPOSITION.py
""")
