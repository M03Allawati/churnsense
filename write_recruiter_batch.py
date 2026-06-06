#!/usr/bin/env python3
"""
ChurnSense V4.5 - Recruiter Templates Batch Writer
Creates: rec_candidates.html, rec_interviews.html, rec_onboarding.html, rec_new_hires.html
"""
import os, shutil
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
TEMPLATES_DIR = "templates/hr_types"

# ─────────────────────────────────────────────────────────
# COMMON CSS (wizard design system - reused across all)
# ─────────────────────────────────────────────────────────
COMMON_CSS = """
:root{
  --w-panel:#0f172a; --w-panel-2:#111c33;
  --w-border:rgba(148,163,184,.15); --w-border-hi:rgba(148,163,184,.30);
  --w-text:#e2e8f0; --w-text-dim:#94a3b8; --w-text-mute:#64748b;
  --w-accent:#22c55e; --w-accent-2:#86efac;
  --w-success:#22c55e; --w-warn:#eab308; --w-danger:#ef4444; --w-info:#3b82f6;
}
.recs-wrap{ max-width:1380px; margin:0 auto; padding:24px 28px 70px; color:var(--w-text); }
.recs-hero{
  background:linear-gradient(135deg, rgba(34,197,94,.14), rgba(59,130,246,.06));
  border:1px solid rgba(34,197,94,.25); border-radius:16px;
  padding:22px 28px; margin-bottom:18px;
  display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:14px;
}
.recs-hero h1{ font-size:22px !important; font-weight:600 !important; margin:0 0 6px !important; color:var(--w-text); display:flex; align-items:center; gap:10px; }
.recs-hero p{ font-size:13px; color:var(--w-text-dim); margin:0; }
.section-title{
  font-size:11px; color:var(--w-text-dim); text-transform:uppercase; letter-spacing:.08em;
  margin:20px 0 12px; font-weight:600; display:flex; align-items:center; gap:8px;
}
.section-title::before{ content:""; width:3px; height:14px; background:var(--w-accent); border-radius:2px; }
.kpi-grid{ display:grid; grid-template-columns:repeat(4, 1fr); gap:14px; margin-bottom:18px; }
@media (max-width:900px){ .kpi-grid{ grid-template-columns:repeat(2, 1fr); } }
.kpi-card{
  background:var(--w-panel); border:1px solid var(--w-border); border-radius:14px;
  padding:18px 20px; position:relative; overflow:hidden;
}
.kpi-card::before{ content:""; position:absolute; left:0; top:0; width:3px; height:100%; background:var(--w-accent); }
.kpi-card.info::before{ background:var(--w-info); }
.kpi-card.warn::before{ background:var(--w-warn); }
.kpi-card.danger::before{ background:var(--w-danger); }
.kpi-label{ font-size:10px; color:var(--w-text-dim); text-transform:uppercase; letter-spacing:.06em; font-weight:600; margin-bottom:8px; }
.kpi-value{ font-size:28px; font-weight:700; color:var(--w-accent-2); line-height:1; }
.kpi-card.info .kpi-value{ color:#93c5fd; }
.kpi-card.warn .kpi-value{ color:#facc15; }
.kpi-card.danger .kpi-value{ color:#fca5a5; }
.kpi-sub{ font-size:11px; color:var(--w-text-mute); margin-top:6px; }
.btn-primary{
  padding:11px 22px; background:linear-gradient(135deg, var(--w-accent), #16a34a);
  color:white; border:none; border-radius:10px; font-size:13px; font-weight:600;
  cursor:pointer; transition:all .15s; display:inline-flex; align-items:center; gap:8px;
}
.btn-primary:hover{ transform:translateY(-1px); box-shadow:0 4px 14px rgba(34,197,94,.4); }
.btn-secondary{
  padding:10px 16px; background:var(--w-panel-2); color:var(--w-text); border:1px solid var(--w-border);
  border-radius:10px; font-size:12px; font-weight:600; cursor:pointer; text-decoration:none; display:inline-flex; align-items:center; gap:6px;
}
.btn-secondary:hover{ border-color:var(--w-border-hi); }
.btn-sm{ padding:6px 12px; border-radius:8px; font-size:11px; font-weight:600; cursor:pointer; border:1px solid transparent; transition:all .15s; }
.btn-sm-info{ background:rgba(59,130,246,.1); color:#93c5fd; border-color:rgba(59,130,246,.3); }
.btn-sm-info:hover{ background:rgba(59,130,246,.2); }
.btn-sm-success{ background:rgba(34,197,94,.1); color:#86efac; border-color:rgba(34,197,94,.3); }
.btn-sm-success:hover{ background:rgba(34,197,94,.2); }
.btn-sm-warn{ background:rgba(234,179,8,.1); color:#fde047; border-color:rgba(234,179,8,.3); }
.btn-sm-warn:hover{ background:rgba(234,179,8,.2); }
.btn-sm-danger{ background:rgba(239,68,68,.1); color:#fca5a5; border-color:rgba(239,68,68,.3); }
.btn-sm-danger:hover{ background:rgba(239,68,68,.2); }
.pill{ display:inline-flex; align-items:center; padding:3px 10px; border-radius:999px; font-size:10px; font-weight:600; text-transform:uppercase; letter-spacing:.04em; }
.pill-success{ background:rgba(34,197,94,.15); color:#86efac; border:1px solid rgba(34,197,94,.3); }
.pill-info{ background:rgba(59,130,246,.15); color:#93c5fd; border:1px solid rgba(59,130,246,.3); }
.pill-warn{ background:rgba(234,179,8,.15); color:#fde047; border:1px solid rgba(234,179,8,.3); }
.pill-danger{ background:rgba(239,68,68,.15); color:#fca5a5; border:1px solid rgba(239,68,68,.3); }
.pill-neutral{ background:rgba(148,163,184,.15); color:#cbd5e1; border:1px solid rgba(148,163,184,.3); }
.empty{ text-align:center; padding:50px 20px; color:var(--w-text-dim); background:var(--w-panel); border:1px dashed var(--w-border); border-radius:12px; }
.empty-icon{ font-size:48px; margin-bottom:12px; opacity:.5; }
.empty-title{ font-size:16px; color:var(--w-text); margin-bottom:6px; }
.empty-msg{ font-size:13px; color:var(--w-text-mute); }
.modal-overlay{ position:fixed; inset:0; background:rgba(0,0,0,.7); backdrop-filter:blur(4px); display:none; align-items:center; justify-content:center; z-index:9999; }
.modal-overlay.show{ display:flex; }
.modal-box{ background:var(--w-panel); border:1px solid var(--w-border-hi); border-radius:16px; width:min(640px, 92vw); max-height:88vh; overflow-y:auto; box-shadow:0 20px 60px rgba(0,0,0,.5); }
.modal-head{ padding:18px 24px; border-bottom:1px solid var(--w-border); display:flex; justify-content:space-between; align-items:center; }
.modal-head h2{ margin:0; font-size:18px; color:var(--w-accent-2); display:flex; align-items:center; gap:10px; }
.modal-close{ background:transparent; border:none; color:var(--w-text-dim); font-size:24px; cursor:pointer; line-height:1; }
.modal-close:hover{ color:var(--w-text); }
.modal-body{ padding:22px 24px; }
.form-group{ margin-bottom:14px; }
.form-group label{ display:block; font-size:11px; color:var(--w-text-dim); text-transform:uppercase; letter-spacing:.06em; font-weight:600; margin-bottom:6px; }
.form-control{ width:100%; padding:11px 13px; background:var(--w-panel-2); border:1px solid var(--w-border); border-radius:8px; color:var(--w-text); font-size:13px; box-sizing:border-box; font-family:inherit; }
.form-control:focus{ outline:none; border-color:var(--w-accent); box-shadow:0 0 0 3px rgba(34,197,94,.15); }
textarea.form-control{ resize:vertical; min-height:80px; }
.form-row-2{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }
@media (max-width:600px){ .form-row-2{ grid-template-columns:1fr; } }
.modal-actions{ display:flex; justify-content:flex-end; gap:10px; margin-top:18px; padding-top:18px; border-top:1px solid var(--w-border); }
.toast-wrap{ position:fixed; bottom:24px; right:24px; z-index:99999; display:flex; flex-direction:column; gap:8px; }
.toast{ background:var(--w-panel); border:1px solid var(--w-border-hi); border-radius:10px; padding:12px 18px; color:var(--w-text); font-size:13px; box-shadow:0 8px 24px rgba(0,0,0,.3); animation:toastIn .3s ease-out; transition:all .3s; }
.toast.success{ border-left:4px solid var(--w-success); }
.toast.error{ border-left:4px solid var(--w-danger); }
.toast.info{ border-left:4px solid var(--w-info); }
@keyframes toastIn { from{ transform:translateX(100%); opacity:0; } to{ transform:translateX(0); opacity:1; } }
"""

