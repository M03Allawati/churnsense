"""
ChurnSense V4.0 — Smart Auto-Fill Engine

Provides AI-driven auto-fill for ML prediction inputs based on:
- DB lookups (users, performance tables)
- Computed values from 20-question assessment
- Smart fallbacks for missing data

All functions are pure (no DB writes); return values used by predict routes.
"""

from datetime import date, datetime


def compute_age_from_dob(dob):
    """Compute age in years from date_of_birth. Returns None if no dob."""
    if not dob:
        return None
    today = date.today()
    if isinstance(dob, datetime):
        dob = dob.date()
    try:
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    except (TypeError, AttributeError):
        return None


def compute_years_at_company(hire_date):
    """Compute years at company from hire_date. Returns None if no hire_date."""
    if not hire_date:
        return None
    today = date.today()
    if isinstance(hire_date, datetime):
        hire_date = hire_date.date()
    try:
        delta = today - hire_date
        return round(delta.days / 365.25, 1)
    except (TypeError, AttributeError):
        return None


def safe_avg(values):
    """Average non-None values; returns None if no valid values."""
    valid = [v for v in values if v is not None]
    if not valid:
        return None
    return sum(valid) / len(valid)


def compute_jobsat_from_20q(assessment):
    """
    Compute Job Satisfaction (1-5) from 20-question answers.
    Uses: purpose, clarity, growth, respect dimensions (career-related)
    """
    if not assessment:
        return None
    
    cols = ['purpose_q1', 'purpose_q2', 'clarity_q1', 'clarity_q2',
            'growth_q1', 'growth_q2', 'growth_q3', 'respect_q1']
    values = [assessment.get(c) for c in cols]
    avg = safe_avg(values)
    if avg is None:
        # Fallback to legacy js_q1-3
        legacy = [assessment.get('js_q1'), assessment.get('js_q2'), assessment.get('js_q3')]
        avg = safe_avg(legacy)
    return round(avg) if avg is not None else None


def compute_wlb_from_wellbeing(assessment):
    """
    Compute Work-Life Balance (1-5) from wellbeing questions.
    Uses: wellbeing_q1 through wellbeing_q4
    """
    if not assessment:
        return None
    
    cols = ['wellbeing_q1', 'wellbeing_q2', 'wellbeing_q3', 'wellbeing_q4']
    values = [assessment.get(c) for c in cols]
    avg = safe_avg(values)
    if avg is None:
        # Fallback to legacy wlb_q1-2
        legacy = [assessment.get('wlb_q1'), assessment.get('wlb_q2')]
        avg = safe_avg(legacy)
    return round(avg) if avg is not None else None


def get_db_autofill(user, assessment=None, staff_perf=None):
    """
    Master auto-fill function. Returns dict of ML-ready fields.
    
    Args:
        user: dict from users table (required)
        assessment: dict from employee_self_assessments (optional)
        staff_perf: dict from employee_performance_self (optional)
    
    Returns:
        Dict with auto-filled fields. None for unavailable.
    """
    if not user:
        return {}
    
    result = {
        # Tier 1: Direct DB lookup
        'age': compute_age_from_dob(user.get('date_of_birth')),
        'salary': user.get('salary'),
        'years_at_company': compute_years_at_company(user.get('hire_date')),
        'distance_from_home': user.get('distance_from_home_km'),
        'overtime_hours_monthly': user.get('overtime_hours_monthly'),
        'years_since_promotion': user.get('years_since_last_promotion'),
        'department': user.get('department'),
        'department_id': user.get('department_id'),
        'job_title': user.get('job_title'),
        'job_level': user.get('job_level'),
        'education_level': user.get('education_level'),
        'marital_status': user.get('marital_status'),
        'gender': user.get('gender'),
    }
    
    # Tier 2: Computed from assessment (if available)
    if assessment:
        result['job_satisfaction_estimated'] = compute_jobsat_from_20q(assessment)
        result['work_life_balance_estimated'] = compute_wlb_from_wellbeing(assessment)
        result['assessment_overall_score'] = assessment.get('overall_score')
    
    # Tier 3: Performance data (if available)
    if staff_perf:
        result['tasks_completed'] = staff_perf.get('tasks_completed_self', 0)
        result['tasks_assigned'] = staff_perf.get('tasks_assigned_self', 0)
        result['certifications'] = staff_perf.get('certifications_count_self', 0)
        result['training_hours'] = staff_perf.get('training_hours_self', 0)
        result['skills_score_self'] = staff_perf.get('skills_score_self')
        # NEW V4.0 fields
        result['staff_jobsat_explicit'] = staff_perf.get('staff_jobsat_explicit')
        result['staff_overtime_weekly'] = staff_perf.get('staff_overtime_weekly_hrs', 0)
    
    return result


