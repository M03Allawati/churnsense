"""
Templates: HRBP (5) + Talent Management (5)
"""
import os
os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")

def make_template(theme_color, icon, title, mission, body):
    return f'''{{% extends "base.html" %}}
{{% from "hr_types/_macros.html" import hr_page_header, kpi_card, kpi_grid, section_card, badge, empty_state %}}
{{% block content %}}
{{{{ hr_page_header('{icon}', '{title}', '{mission}', '{theme_color}') }}}}
{body}
{{% endblock %}}
'''

# ═══════════════════════════════════════════════════
# HR BUSINESS PARTNER (5 templates)
# ═══════════════════════════════════════════════════
COLOR_HRBP = '#3b82f6'

hrbp_departments = make_template(COLOR_HRBP, '🏛️', 'My Departments',
    'Strategic partnership with assigned departments.',
    '''
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(280px,1fr)); gap:1rem;">
  {% if departments %}
  {% for d in departments %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-left:4px solid #3b82f6; border-radius:12px; padding:1.2rem;">
    <div style="display:flex; justify-content:space-between; align-items:start;">
      <div>
        <h3 style="margin:0; color:#3b82f6;">{{ d.name }}</h3>
        <div style="font-size:.7rem; opacity:.6; margin-top:.2rem;">{{ d.code or '' }} • {{ d.category|upper if d.category else 'GENERAL' }}</div>
      </div>
      <div style="text-align:right;">
        <div style="font-size:1.5rem; font-weight:700; color:#3b82f6;">{{ d.emp_count or 0 }}</div>
        <div style="font-size:.7rem; opacity:.6;">employees</div>
      </div>
    </div>
    <div style="margin-top:.8rem; padding-top:.8rem; border-top:1px solid var(--bd); display:flex; justify-content:space-between;">
      <div>
        <div style="font-size:.7rem; opacity:.6;">AT RISK</div>
        <div style="font-weight:700; color:{{ '#ef4444' if (d.at_risk or 0) > 0 else '#22c55e' }};">{{ d.at_risk or 0 }}</div>
      </div>
      <div>
        <div style="font-size:.7rem; opacity:.6;">HEALTH</div>
        <div style="font-weight:700; color:{{ '#22c55e' if (d.at_risk or 0) == 0 else '#fb923c' if (d.at_risk or 0) <= 2 else '#ef4444' }};">
          {% if d.emp_count and d.emp_count > 0 %}{{ ((1 - (d.at_risk or 0)/d.emp_count)*100)|round(0)|int }}%{% else %}—{% endif %}
        </div>
      </div>
    </div>
  </div>
  {% endfor %}
  {% else %}<div style="grid-column:1/-1;">{{ empty_state('🏛️', 'No departments yet', 'Departments will appear once configured.') }}</div>{% endif %}
</div>
''')

hrbp_at_risk = make_template(COLOR_HRBP, '⚠️', 'At-Risk Employees',
    'Employees with elevated churn probability needing intervention.',
    '''
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(170px,1fr)); gap:1rem; margin-bottom:1.2rem;">
  {{ kpi_card('At-Risk Total', stats.total, 'Above 60% probability', '#3b82f6', '⚠️') }}
  {{ kpi_card('Critical', stats.critical, 'Immediate action', '#ef4444', '🚨') }}
  {{ kpi_card('High Risk', stats.high, 'Priority cases', '#fb923c', '⚡') }}
</div>

<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#3b82f6;">🎯 At-Risk Employees (Top 50)</h3>
  {% if at_risk %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem; min-width:700px;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Employee</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Department</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8;">Probability</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8;">Risk Level</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Predicted</th>
    </tr></thead>
    <tbody>
    {% for r in at_risk %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .7rem;"><strong>{{ r.employee_name or '—' }}</strong></td>
      <td style="padding:.55rem .7rem;">{{ r.department or '—' }}</td>
      <td style="padding:.55rem .7rem; text-align:center;"><strong style="color:#3b82f6;">{{ "%.1f"|format((r.probability or 0)*100) }}%</strong></td>
      <td style="padding:.55rem .7rem; text-align:center;">{{ badge(r.risk_level|upper if r.risk_level else 'N/A', r.risk_level or 'medium') }}</td>
      <td style="padding:.55rem .7rem;">{{ r.created_at.strftime('%Y-%m-%d') if r.created_at else '—' }}</td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('⚠️', 'No at-risk employees', 'All employees are stable. Run predictions to update.') }}{% endif %}
</div>
''')