COMMON_JS = """
function toast(msg, type){
  type = type || 'info';
  const w = document.getElementById('toastWrap');
  const t = document.createElement('div');
  t.className = 'toast ' + type;
  t.textContent = msg;
  w.appendChild(t);
  setTimeout(function(){ t.style.opacity='0'; t.style.transform='translateX(50%)'; setTimeout(function(){ t.remove(); }, 300); }, 3200);
}
function openModal(id){ document.getElementById(id).classList.add('show'); }
function closeModal(id){ document.getElementById(id).classList.remove('show'); }
document.querySelectorAll('.modal-overlay').forEach(function(m){
  m.addEventListener('click', function(e){ if(e.target===m) m.classList.remove('show'); });
});
async function postForm(url, formId, successMsg){
  const form = document.getElementById(formId);
  const fd = new FormData(form);
  try {
    const r = await fetch(url, { method:'POST', body: fd });
    const j = await r.json();
    if (j.success) { toast('✅ ' + (successMsg || j.message), 'success'); setTimeout(function(){ location.reload(); }, 700); return true; }
    else { toast('❌ ' + (j.message || 'Failed'), 'error'); return false; }
  } catch(err) { toast('❌ ' + err.message, 'error'); return false; }
}
async function postAction(url, confirmMsg){
  if (confirmMsg && !confirm(confirmMsg)) return;
  try {
    const r = await fetch(url, { method:'POST' });
    const j = await r.json();
    if (j.success) { toast('✅ ' + j.message, 'success'); setTimeout(function(){ location.reload(); }, 700); }
    else { toast('❌ ' + (j.message || 'Failed'), 'error'); }
  } catch(err) { toast('❌ ' + err.message, 'error'); }
}
"""

