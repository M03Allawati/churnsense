#!/usr/bin/env python3
"""
ChurnSense V4.0 — Course Enrollments Feature
================================================
PHASE 3: UI
Adds "📚 Course Enrollments" section to staff_performance.html
Located inside Supporting Documents → 📝 Declared Activities area.

Features:
- 3 visual tier badges: 🔵 Enrolled / 🟡 In Progress / 🟢 Completed
- Add enrollment modal with provider, URL, expected completion
- Status promotion buttons (enrolled → in_progress → completed_no_cert)
- HoD verification badge ✅ (shown when verified)
- Live sync with Skills Score (calls window.refreshSkillsScore())

Run: python3 enrollments_phase3_ui.py
"""

import os
import shutil
import sys
from datetime import datetime

WEB_DIR = "/Users/mohsinallawati/Documents/CHURN copy 3/web"
TEMPLATE = os.path.join(WEB_DIR, "templates", "staff_performance.html")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
BACKUP = f"{TEMPLATE}.bak_enrollui_{TS}"

SENTINEL_START = "<!-- ENROLLMENTS_UI_V4_START -->"
SENTINEL_END = "<!-- ENROLLMENTS_UI_V4_END -->"


def fail(msg):
    print(f"❌ {msg}")
    sys.exit(1)


print("="*70)
print(f"🚀 Phase 3: UI — Course Enrollments — {TS}")
print("="*70 + "\n")

if not os.path.exists(TEMPLATE):
    fail(f"Template not found: {TEMPLATE}")

shutil.copy2(TEMPLATE, BACKUP)
print(f"📦 Backup: {os.path.basename(BACKUP)}\n")

with open(TEMPLATE, 'r', encoding='utf-8') as f:
    html = f.read()

# Remove previous insertion if exists
if SENTINEL_START in html:
    pre = html.split(SENTINEL_START)[0]
    post = html.split(SENTINEL_END)[1] if SENTINEL_END in html else ""
    html = pre + post
    print("ℹ️  Removed previous enrollments UI block\n")