hrbp_interventions = make_template(COLOR_HRBP, '🎯', 'Active Interventions',
    'Track active retention programs and their effectiveness.',
    '''
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#3b82f6;">📋 Intervention History</h3>
  {% if interventions %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem; min-width:700px;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Employee</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Type</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8;">Impact</th>
      <th style="text-align:right; padding:.7rem; color:#94a3b8;">Cost</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Applied</th>
    </tr></thead>
    <tbody>
    {% for i in interventions %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .7rem;"><strong>{{ i.employee_name or 'Employee #' ~ i.employee_profile_id }}</strong></td>
      <td style="padding:.55rem .7rem;">{{ i.intervention_type.replace('_',' ').title() if i.intervention_type else '—' }}</td>
      <td style="padding:.55rem .7rem; text-align:center;">
        <span style="color:{{ '#22c55e' if (i.impact_delta or 0) > 0 else '#ef4444' if (i.impact_delta or 0) < 0 else '#94a3b8' }}; font-weight:700;">
          {% if i.impact_delta is not none %}{{ '+' if i.impact_delta > 0 else '' }}{{ i.impact_delta }}{% else %}—{% endif %}
        </span>
      </td>
      <td style="padding:.55rem .7rem; text-align:right;">{{ "%.0f"|format(i.cost_estimate or 0) }} OMR</td>
      <td style="padding:.55rem .7rem;">{{ i.applied_at.strftime('%Y-%m-%d') if i.applied_at else '—' }}</td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('🎯', 'No interventions yet', 'Start retention programs from At-Risk Employees page.') }}{% endif %}
</div>
''')

hrbp_insights = make_template(COLOR_HRBP, '💬', 'Department Insights',
    'Deep dive into department health and risk patterns.',
    '''
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#3b82f6;">🔍 Departments by Average Risk</h3>
  {% if dept_insights %}
  {% set max_risk = (dept_insights|map(attribute='avg_risk')|map('float')|max) or 1 %}
  {% for d in dept_insights %}
  <div style="margin-bottom:.8rem;">
    <div style="display:flex; justify-content:space-between; margin-bottom:.3rem;">
      <strong>{{ d.dept }}</strong>
      <span style="font-size:.85rem; opacity:.7;">{{ d.total_predictions }} predictions • {{ d.at_risk_count }} at-risk</span>
    </div>
    <div style="background:#33415560; border-radius:99px; height:20px; overflow:hidden; position:relative;">
      <div style="background:linear-gradient(90deg, #3b82f6, {{ '#ef4444' if (d.avg_risk or 0) > 0.5 else '#fb923c' if (d.avg_risk or 0) > 0.3 else '#22c55e' }}); height:100%; width:{{ ((d.avg_risk or 0)/max_risk*100)|round }}%; display:flex; align-items:center; padding-left:.7rem;">
        <strong style="font-size:.75rem; color:white;">{{ "%.1f"|format((d.avg_risk or 0)*100) }}% avg risk</strong>
      </div>
    </div>
  </div>
  {% endfor %}
  {% else %}{{ empty_state('💬', 'No insights yet', 'Run predictions to see department patterns.') }}{% endif %}
</div>
''')

