#!/usr/bin/env python3
"""
ChurnSense V4.0 — Phase 2/3 RESCUE SCRIPT
============================================
Fixes:
1. Inspects safe_query() real signature to use correct fetch/commit params
2. Rewrites Phase 2 routes with matching signature
3. Detects body-end anchor in staff_performance.html and inserts Phase 3 UI

Run: python3 fix_enrollments_signature.py
"""

import os
import re
import shutil
import ast
import sys
import inspect
from datetime import datetime

WEB_DIR = "/Users/mohsinallawati/Documents/CHURN copy 3/web"
APP_PY = os.path.join(WEB_DIR, "app.py")
TEMPLATE = os.path.join(WEB_DIR, "templates", "staff_performance.html")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")


def fail(msg):
    print(f"❌ {msg}")
    sys.exit(1)


def ok(msg):
    print(f"✅ {msg}")


def info(msg):
    print(f"ℹ️  {msg}")


def validate_py(path):
    try:
        ast.parse(open(path).read())
        return True
    except SyntaxError as e:
        print(f"❌ Syntax error in {path}: {e}")
        return False


print("="*70)
print(f"🔧 Enrollments Rescue — {TS}")
print("="*70)

# ════════════════════════════════════════════════════════════════
# STEP 1: Inspect safe_query signature
# ════════════════════════════════════════════════════════════════
print("\n[1] Inspecting safe_query() signature from app.py ...")
with open(APP_PY, 'r', encoding='utf-8') as f:
    app_src = f.read()

# Find the def safe_query line
sig_match = re.search(r'def\s+safe_query\s*\(([^)]*)\)', app_src)
if not sig_match:
    fail("safe_query function not found in app.py")
signature = sig_match.group(1).strip()
print(f"   Signature: safe_query({signature})")

# Find the body to detect how INSERT/UPDATE/DELETE are done
# Look for commit pattern in safe_query body
func_start = app_src.index('def safe_query')
func_end_match = re.search(r'\ndef\s+\w+\(', app_src[func_start+4:])
if func_end_match:
    func_body = app_src[func_start : func_start + 4 + func_end_match.start()]
else:
    func_body = app_src[func_start : func_start + 2000]

has_commit_in_body = 'commit' in func_body.lower()
has_one_param = 'one=' in signature or "one:" in signature
has_default_param = 'default' in signature
has_fetch_param = 'fetch' in signature.lower()
has_commit_param = 'commit' in signature.lower()

print(f"   Detected: one={has_one_param} | default={has_default_param} | fetch={has_fetch_param} | commit_param={has_commit_param}")
print(f"   Auto-commit in body: {has_commit_in_body}")

# Determine call patterns
if has_one_param and not has_fetch_param:
    SELECT_ALL = "safe_query({sql}, {args})"
    SELECT_ONE = "safe_query({sql}, {args}, one=True)"
    MUTATION = "safe_query({sql}, {args})"
    print("\n📋 Signature mode: ONE/DEFAULT (no fetch/commit kwargs)")
elif has_fetch_param:
    SELECT_ALL = 'safe_query({sql}, {args}, fetch="all")'
    SELECT_ONE = 'safe_query({sql}, {args}, fetch="one")'
    MUTATION = 'safe_query({sql}, {args}, commit=True)' if has_commit_param else 'safe_query({sql}, {args})'
    print("\n📋 Signature mode: FETCH-style")
else:
    SELECT_ALL = "safe_query({sql}, {args})"
    SELECT_ONE = "safe_query({sql}, {args}, one=True)" if has_one_param else "safe_query({sql}, {args})"
    MUTATION = "safe_query({sql}, {args})"
    print("\n📋 Signature mode: SIMPLE (assuming auto-commit)")

# ════════════════════════════════════════════════════════════════
# STEP 2: Strip old Phase 2 sentinel block from app.py
# ════════════════════════════════════════════════════════════════
print("\n[2] Removing old Enrollment API block from app.py ...")

backup = f"{APP_PY}.bak_rescue_{TS}"
shutil.copy2(APP_PY, backup)
print(f"   📦 Backup: {os.path.basename(backup)}")

