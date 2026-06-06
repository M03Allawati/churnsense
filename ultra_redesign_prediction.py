#!/usr/bin/env python3
"""
ChurnSense V4.5 — REDESIGN prediction_form.html to match self-assessment style
Replaces the generic card layout with the unified pf-* design system (same
visual language as the staff self-assessment / my-performance wizards):
consistent panels, borders, typography, accent colors.

ALL backend contract preserved EXACTLY:
  • auto_{key} hidden inputs + override_reason_{key}
  • manual fields: overtime_hours_monthly, training_hours_last_year,
    business_travel, num_companies_worked_before, risk_factors_notes
  • JS: overrideField/confirmOverride/cancelOverride/submitPrediction
  • POST to /api/prediction/submit with assessment_id + employee_id
  • uses field.key/label/display_value/raw_value/confidence/source_desc,
    mgr360.manager_recommendation, confidence_pct, assessment.risk_level

SAFE: template-only swap; .bak kept; jinja-balance checked.
"""
import shutil, datetime, os

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("\u2501"*60)
print(f"  REDESIGN prediction_form.html (pf-style) - {TS}")
print("\u2501"*60)

TMPL = "templates/staff/prediction_form.html"
if os.path.exists(TMPL):
    shutil.copy2(TMPL, f"{TMPL}.bak_pfredesign_{TS}")
    print(f"  \u2705 backup: {TMPL}.bak_pfredesign_{TS}")

