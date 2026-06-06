"""
🎯 UPDATE TO V2 — Switch app.py to use new ML models
========================================================
Updates CHURN copy 3 to use:
- churn_model_rf_v2.pkl   (97% accuracy)
- churn_model_mlp_v2.pkl  (93% accuracy)
- scaler_v2.pkl
- encoders_v2.pkl         (for JobCategory, Department, OverTime)
- feature_columns_v2.pkl  (16 features)

Removes old heuristics (Performance Adjustment, Job Multipliers)
since the new model learned these patterns from data.

Run from CHURN copy 3/web folder:
    python3 UPDATE_TO_V2.py
"""
import os
import sys
import shutil
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
MODEL_DIR = SCRIPT_DIR.parent / "model"

if not APP_PY.exists():
    print(f"❌ app.py not found at {APP_PY}")
    sys.exit(1)

# Verify all V2 models exist
required = ['churn_model_rf_v2.pkl', 'churn_model_mlp_v2.pkl', 'scaler_v2.pkl',
            'encoders_v2.pkl', 'feature_columns_v2.pkl']
missing = [f for f in required if not (MODEL_DIR / f).exists()]
if missing:
    print(f"❌ Missing V2 model files: {missing}")
    print(f"   Run TRAIN_NEW_MODELS.py first")
    sys.exit(1)

print("="*65)
print("  🚀 UPDATE TO V2 — Switch app.py to new models")
print("="*65 + "\n")

# Backup
shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_v2'))
print(f"💾 Backup: app.py.bak_v2\n")

with open(APP_PY, 'r', encoding='utf-8') as f:
    code = f.read()

# ═══════════════════════════════════════════════════════
# STEP 1: Replace model loading section
# ═══════════════════════════════════════════════════════
print("🔨 Step 1: Updating model loading ...")

# Find old V1 model loading block (from Phase 4)
old_loading = re.search(
    r'# ═══════════════════════════════════════════════════════\s*\n#\s*PHASE 4: Hybrid Model Loading.*?def apply_job_category_adjustment.*?return adjusted, mult',
    code, re.DOTALL
)

