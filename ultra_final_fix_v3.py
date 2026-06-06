#!/usr/bin/env python3
"""
ChurnSense V4.5 - ULTRA FINAL FIX v3
NEW STRATEGY:
  1. Candidates page: replace 6-col Kanban with TAB-BASED grid layout (no scroll!)
  2. Verify linked_user_id column exists + ALTER if missing (explicit)
  3. Same fix applied as a clean rewrite of rec_candidates.html
"""
import os, shutil, subprocess, ast
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  ChurnSense V4.5 ULTRA FINAL FIX v3")
print(f"  Strategy: Tab-based candidates (NO scroll)")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

# ═══════════════════════════════════════════════════════
# FIX 1: linked_user_id - DEEP CHECK + ALTER
# ═══════════════════════════════════════════════════════
print(f"\n🔧 FIX 1: linked_user_id column (DEEP CHECK)")

def db(cmd):
    """Run mysql command in docker"""
    r = subprocess.run(
        ['docker', 'exec', 'churn_mysql_v2', 'mysql', '-uroot', '-proot1234', 'churn_db_v2', '-e', cmd],
        capture_output=True, text=True, timeout=15
    )
    return r.returncode, r.stdout, r.stderr

# Check current schema
rc, out, err = db("SHOW COLUMNS FROM users LIKE 'linked_user_id'")
print(f"  Query result: rc={rc}")
print(f"  Output: {out[:500]}")
if err:
    print(f"  Stderr: {err[:500]}")

has_column = "linked_user_id" in out

if has_column:
    print(f"  ✅ linked_user_id column already exists")
else:
    print(f"  ❌ Column missing - adding NOW...")
    rc2, out2, err2 = db("ALTER TABLE users ADD COLUMN linked_user_id INT NULL")
    print(f"  ALTER result: rc={rc2}")
    if err2:
        print(f"  Stderr: {err2[:500]}")
    # Re-verify
    rc3, out3, _ = db("SHOW COLUMNS FROM users LIKE 'linked_user_id'")
    if "linked_user_id" in out3:
        print(f"  ✅ Column added successfully")
    else:
        print(f"  ❌ FAILED to add column - manual intervention needed")


# ═══════════════════════════════════════════════════════
# FIX 2: rec_candidates.html - COMPLETE REWRITE (Tab-based)
# ═══════════════════════════════════════════════════════
print(f"\n🔧 FIX 2: rec_candidates.html - COMPLETE REWRITE")

CAND_PATH = "templates/hr_types/rec_candidates.html"
shutil.copy2(CAND_PATH, f"{CAND_PATH}.bak_v3_{TS}")
print(f"  ✅ Backup: {CAND_PATH}.bak_v3_{TS}")