# Build the enrollments UI block
ENROLLMENTS_HTML = f"""
{SENTINEL_START}
<!-- ════════════════════════════════════════════════════════════════ -->
<!-- 📚 Course Enrollments — V4 Feature                                -->
<!-- ════════════════════════════════════════════════════════════════ -->
<div class="enrollments-section" style="margin-top:24px;padding:20px;background:rgba(99,102,241,.05);border:1px solid rgba(99,102,241,.2);border-radius:12px;">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
    <div>
      <h4 style="margin:0;font-size:16px;font-weight:600;color:#e2e8f0;">
        📚 Course Enrollments
        <span style="font-size:11px;font-weight:400;color:#94a3b8;margin-left:8px;">
          Courses without certificate — varies by progress
        </span>
      </h4>
    </div>
    <button type="button" id="btn-add-enrollment" class="btn btn-sm"
            style="background:rgba(99,102,241,.2);color:#a5b4fc;border:1px solid rgba(99,102,241,.4);padding:6px 14px;border-radius:8px;font-size:13px;cursor:pointer;">
      ➕ Add Enrollment
    </button>
  </div>

  <!-- Tier legend -->
  <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px;font-size:11px;">
    <span style="padding:3px 9px;border-radius:12px;background:rgba(59,130,246,.15);color:#60a5fa;border:1px solid rgba(59,130,246,.3);">🔵 Enrolled · 30% conf</span>
    <span style="padding:3px 9px;border-radius:12px;background:rgba(234,179,8,.15);color:#facc15;border:1px solid rgba(234,179,8,.3);">🟡 In Progress · 40% conf</span>
    <span style="padding:3px 9px;border-radius:12px;background:rgba(34,197,94,.15);color:#4ade80;border:1px solid rgba(34,197,94,.3);">🟢 Completed (no cert) · 50% conf</span>
    <span style="padding:3px 9px;border-radius:12px;background:rgba(168,85,247,.15);color:#c084fc;border:1px solid rgba(168,85,247,.3);">✅ HoD Verified · +35% boost</span>
  </div>

  <!-- Enrollments list -->
  <div id="enrollments-list" style="display:flex;flex-direction:column;gap:8px;">
    <div style="text-align:center;padding:20px;color:#64748b;font-size:13px;" id="enroll-empty-state">
      No enrollments yet — click "Add Enrollment" to declare a course you're taking.
    </div>
  </div>
</div>

<!-- Add Enrollment Modal -->
<div id="enrollment-modal" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.7);z-index:9999;align-items:center;justify-content:center;">
  <div style="background:#0f172a;border:1px solid rgba(99,102,241,.4);border-radius:14px;padding:24px;width:90%;max-width:520px;">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;">
      <h3 style="margin:0;color:#e2e8f0;font-size:18px;">📚 Add Course Enrollment</h3>
      <button type="button" id="enroll-modal-close" style="background:transparent;border:none;color:#94a3b8;font-size:24px;cursor:pointer;">×</button>
    </div>

    <div style="display:flex;flex-direction:column;gap:14px;">
      <div>
        <label style="display:block;font-size:12px;color:#94a3b8;margin-bottom:4px;">Course/Activity Name *</label>
        <input type="text" id="enroll-name" placeholder="e.g., Machine Learning Specialization"
               style="width:100%;padding:9px 12px;background:#1e293b;border:1px solid #334155;border-radius:8px;color:#e2e8f0;font-size:13px;">
      </div>

      <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
        <div>
          <label style="display:block;font-size:12px;color:#94a3b8;margin-bottom:4px;">Provider</label>
          <input type="text" id="enroll-provider" placeholder="Coursera, Udemy, edX..."
                 style="width:100%;padding:9px 12px;background:#1e293b;border:1px solid #334155;border-radius:8px;color:#e2e8f0;font-size:13px;">
        </div>
        <div>
          <label style="display:block;font-size:12px;color:#94a3b8;margin-bottom:4px;">Hours</label>
          <input type="number" id="enroll-hours" placeholder="0" min="0"
                 style="width:100%;padding:9px 12px;background:#1e293b;border:1px solid #334155;border-radius:8px;color:#e2e8f0;font-size:13px;">
        </div>
      </div>

      <div>
        <label style="display:block;font-size:12px;color:#94a3b8;margin-bottom:4px;">Current Status *</label>
        <select id="enroll-status"
                style="width:100%;padding:9px 12px;background:#1e293b;border:1px solid #334155;border-radius:8px;color:#e2e8f0;font-size:13px;">
          <option value="enrolled">🔵 Enrolled (just registered)</option>
          <option value="in_progress">🟡 In Progress (more than 50% done)</option>
          <option value="completed_no_cert">🟢 Completed (no certificate issued)</option>
          <option value="completed">✅ Completed (with proof not uploaded)</option>
        </select>
      </div>

      <div>
        <label style="display:block;font-size:12px;color:#94a3b8;margin-bottom:4px;">Enrollment URL (optional)</label>
        <input type="url" id="enroll-url" placeholder="https://..."
               style="width:100%;padding:9px 12px;background:#1e293b;border:1px solid #334155;border-radius:8px;color:#e2e8f0;font-size:13px;">
      </div>

      <div>
        <label style="display:block;font-size:12px;color:#94a3b8;margin-bottom:4px;">Expected Completion (optional)</label>
        <input type="date" id="enroll-expected"
               style="width:100%;padding:9px 12px;background:#1e293b;border:1px solid #334155;border-radius:8px;color:#e2e8f0;font-size:13px;">
      </div>
    </div>

    <div style="display:flex;justify-content:flex-end;gap:10px;margin-top:20px;">
      <button type="button" id="enroll-cancel"
              style="padding:9px 18px;background:transparent;color:#94a3b8;border:1px solid #334155;border-radius:8px;cursor:pointer;font-size:13px;">
        Cancel
      </button>
      <button type="button" id="enroll-save"
              style="padding:9px 18px;background:rgba(99,102,241,.3);color:#a5b4fc;border:1px solid rgba(99,102,241,.5);border-radius:8px;cursor:pointer;font-size:13px;font-weight:600;">
        ➕ Add Enrollment
      </button>
    </div>
  </div>
</div>

<script>
/* ═══════════════════════════════════════════════════════════════════
   Course Enrollments — V4 Frontend
   ═══════════════════════════════════════════════════════════════════ */
(function() {{
  const ASSESSMENT_ID = {{{{ assessment.id if assessment else 'null' }}}};
  if (!ASSESSMENT_ID) return;

  const STATUS_META = {{
    enrolled:          {{ icon: '🔵', label: 'Enrolled', color: '#60a5fa', bg: 'rgba(59,130,246,.12)', border: 'rgba(59,130,246,.35)' }},
    in_progress:       {{ icon: '🟡', label: 'In Progress', color: '#facc15', bg: 'rgba(234,179,8,.12)', border: 'rgba(234,179,8,.35)' }},
    completed_no_cert: {{ icon: '🟢', label: 'Completed (no cert)', color: '#4ade80', bg: 'rgba(34,197,94,.12)', border: 'rgba(34,197,94,.35)' }},
    completed:         {{ icon: '✅', label: 'Completed', color: '#22c55e', bg: 'rgba(34,197,94,.18)', border: 'rgba(34,197,94,.4)' }},
  }};

  const NEXT_STATUS = {{
    enrolled: 'in_progress',
    in_progress: 'completed_no_cert',
    completed_no_cert: null,
    completed: null,
  }};

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  function escapeHtml(s) {{
    if (!s) return '';
    return String(s).replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
  }}

  function renderEnrollmentCard(item) {{
    const meta = STATUS_META[item.status] || STATUS_META.completed;
    const verified = item.is_verified;
    const nextStatus = NEXT_STATUS[item.status];

    return `
      <div class="enrollment-card" data-id="${{item.id}}"
           style="background:${{meta.bg}};border:1px solid ${{meta.border}};border-radius:10px;padding:12px 14px;display:flex;justify-content:space-between;align-items:center;gap:12px;">
        <div style="flex:1;min-width:0;">
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:4px;">
            <span style="color:${{meta.color}};font-weight:600;font-size:11px;padding:2px 8px;border-radius:10px;background:rgba(0,0,0,.2);">
              ${{meta.icon}} ${{meta.label}}
            </span>
            ${{verified ? '<span style="color:#c084fc;font-size:11px;padding:2px 8px;border-radius:10px;background:rgba(168,85,247,.15);border:1px solid rgba(168,85,247,.3);">✅ HoD Verified</span>' : ''}}
          </div>
          <div style="color:#e2e8f0;font-size:14px;font-weight:500;">${{escapeHtml(item.activity_name)}}</div>
          <div style="color:#94a3b8;font-size:11px;margin-top:3px;">
            ${{item.provider ? escapeHtml(item.provider) + ' · ' : ''}}
            ${{item.hours ? item.hours + 'h · ' : ''}}
            ${{item.expected_completion ? 'expected ' + escapeHtml(item.expected_completion) : ''}}
            ${{item.enrollment_url ? ' · <a href="' + escapeHtml(item.enrollment_url) + '" target="_blank" rel="noopener" style="color:#60a5fa;">link</a>' : ''}}
          </div>
        </div>
        <div style="display:flex;gap:6px;flex-shrink:0;">
          ${{nextStatus ? `<button type="button" class="enroll-promote" data-id="${{item.id}}" data-next="${{nextStatus}}" title="Promote to ${{STATUS_META[nextStatus].label}}" style="background:rgba(34,197,94,.15);color:#4ade80;border:1px solid rgba(34,197,94,.3);padding:5px 10px;border-radius:6px;cursor:pointer;font-size:11px;">⬆ Promote</button>` : ''}}
          <button type="button" class="enroll-delete" data-id="${{item.id}}" title="Delete"
                  style="background:rgba(239,68,68,.15);color:#fca5a5;border:1px solid rgba(239,68,68,.3);padding:5px 10px;border-radius:6px;cursor:pointer;font-size:11px;">🗑</button>
        </div>
      </div>
    `;
  }}

  async function loadEnrollments() {{
    try {{
      const r = await fetch(`/api/enrollments/${{ASSESSMENT_ID}}`, {{ credentials: 'same-origin' }});
      const data = await r.json();
      const list = $('#enrollments-list');
      if (!list) return;

      if (!data.items || data.items.length === 0) {{
        list.innerHTML = '<div id="enroll-empty-state" style="text-align:center;padding:20px;color:#64748b;font-size:13px;">No enrollments yet — click "Add Enrollment" to declare a course you\\'re taking.</div>';
        return;
      }}

      list.innerHTML = data.items.map(renderEnrollmentCard).join('');
      attachRowHandlers();
    }} catch (e) {{
      console.error('[Enrollments] load failed:', e);
    }}
  }}

  function attachRowHandlers() {{
    $$('.enroll-promote').forEach(btn => {{
      btn.addEventListener('click', async () => {{
        const id = btn.dataset.id;
        const next = btn.dataset.next;
        if (!confirm(`Promote this enrollment to "${{STATUS_META[next].label}}"?`)) return;
        try {{
          const r = await fetch(`/api/enrollments/${{ASSESSMENT_ID}}/${{id}}`, {{
            method: 'PATCH',
            headers: {{ 'Content-Type': 'application/json' }},
            credentials: 'same-origin',
            body: JSON.stringify({{ status: next }})
          }});
          if (r.ok) {{
            await loadEnrollments();
            if (window.refreshSkillsScore) window.refreshSkillsScore();
          }}
        }} catch (e) {{ console.error(e); }}
      }});
    }});

    $$('.enroll-delete').forEach(btn => {{
      btn.addEventListener('click', async () => {{
        const id = btn.dataset.id;
        if (!confirm('Delete this enrollment?')) return;
        try {{
          const r = await fetch(`/api/enrollments/${{ASSESSMENT_ID}}/${{id}}`, {{
            method: 'DELETE',
            credentials: 'same-origin',
          }});
          if (r.ok) {{
            await loadEnrollments();
            if (window.refreshSkillsScore) window.refreshSkillsScore();
          }}
        }} catch (e) {{ console.error(e); }}
      }});
    }});
  }}

  function openModal() {{
    $('#enrollment-modal').style.display = 'flex';
    $('#enroll-name').focus();
  }}
  function closeModal() {{
    $('#enrollment-modal').style.display = 'none';
    ['enroll-name','enroll-provider','enroll-hours','enroll-url','enroll-expected'].forEach(id => {{ const el = $('#' + id); if (el) el.value = ''; }});
    const sel = $('#enroll-status'); if (sel) sel.value = 'enrolled';
  }}

  async function saveEnrollment() {{
    const name = $('#enroll-name').value.trim();
    if (!name) {{ alert('Please enter the course/activity name.'); return; }}
    const payload = {{
      activity_name: name,
      provider: $('#enroll-provider').value.trim(),
      hours: parseInt($('#enroll-hours').value, 10) || 0,
      status: $('#enroll-status').value,
      enrollment_url: $('#enroll-url').value.trim(),
      expected_completion: $('#enroll-expected').value || null,
      activity_type: 'course',
    }};
    try {{
      const r = await fetch(`/api/enrollments/${{ASSESSMENT_ID}}`, {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        credentials: 'same-origin',
        body: JSON.stringify(payload)
      }});
      const data = await r.json();
      if (!r.ok || !data.success) {{
        alert('Failed: ' + (data.error || 'unknown'));
        return;
      }}
      closeModal();
      await loadEnrollments();
      if (window.refreshSkillsScore) window.refreshSkillsScore();
    }} catch (e) {{
      alert('Network error: ' + e.message);
    }}
  }}

  function init() {{
    const addBtn = $('#btn-add-enrollment');
    if (addBtn) addBtn.addEventListener('click', openModal);
    const closeBtn = $('#enroll-modal-close');
    if (closeBtn) closeBtn.addEventListener('click', closeModal);
    const cancelBtn = $('#enroll-cancel');
    if (cancelBtn) cancelBtn.addEventListener('click', closeModal);
    const saveBtn = $('#enroll-save');
    if (saveBtn) saveBtn.addEventListener('click', saveEnrollment);

    const modal = $('#enrollment-modal');
    if (modal) modal.addEventListener('click', (e) => {{ if (e.target === modal) closeModal(); }});

    loadEnrollments();
  }}

  if (document.readyState === 'loading') {{
    document.addEventListener('DOMContentLoaded', init);
  }} else {{
    init();
  }}
}})();
</script>
{SENTINEL_END}
"""

