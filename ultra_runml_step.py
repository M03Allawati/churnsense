#!/usr/bin/env python3
"""
ChurnSense V4.5 — insert the "Run Final Calibrated ML" step (option 1)
Flow becomes:
  HR Head submits decision
    → /hr-head/run-final-ml/<id>   (explainer + big "Run" button)
    → [Run] triggers an API that computes the multi-stakeholder calibration
    → redirect to /hr-head/case-summary/<id>  (the full report)

Parts:
 (A) redirect after decision → run-final-ml page (was → case-summary)
 (B) new route /hr-head/run-final-ml/<id>            (the staging page)
 (C) new API  /api/hr-head/run-final-ml/<id>         (runs calibration, returns
     headline numbers + the summary URL so the page can show a live result
     before navigating)
 (D) template hr_head_run_final.html                 (explainer + button + JS)
Routes inserted BEFORE `if __name__`. SAFE: .bak, ast.parse.
"""
import shutil, ast, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60); print(f"  run-final-ml step - {TS}"); print("━"*60)

APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_runml_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    c = f.read()

# ── A) redirect after decision → run-final-ml ──
OLD = """    flash('Decision saved & stakeholders notified to implement.', 'success')
    return redirect(url_for('hr_head_case_summary', assessment_id=assessment_id))"""
NEW = """    flash('Decision recorded. Run the final calibrated prediction to finalize.', 'success')
    return redirect(url_for('hr_head_run_final_ml', assessment_id=assessment_id))"""
if OLD in c:
    c = c.replace(OLD, NEW)
    print("  ✅ redirect → hr_head_run_final_ml")
elif "hr_head_run_final_ml" in c:
    print("  ⏭️  redirect already updated")
else:
    print("  ⚠️  decide redirect not matched (check current target)")

# ── B+C) new routes before guard ──
if "def hr_head_run_final_ml" in c:
    print("  ⏭️  run-final routes already present")
else:
    BLOCK = '''

# ═══════════════════════ RUN FINAL CALIBRATED ML (staging) ═══════════════════════
@app.route('/hr-head/run-final-ml/<int:assessment_id>')
@login_required
def hr_head_run_final_ml(assessment_id):
    role = session.get('role')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Access denied.', 'error'); return redirect(url_for('dashboard'))
    staff = query("""SELECT u.full_name, u.employee_code, u.department
                     FROM employee_self_assessments e JOIN users u ON u.id=e.user_id
                     WHERE e.id=%s""", (assessment_id,), one=True) or {}
    n_rev = (query("SELECT COUNT(*) c FROM officer_reviews WHERE assessment_id=%s",
                   (assessment_id,), one=True) or {}).get('c', 0)
    dec = query("SELECT decision FROM hr_head_decisions WHERE assessment_id=%s ORDER BY id DESC LIMIT 1",
                (assessment_id,), one=True) or {}
    return render_template('hr_head_run_final.html',
                           aid=assessment_id, staff=staff, n_reviews=n_rev,
                           decision=(dec.get('decision') or ''))


@app.route('/api/hr-head/run-final-ml/<int:assessment_id>', methods=['POST'])
@login_required
def api_hr_head_run_final_ml(assessment_id):
    role = session.get('role')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return jsonify({'success': False, 'message': 'Permission denied'}), 403
    try:
        calib = compute_final_calibration(assessment_id)
    except Exception as e:
        return jsonify({'success': False, 'message': f'Calibration error: {e}'}), 500
    # mark implementation as started + persist calibrated score if columns exist
    try:
        execute("""UPDATE hr_head_decisions SET implementation_status='in_progress'
                   WHERE assessment_id=%s""", (assessment_id,))
    except Exception:
        pass
    return jsonify({
        'success': True,
        'final_pct': calib['final_pct'],
        'process_conf': calib['process_conf'],
        'model_acc': calib['model_acc'],
        'consensus': calib['consensus_lbl'],
        'summary_url': url_for('hr_head_case_summary', assessment_id=assessment_id),
    })
'''
    g = c.find("if __name__ == '__main__':")
    if g == -1:
        print("  ❌ guard not found"); raise SystemExit(1)
    c = c[:g].rstrip() + "\n" + BLOCK + "\n\n" + c[g:]
    print("  ✅ inserted run-final-ml page route + API (before guard)")

try:
    ast.parse(c)
    with open(APP, 'w', encoding='utf-8') as f:
        f.write(c)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")
    shutil.copy2(f"{APP}.bak_runml_{TS}", APP)
    raise SystemExit("Aborted — restored")

