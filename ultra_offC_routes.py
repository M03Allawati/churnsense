#!/usr/bin/env python3
"""
ChurnSense V4.5 — officer review COMPLETE package (option C)
Adds the full post-submit experience + history actions:

(1) After submit → redirect to a "Review Submitted" page that shows:
      • the officer's own review summary
      • full case context (staff vs HoD, ML, HR observations)
      • a WORKFLOW TRAIL: which officers done / pending, and that next it
        goes to HR Head once all are complete.
(2) Review History gets per-row ACTION BUTTONS: View | Edit | PDF | Delete.
(3) New routes:
      /hr-officer/submitted/<assignment_id>     (the page above)
      /hr-officer/review-view/<review_id>        (full read-only view)
      /hr-officer/review-edit/<review_id>        (GET+POST edit; locked once
                                                  case reaches HR Head)
      /hr-officer/review-pdf/<review_id>         (reportlab PDF download)
      /hr-officer/review-delete/<review_id>      (POST delete; locked once
                                                  case reaches HR Head, and
                                                  re-opens the assignment)

LOGIC GUARD: Edit/Delete only allowed while the assessment is still
'officer_review_pending'. Once it's 'hr_head_pending' or later the review is
read-only (View + PDF only) to preserve decision integrity.

SAFE: .bak app.py + history template; ast.parse; idempotent (checks markers).
Real officer_reviews columns used: notes, recommendation, urgency,
confidence, specific_data(json), officer_type.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60); print(f"  officer review COMPLETE (C) - {TS}"); print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_offC_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

# ── 1) change post-submit redirect to the new submitted page ──
OLD_REDIR = """        flash('Review submitted successfully. Thank you!', 'success')
        return redirect(url_for('hr_officer_dashboard'))"""
NEW_REDIR = """        flash('Review submitted successfully. Thank you!', 'success')
        return redirect(url_for('hr_officer_submitted', assignment_id=assignment_id))"""
if OLD_REDIR in c:
    c = c.replace(OLD_REDIR, NEW_REDIR)
    print("  ✅ redirect → hr_officer_submitted")
elif "hr_officer_submitted" in c:
    print("  ⏭️  redirect already points to submitted page")
else:
    print("  ⚠️  redirect line not matched")

# ── 2) append new routes (only once) ──
if "def hr_officer_submitted" in c:
    print("  ⏭️  routes already present — skipping append")
else:
    NEW_ROUTES = '''

# ═══════════════════════ OFFICER REVIEW: post-submit + actions ═══════════════════════
def _officer_review_owned(review_id):
    """Fetch a review row if it belongs to the current officer, else None."""
    uid = session.get('user_id')
    return query("""
        SELECT ore.*, wa.officer_type AS wa_officer_type,
               esa.id AS assessment_id_real, esa.workflow_status,
               u.full_name AS staff_name, u.department AS staff_dept,
               u.employee_code AS staff_code
        FROM officer_reviews ore
        JOIN workflow_assignments wa ON wa.id = ore.assignment_id
        JOIN employee_self_assessments esa ON esa.id = ore.assessment_id
        JOIN users u ON u.id = esa.user_id
        WHERE ore.id=%s AND ore.officer_id=%s
    """, (review_id, uid), one=True)


def _officer_trail(assessment_id):
    """Return the list of officer assignments + a 'where next' summary."""
    rows = query("""
        SELECT wa.officer_type, wa.status, wa.is_mandatory,
               u.full_name AS officer_name
        FROM workflow_assignments wa
        LEFT JOIN users u ON u.id = wa.assigned_officer_id
        WHERE wa.assessment_id=%s
        ORDER BY wa.is_mandatory DESC, wa.id ASC
    """, (assessment_id,)) or []
    done = sum(1 for r in rows if r['status'] in ('completed', 'skipped'))
    total = len(rows)
    esa = query("SELECT workflow_status FROM employee_self_assessments WHERE id=%s",
                (assessment_id,), one=True) or {}
    ws = esa.get('workflow_status')
    if ws == 'hr_head_pending':
        nxt = 'All officer reviews are complete. This case has moved to the HR Head for the final retention decision.'
    elif ws in ('decision_sent', 'implemented', 'closed'):
        nxt = 'The HR Head has issued a decision on this case.'
    else:
        pending = [r['officer_type'].replace('_', ' ').title() for r in rows if r['status'] not in ('completed', 'skipped')]
        nxt = 'Waiting on the remaining officer review(s): ' + ', '.join(pending) + '. Once all are in, the case goes to the HR Head.' if pending else 'Awaiting workflow progression.'
    return rows, done, total, nxt, ws


@app.route('/hr-officer/submitted/<int:assignment_id>')
@login_required
def hr_officer_submitted(assignment_id):
    uid = session.get('user_id')
    assignment = query("SELECT * FROM workflow_assignments WHERE id=%s", (assignment_id,), one=True)
    if not assignment:
        flash('Assignment not found.', 'error'); return redirect(url_for('hr_officer_dashboard'))
    aid = assignment['assessment_id']
    review = query("""SELECT * FROM officer_reviews WHERE assignment_id=%s AND officer_id=%s
                      ORDER BY id DESC LIMIT 1""", (assignment_id, uid), one=True)
    ctx = get_assessment_full_context(aid)
    # enrich dims + mgr360 + features (same as review page)
    import json as _json
    _a = (ctx or {}).get('assessment') or {}
    _mgr = query("SELECT * FROM manager_360_inputs WHERE assessment_id=%s ORDER BY id DESC LIMIT 1",
                 (aid,), one=True) or {}
    try: _ml = _json.loads(_a.get('prediction_inputs_json') or '{}')
    except Exception: _ml = {}
    _feat = _ml.get('features', {}) if isinstance(_ml, dict) else {}
    _DIMS = [('purpose','🎯','Purpose & Meaning'),('clarity','🧭','Clarity & Direction'),
             ('growth','📈','Growth & Development'),('empowerment','⚡','Empowerment'),
             ('connection','🤝','Connection & Belonging'),('wellbeing','💚','Wellbeing'),
             ('recognition','🏆','Recognition')]
    dims = [{'icon':_ic,'label':_lbl,'staff':_a.get(_k+'_score'),'mgr':_mgr.get('mgr_'+_k)}
            for _k,_ic,_lbl in _DIMS]
    if review and review.get('specific_data'):
        try: review['specific'] = _json.loads(review['specific_data']) if isinstance(review['specific_data'], str) else review['specific_data']
        except Exception: review['specific'] = {}
    trail, done, total, nxt, ws = _officer_trail(aid)
    return render_template('hr_officer_submitted.html',
                           assignment=assignment, review=review, ctx=ctx,
                           dims=dims, mgr360=_mgr, features=_feat,
                           trail=trail, done=done, total=total, next_step=nxt, ws=ws)


@app.route('/hr-officer/review-view/<int:review_id>')
@login_required
def hr_officer_review_view(review_id):
    r = _officer_review_owned(review_id)
    if not r:
        flash('Review not found.', 'error'); return redirect(url_for('hr_officer_history'))
    return redirect(url_for('hr_officer_submitted', assignment_id=r['assignment_id']))


@app.route('/hr-officer/review-edit/<int:review_id>', methods=['GET', 'POST'])
@login_required
def hr_officer_review_edit(review_id):
    import json as _json
    r = _officer_review_owned(review_id)
    if not r:
        flash('Review not found.', 'error'); return redirect(url_for('hr_officer_history'))
    if r['workflow_status'] not in ('officer_review_pending',):
        flash('This review is locked — the case has advanced to the HR Head and can no longer be edited.', 'warning')
        return redirect(url_for('hr_officer_submitted', assignment_id=r['assignment_id']))
    if request.method == 'POST':
        notes = (request.form.get('notes') or '').strip()
        rec   = (request.form.get('recommendation') or '').strip()
        urg   = request.form.get('urgency') or 3
        conf  = request.form.get('confidence') or 75
        execute("""UPDATE officer_reviews SET notes=%s, recommendation=%s, urgency=%s,
                   confidence=%s WHERE id=%s""", (notes, rec, urg, conf, review_id))
        flash('Review updated.', 'success')
        return redirect(url_for('hr_officer_submitted', assignment_id=r['assignment_id']))
    return render_template('hr_officer_review_edit.html', r=r)


@app.route('/hr-officer/review-delete/<int:review_id>', methods=['POST'])
@login_required
def hr_officer_review_delete(review_id):
    r = _officer_review_owned(review_id)
    if not r:
        flash('Review not found.', 'error'); return redirect(url_for('hr_officer_history'))
    if r['workflow_status'] not in ('officer_review_pending',):
        flash('This review is locked — the case has advanced to the HR Head and cannot be deleted.', 'warning')
        return redirect(url_for('hr_officer_history'))
    # delete review and re-open the assignment so the officer can redo it
    execute("DELETE FROM officer_reviews WHERE id=%s", (review_id,))
    execute("""UPDATE workflow_assignments SET status='pending', completed_at=NULL
               WHERE id=%s""", (r['assignment_id'],))
    flash('Review deleted. Your assignment has been re-opened.', 'success')
    return redirect(url_for('hr_officer_history'))


@app.route('/hr-officer/review-pdf/<int:review_id>')
@login_required
def hr_officer_review_pdf(review_id):
    import io, json as _json
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                     TableStyle)
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    r = _officer_review_owned(review_id)
    if not r:
        flash('Review not found.', 'error'); return redirect(url_for('hr_officer_history'))
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=20*mm, bottomMargin=18*mm,
                            leftMargin=18*mm, rightMargin=18*mm)
    ss = getSampleStyleSheet()
    H = ParagraphStyle('H', parent=ss['Heading1'], fontSize=16, textColor=colors.HexColor('#1e293b'))
    Sub = ParagraphStyle('Sub', parent=ss['Normal'], fontSize=9, textColor=colors.HexColor('#64748b'))
    Lbl = ParagraphStyle('Lbl', parent=ss['Normal'], fontSize=8, textColor=colors.HexColor('#64748b'))
    Body = ParagraphStyle('Body', parent=ss['Normal'], fontSize=10, leading=15, textColor=colors.HexColor('#0f172a'))
    Sec = ParagraphStyle('Sec', parent=ss['Heading2'], fontSize=11, textColor=colors.HexColor('#4f46e5'), spaceBefore=10)
    spec = {}
    if r.get('specific_data'):
        try: spec = _json.loads(r['specific_data']) if isinstance(r['specific_data'], str) else r['specific_data']
        except Exception: spec = {}
    el = []
    el.append(Paragraph('ChurnSense — Officer Review', H))
    el.append(Paragraph('Confidential HR retention document', Sub))
    el.append(Spacer(1, 10))
    meta = [
        ['Employee', r.get('staff_name') or '—', 'Department', r.get('staff_dept') or '—'],
        ['Employee ID', r.get('staff_code') or '—', 'Review type', (r.get('officer_type') or '').replace('_',' ').title()],
        ['Urgency', f"{r.get('urgency')}/5", 'Confidence', f"{r.get('confidence')}%"],
        ['Submitted', r.get('created_at').strftime('%d %b %Y %H:%M') if r.get('created_at') else '—', 'Review ID', f"#{r.get('id')}"],
    ]
    t = Table(meta, colWidths=[70, 150, 75, 150])
    t.setStyle(TableStyle([
        ('FONTSIZE',(0,0),(-1,-1),9),
        ('TEXTCOLOR',(0,0),(0,-1),colors.HexColor('#64748b')),
        ('TEXTCOLOR',(2,0),(2,-1),colors.HexColor('#64748b')),
        ('TEXTCOLOR',(1,0),(1,-1),colors.HexColor('#0f172a')),
        ('TEXTCOLOR',(3,0),(3,-1),colors.HexColor('#0f172a')),
        ('BOTTOMPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),3),
        ('LINEBELOW',(0,0),(-1,-2),0.4,colors.HexColor('#e2e8f0')),
    ]))
    el.append(t); el.append(Spacer(1, 8))
    el.append(Paragraph('Detailed Notes', Sec))
    el.append(Paragraph((r.get('notes') or '—').replace('\\n','<br/>'), Body))
    el.append(Paragraph('Final Recommendation', Sec))
    el.append(Paragraph((r.get('recommendation') or '—').replace('\\n','<br/>'), Body))
    if spec:
        el.append(Paragraph('Flags & Specifics', Sec))
        items = []
        if spec.get('intervention_type'): items.append(f"Intervention: {spec['intervention_type']}")
        if spec.get('manager_change_needed'): items.append("Manager change should be considered")
        if spec.get('mediation_needed'): items.append("Mediation between staff & manager needed")
        el.append(Paragraph('<br/>'.join('• '+i for i in items) if items else '—', Body))
    el.append(Spacer(1, 14))
    el.append(Paragraph('Generated by ChurnSense · ' + datetime.datetime.now().strftime('%d %b %Y %H:%M'), Sub))
    doc.build(el)
    buf.seek(0)
    from flask import send_file
    fn = f"officer_review_{review_id}_{(r.get('staff_name') or 'emp').replace(' ','_')}.pdf"
    return send_file(buf, mimetype='application/pdf', as_attachment=True, download_name=fn)
'''
    # append at end of file (module level)
    c = c.rstrip() + "\n" + NEW_ROUTES + "\n"
    print("  ✅ appended 5 new routes (submitted/view/edit/delete/pdf)")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_offC_{TS}", APP)
    raise SystemExit("Aborted — restored")

print("  (part A done — templates next)")
print("━"*60)