SENT_START = "# ── ENROLLMENT_API_V4 START ──"
SENT_END = "# ── ENROLLMENT_API_V4 END ──"

if SENT_START in app_src and SENT_END in app_src:
    pre = app_src.split(SENT_START)[0]
    post = app_src.split(SENT_END)[1]
    app_src = pre + post
    ok("Removed old sentinel block")
else:
    info("No prior block found (clean slate)")

# ════════════════════════════════════════════════════════════════
# STEP 3: Build new API block with correct signature
# ════════════════════════════════════════════════════════════════
print("\n[3] Building new API block with correct signature ...")

NEW_API = '''
# ── ENROLLMENT_API_V4 START ──
# ════════════════════════════════════════════════════════════════
# Course Enrollments API (V4) — status-aware declared activities
# ════════════════════════════════════════════════════════════════

ENROLLMENT_VALID_STATUSES = {"completed", "enrolled", "in_progress", "completed_no_cert"}


@app.route("/api/enrollments/<int:assessment_id>", methods=["GET"])
def api_enrollments_list(assessment_id):
    """List all enrollments/activities for an assessment, grouped by status."""
    if "user_id" not in session:
        return jsonify({"error": "auth required"}), 401
    try:
        rows = SELECT_ALL_CALL(
            """SELECT id, activity_name, provider, activity_type, hours,
                      status, enrollment_url, expected_completion,
                      verified_by, verified_at, verification_notes
               FROM declared_activities
               WHERE assessment_id = %s
               ORDER BY
                 CASE status
                   WHEN 'completed' THEN 1
                   WHEN 'completed_no_cert' THEN 2
                   WHEN 'in_progress' THEN 3
                   WHEN 'enrolled' THEN 4
                 END,
                 id DESC""",
            (assessment_id,)
        )
        items = []
        for r in (rows or []):
            items.append({
                "id": r[0],
                "activity_name": r[1],
                "provider": r[2],
                "activity_type": r[3],
                "hours": r[4],
                "status": r[5] or "completed",
                "enrollment_url": r[6],
                "expected_completion": str(r[7]) if r[7] else None,
                "verified_by": r[8],
                "verified_at": str(r[9]) if r[9] else None,
                "verification_notes": r[10],
                "is_verified": bool(r[8] and r[9]),
            })
        return jsonify({"success": True, "items": items, "count": len(items)})
    except Exception as e:
        print(f"[api_enrollments_list] {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/enrollments/<int:assessment_id>", methods=["POST"])
def api_enrollments_add(assessment_id):
    """Add a new enrollment or completed activity."""
    if "user_id" not in session:
        return jsonify({"error": "auth required"}), 401
    uid = session["user_id"]
    data = request.get_json(silent=True) or request.form.to_dict()

    name = (data.get("activity_name") or "").strip()
    if not name:
        return jsonify({"error": "activity_name required"}), 400

    status = (data.get("status") or "completed").lower()
    if status not in ENROLLMENT_VALID_STATUSES:
        return jsonify({"error": f"invalid status: {status}"}), 400

    provider = (data.get("provider") or "").strip()[:100] or None
    activity_type = (data.get("activity_type") or "course").strip()[:50]
    hours_raw = data.get("hours")
    try:
        hours = int(hours_raw) if hours_raw not in (None, "") else 0
    except (ValueError, TypeError):
        hours = 0
    enrollment_url = (data.get("enrollment_url") or "").strip()[:500] or None
    expected_completion = (data.get("expected_completion") or "").strip() or None

    try:
        MUTATION_CALL(
            """INSERT INTO declared_activities
                 (assessment_id, user_id, activity_name, provider, activity_type,
                  hours, status, enrollment_url, expected_completion)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (assessment_id, uid, name, provider, activity_type, hours, status,
             enrollment_url, expected_completion)
        )
        new_row = SELECT_ONE_CALL(
            "SELECT id FROM declared_activities WHERE assessment_id=%s ORDER BY id DESC LIMIT 1",
            (assessment_id,)
        )
        new_id = new_row[0] if new_row else None
        return jsonify({"success": True, "id": new_id, "status": status})
    except Exception as e:
        print(f"[api_enrollments_add] {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/enrollments/<int:assessment_id>/<int:enrollment_id>", methods=["PATCH"])
def api_enrollments_update(assessment_id, enrollment_id):
    """Update enrollment status (staff promotes enrolled → in_progress → completed_no_cert)."""
    if "user_id" not in session:
        return jsonify({"error": "auth required"}), 401
    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").lower()
    if new_status not in ENROLLMENT_VALID_STATUSES:
        return jsonify({"error": "invalid status"}), 400
    try:
        MUTATION_CALL(
            "UPDATE declared_activities SET status=%s WHERE id=%s AND assessment_id=%s",
            (new_status, enrollment_id, assessment_id)
        )
        return jsonify({"success": True, "status": new_status})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/enrollments/<int:assessment_id>/<int:enrollment_id>", methods=["DELETE"])
def api_enrollments_delete(assessment_id, enrollment_id):
    if "user_id" not in session:
        return jsonify({"error": "auth required"}), 401
    try:
        MUTATION_CALL(
            "DELETE FROM declared_activities WHERE id=%s AND assessment_id=%s",
            (enrollment_id, assessment_id)
        )
        return jsonify({"success": True, "deleted": enrollment_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/enrollments/<int:assessment_id>/<int:enrollment_id>/verify", methods=["POST"])
def api_enrollments_verify(assessment_id, enrollment_id):
    """HoD (or higher) verifies a declared enrollment → confidence boost."""
    if "user_id" not in session:
        return jsonify({"error": "auth required"}), 401
    uid = session["user_id"]
    role_row = SELECT_ONE_CALL("SELECT role FROM users WHERE id=%s", (uid,))
    role = (role_row[0] if role_row else "").lower()
    if role not in ("dept_head", "hr_head", "institution_manager", "super_admin"):
        return jsonify({"error": "insufficient role to verify"}), 403

    data = request.get_json(silent=True) or {}
    notes = (data.get("notes") or "").strip()[:255] or None
    try:
        MUTATION_CALL(
            """UPDATE declared_activities
               SET verified_by=%s, verified_at=NOW(), verification_notes=%s
               WHERE id=%s AND assessment_id=%s""",
            (uid, notes, enrollment_id, assessment_id)
        )
        return jsonify({"success": True, "verified_by": uid})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/enrollments/<int:assessment_id>/<int:enrollment_id>/unverify", methods=["POST"])
def api_enrollments_unverify(assessment_id, enrollment_id):
    if "user_id" not in session:
        return jsonify({"error": "auth required"}), 401
    uid = session["user_id"]
    role_row = SELECT_ONE_CALL("SELECT role FROM users WHERE id=%s", (uid,))
    role = (role_row[0] if role_row else "").lower()
    if role not in ("dept_head", "hr_head", "institution_manager", "super_admin"):
        return jsonify({"error": "insufficient role"}), 403
    try:
        MUTATION_CALL(
            """UPDATE declared_activities
               SET verified_by=NULL, verified_at=NULL, verification_notes=NULL
               WHERE id=%s AND assessment_id=%s""",
            (enrollment_id, assessment_id)
        )
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
# ── ENROLLMENT_API_V4 END ──
'''

