#!/bin/bash
# ════════════════════════════════════════════════════════════════════════
# ChurnSense V4.0 — Performance Page Wizard Redesign (Master Script)
# ════════════════════════════════════════════════════════════════════════
# Copy this ENTIRE block, paste into terminal in the web folder, hit Enter.
# It does:
#   1. Backup template
#   2. Rewrite staff_performance.html with 5-step wizard layout
#   3. Sticky ML Triangulation Preview in right sidebar
#   4. Fix upload bug — buttons render immediately without refresh
#   5. Course Enrollments embedded in Step 3 (Documents)
#   6. Clean visual hierarchy (4-metric row, single-line doc cards,
#      detected-type icons, proper rejected styling)
# ════════════════════════════════════════════════════════════════════════

set -e
cd "/Users/mohsinallawati/Documents/CHURN copy 3/web"

TS=$(date +%Y%m%d_%H%M%S)
TEMPLATE="templates/staff_performance.html"
BACKUP="${TEMPLATE}.bak_wizard_${TS}"

echo "════════════════════════════════════════════════════════════════"
echo "  ChurnSense V4.0 — Wizard Redesign — ${TS}"
echo "════════════════════════════════════════════════════════════════"

# ────────────────────────────────────────────────────────────────────
# Step 1: Backup
# ────────────────────────────────────────────────────────────────────
cp "${TEMPLATE}" "${BACKUP}"
echo "📦 Backup: ${BACKUP}"

# ────────────────────────────────────────────────────────────────────
# Step 2: Extract Jinja header (everything up to and including the first
# {% block content %}) and the closing {% endblock %}
# ────────────────────────────────────────────────────────────────────

# Detect the extends/block opening line to preserve template inheritance
HEADER_LINE=$(grep -n "{% block content" "${TEMPLATE}" | head -1 | cut -d: -f1)
if [ -z "${HEADER_LINE}" ]; then
  echo "❌ Could not find {% block content %} in template — aborting."
  exit 1
fi
echo "✅ Found content block at line ${HEADER_LINE}"

# Find last {% endblock %}
ENDBLOCK_LINE=$(grep -n "{% endblock" "${TEMPLATE}" | tail -1 | cut -d: -f1)
echo "✅ Found endblock at line ${ENDBLOCK_LINE}"

# Save header (lines 1 to HEADER_LINE)
head -n "${HEADER_LINE}" "${TEMPLATE}" > /tmp/_perf_header.html

echo "✅ Header captured ($(wc -l < /tmp/_perf_header.html) lines)"

# ────────────────────────────────────────────────────────────────────
# Step 3: Write the new wizard body to a temp file
# ────────────────────────────────────────────────────────────────────
cat > /tmp/_perf_wizard_body.html << 'WIZARD_EOF'

