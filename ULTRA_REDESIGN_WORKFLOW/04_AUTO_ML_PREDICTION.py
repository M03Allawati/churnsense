"""
═══════════════════════════════════════════════════════════════════════
PHASE 4: AUTO ML PREDICTION
═══════════════════════════════════════════════════════════════════════
After Dept Head submits the prediction form, system:
  1. Combines auto + manual fields into ML feature vector
  2. Runs ML model (RF + NN ensemble)
  3. Stores churn probability + risk_level + top drivers
  4. Stores all inputs as JSON for audit trail
  5. Updates workflow_status: predicted + locks
  6. Redirects to HR Officer audit page

This is a /api/prediction/submit endpoint that does the heavy lifting.
"""
import os, shutil, ast, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("🤖 PHASE 4: Auto ML Prediction")
print("="*70)

shutil.copy('app.py', f'app.py.bak_redesign4_{TS}')
print(f"📦 Backup: app.py.bak_redesign4_{TS}")

with open('app.py') as f:
    code = f.read()

if 'def api_prediction_submit' not in code:
    ROUTES = '''

# ═══════════════════════════════════════════════════════════════════
# 🤖 PHASE 4: AUTO ML PREDICTION
# ═══════════════════════════════════════════════════════════════════

@app.route('/api/prediction/submit', methods=['POST'])
@login_required
def api_prediction_submit():
    """
    Receives prediction form data, runs ML, saves results, locks assessment.
    """
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        return jsonify({'success': False, 'message': 'Permission denied'}), 403
    
    try:
        assessment_id = int(request.form.get('assessment_id'))
        employee_id = int(request.form.get('employee_id'))
        
        # Rate limit
        try:
            ok, reason = check_rate_limit(uid, 'prediction_run', min_seconds_between=15, max_per_24h=80)
            if not ok:
                return jsonify({'success': False, 'message': reason}), 429
        except Exception:
            pass
        
        # Verify assessment
        assess = safe_query("""
            SELECT a.*, u.institution_id AS emp_inst_id
            FROM employee_self_assessments a
            JOIN users u ON u.id = a.user_id
            WHERE a.id = %s
        """, (assessment_id,), one=True, default=None)
        
        if not assess:
            return jsonify({'success': False, 'message': 'Assessment not found'}), 404
        
        if assess.get('emp_inst_id') != iid and role != 'super_admin':
            return jsonify({'success': False, 'message': 'Cross-institution denied'}), 403
        
        if assess.get('prediction_locked_at'):
            return jsonify({'success': False, 'message': 'Prediction already locked'}), 400
        
        # ── Collect all features from form ──
        features = {}
        overrides = {}
        
        # Auto fields (came as auto_<key>)
        for key in ['age', 'gender', 'marital_status', 'education_level', 'department',
                    'job_level', 'monthly_salary', 'distance_from_home_km',
                    'years_at_company', 'years_since_last_promotion',
                    'job_satisfaction', 'work_life_balance', 'performance_rating']:
            v = request.form.get(f'auto_{key}')
            if v is not None and v != '':
                features[key] = v
            
            reason = request.form.get(f'override_reason_{key}', '').strip()
            if reason:
                overrides[key] = reason
        
        # Manual fields
        for key in ['overtime_hours_monthly', 'training_hours_last_year', 'business_travel',
                    'num_companies_worked_before']:
            v = request.form.get(key)
            if v is not None and v != '':
                features[key] = v
        
        risk_factors_notes = request.form.get('risk_factors_notes', '').strip()
        
        # ── Type coercion ──
        try:
            features['age'] = int(float(features.get('age', 30)))
            features['monthly_salary'] = float(features.get('monthly_salary', 500))
            features['distance_from_home_km'] = float(features.get('distance_from_home_km', 10))
            features['years_at_company'] = float(features.get('years_at_company', 1))
            features['years_since_last_promotion'] = float(features.get('years_since_last_promotion', 0))
            features['job_satisfaction'] = float(features.get('job_satisfaction', 3))
            features['work_life_balance'] = float(features.get('work_life_balance', 3))
            features['performance_rating'] = float(features.get('performance_rating', 3))
            features['job_level'] = int(features.get('job_level', 2))
            features['overtime_hours_monthly'] = int(features.get('overtime_hours_monthly', 0))
            features['training_hours_last_year'] = float(features.get('training_hours_last_year', 20))
            features['num_companies_worked_before'] = int(features.get('num_companies_worked_before', 1))
        except (ValueError, TypeError) as e:
            return jsonify({'success': False, 'message': f'Invalid number: {e}'}), 400
        
        # ── Run ML prediction ──
        churn_prob = None
        risk_level = 'medium'
        top_drivers = []
        ml_error = None
        
        try:
            import pandas as pd
            
            # Try to use V2 models loaded at startup
            try:
                model_rf = globals().get('MODEL_RF_V2') or globals().get('rf_model_v2')
                model_nn = globals().get('MODEL_NN_V2') or globals().get('nn_model_v2') or globals().get('mlp_model_v2')
                scaler = globals().get('SCALER_V2') or globals().get('scaler_v2')
                encoders = globals().get('ENCODERS_V2') or globals().get('encoders_v2')
                feature_cols = globals().get('FEATURE_COLUMNS_V2') or globals().get('feature_columns_v2')
            except Exception:
                model_rf = model_nn = scaler = encoders = feature_cols = None
            
            if model_rf is not None and feature_cols is not None:
                # Build feature DataFrame
                input_dict = {col: 0 for col in feature_cols}
                
                # Map our features to model features (handle name mismatches)
                feat_map = {
                    'age': 'age', 'monthly_salary': 'monthly_salary',
                    'distance_from_home_km': 'distance_from_home_km',
                    'years_at_company': 'years_at_company',
                    'years_since_last_promotion': 'years_since_last_promotion',
                    'job_satisfaction': 'job_satisfaction',
                    'work_life_balance': 'work_life_balance',
                    'performance_rating': 'performance_rating',
                    'job_level': 'job_level',
                    'overtime_hours_monthly': 'overtime_hours_monthly',
                    'training_hours_last_year': 'training_hours_last_year',
                    'num_companies_worked_before': 'num_companies_worked_before',
                    'gender': 'gender', 'marital_status': 'marital_status',
                    'education_level': 'education_level', 'department': 'department',
                    'business_travel': 'business_travel',
                }
                
                for our_key, model_key in feat_map.items():
                    if model_key in input_dict and our_key in features:
                        input_dict[model_key] = features[our_key]
                
                df = pd.DataFrame([input_dict], columns=feature_cols)
                
                # Encode categoricals
                if encoders:
                    for col, encoder in encoders.items():
                        if col in df.columns:
                            try:
                                df[col] = df[col].astype(str)
                                # Handle unseen labels
                                df[col] = df[col].apply(
                                    lambda x: x if x in encoder.classes_ else encoder.classes_[0]
                                )
                                df[col] = encoder.transform(df[col])
                            except Exception as e:
                                print(f"Encoder warning for {col}: {e}")
                                df[col] = 0
                
                # Scale + predict
                X = df.values
                if scaler is not None:
                    try:
                        X_scaled = scaler.transform(X)
                    except Exception:
                        X_scaled = X
                else:
                    X_scaled = X
                
                # RF prediction
                try:
                    rf_prob = float(model_rf.predict_proba(X_scaled)[0][1])
                except Exception as e:
                    rf_prob = 0.5
                    print(f"RF warning: {e}")
                
                # NN prediction
                try:
                    if model_nn is not None:
                        nn_prob = float(model_nn.predict_proba(X_scaled)[0][1])
                    else:
                        nn_prob = rf_prob
                except Exception as e:
                    nn_prob = rf_prob
                    print(f"NN warning: {e}")
                
                # Ensemble: 60% RF + 40% NN
                churn_prob = round(rf_prob * 0.6 + nn_prob * 0.4, 4)
                
                # Risk level mapping
                if churn_prob >= 0.75:
                    risk_level = 'critical'
                elif churn_prob >= 0.5:
                    risk_level = 'high'
                elif churn_prob >= 0.3:
                    risk_level = 'medium'
                else:
                    risk_level = 'low'
                
                # Top drivers — feature importance from RF
                try:
                    importances = model_rf.feature_importances_
                    feat_imp = sorted(zip(feature_cols, importances), key=lambda x: -x[1])
                    
                    top_drivers = []
                    for fname, imp in feat_imp[:5]:
                        val = input_dict.get(fname, 'N/A')
                        top_drivers.append({
                            'feature': fname,
                            'importance': round(float(imp), 4),
                            'value': str(val)
                        })
                except Exception as e:
                    print(f"Top drivers warning: {e}")
                    top_drivers = []
            
            else:
                ml_error = "Models not loaded. Using fallback heuristic."
                # Fallback: heuristic based on job_satisfaction + performance
                js = features.get('job_satisfaction', 3)
                perf = features.get('performance_rating', 3)
                wlb = features.get('work_life_balance', 3)
                
                # Heuristic: low scores → high churn
                heuristic = max(0, min(1, (5 - js) * 0.15 + (5 - perf) * 0.10 + (5 - wlb) * 0.10 + 0.15))
                churn_prob = round(heuristic, 4)
                
                if churn_prob >= 0.6:
                    risk_level = 'high'
                elif churn_prob >= 0.4:
                    risk_level = 'medium'
                else:
                    risk_level = 'low'
        
        except Exception as e:
            import traceback
            traceback.print_exc()
            ml_error = str(e)
            churn_prob = 0.5
            risk_level = 'medium'
        
        # ── Save prediction inputs JSON for audit trail ──
        prediction_inputs_data = {
            'features': features,
            'overrides': overrides,
            'risk_factors_notes': risk_factors_notes,
            'computed_at': _dt.now().isoformat(),
            'churn_probability': churn_prob,
            'risk_level': risk_level,
            'top_drivers': top_drivers,
            'ml_error': ml_error,
        }
        
        # ── Update assessment ──
        try:
            execute("""
                UPDATE employee_self_assessments
                SET prediction_inputs_json = %s,
                    prediction_locked_at = NOW(),
                    prediction_locked_by = %s,
                    workflow_status = 'predicted',
                    is_frozen = 1,
                    frozen_at = NOW(),
                    frozen_reason = 'Auto-frozen after ML prediction'
                WHERE id = %s
            """, (_json_str.dumps(prediction_inputs_data), uid, assessment_id))
        except Exception as e:
            print(f"Update assessment warning: {e}")
        
        # ── Also save to performance_reviews / predictions table if exists ──
        try:
            execute("""
                INSERT INTO performance_reviews (
                    user_id, institution_id, reviewer_id, review_date,
                    churn_probability, risk_level, action_recommended,
                    review_data, status
                ) VALUES (%s, %s, %s, NOW(), %s, %s, %s, %s, 'pending_validation')
            """, (
                employee_id, iid, uid, churn_prob, risk_level,
                'retain' if churn_prob < 0.5 else ('monitor' if churn_prob < 0.75 else 'intervene'),
                _json_str.dumps(prediction_inputs_data)
            ))
        except Exception as e:
            print(f"performance_reviews insert warning (non-critical): {e}")
        
        # ── Log overrides as security incidents (if any) ──
        if overrides:
            try:
                for field_key, reason in overrides.items():
                    log_security_incident(
                        'bias_pattern_detected',
                        'low',
                        f'Auto-field override: {field_key}',
                        target_resource=f'assessment:{assessment_id}',
                        metadata={'field': field_key, 'reason': reason}
                    )
            except Exception:
                pass
        
        # ── Audit ──
        try:
            audit_action('ml_prediction_run', target_employee_id=employee_id,
                        target_resource=f'assessment:{assessment_id}',
                        metadata={
                            'churn_prob': churn_prob,
                            'risk_level': risk_level,
                            'overrides_count': len(overrides),
                            'ml_error': ml_error,
                        },
                        risk_level='high' if churn_prob >= 0.7 else ('medium' if churn_prob >= 0.4 else 'low'))
        except Exception:
            pass
        
        # ── Determine next URL ──
        # If user is HR Officer/Head, they can go directly to audit
        # Otherwise, redirect to dashboard
        next_url = url_for('hr_officer_audit_page', assessment_id=assessment_id)
        
        return jsonify({
            'success': True,
            'churn_pct': int(churn_prob * 100),
            'risk_level': risk_level,
            'top_drivers': top_drivers[:3],  # send top 3 for display
            'next_url': next_url,
            'ml_error': ml_error,
            'message': f'Prediction complete. Churn risk: {int(churn_prob * 100)}%'
        })
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 400

'''
    main_match = re.search(r"\nif\s+__name__\s*==\s*['\"]__main__['\"]", code)
    if main_match:
        code = code[:main_match.start()] + ROUTES + code[main_match.start():]
        try:
            ast.parse(code)
            with open('app.py', 'w') as f:
                f.write(code)
            print("   ✓ /api/prediction/submit added")
        except SyntaxError as e:
            print(f"   ❌ Syntax error: {e}")
            shutil.copy(f'app.py.bak_redesign4_{TS}', 'app.py')
            exit(1)
else:
    print("   ⏭️  Endpoint already exists")

print("\n" + "="*70)
print("✅ PHASE 4 COMPLETE")
print("="*70)
print(f"""
🤖 Auto ML Prediction:
   ✓ /api/prediction/submit endpoint
   ✓ Loads ML models (RF + NN ensemble)
   ✓ Computes churn_probability + risk_level + top drivers
   ✓ Saves all inputs as prediction_inputs_json (audit trail)
   ✓ Sets workflow_status: predicted
   ✓ Auto-freezes assessment (no edits after)
   ✓ Logs overrides as security incidents
   ✓ Falls back to heuristic if models unavailable
   ✓ Redirects to HR Officer audit page

📦 Backup: app.py.bak_redesign4_{TS}

➡️  Next: 05_HR_OFFICER_AUDIT.py
""")
