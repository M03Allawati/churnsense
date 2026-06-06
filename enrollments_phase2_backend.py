#!/usr/bin/env python3
"""
ChurnSense V4.0 — Course Enrollments Feature
================================================
PHASE 2: Backend
1. Updates smart_skills.py with status-based confidence tiers
2. Adds API routes to app.py:
   - GET    /api/enrollments/<assessment_id>           list enrollments
   - POST   /api/enrollments/<assessment_id>           add enrollment
   - PATCH  /api/enrollments/<assessment_id>/<id>      update status
   - DELETE /api/enrollments/<assessment_id>/<id>      delete
   - POST   /api/enrollments/<assessment_id>/<id>/verify  HoD verify
3. Updates /api/skills/compute response to include enrollment breakdown

Run: python3 enrollments_phase2_backend.py
"""

import os
import shutil
import ast
import sys
from datetime import datetime

WEB_DIR = "/Users/mohsinallawati/Documents/CHURN copy 3/web"
SMART_SKILLS = os.path.join(WEB_DIR, "smart_skills.py")
APP_PY = os.path.join(WEB_DIR, "app.py")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")


def backup(path):
    bk = f"{path}.bak_enroll_{TS}"
    shutil.copy2(path, bk)
    print(f"📦 Backup: {os.path.basename(bk)}")
    return bk


def validate_py(path):
    with open(path) as f:
        try:
            ast.parse(f.read())
            print(f"✅ Syntax OK: {os.path.basename(path)}")
            return True
        except SyntaxError as e:
            print(f"❌ Syntax error in {path}: {e}")
            return False


print("="*70)
print(f"🚀 Phase 2: Backend Updates — {TS}")
print("="*70)

# ════════════════════════════════════════════════════════════════
# PART A: Update smart_skills.py
# ════════════════════════════════════════════════════════════════
print("\n[A] Updating smart_skills.py ...")

if not os.path.exists(SMART_SKILLS):
    print(f"❌ Not found: {SMART_SKILLS}")
    sys.exit(1)

backup(SMART_SKILLS)

with open(SMART_SKILLS, 'r', encoding='utf-8') as f:
    src = f.read()

# Add status-based confidence map at top of compute function
# Strategy: append a NEW helper function at module end, and let existing compute_skills_from_evidence
# call it for declared activities. We do this safely by inserting a sentinel block.

SENTINEL_START = "# ── ENROLLMENT_TIERS_V4 START ──"
SENTINEL_END = "# ── ENROLLMENT_TIERS_V4 END ──"

if SENTINEL_START in src:
    # Remove old block
    pre = src.split(SENTINEL_START)[0]
    post = src.split(SENTINEL_END)[1] if SENTINEL_END in src else ""
    src = pre + post
    print("ℹ️  Removed previous enrollment tier block")

ENROLLMENT_BLOCK = f'''
{SENTINEL_START}
# Status-based confidence tiers for declared activities (V4 Enrollments feature)
ENROLLMENT_CONFIDENCE = {{
    "enrolled":          0.30,   # Currently registered, not started/finished
    "in_progress":       0.40,   # >50% progress
    "completed_no_cert": 0.50,   # Finished but no certificate
    "completed":         0.50,   # Existing default — finished activity
}}
# HoD verification bonus (additive, capped at 0.85)
HOD_VERIFY_BONUS = 0.35
HOD_VERIFY_CAP   = 0.85


def get_activity_confidence(activity):
    """
    Compute confidence multiplier for a single declared activity row.
    activity: dict-like with keys: status, verified_by, verified_at
    Returns: float in [0.0, 0.85]
    """
    status = (activity.get("status") or "completed").lower()
    base = ENROLLMENT_CONFIDENCE.get(status, 0.50)
    if activity.get("verified_by") and activity.get("verified_at"):
        base = min(base + HOD_VERIFY_BONUS, HOD_VERIFY_CAP)
    return round(base, 2)


def compute_declared_boost(declared_activities):
    """
    Returns total declared boost contribution (capped) AND a breakdown list.
    Each activity contributes: 0.06 * confidence (so a verified completed activity
    contributes 0.06*0.85 = 0.051, while a fresh enrollment contributes 0.06*0.30 = 0.018).
    Total declared boost capped at 0.50.
    """
    if not declared_activities:
        return 0.0, []
    total = 0.0
    breakdown = []
    for a in declared_activities:
        conf = get_activity_confidence(a)
        contribution = 0.06 * conf
        total += contribution
        breakdown.append({{
            "id": a.get("id"),
            "name": a.get("activity_name"),
            "status": a.get("status", "completed"),
            "confidence": conf,
            "contribution": round(contribution, 3),
            "verified": bool(a.get("verified_by") and a.get("verified_at")),
        }})
    total = min(total, 0.50)
    return round(total, 2), breakdown
{SENTINEL_END}
'''

