"""
═══════════════════════════════════════════════════════════════
STEP 3: ROUTES + APIs FOR WORKFLOW
═══════════════════════════════════════════════════════════════
Adds:
  - /my-assessment (Staff)
  - /my-profile (Staff personal hub)
  - /dept-head/dashboard
  - /dept-head/team
  - /dept-head/reviews
  - /workflow/decisions (HR Business Partner)
  - APIs for submit/review/predict/decide
  - notify() helper for in-app notifications
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy('app.py', f'app.py.bak_workflow_{TS}')

print("="*70)
print("🛣️  STEP 3: ROUTES + APIs")
print("="*70)

with open('app.py') as f: code = f.read()

NEW_CODE = '''

# ═══════════════════════════════════════════════════════════════
# WORKFLOW: Staff + Department Head + HR Decisions
# ═══════════════════════════════════════════════════════════════

def notify(recipient_id, notif_type, title, message, related_employee_id=None, related_url=None, priority='medium'):
    """Send in-app notification to a user"""
    try:
        iid = session.get('institution_id')
        execute("""
            INSERT INTO notifications 
            (institution_id, recipient_id, notification_type, title, message, related_employee_id, related_url, priority)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (iid, recipient_id, notif_type, title, message, related_employee_id, related_url, priority))
        return True
    except Exception as e:
        print(f"[notify error] {e}")
        return False


# ─── STAFF MEMBER ROUTES ───────────────────────────────────────

@app.route('/my-assessment')
@login_required
def my_assessment():
    """Staff self-assessment form"""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    user = safe_query("SELECT * FROM users WHERE id=%s", (uid,), one=True, default={})
    
    # Check if assessment already submitted recently (within 30 days)
    recent = safe_query("""
        SELECT * FROM employee_self_assessments 
        WHERE user_id=%s AND created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
        ORDER BY created_at DESC LIMIT 1
    """, (uid,), one=True, default=None)
    
    # Past assessments
    history = safe_query("""
        SELECT id, overall_score, risk_level, workflow_status, created_at
        FROM employee_self_assessments 
        WHERE user_id=%s 
        ORDER BY created_at DESC LIMIT 10
    """, (uid,), default=[])
    
    return render_template('staff/my_assessment.html', 
                          user=user, recent=recent, history=history)


@app.route('/api/assessment/submit', methods=['POST'])
@login_required
def api_assessment_submit():
    """Submit a self-assessment"""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    
    try:
        # Get all question scores
        scores = {}
        for key in ['js_q1','js_q2','js_q3','wlb_q1','wlb_q2','mgr_q1','mgr_q2',
                   'cg_q1','cg_q2','cf_q1','em_q1','em_q2']:
            scores[key] = int(request.form.get(key, 3))
        
        open_feedback = request.form.get('open_feedback', '').strip()
        
        # Calculate dimension scores (average of 1-5 questions)
        js_score = (scores['js_q1'] + scores['js_q2'] + scores['js_q3']) / 3
        wlb_score = (scores['wlb_q1'] + scores['wlb_q2']) / 2
        mgr_score = (scores['mgr_q1'] + scores['mgr_q2']) / 2
        cg_score = (scores['cg_q1'] + scores['cg_q2']) / 2
        cf_score = scores['cf_q1']
        em_score = (scores['em_q1'] + scores['em_q2']) / 2
        
        overall_score = (js_score + wlb_score + mgr_score + cg_score + cf_score + em_score) / 6
        
        # Risk level
        if overall_score >= 4: risk_level = 'low'
        elif overall_score >= 3: risk_level = 'medium'
        elif overall_score >= 2: risk_level = 'high'
        else: risk_level = 'critical'
        
        # Insert
        execute("""
            INSERT INTO employee_self_assessments 
            (user_id, institution_id, js_q1, js_q2, js_q3, wlb_q1, wlb_q2,
             mgr_q1, mgr_q2, cg_q1, cg_q2, cf_q1, em_q1, em_q2,
             open_feedback, overall_score, js_score, wlb_score, mgr_score,
             cg_score, cf_score, em_score, risk_level, workflow_status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, 'submitted')
        """, (uid, iid, scores['js_q1'], scores['js_q2'], scores['js_q3'],
              scores['wlb_q1'], scores['wlb_q2'], scores['mgr_q1'], scores['mgr_q2'],
              scores['cg_q1'], scores['cg_q2'], scores['cf_q1'], scores['em_q1'], scores['em_q2'],
              open_feedback, overall_score, js_score, wlb_score, mgr_score,
              cg_score, cf_score, em_score, risk_level))
        
        # Find user's department head and notify them
        user = safe_query("SELECT full_name, department FROM users WHERE id=%s", (uid,), one=True, default={})
        dept_head = safe_query("""
            SELECT id, full_name FROM users 
            WHERE institution_id=%s AND role='dept_head' AND department=%s
            LIMIT 1
        """, (iid, user.get('department')), one=True, default=None)
        
        if dept_head:
            notify(
                recipient_id=dept_head['id'],
                notif_type='assessment_submitted',
                title=f"New self-assessment from {user.get('full_name')}",
                message=f"Risk level: {risk_level.upper()}. Please review.",
                related_employee_id=uid,
                related_url=url_for('dh_reviews'),
                priority='high' if risk_level in ['high','critical'] else 'medium'
            )
        
        return jsonify({'success': True, 'message': 'Assessment submitted successfully',
                       'risk_level': risk_level, 'score': round(overall_score, 2)})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/my-profile')