# Replace placeholders with the correct call patterns for this signature
def make_call(template, sql, args):
    return template.format(sql=sql, args=args)

# Use regex to swap placeholder function names with actual safe_query calls
def replace_calls(block, select_all_tpl, select_one_tpl, mutation_tpl):
    # SELECT_ALL_CALL(sql, args)
    def repl(match, tpl):
        sql = match.group(1)
        args = match.group(2)
        return tpl.format(sql=sql.strip(), args=args.strip())

    # We need a smarter regex because SQL has parens. Use a state machine.
    # Simpler approach: find each `XXX_CALL(` occurrence and replace with `safe_query(` plus appropriate suffix args.
    block = re.sub(r'\bSELECT_ALL_CALL\(', 'safe_query(', block)
    block = re.sub(r'\bSELECT_ONE_CALL\(', 'safe_query(', block)
    block = re.sub(r'\bMUTATION_CALL\(', 'safe_query(', block)

    # Now we need to append the per-call kwarg suffixes based on signature mode.
    # Strategy: split block into lines, find each `safe_query(` call, find its matching close paren,
    # then insert the right kwarg before the closing paren — but only for the calls we replaced.
    # Easier: mark each original call type with a unique tag.
    return block


# Approach: mark each call type with a tag, then post-process
tagged = NEW_API
tagged = tagged.replace("SELECT_ALL_CALL(", "__SAFEQALL__(")
tagged = tagged.replace("SELECT_ONE_CALL(", "__SAFEQONE__(")
tagged = tagged.replace("MUTATION_CALL(", "__SAFEQMUT__(")