NEW_TEMPLATE = '''{% extends "base.html" %}
{% block title %}Candidates — ChurnSense{% endblock %}
{% block page_title %}Candidates{% endblock %}

{% block extra_styles %}
:root{
  --w-panel:#0f172a; --w-panel-2:#111c33;
  --w-border:rgba(148,163,184,.15); --w-border-hi:rgba(148,163,184,.30);
  --w-text:#e2e8f0; --w-text-dim:#94a3b8; --w-text-mute:#64748b;
  --w-accent:#22c55e; --w-accent-2:#86efac;
  --w-success:#22c55e; --w-warn:#eab308; --w-danger:#ef4444; --w-info:#3b82f6;
}
.recs-wrap{ max-width:1380px; margin:0 auto; padding:24px 28px 70px; color:var(--w-text); box-sizing:border-box; }
.recs-hero{
  background:linear-gradient(135deg, rgba(34,197,94,.14), rgba(59,130,246,.06));
  border:1px solid rgba(34,197,94,.25); border-radius:16px;
  padding:22px 28px; margin-bottom:18px;
  display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:14px;
}
.recs-hero > div:first-child{ min-width:0; flex:1 1 300px; }
.recs-hero h1{ font-size:22px !important; font-weight:600 !important; margin:0 0 6px !important; color:var(--w-text); display:flex; align-items:center; gap:10px; }
.recs-hero p{ font-size:13px; color:var(--w-text-dim); margin:0; }
.recs-hero .btn-primary{ flex-shrink:0; }
.section-title{
  font-size:11px; color:var(--w-text-dim); text-transform:uppercase; letter-spacing:.08em;
  margin:20px 0 12px; font-weight:600; display:flex; align-items:center; gap:8px;
}
.section-title::before{ content:""; width:3px; height:14px; background:var(--w-accent); border-radius:2px; }
.kpi-grid{ display:grid; grid-template-columns:repeat(4, 1fr); gap:14px; margin-bottom:18px; }
@media (max-width:900px){ .kpi-grid{ grid-template-columns:repeat(2, 1fr); } }
.kpi-card{ background:var(--w-panel); border:1px solid var(--w-border); border-radius:14px; padding:18px 20px; position:relative; overflow:hidden; }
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
.btn-primary{ padding:11px 22px; background:linear-gradient(135deg, var(--w-accent), #16a34a); color:white; border:none; border-radius:10px; font-size:13px; font-weight:600; cursor:pointer; transition:all .15s; display:inline-flex; align-items:center; gap:8px; white-space:nowrap; }
.btn-primary:hover{ transform:translateY(-1px); box-shadow:0 4px 14px rgba(34,197,94,.4); }
.btn-secondary{ padding:10px 16px; background:var(--w-panel-2); color:var(--w-text); border:1px solid var(--w-border); border-radius:10px; font-size:12px; font-weight:600; cursor:pointer; }
.btn-sm{ padding:6px 12px; border-radius:8px; font-size:11px; font-weight:600; cursor:pointer; border:1px solid transparent; transition:all .15s; }
.btn-sm-info{ background:rgba(59,130,246,.1); color:#93c5fd; border-color:rgba(59,130,246,.3); }
.btn-sm-info:hover{ background:rgba(59,130,246,.2); }

/* ───── STAGE TABS (No horizontal scroll!) ───── */
.stage-tabs{
  display:flex; gap:8px; flex-wrap:wrap; margin-bottom:16px;
  background:var(--w-panel); border:1px solid var(--w-border); border-radius:12px;
  padding:8px;
}
.stage-tab{
  flex:1 1 auto; min-width:120px;
  padding:10px 14px; background:transparent; border:1px solid transparent;
  border-radius:8px; color:var(--w-text-dim); font-size:12px; font-weight:600;
  cursor:pointer; transition:all .15s; text-transform:uppercase; letter-spacing:.04em;
  display:flex; align-items:center; justify-content:center; gap:8px;
}
.stage-tab:hover{ background:var(--w-panel-2); color:var(--w-text); }
.stage-tab.active{ background:var(--w-accent); color:white; }
.stage-tab .badge{
  background:rgba(255,255,255,.2); padding:2px 8px; border-radius:999px;
  font-size:10px; font-weight:700;
}
.stage-tab:not(.active) .badge{ background:var(--w-panel-2); color:var(--w-text-dim); }

/* ───── Candidates Grid (NO horizontal scroll) ───── */
.cands-grid{
  display:grid; grid-template-columns:repeat(auto-fill, minmax(280px, 1fr));
  gap:14px;
}
.cand-card{
  background:var(--w-panel); border:1px solid var(--w-border); border-radius:12px;
  padding:16px 18px; transition:all .15s;
}
.cand-card:hover{ border-color:var(--w-border-hi); transform:translateY(-2px); box-shadow:0 6px 20px rgba(0,0,0,.2); }
.cand-card-head{ display:flex; justify-content:space-between; align-items:flex-start; gap:10px; margin-bottom:10px; }
.cand-name{ font-size:15px; color:var(--w-accent-2); font-weight:600; margin:0; line-height:1.3; }
.cand-stage-pill{ font-size:9px; padding:3px 8px; border-radius:999px; font-weight:600; text-transform:uppercase; letter-spacing:.04em; }
.stage-applied{ background:rgba(59,130,246,.15); color:#93c5fd; border:1px solid rgba(59,130,246,.3); }
.stage-screening{ background:rgba(168,85,247,.15); color:#d8b4fe; border:1px solid rgba(168,85,247,.3); }
.stage-interview{ background:rgba(234,179,8,.15); color:#fde047; border:1px solid rgba(234,179,8,.3); }
.stage-offer{ background:rgba(34,197,94,.15); color:#86efac; border:1px solid rgba(34,197,94,.3); }
.stage-hired{ background:rgba(16,185,129,.2); color:#6ee7b7; border:1px solid rgba(16,185,129,.4); }
.stage-rejected{ background:rgba(239,68,68,.15); color:#fca5a5; border:1px solid rgba(239,68,68,.3); }
.cand-meta{ font-size:12px; color:var(--w-text-dim); margin-bottom:6px; }
.cand-meta-row{ display:flex; gap:6px; align-items:center; padding:3px 0; }
.cand-actions{ display:flex; gap:6px; padding-top:12px; border-top:1px solid var(--w-border); margin-top:12px; flex-wrap:wrap; }
.move-dropdown{ position:relative; display:inline-block; }
.move-btn{ padding:6px 12px; background:rgba(99,102,241,.1); color:#a5b4fc; border:1px solid rgba(99,102,241,.3); border-radius:8px; font-size:11px; font-weight:600; cursor:pointer; }
.move-btn:hover{ background:rgba(99,102,241,.2); }
.move-menu{ display:none; position:absolute; right:0; top:calc(100% + 4px); background:var(--w-panel); border:1px solid var(--w-border-hi); border-radius:8px; min-width:160px; z-index:10; padding:4px; box-shadow:0 8px 24px rgba(0,0,0,.5); }
.move-menu.show{ display:block; }
.move-menu button{ display:block; width:100%; text-align:left; padding:8px 12px; background:transparent; border:none; color:var(--w-text); font-size:11px; cursor:pointer; border-radius:6px; }
.move-menu button:hover{ background:var(--w-panel-2); }

.empty{ text-align:center; padding:50px 20px; color:var(--w-text-dim); background:var(--w-panel); border:1px dashed var(--w-border); border-radius:12px; }
.empty-icon{ font-size:48px; margin-bottom:12px; opacity:.5; }
.empty-title{ font-size:16px; color:var(--w-text); margin-bottom:6px; }
.empty-msg{ font-size:13px; color:var(--w-text-mute); }
.modal-overlay{ position:fixed; inset:0; background:rgba(0,0,0,.7); backdrop-filter:blur(4px); display:none; align-items:center; justify-content:center; z-index:9999; }
.modal-overlay.show{ display:flex; }
.modal-box{ background:var(--w-panel); border:1px solid var(--w-border-hi); border-radius:16px; width:min(640px, 92vw); max-height:88vh; overflow-y:auto; }
.modal-head{ padding:18px 24px; border-bottom:1px solid var(--w-border); display:flex; justify-content:space-between; align-items:center; }
.modal-head h2{ margin:0; font-size:18px; color:var(--w-accent-2); }
.modal-close{ background:transparent; border:none; color:var(--w-text-dim); font-size:24px; cursor:pointer; }
.modal-body{ padding:22px 24px; }
.form-group{ margin-bottom:14px; }
.form-group label{ display:block; font-size:11px; color:var(--w-text-dim); text-transform:uppercase; letter-spacing:.06em; font-weight:600; margin-bottom:6px; }
.form-control{ width:100%; padding:11px 13px; background:var(--w-panel-2); border:1px solid var(--w-border); border-radius:8px; color:var(--w-text); font-size:13px; box-sizing:border-box; font-family:inherit; }
.form-control:focus{ outline:none; border-color:var(--w-accent); }
textarea.form-control{ resize:vertical; min-height:80px; }
.form-row-2{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }
@media (max-width:600px){ .form-row-2{ grid-template-columns:1fr; } }
.modal-actions{ display:flex; justify-content:flex-end; gap:10px; margin-top:18px; padding-top:18px; border-top:1px solid var(--w-border); }
.toast-wrap{ position:fixed; bottom:24px; right:24px; z-index:99999; display:flex; flex-direction:column; gap:8px; }
.toast{ background:var(--w-panel); border:1px solid var(--w-border-hi); border-radius:10px; padding:12px 18px; color:var(--w-text); font-size:13px; }
.toast.success{ border-left:4px solid var(--w-success); }
.toast.error{ border-left:4px solid var(--w-danger); }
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
  {% set rejected = (by_stage.get('rejected',[]))|length %}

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
  <div class="stage-tabs" role="tablist">
    {% set stages = [
      ('applied','📥 Applied', applied),
      ('screening','🔍 Screening', screening),
      ('interview','💬 Interview', interview),
      ('offer','🎯 Offer', offer),
      ('hired','✅ Hired', hired),
      ('rejected','✕ Rejected', rejected)
    ] %}
    {% for sk, sl, sc in stages %}
    <button class="stage-tab {% if loop.first %}active{% endif %}" data-stage="{{ sk }}" onclick="switchStage('{{ sk }}')">
      {{ sl }} <span class="badge">{{ sc }}</span>
    </button>
    {% endfor %}
  </div>

  {% for sk, sl, sc in stages %}
  <div class="stage-pane" data-stage-pane="{{ sk }}" {% if not loop.first %}style="display:none;"{% endif %}>
    {% set list = by_stage.get(sk,[]) %}
    {% if list %}
    <div class="cands-grid">
      {% for c in list %}
      <div class="cand-card">
        <div class="cand-card-head">
          <h3 class="cand-name">{{ c.full_name }}</h3>
          <span class="cand-stage-pill stage-{{ c.stage }}">{{ c.stage|upper }}</span>
        </div>
        <div class="cand-meta">
          {% if c.email %}<div class="cand-meta-row">📧 {{ c.email }}</div>{% endif %}
          {% if c.phone %}<div class="cand-meta-row">📞 {{ c.phone }}</div>{% endif %}
          {% if c.experience_years %}<div class="cand-meta-row">💼 {{ c.experience_years }} years exp</div>{% endif %}
          {% if c.source %}<div class="cand-meta-row">🔗 {{ c.source }}</div>{% endif %}
        </div>
        <div class="cand-actions">
          <button class="btn-sm btn-sm-info" onclick="viewCand({{ c.id }})">View</button>
          <div class="move-dropdown">
            <button class="move-btn" onclick="toggleMoveMenu(this, event)">Move ▾</button>
            <div class="move-menu">
              {% for nk, nl, _ in stages %}{% if nk != c.stage %}
              <button onclick="moveStage({{ c.id }}, '{{ nk }}')">{{ nl }}</button>
              {% endif %}{% endfor %}
            </div>
          </div>
        </div>
      </div>
      {% endfor %}
    </div>
    {% else %}
    <div class="empty">
      <div class="empty-icon">{{ sl.split(' ')[0] }}</div>
      <div class="empty-title">No candidates in {{ sl.split(' ',1)[1] if ' ' in sl else sl }}</div>
      <div class="empty-msg">Candidates at this stage will appear here.</div>
    </div>
    {% endif %}
  </div>
  {% endfor %}
</div>

<div id="newCandModal" class="modal-overlay">
  <div class="modal-box">
    <div class="modal-head">
      <h2>👥 Add New Candidate</h2>
      <button class="modal-close" onclick="closeModal('newCandModal')">×</button>
    </div>
    <div class="modal-body">
      <form id="newCandForm" onsubmit="event.preventDefault(); submitNewCand();">
        <div class="form-group">
          <label>Full Name *</label>
          <input type="text" name="full_name" class="form-control" required>
        </div>
        <div class="form-row-2">
          <div class="form-group"><label>Email</label><input type="email" name="email" class="form-control"></div>
          <div class="form-group"><label>Phone</label><input type="text" name="phone" class="form-control"></div>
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
          <div class="form-group"><label>Experience (years)</label><input type="number" name="experience_years" class="form-control" min="0" max="50"></div>
          <div class="form-group"><label>Expected Salary (OMR)</label><input type="number" name="expected_salary" class="form-control" step="50" min="0"></div>
        </div>
        <div class="form-group"><label>Source</label><input type="text" name="source" class="form-control" placeholder="LinkedIn, Referral, Portal..."></div>
        <div class="form-group"><label>Notes</label><textarea name="notes" class="form-control"></textarea></div>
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
function toast(msg, type){
  type = type || 'info';
  const w = document.getElementById('toastWrap');
  const t = document.createElement('div');
  t.className = 'toast ' + type;
  t.textContent = msg;
  w.appendChild(t);
  setTimeout(function(){ t.remove(); }, 3500);
}
function openModal(id){ document.getElementById(id).classList.add('show'); }
function closeModal(id){ document.getElementById(id).classList.remove('show'); }
document.querySelectorAll('.modal-overlay').forEach(function(m){
  m.addEventListener('click', function(e){ if(e.target===m) m.classList.remove('show'); });
});

function switchStage(stage){
  document.querySelectorAll('.stage-tab').forEach(function(t){
    t.classList.toggle('active', t.dataset.stage === stage);
  });
  document.querySelectorAll('.stage-pane').forEach(function(p){
    p.style.display = (p.dataset.stagePane === stage) ? 'block' : 'none';
  });
}

function toggleMoveMenu(btn, e){
  e.stopPropagation();
  document.querySelectorAll('.move-menu').forEach(function(m){
    if(m !== btn.nextElementSibling) m.classList.remove('show');
  });
  btn.nextElementSibling.classList.toggle('show');
}
document.addEventListener('click', function(){
  document.querySelectorAll('.move-menu').forEach(function(m){ m.classList.remove('show'); });
});

async function submitNewCand(){
  const fd = new FormData(document.getElementById('newCandForm'));
  try {
    const r = await fetch('/api/candidates/create', { method:'POST', body: fd });
    const j = await r.json();
    if (j.success) { toast('✅ Candidate added', 'success'); setTimeout(function(){ location.reload(); }, 700); }
    else { toast('❌ ' + (j.message || 'Failed'), 'error'); }
  } catch(err) { toast('❌ ' + err.message, 'error'); }
}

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
          '<div class="form-group"><label>Stage</label><div><span class="cand-stage-pill stage-' + (c.stage||'applied') + '">' + (c.stage||'').toUpperCase() + '</span></div></div>' +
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
      body.innerHTML = '<div class="empty"><div class="empty-icon">❌</div><div class="empty-msg">Not found</div></div>';
    }
  } catch(err) {
    body.innerHTML = '<div class="empty"><div class="empty-icon">❌</div><div class="empty-msg">' + err.message + '</div></div>';
  }
}
</script>
{% endblock %}
'''