@login_required
def my_profile():
    """Staff personal profile/hub"""
    uid = session.get('user_id')
    user = safe_query("SELECT * FROM users WHERE id=%s", (uid,), one=True, default={})
    
    # Last assessment
    last_assessment = safe_query("""
        SELECT * FROM employee_self_assessments WHERE user_id=%s 
        ORDER BY created_at DESC LIMIT 1
    """, (uid,), one=True, default=None)
    
    # Leave balance (count approved this year)
    leave_used = safe_query("""
        SELECT IFNULL(SUM(days_requested),0) AS days FROM leave_requests 
        WHERE employee_id=%s AND status='approved' AND YEAR(start_date)=YEAR(NOW())
    """, (uid,), one=True, default={'days':0}).get('days', 0)
    
    # Trainings
    trainings = safe_query("""
        SELECT * FROM training_assignments WHERE employee_id=%s ORDER BY assigned_at DESC LIMIT 5
    """, (uid,), default=[])
    
    # Recognitions received
    recognitions = safe_query("""
        SELECT r.*, u.full_name AS giver_name 
        FROM recognitions r LEFT JOIN users u ON u.id=r.given_by
        WHERE r.employee_id=%s ORDER BY r.awarded_at DESC LIMIT 5
    """, (uid,), default=[])
    
    # Notifications
    notifications = safe_query("""
        SELECT * FROM notifications WHERE recipient_id=%s AND is_read=0
        ORDER BY created_at DESC LIMIT 10
    """, (uid,), default=[])
    
    return render_template('staff/my_profile.html', user=user, last_assessment=last_assessment,
                          leave_used=leave_used, trainings=trainings,
                          recognitions=recognitions, notifications=notifications)


# ─── DEPARTMENT HEAD ROUTES ───────────────────────────────────────

