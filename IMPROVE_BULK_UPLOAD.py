"""
🎯 IMPROVE BULK UPLOAD — Make CSV upload more forgiving + show helpful errors
==============================================================================
Current issues with the upload route:
1. Column names are case-sensitive (e.g., 'age' won't match 'Age')
2. Department mapping is incomplete (no Education, Operations, etc.)
3. Errors are silent — users see "0 employees" without knowing why
4. Doesn't use V2 models or new fields

This script:
1. Adds a 'normalize_csv_headers' helper to handle case differences
2. Expands the department mapping
3. Logs each row's failure reason
4. Returns detailed per-row results to show what went wrong
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"

print("="*70)
print("  🎯 IMPROVE BULK UPLOAD")
print("="*70 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_bulk'))
print("💾 Backup: app.py.bak_bulk\n")

with open(APP_PY, 'r') as f:
    code = f.read()

# Find the upload_csv function
upload_pattern = re.search(
    r"(@app\.route\(['\"]\/upload['\"][^)]*\)\s*\n"
    r"@login_required\s*\n"
    r"def upload_csv\(\):\s*\n)"
    r"(.*?)"
    r"(    return render_template\('upload\.html', results=results, error=error, success=success\))",
    code,
    re.DOTALL
)

if not upload_pattern:
    print("❌ Could not find upload_csv function")
    sys.exit(1)

print("✅ Found upload_csv function\n")

# Build new improved upload function body
new_body = '''    import csv
    results       = []
    error_rows    = []  # detailed list of which rows failed and why
    error         = None
    success       = None
    iid           = session.get('institution_id')
    uid           = session.get('user_id')
    user_role     = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    all_institutions = []
    if is_super_admin:
        all_institutions = query("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY name") or []

    if request.method == 'POST':
        # Super Admin: pick the target institution from form
        if is_super_admin:
            sel = request.form.get('target_institution_id', '').strip()
            if sel.isdigit():
                iid = int(sel)
            else:
                error = 'Please select an institution before uploading.'
        if not error:
            file = request.files.get('csv_file')
            if not file or file.filename == '':
                error = 'Please select a CSV file.'
            elif not file.filename.endswith('.csv'):
                error = 'Only .csv files are allowed.'
            else:
                try:
                    stream = io.StringIO(file.stream.read().decode('utf-8-sig'))  # utf-8-sig handles BOM
                    reader = csv.DictReader(stream)
                    rows   = list(reader)
                    if not rows:
                        error = 'CSV file is empty.'
                    else:
                        # Normalise headers (lowercase, strip whitespace)
                        normalized_rows = []
                        for row in rows:
                            normalized_rows.append({
                                k.strip().lower(): (v.strip() if isinstance(v, str) else v)
                                for k, v in row.items() if k
                            })

                        # Department mapping (expanded)
                        DEPT_MAP_UP = {
                            'finance': 0, 'hr': 1, 'human resources': 1,
                            'it': 2, 'information technology': 2,
                            'sales': 3, 'marketing': 3,
                            'education': 4, 'academic': 4,
                            'administration': 5, 'admin': 5,
                            'operations': 6, 'support': 6,
                            'library': 7,
                        }
                        OT_MAP = {'yes': 1, 'no': 0, 'true': 1, 'false': 0, '1': 1, '0': 0, 'y': 1, 'n': 0}

                        for row_num, row in enumerate(normalized_rows, start=2):
                            try:
                                # Validate required columns
                                required = ['age', 'salary', 'years', 'department', 'overtime',
                                            'work_life_balance', 'job_satisfaction', 'monthly_overtime',
                                            'distance_from_home', 'last_promotion_years', 'performance_rating']
                                missing = [c for c in required if c not in row or row[c] == '']
                                if missing:
                                    error_rows.append({
                                        'row': row_num,
                                        'name': row.get('employee_name', '(no name)'),
                                        'reason': f"Missing fields: {', '.join(missing)}"
                                    })
                                    continue

                                emp_name    = row.get('employee_name', '').strip()
                                age         = int(row['age'])
                                sal         = float(row['salary'])
                                yrs         = int(row['years'])
                                dept_str    = row['department'].strip().lower()
                                if dept_str not in DEPT_MAP_UP:
                                    error_rows.append({
                                        'row': row_num,
                                        'name': emp_name or '(no name)',
                                        'reason': f"Unknown department: '{row['department']}'. Valid: HR, IT, Finance, Sales, Education, Administration, Operations, Marketing, Library"
                                    })
                                    continue
                                dept        = DEPT_MAP_UP[dept_str]
                                dept_name   = row['department'].strip().title()
                                ot_str      = row['overtime'].strip().lower()
                                if ot_str not in OT_MAP:
                                    error_rows.append({
                                        'row': row_num,
                                        'name': emp_name or '(no name)',
                                        'reason': f"Invalid overtime value: '{row['overtime']}'. Use 'Yes' or 'No'"
                                    })
                                    continue
                                overtime    = OT_MAP[ot_str]
                                ot_label    = 'Yes' if overtime == 1 else 'No'
                                bal         = int(row['work_life_balance'])
                                job_sat     = int(row['job_satisfaction'])
                                monthly_ot  = int(row['monthly_overtime'])
                                distance    = int(row['distance_from_home'])
                                last_promo  = int(row['last_promotion_years'])
                                performance = int(row['performance_rating'])

                                # Optional V2 fields (default to None or 0)
                                completion_rate = float(row.get('task_completion_rate', 0) or 0)
                                certs_count    = int(float(row.get('certifications_count', 0) or 0))
                                courses_count  = int(float(row.get('courses_completed', 0) or 0))
                                training_hrs   = int(float(row.get('training_hours', 0) or 0))
                                job_category   = row.get('job_category', '').strip().lower() or 'administrative'

                                # Use V2 encoder if available
                                if 'encode_v2_input' in dir() and USING_V2:
                                    features = encode_v2_input(
                                        age, sal, yrs,
                                        DEPT_LABELS.get(dept, 'Hr'),
                                        bal, job_sat,
                                        ot_label,
                                        monthly_ot, distance, last_promo, performance,
                                        job_category,
                                        completion_rate or 100.0,
                                        certs_count, courses_count, training_hrs,
                                    )
                                else:
                                    features = np.array([[age, sal, yrs, dept, bal, job_sat,
                                                           overtime, monthly_ot, distance,
                                                           last_promo, performance]], dtype=float)

                                features_scaled = scaler.transform(features)
                                ml_results = predict_ensemble(features_scaled)
                                prob = ml_results['ensemble_prob'] if ml_results else float(rf_model.predict_proba(features_scaled)[0][1])
                                churn_result    = 'Yes' if prob >= 0.5 else 'No'
                                risk, risk_icon = get_risk_level(prob)
                                advice          = get_advice(risk)

                                execute("""
                                    INSERT INTO predictions
                                    (institution_id, created_by, employee_name,
                                     age, salary, years, department, overtime,
                                     work_life_balance, job_satisfaction, monthly_overtime,
                                     distance_from_home, last_promotion_years, performance_rating,
                                     churn_result, probability, risk_level, advice)
                                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                                """, (iid, uid, emp_name, age, sal, yrs, dept_name, ot_label,
                                      bal, job_sat, monthly_ot, distance, last_promo, performance,
                                      churn_result, round(prob*100,1), risk, advice))
                                results.append({
                                    'employee_name': emp_name or f'(row {row_num})',
                                    'department': dept_name,
                                    'churn_result': churn_result,
                                    'probability': round(prob*100,1),
                                    'risk_level': risk,
                                    'advice': advice,
                                })
                            except (ValueError, KeyError) as row_err:
                                error_rows.append({
                                    'row': row_num,
                                    'name': row.get('employee_name', '(no name)'),
                                    'reason': f"Data error: {row_err}"
                                })
                                continue
                            except Exception as row_err:
                                error_rows.append({
                                    'row': row_num,
                                    'name': row.get('employee_name', '(no name)'),
                                    'reason': f"Error: {str(row_err)[:100]}"
                                })
                                log.warning(f"Row {row_num} error: {row_err}")
                                continue

                        if results:
                            success = f'{len(results)} employee(s) processed successfully!'
                        if error_rows:
                            error = f'{len(error_rows)} row(s) failed. See details below.'
                        if not results and not error_rows:
                            error = 'No data was processed. Please check your CSV format.'
                        if results:
                            log_audit('BULK_UPLOAD', f"Uploaded {len(results)} predictions via CSV ({len(error_rows)} failed)")
                except Exception as e:
                    error = f'Error reading CSV: {e}'
'''

# Replace the function body
old_full = upload_pattern.group(0)
new_full = upload_pattern.group(1) + new_body + '    return render_template(\'upload.html\', results=results, error=error, success=success, error_rows=error_rows, all_institutions=all_institutions, is_super_admin=is_super_admin)'

code = code.replace(old_full, new_full, 1)

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("✅ Code is syntactically valid\n")
except SyntaxError as e:
    print(f"❌ Syntax error at line {e.lineno}: {e.msg}")
    sys.exit(1)

print("="*70)
print("  ✅ BULK UPLOAD IMPROVED!")
print("="*70)
print("""
📋 What changed:
  ✅ Headers are now case-insensitive (Age = age = AGE)
  ✅ Whitespace is stripped from values
  ✅ UTF-8-sig encoding handles BOM (Excel exports)
  ✅ Department mapping expanded (HR/IT/Finance/Sales/Education/etc)
  ✅ Overtime accepts: Yes/No/Y/N/1/0/True/False
  ✅ Each failed row is reported with row number + reason
  ✅ Super Admin can select target institution
  ✅ Uses V2 ensemble model if available
  ✅ Optional v2 fields supported (job_category, task_completion_rate, etc.)

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

🧪 Test:
   1. Use sample_employees.csv (15 rows of test data)
   2. Login → /upload
   3. Upload the CSV
   4. Should see 15 employees processed!
""")
