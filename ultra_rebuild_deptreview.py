#!/usr/bin/env python3
"""
ChurnSense V4.5 — FULL REBUILD: HoD dept-review page as sa-style wizard
ALL-IN-ONE. Run once:  python3 ultra_rebuild_deptreview.py

Does two things:
  1) Replaces templates/staff/dept_review.html with a polished wizard that
     matches the staff self-assessment design (1-5 buttons, stepper, panels,
     progress, draft, validation, fetch-submit).
  2) Patches dept_review_page route to pass real per-dimension staff scores
     + prompts/colors + field_name (mgr_<key>) for each dimension.

The submit API (/api/dept-review/submit) is ALREADY correct: it reads
mgr_<key>, saves manager_360_inputs, sets workflow_status='dept_reviewed',
and returns next_url=prediction_form_page. No API change needed.

SAFE: .bak for both files; app.py ast-validated; template jinja-balance checked.
"""
import shutil, ast, datetime, os

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("\u2501"*64)
print(f"  REBUILD dept-review wizard (sa-style) - {TS}")
print("\u2501"*64)

APP  = "app.py"
TMPL = "templates/staff/dept_review.html"

# ============================================================
# PART 1 — patch the route
# ============================================================
shutil.copy2(APP, f"{APP}.bak_deptrebuild_{TS}")
with open(APP, "r", encoding="utf-8") as f:
    app = f.read()

OLD_DIM = """    dimensions = []
    for d in DIMENSION_MAP:
        dimensions.append({
            'key': d['key'],
            'label': d['label'],
            'icon': d['icon'],
            'staff_score': float(assessment.get(d['staff_col']) or 3),
            'staff_questions': [],
            'mgr_questions': OBSERVER_QUESTIONS.get(d['key'], []),
        })"""

NEW_DIM = """    DIM_DESC = {
        'purpose': 'Does this employee find meaning and impact in their work?',
        'clarity': 'Is this employee clear on expectations and how success is measured?',
        'growth': 'Is this employee learning, developing, and progressing?',
        'empowerment': 'Is this employee trusted and autonomous in their role?',
        'connection': 'Is this employee well-connected and valued in the team?',
        'wellbeing': 'Is this employee wellbeing and workload sustainable?',
        'recognition': 'Is this employee fairly recognised for good work?',
    }
    DIM_PROMPT = {
        'purpose': 'Rate how strongly this employee demonstrates purpose & meaning.',
        'clarity': 'Rate how clearly this employee understands their role & goals.',
        'growth': 'Rate this employee growth and development trajectory.',
        'empowerment': 'Rate how empowered and autonomous this employee is.',
        'connection': 'Rate how connected and engaged this employee is with the team.',
        'wellbeing': 'Rate the sustainability of this employee wellbeing & workload.',
        'recognition': 'Rate how well this employee is recognised for their work.',
    }
    DIM_COLORS = {
        'purpose': '#6366f1', 'clarity': '#3b82f6', 'growth': '#f59e0b',
        'empowerment': '#a855f7', 'connection': '#ec4899', 'wellbeing': '#22c55e',
        'recognition': '#eab308',
    }
    dimensions = []
    for d in DIMENSION_MAP:
        staff_val = assessment.get(d['staff_col'])
        try:
            staff_val = round(float(staff_val), 1) if staff_val is not None else None
        except (TypeError, ValueError):
            staff_val = None
        dimensions.append({
            'key': d['key'],
            'label': d['label'],
            'icon': d['icon'],
            'desc': DIM_DESC.get(d['key'], ''),
            'prompt': DIM_PROMPT.get(d['key'], 'Rate this dimension 1-5.'),
            'color': DIM_COLORS.get(d['key'], '#6366f1'),
            'staff_score': staff_val,
            'field_name': "mgr_" + d['key'],
        })"""

if OLD_DIM in app:
    app = app.replace(OLD_DIM, NEW_DIM)
    print("  \u2705 route patched: passes desc/prompt/color/staff_score/field_name")
elif "'field_name': \"mgr_\" + d['key']" in app:
    print("  \u2139\ufe0f  route already patched")
else:
    print("  \u26a0\ufe0f  route dimensions block not matched - check manually")

try:
    ast.parse(app)
    with open(APP, "w", encoding="utf-8") as f:
        f.write(app)
    print("  \u2705 app.py syntax OK")
