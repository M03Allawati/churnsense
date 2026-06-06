"""
🎯 STAGE 4 — Risk-Adapted Smart Weights
==========================================
Instead of static 30/70 (Self/Supervisor), weights adapt to the situation:

  Scenario                          Self    Sup     ML
  ─────────────────────────────────────────────────────
  New hire (<2 years)              40%    50%    10%
  Senior (>10 years)               20%    60%    20%
  Self-Supervisor conflict         25%    45%    30%
  ML LOW confidence                35%    60%     5%
  Default (no special case)        30%    60%    10%

Updates the finalize logic to use this smart formula.
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*72)
print("  🎯 STAGE 4 — Risk-Adapted Smart Weights")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_stage4'))
print("💾 Backup\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════════════
# Add the smart weights function
# ═══════════════════════════════════════════════════════════════
print("🔨 Adding compute_smart_weights() function ...\n")

smart_weights_func = '''

# ═══════════════════════════════════════════════════════════════
#  STAGE 4: Smart Risk-Adapted Weights
# ═══════════════════════════════════════════════════════════════

def compute_smart_weights(self_rating, sup_rating, linked_prediction, employee_data):
    """
    Compute risk-adapted weights for final composite.
    Returns: (self_weight, sup_weight, ml_weight) summing to 1.0

    Adaptive rules (highest priority first):
      1. ML LOW confidence + Self-Sup conflict → reduce ML
      2. Self-Sup conflict (diff > 2 stars) → ML acts as tie-breaker
      3. New hire (<2 years) → Self weight higher
      4. Senior (>10 years) → Sup weight higher
      5. Default → 30 / 60 / 10
    """
    # Default weights
    self_w, sup_w, ml_w = 0.30, 0.60, 0.10
    reason = "default weighting"

    # Get tenure from employee data
    years = 0
    if employee_data:
        years = employee_data.get('years_at_company', 0) or 0

    # Compute discrepancy
    discrepancy_count = 0
    if self_rating and sup_rating:
        star_fields = ['teach_knowledge','teach_preparation','teach_materials',
                       'teach_communication','teach_examination','teach_presentation',
                       'personal_planning','personal_time',
                       'personal_commitment','personal_initiative']
        for f in star_fields:
            sv = self_rating.get(f)
            suv = sup_rating.get(f)
            if sv and suv and abs(int(sv) - int(suv)) >= 2:
                discrepancy_count += 1

    # Get ML confidence
    ml_confidence = None
    ml_risk = None
    if linked_prediction:
        ml_confidence = linked_prediction.get('agreement', 'MEDIUM')
        ml_risk = linked_prediction.get('churn_probability')

    # Apply rules
    if discrepancy_count >= 3 and ml_confidence == 'HIGH':
        # Big disagreement + ML confident → ML is tie-breaker
        self_w, sup_w, ml_w = 0.25, 0.45, 0.30
        reason = "self-supervisor conflict, ML is confident tie-breaker"
    elif discrepancy_count >= 3 and ml_confidence == 'LOW':
        # Disagreement but ML uncertain → trust the humans
        self_w, sup_w, ml_w = 0.35, 0.60, 0.05
        reason = "self-supervisor conflict, ML unreliable"
    elif years < 2:
        # New hire → their voice matters more
        self_w, sup_w, ml_w = 0.40, 0.50, 0.10
        reason = "new hire (<2 years), self voice prioritized"
    elif years > 10:
        # Senior → supervisor judgement dominates
        self_w, sup_w, ml_w = 0.20, 0.60, 0.20
        reason = "senior employee (>10 years), supervisor judgment + ML"
    elif ml_confidence == 'LOW':
        # ML uncertain → reduce its weight
        self_w, sup_w, ml_w = 0.35, 0.60, 0.05
        reason = "ML model has low confidence"

    return self_w, sup_w, ml_w, reason


def compute_final_composite(self_score, sup_score, ml_risk, weights):
    """Compute weighted final composite."""
    self_w, sup_w, ml_w, _ = weights

    # ML contributes its INVERSE (low risk = high score)
    ml_contribution = 0
    if ml_risk is not None:
        # Convert risk % to "performance" score: 100 - risk
        ml_score = 100 - float(ml_risk)
        ml_contribution = ml_score * ml_w

    self_contribution = (self_score or 0) * self_w
    sup_contribution = (sup_score or 0) * sup_w

    total = self_contribution + sup_contribution + ml_contribution

    # If ml_risk is None, renormalize the other weights
    if ml_risk is None and (self_w + sup_w) > 0:
        renorm_factor = 1.0 / (self_w + sup_w)
        total = (self_contribution + sup_contribution) * renorm_factor

    return round(total, 2)

'''

if 'def compute_smart_weights(' not in code:
    first_route = code.find('\n@app.route(')
    if first_route > 0:
        code = code[:first_route] + smart_weights_func + code[first_route:]
        print("  ✅ Smart weights functions added")

# ═══════════════════════════════════════════════════════════════
# Update finalize logic in review_fill_supervisor
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Updating finalize logic ...\n")

# Find the finalize block — calculates final composite
old_final = """                # Final = Self*0.30 + Supervisor*0.70
                self_score = (self_rating['composite_score'] if self_rating else 0) or 0
                sup_score = scores['composite_score'] or 0
                final = round(float(self_score) * 0.30 + float(sup_score) * 0.70, 2)
                final_level = _level_from_score(final)"""

new_final = """                # STAGE 4: Risk-adapted smart weights
                self_score = (self_rating['composite_score'] if self_rating else 0) or 0
                sup_score = scores['composite_score'] or 0

                # Fetch linked prediction + employee data
                _linked_pred = None
                if rr.get('prediction_id'):
                    _linked_pred = query("SELECT * FROM predictions WHERE id=%s",
                                        (rr['prediction_id'],), one=True)
                _emp_data = query("SELECT * FROM employee_profiles WHERE id=%s",
                                  (rr['employee_profile_id'],), one=True)

                # Get smart weights
                weights = compute_smart_weights(self_rating, ratings, _linked_pred, _emp_data)
                _self_w, _sup_w, _ml_w, _reason = weights

                # Compute final with ML factor
                ml_risk_val = _linked_pred.get('churn_probability') if _linked_pred else None
                final = compute_final_composite(self_score, sup_score, ml_risk_val, weights)
                final_level = _level_from_score(final)

                log.info(f"Smart weights for review {review_id}: "
                         f"Self={_self_w*100:.0f}% Sup={_sup_w*100:.0f}% ML={_ml_w*100:.0f}% "
                         f"reason='{_reason}'")"""

if old_final in code:
    code = code.replace(old_final, new_final)
    print("  ✅ Finalize logic updated to use smart weights")
else:
    print("  ℹ️  Original finalize pattern not found — may be already updated")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("\n  ✅ app.py is valid")
except SyntaxError as e:
    print(f"\n  ❌ Syntax: line {e.lineno}: {e.msg}")
    sys.exit(1)

print("\n" + "="*72)
print("  ✅ STAGE 4 COMPLETE — Smart weights active!")
print("="*72)