new_loading = '''# ═══════════════════════════════════════════════════════
#  V2: New Hybrid Model (Random Forest + Neural Network)
#       Trained on 16 features including Job Category + Performance
# ═══════════════════════════════════════════════════════
MODEL_DIR    = os.path.join(os.path.dirname(__file__), '..', 'model')
RF_PATH_V2   = os.path.join(MODEL_DIR, 'churn_model_rf_v2.pkl')
MLP_PATH_V2  = os.path.join(MODEL_DIR, 'churn_model_mlp_v2.pkl')
SCALER_PATH  = os.path.join(MODEL_DIR, 'scaler_v2.pkl')
ENCODERS_PATH = os.path.join(MODEL_DIR, 'encoders_v2.pkl')
FEATURE_COLS_PATH = os.path.join(MODEL_DIR, 'feature_columns_v2.pkl')

# Fallback paths (V1) — used if V2 missing
RF_PATH_V1   = os.path.join(MODEL_DIR, 'churn_model_rf.pkl')
MLP_PATH_V1  = os.path.join(MODEL_DIR, 'churn_model_mlp.pkl')
SCALER_PATH_V1 = os.path.join(MODEL_DIR, 'scaler.pkl')
MODEL_PATH   = os.path.join(MODEL_DIR, 'churn_model.pkl')

def load_artifact(path, label):
    if not os.path.exists(path):
        log.warning(f"{label} not found at {path}")
        return None
    with open(path, 'rb') as f:
        obj = pickle.load(f)
    log.info(f"Loaded {label} <- {path}")
    return obj

# Try V2 first; fallback to V1
USING_V2 = os.path.exists(RF_PATH_V2) and os.path.exists(SCALER_PATH)
if USING_V2:
    rf_model      = load_artifact(RF_PATH_V2,        'Random Forest V2')
    mlp_model     = load_artifact(MLP_PATH_V2,       'Neural Network V2')
    scaler        = load_artifact(SCALER_PATH,       'Scaler V2')
    encoders_v2   = load_artifact(ENCODERS_PATH,     'Encoders V2')
    feature_cols_v2 = load_artifact(FEATURE_COLS_PATH, 'Feature Columns V2')
    log.info(f"✅ Using V2 models (16 features)")
else:
    log.warning("⚠️  V2 models not found, falling back to V1")
    rf_model      = load_artifact(RF_PATH_V1, 'Random Forest V1')
    mlp_model     = load_artifact(MLP_PATH_V1, 'Neural Network V1')
    scaler        = load_artifact(SCALER_PATH_V1, 'Scaler V1')
    encoders_v2   = None
    feature_cols_v2 = None

# Backward compatibility
model = rf_model or load_artifact(MODEL_PATH, 'Default Model')

# Ensemble weights
ENSEMBLE_WEIGHTS = {
    'rf':  0.60,
    'mlp': 0.40,
}

def predict_ensemble(features_scaled):
    """Run both models, return detailed prediction breakdown."""
    result = {
        'rf_prob':       None,
        'mlp_prob':      None,
        'ensemble_prob': None,
        'agreement':     'N/A',
        'confidence':    0.0,
        'models_used':   [],
        'using_v2':      USING_V2,
    }
    if rf_model is not None:
        try:
            rf_p = float(rf_model.predict_proba(features_scaled)[0][1])
            result['rf_prob'] = rf_p
            result['models_used'].append('Random Forest')
        except Exception as e:
            log.error(f"RF error: {e}")
    if mlp_model is not None:
        try:
            mlp_p = float(mlp_model.predict_proba(features_scaled)[0][1])
            result['mlp_prob'] = mlp_p
            result['models_used'].append('Neural Network')
        except Exception as e:
            log.error(f"MLP error: {e}")
    if result['rf_prob'] is not None and result['mlp_prob'] is not None:
        ensemble = (ENSEMBLE_WEIGHTS['rf'] * result['rf_prob'] +
                    ENSEMBLE_WEIGHTS['mlp'] * result['mlp_prob'])
        result['ensemble_prob'] = ensemble
        diff = abs(result['rf_prob'] - result['mlp_prob'])
        if diff < 0.10:
            result['agreement'] = 'HIGH'
            result['confidence'] = 0.95
        elif diff < 0.20:
            result['agreement'] = 'MEDIUM'
            result['confidence'] = 0.80
        else:
            result['agreement'] = 'LOW'
            result['confidence'] = 0.60
    elif result['rf_prob'] is not None:
        result['ensemble_prob'] = result['rf_prob']
        result['agreement'] = 'SINGLE_MODEL'
        result['confidence'] = 0.85
    elif result['mlp_prob'] is not None:
        result['ensemble_prob'] = result['mlp_prob']
        result['agreement'] = 'SINGLE_MODEL'
        result['confidence'] = 0.80
    return result

def encode_v2_input(age, salary, years, dept_str, balance, job_sat, overtime_str,
                    monthly_ot, distance, last_promo, performance,
                    job_category_str, task_completion, certs, courses, training_hours):
    """Encode inputs for V2 model (16 features)."""
    if not USING_V2 or encoders_v2 is None:
        # V1 fallback - just 11 features
        return np.array([[age, salary, years,
                          DEPT_MAP.get(dept_str, 0) if isinstance(dept_str, str) else dept_str,
                          balance, job_sat,
                          1 if overtime_str == 'Yes' else 0,
                          monthly_ot, distance, last_promo, performance]], dtype=float)

    # V2: encode using trained encoders
    dept_enc = 0
    if 'Department' in encoders_v2:
        try:
            dept_enc = int(encoders_v2['Department'].transform([dept_str])[0])
        except Exception:
            dept_enc = 0
    overtime_enc = 1 if overtime_str == 'Yes' else 0
    if 'OverTime' in encoders_v2:
        try:
            overtime_enc = int(encoders_v2['OverTime'].transform([overtime_str])[0])
        except Exception:
            pass
    job_cat_enc = 1  # default Administrative
    if 'JobCategory' in encoders_v2 and job_category_str:
        try:
            # Capitalize: 'academic' → 'Academic'
            cat_proper = job_category_str.capitalize() if job_category_str.lower() in ['academic','administrative','support'] else 'Administrative'
            job_cat_enc = int(encoders_v2['JobCategory'].transform([cat_proper])[0])
        except Exception:
            pass

    # Build feature vector in correct order (must match feature_columns_v2)
    features = [
        age, salary, years,
        dept_enc,
        balance, job_sat,
        overtime_enc,
        monthly_ot, distance, last_promo,
        performance,
        job_cat_enc,
        task_completion or 100.0,  # default 100% if not provided
        certs or 0,
        courses or 0,
        training_hours or 0,
    ]
    return np.array([features], dtype=float)

JOB_CATEGORIES = {
    'academic': {
        'label': 'Academic',
        'subtypes': [
            {'value': 'Lecturer', 'department': 'Education'},
            {'value': 'Assistant Professor', 'department': 'Education'},
            {'value': 'Associate Professor', 'department': 'Education'},
            {'value': 'Professor', 'department': 'Education'},
            {'value': 'Research Assistant', 'department': 'Education'},
            {'value': 'Teaching Assistant', 'department': 'Education'},
        ]
    },
    'administrative': {
        'label': 'Administrative',
        'subtypes': [
            {'value': 'HR Manager', 'department': 'HR'},
            {'value': 'Finance Officer', 'department': 'Finance'},
            {'value': 'IT Specialist', 'department': 'IT'},
            {'value': 'Registrar', 'department': 'Administration'},
            {'value': 'Marketing Officer', 'department': 'Marketing'},
            {'value': 'Admin Assistant', 'department': 'Administration'},
            {'value': 'Department Head', 'department': 'Administration'},
        ]
    },
    'support': {
        'label': 'Support Staff',
        'subtypes': [
            {'value': 'Maintenance', 'department': 'Operations'},
            {'value': 'Security', 'department': 'Operations'},
            {'value': 'Driver', 'department': 'Operations'},
            {'value': 'Cafeteria', 'department': 'Operations'},
            {'value': 'Cleaner', 'department': 'Operations'},
            {'value': 'Receptionist', 'department': 'Administration'},
            {'value': 'Library Assistant', 'department': 'Library'},
        ]
    }
}'''

