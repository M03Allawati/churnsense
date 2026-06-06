"""
═══════════════════════════════════════════════════════════════════════
PHASE 2: CHEAT DETECTION ENGINE
═══════════════════════════════════════════════════════════════════════
Adds Python helpers to app.py:
  - audit_action(action_type, target_id, metadata)
  - detect_self_assessment_anomalies(answers, duration)
  - detect_mgr360_anomalies(values, manager_id)
  - check_rate_limit(user_id, action_type, window_seconds)
  - log_security_incident(type, severity, description)
  - compute_content_hash(data)
  - require_role_strict(allowed_roles)
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🛡️  PHASE 2: Cheat Detection Engine")
print("="*70)

shutil.copy('app.py', f'app.py.bak_strict2_{TS}')
print(f"📦 Backup: app.py.bak_strict2_{TS}")

with open('app.py') as f:
    code = f.read()

if 'def audit_action' in code:
    print("\n⏭️  Engine already present, skipping")
else:
    ENGINE = '''

# ═══════════════════════════════════════════════════════════════════
# 🛡️ ULTRA STRICT WORKFLOW - Cheat Detection Engine (Phase 2)
# ═══════════════════════════════════════════════════════════════════

import hashlib as _hashlib
import json as _json_str
from datetime import datetime as _dt, timedelta as _td
from functools import wraps as _wraps


def compute_content_hash(data):
    """Compute SHA256 hash of submission data for integrity check."""
    try:
        if isinstance(data, dict):
            normalized = _json_str.dumps(data, sort_keys=True, default=str)
        elif isinstance(data, str):
            normalized = data
        else:
            normalized = str(data)
        return _hashlib.sha256(normalized.encode('utf-8')).hexdigest()
    except Exception:
        return None


def audit_action(action_type, target_employee_id=None, target_resource=None, 
                 metadata=None, risk_level='info'):
    """Log a sensitive action to audit_log table."""
    try:
        from flask import session, request
        actor_id = session.get('user_id')
        if not actor_id:
            return
        actor_role = session.get('role')
        institution_id = session.get('institution_id')
        ip = request.remote_addr if request else None
        ua = request.headers.get('User-Agent', '')[:255] if request else None
        url = request.url[:500] if request else None
        
        meta_json = _json_str.dumps(metadata) if metadata else None
        
        execute("""
            INSERT INTO audit_log
            (institution_id, actor_user_id, actor_role, action_type,
             target_employee_id, target_resource, ip_address, user_agent,
             request_url, metadata, risk_level)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (institution_id, actor_id, actor_role, action_type,
              target_employee_id, target_resource, ip, ua, url, meta_json, risk_level))
    except Exception as e:
        print(f"audit_action warning (non-fatal): {e}")


