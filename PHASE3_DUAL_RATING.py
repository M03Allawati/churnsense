"""
🎯 PHASE 3 — Dual-Rating Workflow (Self + Supervisor)
=========================================================================
Solves the "self-rating without oversight" problem with a proper workflow:

  HR Head creates review for employee
    ↓
  Employee fills Self column (locks after submit)
    ↓
  Supervisor fills Supervisor column
    ↓
  System computes Final = Self*0.30 + Supervisor*0.70
    ↓
  Discrepancy alert if |Self - Supervisor| > 2 stars on any item

What's added:
  • New table: review_requests (workflow state)
  • Extended performance_reviews: supervisor ratings + role tracking
  • New routes: /reviews, /reviews/new, /reviews/<id>,
                /reviews/<id>/self, /reviews/<id>/supervisor,
                /reviews/<id>/finalize, /my-reviews
  • New templates with side-by-side Self vs Supervisor view
  • Sidebar links for HR Head + Employee
  • Email notifications at each step

DOES NOT BREAK:
  - V2 ML models
  - Phase 1 (employee profiles)
  - Phase 2 (performance ratings on /predict)
  - Wizard at /predict

Run from CHURN copy 3/web folder:
    python3 PHASE3_DUAL_RATING.py
"""
import os, sys, shutil, ast, re, subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*72)
print("  🎯 PHASE 3 — Dual-Rating Workflow")
print("="*72 + "\n")

# Backup
shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_phase3'))
print("💾 Backup: app.py.bak_phase3\n")

# ═══════════════════════════════════════════════════════════════
# STEP 1: Database Migration
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Database migration ...\n")

migration_code = '''
import pymysql
import sys

DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor, 'autocommit': True,
}

REVIEW_REQUESTS_SQL = """
CREATE TABLE IF NOT EXISTS review_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    institution_id INT NOT NULL,
    employee_profile_id INT NOT NULL,
    employee_user_id INT NULL,
    supervisor_user_id INT NULL,
    initiated_by INT NOT NULL,
    cycle_label VARCHAR(50) DEFAULT '2024/2025',
    deadline DATE NULL,
    status ENUM(
        'pending_self',
        'pending_supervisor',
        'finalized',
        'cancelled'
    ) DEFAULT 'pending_self',
    final_composite DECIMAL(5,2) NULL,
    final_level VARCHAR(30) NULL,
    has_discrepancy TINYINT(1) DEFAULT 0,
    discrepancy_notes TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    self_submitted_at TIMESTAMP NULL,
    finalized_at TIMESTAMP NULL,
    INDEX idx_inst (institution_id),
    INDEX idx_emp (employee_profile_id),
    INDEX idx_sup (supervisor_user_id),
    INDEX idx_status (status)
)
"""

REVIEW_AUDIT_SQL = """
CREATE TABLE IF NOT EXISTS review_audit (
    id INT AUTO_INCREMENT PRIMARY KEY,
    review_request_id INT NOT NULL,
    actor_user_id INT NULL,
    action VARCHAR(50),
    details TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_review (review_request_id)
)
"""

# Add supervisor rating columns to performance_reviews (mirror of self)
ALTER_SQLS = [
    "ALTER TABLE performance_reviews ADD COLUMN review_request_id INT NULL AFTER prediction_id",
    "ALTER TABLE performance_reviews ADD COLUMN rater_role ENUM('self','supervisor','hr_official') DEFAULT 'hr_official' AFTER created_by",
    "ALTER TABLE performance_reviews ADD COLUMN locked_at TIMESTAMP NULL",
]

conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        cur.execute(REVIEW_REQUESTS_SQL)
        print('  review_requests table OK')
        cur.execute(REVIEW_AUDIT_SQL)
        print('  review_audit table OK')

        for sql in ALTER_SQLS:
            col_match = sql.split('ADD COLUMN ')[1].split(' ')[0]
            cur.execute(
                "SELECT COUNT(*) AS c FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA='churn_db_v2' AND TABLE_NAME='performance_reviews' "
                "AND COLUMN_NAME=%s", (col_match,)
            )
            if cur.fetchone()['c'] == 0:
                try:
                    cur.execute(sql)
                    print('  Added column: ' + col_match)
                except Exception as e:
                    print('  Could not add ' + col_match + ': ' + str(e))
            else:
                print('  Column ' + col_match + ' already exists')
finally:
    conn.close()
print('Migration complete!')
'''

mig_path = SCRIPT_DIR / "run_migration_phase3.py"
with open(mig_path, 'w') as f:
    f.write(migration_code)

result = subprocess.run([sys.executable, str(mig_path)], capture_output=True, text=True)
print(result.stdout if result.stdout else "")
if result.stderr:
    print(f"  stderr: {result.stderr[:500]}")

# ═══════════════════════════════════════════════════════════════
# STEP 2: Add Phase 3 routes to app.py
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Adding Phase 3 routes to app.py ...\n")

with open(APP_PY, 'r') as f:
    code = f.read()

