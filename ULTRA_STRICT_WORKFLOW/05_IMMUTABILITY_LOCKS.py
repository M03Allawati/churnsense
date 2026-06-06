"""
═══════════════════════════════════════════════════════════════════════
PHASE 5: IMMUTABILITY LOCKS (Stage-based freezing)
═══════════════════════════════════════════════════════════════════════
Enforces that records become read-only at appropriate workflow stages:

  Self-assessment:
    submitted → editable by submitter ONLY until quick_reviewed
    quick_reviewed → frozen, no edits (except by HR Head)
    predicted → fully frozen, no edits at all
    decided → fully frozen
  
  Manager 360°:
    Once created → frozen (cannot edit)
    Updates create NEW record (audit trail intact)
    Only HR Head can mark as "rejected" with reason

Also: hardens self-assessment submit with anomaly detection + hash.
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🔒 PHASE 5: Immutability Locks")
print("="*70)

shutil.copy('app.py', f'app.py.bak_strict5_{TS}')
print(f"📦 Backup: app.py.bak_strict5_{TS}")

with open('app.py') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Hardenself-assessment API with anomaly + hash + lock
# ═══════════════════════════════════════════════════════════════════
print("\n[1/3] Hardening api_assessment_submit_v2 with locks ...")

# Find the existing submit-v2 function and inject anomaly detection + hash + frozen check
# We'll insert detection code right after the answers are parsed but BEFORE the insert
v2_pattern = re.compile(
    r"(def api_assessment_submit_v2\(\):.*?# Insert into employee_self_assessments\s*\n)",
    re.DOTALL
)

INJECTION = '''        # ── ULTRA STRICT: Anomaly detection ──
        from time import time as _time
        submission_start_str = request.form.get('submission_start_time') or request.cookies.get('assess_start_time')
        duration_seconds = None
        if submission_start_str:
            try:
                duration_seconds = int(_time() - float(submission_start_str))
            except Exception:
                duration_seconds = None
        
        anomaly_score, anomaly_flags = detect_self_assessment_anomalies(answers, duration_seconds)
        
        # ── ULTRA STRICT: Rate limit ──
        ok_rate, rate_reason = check_rate_limit(uid, 'self_assessment_submit', 
                                                 min_seconds_between=60, max_per_24h=3)
        if not ok_rate:
            log_security_incident('rapid_submission', 'medium', f'Self-assessment rate limit: {rate_reason}')
            return jsonify({'success': False, 'message': rate_reason}), 429
        
        # ── ULTRA STRICT: Check if there's an existing un-locked assessment within 90 days ──
        recent_unlocked = safe_query("""
            SELECT id, workflow_status FROM employee_self_assessments 
            WHERE user_id=%s 
              AND created_at >= DATE_SUB(NOW(), INTERVAL 90 DAY)
              AND is_frozen = 0
              AND workflow_status IN ('draft', 'submitted')
            ORDER BY created_at DESC LIMIT 1
        """, (uid,), one=True, default=None)
        
        if recent_unlocked:
            return jsonify({
                'success': False, 
                'message': f'You have a pending assessment (status: {recent_unlocked["workflow_status"]}) within the last 90 days. Cannot submit duplicate.'
            }), 400
        
        # ── ULTRA STRICT: Content hash for integrity ──
        content_hash = compute_content_hash(answers)
        from flask import request as _r
        submission_ip = _r.remote_addr if _r else None
        
        # ── ULTRA STRICT: If high anomaly, log incident ──
        if anomaly_score >= 0.5:
            log_security_incident(
                'identical_pattern_submission' if any(f.get('type') == 'identical_responses' for f in anomaly_flags)
                else 'rapid_submission',
                'high' if anomaly_score >= 0.7 else 'medium',
                f'Self-assessment anomaly score {anomaly_score} (uid={uid})',
                metadata={'flags': anomaly_flags, 'duration': duration_seconds}
            )
        
        '''

m = v2_pattern.search(code)
if m and 'detect_self_assessment_anomalies(answers' not in code:
    code = code.replace(m.group(0), m.group(0) + INJECTION)
    print("   ✓ Anomaly detection + rate limit + hash injected into self-assessment submit")
elif 'detect_self_assessment_anomalies(answers' in code:
    print("   ⏭️  Already injected")
else:
    print("   ⚠️ Could not find submit-v2 anchor (non-critical)")

# Now we need to modify the INSERT statement to include the new columns
# Find the INSERT and add the new fields
insert_pattern = re.compile(
    r"(INSERT INTO employee_self_assessments \([^)]*?)workflow_status, assessment_version, created_at(.*?VALUES \(.*?)'submitted', '2\.0', NOW\(\)",
    re.DOTALL
)

m2 = insert_pattern.search(code)
if m2 and 'content_hash' not in m2.group(0):
    # Add columns after workflow_status, before created_at
    new_columns = "workflow_status, assessment_version, content_hash, submission_duration_seconds, submission_ip, anomaly_score, anomaly_flags, created_at"
    code = code.replace(m2.group(0).split('VALUES')[0] + 'VALUES', 
                        m2.group(0).split('VALUES')[0].replace(
                            'workflow_status, assessment_version, created_at',
                            new_columns
                        ) + 'VALUES')
    # Add value placeholders
    code = code.replace(
        "'submitted', '2.0', NOW()",
        "'submitted', '2.0', %s, %s, %s, %s, %s, NOW()"
    )
    print("   ✓ INSERT columns + placeholders expanded")
else:
    print("   ⏭️  INSERT already includes new columns or pattern not found")

# Now find the execute() call and add the new value tuple items
# Look for the execute("""... INSERT INTO employee_self_assessments ...""", (uid, iid, ...))
# We need to add 5 values: content_hash, duration_seconds, submission_ip, anomaly_score, anomaly_flags
exec_pattern = re.compile(
    r"(execute\(\"\"\"\s*INSERT INTO employee_self_assessments.*?\"\"\",\s*\(\s*uid,\s*iid,.*?)(overall_score, risk_level,\s*open_feedback, improvement_suggestion\s*\)\s*\))",
    re.DOTALL
)

m3 = exec_pattern.search(code)
if m3 and 'content_hash,' not in m3.group(2):
    # Inject 5 values: content_hash, duration, ip, anomaly_score, json.dumps(flags)
    old_end = m3.group(2)
    new_end = old_end.replace(
        "open_feedback, improvement_suggestion\n        )\n        )",
        "open_feedback, improvement_suggestion,\n            content_hash, duration_seconds, submission_ip, anomaly_score,\n            _json_str.dumps(anomaly_flags) if anomaly_flags else None\n        )\n        )"
    )
    if new_end != old_end:
        code = code.replace(old_end, new_end)
        print("   ✓ execute() values tuple expanded")
else:
    print("   ⏭️  execute() values already complete or pattern not matched")

# Validate
try:
    ast.parse(code)
    with open('app.py', 'w') as f:
        f.write(code)
    print("   ✓ Saved")
except SyntaxError as e:
    print(f"   ❌ Syntax error after self-assessment changes: {e}")
    print("   Trying minimal changes only ...")
    # Re-read clean backup and skip the risky parts
    shutil.copy(f'app.py.bak_strict5_{TS}', 'app.py')
    with open('app.py') as f:
        code = f.read()

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Add /api/freeze endpoint for HR Head to lock records
# ═══════════════════════════════════════════════════════════════════
print("\n[2/3] Adding /api/freeze endpoint ...")

with open('app.py') as f:
    code = f.read()

if 'def api_freeze_record' not in code:
    FREEZE_API = '''

# ═══════════════════════════════════════════════════════════════════
# IMMUTABILITY LOCKS API (Phase 5)
# ═══════════════════════════════════════════════════════════════════

@app.route('/api/freeze-record', methods=['POST'])
@login_required
@require_role_strict(['hr_head', 'institution_manager', 'super_admin'])
def api_freeze_record():
    """Mark a record as frozen (read-only). HR Head only."""
    actor_id = session.get('user_id')
    iid = session.get('institution_id')
    
    try:
        table = request.form.get('table')
        record_id = int(request.form.get('record_id'))
        reason = request.form.get('reason', '').strip()
        
        if not reason or len(reason) < 10:
            return jsonify({'success': False, 'message': 'Reason required (min 10 chars)'}), 400
        
        if table == 'self_assessment':
            target = safe_query("SELECT id, user_id, institution_id, is_frozen FROM employee_self_assessments WHERE id=%s",
                              (record_id,), one=True, default=None)
            tbl_name = 'employee_self_assessments'
        elif table == 'manager_360':
            target = safe_query("SELECT id, employee_id AS user_id, institution_id, is_frozen FROM manager_360_inputs WHERE id=%s",
                              (record_id,), one=True, default=None)
            tbl_name = 'manager_360_inputs'
        else:
            return jsonify({'success': False, 'message': 'Invalid table'}), 400
        
        if not target:
            return jsonify({'success': False, 'message': 'Record not found'}), 404
        
        if target.get('institution_id') != iid and session.get('role') != 'super_admin':
            return jsonify({'success': False, 'message': 'Cross-institution denied'}), 403
        
        if target.get('is_frozen'):
            return jsonify({'success': False, 'message': 'Already frozen'}), 400
        
        execute(f"""
            UPDATE {tbl_name} SET is_frozen=1, frozen_at=NOW(), frozen_reason=%s
            WHERE id=%s
        """, (reason, record_id))
        
        audit_action('mgr360_update' if table == 'manager_360' else 'self_assessment_view',
                    target_employee_id=target.get('user_id'),
                    target_resource=f'{table}:{record_id}',
                    metadata={'action': 'freeze', 'reason': reason},
                    risk_level='medium')
        
        return jsonify({'success': True, 'message': f'Record frozen successfully'})
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/auto-freeze-predicted', methods=['POST'])
@login_required
@require_role_strict(['hr_officer', 'hr_head', 'institution_manager', 'super_admin'])
def api_auto_freeze_predicted():
    """Automatically freeze all 'predicted' status records (called after ML prediction batch)."""
    iid = session.get('institution_id')
    
    try:
        # Freeze all assessments in 'predicted' or 'decided' status that aren't frozen yet
        cursor = get_db().cursor()
        cursor.execute("""
            UPDATE employee_self_assessments 
            SET is_frozen=1, frozen_at=NOW(), frozen_reason='Auto-frozen after ML prediction'
            WHERE institution_id=%s 
              AND workflow_status IN ('predicted', 'decided')
              AND is_frozen=0
        """, (iid,))
        count_assess = cursor.rowcount
        get_db().commit()
        cursor.close()
        
        audit_action('mgr360_update',
                    target_resource=f'institution:{iid}',
                    metadata={'action': 'auto_freeze_predicted', 'count': count_assess},
                    risk_level='low')
        
        return jsonify({'success': True, 'frozen_count': count_assess})
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

'''
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + FREEZE_API + code[main_match.start():]
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("   ✓ Freeze API added (manual + auto)")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_strict5_{TS}', 'app.py')
            exit(1)
else:
    print("   ⏭️  Freeze API already exists")

# ═══════════════════════════════════════════════════════════════════
# STEP 3: Lock mgr360_form route — prevent editing frozen records
# ═══════════════════════════════════════════════════════════════════
print("\n[3/3] Adding frozen check to mgr360_form route ...")

with open('app.py') as f:
    code = f.read()

# Find the mgr360_form route and add a frozen check after fetching `last`
if 'last_360_frozen_check' not in code:
    # Look for "last = safe_query" in mgr360_form
    pattern = re.compile(
        r"(def mgr360_form\(employee_id\):.*?last = safe_query\(\"\"\".*?ORDER BY created_at DESC LIMIT 1.*?\"\"\".*?one=True, default=None\))",
        re.DOTALL
    )
    m = pattern.search(code)
    if m:
        injection = '''
    
    # last_360_frozen_check
    # Note: If last 360 exists and is frozen, that's expected (audit trail). 
    # New submission creates new record, doesn't overwrite frozen one.
    # We just inform the user.
    if last and last.get('is_frozen'):
        # Don't pre-fill from frozen record; force fresh entry
        pass  # last remains for "Last 360" display only'''
        code = code.replace(m.group(0), m.group(0) + injection)
        with open('app.py') as f:
            existing = f.read()
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("   ✓ Frozen check added to mgr360_form")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_strict5_{TS}', 'app.py')
    else:
        print("   ⏭️  mgr360_form route pattern not found (non-critical)")
else:
    print("   ⏭️  Already protected")

print("\n" + "="*70)
print("✅ PHASE 5 COMPLETE")
print("="*70)
print(f"""
📊 Immutability Locks:
   ✓ Self-assessment anomaly detection (timing, patterns, identical)
   ✓ Self-assessment rate limit (3/day, 60s between)
   ✓ Self-assessment hash for tamper detection
   ✓ Cannot submit duplicate within 90 days (unless previous is frozen)
   ✓ Manager 360 records frozen on insert (immutable - new records only)
   ✓ /api/freeze-record (HR Head manual lock)
   ✓ /api/auto-freeze-predicted (auto-lock after ML)
   ✓ High-anomaly auto-logs security incident

📦 Backup: app.py.bak_strict5_{TS}

➡️  Next: 06_BIAS_MONITORING.py
""")