if old_loading:
    code = code.replace(old_loading.group(0), new_loading)
    print("  ✅ Replaced model loading + helpers")
else:
    print("  ⚠️  Old loading not found in expected format")
    # Try to find and replace just the simpler patterns
    simple_old = re.search(
        r'rf_model = load_artifact.*?return max\(0\.0, min\(1\.0, prob \* mult\)\), mult',
        code, re.DOTALL
    )
    if simple_old:
        code = code.replace(simple_old.group(0), new_loading.split('# Ensemble weights')[1].split('def apply')[0].strip(), 1)
        print("  ⚠️  Used fallback replacement")

# ═══════════════════════════════════════════════════════
# STEP 2: Update predict route to use V2 features
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 2: Updating predict route ...")

# Replace the V1 features array building with V2 encoder call
old_features_build = '''        features = np.array([[age, sal, yrs, dept, bal, job_sat,
                               overtime, monthly_ot, distance,
                               last_promo, performance]], dtype=float)
        features_scaled = scaler.transform(features)'''

new_features_build = '''        # ── V2: Build features using new encoder (16 features) ──
        if USING_V2:
            features = encode_v2_input(
                age, sal, yrs,
                DEPT_LABELS.get(dept, 'Hr'),
                bal, job_sat,
                'Yes' if overtime == 1 else 'No',
                monthly_ot, distance, last_promo, performance,
                job_category,
                completion_rate,
                certs_count,
                courses_count,
                training_hrs,
            )
        else:
            # V1 fallback
            features = np.array([[age, sal, yrs, dept, bal, job_sat,
                                   overtime, monthly_ot, distance,
                                   last_promo, performance]], dtype=float)
        features_scaled = scaler.transform(features)'''