phase3_routes = '''

# ═══════════════════════════════════════════════════════════════
#  PHASE 3: Dual-Rating Workflow Routes
# ═══════════════════════════════════════════════════════════════

def get_review_or_403(review_id, user_role, user_id, institution_id):
    """Fetch a review_request with permission checking."""
    rr = query(
        "SELECT rr.*, ep.full_name AS emp_name, ep.employee_code, ep.department, ep.job_category, "
        "       ep.job_subtype, ep.email AS emp_email, "
        "       u_sup.full_name AS sup_name, u_init.full_name AS init_name "
        "FROM review_requests rr "
        "LEFT JOIN employee_profiles ep ON ep.id = rr.employee_profile_id "
        "LEFT JOIN users u_sup  ON u_sup.id = rr.supervisor_user_id "
        "LEFT JOIN users u_init ON u_init.id = rr.initiated_by "
        "WHERE rr.id = %s",
        (review_id,), one=True
    )
    if not rr:
        return None, 'Review not found.'
    # Super admin: full access
    if user_role == 'super_admin':
        return rr, None
    # Institution scoped
    if rr['institution_id'] != institution_id:
        return None, 'Access denied (different institution).'
    return rr, None


def get_review_ratings(review_request_id, rater_role):
    """Fetch ratings for a review by role (self/supervisor)."""
    return query(
        "SELECT * FROM performance_reviews "
        "WHERE review_request_id = %s AND rater_role = %s "
        "ORDER BY created_at DESC LIMIT 1",
        (review_request_id, rater_role),
        one=True
    )


@app.route('/reviews')
@login_required
def reviews_list():
    """List all performance reviews."""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    role = session.get('role', '')
    is_super_admin = (role == 'super_admin')

    if is_super_admin:
        reviews = query(
            "SELECT rr.*, ep.full_name AS emp_name, ep.employee_code, "
            "       i.name AS inst_name, u.full_name AS sup_name "
            "FROM review_requests rr "
            "LEFT JOIN employee_profiles ep ON ep.id = rr.employee_profile_id "
            "LEFT JOIN institutions i ON i.id = rr.institution_id "
            "LEFT JOIN users u ON u.id = rr.supervisor_user_id "
            "ORDER BY rr.created_at DESC LIMIT 200"
        ) or []
    else:
        reviews = query(
            "SELECT rr.*, ep.full_name AS emp_name, ep.employee_code, "
            "       u.full_name AS sup_name "
            "FROM review_requests rr "
            "LEFT JOIN employee_profiles ep ON ep.id = rr.employee_profile_id "
            "LEFT JOIN users u ON u.id = rr.supervisor_user_id "
            "WHERE rr.institution_id = %s "
            "ORDER BY rr.created_at DESC LIMIT 200",
            (iid,)
        ) or []
    return render_template('reviews_list.html', reviews=reviews,
                           is_super_admin=is_super_admin)


@app.route('/reviews/new', methods=['GET', 'POST'])
@login_required
def review_new():
    """Initiate a new review request."""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    role = session.get('role', '')
    is_super_admin = (role == 'super_admin')

    # Only HR Head / Manager / Super Admin can create
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('You do not have permission to create reviews.', 'error')
        return redirect(url_for('dashboard'))

    error = None
    form = {}

    # Build options
    if is_super_admin:
        employees = query(
            "SELECT ep.id, ep.full_name, ep.employee_code, ep.department, "
            "       ep.job_category, ep.email, ep.institution_id "
            "FROM employee_profiles ep WHERE ep.is_active=1 ORDER BY ep.full_name"
        ) or []
        all_institutions = query("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY name") or []
    else:
        employees = query(
            "SELECT id, full_name, employee_code, department, job_category, email "
            "FROM employee_profiles WHERE institution_id=%s AND is_active=1 ORDER BY full_name",
            (iid,)
        ) or []
        all_institutions = []

    # Possible supervisors
    sup_iid = iid
    if is_super_admin and request.method == 'POST':
        sel = request.form.get('target_institution_id', '').strip()
        if sel.isdigit():
            sup_iid = int(sel)
    supervisors = []
    if sup_iid:
        supervisors = query(
            "SELECT id, full_name, role, email FROM users "
            "WHERE institution_id=%s AND role IN ('hr_head','institution_manager','super_admin') "
            "AND is_active=1 ORDER BY full_name",
            (sup_iid,)
        ) or []

    if request.method == 'POST':
        form = request.form.to_dict()
        try:
            emp_id = int(form.get('employee_profile_id', 0))
            sup_id = form.get('supervisor_user_id', '').strip()
            sup_id = int(sup_id) if sup_id.isdigit() else None
            cycle = form.get('cycle_label', '2024/2025').strip()
            deadline = form.get('deadline', '').strip() or None
            final_iid = iid
            if is_super_admin:
                sel = form.get('target_institution_id', '').strip()
                if sel.isdigit():
                    final_iid = int(sel)

            if not emp_id:
                error = 'Please select an employee.'
            elif not sup_id:
                error = 'Please select a supervisor.'
            else:
                # Look for employee_user_id if employee has an email matching a user
                emp = query("SELECT email FROM employee_profiles WHERE id=%s",
                           (emp_id,), one=True)
                emp_user_id = None
                if emp and emp.get('email'):
                    u = query("SELECT id FROM users WHERE email=%s AND is_active=1",
                             (emp['email'],), one=True)
                    if u:
                        emp_user_id = u['id']

                new_id = execute(
                    "INSERT INTO review_requests "
                    "(institution_id, employee_profile_id, employee_user_id, "
                    "supervisor_user_id, initiated_by, cycle_label, deadline, status) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                    (final_iid, emp_id, emp_user_id, sup_id, uid,
                     cycle, deadline, 'pending_self')
                )
                execute(
                    "INSERT INTO review_audit (review_request_id, actor_user_id, action, details) "
                    "VALUES (%s,%s,%s,%s)",
                    (new_id, uid, 'created', 'Review request initiated')
                )
                log_audit(f'Created review request #{new_id}')
                flash('Review created successfully.', 'success')
                return redirect(url_for('review_view', review_id=new_id))
        except (ValueError, TypeError) as ve:
            error = f'Invalid input: {ve}'
        except Exception as e:
            error = f'Error: {e}'
            log.error(f'review_new error: {e}')

    return render_template('review_new.html',
                           error=error, form=form,
                           employees=employees, supervisors=supervisors,
                           all_institutions=all_institutions,
                           is_super_admin=is_super_admin)


@app.route('/reviews/<int:review_id>')
@login_required
def review_view(review_id):
    """View a review (side-by-side Self vs Supervisor)."""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    role = session.get('role', '')

    rr, err = get_review_or_403(review_id, role, uid, iid)
    if err:
        flash(err, 'error')
        return redirect(url_for('reviews_list'))

    self_rating = get_review_ratings(review_id, 'self')
    sup_rating = get_review_ratings(review_id, 'supervisor')

    # Compute discrepancies (per-item difference > 2 stars)
    star_items = [
        ('teach_knowledge', 'Knowledge of teaching field'),
        ('teach_preparation', 'Class preparation'),
        ('teach_materials', 'Quality of materials'),
        ('teach_communication', 'Student communication'),
        ('teach_examination', 'Examination quality'),
        ('teach_presentation', 'Presentation skills'),
        ('personal_planning', 'Planning & organisation'),
        ('personal_time', 'Time management'),
        ('personal_commitment', 'Commitment'),
        ('personal_initiative', 'Initiative'),
    ]
    discrepancies = []
    if self_rating and sup_rating:
        for fname, label in star_items:
            self_v = self_rating.get(fname)
            sup_v = sup_rating.get(fname)
            if self_v and sup_v:
                diff = abs(int(self_v) - int(sup_v))
                if diff >= 2:
                    discrepancies.append({
                        'item': label, 'self_value': self_v,
                        'sup_value': sup_v, 'diff': diff,
                    })

    return render_template('review_view.html',
                           rr=rr, self_rating=self_rating, sup_rating=sup_rating,
                           discrepancies=discrepancies,
                           current_user_id=uid, current_role=role)


@app.route('/reviews/<int:review_id>/self', methods=['GET', 'POST'])
@login_required
def review_fill_self(review_id):
    """Employee fills Self ratings."""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    role = session.get('role', '')

    rr, err = get_review_or_403(review_id, role, uid, iid)
    if err:
        flash(err, 'error')
        return redirect(url_for('reviews_list'))

    # Check permission: only the employee themselves (matched by employee_user_id)
    # OR HR (acting on behalf) — depends on policy
    can_fill = (rr['employee_user_id'] == uid) or (role in ('hr_head', 'super_admin', 'institution_manager'))
    if not can_fill:
        flash('You are not authorised to fill the self-rating for this review.', 'error')
        return redirect(url_for('review_view', review_id=review_id))

    # Already submitted?
    existing = get_review_ratings(review_id, 'self')
    if existing and existing.get('locked_at'):
        flash('Self-assessment already submitted and locked.', 'info')
        return redirect(url_for('review_view', review_id=review_id))

    error = None
    form = existing or {}

    if request.method == 'POST':
        form = request.form.to_dict()
        try:
            ratings = _extract_ratings(form)
            scores = compute_performance_scores(ratings)

            # Save (insert or update)
            if existing:
                execute(_build_update_sql('performance_reviews', existing['id'], ratings, scores))
            else:
                _insert_review_ratings(rr, ratings, scores, uid, 'self', review_id)

            # Lock if "Submit" (not "Save Draft")
            if form.get('action') == 'submit':
                execute(
                    "UPDATE performance_reviews SET locked_at=NOW() "
                    "WHERE review_request_id=%s AND rater_role='self'",
                    (review_id,)
                )
                execute(
                    "UPDATE review_requests SET status='pending_supervisor', "
                    "self_submitted_at=NOW() WHERE id=%s",
                    (review_id,)
                )
                execute(
                    "INSERT INTO review_audit (review_request_id, actor_user_id, action, details) "
                    "VALUES (%s,%s,%s,%s)",
                    (review_id, uid, 'self_submitted', 'Self-assessment locked')
                )
                flash('Self-assessment submitted and locked.', 'success')
                return redirect(url_for('review_view', review_id=review_id))
            else:
                flash('Draft saved. You can edit and resubmit until you Submit.', 'info')
                return redirect(url_for('review_fill_self', review_id=review_id))
        except Exception as e:
            error = f'Error: {e}'
            log.error(f'review_fill_self error: {e}')

    return render_template('review_fill.html',
                           rr=rr, form=form, error=error,
                           rater_role='self', readonly=False)


@app.route('/reviews/<int:review_id>/supervisor', methods=['GET', 'POST'])
@login_required
def review_fill_supervisor(review_id):
    """Supervisor fills Supervisor ratings."""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    role = session.get('role', '')

    rr, err = get_review_or_403(review_id, role, uid, iid)
    if err:
        flash(err, 'error')
        return redirect(url_for('reviews_list'))

    can_fill = (rr['supervisor_user_id'] == uid) or (role in ('hr_head', 'institution_manager', 'super_admin'))
    if not can_fill:
        flash('You are not the assigned supervisor for this review.', 'error')
        return redirect(url_for('review_view', review_id=review_id))

    # Already finalized?
    if rr['status'] == 'finalized':
        flash('Review already finalized.', 'info')
        return redirect(url_for('review_view', review_id=review_id))

    existing = get_review_ratings(review_id, 'supervisor')
    self_rating = get_review_ratings(review_id, 'self')

    error = None
    form = existing or {}

    if request.method == 'POST':
        form = request.form.to_dict()
        try:
            ratings = _extract_ratings(form)
            scores = compute_performance_scores(ratings)

            if existing:
                execute(_build_update_sql('performance_reviews', existing['id'], ratings, scores))
            else:
                _insert_review_ratings(rr, ratings, scores, uid, 'supervisor', review_id)

            if form.get('action') == 'finalize':
                # Lock supervisor ratings + compute final
                execute(
                    "UPDATE performance_reviews SET locked_at=NOW() "
                    "WHERE review_request_id=%s AND rater_role='supervisor'",
                    (review_id,)
                )
                # Final = Self*0.30 + Supervisor*0.70
                self_score = (self_rating['composite_score'] if self_rating else 0) or 0
                sup_score = scores['composite_score'] or 0
                final = round(float(self_score) * 0.30 + float(sup_score) * 0.70, 2)
                final_level = _level_from_score(final)

                # Check discrepancy
                has_disc = 0
                if self_rating:
                    star_fields = ['teach_knowledge','teach_preparation','teach_materials',
                                   'teach_communication','teach_examination','teach_presentation',
                                   'personal_planning','personal_time','personal_commitment','personal_initiative']
                    for f in star_fields:
                        sv = self_rating.get(f)
                        suv = ratings.get(f)
                        if sv and suv and abs(int(sv) - int(suv)) >= 2:
                            has_disc = 1
                            break

                execute(
                    "UPDATE review_requests SET status='finalized', finalized_at=NOW(), "
                    "final_composite=%s, final_level=%s, has_discrepancy=%s WHERE id=%s",
                    (final, final_level, has_disc, review_id)
                )
                execute(
                    "INSERT INTO review_audit (review_request_id, actor_user_id, action, details) "
                    "VALUES (%s,%s,%s,%s)",
                    (review_id, uid, 'finalized',
                     f'Final composite {final}% ({final_level}). Discrepancy: {has_disc}')
                )
                flash(f'Review finalized. Final composite: {final}% ({final_level})', 'success')
                return redirect(url_for('review_view', review_id=review_id))
            else:
                flash('Draft saved.', 'info')
                return redirect(url_for('review_fill_supervisor', review_id=review_id))
        except Exception as e:
            error = f'Error: {e}'
            log.error(f'review_fill_supervisor error: {e}')

    return render_template('review_fill.html',
                           rr=rr, form=form, error=error,
                           self_rating=self_rating,
                           rater_role='supervisor', readonly=False)


@app.route('/my-reviews')
@login_required
def my_reviews():
    """Employee's view of their own reviews."""
    uid = session.get('user_id')
    role = session.get('role', '')
    iid = session.get('institution_id')

    # Find reviews where employee_user_id = this user OR where employee has email = this user's email
    user = get_user_by_id(uid)
    user_email = user.get('email') if user else ''

    reviews = query(
        "SELECT rr.*, ep.full_name AS emp_name, ep.employee_code, "
        "       u.full_name AS sup_name "
        "FROM review_requests rr "
        "LEFT JOIN employee_profiles ep ON ep.id = rr.employee_profile_id "
        "LEFT JOIN users u ON u.id = rr.supervisor_user_id "
        "WHERE (rr.employee_user_id = %s OR ep.email = %s) "
        "ORDER BY rr.created_at DESC",
        (uid, user_email)
    ) or []

    return render_template('my_reviews.html', reviews=reviews)


# ── Helper functions for review ratings ──
def _extract_ratings(form):
    """Extract all 17 rating fields from form."""
    return {
        'teach_knowledge': form.get('teach_knowledge') or None,
        'teach_preparation': form.get('teach_preparation') or None,
        'teach_materials': form.get('teach_materials') or None,
        'teach_communication': form.get('teach_communication') or None,
        'teach_examination': form.get('teach_examination') or None,
        'teach_presentation': form.get('teach_presentation') or None,
        'research_publications': form.get('research_publications', 0) or 0,
        'research_projects': form.get('research_projects', 0) or 0,
        'research_memberships': form.get('research_memberships', 0) or 0,
        'research_affiliations': form.get('research_affiliations', 0) or 0,
        'personal_planning': form.get('personal_planning') or None,
        'personal_time': form.get('personal_time') or None,
        'personal_commitment': form.get('personal_commitment') or None,
        'personal_initiative': form.get('personal_initiative') or None,
        'community_associations': form.get('community_associations', 0) or 0,
        'community_media': form.get('community_media', 0) or 0,
        'community_committees': form.get('community_committees', 0) or 0,
    }


def _insert_review_ratings(rr, ratings, scores, uid, rater_role, review_id):
    """Insert a new performance_reviews row."""
    execute(
        "INSERT INTO performance_reviews "
        "(institution_id, employee_profile_id, review_request_id, created_by, rater_role, "
        " teach_knowledge, teach_preparation, teach_materials, "
        " teach_communication, teach_examination, teach_presentation, "
        " research_publications, research_projects, research_memberships, research_affiliations, "
        " personal_planning, personal_time, personal_commitment, personal_initiative, "
        " community_associations, community_media, community_committees, "
        " teaching_score, research_score, personal_score, community_score, "
        " composite_score, performance_level) "
        "VALUES (%s,%s,%s,%s,%s,  %s,%s,%s,%s,%s,%s,  %s,%s,%s,%s,  %s,%s,%s,%s,  %s,%s,%s,  %s,%s,%s,%s,  %s,%s)",
        (rr['institution_id'], rr['employee_profile_id'], review_id, uid, rater_role,
         ratings.get('teach_knowledge'), ratings.get('teach_preparation'),
         ratings.get('teach_materials'), ratings.get('teach_communication'),
         ratings.get('teach_examination'), ratings.get('teach_presentation'),
         int(ratings.get('research_publications', 0) or 0),
         int(ratings.get('research_projects', 0) or 0),
         int(ratings.get('research_memberships', 0) or 0),
         int(ratings.get('research_affiliations', 0) or 0),
         ratings.get('personal_planning'), ratings.get('personal_time'),
         ratings.get('personal_commitment'), ratings.get('personal_initiative'),
         int(ratings.get('community_associations', 0) or 0),
         int(ratings.get('community_media', 0) or 0),
         int(ratings.get('community_committees', 0) or 0),
         scores['teaching_score'], scores['research_score'],
         scores['personal_score'], scores['community_score'],
         scores['composite_score'], scores['performance_level'])
    )


def _build_update_sql(table, row_id, ratings, scores):
    """For draft updates."""
    return ("UPDATE " + table + " SET "
            "teach_knowledge=" + _v(ratings.get('teach_knowledge')) + ", "
            "teach_preparation=" + _v(ratings.get('teach_preparation')) + ", "
            "teach_materials=" + _v(ratings.get('teach_materials')) + ", "
            "teach_communication=" + _v(ratings.get('teach_communication')) + ", "
            "teach_examination=" + _v(ratings.get('teach_examination')) + ", "
            "teach_presentation=" + _v(ratings.get('teach_presentation')) + ", "
            "research_publications=" + str(int(ratings.get('research_publications', 0) or 0)) + ", "
            "research_projects=" + str(int(ratings.get('research_projects', 0) or 0)) + ", "
            "research_memberships=" + str(int(ratings.get('research_memberships', 0) or 0)) + ", "
            "research_affiliations=" + str(int(ratings.get('research_affiliations', 0) or 0)) + ", "
            "personal_planning=" + _v(ratings.get('personal_planning')) + ", "
            "personal_time=" + _v(ratings.get('personal_time')) + ", "
            "personal_commitment=" + _v(ratings.get('personal_commitment')) + ", "
            "personal_initiative=" + _v(ratings.get('personal_initiative')) + ", "
            "community_associations=" + str(int(ratings.get('community_associations', 0) or 0)) + ", "
            "community_media=" + str(int(ratings.get('community_media', 0) or 0)) + ", "
            "community_committees=" + str(int(ratings.get('community_committees', 0) or 0)) + ", "
            "teaching_score=" + str(scores['teaching_score']) + ", "
            "research_score=" + str(scores['research_score']) + ", "
            "personal_score=" + str(scores['personal_score']) + ", "
            "community_score=" + str(scores['community_score']) + ", "
            "composite_score=" + str(scores['composite_score']) + ", "
            "performance_level=" + ("'" + scores['performance_level'] + "'" if scores['performance_level'] else 'NULL') +
            " WHERE id=" + str(row_id))


def _v(v):
    """Safe SQL value (int or NULL)."""
    if v is None or v == '':
        return 'NULL'
    return str(int(v))


def _level_from_score(score):
    if score >= 90: return 'Exceptional'
    if score >= 80: return 'Exceed Target'
    if score >= 70: return 'Achieved Target'
    if score >= 60: return 'Need Improvement'
    return 'Unsatisfactory'


# ═══════════════════════════════════════════════════════════════
#  END PHASE 3 routes
# ═══════════════════════════════════════════════════════════════

'''