# ═══════════════════════════════════════════════════════
# TEMPLATE 1: rec_candidates.html (Kanban-style stages)
# ═══════════════════════════════════════════════════════
REC_CANDIDATES = """{% extends "base.html" %}
{% block title %}Candidates — ChurnSense{% endblock %}
{% block page_title %}Candidates{% endblock %}

{% block extra_styles %}
""" + COMMON_CSS + """
.kanban{ display:grid; grid-template-columns:repeat(6, minmax(200px, 1fr)); gap:12px; overflow-x:auto; padding-bottom:14px; }
@media (max-width:1100px){ .kanban{ grid-template-columns:repeat(3, minmax(200px, 1fr)); } }
@media (max-width:700px){ .kanban{ grid-template-columns:1fr; } }
.col{ background:var(--w-panel); border:1px solid var(--w-border); border-radius:12px; padding:12px; min-height:300px; }
.col-head{ display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; padding-bottom:8px; border-bottom:1px solid var(--w-border); }
.col-head .name{ font-size:11px; font-weight:600; color:var(--w-text); text-transform:uppercase; letter-spacing:.06em; }
.col-head .count{ font-size:10px; color:var(--w-text-mute); background:var(--w-panel-2); padding:3px 9px; border-radius:999px; }
.col[data-stage="applied"] .col-head{ border-bottom-color:#3b82f6; }
.col[data-stage="screening"] .col-head{ border-bottom-color:#a855f7; }
.col[data-stage="interview"] .col-head{ border-bottom-color:#eab308; }
.col[data-stage="offer"] .col-head{ border-bottom-color:#22c55e; }
.col[data-stage="hired"] .col-head{ border-bottom-color:#10b981; }
.col[data-stage="rejected"] .col-head{ border-bottom-color:#ef4444; }
.cand-card{
  background:var(--w-panel-2); border:1px solid var(--w-border); border-radius:10px;
  padding:10px 12px; margin-bottom:8px; transition:all .15s;
}
.cand-card:hover{ border-color:var(--w-border-hi); transform:translateY(-1px); }
.cand-name{ font-size:13px; color:var(--w-text); font-weight:600; margin-bottom:4px; }
.cand-meta{ font-size:11px; color:var(--w-text-dim); margin-bottom:8px; }
.cand-actions{ display:flex; gap:4px; flex-wrap:wrap; }
.stage-selector{ display:flex; gap:4px; margin-top:6px; flex-wrap:wrap; }
.stage-btn{ font-size:9px; padding:3px 7px; border-radius:6px; background:var(--w-panel); color:var(--w-text-dim); border:1px solid var(--w-border); cursor:pointer; }
.stage-btn:hover{ color:var(--w-text); border-color:var(--w-accent); }
{% endblock %}

{% block content %}
<div class="recs-wrap">
  <div class="recs-hero">
    <div>
      <h1>👥 Candidates Pipeline</h1>
      <p>Track applicants through every stage — from application to hire.</p>
    </div>
    <button class="btn-primary" onclick="openModal('newCandModal')">
      <span style="font-size:16px;">＋</span> Add Candidate
    </button>
  </div>

  {% set total = candidates|length %}
  {% set applied = (by_stage.get('applied',[]))|length %}
  {% set screening = (by_stage.get('screening',[]))|length %}
  {% set interview = (by_stage.get('interview',[]))|length %}
  {% set offer = (by_stage.get('offer',[]))|length %}
  {% set hired = (by_stage.get('hired',[]))|length %}

  <div class="section-title">📊 Pipeline Overview</div>
  <div class="kpi-grid">
    <div class="kpi-card info">
      <div class="kpi-label">📥 Applied</div>
      <div class="kpi-value">{{ applied }}</div>
      <div class="kpi-sub">New applications</div>
    </div>
    <div class="kpi-card warn">
      <div class="kpi-label">🔍 In Progress</div>
      <div class="kpi-value">{{ screening + interview }}</div>
      <div class="kpi-sub">Screening + interviews</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">🎯 Offer Stage</div>
      <div class="kpi-value">{{ offer }}</div>
      <div class="kpi-sub">Awaiting decision</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">✅ Hired</div>
      <div class="kpi-value">{{ hired }}</div>
      <div class="kpi-sub">Of {{ total }} candidates</div>
    </div>
  </div>

  <div class="section-title">📋 Candidate Stages</div>
  <div class="kanban">
    {% set stages = [
      ('applied','📥 Applied'),
      ('screening','🔍 Screening'),
      ('interview','💬 Interview'),
      ('offer','🎯 Offer'),
      ('hired','✅ Hired'),
      ('rejected','✕ Rejected')
    ] %}
    {% for stage_key, stage_label in stages %}
    <div class="col" data-stage="{{ stage_key }}">
      <div class="col-head">
        <div class="name">{{ stage_label }}</div>
        <div class="count">{{ (by_stage.get(stage_key,[]))|length }}</div>
      </div>
      {% for c in by_stage.get(stage_key,[]) %}
      <div class="cand-card">
        <div class="cand-name">{{ c.full_name }}</div>
        <div class="cand-meta">
          {% if c.email %}📧 {{ c.email[:20] }}{% if c.email|length > 20 %}…{% endif %}<br>{% endif %}
          {% if c.experience_years %}💼 {{ c.experience_years }} yrs exp{% endif %}
        </div>
        <div class="cand-actions">
          <button class="btn-sm btn-sm-info" onclick="viewCand({{ c.id }})">View</button>
        </div>
        <div class="stage-selector">
          {% for s_key, _ in stages %}
            {% if s_key != stage_key %}
            <button class="stage-btn" onclick="moveStage({{ c.id }}, '{{ s_key }}')" title="Move to {{ s_key }}">{{ s_key[:3]|upper }}</button>
            {% endif %}
          {% endfor %}
        </div>
      </div>
      {% else %}
      <div style="text-align:center; color:var(--w-text-mute); font-size:11px; padding:20px 0;">No candidates</div>
      {% endfor %}
    </div>
    {% endfor %}
  </div>
</div>

<div id="newCandModal" class="modal-overlay">
  <div class="modal-box">
    <div class="modal-head">
      <h2>👥 Add New Candidate</h2>
      <button class="modal-close" onclick="closeModal('newCandModal')">×</button>
    </div>
    <div class="modal-body">
      <form id="newCandForm" onsubmit="event.preventDefault(); postForm('/api/candidates/create', 'newCandForm', 'Candidate added');">
        <div class="form-group">
          <label>Full Name *</label>
          <input type="text" name="full_name" class="form-control" required>
        </div>
        <div class="form-row-2">
          <div class="form-group">
            <label>Email</label>
            <input type="email" name="email" class="form-control">
          </div>
          <div class="form-group">
            <label>Phone</label>
            <input type="text" name="phone" class="form-control">
          </div>
        </div>
        <div class="form-row-2">
          <div class="form-group">
            <label>Apply for Job</label>
            <select name="job_id" class="form-control">
              <option value="">— Open Application —</option>
              {% for j in open_jobs %}<option value="{{ j.id }}">{{ j.title }}</option>{% endfor %}
            </select>
          </div>
          <div class="form-group">
            <label>Stage</label>
            <select name="stage" class="form-control">
              <option value="applied">Applied</option>
              <option value="screening">Screening</option>
              <option value="interview">Interview</option>
              <option value="offer">Offer</option>
            </select>
          </div>
        </div>
        <div class="form-row-2">
          <div class="form-group">
            <label>Experience (years)</label>
            <input type="number" name="experience_years" class="form-control" min="0" max="50">
          </div>
          <div class="form-group">
            <label>Expected Salary (OMR)</label>
            <input type="number" name="expected_salary" class="form-control" step="50" min="0">
          </div>
        </div>
        <div class="form-group">
          <label>Source</label>
          <input type="text" name="source" class="form-control" placeholder="LinkedIn, Referral, Job Portal...">
        </div>
        <div class="form-group">
          <label>Notes</label>
          <textarea name="notes" class="form-control" placeholder="Brief notes..."></textarea>
        </div>
        <div class="modal-actions">
          <button type="button" class="btn-secondary" onclick="closeModal('newCandModal')">Cancel</button>
          <button type="submit" class="btn-primary">➕ Add Candidate</button>
        </div>
      </form>
    </div>
  </div>
</div>

<div id="viewCandModal" class="modal-overlay">
  <div class="modal-box">
    <div class="modal-head">
      <h2 id="viewCandTitle">👁️ Candidate</h2>
      <button class="modal-close" onclick="closeModal('viewCandModal')">×</button>
    </div>
    <div class="modal-body" id="viewCandBody">
      <div class="empty"><div class="empty-icon">⏳</div><div class="empty-msg">Loading…</div></div>
    </div>
  </div>
</div>

<div id="toastWrap" class="toast-wrap"></div>

<script>
""" + COMMON_JS + """
async function moveStage(cid, stage){
  try {
    const fd = new FormData(); fd.append('stage', stage);
    const r = await fetch('/api/candidates/' + cid + '/stage', { method:'POST', body: fd });
    const j = await r.json();
    if (j.success) { toast('✅ ' + j.message, 'success'); setTimeout(function(){ location.reload(); }, 600); }
    else { toast('❌ ' + (j.message || 'Failed'), 'error'); }
  } catch(err) { toast('❌ ' + err.message, 'error'); }
}
async function viewCand(cid){
  openModal('viewCandModal');
  const body = document.getElementById('viewCandBody');
  body.innerHTML = '<div class="empty"><div class="empty-icon">⏳</div><div class="empty-msg">Loading…</div></div>';
  try {
    const r = await fetch('/api/candidates/' + cid);
    const j = await r.json();
    if (j.success && j.candidate) {
      const c = j.candidate;
      document.getElementById('viewCandTitle').innerHTML = '👁️ ' + c.full_name;
      body.innerHTML =
        '<div class="form-row-2">' +
          '<div class="form-group"><label>Email</label><div>' + (c.email || '—') + '</div></div>' +
          '<div class="form-group"><label>Phone</label><div>' + (c.phone || '—') + '</div></div>' +
        '</div>' +
        '<div class="form-row-2">' +
          '<div class="form-group"><label>Stage</label><div><span class="pill pill-info">' + (c.stage||'').toUpperCase() + '</span></div></div>' +
          '<div class="form-group"><label>Applied For</label><div>' + (c.job_title || 'Open Application') + '</div></div>' +
        '</div>' +
        '<div class="form-row-2">' +
          '<div class="form-group"><label>Experience</label><div>' + (c.experience_years || 0) + ' years</div></div>' +
          '<div class="form-group"><label>Expected Salary</label><div>' + (c.expected_salary || '—') + ' OMR</div></div>' +
        '</div>' +
        '<div class="form-group"><label>Source</label><div>' + (c.source || '—') + '</div></div>' +
        '<div class="form-group"><label>Notes</label><div style="white-space:pre-wrap; color:var(--w-text-dim);">' + (c.notes || 'No notes.') + '</div></div>' +
        '<div class="form-group"><label>Applied</label><div style="color:var(--w-text-mute);">' + (c.applied_at || '') + '</div></div>';
    } else {
      body.innerHTML = '<div class="empty"><div class="empty-icon">❌</div><div class="empty-msg">' + (j.message || 'Not found') + '</div></div>';
    }
  } catch(err) {
    body.innerHTML = '<div class="empty"><div class="empty-icon">❌</div><div class="empty-msg">' + err.message + '</div></div>';
  }
}
</script>
{% endblock %}
"""

