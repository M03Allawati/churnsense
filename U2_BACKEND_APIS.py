"""
═══════════════════════════════════════════════════════════════
U2: BACKEND APIs
═══════════════════════════════════════════════════════════════
Adds all POST/PUT/DELETE endpoints for:
  - Leave: submit, approve, reject
  - Attendance: check-in, check-out
  - Documents: generate (with PDF data)
  - Job Postings: create, close
  - Training: assign, update progress
  - ER Cases: create, update status
  - Interventions: approve/reject (real DB)
  - Employee: update salary
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy('app.py', f'app.py.bak_apis_{TS}')

print("="*70)
print("U2: BACKEND APIs - CRUD endpoints")
print("="*70)

with open('app.py') as f: code = f.read()

# All new API endpoints
NEW_APIS = '''
# ═══════════════════════════════════════════════════════════
# ULTRA APIs - Production-Grade CRUD Endpoints
# ═══════════════════════════════════════════════════════════

# ─── LEAVE REQUESTS ─────────────────────────────────────────
@app.route('/api/leave/submit', methods=['POST'])
@login_required
def api_leave_submit():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        leave_type = request.form.get('leave_type', 'annual')
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        reason = request.form.get('reason', '')
        # Calculate days
        from datetime import datetime as dt
        sd = dt.strptime(start_date, '%Y-%m-%d')
        ed = dt.strptime(end_date, '%Y-%m-%d')
        days = max(1, (ed - sd).days + 1)
        execute("""
            INSERT INTO leave_requests (institution_id, employee_id, leave_type, start_date, end_date, days_requested, reason, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'pending')
        """, (iid, uid, leave_type, start_date, end_date, days, reason))
        return jsonify({'success': True, 'message': 'Leave request submitted successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/leave/<int:req_id>/approve', methods=['POST'])
@login_required
def api_leave_approve(req_id):
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        execute("""
            UPDATE leave_requests SET status='approved', reviewed_by=%s, reviewed_at=NOW()
            WHERE id=%s AND institution_id=%s
        """, (uid, req_id, iid))
        return jsonify({'success': True, 'message': 'Leave approved'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/leave/<int:req_id>/reject', methods=['POST'])
@login_required
def api_leave_reject(req_id):
    iid = session.get('institution_id')
    uid = session.get('user_id')
    notes = request.form.get('notes', '')
    try:
        execute("""
            UPDATE leave_requests SET status='rejected', reviewed_by=%s, reviewed_at=NOW(), review_notes=%s
            WHERE id=%s AND institution_id=%s
        """, (uid, notes, req_id, iid))
        return jsonify({'success': True, 'message': 'Leave rejected'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── ATTENDANCE ─────────────────────────────────────────────
@app.route('/api/attendance/checkin', methods=['POST'])
@login_required
def api_attendance_checkin():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        execute("""
            INSERT INTO attendance_log (institution_id, employee_id, attendance_date, check_in, status)
            VALUES (%s, %s, CURDATE(), NOW(), 'present')
            ON DUPLICATE KEY UPDATE check_in=IFNULL(check_in, NOW())
        """, (iid, uid))
        return jsonify({'success': True, 'message': 'Checked in successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/attendance/checkout', methods=['POST'])
@login_required
def api_attendance_checkout():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        execute("""
            UPDATE attendance_log 
            SET check_out=NOW(), 
                hours_worked=TIMESTAMPDIFF(MINUTE, check_in, NOW())/60.0
            WHERE employee_id=%s AND attendance_date=CURDATE() AND institution_id=%s
        """, (uid, iid))
        return jsonify({'success': True, 'message': 'Checked out successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── DOCUMENTS ──────────────────────────────────────────────
@app.route('/api/documents/generate', methods=['POST'])
@login_required
def api_documents_generate():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        emp_id = request.form.get('employee_id')
        doc_type = request.form.get('document_type', 'employment_letter')
        execute("""
            INSERT INTO generated_documents (institution_id, employee_id, document_type, generated_by)
            VALUES (%s, %s, %s, %s)
        """, (iid, emp_id, doc_type, uid))
        return jsonify({'success': True, 'message': 'Document generated', 'print_url': url_for('document_print', emp_id=emp_id, doc_type=doc_type)})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/document/print/<int:emp_id>/<doc_type>')
@login_required
def document_print(emp_id, doc_type):
    iid = session.get('institution_id')
    employee = safe_query("SELECT * FROM users WHERE id=%s AND institution_id=%s", (emp_id, iid), one=True, default={})
    institution = safe_query("SELECT * FROM institutions WHERE id=%s", (iid,), one=True, default={})
    return render_template('hr_types/print_document.html', 
        employee=employee, institution=institution, doc_type=doc_type,
        generated_at=datetime.now())


# ─── JOB POSTINGS ───────────────────────────────────────────
@app.route('/api/jobs/create', methods=['POST'])
@login_required
def api_jobs_create():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        title = request.form.get('title')
        dept = request.form.get('department', '')
        job_type = request.form.get('job_type', 'full_time')
        salary_min = float(request.form.get('salary_min') or 0)
        salary_max = float(request.form.get('salary_max') or 0)
        description = request.form.get('description', '')
        requirements = request.form.get('requirements', '')
        execute("""
            INSERT INTO job_postings (institution_id, title, department, job_type, salary_min, salary_max, description, requirements, posted_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (iid, title, dept, job_type, salary_min, salary_max, description, requirements, uid))
        return jsonify({'success': True, 'message': 'Job posted successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/jobs/<int:job_id>/close', methods=['POST'])
@login_required
def api_jobs_close(job_id):
    iid = session.get('institution_id')
    try:
        execute("UPDATE job_postings SET status='closed', closed_at=NOW() WHERE id=%s AND institution_id=%s", (job_id, iid))
        return jsonify({'success': True, 'message': 'Job closed'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── TRAINING ASSIGNMENTS ───────────────────────────────────
@app.route('/api/training/assign', methods=['POST'])
@login_required
def api_training_assign():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        emp_id = request.form.get('employee_id')
        course = request.form.get('course_name')
        category = request.form.get('course_category', 'other')
        deadline = request.form.get('deadline') or None
        execute("""
            INSERT INTO training_assignments (institution_id, employee_id, course_name, course_category, assigned_by, deadline)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (iid, emp_id, course, category, uid, deadline))
        return jsonify({'success': True, 'message': 'Training assigned'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/training/<int:assign_id>/complete', methods=['POST'])
@login_required
def api_training_complete(assign_id):
    iid = session.get('institution_id')
    try:
        execute("""
            UPDATE training_assignments SET status='completed', progress_pct=100, completed_at=NOW()
            WHERE id=%s AND institution_id=%s
        """, (assign_id, iid))
        return jsonify({'success': True, 'message': 'Course marked complete'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── ER CASES ───────────────────────────────────────────────
@app.route('/api/er-case/create', methods=['POST'])
@login_required
def api_er_case_create():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        emp_id = request.form.get('employee_id')
        case_type = request.form.get('case_type', 'grievance')
        priority = request.form.get('priority', 'medium')
        subject = request.form.get('subject')
        description = request.form.get('description', '')
        execute("""
            INSERT INTO er_cases (institution_id, employee_id, case_type, priority, subject, description, opened_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (iid, emp_id, case_type, priority, subject, description, uid))
        return jsonify({'success': True, 'message': 'Case opened successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/er-case/<int:case_id>/resolve', methods=['POST'])
@login_required
def api_er_case_resolve(case_id):
    iid = session.get('institution_id')
    notes = request.form.get('notes', '')
    try:
        execute("""
            UPDATE er_cases SET status='resolved', resolved_at=NOW(), resolution_notes=%s
            WHERE id=%s AND institution_id=%s
        """, (notes, case_id, iid))
        return jsonify({'success': True, 'message': 'Case resolved'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── INTERVENTIONS (Real Approve/Reject) ────────────────────
@app.route('/api/intervention/<int:int_id>/approve', methods=['POST'])
@login_required
def api_intervention_approve(int_id):
    iid = session.get('institution_id')
    try:
        # Mark as positive impact by adding note
        execute("""
            UPDATE intervention_history SET notes=CONCAT(IFNULL(notes, ''), '\\n[APPROVED ', NOW(), ']')
            WHERE id=%s AND institution_id=%s
        """, (int_id, iid))
        return jsonify({'success': True, 'message': 'Intervention approved'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/intervention/<int:int_id>/reject', methods=['POST'])
@login_required
def api_intervention_reject(int_id):
    iid = session.get('institution_id')
    try:
        execute("""
            UPDATE intervention_history SET notes=CONCAT(IFNULL(notes, ''), '\\n[REJECTED ', NOW(), ']')
            WHERE id=%s AND institution_id=%s
        """, (int_id, iid))
        return jsonify({'success': True, 'message': 'Intervention rejected'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── EMPLOYEE UPDATES (Salary, etc.) ────────────────────────
@app.route('/api/employee/<int:emp_id>/update-salary', methods=['POST'])
@login_required
def api_employee_update_salary(emp_id):
    iid = session.get('institution_id')
    try:
        new_salary = float(request.form.get('salary'))
        execute("UPDATE users SET salary=%s WHERE id=%s AND institution_id=%s", (new_salary, emp_id, iid))
        return jsonify({'success': True, 'message': 'Salary updated'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# End ULTRA APIs
'''

# Insert before __main__
import re
main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
if main_match and '# End ULTRA APIs' not in code:
    code = code[:main_match.start()] + NEW_APIS + code[main_match.start():]
    print(f"\n   ✅ Inserted {NEW_APIS.count('@app.route')} new API endpoints")
else:
    print("   ⚠️ Already has ULTRA APIs or no main block found")

# Check for jsonify import
if 'from flask import' in code and 'jsonify' not in code.split('from flask import')[1].split('\n')[0]:
    code = code.replace(
        'from flask import',
        'from flask import jsonify,',
        1
    )
    # Avoid double "jsonify"
    code = code.replace('jsonify, jsonify,', 'jsonify,')
    print("   ✅ Added jsonify to flask imports")

# Validate
try:
    ast.parse(code)
    with open('app.py', 'w') as f: f.write(code)
    print("   ✅ app.py syntax VALID")
except SyntaxError as e:
    print(f"   ❌ SYNTAX ERROR: {e}")
    shutil.copy(f'app.py.bak_apis_{TS}', 'app.py')
    exit(1)

print("\n" + "="*70)
print("✅ U2 COMPLETE - Backend APIs ready!")
print(f"↩️ Rollback: cp app.py.bak_apis_{TS} app.py")
print("="*70)
print("\n👉 Next: Run U3_PAGES.py")