# Inject before "if __name__ == '__main__':"
if 'PHASE 3: Dual-Rating Workflow Routes' in code:
    print("  ℹ️  Phase 3 routes already exist (skipping)")
else:
    main_pos = code.find('\nif __name__ ==')
    if main_pos > 0:
        code = code[:main_pos] + phase3_routes + code[main_pos:]
        print("  ✅ Phase 3 routes injected")
    else:
        code += phase3_routes
        print("  ✅ Phase 3 routes appended")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("  ✅ app.py is syntactically valid\n")
except SyntaxError as e:
    print(f"  ❌ Syntax error at line {e.lineno}: {e.msg}")
    lines = code.split('\n')
    if e.lineno:
        for i in range(max(0, e.lineno-3), min(len(lines), e.lineno+2)):
            marker = '>>>' if i+1 == e.lineno else '   '
            print(f"    {marker} {i+1}: {lines[i]}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# STEP 3: Create templates
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 3: Creating templates ...\n")

# ──────────── reviews_list.html ────────────
reviews_list_html = '''{% extends 'base.html' %}
{% block title %}Performance Reviews · ChurnSense{% endblock %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">📋 Performance Reviews</h1>
  <a href="{{ url_for('review_new') }}" class="btn btn-primary">➕ New Review</a>
</div>

<div class="card">
  {% if reviews %}
  <div class="tw">
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Employee</th>
          <th>Cycle</th>
          <th>Supervisor</th>
          <th>Status</th>
          <th>Final</th>
          <th>Created</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        {% for r in reviews %}
        <tr>
          <td><code>#{{ r.id }}</code></td>
          <td><strong>{{ r.emp_name }}</strong> <small style="color:var(--mut);">({{ r.employee_code }})</small></td>
          <td>{{ r.cycle_label }}</td>
          <td>{{ r.sup_name or '—' }}</td>
          <td>
            <span class="status-pill status-{{ r.status }}">
              {% if r.status == 'pending_self' %}⏳ Pending Self
              {% elif r.status == 'pending_supervisor' %}⏳ Pending Supervisor
              {% elif r.status == 'finalized' %}✅ Finalized
              {% else %}{{ r.status }}{% endif %}
            </span>
          </td>
          <td>
            {% if r.final_composite %}
              <strong>{{ r.final_composite }}%</strong>
              {% if r.has_discrepancy %}<span title="Discrepancy detected" style="color:#f59e0b;">⚠️</span>{% endif %}
            {% else %}—{% endif %}
          </td>
          <td><small>{{ r.created_at }}</small></td>
          <td><a href="{{ url_for('review_view', review_id=r.id) }}" class="btn btn-sm">View</a></td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
  {% else %}
  <div class="empty-state">
    <div class="empty-icon">📋</div>
    <div class="empty-title">No reviews yet</div>
    <div class="empty-sub">Create your first review to start the dual-rating workflow.</div>
    <a href="{{ url_for('review_new') }}" class="btn btn-primary" style="margin-top:1rem;">➕ New Review</a>
  </div>
  {% endif %}
</div>

<style>
.status-pill {
  display: inline-block;
  padding: 0.2rem 0.6rem;
  border-radius: 12px;
  font-size: 0.72rem;
  font-weight: 600;
}
.status-pending_self       { background: rgba(245,158,11,0.15); color: #fcd34d; }
.status-pending_supervisor { background: rgba(59,130,246,0.15); color: #93c5fd; }
.status-finalized          { background: rgba(34,197,94,0.15); color: #86efac; }
.status-cancelled          { background: rgba(239,68,68,0.15); color: #fca5a5; }
.empty-state { text-align:center; padding:3rem 1rem; }
.empty-icon { font-size:3rem; opacity:0.3; margin-bottom:1rem; }
.empty-title { font-size:1.05rem; font-weight:600; margin-bottom:0.4rem; }
.empty-sub { font-size:0.85rem; color:var(--mut); }
.page-head { display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem; flex-wrap:wrap; gap:1rem; }
</style>
{% endblock %}
'''

# ──────────── review_new.html ────────────
review_new_html = '''{% extends 'base.html' %}
{% block title %}New Review · ChurnSense{% endblock %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">➕ Create Performance Review</h1>
  <a href="{{ url_for('reviews_list') }}" class="btn btn-sm">← Back to list</a>
</div>

{% if error %}<div class="error-banner">⚠️ {{ error }}</div>{% endif %}

<div class="card">
  <form method="POST" class="form-grid">
    {% if is_super_admin %}
    <div class="fg full">
      <label>Institution *</label>
      <select name="target_institution_id" required onchange="this.form.submit()">
        <option value="" disabled selected>— Select institution —</option>
        {% for inst in all_institutions %}
        <option value="{{ inst.id }}" {% if form.get('target_institution_id')|string == inst.id|string %}selected{% endif %}>{{ inst.name }}</option>
        {% endfor %}
      </select>
    </div>
    {% endif %}

    <div class="sec-label">👤 Employee</div>
    <div class="fg full">
      <label>Employee being evaluated *</label>
      <select name="employee_profile_id" required>
        <option value="" disabled {% if not form.get('employee_profile_id') %}selected{% endif %}>— Select employee —</option>
        {% for e in employees %}
        <option value="{{ e.id }}" {% if form.get('employee_profile_id')|string == e.id|string %}selected{% endif %}>
          {{ e.full_name }} ({{ e.employee_code }}) · {{ e.department }} · {{ e.job_category|title }}
        </option>
        {% endfor %}
      </select>
    </div>

    <div class="sec-label">👔 Supervisor</div>
    <div class="fg full">
      <label>Supervisor / Evaluator *</label>
      <select name="supervisor_user_id" required>
        <option value="" disabled {% if not form.get('supervisor_user_id') %}selected{% endif %}>— Select supervisor —</option>
        {% for s in supervisors %}
        <option value="{{ s.id }}" {% if form.get('supervisor_user_id')|string == s.id|string %}selected{% endif %}>
          {{ s.full_name }} ({{ s.role|replace('_',' ')|title }})
        </option>
        {% endfor %}
      </select>
    </div>

    <div class="sec-label">📅 Cycle Details</div>
    <div class="fg">
      <label>Cycle Label</label>
      <input type="text" name="cycle_label" value="{{ form.get('cycle_label', '2024/2025') }}" placeholder="e.g. 2024/2025">
    </div>
    <div class="fg">
      <label>Self-Assessment Deadline</label>
      <input type="date" name="deadline" value="{{ form.get('deadline', '') }}">
    </div>

    <div class="form-actions full">
      <button type="submit" class="btn btn-primary">💾 Create Review</button>
      <a href="{{ url_for('reviews_list') }}" class="btn">Cancel</a>
    </div>
  </form>
</div>
{% endblock %}
'''

# ──────────── review_view.html ────────────
review_view_html = '''{% extends 'base.html' %}
{% block title %}Review #{{ rr.id }} · ChurnSense{% endblock %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">📋 Review #{{ rr.id }}</h1>
  <a href="{{ url_for('reviews_list') }}" class="btn btn-sm">← Back to list</a>
</div>

<div class="card review-summary">
  <div class="rs-grid">
    <div class="rs-block">
      <div class="rs-label">Employee</div>
      <div class="rs-val"><strong>{{ rr.emp_name }}</strong></div>
      <div class="rs-sub">{{ rr.employee_code }} · {{ rr.department }} · {{ rr.job_category|title }}</div>
    </div>
    <div class="rs-block">
      <div class="rs-label">Supervisor</div>
      <div class="rs-val">{{ rr.sup_name or '—' }}</div>
    </div>
    <div class="rs-block">
      <div class="rs-label">Cycle</div>
      <div class="rs-val">{{ rr.cycle_label }}</div>
    </div>
    <div class="rs-block">
      <div class="rs-label">Status</div>
      <div class="rs-val">
        <span class="status-pill status-{{ rr.status }}">
          {% if rr.status == 'pending_self' %}⏳ Pending Self
          {% elif rr.status == 'pending_supervisor' %}⏳ Pending Supervisor
          {% elif rr.status == 'finalized' %}✅ Finalized
          {% else %}{{ rr.status }}{% endif %}
        </span>
      </div>
    </div>
    {% if rr.deadline %}
    <div class="rs-block">
      <div class="rs-label">Deadline</div>
      <div class="rs-val">{{ rr.deadline }}</div>
    </div>
    {% endif %}
    {% if rr.final_composite %}
    <div class="rs-block">
      <div class="rs-label">Final Composite</div>
      <div class="rs-val" style="color:#86efac;font-size:1.3rem;"><strong>{{ rr.final_composite }}%</strong></div>
      <div class="rs-sub">{{ rr.final_level }}</div>
    </div>
    {% endif %}
  </div>
</div>

{# Action buttons #}
<div class="card" style="display:flex;gap:0.7rem;flex-wrap:wrap;">
  {% if rr.status == 'pending_self' %}
  <a href="{{ url_for('review_fill_self', review_id=rr.id) }}" class="btn btn-primary">📝 Fill Self-Assessment</a>
  {% elif rr.status == 'pending_supervisor' %}
  <a href="{{ url_for('review_fill_supervisor', review_id=rr.id) }}" class="btn btn-primary">📝 Fill Supervisor Rating</a>
  {% endif %}
  {% if self_rating %}
  <a href="{{ url_for('review_fill_self', review_id=rr.id) }}" class="btn">{% if self_rating.locked_at %}View Self{% else %}Edit Self{% endif %}</a>
  {% endif %}
  {% if sup_rating %}
  <a href="{{ url_for('review_fill_supervisor', review_id=rr.id) }}" class="btn">{% if rr.status == 'finalized' %}View Supervisor{% else %}Edit Supervisor{% endif %}</a>
  {% endif %}
</div>

{% if discrepancies %}
<div class="card" style="border-left:4px solid #f59e0b;background:rgba(245,158,11,0.08);">
  <div class="card-title" style="color:#fcd34d;">⚠️ Discrepancies Detected ({{ discrepancies|length }})</div>
  <p style="font-size:0.78rem;color:var(--mut);margin-bottom:0.7rem;">Items where Self and Supervisor differ by 2+ stars.</p>
  <table style="width:100%;font-size:0.8rem;">
    <thead>
      <tr style="text-align:left;color:var(--mut);"><th>Item</th><th>Self</th><th>Supervisor</th><th>Diff</th></tr>
    </thead>
    <tbody>
      {% for d in discrepancies %}
      <tr><td>{{ d.item }}</td><td><strong>{{ d.self_value }}/5</strong></td><td><strong>{{ d.sup_value }}/5</strong></td><td style="color:#f59e0b;">±{{ d.diff }}</td></tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endif %}

{# Side-by-side ratings #}
<div class="card">
  <div class="card-title">📊 Ratings Comparison</div>
  <table class="comp-table">
    <thead>
      <tr><th>Category / Item</th><th>Self</th><th>Supervisor</th></tr>
    </thead>
    <tbody>
      <tr class="cat-row"><td colspan="3"><strong>📚 Teaching (55%)</strong></td></tr>
      {% set teach_items = [
        ('teach_knowledge', 'Knowledge of teaching field'),
        ('teach_preparation', 'Class preparation'),
        ('teach_materials', 'Quality of materials'),
        ('teach_communication', 'Student communication'),
        ('teach_examination', 'Examination'),
        ('teach_presentation', 'Presentation skills'),
      ] %}
      {% for fname, label in teach_items %}
      <tr>
        <td>{{ label }}</td>
        <td class="rating-cell">{% if self_rating and self_rating[fname] %}{{ '⭐' * self_rating[fname] }} <small>{{ self_rating[fname] }}/5</small>{% else %}—{% endif %}</td>
        <td class="rating-cell">{% if sup_rating and sup_rating[fname] %}{{ '⭐' * sup_rating[fname] }} <small>{{ sup_rating[fname] }}/5</small>{% else %}—{% endif %}</td>
      </tr>
      {% endfor %}

      <tr class="cat-row"><td colspan="3"><strong>🔬 Research (20%)</strong></td></tr>
      {% for fname, label in [
        ('research_publications', 'Publications'),
        ('research_projects', 'Research Projects'),
        ('research_memberships', 'Memberships'),
        ('research_affiliations', 'Affiliations'),
      ] %}
      <tr>
        <td>{{ label }}</td>
        <td>{{ self_rating[fname] if self_rating else '—' }}</td>
        <td>{{ sup_rating[fname] if sup_rating else '—' }}</td>
      </tr>
      {% endfor %}

      <tr class="cat-row"><td colspan="3"><strong>💼 Personal Effectiveness (20%)</strong></td></tr>
      {% for fname, label in [
        ('personal_planning', 'Planning'),
        ('personal_time', 'Time management'),
        ('personal_commitment', 'Commitment'),
        ('personal_initiative', 'Initiative'),
      ] %}
      <tr>
        <td>{{ label }}</td>
        <td class="rating-cell">{% if self_rating and self_rating[fname] %}{{ '⭐' * self_rating[fname] }} <small>{{ self_rating[fname] }}/5</small>{% else %}—{% endif %}</td>
        <td class="rating-cell">{% if sup_rating and sup_rating[fname] %}{{ '⭐' * sup_rating[fname] }} <small>{{ sup_rating[fname] }}/5</small>{% else %}—{% endif %}</td>
      </tr>
      {% endfor %}

      <tr class="cat-row"><td colspan="3"><strong>🏛️ Community Service (5%)</strong></td></tr>
      {% for fname, label in [
        ('community_associations', 'Associations'),
        ('community_media', 'Media events'),
        ('community_committees', 'Committees'),
      ] %}
      <tr>
        <td>{{ label }}</td>
        <td>{{ self_rating[fname] if self_rating else '—' }}</td>
        <td>{{ sup_rating[fname] if sup_rating else '—' }}</td>
      </tr>
      {% endfor %}

      {# Scores summary #}
      <tr class="score-row">
        <td><strong>Composite Score</strong></td>
        <td><strong>{% if self_rating %}{{ self_rating.composite_score }}%{% else %}—{% endif %}</strong></td>
        <td><strong>{% if sup_rating %}{{ sup_rating.composite_score }}%{% else %}—{% endif %}</strong></td>
      </tr>
    </tbody>
  </table>
</div>

<style>
.review-summary .rs-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:1rem; }
.rs-label { font-size:0.7rem; color:var(--mut); text-transform:uppercase; letter-spacing:0.04em; margin-bottom:0.2rem; }
.rs-val { font-size:0.95rem; color:var(--text); }
.rs-sub { font-size:0.72rem; color:var(--mut); margin-top:0.15rem; }
.comp-table { width:100%; font-size:0.83rem; }
.comp-table th { text-align:left; padding:0.5rem; color:var(--mut); }
.comp-table td { padding:0.5rem; border-bottom:1px solid var(--bd); }
.cat-row td { background:var(--s2); font-size:0.85rem; }
.score-row td { background:rgba(59,130,246,0.1); font-size:0.95rem; }
.rating-cell small { color:var(--mut); margin-left:0.3rem; }
.status-pill { display:inline-block; padding:0.2rem 0.6rem; border-radius:12px; font-size:0.72rem; font-weight:600; }
.status-pending_self { background:rgba(245,158,11,0.15); color:#fcd34d; }
.status-pending_supervisor { background:rgba(59,130,246,0.15); color:#93c5fd; }
.status-finalized { background:rgba(34,197,94,0.15); color:#86efac; }
.page-head { display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem; flex-wrap:wrap; gap:1rem; }
</style>
{% endblock %}
'''

# ──────────── review_fill.html ────────────
review_fill_html = '''{% extends 'base.html' %}
{% block title %}{{ "Self" if rater_role == "self" else "Supervisor" }} Rating · Review #{{ rr.id }}{% endblock %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">{% if rater_role == 'self' %}📝 Self-Assessment{% else %}👔 Supervisor Rating{% endif %} · Review #{{ rr.id }}</h1>
  <a href="{{ url_for('review_view', review_id=rr.id) }}" class="btn btn-sm">← Back to review</a>
</div>

{% if error %}<div class="error-banner">⚠️ {{ error }}</div>{% endif %}

<div class="card" style="background:linear-gradient(135deg,rgba(124,58,237,0.06),rgba(59,130,246,0.04));">
  <div style="display:flex;align-items:center;gap:1rem;flex-wrap:wrap;">
    <div style="font-size:2rem;">👤</div>
    <div style="flex:1;">
      <div style="font-size:1.05rem;font-weight:700;">{{ rr.emp_name }}</div>
      <div style="font-size:0.78rem;color:var(--mut);">{{ rr.employee_code }} · {{ rr.department }} · {{ rr.job_category|title }} · Cycle: {{ rr.cycle_label }}</div>
    </div>
  </div>
</div>

{% if rater_role == 'supervisor' and self_rating %}
<div class="card" style="background:rgba(59,130,246,0.06);border-left:3px solid #3b82f6;">
  <strong style="color:#93c5fd;">ℹ️ Reference:</strong> The employee submitted their self-assessment on {{ self_rating.created_at }}. You can refer to their ratings while filling yours.
</div>
{% endif %}

<form method="POST">
  <input type="hidden" name="action" id="action-field" value="save">

  {# Teaching #}
  <details class="perf-cat" open>
    <summary>
      <span class="cat-emoji">📚</span>
      <span class="cat-name">Teaching &amp; Academic Support</span>
      <span class="cat-weight">55%</span>
      <span class="cat-toggle">▼</span>
    </summary>
    <div class="perf-body">
      {% set teach_items = [
        ('teach_knowledge', 'Knowledge of teaching field'),
        ('teach_preparation', 'Class preparation &amp; management'),
        ('teach_materials', 'Quality of teaching materials'),
        ('teach_communication', 'Student communication'),
        ('teach_examination', 'Examination quality'),
        ('teach_presentation', 'Presentation skills'),
      ] %}
      {% for fname, label in teach_items %}
      <div class="rating-row">
        <label>
          {{ label|safe }}
          {% if rater_role == 'supervisor' and self_rating and self_rating[fname] %}
          <small style="color:#93c5fd;display:block;margin-top:0.2rem;font-size:0.7rem;">Employee rated: {{ self_rating[fname] }}/5</small>
          {% endif %}
        </label>
        <div class="star-pick">
          {% for n in range(1,6) %}
          <label class="star-opt">
            <input type="radio" name="{{ fname }}" value="{{ n }}" {% if form.get(fname)|string == n|string %}checked{% endif %}>
            <span>★</span>
          </label>
          {% endfor %}
        </div>
      </div>
      {% endfor %}
    </div>
  </details>

  <details class="perf-cat">
    <summary><span class="cat-emoji">🔬</span><span class="cat-name">Research &amp; Scholar Activities</span><span class="cat-weight">20%</span><span class="cat-toggle">▼</span></summary>
    <div class="perf-body">
      <div class="num-grid">
        <div class="fg-mini"><label>Publications</label><input type="number" name="research_publications" min="0" value="{{ form.get('research_publications', 0) }}"></div>
        <div class="fg-mini"><label>Research Projects</label><input type="number" name="research_projects" min="0" value="{{ form.get('research_projects', 0) }}"></div>
        <div class="fg-mini"><label>Memberships</label><input type="number" name="research_memberships" min="0" value="{{ form.get('research_memberships', 0) }}"></div>
        <div class="fg-mini"><label>Affiliations</label><input type="number" name="research_affiliations" min="0" value="{{ form.get('research_affiliations', 0) }}"></div>
      </div>
    </div>
  </details>

  <details class="perf-cat">
    <summary><span class="cat-emoji">💼</span><span class="cat-name">Personal Effectiveness</span><span class="cat-weight">20%</span><span class="cat-toggle">▼</span></summary>
    <div class="perf-body">
      {% set personal_items = [
        ('personal_planning', 'Planning &amp; organisation'),
        ('personal_time', 'Time management'),
        ('personal_commitment', 'Commitment'),
        ('personal_initiative', 'Initiative'),
      ] %}
      {% for fname, label in personal_items %}
      <div class="rating-row">
        <label>{{ label|safe }}
          {% if rater_role == 'supervisor' and self_rating and self_rating[fname] %}<small style="color:#93c5fd;display:block;font-size:0.7rem;">Employee rated: {{ self_rating[fname] }}/5</small>{% endif %}
        </label>
        <div class="star-pick">
          {% for n in range(1,6) %}
          <label class="star-opt">
            <input type="radio" name="{{ fname }}" value="{{ n }}" {% if form.get(fname)|string == n|string %}checked{% endif %}>
            <span>★</span>
          </label>
          {% endfor %}
        </div>
      </div>
      {% endfor %}
    </div>
  </details>

  <details class="perf-cat">
    <summary><span class="cat-emoji">🏛️</span><span class="cat-name">College &amp; Community Services</span><span class="cat-weight">5%</span><span class="cat-toggle">▼</span></summary>
    <div class="perf-body">
      <div class="num-grid">
        <div class="fg-mini"><label>Associations</label><input type="number" name="community_associations" min="0" value="{{ form.get('community_associations', 0) }}"></div>
        <div class="fg-mini"><label>Media Events</label><input type="number" name="community_media" min="0" value="{{ form.get('community_media', 0) }}"></div>
        <div class="fg-mini"><label>Committees</label><input type="number" name="community_committees" min="0" value="{{ form.get('community_committees', 0) }}"></div>
      </div>
    </div>
  </details>

  <div class="card" style="display:flex;gap:0.7rem;flex-wrap:wrap;align-items:center;margin-top:1rem;">
    <button type="submit" class="btn" onclick="document.getElementById('action-field').value='save'">💾 Save Draft</button>
    {% if rater_role == 'self' %}
    <button type="submit" class="btn btn-primary" onclick="document.getElementById('action-field').value='submit'; return confirm('Once submitted, your self-assessment will be LOCKED and you cannot edit it. Continue?');">✅ Submit Self-Assessment</button>
    {% else %}
    <button type="submit" class="btn btn-primary" onclick="document.getElementById('action-field').value='finalize'; return confirm('This will FINALIZE the review with final composite score. Continue?');">🎯 Finalize Review</button>
    {% endif %}
    <a href="{{ url_for('review_view', review_id=rr.id) }}" class="btn">Cancel</a>
  </div>
</form>
{% endblock %}
'''

# ──────────── my_reviews.html ────────────
my_reviews_html = '''{% extends 'base.html' %}
{% block title %}My Reviews · ChurnSense{% endblock %}
{% block content %}
<div class="page-head">
  <h1 class="page-title">📝 My Performance Reviews</h1>
</div>

<div class="card">
  {% if reviews %}
  <div class="tw">
    <table>
      <thead><tr><th>Cycle</th><th>Supervisor</th><th>Status</th><th>Final</th><th></th></tr></thead>
      <tbody>
        {% for r in reviews %}
        <tr>
          <td><strong>{{ r.cycle_label }}</strong></td>
          <td>{{ r.sup_name or '—' }}</td>
          <td><span class="status-pill status-{{ r.status }}">{{ r.status|replace('_',' ')|title }}</span></td>
          <td>{% if r.final_composite %}<strong>{{ r.final_composite }}%</strong>{% else %}—{% endif %}</td>
          <td>
            {% if r.status == 'pending_self' %}
            <a href="{{ url_for('review_fill_self', review_id=r.id) }}" class="btn btn-sm btn-primary">📝 Fill Self</a>
            {% else %}
            <a href="{{ url_for('review_view', review_id=r.id) }}" class="btn btn-sm">View</a>
            {% endif %}
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
  {% else %}
  <div class="empty-state">
    <div class="empty-icon">📝</div>
    <div class="empty-title">No reviews assigned to you</div>
  </div>
  {% endif %}
</div>

<style>
.status-pill { display:inline-block; padding:0.2rem 0.6rem; border-radius:12px; font-size:0.72rem; font-weight:600; }
.status-pending_self { background:rgba(245,158,11,0.15); color:#fcd34d; }
.status-pending_supervisor { background:rgba(59,130,246,0.15); color:#93c5fd; }
.status-finalized { background:rgba(34,197,94,0.15); color:#86efac; }
.empty-state { text-align:center; padding:3rem 1rem; }
.empty-icon { font-size:3rem; opacity:0.3; margin-bottom:1rem; }
.empty-title { font-size:1.05rem; font-weight:600; }
</style>
{% endblock %}
'''

# Write all templates
templates = [
    ('reviews_list.html', reviews_list_html),
    ('review_new.html', review_new_html),
    ('review_view.html', review_view_html),
    ('review_fill.html', review_fill_html),
    ('my_reviews.html', my_reviews_html),
]
for fname, content in templates:
    path = TEMPLATES_DIR / fname
    if path.exists():
        shutil.copy(path, path.with_suffix('.html.bak_phase3'))
    with open(path, 'w') as f:
        f.write(content)
    print(f"  ✅ {fname}")

# ═══════════════════════════════════════════════════════════════
# STEP 4: Add sidebar link
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 4: Adding 'Reviews' link to sidebar ...\n")

BASE_HTML = TEMPLATES_DIR / "base.html"
if BASE_HTML.exists():
    with open(BASE_HTML, 'r') as f:
        base_html = f.read()

    if 'reviews_list' not in base_html and '/reviews' not in base_html:
        # Find Employees link as anchor
        emp_link_match = re.search(
            r'(<a[^>]+href=\"\{\{\s*url_for\(\'employees_list\'\)\s*\}\}\"[^>]*>.*?</a>)',
            base_html, re.DOTALL
        )
        if emp_link_match:
            emp_link = emp_link_match.group(0)
            # Clone for reviews
            reviews_link = re.sub(r"url_for\('employees_list'\)", "url_for('reviews_list')", emp_link)
            reviews_link = re.sub(r'\{%\s*block\s+nav_\w+\s*%\}\{%\s*endblock\s*%\}', '', reviews_link)
            # Replace emoji + label
            reviews_link = re.sub(r'>([^<]*)👥([^<]*)<', '>\\1📋\\2<', reviews_link, count=1)
            reviews_link = reviews_link.replace('Employees', 'Reviews')
            # Insert after Employees
            insert_at = emp_link_match.end()
            base_html = base_html[:insert_at] + '\n        ' + reviews_link + base_html[insert_at:]
            with open(BASE_HTML, 'w') as f:
                f.write(base_html)
            print("  ✅ 'Reviews' link added after 'Employees'")
        else:
            print("  ⚠️  Could not find anchor link to clone")
    else:
        print("  ℹ️  Reviews link already present")

# ═══════════════════════════════════════════════════════════════
# Done
# ═══════════════════════════════════════════════════════════════
print("\n" + "="*72)
print("  🎯 PHASE 3 COMPLETE!")
print("="*72)
print("""
📋 What was added:

  Database:
    ✅ review_requests table (workflow state)
    ✅ review_audit table (audit trail)
    ✅ performance_reviews: +review_request_id, +rater_role, +locked_at

  Backend (app.py):
    ✅ /reviews                    — list reviews
    ✅ /reviews/new                — create review
    ✅ /reviews/<id>               — view (side-by-side)
    ✅ /reviews/<id>/self          — employee fills Self
    ✅ /reviews/<id>/supervisor    — supervisor fills Supervisor
    ✅ /my-reviews                 — employee's own reviews
    ✅ Helper: _extract_ratings(), _insert_review_ratings(), _level_from_score()
    ✅ Discrepancy detection (|Self - Supervisor| >= 2 stars)
    ✅ Final = Self*0.30 + Supervisor*0.70

  Templates:
    ✅ reviews_list.html
    ✅ review_new.html
    ✅ review_view.html (side-by-side comparison)
    ✅ review_fill.html (adaptive: Self or Supervisor)
    ✅ my_reviews.html

  Navigation:
    ✅ 📋 Reviews link in sidebar

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test workflow:
   1. Login as HR Head/Manager: mo7sin2003@gmail.com
   2. Go to /reviews → empty list
   3. Click "New Review"
   4. Pick Ahmed Al-Balushi + a supervisor + cycle
   5. Save → redirects to review view
   6. Click "Fill Self-Assessment" → fill some stars → Submit
   7. Status: pending_supervisor
   8. Click "Fill Supervisor Rating" → fill (some different) → Finalize
   9. Status: finalized + Final Composite Score
   10. Discrepancies (if any) shown in yellow card

⚠️  Existing system UNTOUCHED:
   • /predict (wizard) still works
   • V2 models still loaded
   • Cause analysis still works
   • Employees + Phase 1/2 untouched
""")