# ═══════════════════════════════════════════════════════
# TEMPLATE 2: rec_interviews.html
# ═══════════════════════════════════════════════════════
REC_INTERVIEWS = """{% extends "base.html" %}
{% block title %}Interviews — ChurnSense{% endblock %}
{% block page_title %}Interviews{% endblock %}

{% block extra_styles %}
""" + COMMON_CSS + """
.iv-list{ display:grid; grid-template-columns:repeat(auto-fill, minmax(340px,1fr)); gap:14px; }
.iv-card{
  background:var(--w-panel); border:1px solid var(--w-border); border-left:4px solid var(--w-accent);
  border-radius:12px; padding:18px 20px; transition:all .15s;
}
.iv-card.completed{ border-left-color:#3b82f6; }
.iv-card.cancelled{ border-left-color:#ef4444; opacity:.7; }
.iv-card:hover{ border-color:var(--w-border-hi); transform:translateY(-2px); box-shadow:0 6px 20px rgba(0,0,0,.2); }
.iv-head{ display:flex; justify-content:space-between; align-items:flex-start; gap:10px; margin-bottom:10px; }
.iv-cand{ font-size:15px; color:var(--w-accent-2); font-weight:600; margin:0; }
.iv-when{ font-size:12px; color:#fde047; margin:6px 0; }
.iv-meta{ font-size:11px; color:var(--w-text-dim); display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px; }
.iv-actions{ display:flex; gap:6px; padding-top:10px; border-top:1px solid var(--w-border); margin-top:10px; }
.rating-stars{ color:#fbbf24; font-size:14px; }
{% endblock %}

{% block content %}
<div class="recs-wrap">
  <div class="recs-hero">
    <div>
      <h1>📅 Interviews</h1>
      <p>Schedule, track, and rate interviews with shortlisted candidates.</p>
    </div>
    <button class="btn-primary" onclick="openModal('scheduleModal')">
      <span style="font-size:16px;">＋</span> Schedule Interview
    </button>
  </div>

  <div class="section-title">📊 Interview Activity</div>
  <div class="kpi-grid">
    <div class="kpi-card warn">
      <div class="kpi-label">📅 Upcoming</div>
      <div class="kpi-value">{{ upcoming|length }}</div>
      <div class="kpi-sub">Scheduled ahead</div>
    </div>
    <div class="kpi-card info">
      <div class="kpi-label">✓ Completed</div>
      <div class="kpi-value">{{ completed|length }}</div>
      <div class="kpi-sub">Last 10 sessions</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">👥 Available Candidates</div>
      <div class="kpi-value">{{ candidates|length }}</div>
      <div class="kpi-sub">Ready to interview</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">⭐ Avg Rating</div>
      <div class="kpi-value">
        {% set rated = completed|selectattr('rating')|list %}
        {% if rated %}{{ "%.1f"|format((rated|sum(attribute='rating')) / rated|length) }}{% else %}—{% endif %}
      </div>
      <div class="kpi-sub">Out of 5</div>
    </div>
  </div>

  <div class="section-title">📅 Upcoming Interviews</div>
  {% if upcoming %}
  <div class="iv-list">
    {% for i in upcoming %}
    <div class="iv-card">
      <div class="iv-head">
        <h3 class="iv-cand">{{ i.candidate_name or 'Candidate' }}</h3>
        <span class="pill pill-warn">SCHEDULED</span>
      </div>
      <div class="iv-when">📅 {{ i.interview_date.strftime('%a, %b %d %Y · %I:%M %p') if i.interview_date else '—' }}</div>
      <div class="iv-meta">
        <span>💼 {{ (i.interview_type or 'video').replace('_',' ').title() }}</span>
        {% if i.interviewer_name %}<span>👤 {{ i.interviewer_name }}</span>{% endif %}
      </div>
      <div class="iv-actions">
        <button class="btn-sm btn-sm-info" onclick="viewIv({{ i.id }})">View</button>
        <button class="btn-sm btn-sm-success" onclick="openComplete({{ i.id }}, '{{ i.candidate_name|e }}')">Complete</button>
        <button class="btn-sm btn-sm-danger" onclick="postAction('/api/interviews/{{ i.id }}/cancel', 'Cancel this interview?')">Cancel</button>
      </div>
    </div>
    {% endfor %}
  </div>
  {% else %}
  <div class="empty">
    <div class="empty-icon">📅</div>
    <div class="empty-title">No interviews scheduled</div>
    <div class="empty-msg">Schedule an interview with a shortlisted candidate to get started.</div>
  </div>
  {% endif %}

  <div class="section-title">✓ Recent Completed</div>
  {% if completed %}
  <div class="iv-list">
    {% for i in completed %}
    <div class="iv-card completed">
      <div class="iv-head">
        <h3 class="iv-cand">{{ i.candidate_name or 'Candidate' }}</h3>
        <span class="pill pill-info">COMPLETED</span>
      </div>
      <div class="iv-when">📅 {{ i.interview_date.strftime('%b %d, %Y') if i.interview_date else '—' }}</div>
      <div class="iv-meta">
        <span>💼 {{ (i.interview_type or 'video').replace('_',' ').title() }}</span>
        {% if i.rating %}<span class="rating-stars">{{ '★' * i.rating }}{{ '☆' * (5 - i.rating) }}</span>{% endif %}
      </div>
      <div class="iv-actions">
        <button class="btn-sm btn-sm-info" onclick="viewIv({{ i.id }})">View Details</button>
      </div>
    </div>
    {% endfor %}
  </div>
  {% else %}
  <div class="empty">
    <div class="empty-icon">📋</div>
    <div class="empty-msg">No completed interviews yet.</div>
  </div>
  {% endif %}
</div>

<div id="scheduleModal" class="modal-overlay">
  <div class="modal-box">
    <div class="modal-head">
      <h2>📅 Schedule Interview</h2>
      <button class="modal-close" onclick="closeModal('scheduleModal')">×</button>
    </div>
    <div class="modal-body">
      <form id="scheduleForm" onsubmit="event.preventDefault(); postForm('/api/interviews/schedule', 'scheduleForm', 'Interview scheduled');">
        <div class="form-group">
          <label>Candidate *</label>
          <select name="candidate_id" class="form-control" required>
            <option value="">— Select candidate —</option>
            {% for c in candidates %}<option value="{{ c.id }}">{{ c.full_name }}</option>{% endfor %}
          </select>
        </div>
        <div class="form-row-2">
          <div class="form-group">
            <label>Date & Time *</label>
            <input type="datetime-local" name="interview_date" class="form-control" required>
          </div>
          <div class="form-group">
            <label>Type</label>
            <select name="interview_type" class="form-control">
              <option value="video">Video Call</option>
              <option value="phone">Phone</option>
              <option value="in_person">In Person</option>
              <option value="technical">Technical</option>
              <option value="final">Final Round</option>
            </select>
          </div>
        </div>
        <div class="form-group">
          <label>Interviewer Name</label>
          <input type="text" name="interviewer_name" class="form-control" placeholder="e.g. Sarah Al-Habsi">
        </div>
        <div class="form-group">
          <label>Notes</label>
          <textarea name="notes" class="form-control" placeholder="Topics to cover, focus areas..."></textarea>
        </div>
        <div class="modal-actions">
          <button type="button" class="btn-secondary" onclick="closeModal('scheduleModal')">Cancel</button>
          <button type="submit" class="btn-primary">📅 Schedule</button>
        </div>
      </form>
    </div>
  </div>
</div>

<div id="completeModal" class="modal-overlay">
  <div class="modal-box">
    <div class="modal-head">
      <h2 id="completeTitle">✓ Complete Interview</h2>
      <button class="modal-close" onclick="closeModal('completeModal')">×</button>
    </div>
    <div class="modal-body">
      <form id="completeForm" onsubmit="submitComplete(event)">
        <input type="hidden" name="iv_id" id="completeIvId">
        <div class="form-group">
          <label>Rating (1-5) *</label>
          <select name="rating" class="form-control" required>
            <option value="">— Select —</option>
            <option value="5">⭐⭐⭐⭐⭐ Excellent (5)</option>
            <option value="4">⭐⭐⭐⭐ Good (4)</option>
            <option value="3">⭐⭐⭐ Average (3)</option>
            <option value="2">⭐⭐ Below Average (2)</option>
            <option value="1">⭐ Poor (1)</option>
          </select>
        </div>
        <div class="form-group">
          <label>Feedback / Notes</label>
          <textarea name="notes" class="form-control" placeholder="Strengths, weaknesses, recommendation..."></textarea>
        </div>
        <div class="modal-actions">
          <button type="button" class="btn-secondary" onclick="closeModal('completeModal')">Cancel</button>
          <button type="submit" class="btn-primary">✓ Mark Complete</button>
        </div>
      </form>
    </div>
  </div>
</div>

<div id="viewIvModal" class="modal-overlay">
  <div class="modal-box">
    <div class="modal-head">
      <h2 id="viewIvTitle">👁️ Interview Details</h2>
      <button class="modal-close" onclick="closeModal('viewIvModal')">×</button>
    </div>
    <div class="modal-body" id="viewIvBody">
      <div class="empty"><div class="empty-icon">⏳</div><div class="empty-msg">Loading…</div></div>
    </div>
  </div>
</div>

<div id="toastWrap" class="toast-wrap"></div>

<script>
""" + COMMON_JS + """
function openComplete(ivId, candName){
  document.getElementById('completeIvId').value = ivId;
  document.getElementById('completeTitle').innerHTML = '✓ Complete: ' + candName;
  document.getElementById('completeForm').reset();
  document.getElementById('completeIvId').value = ivId;
  openModal('completeModal');
}
async function submitComplete(e){
  e.preventDefault();
  const ivId = document.getElementById('completeIvId').value;
  const form = document.getElementById('completeForm');
  const fd = new FormData(form);
  try {
    const r = await fetch('/api/interviews/' + ivId + '/complete', { method:'POST', body: fd });
    const j = await r.json();
    if (j.success) { toast('✅ ' + j.message, 'success'); closeModal('completeModal'); setTimeout(function(){ location.reload(); }, 700); }
    else { toast('❌ ' + (j.message || 'Failed'), 'error'); }
  } catch(err) { toast('❌ ' + err.message, 'error'); }
}
async function viewIv(ivId){
  openModal('viewIvModal');
  const body = document.getElementById('viewIvBody');
  body.innerHTML = '<div class="empty"><div class="empty-icon">⏳</div><div class="empty-msg">Loading…</div></div>';
  try {
    const r = await fetch('/api/interviews/' + ivId);
    const j = await r.json();
    if (j.success && j.interview) {
      const i = j.interview;
      document.getElementById('viewIvTitle').innerHTML = '👁️ ' + (i.candidate_name || 'Interview');
      const stars = i.rating ? '★'.repeat(i.rating) + '☆'.repeat(5-i.rating) : '—';
      body.innerHTML =
        '<div class="form-row-2">' +
          '<div class="form-group"><label>Candidate</label><div>' + (i.candidate_name || '—') + '</div></div>' +
          '<div class="form-group"><label>Email</label><div>' + (i.candidate_email || '—') + '</div></div>' +
        '</div>' +
        '<div class="form-row-2">' +
          '<div class="form-group"><label>Date</label><div>📅 ' + (i.interview_date || '—') + '</div></div>' +
          '<div class="form-group"><label>Type</label><div>' + (i.interview_type||'').replace('_',' ') + '</div></div>' +
        '</div>' +
        '<div class="form-row-2">' +
          '<div class="form-group"><label>Status</label><div><span class="pill pill-' + (i.status==='completed' ? 'info' : i.status==='cancelled' ? 'danger' : 'warn') + '">' + (i.status||'').toUpperCase() + '</span></div></div>' +
          '<div class="form-group"><label>Rating</label><div class="rating-stars">' + stars + '</div></div>' +
        '</div>' +
        '<div class="form-group"><label>Interviewer</label><div>' + (i.interviewer_name || '—') + '</div></div>' +
        '<div class="form-group"><label>Notes</label><div style="white-space:pre-wrap; color:var(--w-text-dim);">' + (i.notes || 'No notes.') + '</div></div>';
    } else {
      body.innerHTML = '<div class="empty"><div class="empty-icon">❌</div><div class="empty-msg">Not found</div></div>';
    }
  } catch(err) {
    body.innerHTML = '<div class="empty"><div class="empty-icon">❌</div><div class="empty-msg">' + err.message + '</div></div>';
  }
}
</script>
{% endblock %}
"""

