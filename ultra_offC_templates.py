#!/usr/bin/env python3
"""
ChurnSense V4.5 — officer review COMPLETE (C) — PART B: templates
Creates:
  • templates/hr_officer_submitted.html  (post-submit summary + context + trail)
  • templates/hr_officer_review_edit.html (edit form)
And patches:
  • templates/hr_officer_history.html  → adds an Actions column with
    View / Edit / PDF / Delete buttons (Edit+Delete only when not locked).
Run AFTER ultra_offC_routes.py.
"""
import shutil, datetime, os

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60); print(f"  officer review COMPLETE (C) templates - {TS}"); print("━"*60)

# ───────── 1) submitted page ─────────
SUBMITTED = '''{% extends "base.html" %}
{% block title %}Review Submitted — ChurnSense{% endblock %}
{% block content %}
<style>
  .sb-wrap{max-width:1040px;margin:0 auto;padding:8px 4px 48px;color:#e2e8f0}
  .sb-ok{background:linear-gradient(135deg,#064e3b55,#0f172a);border:1px solid #10b98155;border-radius:16px;padding:22px 26px;margin-bottom:16px;display:flex;align-items:center;gap:16px}
  .sb-ok .ic{font-size:2rem}
  .sb-ok h1{margin:0;font-size:1.25rem;color:#6ee7b7}
  .sb-ok p{margin:3px 0 0;color:#94a3b8;font-size:.88rem}
  .sb-card{background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:18px 20px;margin-bottom:14px}
  .sb-card h3{margin:0 0 13px;font-size:1rem;color:#e2e8f0;display:flex;align-items:center;gap:8px}
  .sb-row{display:flex;justify-content:space-between;padding:7px 0;border-bottom:1px solid #1e293b;font-size:.88rem}
  .sb-row:last-child{border-bottom:none}
  .sb-row .nm{color:#94a3b8}.sb-row .val{color:#e2e8f0;font-weight:600}
  .sb-note{background:#1e293b55;border:1px solid #334155;border-radius:9px;padding:11px 14px;margin-top:8px;font-size:.86rem;color:#cbd5e1;line-height:1.6;white-space:pre-wrap}
  .sb-flags{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
  .sb-flag{font-size:.78rem;padding:4px 11px;border-radius:20px;background:#78350f33;border:1px solid #f59e0b44;color:#fbbf24}
  .sb-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;align-items:start}
  @media(max-width:820px){.sb-grid{grid-template-columns:1fr}}
  .sb-dim{display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-bottom:1px solid #1e293b}
  .sb-dim:last-child{border-bottom:none}
  .sb-pill{font-size:.74rem;padding:2px 9px;border-radius:20px;font-weight:600}
  .sb-pill.s{background:#1e3a8a33;color:#93c5fd}.sb-pill.m{background:#78350f33;color:#fbbf24}
  /* trail */
  .trail{display:flex;flex-direction:column;gap:0}
  .trail-item{display:flex;align-items:center;gap:13px;padding:11px 0;border-bottom:1px solid #1e293b}
  .trail-item:last-child{border-bottom:none}
  .trail-dot{width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:.95rem;flex-shrink:0}
  .trail-dot.done{background:#064e3b;color:#6ee7b7;border:1px solid #10b981}
  .trail-dot.pend{background:#1e293b;color:#64748b;border:1px solid #334155}
  .trail-txt .t{color:#e2e8f0;font-weight:600;font-size:.9rem}
  .trail-txt .s{color:#94a3b8;font-size:.78rem}
  .sb-next{background:#1e3a8a22;border:1px solid #3b82f655;border-radius:11px;padding:13px 16px;margin-top:12px;color:#bfdbfe;font-size:.88rem;line-height:1.6}
  .sb-actions{display:flex;gap:10px;margin-top:18px;flex-wrap:wrap}
  .sb-btn{padding:9px 18px;border-radius:9px;font-size:.88rem;font-weight:600;text-decoration:none;border:1px solid #334155;color:#e2e8f0;background:#1e293b}
  .sb-btn.primary{background:#4f46e5;border-color:#4f46e5;color:#fff}
  .sb-empty{color:#64748b;font-size:.85rem;text-align:center;padding:10px}
</style>
<div class="sb-wrap">
  <div class="sb-ok">
    <div class="ic">✅</div>
    <div>
      <h1>Review Submitted Successfully</h1>
      <p>Your {{ (review.officer_type or assignment.officer_type)|replace('_',' ')|title }} review for {{ ctx.assessment.staff_name }} has been recorded.</p>
    </div>
  </div>

  {# Your review summary #}
  {% if review %}
  <div class="sb-card">
    <h3>📝 Your Review</h3>
    <div class="sb-row"><span class="nm">Urgency</span><span class="val">{{ review.urgency }}/5</span></div>
    <div class="sb-row"><span class="nm">Confidence</span><span class="val">{{ review.confidence }}%</span></div>
    {% if review.recommendation %}<div style="margin-top:6px"><div class="nm" style="font-size:.8rem;color:#94a3b8">Final recommendation</div><div class="sb-note">{{ review.recommendation }}</div></div>{% endif %}
    {% if review.notes %}<div style="margin-top:8px"><div class="nm" style="font-size:.8rem;color:#94a3b8">Detailed notes</div><div class="sb-note">{{ review.notes }}</div></div>{% endif %}
    {% if review.specific %}
    <div class="sb-flags">
      {% if review.specific.intervention_type %}<span class="sb-flag">🎯 {{ review.specific.intervention_type }}</span>{% endif %}
      {% if review.specific.manager_change_needed %}<span class="sb-flag">⚠️ Manager change considered</span>{% endif %}
      {% if review.specific.mediation_needed %}<span class="sb-flag">🤝 Mediation needed</span>{% endif %}
    </div>
    {% endif %}
  </div>
  {% endif %}

  {# Workflow trail #}
  <div class="sb-card">
    <h3>🔀 Where this case goes next</h3>
    <div class="trail">
      {% for o in trail %}
      <div class="trail-item">
        <div class="trail-dot {{ 'done' if o.status in ['completed','skipped'] else 'pend' }}">{{ '✓' if o.status in ['completed','skipped'] else '…' }}</div>
        <div class="trail-txt">
          <div class="t">{{ o.officer_type|replace('_',' ')|title }}{% if o.is_mandatory %} <span style="opacity:.6;font-size:.8em">(mandatory)</span>{% endif %}</div>
          <div class="s">{{ o.officer_name or 'Unassigned' }} · {{ o.status|replace('_',' ')|title }}</div>
        </div>
      </div>
      {% endfor %}
      <div class="trail-item">
        <div class="trail-dot {{ 'done' if ws in ['hr_head_pending','decision_sent','implemented','closed'] else 'pend' }}">🏛️</div>
        <div class="trail-txt">
          <div class="t">HR Head — Final Decision</div>
          <div class="s">{{ 'Ready for decision' if ws in ['hr_head_pending','decision_sent','implemented','closed'] else 'Pending all officer reviews' }}</div>
        </div>
      </div>
    </div>
    <div class="sb-next">📍 {{ next_step }}</div>
  </div>

  {# Full context #}
  <div class="sb-grid">
    <div class="sb-card">
      <h3>📋 Self-Assessment vs HoD</h3>
      {% for d in dims %}
      <div class="sb-dim">
        <span class="nm" style="color:#cbd5e1;font-size:.85rem">{{ d.icon }} {{ d.label }}</span>
        <span style="display:flex;gap:7px">
          <span class="sb-pill s">S: {{ d.staff if d.staff is not none else '—' }}</span>
          <span class="sb-pill m">H: {{ d.mgr if d.mgr is not none else '—' }}</span>
        </span>
      </div>
      {% endfor %}
    </div>
    <div class="sb-card">
      <h3>👔 HR Observations</h3>
      {% if mgr360 %}
        {% if mgr360.quality_of_work is not none %}<div class="sb-row"><span class="nm">Quality of work</span><span class="val">{{ mgr360.quality_of_work }}/5</span></div>{% endif %}
        {% if mgr360.goal_achievement_pct is not none %}<div class="sb-row"><span class="nm">Goal achievement</span><span class="val">{{ mgr360.goal_achievement_pct }}%</span></div>{% endif %}
        {% if mgr360.reliability_score is not none %}<div class="sb-row"><span class="nm">Reliability</span><span class="val">{{ mgr360.reliability_score }}/5</span></div>{% endif %}
        {% if mgr360.absences_last_30d is not none %}<div class="sb-row"><span class="nm">Absences (30d)</span><span class="val">{{ mgr360.absences_last_30d }}</span></div>{% endif %}
        {% if mgr360.salary_vs_market %}<div class="sb-row"><span class="nm">Salary vs market</span><span class="val">{{ mgr360.salary_vs_market|replace('_',' ')|title }}</span></div>{% endif %}
        {% if mgr360.manager_recommendation %}<div class="sb-row"><span class="nm">HoD rec</span><span class="val">{{ mgr360.manager_recommendation|replace('_',' ')|title }}</span></div>{% endif %}
      {% else %}<div class="sb-empty">No observations.</div>{% endif %}
    </div>
  </div>

  <div class="sb-actions">
    <a href="{{ url_for('hr_officer_dashboard') }}" class="sb-btn primary">← Back to Dashboard</a>
    <a href="{{ url_for('hr_officer_history') }}" class="sb-btn">📜 My Review History</a>
    {% if review and ws == 'officer_review_pending' %}
    <a href="{{ url_for('hr_officer_review_edit', review_id=review.id) }}" class="sb-btn">✏️ Edit Review</a>
    {% endif %}
    {% if review %}<a href="{{ url_for('hr_officer_review_pdf', review_id=review.id) }}" class="sb-btn">📄 Download PDF</a>{% endif %}
  </div>
</div>
{% endblock %}
'''
with open("templates/hr_officer_submitted.html", "w", encoding="utf-8") as f:
    f.write(SUBMITTED)
