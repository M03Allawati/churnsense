#!/usr/bin/env python3
"""
ChurnSense V4.5 — FINAL CALIBRATION + Case Decision Summary (option B)
After the HR Head submits the decision, instead of bouncing to the dashboard
we run a FINAL MULTI-STAKEHOLDER CALIBRATION that fuses every signal produced
during the workflow into one calibrated verdict + a process-confidence score,
then land on a full Case Decision Summary report.

The calibration is an explainable weighted ensemble (not a black box):
  • ML base churn probability        (the RF+NN model output)
  • Officer consensus                 (avg urgency, avg confidence, agreement)
  • HoD dimension gap                 (mean |staff - HoD| across 7 dims, a
                                       larger gap = more disengagement risk)
  • HR Head decision weight           (retain_immediate→high concern … accept_risk→low)
Outputs:
  final_score   – calibrated churn % (0-100)
  process_conf  – how confident the WHOLE process is (model acc + consensus + officer conf)
  consensus_lbl – Strong / Moderate / Weak
  root_causes   – explainable drivers (from features + dims)
  recommendations – derived from decision + officer flags

Part A here: helper fn + /hr-head/case-summary/<id> route + redirect.
Part B (next script): the template.
SAFE: .bak; ast.parse; routes inserted BEFORE `if __name__` (lesson learned).
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60); print(f"  final calibration + summary route - {TS}"); print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_calib_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

# ── 1) change redirect after decision → case summary ──
OLD = """    flash('Decision saved & stakeholders notified to implement.', 'success')
    return redirect(url_for('hr_head_dashboard'))"""
NEW = """    flash('Decision saved & stakeholders notified to implement.', 'success')
    return redirect(url_for('hr_head_case_summary', assessment_id=assessment_id))"""
if OLD in c:
    c = c.replace(OLD, NEW)
    print("  ✅ redirect → hr_head_case_summary")
elif "hr_head_case_summary" in c:
    print("  ⏭️  redirect already updated")
else:
    print("  ⚠️  decide redirect not matched")

# ── 2) insert helper + route BEFORE `if __name__` ──
if "def compute_final_calibration" in c:
    print("  ⏭️  calibration block already present")
else:
    BLOCK = '''

# ═══════════════════════ FINAL MULTI-STAKEHOLDER CALIBRATION ═══════════════════════
def compute_final_calibration(assessment_id):
    """Fuse ML + officer consensus + HoD dimension gap + HR Head decision into one
    explainable calibrated verdict and a whole-process confidence score."""
    import json as _json, statistics as _st
    esa = query("SELECT * FROM employee_self_assessments WHERE id=%s", (assessment_id,), one=True) or {}
    pred = query("""SELECT p.* FROM predictions p
                    JOIN employee_self_assessments e ON e.prediction_id=p.id
                    WHERE e.id=%s ORDER BY p.id DESC LIMIT 1""", (assessment_id,), one=True) or {}
    mgr = query("SELECT * FROM manager_360_inputs WHERE assessment_id=%s ORDER BY id DESC LIMIT 1",
                (assessment_id,), one=True) or {}
    reviews = query("SELECT officer_type, urgency, confidence, specific_data FROM officer_reviews WHERE assessment_id=%s",
                    (assessment_id,)) or []
    decision = query("SELECT * FROM hr_head_decisions WHERE assessment_id=%s ORDER BY id DESC LIMIT 1",
                     (assessment_id,), one=True) or {}
    try:
        ml = _json.loads(esa.get('prediction_inputs_json') or '{}')
    except Exception:
        ml = {}
    feats = ml.get('features', {}) if isinstance(ml, dict) else {}

    # 1) ML base churn (0-1)
    ml_churn = float(pred.get('probability') or ml.get('churn_probability') or 0)
    if ml_churn > 1: ml_churn = ml_churn / 100.0

    # 2) Officer consensus
    urg = [float(r['urgency']) for r in reviews if r.get('urgency') is not None]
    conf = [float(r['confidence']) for r in reviews if r.get('confidence') is not None]
    avg_urg = (sum(urg)/len(urg)) if urg else 0.0          # 0-5
    avg_conf = (sum(conf)/len(conf)) if conf else 0.0       # 0-100
    if len(urg) > 1:
        spread = _st.pstdev(urg)
        agreement = max(0.0, 1.0 - spread/2.5)              # 0-1, higher = agree
    else:
        agreement = 1.0 if urg else 0.0
    consensus_lbl = 'Strong' if agreement >= 0.8 else ('Moderate' if agreement >= 0.5 else 'Weak')

    # 3) HoD dimension gap (mean |staff - mgr| / 4, normalized 0-1)
    DIMS = ['purpose','clarity','growth','empowerment','connection','wellbeing','recognition']
    gaps = []
    dim_rows = []
    for k in DIMS:
        s = esa.get(k + '_score'); m = mgr.get('mgr_' + k)
        if s is not None and m is not None:
            gaps.append(abs(float(s) - float(m)))
        dim_rows.append({'key':k, 'staff':s, 'mgr':m})
    dim_gap = (sum(gaps)/len(gaps)/4.0) if gaps else 0.0     # 0-1
    low_engagement = (sum(float(esa.get(k+'_score') or 0) for k in DIMS) / (len(DIMS)*5.0))  # 0-1 (higher=better)

    # 4) HR Head decision weight (concern level)
    dec_w = {'retain_immediate':0.90, 'retain_monitor':0.60,
             'prepare_transition':0.35, 'accept_risk':0.15}.get(decision.get('decision'), 0.5)

    # Final calibrated churn score (explainable weighted ensemble)
    final_score = (0.40*ml_churn + 0.25*(avg_urg/5.0) + 0.20*dim_gap + 0.15*dec_w)
    final_pct = round(min(1.0, max(0.0, final_score)) * 100, 1)

    # Whole-process confidence: model accuracy (RF+NN ~0.95) + consensus + officer confidence
    MODEL_ACC = 0.95
    process_conf = round((MODEL_ACC*0.40 + agreement*0.30 + (avg_conf/100.0)*0.30) * 100, 1)

    # Root-cause analysis (explainable drivers)
    causes = []
    if feats.get('years_since_last_promotion', 0) and float(feats['years_since_last_promotion']) >= 2:
        causes.append(('Career stagnation', f"{feats['years_since_last_promotion']} years since last promotion"))
    js = float(feats.get('job_satisfaction', 5) or 5)
    if js <= 2: causes.append(('Low job satisfaction', f"{js}/5 reported"))
    wlb = float(feats.get('work_life_balance', 5) or 5)
    if wlb <= 2: causes.append(('Poor work-life balance', f"{wlb}/5 reported"))
    if low_engagement <= 0.45: causes.append(('Low overall engagement', f"avg self-rating {round(low_engagement*5,1)}/5"))
    if dim_gap >= 0.25: causes.append(('Staff-manager misalignment', f"avg perception gap {round(dim_gap*4,1)} points"))
    sal = float(feats.get('monthly_salary', 0) or 0)
    if sal and sal < 700: causes.append(('Below-market compensation', f"{sal:.0f} OMR/month"))
    g = float(esa.get('growth_score') or 5)
    if g <= 1.5: causes.append(('Stalled growth & development', f"{g}/5 self-rating"))
    if not causes:
        causes.append(('No dominant single driver', 'Risk distributed across multiple factors'))

    # AI recommendations (from decision + officer flags)
    recs = []
    for r in reviews:
        try: sp = _json.loads(r['specific_data']) if isinstance(r.get('specific_data'), str) else (r.get('specific_data') or {})
        except Exception: sp = {}
        if sp.get('intervention_type'): recs.append(f"Officer ({r['officer_type'].replace('_',' ')}): {sp['intervention_type']} intervention")
        if sp.get('mediation_needed'): recs.append("Mediation between staff and manager")
        if sp.get('manager_change_needed'): recs.append("Evaluate manager-employee fit / possible reassignment")
        if sp.get('cross_functional_deps'): recs.append(f"Engage stakeholders: {sp['cross_functional_deps']}")
    if decision.get('decision') == 'retain_immediate':
        recs.insert(0, "Immediate retention: execute action plan within the approved timeline")
    seen=set(); recs=[x for x in recs if not (x in seen or seen.add(x))]

    return {
        'esa': esa, 'pred': pred, 'mgr': mgr, 'features': feats,
        'reviews': reviews, 'decision': decision,
        'ml_churn_pct': round(ml_churn*100, 1),
        'final_pct': final_pct,
        'process_conf': process_conf,
        'model_acc': round(MODEL_ACC*100, 1),
        'avg_urgency': round(avg_urg, 1),
        'avg_confidence': round(avg_conf, 1),
        'agreement_pct': round(agreement*100, 1),
        'consensus_lbl': consensus_lbl,
        'dim_gap_pts': round(dim_gap*4, 2),
        'dims': dim_rows,
        'root_causes': causes,
        'recommendations': recs,
        'risk_level': pred.get('risk_level') or esa.get('risk_level') or 'high',
    }


@app.route('/hr-head/case-summary/<int:assessment_id>')
@login_required
def hr_head_case_summary(assessment_id):
    role = session.get('role')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Access denied.', 'error'); return redirect(url_for('dashboard'))
    calib = compute_final_calibration(assessment_id)
    # workflow timeline (audit trail)
    timeline = query("""SELECT action, from_status, to_status, actor_role, notes, created_at
                        FROM workflow_audit_log WHERE assessment_id=%s ORDER BY id ASC""",
                     (assessment_id,)) or []
    staff = query("""SELECT u.full_name, u.employee_code, u.department
                     FROM employee_self_assessments e JOIN users u ON u.id=e.user_id
                     WHERE e.id=%s""", (assessment_id,), one=True) or {}
    return render_template('hr_head_case_summary.html',
                           aid=assessment_id, calib=calib,
                           timeline=timeline, staff=staff)
'''
    g = c.find("if __name__ == '__main__':")
    if g == -1:
        print("  ❌ guard not found"); raise SystemExit(1)
    c = c[:g].rstrip() + "\n" + BLOCK + "\n\n" + c[g:]
    print("  ✅ inserted compute_final_calibration + case-summary route (before guard)")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_calib_{TS}", APP)
    raise SystemExit("Aborted — restored")

print("  (part A done — run the template script next)")
print("━"*60)