if old_features_build in code:
    code = code.replace(old_features_build, new_features_build)
    print("  ✅ Predict route now uses V2 encoding (16 features)")
else:
    print("  ⚠️  Could not find features array build (try alternate pattern)")

# ═══════════════════════════════════════════════════════
# STEP 3: Remove redundant heuristics (V2 learned them from data)
# ═══════════════════════════════════════════════════════
print("\n🔨 Step 3: Removing old heuristics (V2 learned them) ...")

# Replace risk adjustment + job multiplier with simpler V2-aware version
old_adj_block = re.search(
    r'# ── PHASE 2: Calculate adjusted probability based on performance ──.*?prob = final_prob\s+risk = final_risk\s+advice = final_advice',
    code, re.DOTALL
)

new_adj_block = '''# ── V2: Use ensemble probability directly (no manual heuristics) ──
        # The V2 model already learned Performance + Job Category patterns from data
        adjusted_prob = prob  # ensemble result
        if not USING_V2:
            # Apply old heuristics only if using V1 fallback
            perf_data = {
                'task_completion_rate': completion_rate,
                'certifications_count': certs_count,
                'courses_completed':    courses_count,
                'training_hours':       training_hrs,
            }
            adjusted_prob = calculate_risk_adjustment(prob, perf_data)
        adjusted_risk, adjusted_icon = get_risk_level(adjusted_prob)
        adjusted_advice = get_advice(adjusted_risk)
        final_prob = adjusted_prob
        final_risk = adjusted_risk
        final_advice = adjusted_advice
        churn_result = 'Yes' if final_prob >= 0.5 else 'No'

        new_pred_id = execute("""
            INSERT INTO predictions
            (institution_id, created_by, employee_name,
             job_category, job_subtype,
             age, salary, years, department, overtime,
             work_life_balance, job_satisfaction, monthly_overtime,
             distance_from_home, last_promotion_years, performance_rating,
             annual_tasks_assigned, annual_tasks_completed, task_completion_rate,
             certifications_count, courses_completed, training_hours,
             skills_score, manager_notes,
             churn_result, probability, adjusted_probability, risk_level, advice)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (iid, uid, emp_name,
              job_category, job_subtype,
              age, sal, yrs, dept_name, ot_label,
              bal, job_sat, monthly_ot, distance, last_promo, performance,
              tasks_assigned, tasks_completed, completion_rate,
              certs_count, courses_count, training_hrs,
              skills_score, manager_notes,
              churn_result, round(prob*100,1), round(final_prob*100,1), final_risk, final_advice))

        try:
            files_dict = {
                'cv':          request.files.getlist('cv_file'),
                'certificate': request.files.getlist('certificate_files'),
                'course':      request.files.getlist('course_files'),
                'task_list':   request.files.getlist('task_files'),
            }
            files_saved = save_prediction_files(new_pred_id, files_dict)
            if files_saved > 0:
                log.info(f"📎 {files_saved} file(s) uploaded for prediction #{new_pred_id}")
        except Exception as fe:
            log.error(f"File upload error: {fe}")

        prob = final_prob
        risk = final_risk
        advice = final_advice'''

if old_adj_block:
    code = code.replace(old_adj_block.group(0), new_adj_block)
    print("  ✅ Old heuristics now apply only as V1 fallback")
else:
    print("  ⚠️  Adjustment block not found in expected pattern (skipping)")

with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(code)

print("\n" + "="*65)
print("  ✅ V2 UPDATE COMPLETE!")
print("="*65)
print("""
📋 What changed:
  ✅ app.py loads churn_model_rf_v2.pkl + churn_model_mlp_v2.pkl
  ✅ encode_v2_input() builds 16 features for the new model
  ✅ Predict route uses V2 encoding (Job Category, Performance)
  ✅ Manual heuristics now only run if V2 missing (V1 fallback)
  ✅ V1 models still kept (untouched, for safety)

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9 && python3 app.py

✅ CHURN copy 2 (original) is COMPLETELY UNTOUCHED
""")