<!-- ═══════════════════════════════════════════════════════════════ -->
<!-- ChurnSense V4 Wizard — Performance Self-Assessment              -->
<!-- ═══════════════════════════════════════════════════════════════ -->
<style>
  /* Reset visual clutter from base styles for this page */
  .perf-wizard * { box-sizing: border-box; }
  .perf-wizard {
    --w-bg:        #0b1220;
    --w-panel:     #0f172a;
    --w-panel-2:   #111c33;
    --w-border:    rgba(148,163,184,.15);
    --w-border-hi: rgba(148,163,184,.30);
    --w-text:      #e2e8f0;
    --w-text-dim:  #94a3b8;
    --w-text-mute: #64748b;
    --w-accent:    #6366f1;
    --w-success:   #22c55e;
    --w-info:      #3b82f6;
    --w-warn:      #eab308;
    --w-danger:    #ef4444;
    --w-radius:    10px;
    color: var(--w-text);
    max-width: 1280px;
    margin: 0 auto;
    padding: 24px 28px 80px;
    display: grid;
    grid-template-columns: 1fr 320px;
    gap: 24px;
    align-items: start;
  }
  @media (max-width: 1100px) {
    .perf-wizard { grid-template-columns: 1fr; }
    .perf-side { position: static !important; }
  }

  /* ── Header ─────────────────────────────────────────────────── */
  .perf-head {
    display: flex; justify-content: space-between; align-items: flex-end;
    margin-bottom: 18px; padding-bottom: 14px;
    border-bottom: 1px solid var(--w-border);
  }
  .perf-head h1 {
    margin: 0; font-size: 22px; font-weight: 500; color: var(--w-text);
    display: flex; align-items: center; gap: 10px;
  }
  .perf-head-meta { font-size: 12px; color: var(--w-text-dim); }
  .perf-head-meta strong { color: var(--w-text); font-weight: 500; }

  /* ── Progress bar (steps) ───────────────────────────────────── */
  .perf-steps {
    display: grid; grid-template-columns: repeat(5, 1fr);
    gap: 8px; margin-bottom: 24px;
  }
  .perf-step {
    cursor: pointer; padding: 12px 10px;
    background: var(--w-panel); border: 1px solid var(--w-border);
    border-radius: var(--w-radius);
    display: flex; flex-direction: column; gap: 4px;
    transition: all .2s;
    text-align: left;
  }
  .perf-step:hover { border-color: var(--w-border-hi); }
  .perf-step.active {
    background: rgba(99,102,241,.08);
    border-color: rgba(99,102,241,.5);
  }
  .perf-step.done {
    border-color: rgba(34,197,94,.35);
    background: rgba(34,197,94,.05);
  }
  .perf-step-num {
    display: flex; align-items: center; gap: 6px;
    font-size: 11px; font-weight: 500; color: var(--w-text-dim);
    text-transform: uppercase; letter-spacing: .04em;
  }
  .perf-step.active .perf-step-num { color: #a5b4fc; }
  .perf-step.done .perf-step-num { color: #4ade80; }
  .perf-step-title { font-size: 13px; font-weight: 500; color: var(--w-text); }
  .perf-step-pill {
    width: 18px; height: 18px; border-radius: 50%;
    background: rgba(148,163,184,.15); color: var(--w-text-dim);
    font-size: 10px; display: inline-flex; align-items: center; justify-content: center;
    font-weight: 600;
  }
  .perf-step.active .perf-step-pill { background: rgba(99,102,241,.3); color: #a5b4fc; }
  .perf-step.done .perf-step-pill { background: rgba(34,197,94,.25); color: #4ade80; }

  /* ── Step panels ────────────────────────────────────────────── */
  .perf-panel { display: none; }
  .perf-panel.show { display: block; animation: fadein .25s ease; }
  @keyframes fadein { from {opacity:0; transform:translateY(4px);} to {opacity:1; transform:none;} }
  .perf-section {
    background: var(--w-panel);
    border: 1px solid var(--w-border);
    border-radius: var(--w-radius);
    padding: 20px 22px;
    margin-bottom: 16px;
  }
  .perf-section-title {
    margin: 0 0 14px;
    font-size: 15px; font-weight: 500; color: var(--w-text);
    display: flex; align-items: center; gap: 8px;
  }
  .perf-section-sub {
    font-size: 12px; color: var(--w-text-dim); font-weight: 400;
  }

  /* ── Form fields ────────────────────────────────────────────── */
  .perf-label {
    display: block; font-size: 11px; color: var(--w-text-dim);
    text-transform: uppercase; letter-spacing: .04em; margin-bottom: 6px;
    font-weight: 500;
  }
  .perf-input, .perf-select, .perf-textarea {
    width: 100%; padding: 10px 12px;
    background: var(--w-panel-2);
    border: 1px solid var(--w-border);
    border-radius: 8px; color: var(--w-text);
    font-size: 13px; font-family: inherit;
    transition: border-color .15s;
  }
  .perf-input:focus, .perf-select:focus, .perf-textarea:focus {
    outline: none; border-color: rgba(99,102,241,.5);
  }
  .perf-input[readonly] {
    background: rgba(34,197,94,.06);
    border-color: rgba(34,197,94,.25);
    color: #4ade80;
    cursor: not-allowed;
    text-align: center; font-weight: 500;
  }
  .perf-textarea { min-height: 80px; resize: vertical; }
  .perf-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
  .perf-grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
  .perf-grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
  @media (max-width: 700px) {
    .perf-grid-2, .perf-grid-3, .perf-grid-4 { grid-template-columns: 1fr; }
  }

  /* ── Metric tiles (compact stats) ───────────────────────────── */
  .perf-metric {
    background: var(--w-panel-2);
    border: 1px solid var(--w-border);
    border-radius: 8px; padding: 12px 14px;
  }
  .perf-metric-label {
    display: flex; justify-content: space-between; align-items: center;
    font-size: 10px; color: var(--w-text-dim);
    text-transform: uppercase; letter-spacing: .04em; margin-bottom: 6px;
  }
  .perf-metric-auto { color: #4ade80; font-size: 10px; }
  .perf-metric-value {
    font-size: 22px; font-weight: 500; color: var(--w-text);
    line-height: 1.1;
  }
  .perf-metric-value.is-auto { color: #4ade80; }
  .perf-metric-hint {
    font-size: 10px; color: var(--w-text-mute); margin-top: 4px;
  }

  /* ── Upload chips (compact buttons) ─────────────────────────── */
  .perf-upload-bar {
    display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 14px;
  }
  .perf-upload-chip {
    flex: 1; min-width: 140px;
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    padding: 9px 14px;
    background: rgba(99,102,241,.10);
    border: 1px dashed rgba(99,102,241,.35);
    border-radius: 8px;
    color: #a5b4fc; font-size: 12px; font-weight: 500;
    cursor: pointer; transition: all .15s;
  }
  .perf-upload-chip:hover {
    background: rgba(99,102,241,.18);
    border-style: solid;
  }

  /* ── Doc cards (single-line rows) ───────────────────────────── */
  .perf-doc-list { display: flex; flex-direction: column; gap: 6px; }
  .perf-doc {
    display: flex; align-items: center; gap: 12px;
    padding: 10px 14px;
    background: var(--w-panel-2);
    border: 1px solid var(--w-border);
    border-radius: 8px;
    transition: border-color .15s;
  }
  .perf-doc:hover { border-color: var(--w-border-hi); }
  .perf-doc.is-rejected {
    border-color: rgba(239,68,68,.35);
    background: rgba(239,68,68,.04);
  }
  .perf-doc-icon {
    font-size: 18px; flex-shrink: 0;
    width: 28px; text-align: center;
  }
  .perf-doc-meta { flex: 1; min-width: 0; }
  .perf-doc-name {
    font-size: 13px; font-weight: 500; color: var(--w-text);
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .perf-doc-info {
    font-size: 11px; color: var(--w-text-dim); margin-top: 2px;
  }
  .perf-doc.is-rejected .perf-doc-info { color: #fca5a5; }
  .perf-badge {
    font-size: 10px; font-weight: 500;
    padding: 3px 8px; border-radius: 10px;
    white-space: nowrap;
  }
  .perf-badge.ok    { background: rgba(34,197,94,.15);  color: #4ade80; border: 1px solid rgba(34,197,94,.3); }
  .perf-badge.info  { background: rgba(59,130,246,.15); color: #60a5fa; border: 1px solid rgba(59,130,246,.3); }
  .perf-badge.warn  { background: rgba(234,179,8,.15);  color: #facc15; border: 1px solid rgba(234,179,8,.3); }
  .perf-badge.dang  { background: rgba(239,68,68,.15);  color: #fca5a5; border: 1px solid rgba(239,68,68,.3); }
  .perf-badge.muted { background: rgba(148,163,184,.12); color: var(--w-text-dim); border: 1px solid var(--w-border); }
  .perf-icon-btn {
    background: transparent; border: 1px solid var(--w-border);
    color: var(--w-text-dim); border-radius: 6px;
    width: 30px; height: 30px;
    display: inline-flex; align-items: center; justify-content: center;
    cursor: pointer; transition: all .15s; font-size: 13px;
  }
  .perf-icon-btn:hover { border-color: var(--w-border-hi); color: var(--w-text); }
  .perf-icon-btn.danger:hover { border-color: rgba(239,68,68,.5); color: #fca5a5; }

  /* ── Enrollments list ──────────────────────────────────────── */
  .perf-enroll-divider {
    margin: 20px 0 12px; padding-top: 14px;
    border-top: 1px dashed var(--w-border);
    display: flex; justify-content: space-between; align-items: center;
  }
  .perf-enroll-divider h4 {
    margin: 0; font-size: 13px; font-weight: 500; color: var(--w-text);
    display: flex; align-items: center; gap: 6px;
  }
  .perf-enroll-tier-legend {
    display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 12px;
  }
  .perf-enroll-tier-legend > span {
    font-size: 10px; padding: 2px 7px; border-radius: 8px;
    background: var(--w-panel-2); border: 1px solid var(--w-border);
    color: var(--w-text-dim);
  }

  /* ── Footer (Back / Next / Submit) ──────────────────────────── */
  .perf-footer {
    display: flex; justify-content: space-between; align-items: center;
    margin-top: 20px;
    padding-top: 16px;
    border-top: 1px solid var(--w-border);
  }
  .perf-btn {
    padding: 10px 20px;
    background: var(--w-panel);
    border: 1px solid var(--w-border);
    border-radius: 8px;
    color: var(--w-text); font-size: 13px; font-weight: 500;
    cursor: pointer; transition: all .15s;
    display: inline-flex; align-items: center; gap: 6px;
  }
  .perf-btn:hover { border-color: var(--w-border-hi); }
  .perf-btn.primary {
    background: var(--w-accent); border-color: var(--w-accent); color: white;
  }
  .perf-btn.primary:hover { background: #4f46e5; }
  .perf-btn.success {
    background: var(--w-success); border-color: var(--w-success); color: white;
  }
  .perf-btn.success:hover { background: #16a34a; }
  .perf-btn.ghost { background: transparent; }
  .perf-btn:disabled { opacity: .4; cursor: not-allowed; }

  /* ── Sticky right side panel ────────────────────────────────── */
  .perf-side {
    position: sticky; top: 24px;
    background: var(--w-panel);
    border: 1px solid var(--w-border);
    border-radius: var(--w-radius);
    padding: 18px;
  }
  .perf-side h3 {
    margin: 0 0 12px;
    font-size: 13px; font-weight: 500; color: var(--w-text);
    display: flex; align-items: center; gap: 6px;
  }
  .perf-side-empty {
    font-size: 12px; color: var(--w-text-mute);
    padding: 16px 0; text-align: center;
  }
  .perf-side-risk {
    padding: 16px 14px;
    background: var(--w-panel-2); border-radius: 8px;
    text-align: center; margin-bottom: 14px;
  }
  .perf-side-risk-value {
    font-size: 28px; font-weight: 500; margin: 4px 0;
  }
  .perf-side-risk-label {
    font-size: 11px; color: var(--w-text-dim);
    text-transform: uppercase; letter-spacing: .04em;
  }
  .perf-side-breakdown { font-size: 12px; color: var(--w-text-dim); }
  .perf-side-breakdown > div {
    display: flex; justify-content: space-between;
    padding: 5px 0; border-bottom: 1px dashed var(--w-border);
  }
  .perf-side-breakdown > div:last-child { border-bottom: none; }
  .perf-side-breakdown strong { color: var(--w-text); font-weight: 500; }

  /* ── Modal (for enrollments) ────────────────────────────────── */
  .perf-modal-overlay {
    display: none; position: fixed; inset: 0;
    background: rgba(0,0,0,.7); z-index: 9999;
    align-items: center; justify-content: center;
  }
  .perf-modal-overlay.show { display: flex; }
  .perf-modal {
    background: var(--w-panel); border: 1px solid var(--w-border-hi);
    border-radius: 12px; padding: 24px;
    width: 90%; max-width: 480px;
  }
  .perf-modal h3 { margin: 0 0 18px; font-size: 16px; color: var(--w-text); }

  /* ── Checkbox ───────────────────────────────────────────────── */
  .perf-checkbox-row {
    display: flex; align-items: center; gap: 10px;
    padding: 12px 14px;
    background: var(--w-panel-2);
    border: 1px solid var(--w-border);
    border-radius: 8px;
    cursor: pointer; transition: all .15s;
    margin-bottom: 14px;
  }
  .perf-checkbox-row:hover { border-color: var(--w-border-hi); }
  .perf-checkbox-row.checked {
    background: rgba(234,179,8,.06);
    border-color: rgba(234,179,8,.35);
  }
  .perf-checkbox-row input { margin: 0; cursor: pointer; }
  .perf-checkbox-row span { font-size: 13px; color: var(--w-text); }
</style>

<div class="perf-wizard">
  <!-- ═══ MAIN COLUMN ═══════════════════════════════════════════ -->
  <div>
    <!-- Header -->
    <div class="perf-head">
      <h1>📊 My Performance</h1>
      <div class="perf-head-meta">
        Assessment <strong>#{{ assessment.id if assessment else '—' }}</strong>
        &middot; {{ assessment.created_at.strftime('%b %d, %Y') if assessment and assessment.created_at else '' }}
      </div>
    </div>

    <!-- Step progress -->
    <div class="perf-steps" id="perf-steps">
      <button type="button" class="perf-step active" data-step="1">
        <div class="perf-step-num"><span class="perf-step-pill">1</span> Step 1</div>
        <div class="perf-step-title">Tasks</div>
      </button>
      <button type="button" class="perf-step" data-step="2">
        <div class="perf-step-num"><span class="perf-step-pill">2</span> Step 2</div>
        <div class="perf-step-title">Skills</div>
      </button>
      <button type="button" class="perf-step" data-step="3">
        <div class="perf-step-num"><span class="perf-step-pill">3</span> Step 3</div>
        <div class="perf-step-title">Evidence</div>
      </button>
      <button type="button" class="perf-step" data-step="4">
        <div class="perf-step-num"><span class="perf-step-pill">4</span> Step 4</div>
        <div class="perf-step-title">Wellbeing</div>
      </button>
      <button type="button" class="perf-step" data-step="5">
        <div class="perf-step-num"><span class="perf-step-pill">5</span> Step 5</div>
        <div class="perf-step-title">Reflections</div>
      </button>
    </div>

    <form id="perf-form" method="POST" action="{{ url_for('submit_performance', assessment_id=assessment.id) if assessment else '#' }}">

      <!-- ════════════ STEP 1: TASKS ═══════════════════════════ -->
      <div class="perf-panel show" data-panel="1">
        <div class="perf-section">
          <h3 class="perf-section-title">📋 Tasks this period</h3>
          <div class="perf-grid-3">
            <div>
              <label class="perf-label" for="tasks_assigned">Tasks assigned</label>
              <input class="perf-input" type="number" id="tasks_assigned" name="tasks_assigned" value="{{ form.tasks_assigned or 0 }}" min="0">
            </div>
            <div>
              <label class="perf-label" for="tasks_completed">Tasks completed</label>
              <input class="perf-input" type="number" id="tasks_completed" name="tasks_completed" value="{{ form.tasks_completed or 0 }}" min="0">
            </div>
            <div>
              <label class="perf-label">Completion rate <span class="perf-metric-auto">🤖 auto</span></label>
              <input class="perf-input" type="text" id="completion_rate" name="completion_rate" value="0%" readonly>
            </div>
          </div>
        </div>
      </div>

      <!-- ════════════ STEP 2: SKILLS ══════════════════════════ -->
      <div class="perf-panel" data-panel="2">
        <div class="perf-section">
          <h3 class="perf-section-title">
            🎓 Skills &amp; Training
            <span class="perf-section-sub">— synced from documents and enrollments in Step 3</span>
          </h3>
          <div class="perf-grid-4">
            <div class="perf-metric">
              <div class="perf-metric-label">Certs <span class="perf-metric-auto">🤖</span></div>
              <div class="perf-metric-value is-auto" id="m-certs">{{ form.certifications_count or 0 }}</div>
            </div>
            <div class="perf-metric">
              <div class="perf-metric-label">Courses <span class="perf-metric-auto">🤖</span></div>
              <div class="perf-metric-value is-auto" id="m-courses">{{ form.courses_completed or 0 }}</div>
            </div>
            <div class="perf-metric">
              <div class="perf-metric-label">Train. hrs <span class="perf-metric-auto">🤖</span></div>
              <div class="perf-metric-value is-auto" id="m-hours">{{ form.training_hours or 0 }}</div>
            </div>
            <div class="perf-metric">
              <div class="perf-metric-label">Skills score <span class="perf-metric-auto">🤖</span></div>
              <div class="perf-metric-value is-auto" id="m-skills">{{ form.skills_score or '3.0' }}</div>
              <div class="perf-metric-hint" id="m-skills-breakdown">base 3.0 — no evidence yet</div>
            </div>
          </div>
          <!-- Hidden inputs for backend submission -->
          <input type="hidden" name="certifications_count" id="h-certs" value="{{ form.certifications_count or 0 }}">
          <input type="hidden" name="courses_completed"     id="h-courses" value="{{ form.courses_completed or 0 }}">
          <input type="hidden" name="training_hours"        id="h-hours" value="{{ form.training_hours or 0 }}">
          <input type="hidden" name="skills_score"          id="h-skills" value="{{ form.skills_score or 3.0 }}">
        </div>
      </div>

      <!-- ════════════ STEP 3: EVIDENCE ════════════════════════ -->
      <div class="perf-panel" data-panel="3">
        <div class="perf-section">
          <h3 class="perf-section-title">
            📎 Supporting documents
            <span class="perf-section-sub">— AI auto-detects type and updates Skills metrics</span>
          </h3>

          <label class="perf-checkbox-row" id="no-docs-row">
            <input type="checkbox" id="no_supporting_docs" name="no_supporting_docs">
            <span>I don't have supporting documents or declared activities for this period</span>
          </label>

          <div id="docs-content" style="display: block;">
            <div class="perf-upload-bar">
              <label class="perf-upload-chip">
                <span>📋 Performance</span>
                <input type="file" hidden class="perf-upload-input" data-cat="performance" accept=".pdf,.png,.jpg,.jpeg,.doc,.docx,.txt">
              </label>
              <label class="perf-upload-chip">
                <span>🎓 Training</span>
                <input type="file" hidden class="perf-upload-input" data-cat="training" accept=".pdf,.png,.jpg,.jpeg,.doc,.docx,.txt">
              </label>
              <label class="perf-upload-chip">
                <span>🏆 Award</span>
                <input type="file" hidden class="perf-upload-input" data-cat="award" accept=".pdf,.png,.jpg,.jpeg,.doc,.docx,.txt">
              </label>
              <label class="perf-upload-chip">
                <span>📊 Other</span>
                <input type="file" hidden class="perf-upload-input" data-cat="other" accept=".pdf,.png,.jpg,.jpeg,.doc,.docx,.txt">
              </label>
            </div>

            <div class="perf-doc-list" id="docs-list">
              <!-- Server-rendered docs go here on page load -->
              {% if documents %}
                {% for d in documents %}
                <div class="perf-doc" data-doc-id="{{ d.id }}">
                  <span class="perf-doc-icon">📄</span>
                  <div class="perf-doc-meta">
                    <div class="perf-doc-name">{{ d.file_name }}</div>
                    <div class="perf-doc-info">{{ d.doc_type or 'document' }}{% if d.file_size %} · {{ (d.file_size / 1024) | round(1) }} KB{% endif %}</div>
                  </div>
                  <span class="perf-badge muted">Pending</span>
                  <a class="perf-icon-btn" href="{{ url_for('download_assessment_doc', assessment_id=assessment.id, doc_id=d.id) if assessment else '#' }}" title="Download">⬇</a>
                  <button type="button" class="perf-icon-btn danger" data-action="delete-doc" data-doc-id="{{ d.id }}" title="Delete">🗑</button>
                </div>
                {% endfor %}
              {% else %}
                <div id="docs-empty" style="text-align:center;padding:20px;color:var(--w-text-mute);font-size:12px;">
                  No documents yet — click a category above to upload.
                </div>
              {% endif %}
            </div>

            <!-- Course Enrollments -->
            <div class="perf-enroll-divider">
              <h4>📚 Course enrollments <span style="font-weight:400;color:var(--w-text-mute);font-size:11px;">— no certificate? declare it here</span></h4>
              <button type="button" class="perf-btn" id="btn-add-enrollment" style="font-size:12px;padding:6px 12px;">+ Add</button>
            </div>
            <div class="perf-enroll-tier-legend">
              <span>🔵 Enrolled · 30%</span>
              <span>🟡 In progress · 40%</span>
              <span>🟢 Completed · 50%</span>
              <span>✅ HoD verified · +35%</span>
            </div>
            <div class="perf-doc-list" id="enrollments-list">
              <div id="enroll-empty" style="text-align:center;padding:20px;color:var(--w-text-mute);font-size:12px;">
                No enrollments yet.
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- ════════════ STEP 4: WELLBEING ═══════════════════════ -->
      <div class="perf-panel" data-panel="4">
        <div class="perf-section">
          <h3 class="perf-section-title">🎯 Quick wellbeing</h3>
          <div class="perf-grid-2">
            <div>
              <label class="perf-label" for="job_satisfaction">Job satisfaction (1–5)</label>
              <select class="perf-select" id="job_satisfaction" name="job_satisfaction">
                <option value="">— Skip (use 20Q avg) —</option>
                {% for i in range(1,6) %}
                <option value="{{ i }}" {% if form.job_satisfaction == i %}selected{% endif %}>{{ i }}</option>
                {% endfor %}
              </select>
            </div>
            <div>
              <label class="perf-label" for="weekly_overtime">Weekly overtime hours</label>
              <input class="perf-input" type="number" id="weekly_overtime" name="weekly_overtime" value="{{ form.weekly_overtime or 0 }}" min="0">
            </div>
          </div>
        </div>
      </div>

      <!-- ════════════ STEP 5: REFLECTIONS ═════════════════════ -->
      <div class="perf-panel" data-panel="5">
        <div class="perf-section">
          <h3 class="perf-section-title">💭 Your reflections</h3>
          <div class="perf-grid-3">
            <div>
              <label class="perf-label" for="achievements">Achievements</label>
              <textarea class="perf-textarea" id="achievements" name="achievements" placeholder="What are you most proud of?">{{ form.achievements or '' }}</textarea>
            </div>
            <div>
              <label class="perf-label" for="challenges">Challenges faced</label>
              <textarea class="perf-textarea" id="challenges" name="challenges" placeholder="What obstacles did you face?">{{ form.challenges or '' }}</textarea>
            </div>
            <div>
              <label class="perf-label" for="growth_goals">Growth goals</label>
              <textarea class="perf-textarea" id="growth_goals" name="growth_goals" placeholder="Where do you want to grow?">{{ form.growth_goals or '' }}</textarea>
            </div>
          </div>
        </div>
      </div>

      <!-- ════════════ FOOTER (back / next / submit) ═══════════ -->
      <div class="perf-footer">
        <div>
          <button type="button" class="perf-btn ghost" id="btn-back">← Back</button>
          <button type="button" class="perf-btn ghost" onclick="history.back()">Cancel</button>
        </div>
        <div style="display:flex;gap:10px;">
          <button type="submit" class="perf-btn" name="save_draft" value="1" formnovalidate>💾 Save draft</button>
          <button type="button" class="perf-btn primary" id="btn-next">Next →</button>
          <button type="submit" class="perf-btn success" id="btn-submit" style="display:none;">✓ Submit performance</button>
        </div>
      </div>

    </form>
  </div>

  <!-- ═══ STICKY RIGHT SIDEBAR — ML PREVIEW ═════════════════════ -->
  <aside class="perf-side" id="perf-side">
    <h3>🧠 ML triangulation</h3>

    <div class="perf-side-risk">
      <div class="perf-side-risk-label">Estimated risk</div>
      <div class="perf-side-risk-value" id="risk-value" style="color: var(--w-text-mute);">—</div>
      <div style="font-size:11px;color:var(--w-text-mute);" id="risk-conf">Fill more steps to estimate</div>
    </div>

    <div class="perf-side-breakdown" id="risk-breakdown">
      <div><span>Step 1 — Tasks</span><strong id="b-step1">pending</strong></div>
      <div><span>Step 2 — Skills</span><strong id="b-step2">auto</strong></div>
      <div><span>Step 3 — Evidence</span><strong id="b-step3">0 docs</strong></div>
      <div><span>Step 4 — Wellbeing</span><strong id="b-step4">pending</strong></div>
      <div><span>Step 5 — Reflections</span><strong id="b-step5">pending</strong></div>
    </div>

    <div style="margin-top:14px;padding-top:14px;border-top:1px solid var(--w-border);font-size:11px;color:var(--w-text-mute);text-align:center;">
      ℹ Preview only. Final score includes HoD review.
    </div>
  </aside>
</div>

<!-- ═══════════════════════════════════════════════════════════════ -->
<!-- ENROLLMENT MODAL                                                -->
<!-- ═══════════════════════════════════════════════════════════════ -->
<div class="perf-modal-overlay" id="enrollment-modal">
  <div class="perf-modal">
    <h3>📚 Add course enrollment</h3>
    <div style="display:flex;flex-direction:column;gap:12px;">
      <div>
        <label class="perf-label">Course name *</label>
        <input class="perf-input" type="text" id="enroll-name" placeholder="e.g., Machine Learning Specialization">
      </div>
      <div class="perf-grid-2">
        <div>
          <label class="perf-label">Provider</label>
          <input class="perf-input" type="text" id="enroll-provider" placeholder="Coursera, Udemy, edX…">
        </div>
        <div>
          <label class="perf-label">Hours</label>
          <input class="perf-input" type="number" id="enroll-hours" placeholder="0" min="0">
        </div>
      </div>
      <div>
        <label class="perf-label">Status *</label>
        <select class="perf-select" id="enroll-status">
          <option value="enrolled">🔵 Enrolled (just registered)</option>
          <option value="in_progress">🟡 In progress (50%+ done)</option>
          <option value="completed_no_cert">🟢 Completed (no certificate)</option>
          <option value="completed">✅ Completed (with proof)</option>
        </select>
      </div>
      <div>
        <label class="perf-label">Enrollment URL (optional)</label>
        <input class="perf-input" type="url" id="enroll-url" placeholder="https://…">
      </div>
      <div>
        <label class="perf-label">Expected completion (optional)</label>
        <input class="perf-input" type="date" id="enroll-expected">
      </div>
    </div>
    <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:18px;">
      <button type="button" class="perf-btn ghost" id="enroll-cancel">Cancel</button>
      <button type="button" class="perf-btn primary" id="enroll-save">Add enrollment</button>
    </div>
  </div>
</div>

<script>
/* ═════════════════════════════════════════════════════════════════
   ChurnSense V4 — Wizard Logic
   ═════════════════════════════════════════════════════════════════ */
(function() {
  const ASSESSMENT_ID = {{ assessment.id if assessment else 'null' }};
  if (!ASSESSMENT_ID) return;

  /* ── Step navigation ─────────────────────────────────────── */
  let currentStep = 1;
  const totalSteps = 5;

  function showStep(n) {
    currentStep = Math.max(1, Math.min(totalSteps, n));
    document.querySelectorAll('.perf-panel').forEach(p => {
      p.classList.toggle('show', parseInt(p.dataset.panel) === currentStep);
    });
    document.querySelectorAll('.perf-step').forEach(s => {
      const sn = parseInt(s.dataset.step);
      s.classList.toggle('active', sn === currentStep);
      s.classList.toggle('done', sn < currentStep);
    });
    document.getElementById('btn-back').style.display = currentStep === 1 ? 'none' : '';
    document.getElementById('btn-next').style.display = currentStep === totalSteps ? 'none' : '';
    document.getElementById('btn-submit').style.display = currentStep === totalSteps ? '' : 'none';
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  document.getElementById('btn-next').addEventListener('click', () => showStep(currentStep + 1));
  document.getElementById('btn-back').addEventListener('click', () => showStep(currentStep - 1));
  document.querySelectorAll('.perf-step').forEach(s => {
    s.addEventListener('click', () => showStep(parseInt(s.dataset.step)));
  });

  /* ── Step 1: completion rate auto-calc ───────────────────── */
  function recalcCompletion() {
    const a = parseInt(document.getElementById('tasks_assigned').value) || 0;
    const c = parseInt(document.getElementById('tasks_completed').value) || 0;
    const pct = a > 0 ? Math.round((c / a) * 100) : 0;
    const el = document.getElementById('completion_rate');
    el.value = pct + '%';
    el.style.color = pct >= 80 ? '#4ade80' : pct >= 50 ? '#facc15' : '#fca5a5';
    document.getElementById('b-step1').textContent = pct + '% completion';
  }
  document.getElementById('tasks_assigned').addEventListener('input', recalcCompletion);
  document.getElementById('tasks_completed').addEventListener('input', recalcCompletion);
  recalcCompletion();

  /* ── Skills sync (Step 2) ───────────────────────────────── */
  async function syncSkills() {
    try {
      const r = await fetch(`/api/skills/compute/${ASSESSMENT_ID}`, { credentials: 'same-origin' });
      if (!r.ok) return;
      const data = await r.json();
      const setMetric = (id, hid, val) => {
        const m = document.getElementById(id), h = document.getElementById(hid);
        if (m && val !== undefined) m.textContent = val;
        if (h && val !== undefined) h.value = val;
      };
      setMetric('m-certs',   'h-certs',   data.certs);
      setMetric('m-courses', 'h-courses', data.courses);
      setMetric('m-hours',   'h-hours',   data.training_hours);
      if (data.skills_score !== undefined) {
        const v = Number(data.skills_score).toFixed(1);
        document.getElementById('m-skills').textContent = v;
        document.getElementById('h-skills').value = v;
      }
      if (data.breakdown) {
        const b = data.breakdown;
        const parts = [];
        if (b.base) parts.push(`base ${b.base}`);
        if (b.cert_boost)    parts.push(`+${b.cert_boost.toFixed(2)} certs`);
        if (b.course_boost)  parts.push(`+${b.course_boost.toFixed(2)} courses`);
        if (b.award_boost)   parts.push(`+${b.award_boost.toFixed(2)} awards`);
        if (b.declared_boost)parts.push(`+${b.declared_boost.toFixed(2)} declared`);
        document.getElementById('m-skills-breakdown').textContent = parts.join(' · ') || 'base 3.0 — no evidence yet';
      }
      document.getElementById('b-step2').textContent = `${data.skills_score || '3.0'} score`;
    } catch (e) { console.error('[skills]', e); }
  }
  window.refreshSkillsScore = syncSkills;

  /* ── Step 3: Document rendering ─────────────────────────── */
  const DOC_TYPE_ICONS = {
    certificate: '🎓', training: '🎓', course: '🎓',
    performance_review: '📋', performance: '📋', kpi: '📋',
    award: '🏆', recognition: '🏆',
    publication: '📊', research: '📊',
    rejected: '⚠️',
    other: '📄', '': '📄',
  };

  function renderDoc(d) {
    const isRejected = (d.detected_type && d.detected_type.toLowerCase().startsWith('rejected'))
                     || (d.ai_summary && d.ai_summary.toLowerCase().includes('rejected'))
                     || (d.type_matches_claim === 0 && d.detected_type && ['medical','identification','finance'].some(k => (d.ai_summary || d.detected_type || '').toLowerCase().includes(k)));
    const detected = (d.detected_type || '').toLowerCase();
    const icon = isRejected ? '⚠️' : (DOC_TYPE_ICONS[detected] || '📄');
    const sizeKb = d.file_size ? (d.file_size / 1024).toFixed(1) + ' KB' : '';
    let badge = '<span class="perf-badge muted">Pending</span>';
    let info = (d.detected_type || d.doc_type || 'document') + (sizeKb ? ' · ' + sizeKb : '');

    if (isRejected) {
      badge = '<span class="perf-badge dang">Not counted</span>';
      info = d.ai_summary || 'Rejected — does not match an accepted category';
    } else if (d.ai_analyzed_at && d.detected_type) {
      const conf = d.ai_confidence ? Math.round(d.ai_confidence * 100) + '%' : '';
      if (d.type_matches_claim === 1) {
        badge = `<span class="perf-badge ok">Verified ${conf}</span>`;
      } else {
        badge = `<span class="perf-badge info">Detected: ${d.detected_type}</span>`;
      }
    }

    return `
      <div class="perf-doc ${isRejected ? 'is-rejected' : ''}" data-doc-id="${d.id}">
        <span class="perf-doc-icon">${icon}</span>
        <div class="perf-doc-meta">
          <div class="perf-doc-name">${escapeHtml(d.file_name)}</div>
          <div class="perf-doc-info">${escapeHtml(info)}</div>
        </div>
        ${badge}
        <a class="perf-icon-btn" href="/download-assessment-doc/${ASSESSMENT_ID}/${d.id}" title="Download">⬇</a>
        <button type="button" class="perf-icon-btn danger" data-action="delete-doc" data-doc-id="${d.id}" title="Delete">🗑</button>
      </div>
    `;
  }

  function escapeHtml(s) {
    if (s == null) return '';
    return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  }

  async function loadDocs() {
    try {
      const r = await fetch(`/api/doc-analysis-status/${ASSESSMENT_ID}`, { credentials: 'same-origin' });
      if (!r.ok) return;
      const data = await r.json();
      const docs = data.documents || [];
      const list = document.getElementById('docs-list');
      if (!list) return;
      if (docs.length === 0) {
        list.innerHTML = '<div id="docs-empty" style="text-align:center;padding:20px;color:var(--w-text-mute);font-size:12px;">No documents yet — click a category above to upload.</div>';
      } else {
        list.innerHTML = docs.map(renderDoc).join('');
        attachDocHandlers();
      }
      document.getElementById('b-step3').textContent = docs.length + ' doc' + (docs.length === 1 ? '' : 's');
    } catch (e) { console.error('[docs]', e); }
  }

  function attachDocHandlers() {
    document.querySelectorAll('[data-action="delete-doc"]').forEach(btn => {
      btn.addEventListener('click', async () => {
        if (!confirm('Delete this document?')) return;
        const id = btn.dataset.docId;
        try {
          const r = await fetch(`/delete-assessment-doc/${ASSESSMENT_ID}/${id}`, {
            method: 'POST', credentials: 'same-origin'
          });
          if (r.ok) { await loadDocs(); syncSkills(); }
        } catch (e) { console.error(e); }
      });
    });
  }

  /* ── Upload ────────────────────────────────────────────── */
  document.querySelectorAll('.perf-upload-input').forEach(inp => {
    inp.addEventListener('change', async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const cat = inp.dataset.cat;
      const docTypeMap = { performance: 'performance_review', training: 'certificate', award: 'award', other: 'other' };
      const fd = new FormData();
      fd.append('file', file);
      fd.append('doc_type', docTypeMap[cat] || 'other');
      try {
        const r = await fetch(`/upload-assessment-doc/${ASSESSMENT_ID}`, {
          method: 'POST', body: fd, credentials: 'same-origin',
          headers: { 'X-Requested-With': 'XMLHttpRequest' }
        });
        e.target.value = '';
        if (r.ok) {
          await loadDocs();
          syncSkills();
          setTimeout(() => { loadDocs(); syncSkills(); }, 3000);
        } else {
          alert('Upload failed (HTTP ' + r.status + ')');
        }
      } catch (err) {
        alert('Upload error: ' + err.message);
      }
    });
  });

  /* ── Enrollments ────────────────────────────────────────── */
  const STATUS_META = {
    enrolled:          { icon: '🔵', label: 'Enrolled',          klass: 'info' },
    in_progress:       { icon: '🟡', label: 'In progress',       klass: 'warn' },
    completed_no_cert: { icon: '🟢', label: 'Completed (no cert)', klass: 'ok' },
    completed:         { icon: '✅', label: 'Completed',          klass: 'ok' },
  };
  const NEXT = { enrolled: 'in_progress', in_progress: 'completed_no_cert', completed_no_cert: null, completed: null };

  function renderEnroll(it) {
    const meta = STATUS_META[it.status] || STATUS_META.completed;
    const next = NEXT[it.status];
    const verified = it.is_verified
      ? '<span class="perf-badge ok" title="HoD verified">✅ Verified</span>'
      : '';
    return `
      <div class="perf-doc" data-enroll-id="${it.id}">
        <span class="perf-doc-icon">${meta.icon}</span>
        <div class="perf-doc-meta">
          <div class="perf-doc-name">${escapeHtml(it.activity_name)}</div>
          <div class="perf-doc-info">${escapeHtml((it.provider ? it.provider + ' · ' : '') + (it.hours ? it.hours + 'h · ' : '') + (it.expected_completion ? 'expected ' + it.expected_completion : ''))}</div>
        </div>
        <span class="perf-badge ${meta.klass}">${meta.label}</span>
        ${verified}
        ${next ? `<button type="button" class="perf-icon-btn" data-action="promote-enroll" data-id="${it.id}" data-next="${next}" title="Promote">⬆</button>` : ''}
        <button type="button" class="perf-icon-btn danger" data-action="delete-enroll" data-id="${it.id}" title="Delete">🗑</button>
      </div>
    `;
  }

  async function loadEnrollments() {
    try {
      const r = await fetch(`/api/enrollments/${ASSESSMENT_ID}`, { credentials: 'same-origin' });
      if (!r.ok) return;
      const data = await r.json();
      const list = document.getElementById('enrollments-list');
      const items = data.items || [];
      if (items.length === 0) {
        list.innerHTML = '<div id="enroll-empty" style="text-align:center;padding:20px;color:var(--w-text-mute);font-size:12px;">No enrollments yet.</div>';
      } else {
        list.innerHTML = items.map(renderEnroll).join('');
        attachEnrollHandlers();
      }
    } catch (e) { console.error('[enroll]', e); }
  }

  function attachEnrollHandlers() {
    document.querySelectorAll('[data-action="promote-enroll"]').forEach(b => {
      b.addEventListener('click', async () => {
        const id = b.dataset.id, next = b.dataset.next;
        if (!confirm(`Promote to "${STATUS_META[next].label}"?`)) return;
        const r = await fetch(`/api/enrollments/${ASSESSMENT_ID}/${id}`, {
          method: 'PATCH', headers: {'Content-Type':'application/json'},
          credentials: 'same-origin', body: JSON.stringify({status: next})
        });
        if (r.ok) { await loadEnrollments(); syncSkills(); }
      });
    });
    document.querySelectorAll('[data-action="delete-enroll"]').forEach(b => {
      b.addEventListener('click', async () => {
        if (!confirm('Delete this enrollment?')) return;
        const r = await fetch(`/api/enrollments/${ASSESSMENT_ID}/${b.dataset.id}`, {
          method: 'DELETE', credentials: 'same-origin'
        });
        if (r.ok) { await loadEnrollments(); syncSkills(); }
      });
    });
  }

  document.getElementById('btn-add-enrollment').addEventListener('click', () => {
    document.getElementById('enrollment-modal').classList.add('show');
    document.getElementById('enroll-name').focus();
  });
  document.getElementById('enroll-cancel').addEventListener('click', closeEnrollModal);
  document.getElementById('enrollment-modal').addEventListener('click', (e) => {
    if (e.target.id === 'enrollment-modal') closeEnrollModal();
  });
  function closeEnrollModal() {
    document.getElementById('enrollment-modal').classList.remove('show');
    ['enroll-name','enroll-provider','enroll-hours','enroll-url','enroll-expected'].forEach(id => { document.getElementById(id).value = ''; });
    document.getElementById('enroll-status').value = 'enrolled';
  }
  document.getElementById('enroll-save').addEventListener('click', async () => {
    const name = document.getElementById('enroll-name').value.trim();
    if (!name) { alert('Please enter the course name.'); return; }
    const payload = {
      activity_name: name,
      provider: document.getElementById('enroll-provider').value.trim(),
      hours: parseInt(document.getElementById('enroll-hours').value, 10) || 0,
      status: document.getElementById('enroll-status').value,
      enrollment_url: document.getElementById('enroll-url').value.trim(),
      expected_completion: document.getElementById('enroll-expected').value || null,
      activity_type: 'course',
    };
    const r = await fetch(`/api/enrollments/${ASSESSMENT_ID}`, {
      method: 'POST', headers: {'Content-Type':'application/json'},
      credentials: 'same-origin', body: JSON.stringify(payload)
    });
    const data = await r.json();
    if (!r.ok || !data.success) { alert('Failed: ' + (data.error || 'unknown')); return; }
    closeEnrollModal();
    await loadEnrollments();
    syncSkills();
  });

  /* ── "No docs" checkbox ──────────────────────────────────── */
  document.getElementById('no_supporting_docs').addEventListener('change', (e) => {
    const docsContent = document.getElementById('docs-content');
    const row = document.getElementById('no-docs-row');
    if (e.target.checked) {
      docsContent.style.display = 'none';
      row.classList.add('checked');
    } else {
      docsContent.style.display = 'block';
      row.classList.remove('checked');
    }
  });

  /* ── Initial load ────────────────────────────────────────── */
  loadDocs();
  loadEnrollments();
  syncSkills();

  /* ── Polling for AI analysis completion ──────────────────── */
  let polls = 0;
  const poller = setInterval(() => {
    loadDocs();
    syncSkills();
    if (++polls >= 10) clearInterval(poller);
  }, 5000);
})();
</script>

WIZARD_EOF

echo "✅ Wizard body written ($(wc -l < /tmp/_perf_wizard_body.html) lines)"

# ────────────────────────────────────────────────────────────────────
# Step 4: Assemble final template = header + wizard body + {% endblock %}
# ────────────────────────────────────────────────────────────────────
{
  cat /tmp/_perf_header.html
  cat /tmp/_perf_wizard_body.html
  echo ""
  echo "{% endblock %}"
} > "${TEMPLATE}"

echo "✅ Template assembled"
echo ""

# ────────────────────────────────────────────────────────────────────
# Step 5: Sanity checks
# ────────────────────────────────────────────────────────────────────
echo "🔍 Sanity checks:"
NEW_SIZE=$(wc -l < "${TEMPLATE}")
echo "   New template line count: ${NEW_SIZE}"

CHECKS_OK=0
CHECKS_FAIL=0

check() {
  if grep -q "$1" "${TEMPLATE}"; then
    echo "   ✅ $2"
    CHECKS_OK=$((CHECKS_OK + 1))
  else
    echo "   ❌ $2"
    CHECKS_FAIL=$((CHECKS_FAIL + 1))
  fi
}

check "perf-wizard" "Wizard root container"
check "perf-steps" "Step progress bar"
check 'data-panel="1"' "Step 1 panel"
check 'data-panel="5"' "Step 5 panel"
check "perf-side" "Sticky ML sidebar"
check "loadEnrollments" "Enrollments JS"
check "loadDocs" "Docs auto-render JS"
check "syncSkills" "Skills sync JS"
check "enrollment-modal" "Enrollment modal"
check "no_supporting_docs" "No-docs checkbox"
check "{% endblock %}" "Closing endblock"

echo ""
if [ "${CHECKS_FAIL}" -gt 0 ]; then
  echo "⚠️  ${CHECKS_FAIL} check(s) failed. Backup at: ${BACKUP}"
  echo "   Restore with: cp ${BACKUP} ${TEMPLATE}"
else
  echo "🎉 All ${CHECKS_OK} checks passed."
fi

# ────────────────────────────────────────────────────────────────────
# Step 6: Cleanup temp files
# ────────────────────────────────────────────────────────────────────
rm -f /tmp/_perf_header.html /tmp/_perf_wizard_body.html

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "🎉 DONE. Next steps:"
echo "════════════════════════════════════════════════════════════════"
echo "  1. Kill Flask:    lsof -ti:5002 | xargs kill -9"
echo "  2. Restart:       python3 app.py"
echo "  3. Hard refresh:  Cmd+Shift+R on /my-performance/13"
echo ""
echo "  Rollback if needed:"
echo "    cp ${BACKUP} ${TEMPLATE}"
echo "════════════════════════════════════════════════════════════════"