# Where to insert: before </body> so the modal renders correctly.
# Find a good anchor — try to place near the existing Declared Activities marker,
# fall back to right before the closing </body>.

inserted = False
anchors = [
    '<!-- DECLARED_ACTIVITIES_END -->',
    'id="declared-activities"',
    'declared-activities-section',
    '</body>',
]

for anchor in anchors:
    if anchor in html:
        if anchor == '</body>':
            html = html.replace(anchor, ENROLLMENTS_HTML + '\n' + anchor, 1)
        else:
            # Find end of the line containing the anchor and insert after
            idx = html.find(anchor)
            line_end = html.find('\n', idx)
            if line_end == -1:
                line_end = idx + len(anchor)
            html = html[:line_end] + '\n' + ENROLLMENTS_HTML + html[line_end:]
        print(f"✅ Inserted at anchor: {anchor}")
        inserted = True
        break

if not inserted:
    fail("Could not find any insertion anchor. Append before </body> manually.")

with open(TEMPLATE, 'w', encoding='utf-8') as f:
    f.write(html)

print(f"✅ Template updated (delta: +{len(ENROLLMENTS_HTML)} chars)\n")

print("="*70)
print("🎉 Phase 3 (UI) DONE.")
print("="*70)
print("\n📋 Test steps:")
print("  1. Restart Flask: python3 app.py")
print("  2. Hard refresh: Cmd+Shift+R on /my-performance/13")
print("  3. Scroll to Supporting Documents → 📚 Course Enrollments")
print("  4. Click ➕ Add Enrollment → fill form → Save")
print("  5. Verify Skills Score increases (e.g., 3.0 → 3.05 for enrolled)")
print("  6. Click ⬆ Promote → status changes, score increases more")
print("\nBackup files:")
print(f"  - DB:        /tmp/churn_enrollments_backup_*.sql")
print(f"  - smart_skills.py.bak_enroll_*")
print(f"  - app.py.bak_enroll_*")
print(f"  - {os.path.basename(BACKUP)}")