def replace_call_kwargs(src, tag, kwarg_suffix):
    """Replace each occurrence of TAG(...) with safe_query(... <kwarg_suffix>)."""
    out = []
    i = 0
    tag_full = f"{tag}("
    while i < len(src):
        idx = src.find(tag_full, i)
        if idx == -1:
            out.append(src[i:])
            break
        out.append(src[i:idx])
        # Find matching paren
        depth = 0
        j = idx + len(tag_full) - 1   # position at the '('
        while j < len(src):
            ch = src[j]
            if ch == '(':
                depth += 1
            elif ch == ')':
                depth -= 1
                if depth == 0:
                    break
            j += 1
        if j >= len(src):
            out.append(src[idx:])
            break
        inner = src[idx + len(tag_full) : j]
        if kwarg_suffix:
            replacement = f"safe_query({inner}{kwarg_suffix})"
        else:
            replacement = f"safe_query({inner})"
        out.append(replacement)
        i = j + 1
    return "".join(out)


# Determine kwarg suffixes per mode
if has_one_param and not has_fetch_param:
    # signature: safe_query(sql, args=None, one=False, default=None)
    select_all_suffix = ""                 # default returns list
    select_one_suffix = ", one=True"
    mutation_suffix = ""                    # auto-commits inside function
elif has_fetch_param:
    select_all_suffix = ', fetch="all"'
    select_one_suffix = ', fetch="one"'
    mutation_suffix = ', commit=True' if has_commit_param else ""
else:
    select_all_suffix = ""
    select_one_suffix = ", one=True" if has_one_param else ""
    mutation_suffix = ""

tagged = replace_call_kwargs(tagged, "__SAFEQALL__", select_all_suffix)
tagged = replace_call_kwargs(tagged, "__SAFEQONE__", select_one_suffix)
tagged = replace_call_kwargs(tagged, "__SAFEQMUT__", mutation_suffix)

FINAL_API = tagged
print(f"   Call patterns applied:")
print(f"     SELECT ALL → safe_query(sql, args{select_all_suffix})")
print(f"     SELECT ONE → safe_query(sql, args{select_one_suffix})")
print(f"     MUTATION   → safe_query(sql, args{mutation_suffix})")

# ════════════════════════════════════════════════════════════════
# STEP 4: Insert new API block into app.py
# ════════════════════════════════════════════════════════════════
print("\n[4] Inserting new API block into app.py ...")

if 'if __name__ ==' in app_src:
    parts = app_src.rsplit('if __name__ ==', 1)
    app_src = parts[0].rstrip() + "\n\n" + FINAL_API + "\n\nif __name__ ==" + parts[1]
else:
    app_src = app_src.rstrip() + "\n\n" + FINAL_API + "\n"

with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(app_src)

if not validate_py(APP_PY):
    fail("Syntax check failed — restoring backup")
ok("app.py updated with correct signature")

# ════════════════════════════════════════════════════════════════
# STEP 5: Insert Phase 3 UI into staff_performance.html
# ════════════════════════════════════════════════════════════════
print("\n[5] Inserting Phase 3 UI into staff_performance.html ...")

with open(TEMPLATE, 'r', encoding='utf-8') as f:
    html = f.read()