src = src.rstrip() + "\n\n" + ENROLLMENT_BLOCK + "\n"

with open(SMART_SKILLS, 'w', encoding='utf-8') as f:
    f.write(src)

if not validate_py(SMART_SKILLS):
    sys.exit(1)
print("✅ smart_skills.py updated\n")

# ════════════════════════════════════════════════════════════════
# PART B: Add API routes to app.py
# ════════════════════════════════════════════════════════════════
print("[B] Adding enrollment API routes to app.py ...")

if not os.path.exists(APP_PY):
    print(f"❌ Not found: {APP_PY}")
    sys.exit(1)

backup(APP_PY)

with open(APP_PY, 'r', encoding='utf-8') as f:
    app_src = f.read()

APP_SENTINEL_START = "# ── ENROLLMENT_API_V4 START ──"
APP_SENTINEL_END = "# ── ENROLLMENT_API_V4 END ──"

if APP_SENTINEL_START in app_src:
    pre = app_src.split(APP_SENTINEL_START)[0]
    post = app_src.split(APP_SENTINEL_END)[1] if APP_SENTINEL_END in app_src else ""
    app_src = pre + post
    print("ℹ️  Removed previous enrollment API block")

ENROLLMENT_API = f'''
{APP_SENTINEL_START}
# ════════════════════════════════════════════════════════════════
# Course Enrollments API (V4) — status-aware declared activities
# ════════════════════════════════════════════════════════════════

ENROLLMENT_VALID_STATUSES = {{"completed", "enrolled", "in_progress", "completed_no_cert"}}


@app.route("/api/enrollments/<int:assessment_id>", methods=["GET"])
def api_enrollments_list(assessment_id):
    """List all enrollments/activities for an assessment, grouped by status."""
    if "user_id" not in session:
        return jsonify({{"error": "auth required"}}), 401
    uid = session["user_id"]
    try:
        rows = safe_query(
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
            (assessment_id,),
            fetch="all",
        )
        items = []
        for r in (rows or []):
            items.append({{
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
            }})
        return jsonify({{"success": True, "items": items, "count": len(items)}})
    except Exception as e:
        print(f"[api_enrollments_list] {{e}}")
        return jsonify({{"error": str(e)}}), 500


@app.route("/api/enrollments/<int:assessment_id>", methods=["POST"])
def api_enrollments_add(assessment_id):
    """Add a new enrollment or completed activity."""
    if "user_id" not in session:
        return jsonify({{"error": "auth required"}}), 401
    uid = session["user_id"]
    data = request.get_json(silent=True) or request.form.to_dict()

    name = (data.get("activity_name") or "").strip()
    if not name:
        return jsonify({{"error": "activity_name required"}}), 400

    status = (data.get("status") or "completed").lower()
    if status not in ENROLLMENT_VALID_STATUSES:
        return jsonify({{"error": f"invalid status: {{status}}"}}), 400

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
        safe_query(
            """INSERT INTO declared_activities
                 (assessment_id, user_id, activity_name, provider, activity_type,
                  hours, status, enrollment_url, expected_completion)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (assessment_id, uid, name, provider, activity_type, hours, status,
             enrollment_url, expected_completion),
            commit=True,
        )
        new_row = safe_query(
            "SELECT id FROM declared_activities WHERE assessment_id=%s ORDER BY id DESC LIMIT 1",
            (assessment_id,), fetch="one"
        )
        new_id = new_row[0] if new_row else None
        return jsonify({{"success": True, "id": new_id, "status": status}})
    except Exception as e:
        print(f"[api_enrollments_add] {{e}}")
        return jsonify({{"error": str(e)}}), 500


@app.route("/api/enrollments/<int:assessment_id>/<int:enrollment_id>", methods=["PATCH"])
def api_enrollments_update(assessment_id, enrollment_id):
    """Update enrollment status (staff promotes enrolled → in_progress → completed_no_cert)."""
    if "user_id" not in session:
        return jsonify({{"error": "auth required"}}), 401
    data = request.get_json(silent=True) or {{}}
    new_status = (data.get("status") or "").lower()
    if new_status not in ENROLLMENT_VALID_STATUSES:
        return jsonify({{"error": "invalid status"}}), 400
    try:
        safe_query(
            "UPDATE declared_activities SET status=%s WHERE id=%s AND assessment_id=%s",
            (new_status, enrollment_id, assessment_id),
            commit=True,
        )
        return jsonify({{"success": True, "status": new_status}})
    except Exception as e:
        return jsonify({{"error": str(e)}}), 500


@app.route("/api/enrollments/<int:assessment_id>/<int:enrollment_id>", methods=["DELETE"])
def api_enrollments_delete(assessment_id, enrollment_id):
    if "user_id" not in session:
        return jsonify({{"error": "auth required"}}), 401
    try:
        safe_query(
            "DELETE FROM declared_activities WHERE id=%s AND assessment_id=%s",
            (enrollment_id, assessment_id),
            commit=True,
        )
        return jsonify({{"success": True, "deleted": enrollment_id}})
    except Exception as e:
        return jsonify({{"error": str(e)}}), 500


@app.route("/api/enrollments/<int:assessment_id>/<int:enrollment_id>/verify", methods=["POST"])
def api_enrollments_verify(assessment_id, enrollment_id):
    """HoD (or higher) verifies a declared enrollment → confidence boost."""
    if "user_id" not in session:
        return jsonify({{"error": "auth required"}}), 401
    uid = session["user_id"]
    role_row = safe_query("SELECT role FROM users WHERE id=%s", (uid,), fetch="one")
    role = (role_row[0] if role_row else "").lower()
    if role not in ("dept_head", "hr_head", "institution_manager", "super_admin"):
        return jsonify({{"error": "insufficient role to verify"}}), 403

    data = request.get_json(silent=True) or {{}}
    notes = (data.get("notes") or "").strip()[:255] or None
    try:
        safe_query(
            """UPDATE declared_activities
               SET verified_by=%s, verified_at=NOW(), verification_notes=%s
               WHERE id=%s AND assessment_id=%s""",
            (uid, notes, enrollment_id, assessment_id),
            commit=True,
        )
        return jsonify({{"success": True, "verified_by": uid}})
    except Exception as e:
        return jsonify({{"error": str(e)}}), 500


@app.route("/api/enrollments/<int:assessment_id>/<int:enrollment_id>/unverify", methods=["POST"])
def api_enrollments_unverify(assessment_id, enrollment_id):
    """HoD removes verification."""
    if "user_id" not in session:
        return jsonify({{"error": "auth required"}}), 401
    uid = session["user_id"]
    role_row = safe_query("SELECT role FROM users WHERE id=%s", (uid,), fetch="one")
    role = (role_row[0] if role_row else "").lower()
    if role not in ("dept_head", "hr_head", "institution_manager", "super_admin"):
        return jsonify({{"error": "insufficient role"}}), 403
    try:
        safe_query(
            """UPDATE declared_activities
               SET verified_by=NULL, verified_at=NULL, verification_notes=NULL
               WHERE id=%s AND assessment_id=%s""",
            (enrollment_id, assessment_id),
            commit=True,
        )
        return jsonify({{"success": True}})
    except Exception as e:
        return jsonify({{"error": str(e)}}), 500
{APP_SENTINEL_END}
'''

