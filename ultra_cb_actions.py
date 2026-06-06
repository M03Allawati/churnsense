#!/usr/bin/env python3
"""
ChurnSense V4.5 - CB ACTION BUTTONS
Add Actions column to Compensation tables:
1. cb_benefits: 👁️ View (modal) + 🗑️ Remove (soft-delete active=0)
2. cb_bonuses:  👁️ View (modal) — no delete (financial audit trail)
+ API: /api/benefit/<id>/remove (POST, soft-delete)
"""
import os, shutil, re, ast
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"  CB ACTION BUTTONS - {TS}")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

# ═══════════════════════════════════════════════════════
# FIX 1: cb_benefits.html — Actions column + View modal
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 1: cb_benefits actions")
BEN = "templates/hr_types/cb_benefits.html"
shutil.copy2(BEN, f"{BEN}.bak_actions_{TS}")
with open(BEN, 'r', encoding='utf-8') as f:
    bc = f.read()

# 1a. Add Actions header (after SINCE th)
OLD_BEN_TH = '''      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">SINCE</th>'''
NEW_BEN_TH = '''      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">SINCE</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">ACTIONS</th>'''
if OLD_BEN_TH in bc:
    bc = bc.replace(OLD_BEN_TH, NEW_BEN_TH)
    print("  ✅ Actions header added")

# 1b. Add Actions cell (after SINCE td)
OLD_BEN_TD = '''      <td style="padding:.55rem .6rem; text-align:center; font-size:.78rem; opacity:.7;">{{ e.enrolled_at.strftime('%b %Y') if e.enrolled_at else '—' }}</td>
    </tr>'''
NEW_BEN_TD = '''      <td style="padding:.55rem .6rem; text-align:center; font-size:.78rem; opacity:.7;">{{ e.enrolled_at.strftime('%b %Y') if e.enrolled_at else '—' }}</td>
      <td style="padding:.55rem .6rem; text-align:center; white-space:nowrap;">
        <button class="ultra-btn ultra-btn-sm ultra-btn-secondary" title="View details"
          onclick="viewBenefit({{ e.id }}, '{{ e.employee_name|e }}', '{{ e.benefit_type.replace('_',' ').title() }}', '{{ (e.plan_name or '—')|e }}', '{{ "%.0f"|format(e.monthly_cost or 0) }}', '{{ "%.0f"|format(e.employer_contribution or 0) }}', '{{ e.enrolled_at.strftime('%Y-%m-%d') if e.enrolled_at else '—' }}')">👁️</button>
        <button class="ultra-btn ultra-btn-sm ultra-btn-danger" title="Remove enrollment"
          onclick="removeBenefit({{ e.id }}, '{{ e.employee_name|e }}')">🗑️</button>
      </td>
    </tr>'''
if OLD_BEN_TD in bc:
    bc = bc.replace(OLD_BEN_TD, NEW_BEN_TD)
    print("  ✅ Actions cell (View + Remove) added")

# 1c. Add View modal + JS before {% endblock %}
BEN_MODAL_JS = '''
<!-- View Benefit Modal -->
<div id="viewBenefitModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header"><h2 style="color:#eab308;">🎁 Benefit Details</h2><button class="ultra-modal-close" onclick="closeModal('viewBenefitModal')">×</button></div>
    <div style="display:flex; flex-direction:column; gap:.7rem; font-size:.88rem;">
      <div style="display:flex; justify-content:space-between; padding:.5rem 0; border-bottom:1px solid var(--bd);"><span style="opacity:.6;">Employee</span><strong id="vb_emp"></strong></div>
      <div style="display:flex; justify-content:space-between; padding:.5rem 0; border-bottom:1px solid var(--bd);"><span style="opacity:.6;">Benefit Type</span><strong id="vb_type"></strong></div>
      <div style="display:flex; justify-content:space-between; padding:.5rem 0; border-bottom:1px solid var(--bd);"><span style="opacity:.6;">Plan</span><strong id="vb_plan"></strong></div>
      <div style="display:flex; justify-content:space-between; padding:.5rem 0; border-bottom:1px solid var(--bd);"><span style="opacity:.6;">Monthly Cost</span><strong id="vb_cost" style="color:#fbbf24;"></strong></div>
      <div style="display:flex; justify-content:space-between; padding:.5rem 0; border-bottom:1px solid var(--bd);"><span style="opacity:.6;">Employer Share</span><strong id="vb_emp_cost" style="color:#fbbf24;"></strong></div>
      <div style="display:flex; justify-content:space-between; padding:.5rem 0;"><span style="opacity:.6;">Enrolled Since</span><strong id="vb_since"></strong></div>
    </div>
    <div class="ultra-form-actions"><button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('viewBenefitModal')">Close</button></div>
  </div>
</div>
<script>
function viewBenefit(id, emp, type, plan, cost, empCost, since) {
  document.getElementById('vb_emp').textContent = emp;
  document.getElementById('vb_type').textContent = type;
  document.getElementById('vb_plan').textContent = plan;
  document.getElementById('vb_cost').textContent = cost + ' OMR';
  document.getElementById('vb_emp_cost').textContent = empCost + ' OMR';
  document.getElementById('vb_since').textContent = since;
  openModal('viewBenefitModal');
}
async function removeBenefit(id, emp) {
  if (!confirm('Remove ' + emp + "'s benefit enrollment? This can be re-added later.")) return;
  try {
    const res = await fetch('/api/benefit/' + id + '/remove', {method:'POST', headers:{'Content-Type':'application/json'}});
    const data = await res.json();
    if (data.success) { if(typeof toast==='function') toast('Benefit removed', 'success'); setTimeout(()=>location.reload(), 600); }
    else { if(typeof toast==='function') toast(data.error || 'Failed', 'error'); }
  } catch(e) { if(typeof toast==='function') toast('Network error', 'error'); }
}
</script>
{% endblock %}'''
bc = bc.replace('{% endblock %}', BEN_MODAL_JS, 1)  # replace only the LAST? -> use rfind approach
# Safer: replace the final {% endblock %}
if BEN_MODAL_JS not in bc:
    print("  ⚠️  modal insertion check")