# ── D) template ──
TPL = '''{% extends "base.html" %}
{% block title %}Run Final Prediction — ChurnSense{% endblock %}
{% block content %}
<style>
  .rf-wrap{max-width:760px;margin:0 auto;padding:14px 4px 48px;color:#e2e8f0;text-align:center}
  .rf-ok{display:inline-flex;align-items:center;gap:9px;background:#064e3b33;border:1px solid #10b98155;border-radius:20px;padding:7px 16px;color:#6ee7b7;font-size:.85rem;font-weight:600;margin-bottom:22px}
  .rf-card{background:linear-gradient(135deg,#1e1b4b,#0f172a);border:1px solid #4f46e555;border-radius:18px;padding:34px 30px}
  .rf-icon{font-size:3rem;margin-bottom:10px}
  .rf-card h1{font-size:1.4rem;margin:0 0 6px}
  .rf-sub{color:#a5b4fc;font-size:.9rem;margin-bottom:22px}
  .rf-inputs{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin:0 auto 24px;max-width:460px;text-align:left}
  .rf-in{background:#0f172a;border:1px solid #1e293b;border-radius:10px;padding:11px 14px;display:flex;align-items:center;gap:10px}
  .rf-in .i{font-size:1.1rem}.rf-in .t{font-size:.82rem;color:#cbd5e1}
  .rf-btn{display:inline-flex;align-items:center;gap:9px;background:linear-gradient(135deg,#6366f1,#4f46e5);border:none;border-radius:11px;padding:14px 30px;color:#fff;font-size:1rem;font-weight:700;cursor:pointer;transition:opacity .2s}
  .rf-btn:disabled{opacity:.6;cursor:default}
  .rf-status{margin-top:18px;font-size:.9rem;color:#cbd5e1;min-height:24px}
  .rf-result{display:none;margin-top:20px;padding:18px;background:#0f172a;border:1px solid #1e293b;border-radius:12px}
  .rf-result .grid{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}
  .rf-result .m .v{font-size:1.6rem;font-weight:800}
  .rf-result .m .k{font-size:.72rem;color:#94a3b8;text-transform:uppercase}
  .rf-spinner{display:inline-block;width:16px;height:16px;border:2px solid #ffffff55;border-top-color:#fff;border-radius:50%;animation:rfspin .7s linear infinite;vertical-align:middle}
  @keyframes rfspin{to{transform:rotate(360deg)}}
</style>
<div class="rf-wrap">
  <div class="rf-ok">✅ Decision recorded: {{ decision|replace('_',' ')|title }}</div>
  <div class="rf-card">
    <div class="rf-icon">🧠</div>
    <h1>Run Final Calibrated Prediction</h1>
    <div class="rf-sub">Fuse the full workflow into one calibrated verdict for {{ staff.full_name }}</div>

    <div class="rf-inputs">
      <div class="rf-in"><span class="i">🤖</span><span class="t">ML model prediction (RF + Neural Net)</span></div>
      <div class="rf-in"><span class="i">👥</span><span class="t">{{ n_reviews }} officer review(s)</span></div>
      <div class="rf-in"><span class="i">🎓</span><span class="t">HoD 360 assessment</span></div>
      <div class="rf-in"><span class="i">⚖️</span><span class="t">Your final decision</span></div>
    </div>

    <button id="rf-run" class="rf-btn" onclick="runFinal()">🧠 Run Final Calibrated Prediction</button>
    <div id="rf-status" class="rf-status"></div>

    <div id="rf-result" class="rf-result">
      <div class="grid">
        <div class="m"><div class="v" id="rf-final" style="color:#ef4444">—</div><div class="k">Final Calibrated Risk</div></div>
        <div class="m"><div class="v" id="rf-conf" style="color:#a5b4fc">—</div><div class="k">Process Confidence</div></div>
        <div class="m"><div class="v" id="rf-acc" style="color:#6ee7b7">—</div><div class="k">Model Accuracy</div></div>
        <div class="m"><div class="v" id="rf-cons" style="color:#fbbf24">—</div><div class="k">Consensus</div></div>
      </div>
    </div>
  </div>
</div>
<script>
async function runFinal(){
  const btn = document.getElementById('rf-run');
  const st  = document.getElementById('rf-status');
  btn.disabled = true;
  st.innerHTML = '<span class="rf-spinner"></span> Running multi-stakeholder calibration…';
  try{
    const res = await fetch('{{ url_for("api_hr_head_run_final_ml", assessment_id=aid) }}', {method:'POST'});
    const d = await res.json();
    if(d.success){
      const fcol = d.final_pct > 60 ? '#ef4444' : (d.final_pct > 30 ? '#f59e0b' : '#22c55e');
      document.getElementById('rf-final').textContent = d.final_pct + '%';
      document.getElementById('rf-final').style.color = fcol;
      document.getElementById('rf-conf').textContent = d.process_conf + '%';
      document.getElementById('rf-acc').textContent = d.model_acc + '%';
      document.getElementById('rf-cons').textContent = d.consensus;
      document.getElementById('rf-result').style.display = 'block';
      st.innerHTML = '✅ Calibration complete. Opening full report…';
      setTimeout(()=>{ location.href = d.summary_url; }, 2200);
    }else{
      btn.disabled = false;
      st.innerHTML = '❌ ' + (d.message || 'Error');
    }
  }catch(e){
    btn.disabled = false;
    st.innerHTML = '❌ ' + e;
  }
}
</script>
{% endblock %}
'''
with open("templates/hr_head_run_final.html", "w", encoding="utf-8") as f:
    f.write(TPL)
print("  ✅ created templates/hr_head_run_final.html")

print("""
  ✅ DONE. Restart Flask:
     lsof -ti:5002 | xargs kill -9 ; sleep 2 ; python3 app.py
  New flow: HR Head Submit Decision → 'Run Final Calibrated Prediction' page
  → click Run → live result → Case Decision Summary.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