# ═══════════════════════════════════════════════════════
# TEMPLATE 3: rec_onboarding.html
# ═══════════════════════════════════════════════════════
REC_ONBOARDING = """{% extends "base.html" %}
{% block title %}Onboarding — ChurnSense{% endblock %}
{% block page_title %}Onboarding{% endblock %}

{% block extra_styles %}
""" + COMMON_CSS + """
.onb-list{ display:grid; grid-template-columns:repeat(auto-fill, minmax(360px,1fr)); gap:14px; }
.onb-card{
  background:var(--w-panel); border:1px solid var(--w-border); border-left:4px solid var(--w-accent);
  border-radius:12px; padding:18px 20px; transition:all .15s;
}
.onb-card:hover{ border-color:var(--w-border-hi); transform:translateY(-2px); }
.onb-head{ display:flex; justify-content:space-between; align-items:flex-start; gap:10px; margin-bottom:12px; }
.onb-name{ font-size:15px; color:var(--w-accent-2); font-weight:600; margin:0 0 4px; }
.onb-meta{ font-size:11px; color:var(--w-text-dim); }
.onb-checklist{ margin-top:12px; padding-top:12px; border-top:1px solid var(--w-border); }
.checklist-item{ display:flex; align-items:center; gap:8px; padding:6px 0; font-size:12px; color:var(--w-text-dim); }
.checklist-item .check{ width:16px; height:16px; border-radius:4px; background:rgba(34,197,94,.2); border:1px solid rgba(34,197,94,.5); display:inline-flex; align-items:center; justify-content:center; color:#86efac; font-size:10px; }
.checklist-item.pending .check{ background:rgba(148,163,184,.1); border-color:rgba(148,163,184,.3); color:transparent; }
.days-pill{ font-size:10px; padding:3px 10px; border-radius:999px; background:rgba(234,179,8,.15); color:#fde047; border:1px solid rgba(234,179,8,.3); font-weight:600; }
.days-pill.fresh{ background:rgba(34,197,94,.15); color:#86efac; border-color:rgba(34,197,94,.3); }
{% endblock %}

{% block content %}
<div class="recs-wrap">
  <div class="recs-hero">
    <div>
      <h1>🎓 Onboarding</h1>
      <p>Track new hire orientation, training assignments, and onboarding milestones.</p>
    </div>
  </div>

  {% set total_new = new_hires|length %}
  {% set fresh_count = 0 %}
  {% for h in new_hires %}{% if h.hire_date and (h.hire_date|string)[:10] >= ((now if now is defined else '') | string)[:10] %}{% set fresh_count = fresh_count + 1 %}{% endif %}{% endfor %}

  <div class="section-title">📊 Onboarding Status</div>
  <div class="kpi-grid">
    <div class="kpi-card">
      <div class="kpi-label">🎓 In Onboarding</div>
      <div class="kpi-value">{{ total_new }}</div>
      <div class="kpi-sub">Hired last 90 days</div>
    </div>
    <div class="kpi-card info">
      <div class="kpi-label">📋 Checklists Active</div>
      <div class="kpi-value">{{ total_new }}</div>
      <div class="kpi-sub">Standard 5-step process</div>
    </div>
    <div class="kpi-card warn">
      <div class="kpi-label">⏳ Pending Welcome</div>
      <div class="kpi-value">{{ total_new }}</div>
      <div class="kpi-sub">Awaiting first contact</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">📅 Completion Target</div>
      <div class="kpi-value">90d</div>
      <div class="kpi-sub">Standard period</div>
    </div>
  </div>

  <div class="section-title">🎓 New Hires (Last 90 Days)</div>
  {% if new_hires %}
  <div class="onb-list">
    {% for h in new_hires %}
    <div class="onb-card">
      <div class="onb-head">
        <div>
          <h3 class="onb-name">{{ h.full_name }}</h3>
          <div class="onb-meta">{{ h.email }}</div>
          <div class="onb-meta" style="margin-top:4px;">🏛️ {{ h.department or '—' }} • {{ (h.role or '')|replace('_',' ')|title }}</div>
          {% if h.employee_code %}<div class="onb-meta" style="font-family:monospace; margin-top:4px;">{{ h.employee_code }}</div>{% endif %}
        </div>
        <span class="days-pill fresh">{{ h.hire_date.strftime('%b %d') if h.hire_date else 'Recent' }}</span>
      </div>
      <div class="onb-checklist">
        <div class="checklist-item"><span class="check">✓</span> Welcome email sent</div>
        <div class="checklist-item"><span class="check">✓</span> Employee code assigned</div>
        <div class="checklist-item pending"><span class="check">·</span> System access setup</div>
        <div class="checklist-item pending"><span class="check">·</span> Department orientation</div>
        <div class="checklist-item pending"><span class="check">·</span> 30-day check-in</div>
      </div>
      <div style="display:flex; gap:6px; margin-top:12px;">
        <button class="btn-sm btn-sm-success" onclick="postAction('/api/onboarding/{{ h.id }}/welcome', null)">Mark Welcome</button>
        <a href="{{ url_for('employee_view', user_id=h.id) }}" class="btn-sm btn-sm-info" style="text-decoration:none; display:inline-flex; align-items:center;">View Profile</a>
      </div>
    </div>
    {% endfor %}
  </div>
  {% else %}
  <div class="empty">
    <div class="empty-icon">🎓</div>
    <div class="empty-title">No new hires in onboarding</div>
    <div class="empty-msg">New hires from the last 90 days will appear here automatically.</div>
  </div>
  {% endif %}
</div>

<div id="toastWrap" class="toast-wrap"></div>

<script>
""" + COMMON_JS + """
</script>
{% endblock %}
"""