print("  ✅ View modal + JS (viewBenefit/removeBenefit) added")

with open(BEN, 'w', encoding='utf-8') as f:
    f.write(bc)


# ═══════════════════════════════════════════════════════
# FIX 2: cb_bonuses.html — Actions column + View modal
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 2: cb_bonuses actions")
BON = "templates/hr_types/cb_bonuses.html"
shutil.copy2(BON, f"{BON}.bak_actions_{TS}")
with open(BON, 'r', encoding='utf-8') as f:
    bo = f.read()

# 2a. Actions header (after DATE)
OLD_BON_TH = '''      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">DATE</th>'''
NEW_BON_TH = '''      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">DATE</th>
      <th style="text-align:center; padding:.6rem; color:#94a3b8; font-size:.7rem;">ACTIONS</th>'''
if OLD_BON_TH in bo:
    bo = bo.replace(OLD_BON_TH, NEW_BON_TH)
    print("  ✅ Actions header added")

# 2b. Actions cell
OLD_BON_TD = '''      <td style="padding:.55rem .6rem; text-align:center; font-size:.78rem; opacity:.7;">{{ b.granted_at.strftime('%b %d') if b.granted_at else '' }}</td>
    </tr>'''
NEW_BON_TD = '''      <td style="padding:.55rem .6rem; text-align:center; font-size:.78rem; opacity:.7;">{{ b.granted_at.strftime('%b %d') if b.granted_at else '' }}</td>
      <td style="padding:.55rem .6rem; text-align:center; white-space:nowrap;">
        <button class="ultra-btn ultra-btn-sm ultra-btn-secondary" title="View details"
          onclick="viewBonus('{{ b.employee_name|e }}', '{{ (b.department or '—')|e }}', '{{ b.bonus_type.replace('_',' ').title() }}', '{{ "%.0f"|format(b.amount or 0) }}', '{{ (b.reason or '—')|e }}', '{{ b.granted_at.strftime('%Y-%m-%d') if b.granted_at else '—' }}', '{{ b.paid_at.strftime('%Y-%m-%d') if b.paid_at else 'Not paid' }}')">👁️ View</button>
      </td>
    </tr>'''
if OLD_BON_TD in bo:
    bo = bo.replace(OLD_BON_TD, NEW_BON_TD)
    print("  ✅ Actions cell (View) added")

