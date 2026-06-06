#!/usr/bin/env python3
"""
ChurnSense V4.5 — give HR officer the FULL case context
The officer review page only showed churn %, risk, employee ID/dept — not
enough to make a specialized decision. This adds, ABOVE the review form:
  • Staff Self-Assessment vs HoD  (7 dims, side by side)
  • HR Observations (HoD 360: quality, goal%, reliability, attendance…)
  • ML Features Used (salary, job_sat, WLB, overtime, promotion gap…)
  • HoD recommendation

Two parts:
 (A) route hr_officer_review: build ` extra` context (mgr360, dims, features)
     and pass it to the template.
 (B) template hr_officer_review.html: inject a "Full Case Context" block
     right before the "Your Specialized Review" section.
SAFE: .bak both; ast.parse; idempotent guards.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60); print(f"  officer full context - {TS}"); print("━"*60)

# ───────────────────────── PART A: app.py route ─────────────────────────
APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_offctx_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

if 'octx_dims' in c:
    print("  ⏭️  route already enriched (octx_dims present) — skipping A")
else:
    # Insert enrichment right before the render_template('hr_officer_review.html'
    ANCHOR = """    return render_template('hr_officer_review.html',
                           assignment=assignment,
                           ctx=ctx)"""
    INSERT = """    # ── enrich context so the officer sees the full story ──
    import json as _json
    _aid = assignment['assessment_id']
    _a = ctx.get('assessment') or {}
    _mgr = query("SELECT * FROM manager_360_inputs WHERE assessment_id=%s ORDER BY id DESC LIMIT 1",
                 (_aid,), one=True) or {}
    try:
        _ml = _json.loads(_a.get('prediction_inputs_json') or '{}')
    except Exception:
        _ml = {}
    _feat = _ml.get('features', {}) if isinstance(_ml, dict) else {}
    _DIMS = [
        ('purpose','🎯','Purpose & Meaning'), ('clarity','🧭','Clarity & Direction'),
        ('growth','📈','Growth & Development'), ('empowerment','⚡','Empowerment'),
        ('connection','🤝','Connection & Belonging'), ('wellbeing','💚','Wellbeing'),
        ('recognition','🏆','Recognition'),
    ]
    octx_dims = []
    for _k,_ic,_lbl in _DIMS:
        _s = _a.get(_k + '_score')
        _m = _mgr.get('mgr_' + _k)
        octx_dims.append({'key':_k,'icon':_ic,'label':_lbl,'staff':_s,'mgr':_m})
    return render_template('hr_officer_review.html',
                           assignment=assignment,
                           ctx=ctx,
                           octx_dims=octx_dims,
                           octx_mgr=_mgr,
                           octx_features=_feat)"""
    if ANCHOR in c:
        c = c.replace(ANCHOR, INSERT)
        print("  ✅ route: added octx_dims / octx_mgr / octx_features")
    else:
        print("  ⚠️  render anchor not matched — route unchanged")

    try:
        ast.parse(c)
        with open(APP, 'w', encoding='utf-8') as f:
            f.write(c)
        print("  ✅ app.py syntax OK")
    except SyntaxError as e:
        print(f"  ❌ {e}")
        shutil.copy2(f"{APP}.bak_offctx_{TS}", APP)
        raise SystemExit("Aborted — restored")

# ───────────────────────── PART B: template ─────────────────────────
TPL = "templates/hr_officer_review.html"
shutil.copy2(TPL, f"{TPL}.bak_offctx_{TS}")
with open(TPL, 'r', encoding='utf-8') as f:
    t = f.read()

if 'Full Case Context' in t:
    print("  ⏭️  template already has Full Case Context — skipping B")
else:
    # Inject before the "Your Specialized Review" section-title
    MARKER = '''      <!-- YOUR REVIEW FORM -->
      <div class="section-title">Your Specialized Review</div>'''
    BLOCK = '''      <!-- FULL CASE CONTEXT (read before deciding) -->
      <div class="section-title">Full Case Context</div>

      <div class="card">
        <h2>📋 Self-Assessment vs HoD Review</h2>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:0 22px;">
          {% for d in octx_dims %}
          <div style="display:flex;align-items:center;justify-content:space-between;padding:7px 0;border-bottom:1px solid var(--w-border);">
            <span style="color:var(--w-text);font-size:13px;">{{ d.icon }} {{ d.label }}</span>
            <span style="display:flex;gap:7px;">
              <span style="font-size:12px;padding:2px 9px;border-radius:20px;background:#1e3a8a33;color:#93c5fd;font-weight:600;">Staff: {{ d.staff if d.staff is not none else '—' }}</span>
              <span style="font-size:12px;padding:2px 9px;border-radius:20px;background:#78350f33;color:#fbbf24;font-weight:600;">HoD: {{ d.mgr if d.mgr is not none else '—' }}</span>
            </span>
          </div>
          {% endfor %}
        </div>
        {% if octx_mgr and octx_mgr.manager_recommendation %}
        <div style="margin-top:13px;padding:9px 13px;background:#064e3b33;border:1px solid #065f4644;border-radius:9px;color:#6ee7b7;font-size:13px;">
          📝 HoD recommendation: <strong>{{ octx_mgr.manager_recommendation|replace('_',' ')|title }}</strong>
        </div>
        {% endif %}
      </div>

      <div class="card">
        <h2>👔 HR Observations (HoD 360)</h2>
        <div class="ctx-grid">
          {% if octx_mgr.quality_of_work is not none %}<div class="ctx-item"><div class="ctx-label">Quality of work</div><div class="ctx-value">{{ octx_mgr.quality_of_work }}/5</div></div>{% endif %}
          {% if octx_mgr.goal_achievement_pct is not none %}<div class="ctx-item"><div class="ctx-label">Goal achievement</div><div class="ctx-value">{{ octx_mgr.goal_achievement_pct }}%</div></div>{% endif %}
          {% if octx_mgr.reliability_score is not none %}<div class="ctx-item"><div class="ctx-label">Reliability</div><div class="ctx-value">{{ octx_mgr.reliability_score }}/5</div></div>{% endif %}
          {% if octx_mgr.initiative_shown is not none %}<div class="ctx-item"><div class="ctx-label">Initiative</div><div class="ctx-value">{{ octx_mgr.initiative_shown }}/5</div></div>{% endif %}
          {% if octx_mgr.absences_last_30d is not none %}<div class="ctx-item"><div class="ctx-label">Absences (30d)</div><div class="ctx-value">{{ octx_mgr.absences_last_30d }}</div></div>{% endif %}
          {% if octx_mgr.late_arrivals_last_30d is not none %}<div class="ctx-item"><div class="ctx-label">Late arrivals (30d)</div><div class="ctx-value">{{ octx_mgr.late_arrivals_last_30d }}</div></div>{% endif %}
          {% if octx_mgr.visible_disengagement is not none %}<div class="ctx-item"><div class="ctx-label">Disengagement</div><div class="ctx-value">{{ 'Yes' if octx_mgr.visible_disengagement else 'No' }}</div></div>{% endif %}
          {% if octx_mgr.conflict_incidents is not none %}<div class="ctx-item"><div class="ctx-label">Conflicts</div><div class="ctx-value">{{ octx_mgr.conflict_incidents }}</div></div>{% endif %}
          {% if octx_mgr.salary_vs_market %}<div class="ctx-item"><div class="ctx-label">Salary vs market</div><div class="ctx-value">{{ octx_mgr.salary_vs_market|replace('_',' ')|title }}</div></div>{% endif %}
          {% if octx_mgr.skills_gap_identified is not none %}<div class="ctx-item"><div class="ctx-label">Skills gap</div><div class="ctx-value">{{ 'Yes' if octx_mgr.skills_gap_identified else 'No' }}</div></div>{% endif %}
        </div>
      </div>

      {% if octx_features %}
      <div class="card">
        <h2>🧮 ML Features Used</h2>
        <div class="ctx-grid">
          {% if octx_features.monthly_salary is defined %}<div class="ctx-item"><div class="ctx-label">Monthly salary</div><div class="ctx-value">{{ octx_features.monthly_salary }}</div></div>{% endif %}
          {% if octx_features.job_satisfaction is defined %}<div class="ctx-item"><div class="ctx-label">Job satisfaction</div><div class="ctx-value">{{ octx_features.job_satisfaction }}/5</div></div>{% endif %}
          {% if octx_features.work_life_balance is defined %}<div class="ctx-item"><div class="ctx-label">Work-life balance</div><div class="ctx-value">{{ octx_features.work_life_balance }}/5</div></div>{% endif %}
          {% if octx_features.performance_rating is defined %}<div class="ctx-item"><div class="ctx-label">Performance</div><div class="ctx-value">{{ octx_features.performance_rating }}/5</div></div>{% endif %}
          {% if octx_features.overtime_hours_monthly is defined %}<div class="ctx-item"><div class="ctx-label">Overtime (hrs/mo)</div><div class="ctx-value">{{ octx_features.overtime_hours_monthly }}</div></div>{% endif %}
          {% if octx_features.years_since_last_promotion is defined %}<div class="ctx-item"><div class="ctx-label">Years since promotion</div><div class="ctx-value">{{ octx_features.years_since_last_promotion }}</div></div>{% endif %}
          {% if octx_features.distance_from_home_km is defined %}<div class="ctx-item"><div class="ctx-label">Distance</div><div class="ctx-value">{{ octx_features.distance_from_home_km }} km</div></div>{% endif %}
          {% if octx_features.training_hours_last_year is defined %}<div class="ctx-item"><div class="ctx-label">Training/yr</div><div class="ctx-value">{{ octx_features.training_hours_last_year }}</div></div>{% endif %}
        </div>
      </div>
      {% endif %}

      <!-- YOUR REVIEW FORM -->
      <div class="section-title">Your Specialized Review</div>'''
    if MARKER in t:
        t = t.replace(MARKER, BLOCK)
        with open(TPL, 'w', encoding='utf-8') as f:
            f.write(t)
        print("  ✅ template: injected Full Case Context block")
    else:
        print("  ⚠️  marker not matched — template unchanged")

# verify jinja balance on the block we added
with open(TPL,'r') as f: tv = f.read()
print(f"  {'✅' if tv.count('{% for')==tv.count('{% endfor') else '⚠️ '} for/endfor ({tv.count('{% for')}/{tv.count('{% endfor')})")
print(f"  {'✅' if tv.count('{% if')==tv.count('{% endif') else '⚠️ '} if/endif ({tv.count('{% if')}/{tv.count('{% endif')})")

print("""
  ✅ DONE. Flask auto-reloads. Refresh /hr-officer/review/19.
  The officer now sees, above their form:
    • Self-Assessment vs HoD (7 dims)
    • HR Observations (HoD 360)
    • ML Features Used
    • HoD recommendation
  …then fills in their specialized review.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