# ═══════════════════════════════════════════════════════
# TEMPLATE 4: rec_new_hires.html (Timeline view)
# ═══════════════════════════════════════════════════════
REC_NEW_HIRES = """{% extends "base.html" %}
{% block title %}New Hires — ChurnSense{% endblock %}
{% block page_title %}New Hires{% endblock %}

{% block extra_styles %}
""" + COMMON_CSS + """
.hires-table{ width:100%; border-collapse:collapse; background:var(--w-panel); border:1px solid var(--w-border); border-radius:12px; overflow:hidden; }
.hires-table th{ background:var(--w-panel-2); color:var(--w-text-dim); font-size:10px; text-transform:uppercase; letter-spacing:.06em; font-weight:600; padding:12px 14px; text-align:left; border-bottom:1px solid var(--w-border); }
.hires-table td{ padding:12px 14px; border-bottom:1px solid var(--w-border); font-size:13px; color:var(--w-text); }
.hires-table tbody tr:hover{ background:rgba(148,163,184,.04); }
.hires-table tbody tr:last-child td{ border-bottom:none; }
.staff-cell{ display:flex; align-items:center; gap:10px; }
.staff-avatar{ width:32px; height:32px; border-radius:50%; background:linear-gradient(135deg, var(--w-accent), #16a34a); color:white; display:flex; align-items:center; justify-content:center; font-weight:600; font-size:12px; }
.staff-name{ color:var(--w-text); font-weight:500; }
.staff-email{ font-size:11px; color:var(--w-text-mute); }
.role-tag{ background:rgba(99,102,241,.1); color:#a5b4fc; padding:3px 10px; border-radius:6px; font-size:11px; font-weight:500; }
.emp-code{ font-family:monospace; font-size:11px; color:var(--w-text-mute); }
{% endblock %}

{% block content %}
<div class="recs-wrap">
  <div class="recs-hero">
    <div>
      <h1>🌟 New Hires</h1>
      <p>Recently joined employees with hire dates, roles, and onboarding progress.</p>
    </div>
  </div>

  <div class="section-title">📊 Hiring Metrics</div>
  <div class="kpi-grid">
    <div class="kpi-card">
      <div class="kpi-label">🌟 Total Recent</div>
      <div class="kpi-value">{{ stats.total or 0 }}</div>
      <div class="kpi-sub">Last 30 displayed</div>
    </div>
    <div class="kpi-card info">
      <div class="kpi-label">📅 This Month</div>
      <div class="kpi-value">{{ stats.this_month or 0 }}</div>
      <div class="kpi-sub">Hired in current month</div>
    </div>
    <div class="kpi-card warn">
      <div class="kpi-label">📆 This Year</div>
      <div class="kpi-value">{{ stats.this_year or 0 }}</div>
      <div class="kpi-sub">YTD hires</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">🎯 Avg/Month</div>
      <div class="kpi-value">
        {% if stats.this_year and stats.this_year > 0 %}
        {{ (stats.this_year / 12)|round(1) }}
        {% else %}—{% endif %}
      </div>
      <div class="kpi-sub">Year-to-date pace</div>
    </div>
  </div>

  <div class="section-title">📋 Recently Hired Employees</div>
  {% if recent %}
  <table class="hires-table">
    <thead>
      <tr>
        <th>Code</th>
        <th>Employee</th>
        <th>Department</th>
        <th>Role</th>
        <th>Hire Date</th>
        <th>Status</th>
      </tr>
    </thead>
    <tbody>
      {% for h in recent %}
      <tr>
        <td><span class="emp-code">{{ h.employee_code or '—' }}</span></td>
        <td>
          <div class="staff-cell">
            <div class="staff-avatar">{{ (h.full_name or '?')[:1]|upper }}</div>
            <div>
              <div class="staff-name">{{ h.full_name }}</div>
              <div class="staff-email">{{ h.email }}</div>
            </div>
          </div>
        </td>
        <td>{{ h.department or '—' }}</td>
        <td><span class="role-tag">{{ (h.role or '')|replace('_',' ')|title }}</span></td>
        <td>{{ h.hire_date.strftime('%b %d, %Y') if h.hire_date else h.created_at.strftime('%b %d, %Y') if h.created_at else '—' }}</td>
        <td><span class="pill pill-success">ACTIVE</span></td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  {% else %}
  <div class="empty">
    <div class="empty-icon">🌟</div>
    <div class="empty-title">No recent hires</div>
    <div class="empty-msg">Employees with recent hire dates will appear here.</div>
  </div>
  {% endif %}
</div>

<div id="toastWrap" class="toast-wrap"></div>

<script>
""" + COMMON_JS + """
</script>
{% endblock %}
"""

# ═══════════════════════════════════════════════════════
# WRITE ALL 4 FILES
# ═══════════════════════════════════════════════════════
FILES = [
    ("rec_candidates.html", REC_CANDIDATES),
    ("rec_interviews.html", REC_INTERVIEWS),
    ("rec_onboarding.html", REC_ONBOARDING),
    ("rec_new_hires.html", REC_NEW_HIRES),
]

print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  ChurnSense V4.5 Recruiter Batch Writer")
print(f"  Timestamp: {TS}")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

for fname, content in FILES:
    path = os.path.join(TEMPLATES_DIR, fname)
    if os.path.exists(path):
        bak = f"{path}.bak_{TS}"
        shutil.copy2(path, bak)
        print(f"  ✅ Backup: {bak}")
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    size = os.path.getsize(path)
    lines = content.count('\n')
    print(f"  ✅ Wrote {fname}: {size:,} bytes / {lines} lines")

print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  🎯 4 templates written successfully")
print(f"  Flask debug mode will auto-reload")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