NEW = r"""{% extends "base.html" %}
{% block title %}Run Prediction — {{ employee.full_name }}{% endblock %}
{% block content %}
<style>
  .pf-wrap * { box-sizing: border-box; }
  .pf-wrap {
    --w-panel: #0f172a; --w-panel-2: #111c33;
    --w-border: rgba(148,163,184,.15); --w-border-hi: rgba(148,163,184,.32);
    --w-text: #e2e8f0; --w-text-dim: #94a3b8; --w-text-mute: #64748b;
    --w-accent: #6366f1; --w-danger: #ef4444;
    color: var(--w-text); max-width: 1080px; margin: 0 auto; padding: 24px 28px 90px;
  }
  .pf-head { margin-bottom: 18px; }
  .pf-head h1 { margin: 0 0 4px; font-size: 24px; font-weight: 600; }
  .pf-head .sub { color: var(--w-text-dim); font-size: 13px; }
  .pf-meta { display:flex; gap:18px; flex-wrap:wrap; margin-top:8px; font-size:12.5px; color:var(--w-text-dim); }
  .pf-meta strong { color: var(--w-text); }
  .pf-blend {
    background: linear-gradient(135deg, rgba(99,102,241,.10), transparent);
    border: 1px solid rgba(99,102,241,.25); border-radius: 12px;
    padding: 12px 16px; margin: 18px 0; font-size: 13px; color: var(--w-text-dim);
  }
  .pf-blend strong { color: #a5b4fc; }
  .pf-section {
    background: var(--w-panel); border: 1px solid var(--w-border);
    border-radius: 14px; padding: 22px 24px; margin-bottom: 18px;
  }
  .pf-section.manual { border-left: 3px solid #a855f7; }
  .pf-section.summary { border-left: 3px solid #06b6d4; background: linear-gradient(135deg, rgba(6,182,212,.06), transparent); }
  .pf-section-head { display: flex; align-items: center; gap: 10px; margin-bottom: 16px; }
  .pf-section-title { margin: 0; font-size: 16px; font-weight: 600; }
  .pf-pill { padding: 3px 10px; border-radius: 99px; font-size: 11px; font-weight: 600; }
  .pf-pill.auto { background: rgba(59,130,246,.18); color: #60a5fa; }
  .pf-pill.man { background: rgba(168,85,247,.18); color: #c084fc; }
  .pf-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px,1fr)); gap: 12px; }
  /* auto field card */
  .pf-field {
    background: var(--w-panel-2); border: 1px solid var(--w-border);
    border-left: 3px solid var(--conf, #22c55e);
    border-radius: 10px; padding: 12px 14px;
  }
  .pf-field-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
  .pf-field-lbl { font-size: 11px; letter-spacing: .03em; text-transform: uppercase; font-weight: 600; color: var(--w-text-mute); }
  .pf-field-val { font-size: 17px; font-weight: 700; margin-top: 4px; }
  .pf-field-src { font-size: 11px; color: var(--w-text-mute); margin-top: 4px; }
  .pf-ov-btn {
    padding: 4px 10px; background: transparent; color: #60a5fa;
    border: 1px solid rgba(96,165,250,.5); border-radius: 7px;
    font-size: 11px; cursor: pointer; white-space: nowrap;
  }
  .pf-ov-btn:hover { background: rgba(96,165,250,.12); }
  .pf-ov-sec { display: none; margin-top: 10px; padding-top: 10px; border-top: 1px dashed var(--w-border); }
  .pf-input, .pf-select, .pf-textarea {
    width: 100%; padding: 9px 11px; background: var(--w-panel);
    border: 1px solid var(--w-border); border-radius: 8px;
    color: var(--w-text); font: inherit; margin-top: 4px;
  }
  .pf-input:focus, .pf-select:focus, .pf-textarea:focus { outline: none; border-color: var(--w-accent); }
  .pf-man-field label { font-size: 12.5px; color: var(--w-text-dim); font-weight: 500; }
  .pf-man-field .hint { font-size: 11px; color: var(--w-text-mute); margin-top: 4px; }
  .pf-req { color: var(--w-danger); }
  .pf-mini-btn { padding: 6px 12px; border-radius: 7px; border: none; font-size: 12px; font-weight: 600; cursor: pointer; }
  .pf-mini-btn.ok { background: #16a34a; color: #fff; }
  .pf-mini-btn.cancel { background: var(--w-panel); color: var(--w-text-dim); border: 1px solid var(--w-border); }
  /* summary */
  .pf-sum-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px,1fr)); gap: 16px; }
  .pf-sum-lbl { font-size: 11px; letter-spacing: .04em; text-transform: uppercase; color: var(--w-text-mute); }
  .pf-sum-val { font-size: 22px; font-weight: 700; margin-top: 4px; }
  /* submit */
  .pf-submit-row { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; margin-top: 8px; }
  .pf-run-btn {
    padding: 13px 28px; background: linear-gradient(135deg,#06b6d4,#0891b2);
    color: #fff; border: none; border-radius: 10px; font-size: 15px; font-weight: 600; cursor: pointer;
  }
  .pf-run-btn:hover { filter: brightness(1.08); }
  .pf-run-btn:disabled { opacity: .5; cursor: not-allowed; }
  .pf-run-note { font-size: 12.5px; color: var(--w-text-dim); }
  .pf-status { font-size: 13px; }
</style>

<div class="pf-wrap">
  <div class="pf-head">
    <h1>🧠 Run Prediction — {{ employee.full_name }}</h1>
    <div class="sub">{{ employee.department or '—' }} · Assessment #{{ assessment.id }}</div>
    <div class="pf-meta">
      <span>👤 Staff submitted: <strong>{{ assessment.created_at.strftime('%b %d') if assessment.created_at else '—' }}</strong></span>
      <span>👔 Dept reviewed: <strong>just now</strong></span>
    </div>
  </div>

  <div class="pf-blend">
    💡 <strong>Smart Blend Logic:</strong> fields are auto-filled from DB + intelligent blend (Staff 40% + Manager 60%). Override any value with a reason.
  </div>

  <form id="prediction-form" onsubmit="return submitPrediction(event)">

    <!-- AUTO-FILLED -->
    <div class="pf-section">
      <div class="pf-section-head">
        <span style="font-size:18px;">🤖</span>
        <h3 class="pf-section-title">Auto-Filled from System</h3>
        <span class="pf-pill auto">{{ auto_fields|length }} fields</span>
      </div>
      <div class="pf-grid">
        {% for field in auto_fields %}
        <div class="pf-field" data-field="{{ field.key }}"
             style="--conf: {% if field.confidence == 'high' %}#22c55e{% elif field.confidence == 'medium' %}#f59e0b{% else %}#ef4444{% endif %};">
          <div class="pf-field-top">
            <div style="flex:1;">
              <div class="pf-field-lbl">{{ field.label }}</div>
              <div class="pf-field-val" id="display-{{ field.key }}">{{ field.display_value }}</div>
              <div class="pf-field-src">{{ field.source_desc }}</div>
            </div>
            <button type="button" class="pf-ov-btn" onclick="overrideField('{{ field.key }}')">Override</button>
          </div>
          <input type="hidden" name="auto_{{ field.key }}" value="{{ field.raw_value }}" id="value-{{ field.key }}">
          <div id="override-section-{{ field.key }}" class="pf-ov-sec">
            <input type="text" id="override-input-{{ field.key }}" class="pf-input" placeholder="New value">
            <textarea id="override-reason-{{ field.key }}" rows="2" class="pf-textarea" placeholder="Why are you overriding the auto value? (min 10 chars)"></textarea>
            <div style="display:flex; gap:8px; margin-top:8px;">
              <button type="button" class="pf-mini-btn ok" onclick="confirmOverride('{{ field.key }}')">✓ Apply</button>
              <button type="button" class="pf-mini-btn cancel" onclick="cancelOverride('{{ field.key }}')">Cancel</button>
            </div>
          </div>
          <input type="hidden" name="override_reason_{{ field.key }}" value="" id="override-reason-storage-{{ field.key }}">
        </div>
        {% endfor %}
      </div>
    </div>

    <!-- MANUAL -->
    <div class="pf-section manual">
      <div class="pf-section-head">
        <span style="font-size:18px;">✍️</span>
        <h3 class="pf-section-title">Manual Entry Required</h3>
        <span class="pf-pill man">{{ manual_fields|length }} fields</span>
      </div>
      <div class="pf-grid">
        <div class="pf-man-field">
          <label>Overtime Hours / Month <span class="pf-req">*</span></label>
          <input type="number" name="overtime_hours_monthly" min="0" max="200" value="0" required class="pf-input">
          <div class="hint">Actual hours worked beyond contract</div>
        </div>
        <div class="pf-man-field">
          <label>Training Hours (Last Year) <span class="pf-req">*</span></label>
          <input type="number" name="training_hours_last_year" min="0" max="500" value="20" required step="0.5" class="pf-input">
          <div class="hint">Formal training completed</div>
        </div>
        <div class="pf-man-field">
          <label>Business Travel <span class="pf-req">*</span></label>
          <select name="business_travel" required class="pf-select">
            <option value="Non-Travel">Non-Travel</option>
            <option value="Travel_Rarely" selected>Travels Rarely</option>
            <option value="Travel_Frequently">Travels Frequently</option>
          </select>
          <div class="hint">Travel frequency pattern</div>
        </div>
        <div class="pf-man-field">
          <label>Companies Worked Before</label>
          <input type="number" name="num_companies_worked_before" min="0" max="20" value="1" class="pf-input">
          <div class="hint">Previous employers (estimated)</div>
        </div>
        <div class="pf-man-field" style="grid-column: 1 / -1;">
          <label>Risk Factors Observed</label>
          <textarea name="risk_factors_notes" rows="2" class="pf-textarea" placeholder="e.g., Recent loss of close colleague, family stress, etc."></textarea>
          <div class="hint">Optional qualitative observations</div>
        </div>
      </div>
    </div>

    <!-- SUMMARY -->
    <div class="pf-section summary">
      <div class="pf-section-head">
        <span style="font-size:18px;">📊</span>
        <h3 class="pf-section-title">Pre-Prediction Summary</h3>
      </div>
      <div class="pf-sum-grid">
        <div>
          <div class="pf-sum-lbl">Staff self risk</div>
          <div class="pf-sum-val" style="color:{% if assessment.risk_level=='critical' %}#dc2626{% elif assessment.risk_level=='high' %}#ef4444{% elif assessment.risk_level=='medium' %}#f59e0b{% else %}#22c55e{% endif %};">{{ assessment.risk_level|upper if assessment.risk_level else 'N/A' }}</div>
        </div>
        <div>
          <div class="pf-sum-lbl">Manager rec</div>
          <div class="pf-sum-val">{{ mgr360.manager_recommendation|replace('_',' ')|title if mgr360 else '—' }}</div>
        </div>
        <div>
          <div class="pf-sum-lbl">Confidence</div>
          <div class="pf-sum-val" style="color:#22c55e;">{{ confidence_pct }}%</div>
          <div style="font-size:11px; color:var(--w-text-mute);">based on data completeness</div>
        </div>
      </div>
    </div>

    <!-- SUBMIT -->
    <div class="pf-submit-row">
      <button type="submit" id="submit-btn" class="pf-run-btn">🚀 Run ML Prediction →</button>
      <span class="pf-run-note">System will compute churn risk + lock all fields</span>
      <span id="submit-status" class="pf-status"></span>
    </div>
  </form>
</div>

<script>
function overrideField(key) {
  document.getElementById('override-section-' + key).style.display = 'block';
  const currentVal = document.getElementById('value-' + key).value;
  document.getElementById('override-input-' + key).value = currentVal;
}
function cancelOverride(key) {
  document.getElementById('override-section-' + key).style.display = 'none';
}
function confirmOverride(key) {
  const newVal = document.getElementById('override-input-' + key).value;
  const reason = document.getElementById('override-reason-' + key).value.trim();
  if (!newVal) { alert('Please enter a new value'); return; }
  if (reason.length < 10) { alert('Reason must be at least 10 characters'); return; }
  document.getElementById('value-' + key).value = newVal;
  document.getElementById('display-' + key).innerHTML = newVal + ' <span style="color:#f59e0b; font-size:11px;">(overridden)</span>';
  document.getElementById('override-reason-storage-' + key).value = reason;
  document.getElementById('override-section-' + key).style.display = 'none';
}
async function submitPrediction(e) {
  e.preventDefault();
  const form = document.getElementById('prediction-form');
  const fd = new FormData(form);
  fd.append('assessment_id', {{ assessment.id }});
  fd.append('employee_id', {{ employee.id }});
  const btn = document.getElementById('submit-btn');
  const status = document.getElementById('submit-status');
  btn.disabled = true;
  status.innerHTML = '⏳ Running ML prediction… this may take 2-3 seconds';
  try {
    const res = await fetch('/api/prediction/submit', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.success) {
      status.innerHTML = `✅ Prediction complete! Churn risk: <strong style="color:${data.churn_pct > 60 ? '#ef4444' : data.churn_pct > 30 ? '#f59e0b' : '#22c55e'}">${data.churn_pct}%</strong>. Redirecting…`;
      setTimeout(() => { location.href = data.next_url || '/dashboard'; }, 1500);
    } else {
      btn.disabled = false;
      status.innerHTML = '❌ ' + (data.message || 'Error');
    }
  } catch (e) {
    btn.disabled = false;
    status.innerHTML = '❌ Network error: ' + e.message;
  }
  return false;
}
</script>
{% endblock %}
"""

with open(TMPL, "w", encoding="utf-8") as f:
    f.write(NEW)
print(f"  \u2705 prediction_form.html redesigned ({len(NEW)} bytes)")

_fc, _efc = NEW.count("{% for"), NEW.count("{% endfor %}")
print(f"  {'\u2705' if _fc==_efc else '\u274c'} jinja for/endfor balanced ({_fc}/{_efc})")
for must in ["overtime_hours_monthly","business_travel","/api/prediction/submit","submitPrediction","auto_{{ field.key }}"]:
    print(f"  {'\u2705' if must in NEW else '\u274c'} preserved: {must}")

print("""
  \U0001f3af DONE — template only, Flask auto-reloads.
  HARD-REFRESH /prediction/16 (Cmd+Shift+R).

  You'll see the prediction form in the same polished style as the
  staff self-assessment, and the lock is already cleared, so:
  fill manual fields -> Run ML Prediction -> ML computes -> triage routes
  to officers -> notifications fire. The core of the system.
\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501
""")