def triangulate_features(staff_data, hod_data, hr_data, hod_review=None):
    """
    V4.0 ML Feature Triangulation Engine.
    
    Combines values from 3 perspectives (Staff + HoD + HR/DB) to produce
    final ML feature values. Detects gaps and returns discrepancy boost.
    
    Returns:
        dict with: final_features, gap_metrics, discrepancy_boost
    """
    if not staff_data:
        staff_data = {}
    if not hod_data:
        hod_data = {}
    if not hr_data:
        hr_data = {}
    
    result = {
        'final_features': {},
        'gap_metrics': {},
        'discrepancy_boost': 1.0,
        'sources_used': {}
    }
    
    # ─── Job Satisfaction (Staff is source) ──────────────
    js_explicit = staff_data.get('staff_jobsat_explicit')
    js_estimated = staff_data.get('job_satisfaction_estimated')
    js_final = js_explicit if js_explicit else js_estimated
    if js_final:
        result['final_features']['job_satisfaction'] = js_final
        result['sources_used']['job_satisfaction'] = 'staff_explicit' if js_explicit else 'staff_20q_avg'
    
    # ─── Work-Life Balance (Triangulated!) ───────────────
    wlb_staff = staff_data.get('work_life_balance_estimated')
    wlb_hod = hod_data.get('hod_wlb_observed')
    
    if wlb_staff is not None and wlb_hod is not None:
        gap = abs(wlb_staff - wlb_hod)
        result['gap_metrics']['wlb_gap'] = gap
        
        if gap > 1.5:
            # Huge gap - HoD weighted more (observer effect)
            wlb_final = round(wlb_staff * 0.4 + wlb_hod * 0.6)
            result['discrepancy_boost'] *= 1.15
            result['sources_used']['work_life_balance'] = 'hod_weighted (gap > 1.5)'
        else:
            wlb_final = round((wlb_staff + wlb_hod) / 2)
            result['sources_used']['work_life_balance'] = 'staff_hod_average'
        result['final_features']['work_life_balance'] = wlb_final
    elif wlb_staff is not None:
        result['final_features']['work_life_balance'] = wlb_staff
        result['sources_used']['work_life_balance'] = 'staff_only'
    elif wlb_hod is not None:
        result['final_features']['work_life_balance'] = wlb_hod
        result['sources_used']['work_life_balance'] = 'hod_only'
    
    # ─── Performance Rating (HoD is source - more reliable) ─
    perf_hod_explicit = hod_data.get('hod_perf_rating_observed')
    perf_review = hod_review.get('skills_score_observed') if hod_review else None
    perf_staff = staff_data.get('skills_score_self')
    
    perf_final = perf_hod_explicit or perf_review or perf_staff
    if perf_final:
        result['final_features']['performance_rating'] = int(round(float(perf_final)))
        if perf_hod_explicit:
            result['sources_used']['performance_rating'] = 'hod_explicit'
        elif perf_review:
            result['sources_used']['performance_rating'] = 'hod_review'
        else:
            result['sources_used']['performance_rating'] = 'staff_self'
        
        # Check perf staff vs hod gap
        if perf_staff and (perf_hod_explicit or perf_review):
            perf_hod_val = perf_hod_explicit or perf_review
            gap = abs(float(perf_staff) - float(perf_hod_val))
            result['gap_metrics']['perf_gap'] = gap
            if gap > 1.5:
                result['discrepancy_boost'] *= 1.10
    
    # ─── Overtime (Cross-validated from 3 sources) ──────
    ot_staff = staff_data.get('staff_overtime_weekly')
    ot_hod = hod_data.get('hod_overtime_observed_hrs')
    ot_db_monthly = hr_data.get('overtime_hours_monthly')
    ot_db_weekly = (ot_db_monthly / 4) if ot_db_monthly else None
    
    ot_values = [v for v in [ot_staff, ot_hod, ot_db_weekly] if v is not None and v > 0]
    if ot_values:
        # Use median (most robust)
        ot_values_sorted = sorted(ot_values)
        n = len(ot_values_sorted)
        median = ot_values_sorted[n//2] if n % 2 == 1 else (ot_values_sorted[n//2-1] + ot_values_sorted[n//2]) / 2
        result['final_features']['overtime'] = round(median, 1)
        result['sources_used']['overtime'] = f'median_of_{n}_sources'
        
        # Gap detection
        if ot_staff and ot_hod and abs(ot_staff - ot_hod) > 5:
            result['gap_metrics']['overtime_gap'] = abs(ot_staff - ot_hod)
            result['discrepancy_boost'] *= 1.05
    
    # Cap discrepancy boost
    result['discrepancy_boost'] = min(result['discrepancy_boost'], 1.5)
    
    return result