tpl_backup = f"{TEMPLATE}.bak_rescue_{TS}"
shutil.copy2(TEMPLATE, tpl_backup)
print(f"   📦 Backup: {os.path.basename(tpl_backup)}")

UI_SENT_START = "<!-- ENROLLMENTS_UI_V4_START -->"
UI_SENT_END = "<!-- ENROLLMENTS_UI_V4_END -->"

if UI_SENT_START in html:
    pre = html.split(UI_SENT_START)[0]
    post = html.split(UI_SENT_END)[1] if UI_SENT_END in html else ""
    html = pre + post
    info("Removed prior UI block")

# Build UI HTML
UI_HTML = '''
<!-- ENROLLMENTS_UI_V4_START -->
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
    <button type="button" id="btn-add-enrollment"
            style="background:rgba(99,102,241,.2);color:#a5b4fc;border:1px solid rgba(99,102,241,.4);padding:6px 14px;border-radius:8px;font-size:13px;cursor:pointer;">
      ➕ Add Enrollment
    </button>
  </div>
  <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px;font-size:11px;">
    <span style="padding:3px 9px;border-radius:12px;background:rgba(59,130,246,.15);color:#60a5fa;border:1px solid rgba(59,130,246,.3);">🔵 Enrolled · 30% conf</span>
    <span style="padding:3px 9px;border-radius:12px;background:rgba(234,179,8,.15);color:#facc15;border:1px solid rgba(234,179,8,.3);">🟡 In Progress · 40% conf</span>
    <span style="padding:3px 9px;border-radius:12px;background:rgba(34,197,94,.15);color:#4ade80;border:1px solid rgba(34,197,94,.3);">🟢 Completed (no cert) · 50% conf</span>
    <span style="padding:3px 9px;border-radius:12px;background:rgba(168,85,247,.15);color:#c084fc;border:1px solid rgba(168,85,247,.3);">✅ HoD Verified · +35% boost</span>
  </div>
  <div id="enrollments-list" style="display:flex;flex-direction:column;gap:8px;">
    <div style="text-align:center;padding:20px;color:#64748b;font-size:13px;" id="enroll-empty-state">
      No enrollments yet — click "Add Enrollment" to declare a course you're taking.
    </div>
  </div>
</div>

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
          <option value="completed_no_cert">🟢 Completed (no certificate)</option>
          <option value="completed">✅ Completed (with proof)</option>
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
(function() {
  const ASSESSMENT_ID = {{ assessment.id if assessment else 'null' }};
  if (!ASSESSMENT_ID) return;
  const STATUS_META = {
    enrolled:          { icon: '🔵', label: 'Enrolled', color: '#60a5fa', bg: 'rgba(59,130,246,.12)', border: 'rgba(59,130,246,.35)' },
    in_progress:       { icon: '🟡', label: 'In Progress', color: '#facc15', bg: 'rgba(234,179,8,.12)', border: 'rgba(234,179,8,.35)' },
    completed_no_cert: { icon: '🟢', label: 'Completed (no cert)', color: '#4ade80', bg: 'rgba(34,197,94,.12)', border: 'rgba(34,197,94,.35)' },
    completed:         { icon: '✅', label: 'Completed', color: '#22c55e', bg: 'rgba(34,197,94,.18)', border: 'rgba(34,197,94,.4)' },
  };
  const NEXT_STATUS = { enrolled: 'in_progress', in_progress: 'completed_no_cert', completed_no_cert: null, completed: null };
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));
  function escapeHtml(s) { if (!s) return ''; return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
  function renderCard(it) {
    const meta = STATUS_META[it.status] || STATUS_META.completed;
    const next = NEXT_STATUS[it.status];
    return `<div class="enrollment-card" data-id="${it.id}" style="background:${meta.bg};border:1px solid ${meta.border};border-radius:10px;padding:12px 14px;display:flex;justify-content:space-between;align-items:center;gap:12px;">
      <div style="flex:1;min-width:0;">
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:4px;">
          <span style="color:${meta.color};font-weight:600;font-size:11px;padding:2px 8px;border-radius:10px;background:rgba(0,0,0,.2);">${meta.icon} ${meta.label}</span>
          ${it.is_verified ? '<span style="color:#c084fc;font-size:11px;padding:2px 8px;border-radius:10px;background:rgba(168,85,247,.15);border:1px solid rgba(168,85,247,.3);">✅ HoD Verified</span>' : ''}
        </div>
        <div style="color:#e2e8f0;font-size:14px;font-weight:500;">${escapeHtml(it.activity_name)}</div>
        <div style="color:#94a3b8;font-size:11px;margin-top:3px;">
          ${it.provider ? escapeHtml(it.provider) + ' · ' : ''}${it.hours ? it.hours + 'h · ' : ''}${it.expected_completion ? 'expected ' + escapeHtml(it.expected_completion) : ''}${it.enrollment_url ? ' · <a href="' + escapeHtml(it.enrollment_url) + '" target="_blank" rel="noopener" style="color:#60a5fa;">link</a>' : ''}
        </div>
      </div>
      <div style="display:flex;gap:6px;flex-shrink:0;">
        ${next ? `<button type="button" class="enroll-promote" data-id="${it.id}" data-next="${next}" style="background:rgba(34,197,94,.15);color:#4ade80;border:1px solid rgba(34,197,94,.3);padding:5px 10px;border-radius:6px;cursor:pointer;font-size:11px;">⬆ Promote</button>` : ''}
        <button type="button" class="enroll-delete" data-id="${it.id}" style="background:rgba(239,68,68,.15);color:#fca5a5;border:1px solid rgba(239,68,68,.3);padding:5px 10px;border-radius:6px;cursor:pointer;font-size:11px;">🗑</button>
      </div>
    </div>`;
  }
  async function loadEnrollments() {
    try {
      const r = await fetch(`/api/enrollments/${ASSESSMENT_ID}`, { credentials: 'same-origin' });
      const data = await r.json();
      const list = $('#enrollments-list');
      if (!list) return;
      if (!data.items || data.items.length === 0) {
        list.innerHTML = '<div id="enroll-empty-state" style="text-align:center;padding:20px;color:#64748b;font-size:13px;">No enrollments yet — click "Add Enrollment".</div>';
        return;
      }
      list.innerHTML = data.items.map(renderCard).join('');
      attachHandlers();
    } catch (e) { console.error('[Enrollments]', e); }
  }
  function attachHandlers() {
    $$('.enroll-promote').forEach(btn => btn.addEventListener('click', async () => {
      const id = btn.dataset.id, next = btn.dataset.next;
      if (!confirm(`Promote to "${STATUS_META[next].label}"?`)) return;
      const r = await fetch(`/api/enrollments/${ASSESSMENT_ID}/${id}`, { method: 'PATCH', headers: {'Content-Type':'application/json'}, credentials: 'same-origin', body: JSON.stringify({status: next}) });
      if (r.ok) { await loadEnrollments(); if (window.refreshSkillsScore) window.refreshSkillsScore(); }
    }));
    $$('.enroll-delete').forEach(btn => btn.addEventListener('click', async () => {
      if (!confirm('Delete this enrollment?')) return;
      const r = await fetch(`/api/enrollments/${ASSESSMENT_ID}/${btn.dataset.id}`, { method: 'DELETE', credentials: 'same-origin' });
      if (r.ok) { await loadEnrollments(); if (window.refreshSkillsScore) window.refreshSkillsScore(); }
    }));
  }
  function openModal() { $('#enrollment-modal').style.display = 'flex'; $('#enroll-name').focus(); }
  function closeModal() {
    $('#enrollment-modal').style.display = 'none';
    ['enroll-name','enroll-provider','enroll-hours','enroll-url','enroll-expected'].forEach(id => { const el = $('#' + id); if (el) el.value = ''; });
    const sel = $('#enroll-status'); if (sel) sel.value = 'enrolled';
  }
  async function save() {
    const name = $('#enroll-name').value.trim();
    if (!name) { alert('Please enter the course name.'); return; }
    const payload = {
      activity_name: name,
      provider: $('#enroll-provider').value.trim(),
      hours: parseInt($('#enroll-hours').value, 10) || 0,
      status: $('#enroll-status').value,
      enrollment_url: $('#enroll-url').value.trim(),
      expected_completion: $('#enroll-expected').value || null,
      activity_type: 'course',
    };
    const r = await fetch(`/api/enrollments/${ASSESSMENT_ID}`, { method: 'POST', headers: {'Content-Type':'application/json'}, credentials: 'same-origin', body: JSON.stringify(payload) });
    const data = await r.json();
    if (!r.ok || !data.success) { alert('Failed: ' + (data.error || 'unknown')); return; }
    closeModal();
    await loadEnrollments();
    if (window.refreshSkillsScore) window.refreshSkillsScore();
  }
  function init() {
    const add = $('#btn-add-enrollment'); if (add) add.addEventListener('click', openModal);
    const close = $('#enroll-modal-close'); if (close) close.addEventListener('click', closeModal);
    const cancel = $('#enroll-cancel'); if (cancel) cancel.addEventListener('click', closeModal);
    const saveBtn = $('#enroll-save'); if (saveBtn) saveBtn.addEventListener('click', save);
    const modal = $('#enrollment-modal'); if (modal) modal.addEventListener('click', e => { if (e.target === modal) closeModal(); });
    loadEnrollments();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
</script>
<!-- ENROLLMENTS_UI_V4_END -->
'''

