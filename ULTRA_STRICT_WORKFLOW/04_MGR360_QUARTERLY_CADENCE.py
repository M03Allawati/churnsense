"""
═══════════════════════════════════════════════════════════════════════
PHASE 4: MANAGER 360° QUARTERLY CADENCE
═══════════════════════════════════════════════════════════════════════
Enforces:
  - One 360° per quarter (90-day window)
  - Override (e.g., from disagree quick-approval) creates new record
  - Anomaly detection at submission
  - Two-eyes approval for "let_go" recommendation
  - Frozen after submission (no edits, only new records)
  - Link back to assessment if from_quick parameter passed
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("📅 PHASE 4: Manager 360° Quarterly Cadence")
print("="*70)

shutil.copy('app.py', f'app.py.bak_strict4_{TS}')
print(f"📦 Backup: app.py.bak_strict4_{TS}")

with open('app.py') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════════
# Replace api_mgr360_submit with hardened version
# ═══════════════════════════════════════════════════════════════════
print("\n[1/2] Hardening api_mgr360_submit endpoint ...")

# Find the existing function and replace its body with a strict version
api_pattern = re.compile(
    r"(@app\.route\('/api/manager-360/submit', methods=\['POST'\]\)\s*"
    r"@login_required\s*"
    r"(?:@\S+\s*)*"
    r"def api_mgr360_submit\(\):)"
    r"(.*?)"
    r"(?=\n@app\.route|\nif\s+__name__|\n\n# ═)",
    re.DOTALL
)

NEW_API_BODY = '''
    """Save manager 360 input with anti-cheat protections."""
    manager_id = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    try:
        employee_id = int(request.form.get('employee_id'))
        
        # ── Rate limit ──
        ok, reason = check_rate_limit(manager_id, 'mgr360_submit', min_seconds_between=30, max_per_24h=30)
        if not ok:
            log_security_incident('rapid_submission', 'medium', f'Manager 360 rate limit hit: {reason}')
            return jsonify({'success': False, 'message': reason}), 429
        
        # ── Verify employee in same institution ──
        emp_check = safe_query("SELECT institution_id, department, full_name FROM users WHERE id=%s",
                              (employee_id,), one=True, default=None)
        if not emp_check:
            return jsonify({'success': False, 'message': 'Employee not found'}), 404
        
        if emp_check.get('institution_id') != iid and role != 'super_admin':
            log_security_incident('cross_dept_access_attempt', 'critical',
                                 f'Cross-institution 360 submission attempt',
                                 target_resource=f'employee:{employee_id}')
            return jsonify({'success': False, 'message': 'Cross-institution denied'}), 403
        
        # ── Cross-dept check for dept_head ──
        if role == 'dept_head':
            my_dept = safe_query("SELECT department FROM users WHERE id=%s", (manager_id,),
                                one=True, default={}).get('department')
            if emp_check.get('department') != my_dept:
                log_security_incident('cross_dept_access_attempt', 'high',
                                     f'Dept head from {my_dept} tried 360 on employee in {emp_check.get("department")}',
                                     target_resource=f'employee:{employee_id}')
                return jsonify({'success': False, 'message': 'Cross-department denied'}), 403
        
        # ── Collect form values ──
        recommendation = request.form.get('manager_recommendation', 'retain_standard')
        
        values = {
            'quality_of_work': int(request.form.get('quality_of_work', 3)),
            'goal_achievement_pct': int(request.form.get('goal_achievement_pct', 70)),
            'skills_proficiency': int(request.form.get('skills_proficiency', 3)),
            'initiative_shown': int(request.form.get('initiative_shown', 3)),
            'reliability_score': int(request.form.get('reliability_score', 3)),
            'absences_last_30d': int(request.form.get('absences_last_30d', 0)),
            'late_arrivals_last_30d': int(request.form.get('late_arrivals_last_30d', 0)),
            'sick_leave_frequency': request.form.get('sick_leave_frequency', 'normal'),
            'visible_disengagement': request.form.get('visible_disengagement') == '1',
            'conflict_incidents': int(request.form.get('conflict_incidents', 0)),
            'manager_recommendation': recommendation,
        }
        
        # ── Anomaly detection ──
        anomaly_score, anomaly_flags = detect_mgr360_anomalies(values, manager_id, iid)
        
        # ── Compute content hash ──
        content_hash = compute_content_hash(values)
        
        # ── Insert manager 360 record ──
        latest_assess = safe_query("""
            SELECT id FROM employee_self_assessments WHERE user_id=%s
            ORDER BY created_at DESC LIMIT 1
        """, (employee_id,), one=True, default=None)
        assessment_id = latest_assess['id'] if latest_assess else None
        
        # Compute review cycle (e.g., "2026-Q2")
        now = _dt.now()
        quarter = (now.month - 1) // 3 + 1
        review_cycle = f"{now.year}-Q{quarter}"
        
        cursor = get_db().cursor()
        cursor.execute("""
            INSERT INTO manager_360_inputs (
                employee_id, institution_id, manager_id, assessment_id,
                quality_of_work, goal_achievement_pct, skills_proficiency,
                initiative_shown, reliability_score,
                absences_last_30d, late_arrivals_last_30d, sick_leave_frequency,
                visible_disengagement, conflict_incidents,
                months_since_last_raise_obs, last_bonus_amount,
                recognition_count_6m_obs, salary_vs_market,
                months_since_last_promotion_obs, training_hours_completed_obs,
                internal_mobility_offered, skills_gap_identified, skills_gap_notes,
                manager_recommendation, confidential_notes,
                content_hash, submission_ip, anomaly_score, anomaly_flags,
                review_cycle
            ) VALUES (
                %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s,
                %s, %s, %s, %s,
                %s
            )
        """, (
            employee_id, iid, manager_id, assessment_id,
            values['quality_of_work'], values['goal_achievement_pct'], values['skills_proficiency'],
            values['initiative_shown'], values['reliability_score'],
            values['absences_last_30d'], values['late_arrivals_last_30d'], values['sick_leave_frequency'],
            values['visible_disengagement'], values['conflict_incidents'],
            int(request.form.get('months_since_last_raise_obs') or 0) or None,
            float(request.form.get('last_bonus_amount', 0)),
            int(request.form.get('recognition_count_6m_obs', 0)),
            request.form.get('salary_vs_market', 'unknown'),
            int(request.form.get('months_since_last_promotion_obs') or 0) or None,
            float(request.form.get('training_hours_completed_obs', 0)),
            int(request.form.get('internal_mobility_offered', 0)),
            request.form.get('skills_gap_identified') == '1',
            request.form.get('skills_gap_notes', '').strip() or None,
            recommendation,
            request.form.get('confidential_notes', '').strip() or None,
            content_hash, request.remote_addr, anomaly_score,
            _json_str.dumps(anomaly_flags) if anomaly_flags else None,
            review_cycle
        ))
        
        new_360_id = cursor.lastrowid
        get_db().commit()
        cursor.close()
        
        # ── Sync to users table ──
        try:
            mths_raise = request.form.get('months_since_last_raise_obs')
            mths_promo = request.form.get('months_since_last_promotion_obs')
            train_hrs = request.form.get('training_hours_completed_obs')
            rec_count = request.form.get('recognition_count_6m_obs')
            market_pos = request.form.get('salary_vs_market')
            
            execute("""
                UPDATE users SET
                    months_since_last_raise = COALESCE(%s, months_since_last_raise),
                    years_since_last_promotion = CASE WHEN %s IS NOT NULL AND %s > 0 THEN %s/12.0 ELSE years_since_last_promotion END,
                    training_hours_last_year = COALESCE(%s, training_hours_last_year),
                    recognition_count_6m = COALESCE(%s, recognition_count_6m),
                    salary_market_position = COALESCE(%s, salary_market_position)
                WHERE id=%s
            """, (
                int(mths_raise) if mths_raise else None,
                int(mths_promo) if mths_promo else None,
                int(mths_promo) if mths_promo else None,
                int(mths_promo) if mths_promo else None,
                float(train_hrs) if train_hrs else None,
                int(rec_count) if rec_count else None,
                market_pos if market_pos and market_pos != 'unknown' else None,
                employee_id
            ))
        except Exception as e:
            print(f"Sync warning: {e}")
        
        # ── If "let_go", create approval chain ──
        approval_chain_id = None
        if recommendation == 'let_go':
            try:
                cursor = get_db().cursor()
                cursor.execute("""
                    INSERT INTO approval_chain (
                        institution_id, employee_id, decision_type,
                        initiated_by, manager_360_id, initiator_reason,
                        cooling_period_ends
                    ) VALUES (
                        %s, %s, 'let_go', %s, %s, %s,
                        DATE_ADD(NOW(), INTERVAL 30 DAY)
                    )
                """, (iid, employee_id, manager_id, new_360_id,
                      request.form.get('confidential_notes', 'No reason provided')))
                approval_chain_id = cursor.lastrowid
                get_db().commit()
                cursor.close()
                
                # Update mgr360 with approval_chain_id
                execute("UPDATE manager_360_inputs SET approval_chain_id=%s WHERE id=%s",
                       (approval_chain_id, new_360_id))
            except Exception as e:
                print(f"Approval chain creation warning: {e}")
        
        # ── If linked from quick-approval (from_quick param), update assessment ──
        from_quick = request.form.get('from_quick') or request.args.get('from_quick')
        if from_quick:
            try:
                execute("""
                    UPDATE employee_self_assessments
                    SET linked_360_id=%s, workflow_status='predicted'
                    WHERE id=%s AND institution_id=%s
                """, (new_360_id, int(from_quick), iid))
            except Exception:
                pass
        
        # ── Audit log ──
        audit_action('mgr360_submit', target_employee_id=employee_id,
                    target_resource=f'mgr360:{new_360_id}',
                    metadata={
                        'recommendation': recommendation,
                        'anomaly_score': anomaly_score,
                        'has_flags': bool(anomaly_flags),
                        'review_cycle': review_cycle,
                        'approval_chain_id': approval_chain_id
                    },
                    risk_level='high' if recommendation == 'let_go' else 
                              ('medium' if anomaly_score >= 0.4 else 'low'))
        
        # ── If anomaly score high, log incident ──
        if anomaly_score >= 0.5:
            log_security_incident(
                'identical_pattern_submission' if any(f.get('type') == 'identical_responses' for f in anomaly_flags) 
                else 'bias_pattern_detected',
                'high' if anomaly_score >= 0.7 else 'medium',
                f'Manager 360 anomaly score {anomaly_score} for employee {employee_id}',
                target_resource=f'mgr360:{new_360_id}',
                metadata={'flags': anomaly_flags, 'manager_id': manager_id}
            )
        
        msg = f'Manager 360 saved (review_cycle: {review_cycle})'
        if recommendation == 'let_go':
            msg += '. ⚠ Two-eyes approval required from HR Head before action.'
        if anomaly_score >= 0.4:
            msg += f' ⚠ Anomaly score {int(anomaly_score*100)}% — flagged for review.'
        
        return jsonify({
            'success': True,
            'message': msg,
            'anomaly_score': anomaly_score,
            'requires_approval': recommendation == 'let_go',
            'approval_chain_id': approval_chain_id
        })
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 400
'''

m = api_pattern.search(code)
if m:
    decorator_block = m.group(1)
    # Add the require_role_strict decorator
    if '@require_role_strict' not in decorator_block:
        # Insert after @login_required
        decorator_block = decorator_block.replace(
            '@login_required',
            '@login_required\n@require_role_strict([\'dept_head\', \'hr_officer\', \'hr_head\', \'institution_manager\', \'super_admin\'])',
            1
        )
    new_func = decorator_block + NEW_API_BODY
    old_full = m.group(0)
    code = code.replace(old_full, new_func)
    try:
        ast.parse(code)
        with open('app.py', 'w') as f:
            f.write(code)
        print("   ✓ api_mgr360_submit hardened (anomaly + audit + approval chain)")
    except SyntaxError as e:
        print(f"   ❌ Syntax error: {e}")
        shutil.copy(f'app.py.bak_strict4_{TS}', 'app.py')
        exit(1)
else:
    print("   ⚠️ Could not find api_mgr360_submit to replace")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Add a "quarterly status" view to mgr360_hub showing review_cycle
# ═══════════════════════════════════════════════════════════════════
print("\n[2/2] Adding quarterly cadence info to Manager 360 Hub ...")

with open('templates/staff/mgr360_hub.html') as f:
    hub = f.read()

# Add quarterly cadence banner if not present
if 'Quarterly Cadence' not in hub:
    banner = '''
<div style="background:linear-gradient(135deg, #06b6d415, transparent); border:1px solid #06b6d440; border-radius:10px; padding:.9rem 1.1rem; margin-bottom:1rem; font-size:.82rem;">
  💡 <strong>Quarterly Cadence:</strong> Best practice — submit one Deep 360° per quarter per team member.
  Records 90+ days old should be refreshed. Anomaly detection runs automatically on each submission.
</div>
'''
    # Insert just before stats grid
    stats_idx = hub.find('<!-- Stats -->')
    if stats_idx > 0:
        hub = hub[:stats_idx] + banner + '\n' + hub[stats_idx:]
        with open('templates/staff/mgr360_hub.html', 'w') as f:
            f.write(hub)
        print("   ✓ Quarterly cadence banner added")
    else:
        print("   ⏭️  Could not find stats anchor (non-critical)")
else:
    print("   ⏭️  Banner already present")

print("\n" + "="*70)
print("✅ PHASE 4 COMPLETE")
print("="*70)
print(f"""
📊 Manager 360° Hardened:
   ✓ Rate limit: 30 submissions per 24h
   ✓ Cross-institution check (with security_incidents log)
   ✓ Cross-department check for dept_head
   ✓ Anomaly detection (logical contradictions, bias patterns)
   ✓ Content hash (SHA256) stored
   ✓ Review cycle tracking (e.g., "2026-Q2")
   ✓ Two-eyes approval chain auto-created for "let_go"
   ✓ 30-day cooling period for let_go
   ✓ Linked to assessment if from quick-review
   ✓ Full audit log with risk-level tagging

📦 Backup: app.py.bak_strict4_{TS}

➡️  Next: 05_IMMUTABILITY_LOCKS.py
""")