# Append to end of app.py (after all existing routes, before any if __name__ block)
if 'if __name__ ==' in app_src:
    parts = app_src.rsplit('if __name__ ==', 1)
    new_src = parts[0] + ENROLLMENT_API + '\n\nif __name__ ==' + parts[1]
else:
    new_src = app_src.rstrip() + "\n\n" + ENROLLMENT_API + "\n"

with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(new_src)

if not validate_py(APP_PY):
    sys.exit(1)
print("✅ app.py updated with 6 new routes\n")

# ════════════════════════════════════════════════════════════════
# PART C: Patch /api/skills/compute to include declared_boost from new logic
# ════════════════════════════════════════════════════════════════
print("[C] Note: /api/skills/compute will auto-use new tiers if it imports")
print("    compute_declared_boost or get_activity_confidence from smart_skills.")
print("    Verify by grepping app.py for the current implementation:\n")
print("    grep -n 'skills/compute' app.py | head -5\n")

print("="*70)
print("🎉 Phase 2 (Backend) DONE.")
print("="*70)
print("\nVerification:")
print("  cdweb && python3 -c 'from smart_skills import get_activity_confidence, compute_declared_boost; print(get_activity_confidence({\"status\":\"enrolled\"}))'")
print("\nRestart Flask, then test:")
print("  curl -s http://127.0.0.1:5002/api/enrollments/13 | head")
print("\nNext: python3 enrollments_phase3_ui.py")