print("  ✅ created templates/hr_officer_submitted.html")

# ───────── 2) edit page ─────────
EDIT = '''{% extends "base.html" %}
{% block title %}Edit Review — ChurnSense{% endblock %}
{% block content %}
<style>
  .ed-wrap{max-width:720px;margin:0 auto;padding:10px 4px 48px;color:#e2e8f0}
  .ed-wrap h1{font-size:1.2rem;margin:0 0 4px}
  .ed-sub{color:#94a3b8;font-size:.85rem;margin-bottom:18px}
  .ed-card{background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:20px}
  .ed-card label{display:block;font-size:.82rem;color:#94a3b8;margin:14px 0 6px;font-weight:600}
  .ed-card textarea,.ed-card input{width:100%;background:#1e293b;border:1px solid #334155;border-radius:9px;padding:10px 12px;color:#e2e8f0;font-size:.9rem;font-family:inherit;box-sizing:border-box}
  .ed-card textarea{min-height:90px;resize:vertical}
  .ed-actions{display:flex;gap:10px;margin-top:18px}
  .ed-btn{padding:9px 18px;border-radius:9px;font-size:.88rem;font-weight:600;text-decoration:none;border:1px solid #334155;color:#e2e8f0;background:#1e293b;cursor:pointer}
  .ed-btn.primary{background:#4f46e5;border-color:#4f46e5;color:#fff}
</style>
<div class="ed-wrap">
  <h1>✏️ Edit Review</h1>
  <div class="ed-sub">{{ r.officer_type|replace('_',' ')|title }} review for {{ r.staff_name }}</div>
  <form method="POST">
    <div class="ed-card">
      <label>Detailed Notes</label>
      <textarea name="notes">{{ r.notes or '' }}</textarea>
      <label>Final Recommendation</label>
      <textarea name="recommendation">{{ r.recommendation or '' }}</textarea>
      <label>Urgency (1=low, 5=critical)</label>
      <input type="number" name="urgency" min="1" max="5" value="{{ r.urgency }}">
      <label>Confidence (1-100%)</label>
      <input type="number" name="confidence" min="1" max="100" value="{{ r.confidence }}">
      <div class="ed-actions">
        <button type="submit" class="ed-btn primary">✓ Save Changes</button>
        <a href="{{ url_for('hr_officer_submitted', assignment_id=r.assignment_id) }}" class="ed-btn">Cancel</a>
      </div>
    </div>
  </form>
</div>
{% endblock %}
'''
with open("templates/hr_officer_review_edit.html", "w", encoding="utf-8") as f:
    f.write(EDIT)