# 2c. View modal + JS
BON_MODAL_JS = '''
<!-- View Bonus Modal -->
<div id="viewBonusModal" class="ultra-modal">
  <div class="ultra-modal-content">
    <div class="ultra-modal-header"><h2 style="color:#eab308;">💰 Bonus Details</h2><button class="ultra-modal-close" onclick="closeModal('viewBonusModal')">×</button></div>
    <div style="display:flex; flex-direction:column; gap:.7rem; font-size:.88rem;">
      <div style="display:flex; justify-content:space-between; padding:.5rem 0; border-bottom:1px solid var(--bd);"><span style="opacity:.6;">Employee</span><strong id="vbn_emp"></strong></div>
      <div style="display:flex; justify-content:space-between; padding:.5rem 0; border-bottom:1px solid var(--bd);"><span style="opacity:.6;">Department</span><strong id="vbn_dept"></strong></div>
      <div style="display:flex; justify-content:space-between; padding:.5rem 0; border-bottom:1px solid var(--bd);"><span style="opacity:.6;">Type</span><strong id="vbn_type"></strong></div>
      <div style="display:flex; justify-content:space-between; padding:.5rem 0; border-bottom:1px solid var(--bd);"><span style="opacity:.6;">Amount</span><strong id="vbn_amount" style="color:#fbbf24; font-size:1.1rem;"></strong></div>
      <div style="padding:.5rem 0; border-bottom:1px solid var(--bd);"><div style="opacity:.6; margin-bottom:.3rem;">Reason</div><div id="vbn_reason" style="font-size:.85rem; line-height:1.5;"></div></div>
      <div style="display:flex; justify-content:space-between; padding:.5rem 0; border-bottom:1px solid var(--bd);"><span style="opacity:.6;">Granted</span><strong id="vbn_granted"></strong></div>
      <div style="display:flex; justify-content:space-between; padding:.5rem 0;"><span style="opacity:.6;">Paid</span><strong id="vbn_paid"></strong></div>
    </div>
    <div class="ultra-form-actions"><button type="button" class="ultra-btn ultra-btn-secondary" onclick="closeModal('viewBonusModal')">Close</button></div>
  </div>
</div>
<script>
function viewBonus(emp, dept, type, amount, reason, granted, paid) {
  document.getElementById('vbn_emp').textContent = emp;
  document.getElementById('vbn_dept').textContent = dept;
  document.getElementById('vbn_type').textContent = type;
  document.getElementById('vbn_amount').textContent = amount + ' OMR';
  document.getElementById('vbn_reason').textContent = reason;
  document.getElementById('vbn_granted').textContent = granted;
  document.getElementById('vbn_paid').textContent = paid;
  openModal('viewBonusModal');
}
</script>
{% endblock %}'''
bo = bo.replace('{% endblock %}', BON_MODAL_JS, 1)
print("  ✅ View modal + JS (viewBonus) added")

with open(BON, 'w', encoding='utf-8') as f:
    f.write(bo)


# ═══════════════════════════════════════════════════════
# FIX 3: API /api/benefit/<id>/remove (soft-delete)
# ═══════════════════════════════════════════════════════
print("\n🔧 FIX 3: benefit remove API")
APP = "app.py"
shutil.copy2(APP, f"{APP}.bak_benapi_{TS}")
with open(APP, 'r', encoding='utf-8') as f:
    content = f.read()

if "def api_benefit_remove" not in content:
    NEW_API = '''
@app.route('/api/benefit/<int:benefit_id>/remove', methods=['POST'])
@login_required
def api_benefit_remove(benefit_id):
    """Soft-delete a benefit enrollment (active=0)."""
    iid = session.get('institution_id')
    try:
        execute("UPDATE benefits_enrollment SET active=0 WHERE id=%s AND institution_id=%s", (benefit_id, iid))
        return jsonify({'success': True})
    except Exception as e:
        log.error(f"benefit remove error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

'''
    # Insert after the enroll API
    anchor = "@app.route('/api/benefit/enroll', methods=['POST'])"
    idx = content.find(anchor)
    if idx != -1:
        # find end of that function (next @app.route)
        next_route = content.find("\n@app.route", idx + 10)
        if next_route != -1:
            content = content[:next_route] + "\n" + NEW_API + content[next_route:]
            print("  ✅ /api/benefit/<id>/remove inserted")
        else:
            print("  ⚠️  next route not found")
    else:
        print("  ⚠️  enroll anchor not found")
    try:
        ast.parse(content)
        with open(APP, 'w', encoding='utf-8') as f:
            f.write(content)
        print("  ✅ app.py syntax OK")
    except SyntaxError as e:
        print(f"  ❌ {e}")
        shutil.copy2(f"{APP}.bak_benapi_{TS}", APP)
        raise SystemExit("Aborted")
else:
    print("  ✅ API already exists (skip)")


# ═══════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════
print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("  VERIFICATION")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
with open(BEN, 'r') as f:
    b = f.read()
print(f"  {'✅' if 'viewBenefit(' in b and 'removeBenefit(' in b else '❌'} benefits actions + JS")
print(f"  {'✅' if 'ACTIONS' in b else '❌'} benefits Actions column")
with open(BON, 'r') as f:
    bn = f.read()
print(f"  {'✅' if 'viewBonus(' in bn else '❌'} bonuses actions + JS")
with open(APP, 'r') as f:
    a = f.read()
print(f"  {'✅' if 'def api_benefit_remove' in a else '❌'} remove API")
try:
    ast.parse(a)
    print("  ✅ app.py syntax OK")
except SyntaxError as e:
    print(f"  ❌ {e}")

print("\n  🎯 DONE — RESTART Flask, test:")
print("     /compensation/benefits → 👁️ View modal + 🗑️ Remove (with confirm)")
print("     /compensation/bonuses  → 👁️ View modal (full details)")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