def log_security_incident(incident_type, severity='medium', description='',
                          target_resource=None, metadata=None):
    """Log a security incident for HR/admin review."""
    try:
        from flask import session, request
        actor_id = session.get('user_id')
        institution_id = session.get('institution_id')
        ip = request.remote_addr if request else None
        meta_json = _json_str.dumps(metadata) if metadata else None
        
        execute("""
            INSERT INTO security_incidents
            (institution_id, actor_user_id, incident_type, severity, 
             description, target_resource, ip_address, metadata)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (institution_id, actor_id, incident_type, severity,
              description, target_resource, ip, meta_json))
    except Exception as e:
        print(f"log_security_incident warning: {e}")


def check_rate_limit(user_id, action_type, min_seconds_between=60, max_per_24h=10):
    """
    Check if user can perform this action. Returns (allowed, reason).
    """
    try:
        recent = safe_query("""
            SELECT last_submission_at, submission_count_24h 
            FROM submission_throttle
            WHERE user_id=%s AND action_type=%s
        """, (user_id, action_type), one=True, default=None)
        
        if recent:
            last_time = recent.get('last_submission_at')
            count_24h = recent.get('submission_count_24h', 0)
            
            if last_time:
                now = _dt.now()
                elapsed = (now - last_time).total_seconds()
                
                # Reset 24h counter if > 24h passed
                if elapsed > 86400:
                    count_24h = 0
                
                if elapsed < min_seconds_between:
                    return False, f"Too rapid. Wait {int(min_seconds_between - elapsed)}s"
                
                if count_24h >= max_per_24h:
                    return False, f"Daily limit ({max_per_24h}) reached for {action_type}"
        
        # Update throttle
        execute("""
            INSERT INTO submission_throttle (user_id, action_type, last_submission_at, submission_count_24h)
            VALUES (%s, %s, NOW(), 1)
            ON DUPLICATE KEY UPDATE
                last_submission_at = NOW(),
                submission_count_24h = IF(TIMESTAMPDIFF(SECOND, last_submission_at, NOW()) > 86400, 1, submission_count_24h + 1)
        """, (user_id, action_type))
        
        return True, None
    except Exception as e:
        print(f"check_rate_limit warning: {e}")
        return True, None  # Fail-open to avoid blocking legit users


def detect_self_assessment_anomalies(answers, duration_seconds=None):
    """
    Detect cheating patterns in self-assessment.
    Returns (anomaly_score 0-1, list of flags).
    """
    score = 0.0
    flags = []
    
    try:
        if not answers or not isinstance(answers, dict):
            return 0.0, []
        
        values = [v for v in answers.values() if v is not None and isinstance(v, (int, float))]
        if len(values) < 5:
            return 0.0, []
        
        # Flag 1: All same value (e.g., all 5/5 or all 3/3)
        unique_vals = set(values)
        if len(unique_vals) == 1:
            score += 0.5
            flags.append({
                'type': 'identical_responses',
                'severity': 'high',
                'detail': f'All {len(values)} answers are the same value: {values[0]}'
            })
        elif len(unique_vals) == 2:
            score += 0.2
            flags.append({
                'type': 'low_variance',
                'severity': 'medium',
                'detail': 'Only 2 distinct values used across all questions'
            })
        
        # Flag 2: Too fast (< 30 seconds for 20 questions = < 1.5s per question)
        if duration_seconds is not None:
            if duration_seconds < 30:
                score += 0.4
                flags.append({
                    'type': 'rapid_submission',
                    'severity': 'high',
                    'detail': f'Completed in {duration_seconds}s (avg < 1.5s/Q)'
                })
            elif duration_seconds < 60:
                score += 0.2
                flags.append({
                    'type': 'fast_submission',
                    'severity': 'medium',
                    'detail': f'Completed in {duration_seconds}s'
                })
        
        # Flag 3: All extreme values (only 1s and 5s, no middle)
        extremes = sum(1 for v in values if v in (1, 5))
        if len(values) > 0 and extremes / len(values) >= 0.9:
            score += 0.2
            flags.append({
                'type': 'all_extremes',
                'severity': 'medium',
                'detail': f'{extremes}/{len(values)} answers are extreme (1 or 5)'
            })
        
        # Flag 4: Pattern detection (alternating like 1,2,1,2 or 5,4,5,4)
        if len(values) >= 6:
            pattern_alternating = all(
                values[i] == values[i-2] for i in range(2, min(10, len(values)))
            )
            if pattern_alternating and len(unique_vals) <= 3:
                score += 0.25
                flags.append({
                    'type': 'mechanical_pattern',
                    'severity': 'medium',
                    'detail': 'Alternating answer pattern detected'
                })
        
        score = min(1.0, score)
    except Exception as e:
        print(f"anomaly detection warning: {e}")
    
    return round(score, 2), flags


def detect_mgr360_anomalies(values, manager_id, institution_id):
    """
    Detect bias/anomaly in Manager 360 submission.
    Returns (anomaly_score 0-1, list of flags).
    """
    score = 0.0
    flags = []
    
    try:
        if not values or not isinstance(values, dict):
            return 0.0, []
        
        # Flag 1: Internal logical contradictions
        quality = values.get('quality_of_work', 3)
        reliability = values.get('reliability_score', 3)
        recommendation = values.get('manager_recommendation', '')
        visible_diseng = values.get('visible_disengagement', False)
        
        # High quality + low reliability is suspicious
        if quality >= 4 and reliability <= 2:
            score += 0.3
            flags.append({
                'type': 'logical_contradiction',
                'severity': 'medium',
                'detail': f'Quality {quality}/5 but Reliability {reliability}/5'
            })
        
        # retain_priority with disengagement signs
        if recommendation == 'retain_priority' and visible_diseng:
            score += 0.4
            flags.append({
                'type': 'logical_contradiction',
                'severity': 'high',
                'detail': 'Retain-Priority recommendation with visible disengagement'
            })
        
        # let_go with high quality scores
        if recommendation == 'let_go' and quality >= 4 and reliability >= 4:
            score += 0.5
            flags.append({
                'type': 'severe_contradiction',
                'severity': 'critical',
                'detail': f'Let-go recommendation but Quality {quality} + Reliability {reliability}'
            })
        
        # Flag 2: Manager's recent rating pattern
        if manager_id and institution_id:
            recent_avg = safe_query("""
                SELECT AVG((quality_of_work + skills_proficiency + initiative_shown + reliability_score) / 4.0) AS avg_rating,
                       COUNT(*) AS cnt
                FROM manager_360_inputs
                WHERE manager_id=%s AND institution_id=%s
                  AND created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
            """, (manager_id, institution_id), one=True, default={})
            
            recent_let_go = safe_query("""
                SELECT COUNT(*) AS cnt
                FROM manager_360_inputs
                WHERE manager_id=%s AND institution_id=%s
                  AND manager_recommendation='let_go'
                  AND created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
            """, (manager_id, institution_id), one=True, default={})
            
            if recent_let_go and (recent_let_go.get('cnt') or 0) >= 3:
                score += 0.3
                flags.append({
                    'type': 'high_let_go_rate',
                    'severity': 'high',
                    'detail': f'Manager issued {recent_let_go.get("cnt")} let-go recommendations in 30 days'
                })
        
        score = min(1.0, score)
    except Exception as e:
        print(f"mgr360 anomaly detection warning: {e}")
    
    return round(score, 2), flags


def is_record_frozen(table, record_id):
    """Check if a record is frozen (read-only)."""
    try:
        if table == 'self_assessment':
            r = safe_query("SELECT is_frozen, workflow_status FROM employee_self_assessments WHERE id=%s",
                          (record_id,), one=True, default={})
        elif table == 'manager_360':
            r = safe_query("SELECT is_frozen FROM manager_360_inputs WHERE id=%s",
                          (record_id,), one=True, default={})
        else:
            return False
        return bool(r.get('is_frozen'))
    except Exception:
        return False


def require_role_strict(allowed_roles):
    """
    Decorator: enforce role with audit + security incident logging on denial.
    Stricter than @login_required + manual check — also catches and logs.
    """
    def decorator(f):
        @_wraps(f)
        def wrapper(*args, **kwargs):
            from flask import session, redirect, url_for, flash, request
            user_role = session.get('role')
            if user_role not in allowed_roles:
                # Log the attempt
                try:
                    log_security_incident(
                        incident_type='privilege_escalation_attempt',
                        severity='high',
                        description=f"User with role '{user_role}' tried to access {request.endpoint}, "
                                    f"required: {allowed_roles}",
                        target_resource=request.url
                    )
                except Exception:
                    pass
                flash('⛔ You do not have permission for this action', 'error')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return wrapper
    return decorator


def require_same_institution(employee_id_param='employee_id'):
    """
    Decorator: ensure target employee is in same institution as actor.
    Prevents cross-institution data access.
    """
    def decorator(f):
        @_wraps(f)
        def wrapper(*args, **kwargs):
            from flask import session, redirect, url_for, flash, request
            actor_inst = session.get('institution_id')
            target_id = kwargs.get(employee_id_param)
            if target_id is None:
                target_id = request.values.get(employee_id_param)
            
            if target_id and actor_inst:
                try:
                    target_inst = safe_query(
                        "SELECT institution_id FROM users WHERE id=%s",
                        (target_id,), one=True, default={}
                    ).get('institution_id')
                    
                    if target_inst and target_inst != actor_inst:
                        # Cross-institution attempt — log it
                        log_security_incident(
                            incident_type='cross_dept_access_attempt',
                            severity='critical',
                            description=f"Cross-institution access: actor inst {actor_inst} tried to access employee in inst {target_inst}",
                            target_resource=f"employee:{target_id}"
                        )
                        flash('⛔ Cross-institution access denied', 'error')
                        return redirect(url_for('dashboard'))
                except Exception as e:
                    print(f"same_institution check warning: {e}")
            return f(*args, **kwargs)
        return wrapper
    return decorator

# ═══════════════════════════════════════════════════════════════════
# END Cheat Detection Engine
# ═══════════════════════════════════════════════════════════════════

'''
    
    # Insert before __main__
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + ENGINE + code[main_match.start():]
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("\n✓ Cheat detection engine added (8 helper functions)")
        except SyntaxError as e:
            print(f"\n❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_strict2_{TS}', 'app.py')
            exit(1)
    else:
        print("\n❌ Could not find __main__ to insert before")
        exit(1)

print("\n" + "="*70)
print("✅ PHASE 2 COMPLETE")
print("="*70)
print(f"""
📊 Helpers added:
   ✓ compute_content_hash(data)
   ✓ audit_action(type, target, metadata)
   ✓ log_security_incident(...)
   ✓ check_rate_limit(user, action)
   ✓ detect_self_assessment_anomalies(answers, duration)
   ✓ detect_mgr360_anomalies(values, manager_id)
   ✓ is_record_frozen(table, id)
   ✓ @require_role_strict(allowed_roles)
   ✓ @require_same_institution(param)

📦 Backup: app.py.bak_strict2_{TS}

➡️  Next: 03_QUICK_APPROVAL_SYSTEM.py
""")