print("  ✅ created templates/hr_officer_review_edit.html")

# ───────── 3) patch history: add Actions column ─────────
HIST = "templates/hr_officer_history.html"
shutil.copy2(HIST, f"{HIST}.bak_offC_{TS}")
with open(HIST, "r", encoding="utf-8") as f:
    h = f.read()

if "review-pdf" in h:
    print("  ⏭️  history already has actions — skipping")
else:
    # add a header cell
    h = h.replace("            <th>Completed</th>",
                  "            <th>Completed</th>\n            <th style=\"text-align:right;\">Actions</th>")
    # add the action cell before </tr> of the row (after the Completed td)
    OLD_TD = "            <td><span class=\"mute\">{{ r.created_at.strftime('%d %b %Y %H:%M') if r.created_at else '' }}</span></td>\n          </tr>"
    NEW_TD = '''            <td><span class="mute">{{ r.created_at.strftime('%d %b %Y %H:%M') if r.created_at else '' }}</span></td>
            <td style="text-align:right; white-space:nowrap;">
              {% set locked = r.workflow_status not in ['officer_review_pending'] %}
              <a href="{{ url_for('hr_officer_review_view', review_id=r.id) }}" title="View" style="text-decoration:none;font-size:15px;margin-left:8px;">👁️</a>
              {% if not locked %}<a href="{{ url_for('hr_officer_review_edit', review_id=r.id) }}" title="Edit" style="text-decoration:none;font-size:15px;margin-left:8px;">✏️</a>{% endif %}
              <a href="{{ url_for('hr_officer_review_pdf', review_id=r.id) }}" title="Download PDF" style="text-decoration:none;font-size:15px;margin-left:8px;">📄</a>
              {% if not locked %}<a href="#" onclick="if(confirm('Delete this review? Your assignment will re-open so you can redo it.')){document.getElementById('del-{{ r.id }}').submit();}return false;" title="Delete" style="text-decoration:none;font-size:15px;margin-left:8px;">🗑️</a>
              <form id="del-{{ r.id }}" method="POST" action="{{ url_for('hr_officer_review_delete', review_id=r.id) }}" style="display:none;"></form>{% endif %}
            </td>
          </tr>'''
    if OLD_TD in h:
        h = h.replace(OLD_TD, NEW_TD)
        print("  ✅ history: added Actions column (View/Edit/PDF/Delete)")
    else:
        print("  ⚠️  history row not matched — check template manually")

    # the history query needs esa.workflow_status — patch the SELECT in app.py? It's in the route.
    with open(HIST, "w", encoding="utf-8") as f:
        f.write(h)

_for = h.count('{% for'); _endfor = h.count('{% endfor')
_if = h.count('{% if'); _endif = h.count('{% endif')
print(f"  {'✅' if _for==_endfor else '⚠️ '} history for/endfor ({_for}/{_endfor})")
print(f"  {'✅' if _if==_endif else '⚠️ '} history if/endif ({_if}/{_endif})")

print("""
  ✅ templates done.
  ⚠️  ONE MORE STEP: the history route SELECT must include
      esa.workflow_status (for the lock logic). Run ultra_offC_histq.py next.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