hrbp_reports = make_template(COLOR_HRBP, '📈', 'Strategic Reports',
    'Generate reports for leadership and stakeholders.',
    '''
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(260px,1fr)); gap:1rem;">
  <a href="{{ url_for('an_report_executive') }}" style="text-decoration:none; color:inherit;">
    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.3rem; cursor:pointer; border-left:4px solid #3b82f6;">
      <div style="font-size:2rem;">📈</div>
      <h4 style="margin:.4rem 0; color:#3b82f6;">Executive Dashboard</h4>
      <p style="font-size:.8rem; opacity:.7; margin:0;">All KPIs & strategic metrics</p>
    </div>
  </a>
  <a href="{{ url_for('an_report_quarterly_churn') }}" style="text-decoration:none; color:inherit;">
    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.3rem; cursor:pointer; border-left:4px solid #3b82f6;">
      <div style="font-size:2rem;">📊</div>
      <h4 style="margin:.4rem 0; color:#3b82f6;">Quarterly Churn</h4>
      <p style="font-size:.8rem; opacity:.7; margin:0;">Risk distribution & trends</p>
    </div>
  </a>
  <a href="{{ url_for('an_report_engagement') }}" style="text-decoration:none; color:inherit;">
    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.3rem; cursor:pointer; border-left:4px solid #3b82f6;">
      <div style="font-size:2rem;">💬</div>
      <h4 style="margin:.4rem 0; color:#3b82f6;">Engagement Report</h4>
      <p style="font-size:.8rem; opacity:.7; margin:0;">Employee sentiment analysis</p>
    </div>
  </a>
  <a href="{{ url_for('an_report_department') }}" style="text-decoration:none; color:inherit;">
    <div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.3rem; cursor:pointer; border-left:4px solid #3b82f6;">
      <div style="font-size:2rem;">🏛️</div>
      <h4 style="margin:.4rem 0; color:#3b82f6;">Department Snapshot</h4>
      <p style="font-size:.8rem; opacity:.7; margin:0;">All departments overview</p>
    </div>
  </a>
</div>
''')


# ═══════════════════════════════════════════════════
# TALENT MANAGEMENT (5 templates)
# ═══════════════════════════════════════════════════
COLOR_TM = '#f59e0b'

tm_pool = make_template(COLOR_TM, '🌟', 'Talent Pool',
    'High-performing employees worth investing in for growth and retention.',
    '''
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px,1fr)); gap:1rem;">
  {% if talent %}
  {% for t in talent %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-left:4px solid #f59e0b; border-radius:12px; padding:1.2rem;">
    <div style="display:flex; align-items:center; gap:.7rem;">
      <div style="width:48px; height:48px; border-radius:50%; background:#f59e0b30; color:#f59e0b; display:flex; align-items:center; justify-content:center; font-weight:700; font-size:1.1rem;">{{ t.full_name[0]|upper if t.full_name else '?' }}</div>
      <div style="flex:1; min-width:0;">
        <div style="font-weight:600;">{{ t.full_name }}</div>
        <div style="font-size:.7rem; opacity:.6;">{{ t.department or '—' }}</div>
      </div>
    </div>
    <div style="margin-top:.8rem; display:grid; grid-template-columns:1fr 1fr; gap:.7rem;">
      <div>
        <div style="font-size:.65rem; opacity:.6;">SCORE</div>
        <div style="font-weight:700; color:#f59e0b;">{{ "%.2f"|format(t.assessment_score or 0) }}/5</div>
      </div>
      <div>
        <div style="font-size:.65rem; opacity:.6;">TENURE</div>
        <div style="font-weight:700;">{{ t.years or '—' }} yrs</div>
      </div>
    </div>
  </div>
  {% endfor %}
  {% else %}<div style="grid-column:1/-1;">{{ empty_state('🌟', 'No talent data yet', 'Encourage staff to complete self-assessments to identify top talent.') }}</div>{% endif %}
</div>
''')