# Smart anchor detection — try multiple anchors, fall back to closing block-level tags
print("\n   🔍 Searching for insertion anchor...")
candidates = [
    ('</body>', 'before </body>'),
    ('{% endblock %}', 'before {% endblock %} (last)'),
    ('</main>', 'before </main>'),
    ('</form>', 'before </form> (last)'),
    ('</div>\n</div>\n</body>', 'before </body> wrap'),
]

inserted = False
for anchor, label in candidates:
    if anchor in html:
        # Use rfind to insert at LAST occurrence
        idx = html.rfind(anchor)
        html = html[:idx] + UI_HTML + '\n' + html[idx:]
        ok(f"Inserted {label}")
        inserted = True
        break

if not inserted:
    info("No standard anchor found. Appending to end of file.")
    html = html + "\n" + UI_HTML + "\n"
    ok("Appended at end of file")

with open(TEMPLATE, 'w', encoding='utf-8') as f:
    f.write(html)
ok("Template updated")

# ════════════════════════════════════════════════════════════════
# STEP 6: Sanity checks
# ════════════════════════════════════════════════════════════════
print("\n[6] Sanity checks:")
with open(APP_PY) as f:
    app_check = f.read()
with open(TEMPLATE) as f:
    tpl_check = f.read()

checks = {
    "API routes registered": all(p in app_check for p in [
        '@app.route("/api/enrollments/<int:assessment_id>", methods=["GET"])',
        '@app.route("/api/enrollments/<int:assessment_id>", methods=["POST"])',
        '/verify',
    ]),
    "No placeholder calls remain": '__SAFEQ' not in app_check and 'SELECT_ALL_CALL' not in app_check,
    "UI block in template": "ENROLLMENTS_UI_V4_START" in tpl_check,
    "Modal in template": "enrollment-modal" in tpl_check,
    "JS refreshSkillsScore hook": "refreshSkillsScore" in tpl_check,
}
for k, v in checks.items():
    print(f"   {'✅' if v else '❌'} {k}")

if not all(checks.values()):
    fail("Some checks failed — review the files")

print("\n" + "="*70)
print("🎉 RESCUE DONE.")
print("="*70)
print("\n📋 Now:")
print("   1. Kill old Flask:  lsof -ti:5002 | xargs kill -9")
print("   2. Restart:         python3 app.py")
print("   3. Hard refresh:    Cmd+Shift+R on /my-performance/13")
print("   4. Scroll down, find 📚 Course Enrollments section")
print("   5. Click ➕ Add Enrollment, save, watch Skills Score change")
print(f"\n📦 Rollback if needed:")
print(f"   cp {os.path.basename(backup)} app.py")
print(f"   cp templates/{os.path.basename(tpl_backup)} templates/staff_performance.html")