def _require_dept_head(f):
    from functools import wraps
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get('role') not in ['dept_head', 'institution_manager']:
            flash('⛔ Department Head access required', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return wrapper


@app.route('/dept-head/dashboard')
@login_required
@_require_dept_head
def dh_dashboard():
    """Department head main dashboard"""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    user = safe_query("SELECT * FROM users WHERE id=%s", (uid,), one=True, default={})
    dept = user.get('department')
    
    # Team size
    team_size = safe_query("""
        SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND department=%s AND is_active=1 AND role='staff_member'
    """, (iid, dept), one=True, default={'c':0}).get('c', 0)
    
    # Pending reviews
    pending_reviews = safe_query("""
        SELECT COUNT(*) AS c FROM employee_self_assessments esa
        JOIN users u ON u.id=esa.user_id
        WHERE u.department=%s AND esa.workflow_status='submitted'
    """, (dept,), one=True, default={'c':0}).get('c', 0)
    
    # High risk in team
    high_risk = safe_query("""
        SELECT COUNT(*) AS c FROM employee_self_assessments esa
        JOIN users u ON u.id=esa.user_id
        WHERE u.department=%s AND esa.risk_level IN ('high','critical')
        AND esa.created_at >= DATE_SUB(NOW(), INTERVAL 90 DAY)
    """, (dept,), one=True, default={'c':0}).get('c', 0)
    
    # Recent assessments from team
    recent = safe_query("""
        SELECT esa.*, u.full_name AS employee_name, u.email
        FROM employee_self_assessments esa
        JOIN users u ON u.id=esa.user_id
        WHERE u.department=%s
        ORDER BY esa.created_at DESC LIMIT 10
    """, (dept,), default=[])
    
    stats = {
        'team_size': team_size,
        'pending_reviews': pending_reviews,
        'high_risk': high_risk,
        'department': dept
    }
    
    return render_template('staff/dh_dashboard.html', stats=stats, recent=recent, user=user)


@app.route('/dept-head/team')
@login_required
@_require_dept_head
def dh_team():
    """View all team members"""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    user = safe_query("SELECT department FROM users WHERE id=%s", (uid,), one=True, default={})
    dept = user.get('department')
    
    team = safe_query("""
        SELECT u.*, 
               (SELECT MAX(created_at) FROM employee_self_assessments WHERE user_id=u.id) AS last_assessment,
               (SELECT risk_level FROM employee_self_assessments WHERE user_id=u.id ORDER BY created_at DESC LIMIT 1) AS latest_risk,
               (SELECT overall_score FROM employee_self_assessments WHERE user_id=u.id ORDER BY created_at DESC LIMIT 1) AS latest_score,
               TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years
        FROM users u
        WHERE u.institution_id=%s AND u.department=%s AND u.is_active=1 AND u.role='staff_member'
        ORDER BY u.full_name
    """, (iid, dept), default=[])
    
    return render_template('staff/dh_team.html', team=team, dept=dept)


@app.route('/dept-head/reviews')
@login_required
@_require_dept_head
def dh_reviews():
    """Pending assessment reviews"""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    user = safe_query("SELECT department FROM users WHERE id=%s", (uid,), one=True, default={})
    dept = user.get('department')
    
    pending = safe_query("""
        SELECT esa.*, u.full_name AS employee_name, u.email, u.employee_code, u.department,
               TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years
        FROM employee_self_assessments esa
        JOIN users u ON u.id=esa.user_id
        WHERE u.department=%s AND esa.workflow_status='submitted'
        ORDER BY 
            CASE esa.risk_level
                WHEN 'critical' THEN 1
                WHEN 'high' THEN 2
                WHEN 'medium' THEN 3
                ELSE 4
            END,
            esa.created_at DESC LIMIT 30
    """, (dept,), default=[])
    
    return render_template('staff/dh_reviews.html', pending=pending, dept=dept)


@app.route('/dept-head/review/<int:assessment_id>')
@login_required
@_require_dept_head
def dh_review_detail(assessment_id):
    """View single assessment details"""
    iid = session.get('institution_id')
    
    assessment = safe_query("""
        SELECT esa.*, u.full_name AS employee_name, u.email, u.employee_code, u.department, u.role,
               u.hire_date, u.salary, TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years
        FROM employee_self_assessments esa
        JOIN users u ON u.id=esa.user_id
        WHERE esa.id=%s
    """, (assessment_id,), one=True, default=None)
    
    if not assessment:
        flash('Assessment not found', 'error')
        return redirect(url_for('dh_reviews'))
    
    return render_template('staff/dh_review_detail.html', assessment=assessment)


@app.route('/api/dept-head/review', methods=['POST'])
@login_required
def api_dept_head_review():
    """Submit dept head review"""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    
    try:
        assessment_id = int(request.form.get('assessment_id'))
        employee_id = int(request.form.get('employee_id'))
        performance_rating = int(request.form.get('performance_rating'))
        productivity = int(request.form.get('productivity_score', 3))
        teamwork = int(request.form.get('teamwork_score', 3))
        initiative = int(request.form.get('initiative_score', 3))
        manager_notes = request.form.get('manager_notes', '')
        flag_for_hr = request.form.get('flag_for_hr') == 'on'
        flag_reason = request.form.get('flag_reason', '')
        
        # Insert review
        execute("""
            INSERT INTO assessment_reviews
            (institution_id, assessment_id, employee_id, reviewer_id, reviewer_role,
             performance_rating, productivity_score, teamwork_score, initiative_score,
             manager_notes, flag_for_hr, flag_reason)
            VALUES (%s, %s, %s, %s, 'dept_head', %s, %s, %s, %s, %s, %s, %s)
        """, (iid, assessment_id, employee_id, uid, performance_rating,
              productivity, teamwork, initiative, manager_notes, flag_for_hr, flag_reason))
        
        # Update assessment workflow status
        execute("""
            UPDATE employee_self_assessments 
            SET workflow_status='reviewed_by_dept', 
                reviewed_by_dept_at=NOW(), 
                reviewed_by_dept_id=%s
            WHERE id=%s
        """, (uid, assessment_id))
        
        # Notify HR Analyst
        hr_analyst = safe_query("""
            SELECT id FROM users WHERE institution_id=%s 
            AND role='hr_officer' AND hr_officer_type='analyst' LIMIT 1
        """, (iid,), one=True, default=None)
        
        if hr_analyst:
            employee = safe_query("SELECT full_name FROM users WHERE id=%s", (employee_id,), one=True, default={})
            notify(
                recipient_id=hr_analyst['id'],
                notif_type='review_ready',
                title=f"Review ready: {employee.get('full_name')}",
                message=f"Department head reviewed. Run ML prediction.",
                related_employee_id=employee_id,
                related_url=url_for('an_pending_predictions'),
                priority='high' if flag_for_hr else 'medium'
            )
        
        return jsonify({'success': True, 'message': 'Review submitted'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── HR ANALYST WORKFLOW ───────────────────────────────────────

@app.route('/analyst/pending-predictions')
@login_required
@_require_hr_type('analyst', 'business_partner', 'generalist')
def an_pending_predictions():
    """Reviewed assessments ready for ML prediction"""
    iid = session.get('institution_id')
    
    pending = safe_query("""
        SELECT esa.*, u.full_name AS employee_name, u.email, u.department, u.employee_code,
               u.salary, u.hire_date, TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years,
               ar.performance_rating, ar.manager_notes, ar.flag_for_hr
        FROM employee_self_assessments esa
        JOIN users u ON u.id=esa.user_id
        LEFT JOIN assessment_reviews ar ON ar.assessment_id=esa.id
        WHERE u.institution_id=%s AND esa.workflow_status='reviewed_by_dept'
        ORDER BY ar.flag_for_hr DESC, esa.reviewed_by_dept_at DESC LIMIT 30
    """, (iid,), default=[])
    
    return render_template('staff/an_pending_predictions.html', pending=pending)


@app.route('/api/workflow/predict', methods=['POST'])
@login_required
def api_workflow_predict():
    """Mark assessment as predicted (after running ML)"""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        assessment_id = int(request.form.get('assessment_id'))
        prediction_id = request.form.get('prediction_id') or None
        
        execute("""
            UPDATE employee_self_assessments
            SET workflow_status='predicted', predicted_at=NOW(), prediction_id=%s
            WHERE id=%s
        """, (prediction_id, assessment_id))
        
        # Get employee info & notify business partner
        emp = safe_query("""
            SELECT u.id, u.full_name, esa.risk_level FROM employee_self_assessments esa
            JOIN users u ON u.id=esa.user_id WHERE esa.id=%s
        """, (assessment_id,), one=True, default=None)
        
        if emp and emp.get('risk_level') in ['high','critical']:
            bp = safe_query("""
                SELECT id FROM users WHERE institution_id=%s 
                AND role='hr_officer' AND hr_officer_type='business_partner' LIMIT 1
            """, (iid,), one=True, default=None)
            if bp:
                notify(
                    recipient_id=bp['id'],
                    notif_type='decision_needed',
                    title=f"High risk: {emp.get('full_name')}",
                    message=f"Risk: {emp.get('risk_level').upper()}. Decision needed.",
                    related_employee_id=emp.get('id'),
                    related_url=url_for('bp_decisions'),
                    priority='urgent' if emp.get('risk_level')=='critical' else 'high'
                )
        
        return jsonify({'success': True, 'message': 'Marked as predicted'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── BUSINESS PARTNER DECISIONS ───────────────────────────────────

@app.route('/business-partner/decisions')
@login_required
@_require_hr_type('business_partner', 'generalist')
def bp_decisions():
    """Final decision hub for high-risk employees"""
    iid = session.get('institution_id')
    
    pending = safe_query("""
        SELECT esa.*, u.full_name AS employee_name, u.email, u.department, u.employee_code,
               u.salary, u.hire_date, TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years,
               ar.performance_rating, ar.manager_notes, ar.flag_for_hr,
               p.probability, p.risk_level AS ml_risk, p.advice
        FROM employee_self_assessments esa
        JOIN users u ON u.id=esa.user_id
        LEFT JOIN assessment_reviews ar ON ar.assessment_id=esa.id
        LEFT JOIN predictions p ON p.id=esa.prediction_id
        WHERE u.institution_id=%s AND esa.workflow_status='predicted'
        ORDER BY 
            CASE esa.risk_level
                WHEN 'critical' THEN 1
                WHEN 'high' THEN 2
                WHEN 'medium' THEN 3
                ELSE 4
            END, esa.predicted_at DESC LIMIT 30
    """, (iid,), default=[])
    
    return render_template('staff/bp_decisions.html', pending=pending)


@app.route('/api/workflow/decide', methods=['POST'])
@login_required
def api_workflow_decide():
    """Business partner makes final decision"""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        assessment_id = int(request.form.get('assessment_id'))
        employee_id = int(request.form.get('employee_id'))
        action_type = request.form.get('action_type')
        notes = request.form.get('notes', '')
        assigned_to_type = request.form.get('assigned_to_type')
        
        # Update workflow status
        execute("""
            UPDATE employee_self_assessments
            SET workflow_status='action_taken', action_taken_at=NOW(), action_taken_by=%s
            WHERE id=%s
        """, (uid, assessment_id))
        
        # Create intervention record
        execute("""
            INSERT INTO intervention_history
            (institution_id, employee_profile_id, intervention_type, description, applied_by, notes)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (iid, employee_id, action_type, f"Decision from BP review", uid, notes))
        
        # Notify specialist HR officer
        if assigned_to_type:
            specialist = safe_query("""
                SELECT id FROM users WHERE institution_id=%s 
                AND role='hr_officer' AND hr_officer_type=%s LIMIT 1
            """, (iid, assigned_to_type), one=True, default=None)
            
            if specialist:
                emp = safe_query("SELECT full_name FROM users WHERE id=%s", (employee_id,), one=True, default={})
                notify(
                    recipient_id=specialist['id'],
                    notif_type='action_assigned',
                    title=f"Action assigned: {emp.get('full_name')}",
                    message=f"Type: {action_type}. Notes: {notes[:100]}",
                    related_employee_id=employee_id,
                    priority='high'
                )
        
        # Notify employee too
        notify(
            recipient_id=employee_id,
            notif_type='general',
            title="HR has reviewed your assessment",
            message="A retention plan has been created for you. Your HR team will be in touch.",
            priority='medium'
        )
        
        return jsonify({'success': True, 'message': 'Decision recorded'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── NOTIFICATIONS API ───────────────────────────────────────

@app.route('/api/notifications/list')
@login_required
def api_notifications_list():
    """Get user's notifications"""
    uid = session.get('user_id')
    notifs = safe_query("""
        SELECT * FROM notifications WHERE recipient_id=%s
        ORDER BY is_read ASC, created_at DESC LIMIT 20
    """, (uid,), default=[])
    return jsonify({'notifications': [
        {
            'id': n['id'],
            'type': n['notification_type'],
            'title': n['title'],
            'message': n['message'],
            'url': n.get('related_url'),
            'priority': n['priority'],
            'is_read': bool(n['is_read']),
            'created_at': n['created_at'].strftime('%Y-%m-%d %H:%M') if n.get('created_at') else None
        } for n in notifs
    ]})


@app.route('/api/notifications/<int:nid>/read', methods=['POST'])
@login_required
def api_notification_read(nid):
    """Mark notification as read"""
    uid = session.get('user_id')
    try:
        execute("UPDATE notifications SET is_read=1, read_at=NOW() WHERE id=%s AND recipient_id=%s", (nid, uid))
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

'''

# Insert before __main__
main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
if main_match and 'def api_assessment_submit' not in code:
    code = code[:main_match.start()] + NEW_CODE + code[main_match.start():]
    print("\n   ✅ Added workflow routes and APIs")
else:
    if 'def api_assessment_submit' in code:
        print("\n   ℹ️  Routes already exist")
    else:
        print("\n   ⚠️ Could not find __main__ to inject before")

# Validate
try:
    ast.parse(code)
    with open('app.py', 'w') as f: f.write(code)
    print("   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"   ❌ SYNTAX ERROR at line {e.lineno}: {e.msg}")
    shutil.copy(f'app.py.bak_workflow_{TS}', 'app.py')
    exit(1)

# Make sure mkdir for staff templates folder
os.makedirs('templates/staff', exist_ok=True)
print("\n   ✅ templates/staff/ folder ready")

print("\n" + "="*70)
print("✅ STEP 3 COMPLETE")
print("="*70)
print(f"""
Added routes:
  /my-assessment              - Staff self-assessment
  /my-profile                 - Staff personal hub
  /dept-head/dashboard        - DH main page
  /dept-head/team             - View team
  /dept-head/reviews          - Pending reviews
  /dept-head/review/<id>      - Single review
  /analyst/pending-predictions - HR analyst queue
  /business-partner/decisions - BP decision hub

Added APIs:
  /api/assessment/submit
  /api/dept-head/review
  /api/workflow/predict
  /api/workflow/decide
  /api/notifications/list
  /api/notifications/<id>/read

👉 Next: python3 STEP4_STAFF_PAGES.py
↩️ Rollback: cp app.py.bak_workflow_{TS} app.py
""")