tm_approvals = make_template(COLOR_TM, '✅', 'Approve Interventions',
    'Review and approve proposed retention interventions for at-risk employees.',
    '''
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
    <h3 style="margin:0; color:#f59e0b;">⏳ Recent Interventions for Review</h3>
    <span style="background:#f59e0b20; color:#f59e0b; padding:.3rem .8rem; border-radius:99px; font-size:.75rem; font-weight:600;">{{ pending|length }} items</span>
  </div>
  {% if pending %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem; min-width:700px;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Employee</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Type</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Description</th>
      <th style="text-align:right; padding:.7rem; color:#94a3b8;">Cost</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8;">Actions</th>
    </tr></thead>
    <tbody>
    {% for p in pending %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .7rem;"><strong>{{ p.employee_name or 'Employee #' ~ p.employee_profile_id }}</strong></td>
      <td style="padding:.55rem .7rem;">{{ p.intervention_type.replace('_',' ').title() if p.intervention_type else '—' }}</td>
      <td style="padding:.55rem .7rem; max-width:300px;">{{ (p.description[:60] + '...') if p.description and p.description|length > 60 else (p.description or '—') }}</td>
      <td style="padding:.55rem .7rem; text-align:right;">{{ "%.0f"|format(p.cost_estimate or 0) }} OMR</td>
      <td style="padding:.55rem .7rem; text-align:center;">
        <button style="background:#22c55e; color:white; border:none; padding:.3rem .7rem; border-radius:6px; cursor:pointer; font-size:.75rem; margin-right:.3rem;" onclick="alert('✅ Approved (demo)')">✓ Approve</button>
        <button style="background:#ef4444; color:white; border:none; padding:.3rem .7rem; border-radius:6px; cursor:pointer; font-size:.75rem;" onclick="alert('✗ Rejected (demo)')">✗ Reject</button>
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('✅', 'No pending approvals', 'All caught up! 🎉') }}{% endif %}
</div>
''')

tm_recognition = make_template(COLOR_TM, '🎖️', 'Recognition Programs',
    'Celebrate and reward your top performers.',
    '''
<div style="background:linear-gradient(135deg, #f59e0b15, transparent); border:1px solid #f59e0b40; border-radius:14px; padding:1.5rem; margin-bottom:1rem;">
  <h3 style="margin:0 0 .3rem 0; color:#f59e0b;">🏆 Top Performers</h3>
  <p style="margin:0; font-size:.85rem; opacity:.8;">Employees with assessment scores of 4.0 and above</p>
</div>

<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(260px,1fr)); gap:1rem;">
  {% if top_performers %}
  {% for t in top_performers %}
  <div style="background:var(--s2); border:1px solid var(--bd); border-left:4px solid #f59e0b; border-radius:12px; padding:1.2rem; position:relative;">
    {% if loop.index <= 3 %}<div style="position:absolute; top:.5rem; right:.5rem; font-size:1.5rem;">{{ ['🥇','🥈','🥉'][loop.index0] }}</div>{% endif %}
    <div style="display:flex; align-items:center; gap:.7rem;">
      <div style="width:48px; height:48px; border-radius:50%; background:#f59e0b30; color:#f59e0b; display:flex; align-items:center; justify-content:center; font-weight:700;">{{ t.full_name[0]|upper if t.full_name else '?' }}</div>
      <div style="flex:1;">
        <div style="font-weight:600;">{{ t.full_name }}</div>
        <div style="font-size:.7rem; opacity:.6;">{{ t.department or '—' }}</div>
      </div>
    </div>
    <div style="margin-top:.8rem; padding-top:.8rem; border-top:1px solid var(--bd); display:flex; justify-content:space-between;">
      <div><div style="font-size:.65rem; opacity:.6;">SCORE</div><div style="font-weight:700; color:#f59e0b;">{{ "%.2f"|format(t.assessment_score or 0) }}/5</div></div>
      <div><div style="font-size:.65rem; opacity:.6;">TENURE</div><div style="font-weight:700;">{{ t.years or '—' }} yrs</div></div>
    </div>
  </div>
  {% endfor %}
  {% else %}<div style="grid-column:1/-1;">{{ empty_state('🎖️', 'No top performers yet', 'High-scoring employees will appear here.') }}</div>{% endif %}
</div>
''')