except SyntaxError as e:
    print(f"  \u274c app.py syntax error: {e}")
    shutil.copy2(f"{APP}.bak_deptrebuild_{TS}", APP)
    raise SystemExit("Aborted - app.py restored")

# ============================================================
# PART 2 — replace the template
# ============================================================
if os.path.exists(TMPL):
    shutil.copy2(TMPL, f"{TMPL}.bak_deptrebuild_{TS}")

TEMPLATE = r"""{% extends 'base.html' %}
{% block title %}Review {{ employee.full_name }} — ChurnSense{% endblock %}
{% block content %}
<style>
  .dr-wrap * { box-sizing: border-box; }
  .dr-wrap {
    --w-bg: #0b1120;
    --w-panel: #0f172a;
    --w-panel-2: #111c33;
    --w-border: rgba(148,163,184,.15);
    --w-border-hi: rgba(148,163,184,.32);
    --w-text: #e2e8f0;
    --w-text-dim: #94a3b8;
    --w-text-mute: #64748b;
    --w-accent: #6366f1;
    --w-danger: #ef4444;
    color: var(--w-text);
    max-width: 980px; margin: 0 auto; padding: 24px 28px 90px;
  }
  .dr-head { margin-bottom: 18px; }
  .dr-head h1 { margin: 0 0 4px; font-size: 24px; font-weight: 600; }
  .dr-head .dr-sub { color: var(--w-text-dim); font-size: 13px; }
  /* summary cards */
  .dr-summary { display: grid; grid-template-columns: repeat(3,1fr); gap: 12px; margin: 16px 0 22px; }
  .dr-sum-card {
    background: var(--w-panel); border: 1px solid var(--w-border);
    border-radius: 12px; padding: 14px 18px;
  }
  .dr-sum-card .lbl { font-size: 11px; letter-spacing: .04em; text-transform: uppercase; color: var(--w-text-mute); margin-bottom: 6px; }
  .dr-sum-card .val { font-size: 22px; font-weight: 700; }
  /* progress */
  .dr-prog-row { display: flex; align-items: center; gap: 14px; margin-bottom: 16px; }
  .dr-prog-track { flex: 1; height: 8px; background: rgba(148,163,184,.15); border-radius: 99px; overflow: hidden; }
  .dr-prog-fill { height: 100%; width: 0%; background: linear-gradient(90deg,#6366f1,#8b5cf6); border-radius: 99px; transition: width .3s ease; }
  .dr-prog-fill.complete { background: linear-gradient(90deg,#16a34a,#22c55e); }
  .dr-prog-pct { font-size: 13px; font-weight: 600; color: #a5b4fc; min-width: 42px; text-align: right; }
  /* stepper */
  .dr-stepper { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 22px; }
  .dr-step {
    display: flex; align-items: center; gap: 7px;
    background: var(--w-panel); border: 1px solid var(--w-border);
    border-radius: 10px; padding: 8px 12px; cursor: pointer;
    font-size: 12.5px; transition: all .15s ease; user-select: none;
  }
  .dr-step:hover { border-color: var(--w-border-hi); }
  .dr-step.active { background: rgba(99,102,241,.16); border-color: rgba(99,102,241,.5); }
  .dr-step.done { border-color: rgba(34,197,94,.4); }
  .dr-step.locked { opacity: .45; }
  .dr-step-num {
    width: 20px; height: 20px; border-radius: 50%;
    background: rgba(148,163,184,.18); color: var(--w-text-dim);
    display: flex; align-items: center; justify-content: center;
    font-size: 11px; font-weight: 600;
  }
  .dr-step.active .dr-step-num { background: rgba(99,102,241,.3); color: #a5b4fc; }
  .dr-step.done .dr-step-num { background: rgba(34,197,94,.25); color: #4ade80; }
  /* panels */
  .dr-panel { display: none; }
  .dr-panel.show { display: block; animation: dr-fade .25s ease; }
  @keyframes dr-fade { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
  .dr-dim {
    background: var(--w-panel); border: 1px solid var(--w-border);
    border-left: 3px solid var(--dim-color, #6366f1);
    border-radius: 14px; padding: 22px 26px;
  }
  .dr-dim-head { display: flex; align-items: center; gap: 10px; margin-bottom: 4px; }
  .dr-dim-title { margin: 0; font-size: 18px; font-weight: 600; }
  .dr-dim-desc { color: var(--w-text-dim); font-size: 13px; margin: 4px 0 18px; }
  /* staff context chip */
  .dr-staff-chip {
    display: inline-flex; align-items: center; gap: 8px;
    background: var(--w-panel-2); border: 1px solid var(--w-border);
    border-radius: 10px; padding: 8px 14px; margin-bottom: 18px; font-size: 13px;
  }
  .dr-staff-chip .who { color: var(--w-text-dim); }
  .dr-staff-chip .sc { font-weight: 700; font-size: 15px; }
  /* question / rating */
  .dr-q-label { font-size: 14.5px; font-weight: 500; margin-bottom: 12px; }
  .dr-rate { display: grid; grid-template-columns: repeat(5,1fr); gap: 8px; }
  .dr-rate-btn {
    padding: 14px 0; border-radius: 10px;
    background: var(--w-panel-2); border: 1px solid var(--w-border);
    color: var(--w-text); font-size: 15px; font-weight: 600; cursor: pointer;
    transition: all .12s ease;
  }
  .dr-rate-btn:hover { border-color: var(--w-border-hi); transform: translateY(-1px); }
  .dr-rate-btn.selected { color: #fff; border-color: transparent; }
  .dr-rate-btn[data-val="1"].selected { background: #dc2626; }
  .dr-rate-btn[data-val="2"].selected { background: #ea580c; }
  .dr-rate-btn[data-val="3"].selected { background: #ca8a04; }
  .dr-rate-btn[data-val="4"].selected { background: #65a30d; }
  .dr-rate-btn[data-val="5"].selected { background: #16a34a; }
  .dr-rate-legend { display: flex; justify-content: space-between; font-size: 11px; color: var(--w-text-mute); margin-top: 8px; }
  /* gap chip */
  .dr-gap { margin-top: 12px; min-height: 20px; font-size: 12px; }
  .dr-gap-tag { padding: 3px 10px; border-radius: 8px; font-weight: 600; }
  /* note */
  .dr-note { margin-top: 14px; display: none; }
  .dr-note label { font-size: 12px; color: var(--w-danger); display: block; margin-bottom: 6px; }
  .dr-note textarea {
    width: 100%; background: var(--w-panel-2); border: 1px solid rgba(239,68,68,.4);
    border-radius: 10px; color: var(--w-text); padding: 10px 12px; font: inherit; resize: vertical;
  }
  /* nav */
  .dr-nav { display: flex; justify-content: space-between; gap: 12px; margin-top: 22px; }
  .dr-btn {
    padding: 11px 22px; border-radius: 10px; border: 1px solid var(--w-border);
    background: var(--w-panel); color: var(--w-text); font-size: 14px; font-weight: 500;
    cursor: pointer; transition: all .15s ease;
  }
  .dr-btn:hover { border-color: var(--w-border-hi); }
  .dr-btn.primary { background: var(--w-accent); border-color: transparent; }
  .dr-btn.primary:hover { background: #4f46e5; }
  .dr-btn.success { background: #16a34a; border-color: transparent; }
  .dr-btn.success:hover { background: #15803d; }
  .dr-validation {
    display: none; background: rgba(239,68,68,.1); border: 1px solid rgba(239,68,68,.35);
    color: #fca5a5; border-radius: 10px; padding: 12px 16px; margin-bottom: 16px; font-size: 13px;
  }
  .dr-validation.show { display: block; }
  .dr-autosave { font-size: 12px; color: var(--w-text-mute); text-align: right; margin-top: 10px; }
  .dr-back-link { font-size: 13px; color: var(--w-text-dim); text-decoration: none; }
  .dr-back-link:hover { color: var(--w-text); }
</style>

<div class="dr-wrap">
  <a href="/dept-head/reviews" class="dr-back-link">← Back to review inbox</a>

  <div class="dr-head" style="margin-top:10px;">
    <h1>📊 Review: {{ employee.full_name }}</h1>
    <div class="dr-sub">{{ employee.department }} · {{ employee.employee_code }} · submitted {{ assessment.created_at.strftime('%b %d, %Y') if assessment.created_at else '' }}</div>
  </div>

  <div class="dr-summary">
    <div class="dr-sum-card">
      <div class="lbl">👤 Staff overall</div>
      <div class="val">{{ '%.1f'|format(assessment.overall_score|float) if assessment.overall_score else '—' }}<span style="font-size:13px;color:var(--w-text-mute);">/5</span></div>
    </div>
    <div class="dr-sum-card">
      <div class="lbl">👔 Your overall</div>
      <div class="val" id="dr-your-overall" style="color:#a5b4fc;">—</div>
    </div>
    <div class="dr-sum-card">
      <div class="lbl">⚠ Risk</div>
      <div class="val" style="color:{% if assessment.risk_level=='critical' %}#ef4444{% elif assessment.risk_level=='high' %}#f59e0b{% else %}#22c55e{% endif %};">{{ (assessment.risk_level or '—')|upper }}</div>
    </div>
  </div>

  <div class="dr-prog-row">
    <div class="dr-prog-track"><div class="dr-prog-fill" id="dr-bar"></div></div>
    <div class="dr-prog-pct" id="dr-pct">0%</div>
  </div>

  <div class="dr-stepper" id="dr-stepper">
    {% for dim in dimensions %}
    <div class="dr-step{% if loop.first %} active{% endif %}{% if not loop.first %} locked{% endif %}" data-step="{{ loop.index }}">
      <span class="dr-step-num">{{ loop.index }}</span>
      <span>{{ dim.icon }}</span>
      <span>{{ dim.label.split(' ')[0] }}</span>
    </div>
    {% endfor %}
  </div>

  <div class="dr-validation" id="dr-validation"></div>

  <form id="dr-form">
    <input type="hidden" name="assessment_id" value="{{ assessment.id }}">
    <input type="hidden" name="employee_id" value="{{ employee.id }}">

    {% for dim in dimensions %}
    <div class="dr-panel{% if loop.first %} show{% endif %}" data-panel="{{ loop.index }}">
      <div class="dr-dim" style="--dim-color: {{ dim.color }};">
        <div class="dr-dim-head">
          <span style="font-size:22px;">{{ dim.icon }}</span>
          <h3 class="dr-dim-title">{{ dim.label }}</h3>
        </div>
        <p class="dr-dim-desc">{{ dim.desc }}</p>

        <div class="dr-staff-chip">
          <span class="who">👤 {{ employee.full_name.split(' ')[0] }} rated themselves:</span>
          {% if dim.staff_score is not none %}
          <span class="sc" style="color:{% if dim.staff_score >= 4 %}#22c55e{% elif dim.staff_score >= 3 %}#f59e0b{% else %}#ef4444{% endif %};">{{ dim.staff_score }}/5</span>
          {% else %}
          <span class="sc" style="color:var(--w-text-mute);">—</span>
          {% endif %}
        </div>

        <div class="dr-q-label">{{ dim.prompt }} <span style="color:var(--w-danger);">*</span></div>
        <div class="dr-rate" data-q="{{ dim.field_name }}" data-staff="{{ dim.staff_score if dim.staff_score is not none else 3 }}">
          <button type="button" class="dr-rate-btn" data-val="1">1</button>
          <button type="button" class="dr-rate-btn" data-val="2">2</button>
          <button type="button" class="dr-rate-btn" data-val="3">3</button>
          <button type="button" class="dr-rate-btn" data-val="4">4</button>
          <button type="button" class="dr-rate-btn" data-val="5">5</button>
        </div>
        <div class="dr-rate-legend"><span>Needs work</span><span>Excellent</span></div>
        <input type="hidden" name="{{ dim.field_name }}" value="">
        <div class="dr-gap" id="gap-{{ dim.field_name }}"></div>

        <div class="dr-note" id="note-{{ dim.key }}">
          <label>🔴 Large gap from staff's view — please add a brief note:</label>
          <textarea name="note_{{ dim.key }}" rows="2" placeholder="What explains the difference?"></textarea>
        </div>
      </div>

      <div class="dr-nav">
        {% if not loop.first %}
        <button type="button" class="dr-btn" data-nav="back">← Previous</button>
        {% else %}<span></span>{% endif %}
        {% if not loop.last %}
        <button type="button" class="dr-btn primary" data-nav="next">Next →</button>
        {% else %}
        <button type="submit" class="dr-btn success" id="dr-submit">✓ Submit review</button>
        {% endif %}
      </div>
    </div>
    {% endfor %}

    <div class="dr-autosave" id="dr-autosave"></div>
  </form>
</div>

<script>
(function() {
  const DIMS = [{% for dim in dimensions %}{key:{{ dim.key|tojson }}, field:{{ dim.field_name|tojson }}, label:{{ dim.label|tojson }}},{% endfor %}];
  const TOTAL_STEPS = DIMS.length;
  const ASSESSMENT_ID = {{ assessment.id }};
  const STORAGE_KEY = 'dr_draft_' + ASSESSMENT_ID;
  const answers = {};
  let currentStep = 1, furthestStep = 1;

  /* ── Restore draft ── */
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
    Object.keys(saved).forEach(k => {
      const v = saved[k];
      if (typeof v === 'number' && v >= 1 && v <= 5) {
        answers[k] = v;
        const hidden = document.querySelector(`input[name="${k}"]`);
        if (hidden) hidden.value = v;
        const btn = document.querySelector(`[data-q="${k}"] [data-val="${v}"]`);
        if (btn) btn.classList.add('selected');
        const wrap = document.querySelector(`[data-q="${k}"]`);
        if (wrap) reflectGap(wrap, v);
      }
    });
    if (Object.keys(answers).length) {
      document.getElementById('dr-autosave').textContent = `✓ Restored ${Object.keys(answers).length} ratings from draft`;
    }
  } catch(e) {}

  /* ── Rating click ── */
  document.querySelectorAll('.dr-rate-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      const wrap = btn.closest('.dr-rate');
      const q = wrap.dataset.q;
      const val = parseInt(btn.dataset.val, 10);
      wrap.querySelectorAll('.dr-rate-btn').forEach(b => b.classList.remove('selected'));
      btn.classList.add('selected');
      answers[q] = val;
      const hidden = document.querySelector(`input[name="${q}"]`);
      if (hidden) hidden.value = val;
      reflectGap(wrap, val);
      updateProgress();
      saveDraft();
    });
  });

  function reflectGap(wrap, val) {
    const q = wrap.dataset.q;
    const staff = parseFloat(wrap.dataset.staff);
    const gapEl = document.getElementById('gap-' + q);
    const noteEl = document.getElementById('note-' + q.replace('mgr_',''));
    if (!gapEl) return;
    const gap = Math.abs(val - staff);
    if (gap > 2) {
      gapEl.innerHTML = `<span class="dr-gap-tag" style="background:#ef444420;color:#ef4444;">🔴 ${gap.toFixed(0)}-point gap from staff</span>`;
      if (noteEl) { noteEl.style.display = 'block'; const ta = noteEl.querySelector('textarea'); if (ta) ta.required = true; }
    } else if (gap > 1) {
      gapEl.innerHTML = `<span class="dr-gap-tag" style="background:#f59e0b20;color:#f59e0b;">🟡 ${gap.toFixed(0)}-point gap</span>`;
      if (noteEl) { noteEl.style.display = 'none'; const ta = noteEl.querySelector('textarea'); if (ta) ta.required = false; }
    } else {
      gapEl.innerHTML = `<span class="dr-gap-tag" style="background:#22c55e20;color:#22c55e;">✓ aligned with staff</span>`;
      if (noteEl) { noteEl.style.display = 'none'; const ta = noteEl.querySelector('textarea'); if (ta) ta.required = false; }
    }
  }

  function updateProgress() {
    const answered = Object.keys(answers).length;
    const pct = Math.round((answered / TOTAL_STEPS) * 100);
    document.getElementById('dr-pct').textContent = pct + '%';
    const bar = document.getElementById('dr-bar');
    bar.style.width = pct + '%';
    bar.classList.toggle('complete', pct >= 100);
    // your overall avg
    const vals = Object.values(answers);
    if (vals.length) {
      const avg = vals.reduce((a,b)=>a+b,0) / vals.length;
      document.getElementById('dr-your-overall').textContent = avg.toFixed(1) + '/5';
    }
  }

  function saveDraft() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(answers)); } catch(e) {}
    const tag = document.getElementById('dr-autosave');
    if (tag) tag.textContent = '✓ Draft saved';
  }

  /* ── Navigation ── */
  function showStep(n) {
    currentStep = Math.max(1, Math.min(TOTAL_STEPS, n));
    document.querySelectorAll('.dr-panel').forEach(p => {
      p.classList.toggle('show', parseInt(p.dataset.panel) === currentStep);
    });
    document.querySelectorAll('.dr-step').forEach(s => {
      const sn = parseInt(s.dataset.step);
      s.classList.toggle('active', sn === currentStep);
      s.classList.toggle('done', sn < currentStep);
      s.classList.toggle('locked', sn > furthestStep);
    });
    hideValidation();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function validateStep(s) {
    const dim = DIMS[s-1];
    if (!dim) return [];
    return answers[dim.field] ? [] : [dim.field];
  }

  function showValidation(msg) {
    const el = document.getElementById('dr-validation');
    el.textContent = msg;
    el.classList.add('show');
  }
  function hideValidation() { document.getElementById('dr-validation').classList.remove('show'); }

  document.querySelectorAll('[data-nav="next"]').forEach(btn => {
    btn.addEventListener('click', function() {
      if (validateStep(currentStep).length) { showValidation('⚠ Please rate this dimension before continuing.'); return; }
      furthestStep = Math.max(furthestStep, currentStep + 1);
      showStep(currentStep + 1);
    });
  });
  document.querySelectorAll('[data-nav="back"]').forEach(btn => {
    btn.addEventListener('click', function() { showStep(currentStep - 1); });
  });
  document.querySelectorAll('.dr-step').forEach(s => {
    s.addEventListener('click', function() {
      const t = parseInt(s.dataset.step);
      if (t <= furthestStep) showStep(t);
    });
  });

  /* ── Submit ── */
  document.getElementById('dr-form').addEventListener('submit', function(e) {
    e.preventDefault();
    // validate all
    let missing = [];
    for (let s = 1; s <= TOTAL_STEPS; s++) missing = missing.concat(validateStep(s));
    if (missing.length) {
      showValidation(`⚠ Please rate all ${TOTAL_STEPS} dimensions (${missing.length} remaining).`);
      for (let s = 1; s <= TOTAL_STEPS; s++) {
        if (validateStep(s).length) { furthestStep = Math.max(furthestStep, s); showStep(s); break; }
      }
      return;
    }
    // gap-note required check
    const reqNotes = document.querySelectorAll('.dr-note textarea[required]');
    for (const ta of reqNotes) {
      if (!ta.value.trim()) { showValidation('⚠ Please add a note where there is a large gap from the staff view.'); ta.focus(); return; }
    }
    const btn = document.getElementById('dr-submit');
    if (btn) { btn.disabled = true; btn.textContent = 'Submitting…'; }
    try { localStorage.removeItem(STORAGE_KEY); } catch(e) {}
    const fd = new FormData(document.getElementById('dr-form'));
    fetch('/api/dept-review/submit', { method: 'POST', body: fd })
      .then(r => r.json())
      .then(d => {
        if (d.success) {
          window.location.href = d.next_url || '/dept-head/reviews';
        } else {
          alert(d.message || 'Submission failed');
          if (btn) { btn.disabled = false; btn.textContent = '✓ Submit review'; }
        }
      })
      .catch(err => {
        alert('Network error: ' + err);
        if (btn) { btn.disabled = false; btn.textContent = '✓ Submit review'; }
      });
  });

  updateProgress();
})();
</script>
{% endblock %}
"""

with open(TMPL, "w", encoding="utf-8") as f:
    f.write(TEMPLATE)
print(f"  \u2705 template rebuilt ({len(TEMPLATE)} bytes)")

# verify jinja balance
_fc = TEMPLATE.count("{% for")
_efc = TEMPLATE.count("{% endfor %}")
print(f"  {'\u2705' if _fc == _efc else '\u274c'} jinja for/endfor balanced ({_fc}/{_efc})")

print("""
  \U0001f3af DONE — Flask auto-reloads (debug). Hard-refresh the page:
  Cmd+Shift+R on /dept-review/16

  You will now see a clean wizard identical in style to the staff
  self-assessment:
   - Stepper across 7 dimensions, one panel each
   - 1-5 rating BUTTONS (not sliders)
   - Each dimension shows the staff's own score for comparison
   - Gap detection prompts a note when your rating differs a lot
   - Progress bar + draft autosave + validation

  Flow: rate all 7 - Submit - status -> 'dept_reviewed' - auto-redirect
  to the Prediction page (next_url). That's where ML + triage begin.
\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501
""")