with open(CAND_PATH, 'w', encoding='utf-8') as f:
    f.write(NEW_TEMPLATE)
size = os.path.getsize(CAND_PATH)
lines = NEW_TEMPLATE.count('\n')
print(f"  ✅ Rewrote {CAND_PATH}: {size:,} bytes / {lines} lines")


# ═══════════════════════════════════════════════════════
# FINAL VERIFICATION
# ═══════════════════════════════════════════════════════
print(f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  FINAL VERIFICATION")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

# Verify DB column
rc, out, _ = db("SHOW COLUMNS FROM users LIKE 'linked_user_id'")
if "linked_user_id" in out:
    print(f"  ✅ DB: linked_user_id column EXISTS")
else:
    print(f"  ❌ DB: linked_user_id MISSING - run manually:")
    print(f"     docker exec churn_mysql_v2 mysql -uroot -proot1234 churn_db_v2 -e \"ALTER TABLE users ADD COLUMN linked_user_id INT NULL\"")

# Verify candidates template
with open(CAND_PATH, 'r') as f:
    c = f.read()
if "stage-tabs" in c and "switchStage" in c and "cands-grid" in c and "kanban" not in c:
    print(f"  ✅ Candidates: TAB-based layout (no horizontal scroll!)")
else:
    print(f"  ⚠️  Candidates may need manual check")

print(f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  🎯 ALL DONE - test now!")
print(f"  📋 What to test:")
print(f"     1. /recruiter/candidates → 6 tabs at top, click each shows grid")
print(f"     2. Add Candidate button NOT cut off")
print(f"     3. Resize browser → cards reflow, NO horizontal scroll")
print(f"     4. /recruiter/onboarding → View Profile works")
print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