tm_career_paths = make_template(COLOR_TM, '🚀', 'Career Paths',
    'Define growth tracks and development paths for employees.',
    '''
<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(280px,1fr)); gap:1rem;">
  <div style="background:var(--s2); border:1px solid var(--bd); border-left:4px solid #f59e0b; border-radius:12px; padding:1.3rem;">
    <div style="font-size:2rem;">📚</div>
    <h4 style="margin:.4rem 0; color:#f59e0b;">Individual Contributor Track</h4>
    <p style="font-size:.85rem; opacity:.7; margin:0;">Junior → Mid → Senior → Lead → Principal</p>
    <ul style="font-size:.8rem; opacity:.8; margin-top:.7rem; padding-left:1.2rem;">
      <li>Skill mastery focus</li><li>Technical depth growth</li><li>Mentorship of juniors</li>
    </ul>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-left:4px solid #f59e0b; border-radius:12px; padding:1.3rem;">
    <div style="font-size:2rem;">👔</div>
    <h4 style="margin:.4rem 0; color:#f59e0b;">Management Track</h4>
    <p style="font-size:.85rem; opacity:.7; margin:0;">Lead → Manager → Senior Manager → Director → VP</p>
    <ul style="font-size:.8rem; opacity:.8; margin-top:.7rem; padding-left:1.2rem;">
      <li>People leadership focus</li><li>Strategic decision-making</li><li>Team performance</li>
    </ul>
  </div>
  <div style="background:var(--s2); border:1px solid var(--bd); border-left:4px solid #f59e0b; border-radius:12px; padding:1.3rem;">
    <div style="font-size:2rem;">🎓</div>
    <h4 style="margin:.4rem 0; color:#f59e0b;">Specialist Track</h4>
    <p style="font-size:.85rem; opacity:.7; margin:0;">Specialist → Senior Specialist → Expert → Principal Expert</p>
    <ul style="font-size:.8rem; opacity:.8; margin-top:.7rem; padding-left:1.2rem;">
      <li>Deep domain expertise</li><li>Cross-org impact</li><li>Industry thought leadership</li>
    </ul>
  </div>
</div>
''')

tm_succession = make_template(COLOR_TM, '👑', 'Succession Planning',
    'Identify and prepare successors for key leadership positions.',
    '''
<div style="background:var(--s2); border:1px solid var(--bd); border-radius:12px; padding:1.2rem;">
  <h3 style="margin:0 0 .8rem 0; color:#f59e0b;">🎯 Key Roles in Organization</h3>
  {% if key_roles %}
  <div style="overflow-x:auto;">
  <table style="width:100%; border-collapse:collapse; font-size:.85rem; min-width:600px;">
    <thead><tr style="border-bottom:2px solid var(--bd);">
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Department</th>
      <th style="text-align:left; padding:.7rem; color:#94a3b8;">Role</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8;">Current Holders</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8;">Avg Score</th>
      <th style="text-align:center; padding:.7rem; color:#94a3b8;">Status</th>
    </tr></thead>
    <tbody>
    {% for r in key_roles %}
    <tr style="border-bottom:1px solid var(--bd);">
      <td style="padding:.55rem .7rem;"><strong>{{ r.department or 'Cross-Org' }}</strong></td>
      <td style="padding:.55rem .7rem;">{{ r.role.replace('_',' ').title() }}</td>
      <td style="padding:.55rem .7rem; text-align:center;">{{ r.count }}</td>
      <td style="padding:.55rem .7rem; text-align:center; color:#f59e0b; font-weight:600;">{{ "%.2f"|format(r.avg_score or 0) }}/5</td>
      <td style="padding:.55rem .7rem; text-align:center;">{{ badge('IDENTIFIED', 'info') }}</td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
  {% else %}{{ empty_state('👑', 'No key roles identified', '') }}{% endif %}
</div>
''')


# Save all
templates = {
    'hrbp_departments.html': hrbp_departments,
    'hrbp_at_risk.html': hrbp_at_risk,
    'hrbp_interventions.html': hrbp_interventions,
    'hrbp_insights.html': hrbp_insights,
    'hrbp_reports.html': hrbp_reports,
    'tm_pool.html': tm_pool,
    'tm_approvals.html': tm_approvals,
    'tm_recognition.html': tm_recognition,
    'tm_career_paths.html': tm_career_paths,
    'tm_succession.html': tm_succession,
}

for name, content in templates.items():
    with open(f'templates/hr_types/{name}', 'w') as f: f.write(content)
    print(f"   ✅ {name}")

print(f"\n✅ HRBP (5) + Talent Management (5) created — 10 templates total")
print("\n👉 Now run 04 to create CB/ER/LD/Generalist templates")
