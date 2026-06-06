import io
import logging
import os
from dotenv import load_dotenv
load_dotenv()
import pickle
import secrets

# ── Twilio SMS ──
TWILIO_SID    = os.getenv("TWILIO_SID", "")
TWILIO_TOKEN  = os.getenv("TWILIO_TOKEN", "")
TWILIO_NUMBER = os.getenv("TWILIO_NUMBER", "")

def send_sms(to_number, message):
    try:
        from twilio.rest import Client
        if not str(to_number).startswith("+"):
            to_number = "+" + str(to_number)
        Client(TWILIO_SID, TWILIO_TOKEN).messages.create(
            body=message, from_=TWILIO_NUMBER, to=to_number
        )
        logging.info(f"SMS sent to {to_number}")
        return True
    except Exception as e:
        logging.error(f"SMS error: {e}")
        return False

import numpy as np
from database import (close_db, create_notification, execute,
                      get_unread_notifications, get_user_by_email,
                      get_user_by_id, query)
from email_service import (send_invitation_email, send_login_alert,
                           send_prediction_email)
from flask import (Flask, jsonify, redirect, render_template, request,
                   send_file, session, url_for, flash)
import json
from werkzeug.utils    import secure_filename
from werkzeug.security import check_password_hash, generate_password_hash

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    datefmt='%H:%M:%S'
)
log = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════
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
}

app = Flask(__name__)

# ═══════════════════════════════════════════════════
# HR Officer Sub-Types (Global HR Standards)
# Aligned with Workday, SAP SuccessFactors, Visier
# ═══════════════════════════════════════════════════
HR_OFFICER_TYPES = {
    'operations': {
        'label': 'HR Operations',
        'icon': '📋',
        'description': 'Payroll, records, admin tasks',
        'employee_prefix': 'HRO-OPS',
    },
    'recruiter': {
        'label': 'HR Recruiter',
        'icon': '🎯',
        'description': 'Hiring, sourcing, onboarding',
        'employee_prefix': 'HRO-REC',
    },
    'business_partner': {
        'label': 'HR Business Partner (HRBP)',
        'icon': '🤝',
        'description': 'Strategic partner for specific departments',
        'employee_prefix': 'HRO-BP',
    },
    'analyst': {
        'label': 'HR Analyst',
        'icon': '📊',
        'description': 'Data analysis, reporting, insights',
        'employee_prefix': 'HRO-AN',
    },
    'talent_management': {
        'label': 'Talent Management',
        'icon': '⭐',
        'description': 'Retention, development, performance',
        'employee_prefix': 'HRO-TM',
    },
    'compensation_benefits': {
        'label': 'Compensation & Benefits',
        'icon': '💰',
        'description': 'Salary, rewards, benefits design',
        'employee_prefix': 'HRO-CB',
    },
    'employee_relations': {
        'label': 'Employee Relations',
        'icon': '🤲',
        'description': 'Conflicts, grievances, mediation',
        'employee_prefix': 'HRO-ER',
    },
    'learning_development': {
        'label': 'Learning & Development',
        'icon': '📚',
        'description': 'Training programs, skill building',
        'employee_prefix': 'HRO-LD',
    },
    'generalist': {
        'label': 'HR Generalist',
        'icon': '🌐',
        'description': 'Multi-role HR for small institutions',
        'employee_prefix': 'HRO-GEN',
    },
}

def get_hr_officer_permissions(officer_type):
    """Fetch permissions dict for a given HR Officer type from DB. ALWAYS returns dict."""
    if not officer_type:
        return {}
    try:
        rows = query(
            "SELECT permission_key, permission_value FROM hr_officer_permissions WHERE officer_type=%s",
            (officer_type,)
        )
        if not rows:
            return {}
        return {r['permission_key']: bool(r['permission_value']) for r in rows}
    except Exception as e:
        print(f"[get_hr_officer_permissions ERROR] {e}")
        return {}


def safe_query(sql, args=None, one=False, default=None):
    """Execute query, return default value if any error (missing table/column)"""
    try:
        return query(sql, args, one=one) or (default if default is not None else ([] if not one else {}))
    except Exception as e:
        print(f"[safe_query] {e}")
        return default if default is not None else ([] if not one else {})

# End safe_query helper
    



# End HR Officer types

# ═══════════════════════════════════════════════════
# HR_TYPE_PROFILES: Complete blueprint for each HR Officer type
# Aligned with Workday, SAP, AIHR global standards
# ═══════════════════════════════════════════════════
HR_TYPE_PROFILES = {
    'operations': {
        'mission': 'Manage daily operations and employee records accurately',
        'welcome_msg': "Welcome back! You have records to maintain and data to process.",
        'tagline': 'Records & Operations Hub',
        'theme_color': '#64748b',  # slate
        'quick_actions': [
            {'icon': '📂', 'label': 'Employee Records', 'url_endpoint': 'ops_records', 'desc': 'View and update records'},
            {'icon': '🕐', 'label': 'Attendance', 'url_endpoint': 'ops_attendance', 'desc': "Today's attendance"},
            {'icon': '🏖️', 'label': 'Leave Requests', 'url_endpoint': 'ops_leave', 'desc': 'Pending leave'},
            {'icon': '📜', 'label': 'Documents', 'url_endpoint': 'ops_documents', 'desc': 'Letters & certificates'},
        ],
        'sidebar_items': [
            {'icon': '📂', 'label': 'Employee Records', 'endpoint': 'ops_records'},
            {'icon': '🕐', 'label': 'Attendance', 'endpoint': 'ops_attendance'},
            {'icon': '🏖️', 'label': 'Leave Management', 'endpoint': 'ops_leave'},
            {'icon': '📜', 'label': 'Documents', 'endpoint': 'ops_documents'},
        ],
    },
    'recruiter': {
        'mission': 'Attract and hire top talent for the institution',
        'welcome_msg': "Let's find the next great hire today!",
        'tagline': 'Talent Acquisition Hub',
        'theme_color': '#22c55e',  # green
        'quick_actions': [
            {'icon': '📢', 'label': 'Post Job', 'url_endpoint': 'rec_jobs', 'desc': 'New job posting'},
            {'icon': '👥', 'label': 'Candidates', 'url_endpoint': 'rec_candidates', 'desc': 'Review applications'},
            {'icon': '📅', 'label': 'Interviews', 'url_endpoint': 'rec_interviews', 'desc': "This week's schedule"},
            {'icon': '🎓', 'label': 'Onboarding', 'url_endpoint': 'rec_onboarding', 'desc': 'New hire setup'},
        ],
        'sidebar_items': [
            {'icon': '📢', 'label': 'Job Postings', 'endpoint': 'rec_jobs'},
            {'icon': '👥', 'label': 'Candidates', 'endpoint': 'rec_candidates'},
            {'icon': '📅', 'label': 'Interviews', 'endpoint': 'rec_interviews'},
            {'icon': '🎓', 'label': 'Onboarding', 'endpoint': 'rec_onboarding'},
            {'icon': '🌟', 'label': 'New Hires', 'endpoint': 'rec_new_hires'},
        ],
    },
    'business_partner': {
        'mission': 'Strategic partner connecting HR with business departments',
        'welcome_msg': "Your departments need your strategic insight today.",
        'tagline': 'Strategic HR Partnership',
        'theme_color': '#3b82f6',  # blue
        'quick_actions': [
            {'icon': '🏛️', 'label': 'My Departments', 'url_endpoint': 'hrbp_departments', 'desc': 'Departments you support'},
            {'icon': '🧠', 'label': 'New Prediction', 'url_endpoint': 'predict', 'desc': 'Analyze employee risk'},
            {'icon': '⚠️', 'label': 'At-Risk', 'url_endpoint': 'hrbp_at_risk', 'desc': 'High-risk employees'},
            {'icon': '🎯', 'label': 'Interventions', 'url_endpoint': 'hrbp_interventions', 'desc': 'Active programs'},
        ],
        'sidebar_items': [
            {'icon': '🏛️', 'label': 'My Departments', 'endpoint': 'hrbp_departments'},
            {'icon': '⚠️', 'label': 'At-Risk Employees', 'endpoint': 'hrbp_at_risk'},
            {'icon': '🎯', 'label': 'Active Interventions', 'endpoint': 'hrbp_interventions'},
            {'icon': '💬', 'label': 'Department Insights', 'endpoint': 'hrbp_insights'},
            {'icon': '📈', 'label': 'Strategic Reports', 'endpoint': 'hrbp_reports'},
        ],
    },
    'analyst': {
        'mission': 'Transform HR data into strategic insights',
        'welcome_msg': "Data is ready for your analysis.",
        'tagline': 'People Analytics Hub',
        'theme_color': '#8b5cf6',  # purple
        'quick_actions': [
            {'icon': '🧠', 'label': 'New Prediction', 'url_endpoint': 'predict', 'desc': 'Run ML model'},
            {'icon': '📈', 'label': 'ML Insights', 'url_endpoint': 'an_ml_insights', 'desc': 'Model performance'},
            {'icon': '📊', 'label': 'Reports', 'url_endpoint': 'an_reports', 'desc': 'Build reports'},
            {'icon': '📤', 'label': 'Data Exports', 'url_endpoint': 'an_exports', 'desc': 'Download data'},
        ],
        'sidebar_items': [
            {'icon': '📊', 'label': 'Advanced Analytics', 'endpoint': 'an_advanced'},
            {'icon': '📈', 'label': 'ML Model Insights', 'endpoint': 'an_ml_insights'},
            {'icon': '📤', 'label': 'Reports Builder', 'endpoint': 'an_reports'},
            {'icon': '📁', 'label': 'Data Exports', 'endpoint': 'an_exports'},
            {'icon': '🔬', 'label': 'Feature Analysis', 'endpoint': 'an_features'},
        ],
    },
    'talent_management': {
        'mission': 'Retain top talent and build career growth paths',
        'welcome_msg': "High performers are counting on you to develop them.",
        'tagline': 'Talent Excellence Hub',
        'theme_color': '#f59e0b',  # amber
        'quick_actions': [
            {'icon': '🌟', 'label': 'Talent Pool', 'url_endpoint': 'tm_pool', 'desc': 'View top talent'},
            {'icon': '✅', 'label': 'Approvals', 'url_endpoint': 'tm_approvals', 'desc': 'Approve interventions'},
            {'icon': '🚀', 'label': 'Career Paths', 'url_endpoint': 'tm_career_paths', 'desc': 'Growth tracks'},
            {'icon': '👑', 'label': 'Succession', 'url_endpoint': 'tm_succession', 'desc': 'Plan replacements'},
        ],
        'sidebar_items': [
            {'icon': '🌟', 'label': 'Talent Pool', 'endpoint': 'tm_pool'},
            {'icon': '✅', 'label': 'Approve Interventions', 'endpoint': 'tm_approvals'},
            {'icon': '🎖️', 'label': 'Recognition', 'endpoint': 'tm_recognition'},
            {'icon': '🚀', 'label': 'Career Paths', 'endpoint': 'tm_career_paths'},
            {'icon': '👑', 'label': 'Succession Planning', 'endpoint': 'tm_succession'},
        ],
    },
    'compensation_benefits': {
        'mission': 'Design fair and competitive compensation packages',
        'welcome_msg': "Pay equity needs your attention today.",
        'tagline': 'Compensation & Benefits Hub',
        'theme_color': '#eab308',  # yellow
        'quick_actions': [
            {'icon': '💵', 'label': 'Salary Overview', 'url_endpoint': 'cb_salary', 'desc': 'Pay distribution'},
            {'icon': '⚖️', 'label': 'Pay Equity', 'url_endpoint': 'cb_equity', 'desc': 'Gap analysis'},
            {'icon': '🎁', 'label': 'Benefits', 'url_endpoint': 'cb_benefits', 'desc': 'Benefits admin'},
            {'icon': '🏆', 'label': 'Bonuses', 'url_endpoint': 'cb_bonuses', 'desc': 'Distribution'},
        ],
        'sidebar_items': [
            {'icon': '💵', 'label': 'Salary Overview', 'endpoint': 'cb_salary'},
            {'icon': '⚖️', 'label': 'Pay Equity Analysis', 'endpoint': 'cb_equity'},
            {'icon': '🎁', 'label': 'Benefits Admin', 'endpoint': 'cb_benefits'},
            {'icon': '🏆', 'label': 'Bonus Distribution', 'endpoint': 'cb_bonuses'},
            {'icon': '📈', 'label': 'Market Benchmarks', 'endpoint': 'cb_benchmarks'},
        ],
    },
    'employee_relations': {
        'mission': 'Resolve conflicts and ensure a healthy workplace',
        'welcome_msg': "Build trust. Resolve issues. Make workplace better.",
        'tagline': 'Employee Relations Hub',
        'theme_color': '#ec4899',  # pink
        'quick_actions': [
            {'icon': '🚨', 'label': 'Active Cases', 'url_endpoint': 'er_cases', 'desc': 'Urgent issues'},
            {'icon': '💬', 'label': 'Grievances', 'url_endpoint': 'er_grievances', 'desc': 'Complaint inbox'},
            {'icon': '🚪', 'label': 'Exit Interviews', 'url_endpoint': 'er_exits', 'desc': 'Departures'},
            {'icon': '⚖️', 'label': 'Investigations', 'url_endpoint': 'er_investigations', 'desc': 'Open cases'},
        ],
        'sidebar_items': [
            {'icon': '🚨', 'label': 'Active Cases', 'endpoint': 'er_cases'},
            {'icon': '💬', 'label': 'Grievance Inbox', 'endpoint': 'er_grievances'},
            {'icon': '⚖️', 'label': 'Investigations', 'endpoint': 'er_investigations'},
            {'icon': '🚪', 'label': 'Exit Interviews', 'endpoint': 'er_exits'},
            {'icon': '📋', 'label': 'Policies', 'endpoint': 'er_policies'},
        ],
    },
    'learning_development': {
        'mission': 'Develop employee skills and build growth paths',
        'welcome_msg': "Empower your people with new skills today.",
        'tagline': 'Learning & Development Hub',
        'theme_color': '#06b6d4',  # cyan
        'quick_actions': [
            {'icon': '📚', 'label': 'Training Catalog', 'url_endpoint': 'ld_catalog', 'desc': 'All programs'},
            {'icon': '🎓', 'label': 'Skill Matrix', 'url_endpoint': 'ld_skills', 'desc': 'Employee skills'},
            {'icon': '🏅', 'label': 'Certifications', 'url_endpoint': 'ld_certifications', 'desc': 'Track certs'},
            {'icon': '🎯', 'label': 'Skill Gaps', 'url_endpoint': 'ld_gaps', 'desc': 'Find gaps'},
        ],
        'sidebar_items': [
            {'icon': '📚', 'label': 'Training Catalog', 'endpoint': 'ld_catalog'},
            {'icon': '🎓', 'label': 'Skill Matrix', 'endpoint': 'ld_skills'},
            {'icon': '📝', 'label': 'Course Assignments', 'endpoint': 'ld_assignments'},
            {'icon': '🏅', 'label': 'Certifications', 'endpoint': 'ld_certifications'},
            {'icon': '🎯', 'label': 'Skill Gap Analysis', 'endpoint': 'ld_gaps'},
        ],
    },
    'generalist': {
        'mission': 'Wear many hats - the all-rounder HR professional',
        'welcome_msg': "Everything in one place. Let's tackle today's priorities.",
        'tagline': 'All-in-One HR Hub',
        'theme_color': '#10b981',  # emerald
        'quick_actions': [
            {'icon': '🧠', 'label': 'New Prediction', 'url_endpoint': 'predict', 'desc': 'Run analysis'},
            {'icon': '👥', 'label': 'Manage Users', 'url_endpoint': 'admin_users', 'desc': 'User management'},
            {'icon': '📊', 'label': 'Analytics', 'url_endpoint': 'analytics', 'desc': 'View insights'},
            {'icon': '📤', 'label': 'Bulk Upload', 'url_endpoint': 'upload_csv', 'desc': 'Import data'},
        ],
        'sidebar_items': [
            {'icon': '📋', 'label': 'Employee Records', 'endpoint': 'ops_records', 'desc': 'Manage records'},
            {'icon': '🗓️', 'label': 'Leave Requests', 'endpoint': 'ops_leave', 'desc': 'Approve leave'},
            {'icon': '📄', 'label': 'Documents', 'endpoint': 'ops_documents', 'desc': 'HR documents'},
            {'icon': '🤝', 'label': 'Employee Relations', 'endpoint': 'er_cases', 'desc': 'Handle cases'},
            {'icon': '📚', 'label': 'Training', 'endpoint': 'ld_assignments', 'desc': 'Assign courses'},
        ],  # All-rounder: operational + people functions (SHRM generalist standard)
    },
}

def get_hr_type_profile(officer_type):
    """Return the profile dict for a given HR officer type"""
    return HR_TYPE_PROFILES.get(officer_type, {})

def get_current_hr_type_profile():
    """Get profile for currently logged-in HR Officer (template helper)"""
    if session.get('role') != 'hr_officer':
        return {}
    officer_type = session.get('hr_officer_type')
    return get_hr_type_profile(officer_type)

# End HR_TYPE_PROFILES


def get_hr_type_profile(officer_type):
    """Return the profile dict for a given HR officer type"""
    return HR_TYPE_PROFILES.get(officer_type, {})

def get_current_hr_type_profile():
    """Get profile for currently logged-in HR Officer (template helper)"""
    if session.get('role') != 'hr_officer':
        return {}
    officer_type = session.get('hr_officer_type')
    return get_hr_type_profile(officer_type)

# End HR_TYPE_PROFILES

# ═══════════════════════════════════════════════════
# PERMISSIONS ENGINE (Phase E)
# Role-based + HR Officer type-based permissions
# ═══════════════════════════════════════════════════
from functools import wraps

# Base permissions matrix per role (without HR Officer sub-typing)
ROLE_PERMISSIONS = {
    'super_admin': {
        'view_predictions': True, 'create_predictions': True, 'export_data': True,
        'view_salary': True, 'approve_interventions': True, 'suggest_interventions': True,
        'view_assessments': True, 'manage_users': True, 'manage_institutions': True,
    },
    'institution_manager': {
        'view_predictions': True, 'create_predictions': True, 'export_data': True,
        'view_salary': True, 'approve_interventions': True, 'suggest_interventions': True,
        'view_assessments': True, 'manage_users': True, 'manage_institutions': False,
    },
    'hr_head': {
        'view_predictions': True, 'create_predictions': True, 'export_data': True,
        'view_salary': True, 'approve_interventions': True, 'suggest_interventions': True,
        'view_assessments': True, 'manage_users': True, 'manage_institutions': False,
    },
    'hr_officer': {
        # Defaults - overridden by HR Officer type permissions (Phase B)
        'view_predictions': False, 'create_predictions': False, 'export_data': False,
        'view_salary': False, 'approve_interventions': False, 'suggest_interventions': False,
        'view_assessments': False, 'manage_users': False, 'manage_institutions': False,
    },
    'dept_head': {
        'view_predictions': True, 'create_predictions': True, 'export_data': False,
        'view_salary': False, 'approve_interventions': False, 'suggest_interventions': True,
        'view_assessments': True, 'manage_users': False, 'manage_institutions': False,
    },
    'staff_member': {
        'view_predictions': False, 'create_predictions': False, 'export_data': False,
        'view_salary': False, 'approve_interventions': False, 'suggest_interventions': False,
        'view_assessments': False, 'manage_users': False, 'manage_institutions': False,
    },
}

def can_user_do(action, user_role=None, user_id=None):
    """
    Check if a user can perform an action.
    For hr_officer, checks the type-specific permissions from DB.
    For other roles, uses ROLE_PERMISSIONS matrix.
    """
    if not user_role:
        user_role = session.get('role')
    if not user_id:
        user_id = session.get('user_id')
    
    if not user_role:
        return False
    
    # HR Officer: use type-specific permissions from DB
    if user_role == 'hr_officer' and user_id:
        try:
            # First check session for cached type
            officer_type = session.get('hr_officer_type')
            if not officer_type:
                row = query("SELECT hr_officer_type FROM users WHERE id=%s", (user_id,), one=True)
                officer_type = row.get('hr_officer_type') if row else None
            if officer_type:
                perms = get_hr_officer_permissions(officer_type) or {}
                if perms and action in perms:
                    return bool(perms[action])
        except Exception as e:
            print(f"[can_user_do hr_officer ERROR] {e}")
    
    # Fall back to role-based matrix
    role_perms = ROLE_PERMISSIONS.get(user_role, {})
    return role_perms.get(action, False)


def require_permission(action):
    """Decorator: require a specific permission. Redirects to dashboard if denied."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not can_user_do(action):
                flash(f'⛔ You do not have permission to {action.replace("_", " ")}.', 'error')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return wrapper
    return decorator


# Make can_user_do available in templates
@app.context_processor
def inject_permissions():
    return {'can_user_do': can_user_do}

@app.context_processor
def inject_hr_type_profile():
    """Make HR type profile available in all templates as `hr_type_profile`"""
    profile = get_current_hr_type_profile() if session.get('role') == 'hr_officer' else {}
    return {'hr_type_profile': profile, 'hr_type_profiles_all': HR_TYPE_PROFILES}

# End Permissions Engine

# ═══════════════════════════════════════════════════
# Dept Head Scope Helper
# Ensures dept_head only sees employees in their own department
# ═══════════════════════════════════════════════════
def apply_dept_head_scope(query_filters, user_role, user_inst_id, user_dept_id):
    """
    Returns SQL WHERE clauses + params to enforce dept_head scope.
    For dept_head: must match institution_id AND department_id.
    For other roles: no additional filtering (handled by existing logic).
    """
    clauses = []
    params = []
    if user_role == 'dept_head':
        if user_dept_id:
            clauses.append("e.department_id = %s")
            params.append(user_dept_id)
        if user_inst_id:
            clauses.append("e.institution_id = %s")
            params.append(user_inst_id)
    return clauses, params

def get_user_dept_id(user_id):
    """Get department_id for a given user (used for dept_head scoping)"""
    try:
        row = query("SELECT department_id FROM users WHERE id=%s", (user_id,), one=True)
        return row.get('department_id') if row else None
    except Exception as e:
        print(f"[get_user_dept_id] {e}")
        return None
# End dept_head scope helper
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'churnsense-secret-2025')
app.teardown_appcontext(close_db)

DEPT_MAP    = {'Finance': 0, 'HR': 1, 'IT': 2, 'Sales': 3}
DEPT_LABELS = {v: k for k, v in DEPT_MAP.items()}

# ══════════════════════════════════════════════
#  EMAIL DUPLICATE CHECKER
# ══════════════════════════════════════════════
def is_email_taken(email, exclude_user_id=None, check_recovery=False, ignore_inactive=False):
    email = email.strip().lower() if email else ''
    if not email:
        return False, None
    active_filter = " AND is_active=1" if ignore_inactive else ""
    if exclude_user_id:
        existing = query(f"SELECT id, full_name, role FROM users WHERE email=%s AND id != %s{active_filter}", (email, exclude_user_id), one=True)
    else:
        existing = query(f"SELECT id, full_name, role FROM users WHERE email=%s{active_filter}", (email,), one=True)
    if existing:
        return True, f'This email is already registered as a login email for "{existing["full_name"]}" ({existing["role"].replace("_"," ").title()}).'
    mgr = query("SELECT full_name FROM institution_managers WHERE email=%s", (email,), one=True)
    if mgr:
        return True, f'This email already exists in Institution Managers for "{mgr["full_name"]}".'
    head = query("SELECT full_name FROM hr_heads WHERE email=%s", (email,), one=True)
    if head:
        return True, f'This email already exists in HR Heads for "{head["full_name"]}".'
    if check_recovery:
        if exclude_user_id:
            rec = query("SELECT full_name, role FROM users WHERE recovery_email=%s AND id != %s", (email, exclude_user_id), one=True)
        else:
            rec = query("SELECT full_name, role FROM users WHERE recovery_email=%s", (email,), one=True)
        if rec:
            return True, f'This email is already used as a recovery email for "{rec["full_name"]}".'
        mgr_rec = query("SELECT full_name FROM institution_managers WHERE recovery_email=%s", (email,), one=True)
        if mgr_rec:
            return True, f'This email is already used as a recovery email for manager "{mgr_rec["full_name"]}".'
        head_rec = query("SELECT full_name FROM hr_heads WHERE recovery_email=%s", (email,), one=True)
        if head_rec:
            return True, f'This email is already used as a recovery email for HR Head "{head_rec["full_name"]}".'
    return False, None

# ═══════════════════════════════════════════════════════
#  ROLE TABLES SYNC — writes user to their role-specific table
# ═══════════════════════════════════════════════════════
def sync_role_table(user_id, institution_id, full_name, email, role, department=''):
    """Save user to the role-specific table with display_id synchronized."""
    try:
        if role == 'institution_manager':
            execute("DELETE FROM institution_managers WHERE user_id=%s OR email=%s", (user_id, email))
            # Generate display_id based on next IM number
            next_id = query("SELECT COALESCE(MAX(id), 0) + 1 AS n FROM institution_managers", one=True)
            display_id = f"IM-{str(next_id['n']).zfill(3)}"
            execute(
                "INSERT INTO institution_managers (user_id, institution_id, full_name, email, display_id) VALUES (%s,%s,%s,%s,%s)",
                (user_id, institution_id, full_name, email, display_id)
            )
            # Also update users.display_id
            execute("UPDATE users SET display_id=%s WHERE id=%s", (display_id, user_id))
        elif role == 'hr_head':
            execute("DELETE FROM hr_heads WHERE user_id=%s OR email=%s", (user_id, email))
            next_id = query("SELECT COALESCE(MAX(id), 0) + 1 AS n FROM hr_heads", one=True)
            display_id = f"HRH-{str(next_id['n']).zfill(3)}"
            execute(
                "INSERT INTO hr_heads (user_id, institution_id, full_name, email, department, display_id) VALUES (%s,%s,%s,%s,%s,%s)",
                (user_id, institution_id, full_name, email, department or '', display_id)
            )
            execute("UPDATE users SET display_id=%s WHERE id=%s", (display_id, user_id))
        elif role == 'hr_officer':
            execute("DELETE FROM hr_officers WHERE user_id=%s OR email=%s", (user_id, email))
            next_id = query("SELECT COALESCE(MAX(id), 0) + 1 AS n FROM hr_officers", one=True)
            display_id = f"EMP-{str(next_id['n']).zfill(3)}"
            execute(
                "INSERT INTO hr_officers (user_id, institution_id, full_name, email, department, display_id) VALUES (%s,%s,%s,%s,%s,%s)",
                (user_id, institution_id, full_name, email, department or '', display_id)
            )
            execute("UPDATE users SET display_id=%s WHERE id=%s", (display_id, user_id))
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"sync_role_table failed: {e}")

def get_risk_level(prob):
    if prob < 0.25:   return 'LOW',      '🟢'
    elif prob < 0.50: return 'MEDIUM',   '🟡'
    elif prob < 0.72: return 'HIGH',     '🟠'
    else:             return 'CRITICAL', '🔴'

def get_advice(risk):
    return {
        'LOW'     : 'Employee is stable. Keep up regular engagement check-ins.',
        'MEDIUM'  : 'Some risk factors present. Consider a career development conversation.',
        'HIGH'    : 'Significant churn signals. Schedule a 1-on-1 review soon.',
        'CRITICAL': 'Strong churn likelihood. Immediate retention action is recommended.',
    }.get(risk, '')

def get_health_score(pred):
    try:
        job_sat     = int(pred.get('job_satisfaction')  or 1)
        balance     = int(pred.get('work_life_balance') or 1)
        performance = int(pred.get('performance_rating') or 1)
        probability = float(pred.get('probability') or 0)
        sat_score   = ((job_sat - 1)     / 3) * 100
        bal_score   = ((balance - 1)     / 3) * 100
        perf_score  = ((performance - 1) / 3) * 100
        stab_score  = 100 - probability
        score = round((sat_score + bal_score + perf_score + stab_score) / 4)
        return max(0, min(100, score))
    except:
        return 0

def get_health_label(score):
    if score >= 80:   return 'Excellent', '#22c55e'
    elif score >= 60: return 'Good',      '#3b82f6'
    elif score >= 40: return 'Fair',      '#eab308'
    else:             return 'At Risk',   '#ef4444'

def get_action_plan(risk_level):
    plans = {
        'LOW': {
            'title' : 'Maintain & Engage',
            'color' : '#22c55e',
            'steps' : [
                'Schedule quarterly check-in meeting',
                'Acknowledge recent achievements publicly',
                'Discuss long-term career development goals',
                'Ensure workload remains balanced',
            ]
        },
        'MEDIUM': {
            'title' : 'Career Development Focus',
            'color' : '#eab308',
            'steps' : [
                'Schedule a 1-on-1 career conversation within 2 weeks',
                'Review salary against market benchmarks',
                'Identify growth opportunities or new responsibilities',
                'Check work-life balance and address concerns',
            ]
        },
        'HIGH': {
            'title' : 'Immediate Retention Action',
            'color' : '#f97316',
            'steps' : [
                'Schedule urgent 1-on-1 meeting within this week',
                'Conduct salary and benefits review immediately',
                'Identify root cause of dissatisfaction',
                'Create a personalised development plan',
                'Consider role adjustment or promotion if eligible',
            ]
        },
        'CRITICAL': {
            'title' : 'Emergency Intervention Required',
            'color' : '#ef4444',
            'steps' : [
                'Meet with employee TODAY — do not delay',
                'Prepare a retention package (salary, benefits, title)',
                'Escalate to senior management immediately',
                'Identify a retention sponsor (direct manager + HR head)',
                'Document all actions and follow up within 48 hours',
            ]
        },
    }
    return plans.get(risk_level, plans['LOW'])

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def role_required(*allowed_roles):
    """
    Decorator: restrict access to specific roles only.
    Use AFTER @login_required.
    
    Usage:
        @app.route('/manager/users')
        @login_required
        @role_required('institution_manager')
        def my_route(): ...
    """
    from functools import wraps
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            user_role = session.get('role', '')
            if user_role not in allowed_roles:
                flash('You do not have permission to access this page.', 'error')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return wrapper
    return decorator

def current_user():
    uid = session.get('user_id')
    return get_user_by_id(uid) if uid else None

def log_audit(action, detail=''):
    try:
        uid = session.get('user_id')
        iid = session.get('institution_id')
        ip  = request.remote_addr
        execute(
            "INSERT INTO audit_logs (user_id, institution_id, action, detail, ip_address) VALUES (%s,%s,%s,%s,%s)",
            (uid, iid, action, detail, ip)
        )
    except Exception as e:
        log.warning(f"Audit log failed: {e}")

# ══════════════════════════════════════════════
#  CASCADING LOGIN ALERT HELPER
# ══════════════════════════════════════════════
def _send_login_alert(user, ip_address):
    """يبحث عن المشرفين ويرسل login alert للجميع."""
    try:
        from datetime import datetime
        iid  = user.get('institution_id')
        role = user.get('role')
        inst = query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True)
        inst_name = inst['name'] if inst else 'ChurnSense'
        login_time = datetime.now()
        supervisors = []

        if role == 'institution_manager':
            # يرسل للـ super_admin فقط
            admins = query("SELECT email, full_name, role, recovery_email FROM users WHERE role='super_admin'")
            supervisors = admins or []

        elif role == 'hr_head':
            # يرسل للـ manager + super_admin
            managers = query(
                "SELECT email, full_name, role, recovery_email FROM users WHERE role='institution_manager' AND institution_id=%s AND is_active=1",
                (iid,)
            )
            admins = query("SELECT email, full_name, role, recovery_email FROM users WHERE role='super_admin'")
            supervisors = (managers or []) + (admins or [])

        elif role == 'hr_officer':
            # يرسل للـ hr_head + manager + super_admin
            heads = query(
                "SELECT email, full_name, role, recovery_email FROM users WHERE role='hr_head' AND institution_id=%s AND is_active=1",
                (iid,)
            )
            managers = query(
                "SELECT email, full_name, role, recovery_email FROM users WHERE role='institution_manager' AND institution_id=%s AND is_active=1",
                (iid,)
            )
            admins = query("SELECT email, full_name, role, recovery_email FROM users WHERE role='super_admin'")
            supervisors = (heads or []) + (managers or []) + (admins or [])

        send_login_alert(user, inst_name, ip_address, login_time, supervisors)
    except Exception as e:
        log.warning(f"Login alert failed: {e}")

# ══════════════════════════════════════════════
#  SMART ONBOARDING HELPERS — defined early
# ══════════════════════════════════════════════
import re as _re


def detect_user_type(email, institution_id):
    if not email or '@' not in email:
        return 'unknown'
    email_local  = email.split('@')[0].lower()
    email_domain = email.split('@')[1].lower()
    domain_info  = query(
        "SELECT * FROM institution_domains WHERE institution_id=%s",
        (institution_id,), one=True
    )
    if not domain_info:
        return 'manual'
    staff_domain   = (domain_info.get('staff_domain')   or '').lower()
    student_domain = (domain_info.get('student_domain') or '').lower()
    sep_type       = domain_info.get('separation_type', 'subdomain')
    if sep_type == 'subdomain':
        if student_domain and email_domain == student_domain:
            return 'student'
        if email_domain == staff_domain:
            return 'staff'
        return 'unknown'
    elif sep_type == 'pattern':
        if email_domain not in (staff_domain, student_domain):
            return 'unknown'
        student_pat = domain_info.get('student_pattern') or ''
        staff_pat   = domain_info.get('staff_pattern')   or ''
        if student_pat and _re.match(student_pat, email_local):
            return 'student'
        if staff_pat and _re.match(staff_pat, email_local):
            return 'staff'
        return 'unknown'
    return 'manual'


def generate_employee_id(short_code):
    """يولّد Employee ID تلقائي: MEC-2026-0001"""
    from datetime import datetime
    year = datetime.now().year
    code = (short_code or 'EMP').upper()
    last = query(
        "SELECT employee_id FROM users WHERE employee_id LIKE %s ORDER BY id DESC LIMIT 1",
        (f"{code}-{year}-%",), one=True
    )
    if not last:
        last = query(
            "SELECT employee_id FROM registration_requests WHERE employee_id LIKE %s ORDER BY id DESC LIMIT 1",
            (f"{code}-{year}-%",), one=True
        )
    seq = 1
    if last and last.get('employee_id'):
        try:
            seq = int(last['employee_id'].split('-')[-1]) + 1
        except:
            seq = 1
    return f"{code}-{year}-{seq:04d}"


def generate_employee_token(email, institution_id):
    """يولّد توكن فريد لكل موظف"""
    import random as _random
    import string
    from datetime import datetime, timedelta
    existing = query("""
        SELECT token FROM employee_tokens
        WHERE email=%s AND institution_id=%s
        AND used=0 AND expires_at > NOW()
        ORDER BY created_at DESC LIMIT 1
    """, (email, institution_id), one=True)
    if existing:
        return existing['token']
    inst = query(
        "SELECT short_code, short_name FROM institutions WHERE id=%s",
        (institution_id,), one=True
    )
    inst_code  = (inst.get('short_code') or inst.get('short_name') or 'EMP').upper() if inst else 'EMP'
    year       = datetime.now().year
    rand       = ''.join(_random.choices(string.ascii_uppercase + string.digits, k=6))
    email_hash = ''.join([c.upper() for c in email if c.isalpha()][:4]).ljust(4, 'X')
    token      = f"{inst_code}-{year}-{rand}-{email_hash}"
    expires_at = datetime.now() + timedelta(hours=24)
    execute("DELETE FROM employee_tokens WHERE email=%s AND institution_id=%s", (email, institution_id))
    execute("""
        INSERT INTO employee_tokens (institution_id, email, token, expires_at, used)
        VALUES (%s, %s, %s, %s, 0)
    """, (institution_id, email, token, expires_at))
    return token


def validate_employee_token(token, email, institution_id):
    from datetime import datetime
    rec = query("""
        SELECT * FROM employee_tokens
        WHERE token=%s AND email=%s AND institution_id=%s AND used=0
    """, (token, email, institution_id), one=True)
    if not rec:
        return False, "Invalid access token."
    if rec['expires_at'] < datetime.now():
        return False, "Access token has expired. Please start registration again."
    return True, "Valid"


def mark_employee_token_used(token):
    execute("UPDATE employee_tokens SET used=1 WHERE token=%s", (token,))


def validate_secret_code(code, institution_id):
    from datetime import datetime
    sc = query(
        "SELECT * FROM secret_codes WHERE code=%s AND institution_id=%s AND is_active=1",
        (code, institution_id), one=True
    )
    if not sc:
        return False, "Invalid secret code."
    if sc['expires_at'] < datetime.now():
        return False, "This secret code has expired."
    if sc['use_count'] >= sc['max_uses']:
        return False, "This secret code has reached its maximum usage limit."
    return True, "Valid"


def auto_approve_decision(email, institution_id, token_valid, otp_verified):
    if not token_valid or not otp_verified:
        return 'rejected', "Verification failed."
    user_type = detect_user_type(email, institution_id)
    if user_type == 'staff':
        return 'approved', "Auto-approved: all checks passed."
    elif user_type in ('unknown', 'manual'):
        return 'pending', "Manual review required by HR Head."
    else:
        return 'rejected', "Student emails are not permitted."


@app.context_processor
def inject_globals():
    from datetime import datetime as _dt
    user   = current_user()
    notifs = get_unread_notifications(user['id']) if user else []
    # ── عدد الطلبات المعلقة ──
    pending_count = 0
    if user and user.get('role') in ('hr_head', 'institution_manager', 'super_admin'):
        iid = user.get('institution_id')
        if user['role'] == 'super_admin':
            res = query("SELECT COUNT(*) as cnt FROM registration_requests WHERE status='pending'", one=True)
        else:
            res = query("SELECT COUNT(*) as cnt FROM registration_requests WHERE institution_id=%s AND status='pending'", (iid,), one=True)
        pending_count = res['cnt'] if res else 0

    # ── 🆕 Sidebar Predict Badge: pending assessments ready for ML ──
    sidebar_predict_badge = 0
    if user and user.get('role') in ('dept_head', 'hr_head', 'institution_manager', 'super_admin', 'hr_officer'):
        try:
            _uid = user.get('id')
            _iid = user.get('institution_id')
            _role = user.get('role')
            _bwhere = ""
            _bparams = [_iid]
            if _role == 'dept_head':
                _bdrow = safe_query("SELECT department FROM users WHERE id=%s", (_uid,), one=True, default=None)
                if _bdrow and _bdrow.get('department'):
                    _bwhere = " AND u.department = %s"
                    _bparams.append(_bdrow['department'])
            _bq = "SELECT COUNT(*) as cnt FROM employee_self_assessments a JOIN users u ON u.id = a.user_id WHERE a.workflow_status = 'dept_reviewed' AND a.institution_id = %s" + _bwhere
            _bres = safe_query(_bq, tuple(_bparams), one=True, default=None)
            sidebar_predict_badge = (_bres or {}).get('cnt', 0) if _bres else 0
        except Exception:
            sidebar_predict_badge = 0

    return dict(
        current_user            = user,
        notifications           = notifs,
        unread_count            = len(notifs),
        session                 = session,
        pending_approvals_count = pending_count,
        sidebar_predict_badge   = sidebar_predict_badge,
        now                     = _dt.now,
    )


# ═══════════════════════════════════════════════════════════════
#  CHURN CAUSE ANALYSIS — Explainable AI for predictions
#  Combines personal (employee-specific) + institutional trends
# ═══════════════════════════════════════════════════════════════
def analyze_churn_causes(employee_data, institution_id=None):
    """
    Analyze why this specific employee is at risk + show institutional trends.

    Args:
        employee_data: dict with employee features
        institution_id: int — to fetch institutional history

    Returns:
        dict with 'personal' and 'institutional' analysis
    """
    personal = {
        'critical': [],   # red — high impact
        'warning':  [],   # yellow — medium impact
        'positive': [],   # green — strengths
    }

    # ── Helper: extract values safely ──
    def g(k, default=0):
        v = employee_data.get(k, default)
        try:
            return float(v) if v not in (None, '') else default
        except (ValueError, TypeError):
            return default

    age            = g('age', 30)
    salary         = g('salary', 0)
    years          = g('years', 0)
    balance        = g('work_life_balance', g('balance', 3))
    job_sat        = g('job_satisfaction', 3)
    overtime       = employee_data.get('overtime', 'No')
    monthly_ot     = g('monthly_overtime', 0)
    distance       = g('distance_from_home', g('distance', 0))
    last_promo     = g('last_promotion_years', 0)
    performance    = g('performance_rating', g('performance', 3))
    completion     = g('task_completion_rate', None)
    certs          = g('certifications_count', None)
    courses        = g('courses_completed', None)
    training       = g('training_hours', None)

    # ─────────────────────────────────────────────────
    # CRITICAL ISSUES (high impact)
    # ─────────────────────────────────────────────────
    if performance and performance <= 2:
        personal['critical'].append({
            'icon': '⚠️',
            'title': 'Below-Average Performance',
            'detail': f'Performance Rating: {int(performance)}/5 (target: 3+)',
            'why': 'Low performance often correlates with disengagement and likely departure.'
        })

    if job_sat and job_sat <= 2:
        personal['critical'].append({
            'icon': '😟',
            'title': 'Low Job Satisfaction',
            'detail': f'Satisfaction Score: {int(job_sat)}/5',
            'why': 'Dissatisfied employees are 3x more likely to leave within 12 months.'
        })

    if completion is not None and completion < 50:
        personal['critical'].append({
            'icon': '📉',
            'title': 'Poor Task Completion',
            'detail': f'Completion Rate: {completion:.0f}% (target: 70%+)',
            'why': 'Low completion suggests workload mismatch or motivation issues.'
        })

    if last_promo and last_promo >= 7:
        personal['critical'].append({
            'icon': '⏰',
            'title': 'No Recent Promotion',
            'detail': f'Last promotion: {int(last_promo)} years ago',
            'why': 'Career stagnation is one of the top 3 reasons for voluntary turnover.'
        })

    if balance and balance <= 1:
        personal['critical'].append({
            'icon': '⚖️',
            'title': 'Poor Work-Life Balance',
            'detail': f'Balance Score: {int(balance)}/5',
            'why': 'Severe imbalance leads to burnout and resignation.'
        })

    # ─────────────────────────────────────────────────
    # WARNING SIGNS (medium impact)
    # ─────────────────────────────────────────────────
    if overtime == 'Yes' and monthly_ot >= 20:
        personal['warning'].append({
            'icon': '⏱️',
            'title': 'Excessive Overtime',
            'detail': f'{int(monthly_ot)} hours/month overtime',
            'why': 'Over 20 hours of monthly OT is a known burnout indicator.'
        })

    if distance and distance >= 30:
        personal['warning'].append({
            'icon': '🚗',
            'title': 'Long Commute',
            'detail': f'{int(distance)} km from home',
            'why': 'Long commutes increase fatigue and the appeal of closer alternatives.'
        })

    if performance and 2 < performance <= 3 and years >= 3:
        personal['warning'].append({
            'icon': '📊',
            'title': 'Average Performance Plateau',
            'detail': f'Performance: {int(performance)}/5 with {int(years)} years experience',
            'why': 'Mid-career employees with stagnant performance often seek change.'
        })

    if (certs is not None and certs == 0) and (courses is not None and courses == 0):
        personal['warning'].append({
            'icon': '📚',
            'title': 'No Recent Development',
            'detail': 'Zero certifications & zero courses completed',
            'why': 'Lack of growth investment suggests low engagement.'
        })

    if training is not None and training < 10:
        personal['warning'].append({
            'icon': '🎓',
            'title': 'Minimal Training',
            'detail': f'Only {int(training)} training hours',
            'why': 'Below-average training often indicates the employee is disengaging.'
        })

    if salary and years >= 5 and salary < 5000:
        personal['warning'].append({
            'icon': '💰',
            'title': 'Below-Market Compensation',
            'detail': f'{int(salary)} OMR with {int(years)} years tenure',
            'why': 'Senior employees on entry-level pay are highly likely to seek market rates.'
        })

    # ─────────────────────────────────────────────────
    # POSITIVE FACTORS (strengths)
    # ─────────────────────────────────────────────────
    if years and years >= 5:
        personal['positive'].append({
            'icon': '🏆',
            'title': 'Loyal Employee',
            'detail': f'{int(years)} years of tenure',
            'why': 'Long-tenured employees have higher institutional commitment.'
        })

    if performance and performance >= 4:
        personal['positive'].append({
            'icon': '⭐',
            'title': 'High Performer',
            'detail': f'Performance Rating: {int(performance)}/5',
            'why': 'Top performers usually receive retention attention from management.'
        })

    if job_sat and job_sat >= 4:
        personal['positive'].append({
            'icon': '😊',
            'title': 'High Job Satisfaction',
            'detail': f'Satisfaction Score: {int(job_sat)}/5',
            'why': 'Satisfied employees are significantly less likely to leave voluntarily.'
        })

    if balance and balance >= 4:
        personal['positive'].append({
            'icon': '🧘',
            'title': 'Healthy Work-Life Balance',
            'detail': f'Balance Score: {int(balance)}/5',
            'why': 'Good balance is the strongest predictor of retention.'
        })

    if certs is not None and certs >= 3:
        personal['positive'].append({
            'icon': '🎖️',
            'title': 'Active Professional Development',
            'detail': f'{int(certs)} certifications earned',
            'why': 'Investment in growth signals engagement and ambition.'
        })

    if last_promo and last_promo <= 2:
        personal['positive'].append({
            'icon': '📈',
            'title': 'Recent Promotion',
            'detail': f'Promoted within last {int(last_promo)} year(s)',
            'why': 'Recent recognition strongly reduces churn likelihood.'
        })

    # Limit each section to top 5 items
    personal['critical'] = personal['critical'][:5]
    personal['warning']  = personal['warning'][:5]
    personal['positive'] = personal['positive'][:4]

    # ═══════════════════════════════════════════════════════════
    # INSTITUTIONAL TRENDS — top causes from past predictions
    # ═══════════════════════════════════════════════════════════
    institutional = []
    if institution_id:
        try:
            from database import query as db_query
            scope = "AND institution_id = %s" if institution_id else ""
            args  = (institution_id,) if institution_id else ()

            # Look at recent HIGH/CRITICAL predictions
            high_risk_sql = f"""
                SELECT
                    SUM(CASE WHEN job_satisfaction <= 2 THEN 1 ELSE 0 END) AS low_satisfaction,
                    SUM(CASE WHEN performance_rating <= 2 THEN 1 ELSE 0 END) AS low_performance,
                    SUM(CASE WHEN last_promotion_years >= 5 THEN 1 ELSE 0 END) AS no_promotion,
                    SUM(CASE WHEN overtime = 'Yes' AND monthly_overtime >= 20 THEN 1 ELSE 0 END) AS excessive_ot,
                    SUM(CASE WHEN distance_from_home >= 30 THEN 1 ELSE 0 END) AS long_commute,
                    SUM(CASE WHEN work_life_balance <= 2 THEN 1 ELSE 0 END) AS poor_balance,
                    COUNT(*) AS total
                FROM predictions
                WHERE risk_level IN ('HIGH', 'CRITICAL')
                {scope}
                AND created_at >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
            """
            row = db_query(high_risk_sql, args, one=True)
            if row and row.get('total', 0) > 0:
                total = max(1, row['total'])
                trends = [
                    ('😟', 'Low Job Satisfaction',  row.get('low_satisfaction', 0) or 0),
                    ('📉', 'Low Performance',        row.get('low_performance', 0) or 0),
                    ('⏰', 'Lack of Promotion',      row.get('no_promotion', 0) or 0),
                    ('⏱️', 'Excessive Overtime',     row.get('excessive_ot', 0) or 0),
                    ('🚗', 'Long Commute',           row.get('long_commute', 0) or 0),
                    ('⚖️', 'Poor Work-Life Balance', row.get('poor_balance', 0) or 0),
                ]
                # Sort by count, keep non-zero
                trends = [(icon, label, count, round(count / total * 100, 1))
                          for icon, label, count in trends if count > 0]
                trends.sort(key=lambda x: -x[2])
                institutional = trends[:5]
        except Exception as e:
            log.warning(f"Could not compute institutional trends: {e}")

    return {
        'personal': personal,
        'institutional': institutional,
    }




# ═══════════════════════════════════════════════════════════════
#  PHASE 2: Performance Score Computation
# ═══════════════════════════════════════════════════════════════
def compute_performance_scores(ratings):
    """
    Compute weighted composite score from performance ratings.
    Weights: Teaching 55%, Research 20%, Personal 20%, Community 5%

    Args:
        ratings: dict with optional fields:
            teach_knowledge, teach_preparation, teach_materials,
            teach_communication, teach_examination, teach_presentation,
            research_publications, research_projects, research_memberships,
            research_affiliations,
            personal_planning, personal_time, personal_commitment, personal_initiative,
            community_associations, community_media, community_committees

    Returns:
        dict with teaching_score, research_score, personal_score,
              community_score, composite_score (all 0-100), performance_level
    """
    def avg_stars(keys):
        """Average of star ratings (1-5), scaled to 0-100. None = excluded."""
        vals = [ratings.get(k) for k in keys]
        nums = [int(v) for v in vals if v not in (None, '', 0)]
        if not nums:
            return None
        return round((sum(nums) / len(nums)) * 20, 2)  # 5 stars = 100%

    def count_score(keys, max_per_field=5):
        """Sum of counters, normalized to 0-100. max_per_field = expected max."""
        vals = [ratings.get(k, 0) or 0 for k in keys]
        try:
            total = sum(int(v) for v in vals)
        except (ValueError, TypeError):
            total = 0
        max_total = max_per_field * len(keys)
        if max_total == 0:
            return None
        return min(100, round((total / max_total) * 100, 2))

    teaching = avg_stars([
        'teach_knowledge', 'teach_preparation', 'teach_materials',
        'teach_communication', 'teach_examination', 'teach_presentation'
    ])
    research = count_score([
        'research_publications', 'research_projects',
        'research_memberships', 'research_affiliations'
    ], max_per_field=5)
    personal = avg_stars([
        'personal_planning', 'personal_time',
        'personal_commitment', 'personal_initiative'
    ])
    community = count_score([
        'community_associations', 'community_media', 'community_committees'
    ], max_per_field=3)

    # Composite (skip categories with no data)
    weights = []
    if teaching  is not None: weights.append((teaching,  0.55))
    if research  is not None: weights.append((research,  0.20))
    if personal  is not None: weights.append((personal,  0.20))
    if community is not None: weights.append((community, 0.05))

    if weights:
        total_w = sum(w for _, w in weights)
        composite = round(sum(s * w for s, w in weights) / total_w, 2) if total_w else 0
    else:
        composite = None

    # Performance level (from real college rubric)
    level = None
    if composite is not None:
        if   composite >= 90: level = 'Exceptional'
        elif composite >= 80: level = 'Exceed Target'
        elif composite >= 70: level = 'Achieved Target'
        elif composite >= 60: level = 'Need Improvement'
        else:                 level = 'Unsatisfactory'

    return {
        'teaching_score':  teaching  or 0,
        'research_score':  research  or 0,
        'personal_score':  personal  or 0,
        'community_score': community or 0,
        'composite_score': composite or 0,
        'performance_level': level,
        'has_data': composite is not None,
    }



# ═══════════════════════════════════════════════════════════════
#  UNIFIED Department mapping (Phase 2.5)
# ═══════════════════════════════════════════════════════════════
DEPT_MAP_UNIFIED = {
    'Finance': 0, 'HR': 1, 'IT': 2, 'Sales': 3, 'Education': 4,
    'Administration': 5, 'Operations': 6, 'Marketing': 7,
    'Library': 8, 'Computing': 9,
}
DEPT_LIST_UNIFIED = ['Finance', 'HR', 'IT', 'Sales', 'Education',
                      'Administration', 'Operations', 'Marketing',
                      'Library', 'Computing']

# Map ID -> department name (reverse lookup)
DEPT_ID_TO_NAME = {v: k for k, v in DEPT_MAP_UNIFIED.items()}

# Job category -> Specific roles (UNIFIED)
SPECIFIC_ROLES_UNIFIED = {
    'academic': [
        'Lecturer', 'Senior Lecturer', 'Assistant Professor',
        'Associate Professor', 'Professor', 'HoD',
        'Research Fellow', 'Teaching Assistant',
    ],
    'administrative': [
        'HR Officer', 'HR Manager', 'HR Director',
        'Finance Officer', 'Finance Manager', 'Accountant',
        'Registrar', 'Admissions Officer', 'Marketing Manager',
        'Operations Manager', 'Administrative Assistant',
    ],
    'support': [
        'IT Technician', 'IT Manager', 'Network Engineer',
        'System Administrator', 'Help Desk', 'Librarian',
        'Library Assistant', 'Maintenance', 'Security',
        'Cleaning Staff', 'Driver',
    ],
}



def get_user_by_id(user_id):
    """Fetch a user by ID."""
    return query("SELECT * FROM users WHERE id=%s", (user_id,), one=True)


# ═══════════════════════════════════════════════════════════════
#  AUDIT FIX B: Employee account auto-linking
# ═══════════════════════════════════════════════════════════════

def link_employee_to_user(employee_profile_id):
    """If employee has email, try to find matching user account.
    If user doesn't exist, create a placeholder with role='employee'.
    Returns user_id if linked, None otherwise.
    """
    emp = query("SELECT * FROM employee_profiles WHERE id=%s", (employee_profile_id,), one=True)
    if not emp or not emp.get('email'):
        return None

    # Check if user exists
    user = query("SELECT id, role FROM users WHERE email=%s AND is_active=1", (emp['email'],), one=True)
    if user:
        return user['id']

    # Create placeholder employee account (no password yet — must use forgot-password to set)
    import secrets
    import string
    random_pw = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(16))
    from werkzeug.security import generate_password_hash
    pw_hash = generate_password_hash(random_pw)

    new_id = execute(
        "INSERT INTO users (institution_id, email, full_name, password_hash, role, is_active) "
        "VALUES (%s, %s, %s, %s, %s, 1)",
        (emp['institution_id'], emp['email'], emp['full_name'], pw_hash, 'employee')
    )
    log.info(f"Auto-created employee user_id={new_id} for profile_id={employee_profile_id}")
    return new_id


def get_or_link_employee_user(employee_profile_id):
    """Returns user_id linked to employee_profile, creating it if needed."""
    return link_employee_to_user(employee_profile_id)



# ═══════════════════════════════════════════════════════════════
#  AUDIT FIX D: Role responsibility map (documentation)
# ═══════════════════════════════════════════════════════════════
#
# super_admin           : Platform owner. Manages institutions, super_admins.
# institution_manager   : Strategic. Settings, institutional analytics, 
#                          approves HR Heads, oversees the institution.
# hr_head              : Operational HR. Reviews, employees, bulk upload,
#                          dept-heads, day-to-day HR operations.
# hr_employee          : Daily ops. Creates predictions, views own work.
# employee             : Subject of evaluation. Self-assessment only.
#
# Check helper functions:

def can_create_reviews(role):
    """Only HR Head + Manager + Super Admin can initiate reviews."""
    return role in ('hr_head', 'institution_manager', 'super_admin')

def can_manage_employees(role):
    """HR Head + Manager + Super Admin can add/edit/delete employees."""
    return role in ('hr_head', 'institution_manager', 'super_admin')

def can_bulk_upload(role):
    """Bulk CSV is HR Head + Manager + Super Admin only."""
    return role in ('hr_head', 'institution_manager', 'super_admin')

def can_run_prediction(role):
    """All HR roles can run individual predictions."""
    return role in ('hr_head', 'institution_manager', 'hr_officer', 'super_admin')

def can_view_all_history(role):
    """Manager + HR Head see institution-wide; hr_employee sees own only."""
    return role in ('hr_head', 'institution_manager', 'super_admin')

def can_admin_dept_heads(role):
    """HR Head + Manager + Super Admin manage department heads."""
    return role in ('hr_head', 'institution_manager', 'super_admin')

def can_self_assess(role):
    """Employee role does self-assessment. HR roles can do override."""
    return role in ('employee', 'hr_head', 'institution_manager', 'super_admin')



# ═══════════════════════════════════════════════════════════════
#  ULTRA 2: Smart Dashboard helpers
# ═══════════════════════════════════════════════════════════════

def get_pending_actions(uid, role, iid):
    """Returns role-specific pending action items."""
    actions = []

    if role == 'staff_member':
        # Pending self-assessments
        pending = query(
            "SELECT rr.id, rr.cycle_label, ep.full_name "
            "FROM review_requests rr "
            "LEFT JOIN employee_profiles ep ON ep.id = rr.employee_profile_id "
            "WHERE rr.employee_user_id = %s AND rr.status = 'pending_self'",
            (uid,)
        ) or []
        for r in pending:
            actions.append({
                'icon': '📝',
                'title': f"Self-assessment due ({r['cycle_label']})",
                'desc': 'Complete your performance review',
                'url': f"/reviews/{r['id']}/self",
                'priority': 'high',
            })

    elif role in ('hr_head', 'institution_manager', 'super_admin', 'hr_officer'):
        # Reviews pending supervisor rating (for assigned supervisors)
        pending_sup = query(
            "SELECT rr.id, ep.full_name, rr.cycle_label "
            "FROM review_requests rr "
            "LEFT JOIN employee_profiles ep ON ep.id = rr.employee_profile_id "
            "WHERE rr.supervisor_user_id = %s AND rr.status = 'pending_supervisor' "
            "LIMIT 5",
            (uid,)
        ) or []
        for r in pending_sup:
            actions.append({
                'icon': '👔',
                'title': f"Review {r['full_name']} ({r['cycle_label']})",
                'desc': 'Employee submitted self-assessment - your turn',
                'url': f"/reviews/{r['id']}/supervisor",
                'priority': 'high',
            })

        # Overdue self-assessments (if user is HR Head/Manager)
        if role in ('hr_head', 'institution_manager', 'super_admin'):
            overdue = query(
                "SELECT COUNT(*) AS cnt FROM review_requests "
                "WHERE institution_id = %s AND status = 'pending_self' "
                "AND deadline IS NOT NULL AND deadline < CURDATE()",
                (iid,), one=True
            )
            if overdue and overdue['cnt']:
                actions.append({
                    'icon': '⏰',
                    'title': f"{overdue['cnt']} overdue self-assessments",
                    'desc': 'Past deadline - send reminders',
                    'url': '/reviews',
                    'priority': 'medium',
                })

    return actions


def get_quick_actions(role):
    """Returns role-specific quick action buttons."""
    if role == 'staff_member':
        return [
            {'icon': '📝', 'title': 'My Reviews', 'url': '/my-reviews', 'color': '#3b82f6'},
            {'icon': '👤', 'title': 'My Profile', 'url': '/profile', 'color': '#64748b'},
        ]
    elif role == 'hr_officer':
        return [
            {'icon': '🧠', 'title': 'New Prediction', 'url': '/predict', 'color': '#3b82f6'},
            {'icon': '🕐', 'title': 'View History', 'url': '/history', 'color': '#64748b'},
            {'icon': '👥', 'title': 'Browse Employees', 'url': '/employees', 'color': '#7c3aed'},
        ]
    elif role in ('hr_head', 'institution_manager'):
        return [
            {'icon': '🧠', 'title': 'New Prediction', 'url': '/predict', 'color': '#3b82f6'},
            {'icon': '📋', 'title': 'Create Review', 'url': '/reviews/new', 'color': '#ca8a04'},
            {'icon': '👥', 'title': 'Add Employee', 'url': '/employees/new', 'color': '#7c3aed'},
            {'icon': '📤', 'title': 'Bulk Upload', 'url': '/upload', 'color': '#16a34a'},
        ]
    elif role == 'super_admin':
        return [
            {'icon': '🧠', 'title': 'New Prediction', 'url': '/predict', 'color': '#3b82f6'},
            {'icon': '📋', 'title': 'Create Review', 'url': '/reviews/new', 'color': '#ca8a04'},
            {'icon': '🏛️', 'title': 'Manage Institutions', 'url': '/admin/institutions', 'color': '#7c3aed'},
            {'icon': '📋', 'title': 'View Audit Log', 'url': '/audit-log', 'color': '#64748b'},
        ]
    return []


def get_recent_activity(iid, role, limit=10):
    """Get recent activity for the institution."""
    if role == 'super_admin':
        scope = ""
        args = (limit,)
    else:
        scope = "WHERE p.institution_id = %s"
        args = (iid, limit)

    # Recent predictions
    predictions = query(
        "SELECT p.created_at, p.employee_name, p.risk_level, p.churn_result, "
        "       u.full_name AS by_name "
        "FROM predictions p "
        "LEFT JOIN users u ON u.id = p.created_by " + scope + " "
        "ORDER BY p.created_at DESC LIMIT %s",
        args
    ) or []

    activity = []
    for p in predictions:
        activity.append({
            'icon': '🧠',
            'when': p.get('created_at'),
            'text': f"{p.get('by_name', '?')} ran prediction for {p.get('employee_name', '?')}",
            'tag': p.get('risk_level', ''),
            'tag_class': (p.get('risk_level') or '').lower(),
        })

    return activity[:limit]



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
        ml_risk = linked_prediction.get('probability')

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



# ═══════════════════════════════════════════════════════════════
#  STAGE 5: Employee Health Score (Living Number)
# ═══════════════════════════════════════════════════════════════

def compute_employee_health(employee_profile_id):
    """Compute current Health Score (0-100, higher = better)."""
    emp = query("SELECT * FROM employee_profiles WHERE id=%s",
                (employee_profile_id,), one=True)
    if not emp:
        return None

    # ML component (40%)
    latest_pred = query(
        "SELECT probability, risk_level FROM predictions "
        "WHERE employee_profile_id=%s "
        "ORDER BY created_at DESC LIMIT 1",
        (employee_profile_id,), one=True
    )
    if latest_pred and latest_pred.get('probability') is not None:
        ml_score = 100 - float(latest_pred['probability'])
    else:
        ml_score = 60.0
    ml_component = ml_score * 0.40

    # Review component (30%)
    latest_rev = query(
        "SELECT final_composite FROM review_requests "
        "WHERE employee_profile_id=%s AND status='finalized' "
        "ORDER BY finalized_at DESC LIMIT 1",
        (employee_profile_id,), one=True
    )
    if latest_rev and latest_rev.get('final_composite'):
        review_score = float(latest_rev['final_composite'])
    else:
        review_score = 70.0
    review_component = review_score * 0.30

    # Activity (15%)
    activity = query(
        "SELECT COUNT(*) AS cnt FROM predictions "
        "WHERE employee_profile_id=%s AND created_at > DATE_SUB(NOW(), INTERVAL 6 MONTH)",
        (employee_profile_id,), one=True
    )
    activity_cnt = activity['cnt'] if activity else 0
    activity_score = min(100, 50 + (activity_cnt * 17))
    activity_component = activity_score * 0.15

    # Sentiment/trend (10%)
    older_pred = query(
        "SELECT probability FROM predictions "
        "WHERE employee_profile_id=%s "
        "AND created_at < DATE_SUB(NOW(), INTERVAL 3 MONTH) "
        "ORDER BY created_at DESC LIMIT 1",
        (employee_profile_id,), one=True
    )
    trend_direction = 'stable'
    if latest_pred and older_pred:
        diff = float(latest_pred['probability']) - float(older_pred['probability'])
        if diff < -5: trend_direction = 'up'
        elif diff > 5: trend_direction = 'down'
    sentiment_score = 80.0 if trend_direction == 'up' else (40.0 if trend_direction == 'down' else 60.0)
    sentiment_component = sentiment_score * 0.10

    # Tenure (5%)
    years = emp.get('years_at_company') or 0
    tenure_score = 90.0 if years >= 5 else (75.0 if years >= 2 else 60.0)
    tenure_component = tenure_score * 0.05

    total_score = round(ml_component + review_component +
                       activity_component + sentiment_component +
                       tenure_component)
    total_score = max(0, min(100, total_score))

    if total_score >= 75: zone = 'green'
    elif total_score >= 60: zone = 'yellow'
    elif total_score >= 40: zone = 'orange'
    else: zone = 'red'

    return {
        'score': total_score,
        'zone': zone,
        'trend': trend_direction,
        'ml_component': round(ml_component, 1),
        'review_component': round(review_component, 1),
        'activity_component': round(activity_component, 1),
        'sentiment_component': round(sentiment_component, 1),
        'tenure_component': round(tenure_component, 1),
    }


def save_health_score(employee_profile_id, computed_by='auto'):
    """Compute and save health score snapshot."""
    h = compute_employee_health(employee_profile_id)
    if not h:
        return None
    emp = query("SELECT institution_id FROM employee_profiles WHERE id=%s",
                (employee_profile_id,), one=True)
    if not emp:
        return None
    execute(
        "INSERT INTO employee_health_scores "
        "(institution_id, employee_profile_id, health_score, "
        " ml_component, review_component, activity_component, "
        " sentiment_component, tenure_component, zone, trend_direction, computed_by) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (emp['institution_id'], employee_profile_id, h['score'],
         h['ml_component'], h['review_component'], h['activity_component'],
         h['sentiment_component'], h['tenure_component'],
         h['zone'], h['trend'], computed_by)
    )
    return h


def get_latest_health_score(employee_profile_id):
    """Get most recent saved snapshot."""
    return query(
        "SELECT * FROM employee_health_scores "
        "WHERE employee_profile_id=%s "
        "ORDER BY computed_at DESC LIMIT 1",
        (employee_profile_id,), one=True
    )



# ═══════════════════════════════════════════════════════════════
#  STAGE 7: Action Recommendations Engine
# ═══════════════════════════════════════════════════════════════

def generate_action_recommendations(review_id):
    """
    Generate AI-suggested actions based on review + prediction + employee data.
    Returns list of action dicts with priority, title, rationale.
    """
    rr = query(
        "SELECT rr.*, ep.full_name, ep.department, ep.job_category, "
        "       ep.salary, ep.years_at_company, ep.age "
        "FROM review_requests rr "
        "LEFT JOIN employee_profiles ep ON ep.id = rr.employee_profile_id "
        "WHERE rr.id=%s",
        (review_id,), one=True
    )
    if not rr:
        return []

    # Fetch components
    self_r = query("SELECT * FROM performance_reviews WHERE review_request_id=%s AND rater_role='self' LIMIT 1",
                   (review_id,), one=True)
    sup_r = query("SELECT * FROM performance_reviews WHERE review_request_id=%s AND rater_role='supervisor' LIMIT 1",
                  (review_id,), one=True)
    ml_pred = None
    if rr.get('prediction_id'):
        ml_pred = query("SELECT * FROM predictions WHERE id=%s", (rr['prediction_id'],), one=True)

    actions = []

    # ───── Rule 1: No promotion + LOW review = promotion review ─────
    last_promo = ml_pred.get('last_promotion_years') if ml_pred else None
    if last_promo and last_promo >= 5 and (rr.get('final_composite') or 0) < 80:
        actions.append({
            'type': 'promotion',
            'priority': 'high',
            'title': 'Recommend Promotion Review',
            'description': f"{rr['full_name']} has not been promoted in {last_promo} years and shows declining engagement.",
            'rationale': 'Career stagnation is a top-3 cause of churn per ML model.',
            'cost': None,
        })

    # ───── Rule 2: Final < 70 (Need Improvement) ─────
    if (rr.get('final_composite') or 100) < 70:
        actions.append({
            'type': 'training',
            'priority': 'high',
            'title': 'Enroll in Performance Improvement Program',
            'description': 'Final composite is below 70%. Targeted training recommended.',
            'rationale': 'Reviews below 70 statistically correlate with departure within 12 months.',
            'cost': 500.00,
        })

    # ───── Rule 3: Discrepancy = 1-on-1 needed ─────
    if rr.get('has_discrepancy'):
        actions.append({
            'type': 'one_on_one',
            'priority': 'medium',
            'title': 'Schedule 1-on-1 Conversation',
            'description': 'Self and Supervisor ratings differ by 2+ stars on key items. Discussion needed.',
            'rationale': 'Significant rating gap indicates communication or expectation mismatch.',
            'cost': None,
        })

    # ───── Rule 4: ML HIGH/CRITICAL + low salary ─────
    if ml_pred and ml_pred.get('risk_level') in ('HIGH', 'CRITICAL'):
        # Compare against department avg
        dept_avg = query(
            "SELECT AVG(salary) AS avg_sal FROM employee_profiles "
            "WHERE institution_id=%s AND department=%s AND is_active=1",
            (rr['institution_id'], rr['department']), one=True
        )
        dept_avg_sal = float(dept_avg['avg_sal'] or 0)
        emp_sal = float(rr.get('salary') or 0)
        if dept_avg_sal > 0 and emp_sal < dept_avg_sal * 0.85:
            target = round(dept_avg_sal * 0.95, 2)
            actions.append({
                'type': 'salary_increase',
                'priority': 'urgent',
                'title': f'Salary Adjustment to ~OMR {target:.0f}',
                'description': f'Current OMR {emp_sal:.0f} is significantly below dept avg OMR {dept_avg_sal:.0f}.',
                'rationale': 'Salary gap >15% below dept average is a strong retention signal.',
                'cost': float(target - emp_sal) * 12,
            })

    # ───── Rule 5: Mentorship for new hires with low scores ─────
    years = rr.get('years_at_company') or 0
    if years < 3 and (rr.get('final_composite') or 100) < 75:
        actions.append({
            'type': 'mentorship',
            'priority': 'medium',
            'title': 'Assign Senior Mentor',
            'description': f'{rr["full_name"]} is in their early career (<3 years). Mentorship can accelerate growth.',
            'rationale': 'Early-career mentorship correlates with 40% better 5-year retention.',
            'cost': None,
        })

    # ───── Rule 6: Always — celebrate strengths ─────
    if (rr.get('final_composite') or 0) >= 80:
        actions.append({
            'type': 'one_on_one',
            'priority': 'low',
            'title': 'Recognition + Stretch Assignment',
            'description': 'Strong performance — discuss next-level growth opportunities.',
            'rationale': 'Recognizing high performers reinforces engagement.',
            'cost': None,
        })

    # ───── Save to database ─────
    saved_ids = []
    for a in actions:
        new_id = execute(
            "INSERT INTO action_recommendations "
            "(institution_id, employee_profile_id, review_request_id, prediction_id, "
            " action_type, priority, title, description, rationale, estimated_cost) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (rr['institution_id'], rr['employee_profile_id'], review_id,
             rr.get('prediction_id'),
             a['type'], a['priority'], a['title'],
             a['description'], a['rationale'], a.get('cost'))
        )
        a['id'] = new_id
        saved_ids.append(new_id)

    return actions


def get_action_recommendations(review_request_id=None, employee_profile_id=None):
    """Fetch saved recommendations for a review or employee."""
    if review_request_id:
        return query(
            "SELECT * FROM action_recommendations "
            "WHERE review_request_id=%s "
            "ORDER BY FIELD(priority,'urgent','high','medium','low'), generated_at DESC",
            (review_request_id,)
        ) or []
    elif employee_profile_id:
        return query(
            "SELECT * FROM action_recommendations "
            "WHERE employee_profile_id=%s "
            "ORDER BY FIELD(priority,'urgent','high','medium','low'), generated_at DESC LIMIT 10",
            (employee_profile_id,)
        ) or []
    return []



# ═══════════════════════════════════════════════════════════════
#  DEPARTMENTS: Helper functions
# ═══════════════════════════════════════════════════════════════

def get_departments_for_institution(institution_id):
    """Returns active departments for an institution."""
    if not institution_id:
        return []
    return query(
        "SELECT id, name, code, category FROM departments "
        "WHERE institution_id=%s AND is_active=1 "
        "ORDER BY FIELD(category, 'academic','administrative','support','medical','other'), name",
        (institution_id,)
    ) or []


def get_department_by_id(dept_id):
    """Fetch a single department by id."""
    if not dept_id:
        return None
    return query(
        "SELECT * FROM departments WHERE id=%s",
        (dept_id,), one=True
    )


def get_department_id_by_name(institution_id, name):
    """Lookup department_id from name (for CSV uploads)."""
    if not institution_id or not name:
        return None
    row = query(
        "SELECT id FROM departments WHERE institution_id=%s AND name=%s",
        (institution_id, name.strip()), one=True
    )
    return row['id'] if row else None



# ═══════════════════════════════════════════════════════════════
#  PHASE 2: Role-Based Permission Helpers
# ═══════════════════════════════════════════════════════════════

def is_super_admin(role=None):
    """Check if role is super_admin."""
    if role is None:
        role = session.get('role', '')
    return role == 'super_admin'


def is_institution_manager(role=None):
    """Check if role is institution_manager."""
    if role is None:
        role = session.get('role', '')
    return role == 'institution_manager'


def is_hr_staff(role=None):
    """Check if role is HR (head or employee)."""
    if role is None:
        role = session.get('role', '')
    return role in ('hr_head', 'hr_officer')


def is_dept_head(role=None):
    """Check if role is dept_head."""
    if role is None:
        role = session.get('role', '')
    return role == 'dept_head'


def is_admin_level(role=None):
    """Check if role has admin-level access (Mgr/HR Head/Super Admin)."""
    if role is None:
        role = session.get('role', '')
    return role in ('super_admin', 'institution_manager', 'hr_head')


def can_see_all_departments(role=None):
    """HR/Manager/SA can see all departments."""
    if role is None:
        role = session.get('role', '')
    return role in ('super_admin', 'institution_manager', 'hr_head', 'hr_officer')


def get_user_department_id():
    """Get current user's department_id (for dept_head filtering)."""
    uid = session.get('user_id')
    if not uid:
        return None
    user = query("SELECT department_id FROM users WHERE id=%s", (uid,), one=True)
    return user.get('department_id') if user else None


def get_user_scope():
    """
    Returns a scope dict describing what the user can access:
      {
        'all_institutions': bool,    # super admin
        'institution_id': int,       # their institution
        'all_departments': bool,     # mgr/hr can see all
        'department_id': int|None,   # dept head's dept
        'role': str,
        'uid': int,
      }
    """
    role = session.get('role', '')
    uid = session.get('user_id')
    iid = session.get('institution_id')

    return {
        'all_institutions': is_super_admin(role),
        'institution_id': iid,
        'all_departments': can_see_all_departments(role),
        'department_id': get_user_department_id() if is_dept_head(role) else None,
        'role': role,
        'uid': uid,
    }


def employee_in_user_scope(employee_id):
    """
    Returns True if current user can VIEW this employee profile.
      - Super Admin: yes (all)
      - Manager / HR: yes (within institution)
      - Dept Head: yes only if employee in same dept
      - Employee: yes only if it's their own profile
    """
    role = session.get('role', '')
    uid = session.get('user_id')
    iid = session.get('institution_id')

    if is_super_admin(role):
        return True

    emp = query(
        "SELECT institution_id, department_id, linked_user_id "
        "FROM employee_profiles WHERE id=%s",
        (employee_id,), one=True
    )
    if not emp:
        return False

    # Must be same institution (except SA)
    if emp.get('institution_id') != iid:
        return False

    if can_see_all_departments(role):
        return True

    if is_dept_head(role):
        user_dept = get_user_department_id()
        return emp.get('department_id') == user_dept

    if role == 'staff_member':
        # Employee can only see own profile
        return emp.get('linked_user_id') == uid

    return False


def employees_filter_clause():
    """
    Returns (sql_clause, args) to filter employees by current user's scope.
    Use in: WHERE ... AND <clause>
    """
    role = session.get('role', '')
    uid = session.get('user_id')
    iid = session.get('institution_id')

    if is_super_admin(role):
        return "1=1", ()

    if can_see_all_departments(role):
        return "institution_id=%s", (iid,)

    if is_dept_head(role):
        user_dept = get_user_department_id()
        if user_dept:
            return "institution_id=%s AND department_id=%s", (iid, user_dept)
        else:
            # Dept head not linked to a dept yet → see nothing
            return "1=0", ()

    if role == 'staff_member':
        # Only own profile
        return "institution_id=%s AND linked_user_id=%s", (iid, uid)

    return "1=0", ()



# ════════════════════════════════════════════════════════════════════
#  V3: Employee Code + Generation Code Helpers
# ════════════════════════════════════════════════════════════════════

def generate_employee_code(role, institution_id, department_id=None):
    """
    Generate simple Employee ID: <PREFIX>-<SEQ:03d>
    Examples: HRO-001, EMP-042, HOD-003, HRH-001, MGR-001
    Sequence is per-role + per-institution.
    """
    role_prefix = {
        'super_admin':          'SA',
        'institution_manager':  'MGR',
        'hr_head':              'HRH',
        'hr_officer':           'HRO',
        'dept_head':            'HOD',
        'staff_member':         'EMP',
    }.get(role, 'USR')
    
    # Find max sequence for this role+institution
    last = query(
        """SELECT employee_code FROM users 
           WHERE institution_id=%s AND role=%s 
           AND employee_code LIKE %s
           ORDER BY id DESC LIMIT 1""",
        (institution_id, role, f"{role_prefix}-%"), one=True
    )
    
    next_seq = 1
    if last and last.get('employee_code'):
        try:
            last_seq = int(last['employee_code'].split('-')[-1])
            next_seq = last_seq + 1
        except (ValueError, IndexError):
            next_seq = 1
    
    return f"{role_prefix}-{next_seq:03d}"


def generate_invitation_code():
    """
    Generates a memorable invitation code:
    Format: XXX-CHURN-YYYY (e.g. K7P-CHURN-9X2A)
    """
    import secrets
    import string
    chars = string.ascii_uppercase + string.digits
    part1 = ''.join(secrets.choice(chars) for _ in range(3))
    part2 = ''.join(secrets.choice(chars) for _ in range(4))
    return f"{part1}-CHURN-{part2}"


def get_approver_role_for(role):
    """
    Returns which role should approve this new user:
      super_admin       → NO ONE (system created)
      institution_manager → super_admin
      hr_head            → institution_manager
      hr_officer         → hr_head
      dept_head          → institution_manager
      staff_member       → hr_head OR dept_head
    """
    # ════════════════════════════════════════════════════════════
    # APPROVAL MATRIX — Only workers need approval
    # ════════════════════════════════════════════════════════════
    # Top management (manager, hr_head, dept_head) → no approval
    #   (their invitation by higher authority IS the approval)
    # Workers (hr_officer, staff) → need approval from their lead
    # ════════════════════════════════════════════════════════════
    approver_map = {
        # Top management — invitation = approval (no separate approval)
        'institution_manager': None,
        'hr_head':             None,
        'dept_head':           None,
        # Workers — need approval from their lead
        'hr_officer':          'hr_head',
        'staff_member':        'dept_head',
    }
    return approver_map.get(role)


def get_pending_approvals_count():
    """Count users pending approval that current user can approve.
    
    Approval Matrix:
      - HR Head approves: HR Officers (in their institution)
      - Dept Head approves: Staff Members (in their department)
    """
    role = session.get('role', '')
    iid = session.get('institution_id')

    if role == 'hr_head':
        # HR Head approves HR Officers
        result = query(
            "SELECT COUNT(*) AS c FROM users "
            "WHERE status='pending' AND institution_id=%s "
            "AND approver_role='hr_head'",
            (iid,), one=True
        )
    elif role == 'dept_head':
        # Dept Head approves Staff in their department
        user_dept = get_user_department_id()
        if not user_dept:
            return 0
        result = query(
            "SELECT COUNT(*) AS c FROM users "
            "WHERE status='pending' AND institution_id=%s "
            "AND department_id=%s "
            "AND approver_role='dept_head'",
            (iid, user_dept), one=True
        )
    else:
        # Manager, Super Admin, HR Officer, Staff → 0
        return 0

    return result['c'] if result else 0


def can_approve_user(approver_id, approver_role, target_user):
    """
    Determines if approver can approve this target user.
    Hierarchical permission check.
    """
    if not target_user or target_user.get('status') != 'pending':
        return False

    target_role = target_user.get('role')

    # Super Admin approves Managers
    if approver_role == 'super_admin' and target_role == 'institution_manager':
        return True

    # Manager approves HR Head + Dept Head in same institution
    approver = query("SELECT institution_id FROM users WHERE id=%s",
                     (approver_id,), one=True)
    if not approver:
        return False
    same_inst = approver['institution_id'] == target_user.get('institution_id')

    if approver_role == 'institution_manager' and target_role in ('hr_head', 'dept_head'):
        return same_inst

    # HR Head approves HR Officer + Staff in same institution
    if approver_role == 'hr_head' and target_role in ('hr_officer', 'staff_member'):
        return same_inst

    # Dept Head approves Staff in their department
    if approver_role == 'dept_head' and target_role == 'staff_member':
        if not same_inst:
            return False
        approver_full = query("SELECT department_id FROM users WHERE id=%s",
                              (approver_id,), one=True)
        return (approver_full
                and approver_full.get('department_id') == target_user.get('department_id'))

    return False



# ═══════════════════════════════════════════════════════════════════
# 🛡️ ULTRA STRICT WORKFLOW - Cheat Detection Engine (Phase 2)
# ═══════════════════════════════════════════════════════════════════

import hashlib as _hashlib
import json as _json_str
from datetime import datetime as _dt, timedelta as _td
from functools import wraps as _wraps


def compute_content_hash(data):
    """Compute SHA256 hash of submission data for integrity check."""
    try:
        if isinstance(data, dict):
            normalized = _json_str.dumps(data, sort_keys=True, default=str)
        elif isinstance(data, str):
            normalized = data
        else:
            normalized = str(data)
        return _hashlib.sha256(normalized.encode('utf-8')).hexdigest()
    except Exception:
        return None


def audit_action(action_type, target_employee_id=None, target_resource=None, 
                 metadata=None, risk_level='info'):
    """Log a sensitive action to audit_log table."""
    try:
        from flask import session, request
        actor_id = session.get('user_id')
        if not actor_id:
            return
        actor_role = session.get('role')
        institution_id = session.get('institution_id')
        ip = request.remote_addr if request else None
        ua = request.headers.get('User-Agent', '')[:255] if request else None
        url = request.url[:500] if request else None
        
        meta_json = _json_str.dumps(metadata) if metadata else None
        
        execute("""
            INSERT INTO audit_log
            (institution_id, actor_user_id, actor_role, action_type,
             target_employee_id, target_resource, ip_address, user_agent,
             request_url, metadata, risk_level)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (institution_id, actor_id, actor_role, action_type,
              target_employee_id, target_resource, ip, ua, url, meta_json, risk_level))
    except Exception as e:
        print(f"audit_action warning (non-fatal): {e}")


def log_security_incident(incident_type, severity='medium', description='',
                          target_resource=None, metadata=None):
    """Log a security incident for HR/admin review."""
    try:
        from flask import session, request
        actor_id = session.get('user_id')
        institution_id = session.get('institution_id')
        ip = request.remote_addr if request else None
        meta_json = _json_str.dumps(metadata) if metadata else None
        
        execute("""
            INSERT INTO security_incidents
            (institution_id, actor_user_id, incident_type, severity, 
             description, target_resource, ip_address, metadata)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (institution_id, actor_id, incident_type, severity,
              description, target_resource, ip, meta_json))
    except Exception as e:
        print(f"log_security_incident warning: {e}")


def check_rate_limit(user_id, action_type, min_seconds_between=60, max_per_24h=10):
    """
    Check if user can perform this action. Returns (allowed, reason).
    """
    try:
        recent = safe_query("""
            SELECT last_submission_at, submission_count_24h 
            FROM submission_throttle
            WHERE user_id=%s AND action_type=%s
        """, (user_id, action_type), one=True, default=None)
        
        if recent:
            last_time = recent.get('last_submission_at')
            count_24h = recent.get('submission_count_24h', 0)
            
            if last_time:
                now = _dt.now()
                elapsed = (now - last_time).total_seconds()
                
                # Reset 24h counter if > 24h passed
                if elapsed > 86400:
                    count_24h = 0
                
                if elapsed < min_seconds_between:
                    return False, f"Too rapid. Wait {int(min_seconds_between - elapsed)}s"
                
                if count_24h >= max_per_24h:
                    return False, f"Daily limit ({max_per_24h}) reached for {action_type}"
        
        # Update throttle
        execute("""
            INSERT INTO submission_throttle (user_id, action_type, last_submission_at, submission_count_24h)
            VALUES (%s, %s, NOW(), 1)
            ON DUPLICATE KEY UPDATE
                last_submission_at = NOW(),
                submission_count_24h = IF(TIMESTAMPDIFF(SECOND, last_submission_at, NOW()) > 86400, 1, submission_count_24h + 1)
        """, (user_id, action_type))
        
        return True, None
    except Exception as e:
        print(f"check_rate_limit warning: {e}")
        return True, None  # Fail-open to avoid blocking legit users


def detect_self_assessment_anomalies(answers, duration_seconds=None):
    """
    Detect cheating patterns in self-assessment.
    Returns (anomaly_score 0-1, list of flags).
    """
    score = 0.0
    flags = []
    
    try:
        if not answers or not isinstance(answers, dict):
            return 0.0, []
        
        values = [v for v in answers.values() if v is not None and isinstance(v, (int, float))]
        if len(values) < 5:
            return 0.0, []
        
        # Flag 1: All same value (e.g., all 5/5 or all 3/3)
        unique_vals = set(values)
        if len(unique_vals) == 1:
            score += 0.5
            flags.append({
                'type': 'identical_responses',
                'severity': 'high',
                'detail': f'All {len(values)} answers are the same value: {values[0]}'
            })
        elif len(unique_vals) == 2:
            score += 0.2
            flags.append({
                'type': 'low_variance',
                'severity': 'medium',
                'detail': 'Only 2 distinct values used across all questions'
            })
        
        # Flag 2: Too fast (< 30 seconds for 20 questions = < 1.5s per question)
        if duration_seconds is not None:
            if duration_seconds < 30:
                score += 0.4
                flags.append({
                    'type': 'rapid_submission',
                    'severity': 'high',
                    'detail': f'Completed in {duration_seconds}s (avg < 1.5s/Q)'
                })
            elif duration_seconds < 60:
                score += 0.2
                flags.append({
                    'type': 'fast_submission',
                    'severity': 'medium',
                    'detail': f'Completed in {duration_seconds}s'
                })
        
        # Flag 3: All extreme values (only 1s and 5s, no middle)
        extremes = sum(1 for v in values if v in (1, 5))
        if len(values) > 0 and extremes / len(values) >= 0.9:
            score += 0.2
            flags.append({
                'type': 'all_extremes',
                'severity': 'medium',
                'detail': f'{extremes}/{len(values)} answers are extreme (1 or 5)'
            })
        
        # Flag 4: Pattern detection (alternating like 1,2,1,2 or 5,4,5,4)
        if len(values) >= 6:
            pattern_alternating = all(
                values[i] == values[i-2] for i in range(2, min(10, len(values)))
            )
            if pattern_alternating and len(unique_vals) <= 3:
                score += 0.25
                flags.append({
                    'type': 'mechanical_pattern',
                    'severity': 'medium',
                    'detail': 'Alternating answer pattern detected'
                })
        
        score = min(1.0, score)
    except Exception as e:
        print(f"anomaly detection warning: {e}")
    
    return round(score, 2), flags


def detect_mgr360_anomalies(values, manager_id, institution_id):
    """
    Detect bias/anomaly in Manager 360 submission.
    Returns (anomaly_score 0-1, list of flags).
    """
    score = 0.0
    flags = []
    
    try:
        if not values or not isinstance(values, dict):
            return 0.0, []
        
        # Flag 1: Internal logical contradictions
        quality = values.get('quality_of_work', 3)
        reliability = values.get('reliability_score', 3)
        recommendation = values.get('manager_recommendation', '')
        visible_diseng = values.get('visible_disengagement', False)
        
        # High quality + low reliability is suspicious
        if quality >= 4 and reliability <= 2:
            score += 0.3
            flags.append({
                'type': 'logical_contradiction',
                'severity': 'medium',
                'detail': f'Quality {quality}/5 but Reliability {reliability}/5'
            })
        
        # retain_priority with disengagement signs
        if recommendation == 'retain_priority' and visible_diseng:
            score += 0.4
            flags.append({
                'type': 'logical_contradiction',
                'severity': 'high',
                'detail': 'Retain-Priority recommendation with visible disengagement'
            })
        
        # let_go with high quality scores
        if recommendation == 'let_go' and quality >= 4 and reliability >= 4:
            score += 0.5
            flags.append({
                'type': 'severe_contradiction',
                'severity': 'critical',
                'detail': f'Let-go recommendation but Quality {quality} + Reliability {reliability}'
            })
        
        # Flag 2: Manager's recent rating pattern
        if manager_id and institution_id:
            recent_avg = safe_query("""
                SELECT AVG((quality_of_work + skills_proficiency + initiative_shown + reliability_score) / 4.0) AS avg_rating,
                       COUNT(*) AS cnt
                FROM manager_360_inputs
                WHERE manager_id=%s AND institution_id=%s
                  AND created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
            """, (manager_id, institution_id), one=True, default={})
            
            recent_let_go = safe_query("""
                SELECT COUNT(*) AS cnt
                FROM manager_360_inputs
                WHERE manager_id=%s AND institution_id=%s
                  AND manager_recommendation='let_go'
                  AND created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
            """, (manager_id, institution_id), one=True, default={})
            
            if recent_let_go and (recent_let_go.get('cnt') or 0) >= 3:
                score += 0.3
                flags.append({
                    'type': 'high_let_go_rate',
                    'severity': 'high',
                    'detail': f'Manager issued {recent_let_go.get("cnt")} let-go recommendations in 30 days'
                })
        
        score = min(1.0, score)
    except Exception as e:
        print(f"mgr360 anomaly detection warning: {e}")
    
    return round(score, 2), flags


def is_record_frozen(table, record_id):
    """Check if a record is frozen (read-only)."""
    try:
        if table == 'self_assessment':
            r = safe_query("SELECT is_frozen, workflow_status FROM employee_self_assessments WHERE id=%s",
                          (record_id,), one=True, default={})
        elif table == 'manager_360':
            r = safe_query("SELECT is_frozen FROM manager_360_inputs WHERE id=%s",
                          (record_id,), one=True, default={})
        else:
            return False
        return bool(r.get('is_frozen'))
    except Exception:
        return False


def require_role_strict(allowed_roles):
    """
    Decorator: enforce role with audit + security incident logging on denial.
    Stricter than @login_required + manual check — also catches and logs.
    """
    def decorator(f):
        @_wraps(f)
        def wrapper(*args, **kwargs):
            from flask import session, redirect, url_for, flash, request
            user_role = session.get('role')
            if user_role not in allowed_roles:
                # Log the attempt
                try:
                    log_security_incident(
                        incident_type='privilege_escalation_attempt',
                        severity='high',
                        description=f"User with role '{user_role}' tried to access {request.endpoint}, "
                                    f"required: {allowed_roles}",
                        target_resource=request.url
                    )
                except Exception:
                    pass
                flash('⛔ You do not have permission for this action', 'error')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return wrapper
    return decorator


def require_same_institution(employee_id_param='employee_id'):
    """
    Decorator: ensure target employee is in same institution as actor.
    Prevents cross-institution data access.
    """
    def decorator(f):
        @_wraps(f)
        def wrapper(*args, **kwargs):
            from flask import session, redirect, url_for, flash, request
            actor_inst = session.get('institution_id')
            target_id = kwargs.get(employee_id_param)
            if target_id is None:
                target_id = request.values.get(employee_id_param)
            
            if target_id and actor_inst:
                try:
                    target_inst = safe_query(
                        "SELECT institution_id FROM users WHERE id=%s",
                        (target_id,), one=True, default={}
                    ).get('institution_id')
                    
                    if target_inst and target_inst != actor_inst:
                        # Cross-institution attempt — log it
                        log_security_incident(
                            incident_type='cross_dept_access_attempt',
                            severity='critical',
                            description=f"Cross-institution access: actor inst {actor_inst} tried to access employee in inst {target_inst}",
                            target_resource=f"employee:{target_id}"
                        )
                        flash('⛔ Cross-institution access denied', 'error')
                        return redirect(url_for('dashboard'))
                except Exception as e:
                    print(f"same_institution check warning: {e}")
            return f(*args, **kwargs)
        return wrapper
    return decorator

# ═══════════════════════════════════════════════════════════════════
# END Cheat Detection Engine
# ═══════════════════════════════════════════════════════════════════



# ═══════════════════════════════════════════════════════════════════
# 🔓 2FA DISABLED FOR TESTING — Remove this block to re-enable
# ═══════════════════════════════════════════════════════════════════
TWO_FACTOR_DISABLED_FOR_TESTING = True

def is_2fa_required(user=None):
    """Override: always returns False during testing."""
    return False

def needs_otp_verification(user=None):
    """Override: always returns False during testing."""
    return False
# ═══════════════════════════════════════════════════════════════════


# V40 Auto-Fill & Triangulation Engine
from smart_skills import compute_skills_from_evidence
from doc_intelligence import analyze_document as _ai_analyze_doc
from v40_autofill import get_db_autofill, triangulate_features



# ═══════════════════════════════════════════════════════════════════════════
# ████████████████  WORLD-CLASS WORKFLOW ENGINE  ████████████████
# Smart routing, SLA tracking, audit logging
# ═══════════════════════════════════════════════════════════════════════════

# ---------- SLA MATRIX (hours) ----------
SLA_MATRIX = {
    'CRITICAL': {'mandatory': 8,  'conditional': 12},
    'HIGH':     {'mandatory': 24, 'conditional': 36},
    'MEDIUM':   {'mandatory': 48, 'conditional': 72},
    'LOW':      {'mandatory': 96, 'conditional': 120},
}

# ---------- OFFICER TYPE PRIORITIES (1=highest) ----------
OFFICER_PRIORITY = {
    'employee_relations':   1,  # Always involved (relationship)
    'business_partner':     2,  # Always involved (strategy)
    'compensation_benefits': 3,
    'talent_management':    3,
    'learning_development': 4,
    'analyst':              5,
    'operations':           6,
    'recruiter':            7,
    'generalist':           8,
}


def workflow_log(assessment_id, actor_id, actor_role, action,
                 from_status=None, to_status=None, notes=None, metadata=None):
    """Audit log entry."""
    try:
        execute("""
            INSERT INTO workflow_audit_log
            (assessment_id, actor_id, actor_role, action,
             from_status, to_status, notes, metadata, ip_address)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (assessment_id, actor_id, actor_role, action,
              from_status, to_status, notes,
              json.dumps(metadata) if metadata else None,
              request.remote_addr if request else None))
    except Exception as e:
        log.error(f"workflow_log error: {e}")


def triage_assessment(assessment_id):
    """
    Smart AI-powered routing engine.
    Analyzes ML prediction + HoD assessment + performance to determine
    which HR officer types should review this case.
    
    Returns: dict with 'mandatory', 'conditional', 'observers' officer types
    """
    routing = {
        'mandatory': [],
        'conditional': [],
        'observers': [],
        'reasoning': []
    }
    
    # Load assessment with prediction
    assess = query("""
        SELECT esa.*, u.full_name as staff_name, u.department, u.institution_id,
               ep.salary, ep.age, ep.years_at_company, ep.job_category
        FROM employee_self_assessments esa
        JOIN users u ON u.id = esa.user_id
        LEFT JOIN employee_profiles ep ON ep.full_name = u.full_name 
                                       AND ep.institution_id = u.institution_id
        WHERE esa.id = %s
    """, (assessment_id,), one=True)
    
    if not assess:
        return routing
    
    # Load latest prediction
    # FIX: predictions has no assessment_id column. Use the assessment's
    # linked prediction (esa.prediction_id), falling back to esa.risk_level.
    pred = query("""
        SELECT p.* FROM predictions p
        JOIN employee_self_assessments esa ON esa.prediction_id = p.id
        WHERE esa.id = %s LIMIT 1
    """, (assessment_id,), one=True)
    if not pred:
        # fallback: synthesize risk from the assessment itself
        _esa = query("SELECT risk_level, overall_score FROM employee_self_assessments WHERE id=%s", (assessment_id,), one=True) or {}
        pred = {'risk_level': (_esa.get('risk_level') or 'low'),
                'probability': float(_esa.get('overall_score') or 0) / 5.0}
    
    # ---------- MANDATORY (always involved) ----------
    routing['mandatory'].append('employee_relations')
    routing['reasoning'].append("ER: mandatory for all retention cases")
    routing['mandatory'].append('business_partner')
    routing['reasoning'].append("BP: mandatory for strategic oversight")
    
    # ---------- CONDITIONAL (rule-based) ----------
    
    # Rule 1: Compensation issues
    salary = float(assess.get('salary') or 0)
    hod_notes = (assess.get('hod_narrative') or '').lower()
    if salary > 0:
        # Get dept average for comparison
        dept_avg = query("""
            SELECT AVG(salary) as avg_sal FROM employee_profiles
            WHERE institution_id=%s AND department=%s AND salary > 0
        """, (assess.get('institution_id'), assess.get('department')), one=True)
        avg = float((dept_avg or {}).get('avg_sal') or 0)
        if avg > 0 and salary < (avg * 0.85):
            routing['conditional'].append('compensation_benefits')
            routing['reasoning'].append(f"COMP: salary {salary:.0f} is below dept avg ({avg:.0f})")
    
    if any(kw in hod_notes for kw in ['salary', 'pay', 'compensation', 'raise', 'underpaid']):
        if 'compensation_benefits' not in routing['conditional']:
            routing['conditional'].append('compensation_benefits')
            routing['reasoning'].append("COMP: HoD notes mention compensation issues")
    
    # Rule 2: Skills / Learning
    if any(kw in hod_notes for kw in ['skill', 'training', 'learn', 'develop', 'growth', 'career']):
        routing['conditional'].append('learning_development')
        routing['reasoning'].append("L&D: HoD notes mention skill/career gaps")
    
    skills_score = float(assess.get('skills_score') or 100)
    if skills_score < 60:
        if 'learning_development' not in routing['conditional']:
            routing['conditional'].append('learning_development')
            routing['reasoning'].append(f"L&D: skills score {skills_score:.0f} below threshold")
    
    # Rule 3: Talent Management (high-risk + high-value)
    risk = (pred or {}).get('risk_level', 'LOW')
    perf_rating = float(assess.get('hod_perf_rating_observed') or 3)
    if risk in ('HIGH', 'CRITICAL') and perf_rating >= 4:
        routing['conditional'].append('talent_management')
        routing['reasoning'].append(f"TALENT: high-risk + high-performer (rating {perf_rating})")
    
    years = int(assess.get('years_at_company') or 0)
    if years >= 5 and risk in ('HIGH', 'CRITICAL'):
        if 'talent_management' not in routing['conditional']:
            routing['conditional'].append('talent_management')
            routing['reasoning'].append(f"TALENT: senior staff ({years}y) at risk")
    
    # Rule 4: Analyst validation (low ML confidence)
    confidence = float((pred or {}).get('probability') or 0)
    # probability close to 0.5 = low confidence
    distance_from_certainty = abs(confidence - 0.5)
    if distance_from_certainty < 0.15:  # within 35-65%
        routing['conditional'].append('analyst')
        routing['reasoning'].append(f"ANALYST: ML uncertain ({confidence*100:.0f}% prob)")
    
    # Rule 5: Operations (always for critical)
    if risk == 'CRITICAL':
        routing['conditional'].append('operations')
        routing['reasoning'].append("OPS: critical risk requires ops involvement")
    
    # ---------- OBSERVERS (read-only access) ----------
    # Institution manager always observes
    routing['observers'].append('institution_manager')
    routing['reasoning'].append("OBSERVER: institution_manager")
    
    return routing


def create_workflow_assignments(assessment_id, prediction_id):
    """
    Called after HoD completes prediction.
    Creates workflow_assignments for routed officers and notifies them.
    """
    from datetime import datetime, timedelta
    
    # Get triage result
    routing = triage_assessment(assessment_id)
    
    # Get assessment details
    assess = query("""
        SELECT esa.*, u.institution_id
        FROM employee_self_assessments esa
        JOIN users u ON u.id = esa.user_id
        WHERE esa.id = %s
    """, (assessment_id,), one=True)
    
    if not assess:
        return 0
    
    iid = assess.get('institution_id')
    pred = query("SELECT risk_level FROM predictions WHERE id=%s", (prediction_id,), one=True) if prediction_id else None
    risk = (pred or {}).get('risk_level', 'MEDIUM')
    
    created_count = 0
    
    # Create mandatory assignments
    for officer_type in routing['mandatory']:
        sla = SLA_MATRIX.get(risk, SLA_MATRIX['MEDIUM'])['mandatory']
        due = datetime.now() + timedelta(hours=sla)
        
        # Find an officer of this type in the institution
        officer = query("""
            SELECT id FROM users
            WHERE institution_id=%s AND role='hr_officer' AND hr_officer_type=%s
                  AND is_active=1 AND status='active'
            ORDER BY id LIMIT 1
        """, (iid, officer_type), one=True)
        
        execute("""
            INSERT INTO workflow_assignments
            (assessment_id, prediction_id, institution_id, officer_type,
             assigned_officer_id, assignment_reason, priority,
             is_mandatory, sla_hours, due_at, status)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'pending')
        """, (assessment_id, prediction_id, iid, officer_type,
              (officer or {}).get('id'),
              'mandatory',
              OFFICER_PRIORITY.get(officer_type, 5),
              1, sla, due))
        created_count += 1
        # Notify the assigned officer (mandatory)
        if officer and officer.get('id'):
            try:
                notify(recipient_id=officer['id'], notif_type='review_assigned',
                       title='New case assigned for review',
                       message=f'A retention case needs your {officer_type.replace("_"," ")} review (mandatory).',
                       related_url=url_for('hr_officer_dashboard'), priority='high')
            except Exception as _e:
                print(f'[triage notify warn] {_e}')
    
    # Create conditional assignments
    for officer_type in routing['conditional']:
        sla = SLA_MATRIX.get(risk, SLA_MATRIX['MEDIUM'])['conditional']
        due = datetime.now() + timedelta(hours=sla)
        
        officer = query("""
            SELECT id FROM users
            WHERE institution_id=%s AND role='hr_officer' AND hr_officer_type=%s
                  AND is_active=1 AND status='active'
            ORDER BY id LIMIT 1
        """, (iid, officer_type), one=True)
        
        # Reason from routing
        reason = next((r for r in routing['reasoning'] if r.startswith(officer_type[:4].upper())),
                      f"conditional: {officer_type}")
        
        execute("""
            INSERT INTO workflow_assignments
            (assessment_id, prediction_id, institution_id, officer_type,
             assigned_officer_id, assignment_reason, priority,
             is_mandatory, sla_hours, due_at, status)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'pending')
        """, (assessment_id, prediction_id, iid, officer_type,
              (officer or {}).get('id'),
              reason[:120],
              OFFICER_PRIORITY.get(officer_type, 5),
              0, sla, due))
        created_count += 1
        # Notify the assigned officer (conditional)
        if officer and officer.get('id'):
            try:
                notify(recipient_id=officer['id'], notif_type='review_assigned',
                       title='New case assigned for review',
                       message=f'A retention case may need your {officer_type.replace("_"," ")} input.',
                       related_url=url_for('hr_officer_dashboard'), priority='medium')
            except Exception as _e:
                print(f'[triage notify warn] {_e}')
    
    # Update assessment status
    execute("""
        UPDATE employee_self_assessments
        SET workflow_status='officer_review_pending'
        WHERE id=%s
    """, (assessment_id,))
    
    # Log
    workflow_log(assessment_id, session.get('user_id') if session else None,
                 session.get('role') if session else 'system',
                 'workflow_triggered',
                 from_status='hod_prediction_complete',
                 to_status='officer_review_pending',
                 notes=f"Routed to {created_count} officers",
                 metadata={'routing': routing})
    
    # Notify HR Head(s) with WHO will review — oversight from the start
    try:
        _all_types = list(routing.get('mandatory', [])) + list(routing.get('conditional', []))
        _types_label = ', '.join(t.replace('_',' ').title() for t in _all_types) or 'HR officers'
        _emp = query("""SELECT u.full_name FROM employee_self_assessments esa
                        JOIN users u ON u.id=esa.user_id WHERE esa.id=%s""",
                     (assessment_id,), one=True)
        _name = (_emp or {}).get('full_name', 'an employee')
        _iid = session.get('institution_id') if session else None
        if _iid:
            _heads = query("""SELECT id FROM users WHERE institution_id=%s
                              AND role='hr_head' AND is_active=1""", (_iid,)) or []
            for _h in _heads:
                notify(recipient_id=_h['id'], notif_type='workflow_routed',
                       title=f'New case routed: {_name}',
                       message=f'Will be reviewed by: {_types_label}. Track progress in Workflow Overview.',
                       related_url=url_for('hr_head_overview'), priority='medium')
    except Exception as _e:
        print(f'[hr_head routing notify warn] {_e}')
    
    # Return routing so caller (HoD predict) can show a transparency popup
    return {'count': created_count,
            'mandatory': list(routing.get('mandatory', [])),
            'conditional': list(routing.get('conditional', []))}


def get_officer_assignments(officer_id, status_filter=None):
    """Get all assignments for an officer with full context."""
    base_query = """
        SELECT wa.*, 
               esa.user_id as staff_user_id,
               u.full_name as staff_name, u.email as staff_email,
               u.employee_code as staff_code, u.department as staff_dept,
               p.churn_result, p.probability, p.risk_level,
               TIMESTAMPDIFF(HOUR, NOW(), wa.due_at) as hours_to_due,
               CASE 
                 WHEN wa.due_at < NOW() AND wa.status='pending' THEN 1 
                 ELSE 0 
               END as is_overdue
        FROM workflow_assignments wa
        JOIN employee_self_assessments esa ON esa.id = wa.assessment_id
        JOIN users u ON u.id = esa.user_id
        LEFT JOIN predictions p ON p.id = wa.prediction_id
        WHERE wa.assigned_officer_id = %s
    """
    params = [officer_id]
    if status_filter:
        if isinstance(status_filter, list):
            placeholders = ','.join(['%s'] * len(status_filter))
            base_query += f" AND wa.status IN ({placeholders})"
            params.extend(status_filter)
        else:
            base_query += " AND wa.status = %s"
            params.append(status_filter)
    
    base_query += " ORDER BY wa.priority ASC, wa.due_at ASC"
    
    return query(base_query, tuple(params)) or []


def get_assessment_full_context(assessment_id):
    """Get everything about an assessment for officer review."""
    assess = query("""
        SELECT esa.*, 
               u.full_name as staff_name, u.email as staff_email,
               u.employee_code as staff_code, u.department as staff_dept,
               u.role as staff_role,
               hod.full_name as hod_name
        FROM employee_self_assessments esa
        JOIN users u ON u.id = esa.user_id
        LEFT JOIN users hod ON hod.id = esa.dept_reviewer_id
        WHERE esa.id = %s
    """, (assessment_id,), one=True)
    
    if not assess:
        return None
    
    # Get profile
    profile = query("""
        SELECT * FROM employee_profiles
        WHERE institution_id=%s AND full_name=%s
        LIMIT 1
    """, (assess.get('institution_id'), assess.get('staff_name')), one=True)
    
    # Get the linked prediction (predictions has no assessment_id column;
    # it's linked via employee_self_assessments.prediction_id)
    pred = query("""
        SELECT p.* FROM predictions p
        JOIN employee_self_assessments esa ON esa.prediction_id = p.id
        WHERE esa.id=%s ORDER BY p.id DESC LIMIT 1
    """, (assessment_id,), one=True)
    
    # Get all officer reviews so far
    reviews = query("""
        SELECT ore.*, u.full_name as officer_name, u.hr_officer_type as officer_type_full
        FROM officer_reviews ore
        JOIN users u ON u.id = ore.officer_id
        WHERE ore.assessment_id=%s
        ORDER BY ore.created_at ASC
    """, (assessment_id,)) or []
    
    # Get all assignments
    assignments = query("""
        SELECT wa.*, u.full_name as officer_name
        FROM workflow_assignments wa
        LEFT JOIN users u ON u.id = wa.assigned_officer_id
        WHERE wa.assessment_id=%s
        ORDER BY wa.priority ASC
    """, (assessment_id,)) or []
    
    return {
        'assessment': assess,
        'profile': profile,
        'prediction': pred,
        'reviews': reviews,
        'assignments': assignments,
    }


def all_reviews_complete(assessment_id):
    """Check if all officer assignments are complete (ready for HR Head)."""
    pending = query("""
        SELECT COUNT(*) as cnt FROM workflow_assignments
        WHERE assessment_id=%s AND status NOT IN ('completed','skipped')
    """, (assessment_id,), one=True)
    return ((pending or {}).get('cnt', 0) == 0)


# ═══════════════════════════════════════════════════════════════════════════
# END WORKFLOW ENGINE
# ═══════════════════════════════════════════════════════════════════════════


# ═══════════════════════════════════════════════════════════════════════════
# ████████████████  HR OFFICER ROUTES  ████████████████
# ═══════════════════════════════════════════════════════════════════════════

@app.route('/hr-officer/dashboard')
@login_required
def hr_officer_dashboard():
    """HR Officer's main dashboard — assignment queue + stats."""
    role = session.get('role')
    uid  = session.get('user_id')
    iid  = session.get('institution_id')
    
    if role != 'hr_officer':
        flash('This page is for HR Officers only.', 'error')
        return redirect(url_for('dashboard'))
    
    # Get my assignments
    pending = get_officer_assignments(uid, status_filter=['pending', 'in_progress'])
    completed_recent = query("""
        SELECT wa.*, u.full_name as staff_name, u.department,
               p.risk_level
        FROM workflow_assignments wa
        JOIN employee_self_assessments esa ON esa.id = wa.assessment_id
        JOIN users u ON u.id = esa.user_id
        LEFT JOIN predictions p ON p.id = wa.prediction_id
        WHERE wa.assigned_officer_id = %s AND wa.status = 'completed'
        ORDER BY wa.completed_at DESC LIMIT 5
    """, (uid,)) or []
    
    # Stats
    stats = {
        'pending_count': len([a for a in pending if a.get('status') == 'pending']),
        'in_progress_count': len([a for a in pending if a.get('status') == 'in_progress']),
        'overdue_count': len([a for a in pending if a.get('is_overdue')]),
        'completed_total': query("SELECT COUNT(*) as cnt FROM workflow_assignments WHERE assigned_officer_id=%s AND status='completed'", (uid,), one=True).get('cnt', 0),
    }
    
    # Get officer's hr_officer_type
    me = query("SELECT full_name, hr_officer_type FROM users WHERE id=%s", (uid,), one=True)
    
    return render_template('hr_officer_dashboard.html',
                           pending=pending,
                           completed_recent=completed_recent,
                           stats=stats,
                           officer=me)


@app.route('/hr-officer/review/<int:assignment_id>', methods=['GET', 'POST'])
@login_required
def hr_officer_review(assignment_id):
    """HR Officer review form — type-specific."""
    role = session.get('role')
    uid  = session.get('user_id')
    
    if role != 'hr_officer':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))
    
    # Load assignment
    assignment = query("""
        SELECT wa.*, esa.id as assessment_id_real
        FROM workflow_assignments wa
        JOIN employee_self_assessments esa ON esa.id = wa.assessment_id
        WHERE wa.id = %s AND wa.assigned_officer_id = %s
    """, (assignment_id, uid), one=True)
    
    if not assignment:
        flash('Assignment not found or not assigned to you.', 'error')
        return redirect(url_for('hr_officer_dashboard'))
    
    if assignment.get('status') == 'completed':
        flash('This review is already complete.', 'info')
    
    # Get full context
    ctx = get_assessment_full_context(assignment['assessment_id'])
    if not ctx:
        flash('Assessment data not found.', 'error')
        return redirect(url_for('hr_officer_dashboard'))
    
    if request.method == 'POST':
        notes = request.form.get('notes', '').strip()
        recommendation = request.form.get('recommendation', '').strip()
        urgency = int(request.form.get('urgency', 3))
        confidence = int(request.form.get('confidence', 75))
        
        # Type-specific data
        specific = {}
        officer_type = assignment.get('officer_type')
        
        if officer_type == 'compensation_benefits':
            specific = {
                'market_diff_pct': request.form.get('market_diff_pct', ''),
                'adjustment_omr': request.form.get('adjustment_omr', '0'),
                'adjustment_type': request.form.get('adjustment_type', 'none'),
                'needs_cfo_approval': request.form.get('needs_cfo_approval') == 'on',
            }
        elif officer_type == 'talent_management':
            specific = {
                'replaceability': int(request.form.get('replaceability', 3)),
                'time_to_replace': request.form.get('time_to_replace', '3-6mo'),
                'successor_identified': request.form.get('successor_identified') == 'on',
                'is_critical_role': request.form.get('is_critical_role') == 'on',
            }
        elif officer_type == 'learning_development':
            specific = {
                'training_recommendation': request.form.get('training_recommendation', ''),
                'training_budget': request.form.get('training_budget', '0'),
                'mentor_needed': request.form.get('mentor_needed') == 'on',
                'timeline_days': int(request.form.get('timeline_days', 60)),
            }
        elif officer_type == 'employee_relations':
            specific = {
                'intervention_type': request.form.get('intervention_type', 'none'),
                'manager_change_needed': request.form.get('manager_change_needed') == 'on',
                'mediation_needed': request.form.get('mediation_needed') == 'on',
            }
        elif officer_type == 'analyst':
            specific = {
                'ml_validation': request.form.get('ml_validation', 'confirm'),
                'alternative_interpretation': request.form.get('alternative_interpretation', ''),
            }
        elif officer_type == 'business_partner':
            specific = {
                'strategic_impact': request.form.get('strategic_impact', 'medium'),
                'cross_functional_deps': request.form.get('cross_functional_deps', ''),
            }
        elif officer_type == 'operations':
            specific = {
                'transition_plan_needed': request.form.get('transition_plan_needed') == 'on',
                'knowledge_transfer_days': int(request.form.get('knowledge_transfer_days', 30)),
            }
        
        # Save review
        execute("""
            INSERT INTO officer_reviews
            (assignment_id, assessment_id, officer_id, officer_type,
             notes, recommendation, urgency, confidence, specific_data)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (assignment_id, assignment['assessment_id'], uid, officer_type,
              notes, recommendation, urgency, confidence, json.dumps(specific)))
        
        # Update assignment
        execute("""
            UPDATE workflow_assignments
            SET status='completed', completed_at=NOW(),
                started_at=COALESCE(started_at, NOW())
            WHERE id=%s
        """, (assignment_id,))
        
        # Audit
        workflow_log(assignment['assessment_id'], uid, 'hr_officer',
                     'review_completed',
                     from_status='in_progress', to_status='completed',
                     notes=f"{officer_type} review submitted")
        
        # Check if all reviews complete → move to HR Head queue
        if all_reviews_complete(assignment['assessment_id']):
            execute("""
                UPDATE employee_self_assessments
                SET workflow_status='hr_head_pending'
                WHERE id=%s
            """, (assignment['assessment_id'],))
            workflow_log(assignment['assessment_id'], uid, 'system',
                         'all_reviews_complete',
                         to_status='hr_head_pending',
                         notes='All officer reviews done, ready for HR Head decision')
            # Notify all HR Heads — a case is ready for their decision
            try:
                iid = session.get('institution_id')
                _emp = query("""SELECT u.full_name FROM employee_self_assessments esa
                                JOIN users u ON u.id=esa.user_id WHERE esa.id=%s""",
                             (assignment['assessment_id'],), one=True)
                _name = (_emp or {}).get('full_name', 'an employee')
                _heads = query("""SELECT id FROM users WHERE institution_id=%s
                                  AND role='hr_head' AND is_active=1""", (iid,)) or []
                for _h in _heads:
                    notify(recipient_id=_h['id'], notif_type='decision_needed',
                           title='Case ready for your decision',
                           message=f'All officer reviews complete for {_name}. Calibrate & decide.',
                           related_url=url_for('hr_head_dashboard'), priority='high')
            except Exception as _e:
                print(f'[hr_head notify warn] {_e}')
        
        flash('Review submitted successfully. Thank you!', 'success')
        return redirect(url_for('hr_officer_submitted', assignment_id=assignment_id))
    
    # GET: mark as in_progress if pending
    if assignment.get('status') == 'pending':
        execute("UPDATE workflow_assignments SET status='in_progress', started_at=NOW() WHERE id=%s",
                (assignment_id,))
    
    # ── enrich context so the officer sees the full story ──
    import json as _json
    _aid = assignment['assessment_id']
    _a = ctx.get('assessment') or {}
    _mgr = query("SELECT * FROM manager_360_inputs WHERE assessment_id=%s ORDER BY id DESC LIMIT 1",
                 (_aid,), one=True) or {}
    try:
        _ml = _json.loads(_a.get('prediction_inputs_json') or '{}')
    except Exception:
        _ml = {}
    _feat = _ml.get('features', {}) if isinstance(_ml, dict) else {}
    _DIMS = [
        ('purpose','🎯','Purpose & Meaning'), ('clarity','🧭','Clarity & Direction'),
        ('growth','📈','Growth & Development'), ('empowerment','⚡','Empowerment'),
        ('connection','🤝','Connection & Belonging'), ('wellbeing','💚','Wellbeing'),
        ('recognition','🏆','Recognition'),
    ]
    octx_dims = []
    for _k,_ic,_lbl in _DIMS:
        _s = _a.get(_k + '_score')
        _m = _mgr.get('mgr_' + _k)
        octx_dims.append({'key':_k,'icon':_ic,'label':_lbl,'staff':_s,'mgr':_m})
    return render_template('hr_officer_review.html',
                           assignment=assignment,
                           ctx=ctx,
                           octx_dims=octx_dims,
                           octx_mgr=_mgr,
                           octx_features=_feat)


@app.route('/hr-officer/history')
@login_required
def hr_officer_history():
    """HR Officer's completed reviews history."""
    role = session.get('role')
    uid  = session.get('user_id')
    
    if role != 'hr_officer':
        return redirect(url_for('dashboard'))
    
    reviews = query("""
        SELECT ore.*, wa.officer_type, wa.assignment_reason,
               u.full_name as staff_name, u.department,
               esa.id as assessment_id_real, esa.workflow_status
        FROM officer_reviews ore
        JOIN workflow_assignments wa ON wa.id = ore.assignment_id
        JOIN employee_self_assessments esa ON esa.id = ore.assessment_id
        JOIN users u ON u.id = esa.user_id
        WHERE ore.officer_id = %s
        ORDER BY ore.created_at DESC
    """, (uid,)) or []
    
    return render_template('hr_officer_history.html', reviews=reviews)


# ═══════════════════════════════════════════════════════════════════════════
# END HR OFFICER ROUTES
# ═══════════════════════════════════════════════════════════════════════════


# ═══════════════════════════════════════════════════════════════════════════
# ████████████████  HR HEAD CALIBRATION & DECISION ROUTES  ████████████████
# ═══════════════════════════════════════════════════════════════════════════

@app.route('/hr-head/dashboard')
@login_required
def hr_head_dashboard():
    """HR Head's main dashboard — pending decisions queue + stats."""
    role = session.get('role')
    uid  = session.get('user_id')
    iid  = session.get('institution_id')
    
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Access denied. HR Head, Manager, or Super Admin only.', 'error')
        return redirect(url_for('dashboard'))
    
    # Cases awaiting HR Head decision (all officer reviews complete)
    pending_cases = query("""
        SELECT esa.id as assessment_id,
               u.full_name as staff_name, u.employee_code, u.department,
               esa.risk_level, esa.overall_score as probability,
               COUNT(DISTINCT ore.id) as reviews_count,
               COUNT(DISTINCT wa.id) as total_assignments,
               MAX(ore.urgency) as max_urgency,
               MIN(ore.confidence) as min_confidence,
               esa.created_at as last_activity
        FROM employee_self_assessments esa
        JOIN users u ON u.id = esa.user_id
        LEFT JOIN officer_reviews ore ON ore.assessment_id = esa.id
        LEFT JOIN workflow_assignments wa ON wa.assessment_id = esa.id
        WHERE esa.workflow_status = 'hr_head_pending'
          AND u.institution_id = %s
        GROUP BY esa.id
        ORDER BY max_urgency DESC, esa.created_at ASC
    """, (iid,)) or []
    
    # Cases still being reviewed by officers
    in_progress_cases = query("""
        SELECT esa.id as assessment_id,
               u.full_name as staff_name, u.department,
               esa.risk_level,
               COUNT(DISTINCT wa.id) as total_assignments,
               SUM(CASE WHEN wa.status = 'completed' THEN 1 ELSE 0 END) as completed_assignments
        FROM employee_self_assessments esa
        JOIN users u ON u.id = esa.user_id
        JOIN workflow_assignments wa ON wa.assessment_id = esa.id
        WHERE esa.workflow_status = 'officer_review_pending'
          AND u.institution_id = %s
        GROUP BY esa.id
        ORDER BY esa.created_at DESC
        LIMIT 10
    """, (iid,)) or []
    
    # Recent decisions
    recent_decisions = query("""
        SELECT hhd.*, u.full_name as staff_name, u.department,
               esa.id as assessment_id
        FROM hr_head_decisions hhd
        JOIN employee_self_assessments esa ON esa.id = hhd.assessment_id
        JOIN users u ON u.id = esa.user_id
        WHERE hhd.institution_id = %s
        ORDER BY hhd.decided_at DESC
        LIMIT 5
    """, (iid,)) or []
    
    stats = {
        'pending_decisions': len(pending_cases),
        'in_progress': len(in_progress_cases),
        'total_decisions': query("SELECT COUNT(*) as cnt FROM hr_head_decisions WHERE institution_id=%s", (iid,), one=True).get('cnt', 0),
        'critical_pending': len([c for c in pending_cases if c.get('risk_level') == 'CRITICAL']),
    }
    
    return render_template('hr_head_dashboard.html',
                           pending_cases=pending_cases,
                           in_progress_cases=in_progress_cases,
                           recent_decisions=recent_decisions,
                           stats=stats)


@app.route('/hr-head/calibrate/<int:assessment_id>')
@login_required
def hr_head_calibrate(assessment_id):
    """Calibration Hub — view ALL officer reviews + AI consensus analysis."""
    role = session.get('role')
    uid  = session.get('user_id')
    iid  = session.get('institution_id')
    
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))
    
    # Get full context
    ctx = get_assessment_full_context(assessment_id)
    if not ctx:
        flash('Assessment not found.', 'error')
        return redirect(url_for('hr_head_dashboard'))
    
    # AI Consensus Analysis
    consensus = compute_consensus_analysis(ctx['reviews'])
    
    # Check if decision already exists
    existing_decision = query("""
        SELECT * FROM hr_head_decisions WHERE assessment_id=%s
    """, (assessment_id,), one=True)
    
    return render_template('hr_head_calibrate.html',
                           ctx=ctx,
                           consensus=consensus,
                           existing_decision=existing_decision)


@app.route('/hr-head/decide/<int:assessment_id>', methods=['POST'])
@login_required
def hr_head_decide(assessment_id):
    """Save HR Head's final decision."""
    role = session.get('role')
    uid  = session.get('user_id')
    iid  = session.get('institution_id')
    
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))
    
    decision = request.form.get('decision', '').strip()
    action_plan = request.form.get('action_plan', '').strip()
    total_budget = float(request.form.get('total_budget', 0) or 0)
    timeline_days = int(request.form.get('timeline_days', 90) or 90)
    involve_manager = request.form.get('involve_manager') == 'on'
    involve_hod = request.form.get('involve_hod') == 'on'
    
    if not decision or not action_plan:
        flash('Decision type and action plan are required.', 'error')
        return redirect(url_for('hr_head_calibrate', assessment_id=assessment_id))
    
    # Upsert decision
    existing = query("SELECT id FROM hr_head_decisions WHERE assessment_id=%s", (assessment_id,), one=True)
    if existing:
        execute("""
            UPDATE hr_head_decisions
            SET hr_head_id=%s, decision=%s, action_plan=%s,
                total_budget=%s, timeline_days=%s,
                involve_manager=%s, involve_hod=%s,
                decided_at=NOW()
            WHERE assessment_id=%s
        """, (uid, decision, action_plan, total_budget, timeline_days,
              1 if involve_manager else 0, 1 if involve_hod else 0, assessment_id))
    else:
        execute("""
            INSERT INTO hr_head_decisions
            (assessment_id, hr_head_id, institution_id, decision, action_plan,
             total_budget, timeline_days, involve_manager, involve_hod,
             hod_notified_at, manager_notified_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (assessment_id, uid, iid, decision, action_plan,
              total_budget, timeline_days,
              1 if involve_manager else 0, 1 if involve_hod else 0,
              datetime.now() if involve_hod else None,
              datetime.now() if involve_manager else None))
    
    # Update assessment status → decision_sent (decision dispatched to stakeholders)
    execute("""
        UPDATE employee_self_assessments
        SET workflow_status='decision_sent'
        WHERE id=%s
    """, (assessment_id,))
    
    # Notify the staff member's department head and/or manager to implement
    try:
        _emp = query("""SELECT u.id, u.full_name, u.department FROM employee_self_assessments esa
                        JOIN users u ON u.id=esa.user_id WHERE esa.id=%s""", (assessment_id,), one=True)
        if _emp:
            if involve_hod:
                _hod = query("""SELECT id FROM users WHERE institution_id=%s AND role='dept_head'
                                AND department=%s AND is_active=1 LIMIT 1""", (iid, _emp.get('department')), one=True)
                if _hod:
                    notify(recipient_id=_hod['id'], notif_type='decision_to_implement',
                           title=f"Retention decision: {_emp['full_name']}",
                           message=f"HR Head decided: {decision.replace('_',' ')}. Please acknowledge & implement.",
                           related_employee_id=_emp['id'],
                           related_url=url_for('hr_head_dashboard'), priority='high')
            if involve_manager:
                _mgr = query("""SELECT id FROM users WHERE institution_id=%s AND role='institution_manager'
                                AND is_active=1 LIMIT 1""", (iid,), one=True)
                if _mgr:
                    notify(recipient_id=_mgr['id'], notif_type='decision_fyi',
                           title=f"Retention decision logged: {_emp['full_name']}",
                           message=f"Decision: {decision.replace('_',' ')}. Budget: {total_budget} OMR.",
                           related_employee_id=_emp['id'], priority='medium')
    except Exception as _e:
        print(f"[decision notify warning] {_e}")
    
    # Audit
    workflow_log(assessment_id, uid, role, 'hr_head_decision',
                 from_status='hr_head_pending', to_status='decision_sent',
                 notes=f"Decision: {decision}",
                 metadata={'budget': total_budget, 'timeline': timeline_days})
    
    flash('Decision recorded. Run the final calibrated prediction to finalize.', 'success')
    return redirect(url_for('hr_head_run_final_ml', assessment_id=assessment_id))



@app.route('/hr-head/overview')
@login_required
def hr_head_overview():
    """Live oversight: every active case + each officer's review status (spot laggards)."""
    role = session.get('role')
    iid = session.get('institution_id')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Access denied. HR Head only.', 'error')
        return redirect(url_for('dashboard'))
    # Active cases currently in officer review or pending HR head
    cases = safe_query("""
        SELECT esa.id AS assessment_id, esa.workflow_status, esa.risk_level,
               u.full_name AS staff_name, u.department
        FROM employee_self_assessments esa
        JOIN users u ON u.id = esa.user_id
        WHERE esa.institution_id=%s
          AND esa.workflow_status IN ('officer_review_pending','officer_review_in_progress','hr_head_pending')
        ORDER BY FIELD(esa.workflow_status,'hr_head_pending','officer_review_in_progress','officer_review_pending'),
                 esa.created_at DESC
        LIMIT 50
    """, (iid,), default=[])
    # For each case, gather its officer assignments + status
    for c in cases:
        assigns = safe_query("""
            SELECT wa.officer_type, wa.status, wa.is_mandatory, wa.due_at, wa.completed_at,
                   u.full_name AS officer_name,
                   (wa.due_at IS NOT NULL AND wa.due_at < NOW() AND wa.status NOT IN ('completed','skipped')) AS overdue
            FROM workflow_assignments wa
            LEFT JOIN users u ON u.id = wa.assigned_officer_id
            WHERE wa.assessment_id=%s
            ORDER BY wa.is_mandatory DESC, wa.officer_type
        """, (c['assessment_id'],), default=[])
        c['assignments'] = assigns
        c['done'] = sum(1 for a in assigns if a.get('status')=='completed')
        c['total'] = len(assigns)
        c['overdue_count'] = sum(1 for a in assigns if a.get('overdue'))
    stats = {
        'active_cases': len(cases),
        'awaiting_decision': sum(1 for c in cases if c['workflow_status']=='hr_head_pending'),
        'overdue_total': sum(c.get('overdue_count',0) for c in cases),
    }
    return render_template('hr_head_overview.html', cases=cases, stats=stats)


@app.route('/hr-head/decisions')
@login_required
def hr_head_decisions_list():
    """All historical decisions made by HR Head."""
    role = session.get('role')
    iid  = session.get('institution_id')
    
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))
    
    decisions = query("""
        SELECT hhd.*, u.full_name as staff_name, u.department, u.employee_code,
               hh.full_name as hr_head_name,
               esa.id as assessment_id_real
        FROM hr_head_decisions hhd
        JOIN employee_self_assessments esa ON esa.id = hhd.assessment_id
        JOIN users u ON u.id = esa.user_id
        LEFT JOIN users hh ON hh.id = hhd.hr_head_id
        WHERE hhd.institution_id = %s
        ORDER BY hhd.decided_at DESC
    """, (iid,)) or []
    
    return render_template('hr_head_decisions.html', decisions=decisions)


def compute_consensus_analysis(reviews):
    """Analyze multiple officer reviews to find consensus or disagreement."""
    if not reviews:
        return {'agreement_level': 'no_data', 'summary': 'No reviews yet'}
    
    total = len(reviews)
    urgencies = [r.get('urgency', 3) for r in reviews]
    confidences = [r.get('confidence', 75) for r in reviews]
    
    avg_urgency = sum(urgencies) / total if total else 0
    avg_confidence = sum(confidences) / total if total else 0
    
    # Detect agreement (high if confidence is high AND consistent)
    confidence_spread = max(confidences) - min(confidences) if confidences else 0
    
    if confidence_spread < 15 and avg_confidence > 75:
        agreement = 'high'
        summary = '✓ Strong consensus among officers'
    elif confidence_spread < 30 and avg_confidence > 60:
        agreement = 'moderate'
        summary = '〰 Moderate agreement — minor variations'
    else:
        agreement = 'low'
        summary = '⚠ Officers disagree — calibration recommended'
    
    # Aggregate recommendations text snippets
    rec_snippets = [r.get('recommendation', '')[:120] for r in reviews if r.get('recommendation')]
    
    # Total budget recommendations (sum of comp + L&D budgets)
    total_recommended_budget = 0
    for r in reviews:
        try:
            specific = json.loads(r.get('specific_data') or '{}') if isinstance(r.get('specific_data'), str) else (r.get('specific_data') or {})
            total_recommended_budget += float(specific.get('adjustment_omr', 0) or 0)
            total_recommended_budget += float(specific.get('training_budget', 0) or 0)
        except:
            pass
    
    return {
        'agreement_level': agreement,
        'summary': summary,
        'total_reviews': total,
        'avg_urgency': round(avg_urgency, 1),
        'avg_confidence': round(avg_confidence),
        'confidence_spread': confidence_spread,
        'recommendations': rec_snippets,
        'total_recommended_budget': total_recommended_budget,
    }


# Make sure datetime is imported at module level for the routes above
from datetime import datetime

# ═══════════════════════════════════════════════════════════════════════════
# END HR HEAD ROUTES
# ═══════════════════════════════════════════════════════════════════════════




@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('home.html')

@app.route('/institutions')
def institutions_page():
    institutions = query("""
        SELECT i.*, d.staff_domain
        FROM institutions i
        LEFT JOIN institution_domains d ON d.institution_id = i.id
        WHERE i.is_active = 1
        ORDER BY i.type ASC, i.name ASC
    """)
    public_insts  = [i for i in institutions if i.get('type') == 'public']  if institutions else []
    private_insts = [i for i in institutions if i.get('type') == 'private'] if institutions else []
    return render_template('institutions.html',
        public_insts=public_insts,
        private_insts=private_insts
    )

# ══════════════════════════════════════════════
#  LOGIN — ✅ مع 2FA + Cascading Alert
# ══════════════════════════════════════════════

# ═══════════════════════════════════════════════════════
#  PHASE 2: File Upload + Job Categories Configuration
# ═══════════════════════════════════════════════════════
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads', 'predictions')
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png', 'txt', 'xlsx', 'xls'}
MAX_FILE_SIZE = 10 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

JOB_CATEGORIES = {
    'academic': {
        'label': 'Academic',
        'subtypes': ['Lecturer', 'Assistant Professor', 'Associate Professor', 'Professor', 'Research Assistant', 'Teaching Assistant']
    },
    'administrative': {
        'label': 'Administrative',
        'subtypes': ['HR Manager', 'Finance Officer', 'IT Specialist', 'Registrar', 'Marketing Officer', 'Admin Assistant', 'Department Head']
    },
    'support': {
        'label': 'Support Staff',
        'subtypes': ['Maintenance', 'Security', 'Driver', 'Cafeteria', 'Cleaner', 'Receptionist', 'Library Assistant']
    }
}


def save_prediction_files(prediction_id, files_dict):
    """Save uploaded files to filesystem and database. Returns count saved."""
    count = 0
    for doc_type, file_list in files_dict.items():
        if not file_list:
            continue
        if not isinstance(file_list, list):
            file_list = [file_list]
        for file in file_list:
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                unique_name = f"{prediction_id}_{doc_type}_{filename}"
                filepath = os.path.join(UPLOAD_FOLDER, unique_name)
                file.save(filepath)
                file_size = os.path.getsize(filepath)
                execute(
                    """INSERT INTO prediction_documents
                       (prediction_id, document_type, file_name, file_path, file_size, mime_type)
                       VALUES (%s, %s, %s, %s, %s, %s)""",
                    (prediction_id, doc_type, filename, filepath, file_size, file.mimetype)
                )
                count += 1
    return count


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('my_profile' if session.get('role') == 'staff_member' else 'dashboard'))
    error = None
    if request.method == 'POST':
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user = get_user_by_email(email)
        if not user or not user['is_active']:
            error = 'Invalid email or password.'
        elif not check_password_hash(user['password_hash'], password):
            error = 'Invalid email or password.'
        else:
            # ── توليد OTP ──
            import random
            from datetime import datetime, timedelta
            # 2FA bypass for test accounts (skip OTP entirely)
            if user.get('is_test_account'):
                session['user_id'] = user['id']
                session['institution_id'] = user.get('institution_id')
                session['role'] = user.get('role')
                session['full_name'] = user.get('full_name')
                session['hr_officer_type'] = user.get('hr_officer_type')
                session.permanent = True
                return redirect(url_for('my_profile' if session.get('role') == 'staff_member' else 'dashboard'))

            otp_code   = str(random.randint(100000, 999999))
            expires_at = datetime.now() + timedelta(minutes=10)
            # ── احذف OTP القديم إن وجد ──
            execute("DELETE FROM otp_codes WHERE user_id=%s AND purpose='login'", (user['id'],))
            # ── احفظ OTP جديد ──
            execute(
                "INSERT INTO otp_codes (user_id, email, code, purpose, expires_at) VALUES (%s,%s,%s,'login',%s)",
                (user['id'], user['email'], otp_code, expires_at)
            )
            # ── أرسل OTP للإيميل ──
            import email_service as es
            send_to = user.get('recovery_email') or user['email']
            email_sent = es.send_otp_email(send_to, otp_code, user['full_name'])

            # ── EMERGENCY BYPASS: if email failed, log OTP to console ──
            if not email_sent:
                print(f"\n{'='*60}")
                print(f"  🚨 OTP EMAIL FAILED — USE THIS CODE:")
                print(f"     User: {user['full_name']} ({user['email']})")
                print(f"     OTP:  {otp_code}")
                print(f"     Expires: {expires_at.strftime('%H:%M:%S')}")
                print(f"{'='*60}\n")

            # ── احفظ user_id مؤقتاً في session للتحقق ──
            # ── 2FA BYPASS for test accounts ──

            if user.get('is_test_account'):

                session['user_id'] = user['id']

                session['institution_id'] = user.get('institution_id')

                session['role'] = user.get('role')

                session['full_name'] = user.get('full_name')

                session.permanent = True

                return redirect(url_for('my_profile' if session.get('role') == 'staff_member' else 'dashboard'))

            session['pending_2fa_user_id'] = user['id']

            # DISABLED FOR TESTING: return redirect(url_for('my_profile' if session.get('role') == 'staff_member' else 'dashboard'))  # 2FA DISABLED FOR TESTING
    return render_template('login.html', error=error)


# ══════════════════════════════════════════════
#  VERIFY OTP — ✅ التحقق من الكود
# ══════════════════════════════════════════════
@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    from datetime import datetime

    # ── لو ما في pending 2FA — ارجع للـ login ──
    pending_uid = session.get('pending_2fa_user_id')
    if not pending_uid:
        return redirect(url_for('login'))
    error   = None
    success = None
    user    = get_user_by_id(pending_uid)
    if not user:
        session.pop('pending_2fa_user_id', None)
        return redirect(url_for('login'))
    if request.method == 'POST':
        action = request.form.get('action', 'verify')
        # ── إعادة إرسال OTP ──
        if action == 'resend':
            import random
            from datetime import timedelta

            import email_service as es
            otp_code   = str(random.randint(100000, 999999))
            expires_at = datetime.now() + timedelta(minutes=10)
            execute("DELETE FROM otp_codes WHERE user_id=%s AND purpose='login'", (pending_uid,))
            execute(
                "INSERT INTO otp_codes (user_id, email, code, purpose, expires_at) VALUES (%s,%s,%s,'login',%s)",
                (pending_uid, user['email'], otp_code, expires_at)
            )
            send_to = user.get('recovery_email') or user['email']
            es.send_otp_email(send_to, otp_code, user['full_name'])
            success = 'A new code has been sent to your email.'
        else:
            # ── التحقق من الكود ──
            entered_code = request.form.get('otp_code', '').strip()
            otp_record   = query(
                "SELECT * FROM otp_codes WHERE user_id=%s AND purpose='login' AND used=0 ORDER BY created_at DESC LIMIT 1",
                (pending_uid,), one=True
            )
            if not otp_record:
                error = 'Invalid or expired code. Please try again.'
            elif otp_record['expires_at'] < datetime.now():
                error = 'Code has expired. Please request a new one.'
            elif otp_record['code'] != entered_code:
                error = 'Incorrect code. Please check your email.'
            else:
                # ── الكود صحيح ✅ ──
                execute("UPDATE otp_codes SET used=1 WHERE id=%s", (otp_record['id'],))
                session.pop('pending_2fa_user_id', None)
                session.clear()
                session['user_id']        = user['id']
                session['role']           = user['role']
                session['hr_officer_type'] = user.get('hr_officer_type')
                # ULTRA 6: track login count
                try:
                    _prev = user.get('login_count') or 0
                    execute("UPDATE users SET login_count = COALESCE(login_count,0)+1, last_login_at=NOW() WHERE id=%s", (user['id'],))
                    session['is_first_login'] = (_prev == 0)
                except Exception as _e:
                    log.error('login tracking: ' + str(_e))
                session['institution_id'] = user['institution_id']
                session['full_name']      = user['full_name']
                execute("UPDATE users SET last_login=NOW() WHERE id=%s", (user['id'],))
                log_audit('LOGIN', f"{user['full_name']} logged in with 2FA")
                # ── Cascading Login Alert ──
                _send_login_alert(user, request.remote_addr)
                return redirect(url_for('dashboard'))
    # ── معلومات للصفحة ──
    masked_email = user['email']
    if '@' in masked_email:
        parts  = masked_email.split('@')
        name   = parts[0]
        domain = parts[1]
        masked = name[:2] + '*' * (len(name) - 2) + '@' + domain
    else:
        masked = masked_email
    return render_template('verify_otp.html',
        error=error,
        success=success,
        masked_email=masked,
        user_name=user['full_name']
    )

@app.route('/logout')
def logout():
    log_audit('LOGOUT', f"{session.get('full_name', '—')} logged out")
    session.clear()
    return redirect(url_for('home'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    # ── Register مغلق — كل التسجيل عن طريق Invitation فقط ──
    return redirect(url_for('login'))

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    success = None
    error   = None
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        user  = get_user_by_email(email)
        if user:
            import secrets as _secrets
            from datetime import datetime, timedelta

            import email_service as es
            token      = _secrets.token_urlsafe(32)
            expires_at = datetime.now() + timedelta(hours=24)
            execute("DELETE FROM password_resets WHERE user_id=%s", (user['id'],))
            execute("INSERT INTO password_resets (user_id, token, expires_at) VALUES (%s,%s,%s)", (user['id'], token, expires_at))
            reset_url = url_for('reset_password', token=token, _external=True)
            send_to   = user.get('recovery_email') or user['email']
            es.send_reset_email(send_to, reset_url, user['full_name'])
        success = 'If this email exists, a reset link has been sent.'
    return render_template('forgot_password.html', success=success, error=error)

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    from datetime import datetime
    record = query(
        "SELECT pr.*, u.email FROM password_resets pr JOIN users u ON u.id=pr.user_id WHERE pr.token=%s AND pr.used=0",
        (token,), one=True
    )
    if not record:
        return render_template('reset_password.html', error='Invalid or expired link.', token=token, valid=False)
    if record['expires_at'] < datetime.now():
        return render_template('reset_password.html', error='This link has expired.', token=token, valid=False)
    error   = None
    success = None
    if request.method == 'POST':
        new_pw  = request.form.get('new_password', '')
        new_pw2 = request.form.get('new_password2', '')
        if len(new_pw) < 8:
            error = 'Password must be at least 8 characters.'
        elif new_pw != new_pw2:
            error = 'Passwords do not match.'
        else:
            execute("UPDATE users SET password_hash=%s WHERE id=%s", (generate_password_hash(new_pw), record['user_id']))
            execute("UPDATE password_resets SET used=1 WHERE token=%s", (token,))
            success = 'Password changed successfully! You can now sign in.'
    return render_template('reset_password.html', error=error, success=success, token=token, valid=True)

# ══════════════════════════════════════════════
#  ACCEPT INVITATION — صفحة تفعيل الحساب
# ══════════════════════════════════════════════
# ══════════════════════════════════════════════
#  ACCEPT INVITATION — مع Employee ID + Pending
# ══════════════════════════════════════════════
@app.route('/accept-invite/<token>', methods=['GET', 'POST'])
def accept_invite(token):
    from datetime import datetime
    inv = query(
        "SELECT * FROM invitations WHERE token=%s AND used=0",
        (token,), one=True
    )
    if not inv:
        return render_template('accept_invite.html', error='Invalid or expired invitation link.', valid=False)
    if inv['expires_at'] < datetime.now():
        return render_template('accept_invite.html', error='This invitation has expired.', valid=False)
    
    # Preview the employee code that WILL be assigned (idempotent peek)
    role_prefix = {
        'super_admin': 'SA', 'institution_manager': 'MGR', 'hr_head': 'HRH',
        'hr_officer': 'HRO', 'dept_head': 'HOD', 'staff_member': 'EMP'
    }.get(inv['role'], 'USR')
    _last = query(
        """SELECT employee_code FROM users WHERE institution_id=%s AND role=%s 
           AND employee_code LIKE %s ORDER BY id DESC LIMIT 1""",
        (inv['institution_id'], inv['role'], f"{role_prefix}-%"), one=True
    )
    _next = 1
    if _last and _last.get('employee_code'):
        try: _next = int(_last['employee_code'].split('-')[-1]) + 1
        except: _next = 1
    preview_emp_code = f"{role_prefix}-{_next:03d}"

    error   = None
    success = None

    if request.method == 'POST':
        password    = request.form.get('password', '')
        password2   = request.form.get('password2', '')
        employee_id = request.form.get('employee_id', '').strip().upper() or None

        # ── فحص كلمة المرور ──
        if len(password) < 8:
            error = 'Password must be at least 8 characters.'
        elif password != password2:
            error = 'Passwords do not match.'
        # Employee ID is auto-generated, no manual check needed
        elif False:  # disabled - employee_id is auto-generated
            # ── فحص تكرار Employee ID ──
            existing_emp = query(
                "SELECT id FROM users WHERE employee_id=%s", (employee_id,), one=True
            )
            if not existing_emp:
                existing_emp = query(
                    "SELECT id FROM registration_requests WHERE employee_id=%s AND status != 'rejected'",
                    (employee_id,), one=True
                )
            if existing_emp:
                error = 'This Employee ID is already registered. Please check with your HR Head.'

        if not error:
            # ════════════════════════════════════════════════════════
            # V3: Unified Registration with Hierarchical Approval
            # ════════════════════════════════════════════════════════
            user_role = inv['role']
            
            # Step 1: Determine approver and initial status
            approver_role = get_approver_role_for(user_role)
            # super_admin doesn't need approval; everyone else does
            initial_status = 'pending' if approver_role else 'active'
            initial_active = 0 if initial_status == 'pending' else 1
            
            # Step 2: Resolve department_id from dept name
            dept_id = None
            if inv.get('department'):
                _dept_row = query(
                    "SELECT id FROM departments WHERE institution_id=%s AND name=%s",
                    (inv.get('institution_id'), inv.get('department')),
                    one=True
                )
                if _dept_row:
                    dept_id = _dept_row['id']
            
            # Step 3: Auto-generate employee_code
            emp_code = generate_employee_code(user_role, inv['institution_id'], dept_id)
            
            # Step 4: INSERT user with pending status
            # Step 4: Extended profile fields from form
            ext_job_title = inv.get('job_title') or None  # Locked from invitation
            ext_hire_date = request.form.get('hire_date', '').strip() or None
            ext_phone = request.form.get('phone', '').strip() or None
            ext_dob = request.form.get('date_of_birth', '').strip() or None
            ext_gender = request.form.get('gender', '').strip() or None
            ext_salary_raw = request.form.get('salary', '').strip()
            try: ext_salary = float(ext_salary_raw) if ext_salary_raw else None
            except: ext_salary = None
            ext_overtime = 1 if request.form.get('overtime_eligible') == '1' else 0
            
            execute(
                """INSERT INTO users 
                (institution_id, full_name, email, password_hash, role,
                 department, department_id, employee_id, employee_code,
                 status, is_active, approver_role,
                 job_title, hire_date, phone, date_of_birth, gender, salary, overtime_eligible)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (inv['institution_id'], inv['full_name'], inv['email'],
                 generate_password_hash(password), user_role,
                 inv['department'] or '', dept_id,
                 emp_code, emp_code,
                 initial_status, initial_active, approver_role,
                 ext_job_title, ext_hire_date, ext_phone, ext_dob, ext_gender,
                 ext_salary, ext_overtime)
            )
            
            new_user = get_user_by_email(inv['email'])
            
            if new_user:
                # Step 5: Link dept_head to departments.head_user_id (only if active)
                if user_role == 'dept_head' and dept_id and initial_status == 'active':
                    execute("UPDATE departments SET head_user_id=%s WHERE id=%s",
                            (new_user['id'], dept_id))
                
                # Step 6: Legacy table sync (only if active)
                if initial_status == 'active':
                    if user_role == 'institution_manager':
                        execute(
                            "INSERT IGNORE INTO institution_managers (user_id, institution_id, full_name, email) VALUES (%s,%s,%s,%s)",
                            (new_user['id'], inv['institution_id'], inv['full_name'], inv['email'])
                        )
                    elif user_role == 'hr_head':
                        execute(
                            "INSERT IGNORE INTO hr_heads (user_id, institution_id, full_name, email, department) VALUES (%s,%s,%s,%s,%s)",
                            (new_user['id'], inv['institution_id'], inv['full_name'], inv['email'], inv['department'] or '')
                        )
                
                # Step 7: Notify approver(s)
                if approver_role:
                    notify_approvers = []
                    if approver_role == 'super_admin':
                        notify_approvers = query(
                            "SELECT id FROM users WHERE role='super_admin' AND is_active=1"
                        ) or []
                    elif approver_role == 'institution_manager':
                        notify_approvers = query(
                            "SELECT id FROM users WHERE institution_id=%s AND role='institution_manager' AND is_active=1",
                            (inv['institution_id'],)
                        ) or []
                    elif approver_role == 'hr_head':
                        notify_approvers = query(
                            "SELECT id FROM users WHERE institution_id=%s AND role='hr_head' AND is_active=1",
                            (inv['institution_id'],)
                        ) or []
                    
                    for approver in notify_approvers:
                        try:
                            create_notification(
                                approver['id'], inv['institution_id'],
                                '👤 New User Awaiting Approval',
                                f"{inv['full_name']} ({user_role}) registered. Code: {emp_code}"
                            )
                        except Exception:
                            pass
            
            # Mark invitation as used
            execute("UPDATE invitations SET used=1 WHERE id=%s", (inv['id'],))
            
            session.clear()
            success = 'pending' if initial_status == 'pending' else 'activated'

    return render_template('accept_invite.html', inv=inv, error=error, success=success, valid=True, preview_emp_code=preview_emp_code)


# ══════════════════════════════════════════════
#  PENDING APPROVALS — HR Head يوافق أو يرفض
# ══════════════════════════════════════════════
@app.route('/admin/pending-approvals')
@app.route('/pending-approvals')
@login_required
def pending_approvals():
    """V3: Show users pending approval.
    
    Matrix:
      - HR Head approves HR Officers (in their institution)
      - Dept Head approves Staff Members (in their department)
    """
    role = session.get('role', '')
    iid = session.get('institution_id')

    if role not in ('hr_head', 'dept_head', 'institution_manager', 'super_admin'):
        flash('You do not have permission to view pending approvals.', 'error')
        return redirect(url_for('dashboard'))

    pending = []
    approved = []
    rejected = []

    if role == 'hr_head':
        pending = query("""
            SELECT u.*, i.name AS inst_name, d.name AS dept_name
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            LEFT JOIN departments d ON d.id = u.department_id
            WHERE u.status='pending' AND u.institution_id=%s
              AND u.approver_role='hr_head'
            ORDER BY u.created_at DESC
        """, (iid,)) or []
        approved = query("""
            SELECT u.*, i.name AS inst_name, d.name AS dept_name
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            LEFT JOIN departments d ON d.id = u.department_id
            WHERE u.status='active' AND u.institution_id=%s
              AND u.approver_role='hr_head' AND u.approved_at IS NOT NULL
            ORDER BY u.approved_at DESC LIMIT 50
        """, (iid,)) or []
        rejected = query("""
            SELECT u.*, i.name AS inst_name, d.name AS dept_name
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            LEFT JOIN departments d ON d.id = u.department_id
            WHERE u.status='rejected' AND u.institution_id=%s
              AND u.approver_role='hr_head'
            ORDER BY u.approved_at DESC LIMIT 50
        """, (iid,)) or []
    elif role == 'dept_head':
        user_dept = get_user_department_id()
        if not user_dept:
            flash('You are not assigned to any department.', 'error')
            return redirect(url_for('dashboard'))
        pending = query("""
            SELECT u.*, i.name AS inst_name, d.name AS dept_name
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            LEFT JOIN departments d ON d.id = u.department_id
            WHERE u.status='pending' AND u.institution_id=%s
              AND u.department_id=%s AND u.approver_role='dept_head'
            ORDER BY u.created_at DESC
        """, (iid, user_dept)) or []
        approved = query("""
            SELECT u.*, i.name AS inst_name, d.name AS dept_name
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            LEFT JOIN departments d ON d.id = u.department_id
            WHERE u.status='active' AND u.institution_id=%s
              AND u.department_id=%s AND u.approver_role='dept_head'
              AND u.approved_at IS NOT NULL
            ORDER BY u.approved_at DESC LIMIT 50
        """, (iid, user_dept)) or []
        rejected = query("""
            SELECT u.*, i.name AS inst_name, d.name AS dept_name
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            LEFT JOIN departments d ON d.id = u.department_id
            WHERE u.status='rejected' AND u.institution_id=%s
              AND u.department_id=%s AND u.approver_role='dept_head'
            ORDER BY u.approved_at DESC LIMIT 50
        """, (iid, user_dept)) or []

    return render_template('pending_approvals.html',
        pending=pending, pending_users=pending,
        approved=approved, rejected=rejected, role=role)



@app.route('/admin/approve-user/<int:user_id>', methods=['POST'])
@app.route('/pending-approvals/approve/<int:user_id>', methods=['POST'])
@login_required
def approve_user(user_id):
    """V3: Approve a pending user."""
    from datetime import datetime
    approver_id = session.get('user_id')
    approver_role = session.get('role')
    iid = session.get('institution_id')

    if approver_role not in ('hr_head', 'dept_head'):
        flash('You do not have permission to approve users.', 'error')
        return redirect(url_for('dashboard'))

    target = query("SELECT * FROM users WHERE id=%s", (user_id,), one=True)
    if not target or target.get('status') != 'pending':
        flash('User not found or not pending.', 'error')
        return redirect(url_for('pending_approvals'))

    if target.get('institution_id') != iid:
        flash('Cross-institution approval not allowed.', 'error')
        return redirect(url_for('pending_approvals'))

    if approver_role == 'hr_head' and target.get('approver_role') != 'hr_head':
        flash('This user is not awaiting your approval.', 'error')
        return redirect(url_for('pending_approvals'))
    if approver_role == 'dept_head':
        user_dept = get_user_department_id()
        if target.get('department_id') != user_dept or target.get('approver_role') != 'dept_head':
            flash('This user is not in your department.', 'error')
            return redirect(url_for('pending_approvals'))

    execute("""
        UPDATE users SET status='active', is_active=1,
            approved_by=%s, approved_at=%s WHERE id=%s
    """, (approver_id, datetime.now(), user_id))
    
    # ── Pull secret code from pool for HR Officer / Staff / Dept Head ──
    assigned_secret_code = None
    if target.get('role') in ('hr_officer', 'staff_member', 'dept_head'):
        try:
            from datetime import timedelta
            import secrets as _secrets
            
            # Find available pool code for this institution
            pool_code = query("""
                SELECT id, code FROM secret_codes
                WHERE institution_id=%s AND is_active=1
                  AND expires_at > NOW()
                  AND (use_count < max_uses OR max_uses IS NULL)
                ORDER BY id ASC LIMIT 1
            """, (target['institution_id'],), one=True)
            
            if pool_code:
                # Generate a personal code from pool
                personal_code = f"{pool_code['code']}-{_secrets.token_hex(3).upper()}"
                
                # Insert into personal_secret_codes
                execute("""
                    INSERT INTO personal_secret_codes
                    (institution_id, created_by, email, full_name, code, expires_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (target['institution_id'], approver_id, target['email'],
                      target['full_name'], personal_code,
                      datetime.now() + timedelta(days=365)))
                
                # Increment pool use count
                execute("""
                    UPDATE secret_codes SET use_count = use_count + 1,
                        used_by_email=%s, used_at=NOW()
                    WHERE id=%s
                """, (target['email'], pool_code['id']))
                
                assigned_secret_code = personal_code
                flash(f'✅ User approved! Secret Code assigned: {personal_code}', 'success')
            else:
                flash('⚠️ User approved but NO secret code available in pool. Generate more codes!', 'warning')
        except Exception as e:
            log.warning(f"Secret code assignment failed: {e}")
            flash(f'User approved but secret code error: {e}', 'warning')

    log_audit('APPROVE_USER',
              f"Approved {target['email']} ({target['role']}) — code: {target.get('employee_code')}")

    try:
        push_notification(
            user_id, 'Account Approved',
            f'Welcome! Your account is approved. Employee ID: {target.get("employee_code") or "N/A"}',
            url=url_for('dashboard'))
    except Exception:
        pass

    flash(f'✅ Approved: {target["full_name"]} ({target.get("employee_code") or "no code"})', 'success')
    return redirect(url_for('pending_approvals'))



@app.route('/admin/reject-user/<int:user_id>', methods=['POST'])
@app.route('/pending-approvals/reject/<int:user_id>', methods=['POST'])
@login_required
def reject_user(user_id):
    """V3: Reject a pending user with reason."""
    from datetime import datetime
    approver_id = session.get('user_id')
    approver_role = session.get('role')
    iid = session.get('institution_id')
    reason = request.form.get('reason', '').strip() or 'No reason provided'

    if approver_role not in ('hr_head', 'dept_head'):
        flash('You do not have permission to reject users.', 'error')
        return redirect(url_for('dashboard'))

    target = query("SELECT * FROM users WHERE id=%s", (user_id,), one=True)
    if not target or target.get('status') != 'pending':
        flash('User not found or not pending.', 'error')
        return redirect(url_for('pending_approvals'))

    if target.get('institution_id') != iid:
        flash('Cross-institution rejection not allowed.', 'error')
        return redirect(url_for('pending_approvals'))

    if approver_role == 'hr_head' and target.get('approver_role') != 'hr_head':
        flash('This user is not awaiting your approval.', 'error')
        return redirect(url_for('pending_approvals'))
    if approver_role == 'dept_head':
        user_dept = get_user_department_id()
        if target.get('department_id') != user_dept or target.get('approver_role') != 'dept_head':
            flash('This user is not in your department.', 'error')
            return redirect(url_for('pending_approvals'))

    execute("""
        UPDATE users SET status='rejected', is_active=0,
            approved_by=%s, approved_at=%s, rejected_reason=%s
        WHERE id=%s
    """, (approver_id, datetime.now(), reason, user_id))

    log_audit('REJECT_USER', f"Rejected {target['email']}: {reason}")

    flash(f'❌ Rejected: {target["full_name"]} — Reason: {reason}', 'success')
    return redirect(url_for('pending_approvals'))



@app.route('/dashboard')
@login_required
def dashboard():
    # === STAFF REDIRECT GUARD ===
    if session.get('role') == 'staff_member':
        return redirect(url_for('my_profile'))
    # === END GUARD ===
    iid  = session.get('institution_id')
    uid = session.get('user_id')
    role = session.get('role')
    if role == 'super_admin':
        stats = query("""
            SELECT COUNT(*) as total,
                   SUM(churn_result='Yes') as churn_yes,
                   SUM(risk_level='CRITICAL') as critical
            FROM predictions
        """, one=True)
        recent = query("""
            SELECT p.*, u.full_name as created_by_name, i.short_name as inst_short
            FROM predictions p
            JOIN users u ON u.id=p.created_by
            JOIN institutions i ON i.id=p.institution_id
            ORDER BY p.created_at DESC LIMIT 8
        """)
        risk_dist = query("SELECT risk_level, COUNT(*) as cnt FROM predictions GROUP BY risk_level")
        dept_dist = query("""
            SELECT department,
                   SUM(churn_result='Yes') as churn_yes,
                   SUM(churn_result='No')  as churn_no
            FROM predictions GROUP BY department
        """)
    else:
        stats = query("""
            SELECT COUNT(*) as total,
                   SUM(churn_result='Yes') as churn_yes,
                   SUM(risk_level='CRITICAL') as critical
            FROM predictions WHERE institution_id=%s
        """, (iid,), one=True)
        recent = query("""
            SELECT p.*, u.full_name as created_by_name
            FROM predictions p
            JOIN users u ON u.id=p.created_by
            WHERE p.institution_id=%s
            ORDER BY p.created_at DESC LIMIT 8
        """, (iid,))
        risk_dist = query("SELECT risk_level, COUNT(*) as cnt FROM predictions WHERE institution_id=%s GROUP BY risk_level", (iid,))
        dept_dist = query("""
            SELECT department,
                   SUM(churn_result='Yes') as churn_yes,
                   SUM(churn_result='No')  as churn_no
            FROM predictions WHERE institution_id=%s GROUP BY department
        """, (iid,))
    if recent:
        scores = []
        for r in recent:
            score          = get_health_score(r)
            label, color   = get_health_label(score)
            r['health_score'] = score
            r['health_label'] = label
            r['health_color'] = color
            scores.append(score)
        avg_health_score = round(sum(scores) / len(scores))
    else:
        avg_health_score = 0
        # ULTRA 2: smart dashboard data
    pending_actions = get_pending_actions(uid, role, iid)
    quick_actions = get_quick_actions(role)
    recent_activity = get_recent_activity(iid, role)
    return render_template('dashboard.html', stats=stats, recent=recent,
                           risk_dist=risk_dist, dept_dist=dept_dist,
                           avg_health_score=avg_health_score, pending_actions=pending_actions, quick_actions=quick_actions, recent_activity=recent_activity)

@app.route('/predict', methods=['GET', 'POST'])
@login_required
def predict():
    # === V35_PREDICT_HOD_REDIRECT START ===
    # For HoD with an assessment_id, route to V3.5 enhanced review
    try:
        _v35_role = session.get('role')
        _v35_aid = request.args.get('assessment_id', type=int)
        if _v35_role == 'dept_head' and _v35_aid:
            return redirect(url_for('dept_performance', assessment_id=_v35_aid))
    except Exception:
        pass
    # === V35_PREDICT_HOD_REDIRECT END ===

    """ML churn prediction with Hub mode for HoD + 3 paths (assessment/existing/quick)."""
    
    pending_assessments_count = 0
    pending_assessments_list = []
    try:
        _iid = session.get('institution_id')
        _role = session.get('role')
        _uid = session.get('user_id')
        _where = ""
        _params = [_iid]
        if _role == 'dept_head':
            _drow = safe_query("SELECT department FROM users WHERE id=%s", (_uid,), one=True, default=None)
            if _drow and _drow.get('department'):
                _where = " AND u.department = %s"
                _params.append(_drow['department'])
        _q = "SELECT a.id, a.user_id, a.created_at, ROUND(a.overall_score, 2) AS overall_score, a.risk_level, u.full_name, u.email, u.department, u.employee_code, m.manager_recommendation FROM employee_self_assessments a JOIN users u ON u.id = a.user_id LEFT JOIN manager_360_inputs m ON m.assessment_id = a.id WHERE a.workflow_status = 'dept_reviewed' AND a.institution_id = %s" + _where + " ORDER BY a.id DESC LIMIT 20"
        pending_assessments_list = safe_query(_q, tuple(_params), default=[]) or []
        pending_assessments_count = len(pending_assessments_list)
    except Exception as _e:
        print(f"[predict] Pending fetch error: {_e}")
    
    # ═══ 🆕 HUB MODE: HoD/Manager/HR without params → show hub with 3 cards ═══
    _hub_eligible_roles = ('dept_head', 'hr_head', 'institution_manager', 'super_admin', 'hr_officer')
    is_hub_mode = (
        request.method == 'GET'
        and not request.args.get('assessment_id')
        and not request.args.get('mode')
        and session.get('role') in _hub_eligible_roles
    )
    if is_hub_mode:
        return render_template('predict_hub.html',
                               pending_assessments_count=pending_assessments_count,
                               pending_assessments_list=pending_assessments_list)
    # ═══ END HUB MODE ═══
    
    assessment_prefill = None
    assessment_id_param = request.args.get('assessment_id', type=int)
    if assessment_id_param:
        try:
            assess = safe_query("""
                SELECT a.*, u.id AS user_id, u.full_name, u.email, u.department,
                       u.employee_code, u.gender, u.marital_status, u.education_level,
                       u.job_level, u.distance_from_home_km, u.hire_date, 
                       u.years_since_last_promotion, u.institution_id AS emp_inst_id
                FROM employee_self_assessments a
                JOIN users u ON u.id = a.user_id
                WHERE a.id = %s
            """, (assessment_id_param,), one=True, default=None)
            
            if assess and assess.get('emp_inst_id') == session.get('institution_id'):
                mgr360 = safe_query("""
                    SELECT * FROM manager_360_inputs 
                    WHERE assessment_id=%s 
                    ORDER BY created_at DESC LIMIT 1
                """, (assessment_id_param,), one=True, default=None)
                
                tenure_years = 0
                if assess.get('hire_date'):
                    from datetime import date
                    try:
                        hd = assess['hire_date']
                        if hasattr(hd, 'year'):
                            tenure_years = max(0, date.today().year - hd.year)
                    except Exception:
                        pass
                
                emp_profile = safe_query(
                    "SELECT id, salary AS monthly_salary FROM employee_profiles WHERE email=%s LIMIT 1",
                    (assess.get('email'),), one=True, default=None
                )
                
                if not emp_profile:
                    try:
                        execute("""
                            INSERT INTO employee_profiles 
                              (institution_id, employee_code, full_name, email, 
                               department, job_category, date_of_employment, 
                               salary, age, is_active, created_at)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 1, NOW())
                        """, (
                            assess.get('emp_inst_id'),
                            assess.get('employee_code') or f"AUTO-{assess.get('user_id')}",
                            assess.get('full_name'),
                            assess.get('email'),
                            assess.get('department') or 'Computer Science',
                            'academic',
                            assess.get('hire_date'),
                            1500,
                            30,
                        ))
                        emp_profile = safe_query(
                            "SELECT id, salary AS monthly_salary FROM employee_profiles WHERE email=%s LIMIT 1",
                            (assess.get('email'),), one=True, default=None
                        )
                        if emp_profile:
                            print(f"[predict] Auto-created employee_profile id={emp_profile.get('id')} for {assess.get('email')}")
                    except Exception as ce:
                        print(f"[predict] Could not auto-create profile: {ce}")
                
                emp_profile = emp_profile or {}
                
                staff_overall = float(assess.get('overall_score') or 3)
                mgr_quality = int(mgr360.get('quality_of_work', 3)) if mgr360 else 3
                mgr_reliability = int(mgr360.get('reliability_score', 3)) if mgr360 else 3
                mgr_overtime = mgr360.get('visible_disengagement', 0) if mgr360 else 0
                
                job_sat_blended = round((staff_overall * 0.4) + (mgr_quality * 0.6), 1)
                
                assessment_prefill = {
                    'assessment_id': assessment_id_param,
                    'employee_profile_id': emp_profile.get('id') or '',
                    'employee_name': assess.get('full_name') or '',
                    'age': 30,
                    'salary': emp_profile.get('monthly_salary') or 1500,
                    'years': tenure_years,
                    'dept': assess.get('department') or 'Research & Development',
                    'job_sat': job_sat_blended,
                    'performance': mgr_quality,
                    'last_promo': int(assess.get('years_since_last_promotion') or 1),
                    'overtime': 'Yes' if mgr_overtime else 'No',
                    'distance': int(assess.get('distance_from_home_km') or 10),
                    'mgr_recommendation': mgr360.get('manager_recommendation') if mgr360 else None,
                    'staff_score': round(staff_overall, 2),
                    'risk_level': assess.get('risk_level') or 'medium',
                }
                
                print(f"[predict] Pre-filled from assessment {assessment_id_param}: job_sat={job_sat_blended}, performance={mgr_quality}")
        except Exception as e:
            print(f"[predict] Pre-fill error: {e}")
    

    result        = None
    churn_causes  = None
    error         = None
    form          = {}
    hr_recipients = []
    email_sent    = request.args.get('email_sent') == '1'
    iid = session.get('institution_id')

    # Phase 4: pre-fetch employee if ?employee_id= is in URL
    pre_emp = None
    pre_emp_id = request.args.get('employee_id', '').strip()
    if pre_emp_id.isdigit() and request.method == 'GET':
        pre_emp = query(
            "SELECT * FROM employee_profiles WHERE id=%s AND (institution_id=%s OR %s=1)",
            (int(pre_emp_id), iid or 0, 1 if session.get('role') == 'super_admin' else 0),
            one=True
        )
    uid = session.get('user_id')

    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')
    all_institutions = []
    if is_super_admin:
        all_institutions = query("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY name") or []
    selected_iid = iid
    if is_super_admin and request.method == 'POST':
        sel = request.form.get('target_institution_id', '').strip()
        if sel.isdigit():
            selected_iid = int(sel)
    if selected_iid and uid:
        hr_recipients = query(
            "SELECT full_name, email, role FROM users WHERE institution_id=%s AND role IN ('hr_head','institution_manager','hr_officer') AND is_active=1 AND id != %s",
            (selected_iid, uid)
        ) or []

    # For Super Admin: use the institution selected in the form (POST) or none (GET)
    if selected_iid and uid:
        hr_recipients = query(
            "SELECT full_name, email, role FROM users WHERE institution_id=%s AND role IN ('hr_head','institution_manager','hr_officer') AND is_active=1 AND id != %s",
            (selected_iid, uid)
        ) or []
    if request.method == 'POST':
        form = request.form.to_dict()
        # PHASE 2: extract performance ratings (all optional)
        emp_profile_id = form.get('employee_profile_id', '').strip()
        emp_profile_id = int(emp_profile_id) if emp_profile_id.isdigit() else None
        perf_ratings = {
            'teach_knowledge'        : form.get('teach_knowledge') or None,
            'teach_preparation'      : form.get('teach_preparation') or None,
            'teach_materials'        : form.get('teach_materials') or None,
            'teach_communication'    : form.get('teach_communication') or None,
            'teach_examination'      : form.get('teach_examination') or None,
            'teach_presentation'     : form.get('teach_presentation') or None,
            'research_publications'  : form.get('research_publications', 0) or 0,
            'research_projects'      : form.get('research_projects', 0) or 0,
            'research_memberships'   : form.get('research_memberships', 0) or 0,
            'research_affiliations'  : form.get('research_affiliations', 0) or 0,
            'personal_planning'      : form.get('personal_planning') or None,
            'personal_time'          : form.get('personal_time') or None,
            'personal_commitment'    : form.get('personal_commitment') or None,
            'personal_initiative'    : form.get('personal_initiative') or None,
            'community_associations' : form.get('community_associations', 0) or 0,
            'community_media'        : form.get('community_media', 0) or 0,
            'community_committees'   : form.get('community_committees', 0) or 0,
        }
        perf_scores = compute_performance_scores(perf_ratings)
        if is_super_admin and selected_iid:
            iid = selected_iid
        try:
            age         = int(form['age'])
            sal         = float(form['salary'])
            yrs         = int(form['years'])
            dept        = int(form['dept'])
            bal         = int(form['balance'])
            job_sat     = int(form['job_sat'])
            overtime    = int(form['overtime'])
            monthly_ot  = int(form['monthly_ot'])
            distance    = int(form['distance'])
            last_promo  = int(form['last_promo'])
            performance = int(form['performance'])
            emp_name    = form.get('employee_name', '').strip()
            # ── PHASE 2: Job Role + Performance fields ──
            job_category    = form.get('job_category', '').strip() or None
            job_subtype     = form.get('job_subtype', '').strip() or None
            tasks_assigned  = int(form.get('tasks_assigned', 0) or 0) or None
            tasks_completed = int(form.get('tasks_completed', 0) or 0) or None
            completion_rate = (tasks_completed / tasks_assigned * 100) if tasks_assigned else None
            certs_count     = int(form.get('certifications_count', 0) or 0)
            courses_count   = int(form.get('courses_completed', 0) or 0)
            training_hrs    = int(form.get('training_hours', 0) or 0)
            skills_score    = int(form.get('skills_score', 0) or 0) or None
            manager_notes   = form.get('manager_notes', '').strip() or None
        except (KeyError, ValueError) as e:
            error = f'Please fill all fields correctly. ({e})'
            # Get departments for dropdown
            _dept_inst = selected_iid if 'selected_iid' in dir() and selected_iid else iid
            available_departments = get_departments_for_institution(_dept_inst) if _dept_inst else []
            return render_template('index.html', error=error, form=form,
                                   result=None, hr_recipients=hr_recipients, email_sent=False,
                                   job_categories=JOB_CATEGORIES, all_institutions=all_institutions, is_super_admin=is_super_admin, dept_list=DEPT_LIST_UNIFIED, specific_roles=SPECIFIC_ROLES_UNIFIED, available_departments=available_departments, assessment_prefill=assessment_prefill, pending_assessments_count=pending_assessments_count, pending_assessments_list=pending_assessments_list)
        # ── V2: Build features using new encoder (16 features) ──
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
        features_scaled = scaler.transform(features)

        # ── PHASE 4: Run ensemble prediction (RF + Neural Network) ──
        ml_results = predict_ensemble(features_scaled)
        prob = ml_results['ensemble_prob']
        churn_result    = 'Yes' if prob >= 0.5 else 'No'
        risk, risk_icon = get_risk_level(prob)
        advice          = get_advice(risk)

        log.info(f"🧠 Ensemble: RF={ml_results['rf_prob']}, NN={ml_results['mlp_prob']}, Final={prob:.3f}, Agreement={ml_results['agreement']}")
        dept_name       = DEPT_LABELS.get(dept, '')
        ot_label        = 'Yes' if overtime == 1 else 'No'
        # ── V2: Use ensemble probability directly (no manual heuristics) ──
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
        advice = final_advice
        log_audit('ADD_PREDICTION', f"Employee: {emp_name or '—'} | Risk: {risk} | Result: {churn_result} | Prob: {round(prob*100,1)}%")


        if risk in ('HIGH', 'CRITICAL'):
            hr_heads = query(
                "SELECT id, email, full_name, recovery_email FROM users WHERE institution_id=%s AND role IN ('hr_head','institution_manager') AND is_active=1", (iid,)
            )
            for hh in hr_heads:
                # ── إشعار داخلي ──
                create_notification(
                    hh['id'], iid,
                    f"{'🔴 CRITICAL' if risk=='CRITICAL' else '🟠 HIGH'} Risk Alert",
                    f"{emp_name or 'An employee'} flagged as {risk} risk ({round(prob*100,1)}%)"
                )
            # ── إيميل تلقائي ──
            inst    = query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True)
            creator = query("SELECT full_name FROM users WHERE id=%s", (uid,), one=True)
            recipients = [hh.get('recovery_email') or hh.get('email') for hh in hr_heads if hh.get('recovery_email') or hh.get('email')]
            if recipients:
                send_prediction_email(
                    recipients,
                    {
                        'employee_name'     : emp_name or '—',
                        'department'        : dept_name,
                        'age'               : age,
                        'salary'            : sal,
                        'overtime'          : ot_label,
                        'performance_rating': performance,
                        'churn_result'      : churn_result,
                        'probability'       : round(prob * 100, 1),
                        'risk_level'        : risk,
                        'advice'            : advice,
                    },
                    inst['name']         if inst    else 'ChurnSense',
                    creator['full_name'] if creator else 'HR Team'
                )




        # ── Build employee data for cause analysis ──



        try:



            emp_data_for_analysis = {



                'age':                   age,



                'salary':                sal,



                'years':                 yrs,



                'work_life_balance':     bal,



                'job_satisfaction':      job_sat,



                'overtime':              'Yes' if overtime == 1 else 'No',



                'monthly_overtime':      monthly_ot,



                'distance_from_home':    distance,



                'last_promotion_years':  last_promo,



                'performance_rating':    performance,



            }



            # Add V2 fields if they exist (Phase 2 additions)



            for k in ('completion_rate','certs_count','courses_count','training_hrs'):



                if k in dir():



                    mapped = {



                        'completion_rate':'task_completion_rate',



                        'certs_count':'certifications_count',



                        'courses_count':'courses_completed',



                        'training_hrs':'training_hours',



                    }[k]



                    emp_data_for_analysis[mapped] = locals().get(k)



            churn_causes = analyze_churn_causes(emp_data_for_analysis, iid)



        except Exception as _ce:



            log.warning(f"Cause analysis failed: {_ce}")



            churn_causes = None





        # PHASE 2: save performance review if any data was provided





        try:





            if perf_scores.get('has_data') or emp_profile_id:





                execute('''INSERT INTO performance_reviews





                    (institution_id, employee_profile_id, created_by,





                     teach_knowledge, teach_preparation, teach_materials,





                     teach_communication, teach_examination, teach_presentation,





                     research_publications, research_projects, research_memberships, research_affiliations,





                     personal_planning, personal_time, personal_commitment, personal_initiative,





                     community_associations, community_media, community_committees,





                     teaching_score, research_score, personal_score, community_score,





                     composite_score, performance_level)





                    VALUES (%s,%s,%s,  %s,%s,%s,%s,%s,%s,  %s,%s,%s,%s,  %s,%s,%s,%s,  %s,%s,%s,  %s,%s,%s,%s,  %s,%s)''',





                    (iid, emp_profile_id, uid,





                     perf_ratings.get('teach_knowledge'), perf_ratings.get('teach_preparation'),





                     perf_ratings.get('teach_materials'), perf_ratings.get('teach_communication'),





                     perf_ratings.get('teach_examination'), perf_ratings.get('teach_presentation'),





                     int(perf_ratings.get('research_publications', 0) or 0),





                     int(perf_ratings.get('research_projects', 0) or 0),





                     int(perf_ratings.get('research_memberships', 0) or 0),





                     int(perf_ratings.get('research_affiliations', 0) or 0),





                     perf_ratings.get('personal_planning'), perf_ratings.get('personal_time'),





                     perf_ratings.get('personal_commitment'), perf_ratings.get('personal_initiative'),





                     int(perf_ratings.get('community_associations', 0) or 0),





                     int(perf_ratings.get('community_media', 0) or 0),





                     int(perf_ratings.get('community_committees', 0) or 0),





                     perf_scores['teaching_score'], perf_scores['research_score'],





                     perf_scores['personal_score'], perf_scores['community_score'],





                     perf_scores['composite_score'], perf_scores['performance_level']))





        except Exception as _pe:





            log.warning(f'performance_reviews save failed: {_pe}')







        result = {
            'result'     : churn_result,
            'probability': round(prob*100, 1),
            'risk'       : risk,
            'risk_icon'  : risk_icon,
            'advice'     : advice,
            'dept_name'  : dept_name,
            'form'       : form,
        }
    return render_template('index.html', result=result, error=error, form=form,
                           hr_recipients=hr_recipients, email_sent=email_sent, job_categories=JOB_CATEGORIES, churn_causes=churn_causes, all_institutions=all_institutions, is_super_admin=is_super_admin, dept_list=DEPT_LIST_UNIFIED, specific_roles=SPECIFIC_ROLES_UNIFIED, pre_emp=pre_emp, assessment_prefill=assessment_prefill, pending_assessments_count=pending_assessments_count, pending_assessments_list=pending_assessments_list)

@app.route('/send-notification', methods=['POST'])
@login_required
def send_notification_email():
    recipients  = request.form.getlist('recipients')
    emp_name    = request.form.get('emp_name', 'Employee')
    probability = request.form.get('pred_probability', '0')
    pred_result = request.form.get('pred_result', 'No')
    risk        = request.form.get('pred_risk', 'LOW')
    advice      = request.form.get('pred_advice', '')
    dept        = request.form.get('pred_dept', '')
    age         = request.form.get('pred_age', '—')
    salary      = request.form.get('pred_salary', '—')
    overtime    = request.form.get('pred_overtime', '—')
    performance = request.form.get('pred_performance', '—')
    iid         = session.get('institution_id')
    uid         = session.get('user_id')
    if not recipients:
        return redirect(url_for('predict'))
    inst    = query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True)
    creator = query("SELECT full_name FROM users WHERE id=%s", (uid,), one=True)
    send_prediction_email(
        recipients,
        {
            'employee_name'     : emp_name,
            'department'        : dept,
            'age'               : age,
            'salary'            : salary,
            'overtime'          : overtime,
            'performance_rating': performance,
            'churn_result'      : pred_result,
            'probability'       : float(probability),
            'risk_level'        : risk,
            'advice'            : advice,
        },
        inst['name'] if inst else '',
        creator['full_name'] if creator else ''
    )
    return redirect(url_for('predict') + '?email_sent=1')

@app.route('/history')
@login_required
def history():
    iid    = session.get('institution_id')
    role   = session.get('role')
    search = request.args.get('search', '')
    risk   = request.args.get('risk', '')
    result = request.args.get('result', '')
    method = request.args.get('method', '')
    conditions = []
    args       = []
    if role != 'super_admin':
        conditions.append('p.institution_id=%s')
        args.append(iid)
    if search:
        conditions.append('p.employee_name LIKE %s')
        args.append(f'%{search}%')
    if risk:
        conditions.append('p.risk_level=%s')
        args.append(risk)
    if result:
        conditions.append('p.churn_result=%s')
        args.append(result)
    if method:
        conditions.append('p.prediction_method=%s')
        args.append(method)
    where = ('WHERE ' + ' AND '.join(conditions)) if conditions else ''
    # PERMISSION SCOPE — Smart filtering by role
    # • super_admin: sees all predictions across institutions
    # • hr_head/hr_officer/manager: sees institution's predictions
    # • dept_head: sees ONLY their department's predictions
    # • staff_member: sees ONLY their own predictions
    iid = session.get('institution_id')
    uid = session.get('user_id')

    if role == 'super_admin':
        rows = query(f"""
            SELECT p.*, u.full_name as created_by_name, i.short_name as inst_short
            FROM predictions p
            JOIN users u ON u.id=p.created_by
            JOIN institutions i ON i.id=p.institution_id
            {where} ORDER BY p.created_at DESC LIMIT 100
        """, args)
    elif role == 'dept_head':
        # Dept Head sees ONLY predictions for their department
        user_dept_id = get_user_department_id()
        if user_dept_id:
            scope_clause = 'p.institution_id=%s AND p.department_id=%s'
            scope_args = [iid, user_dept_id]
            # Merge with filter conditions
            if conditions:
                full_where = 'WHERE ' + scope_clause + ' AND ' + ' AND '.join(conditions)
            else:
                full_where = 'WHERE ' + scope_clause
            rows = query(f"""
                SELECT p.*, u.full_name as created_by_name
                FROM predictions p
                JOIN users u ON u.id=p.created_by
                {full_where} ORDER BY p.created_at DESC LIMIT 100
            """, scope_args + args)
        else:
            rows = []
    elif role == 'staff_member':
        # Staff sees only their own predictions
        scope_clause = 'p.institution_id=%s AND p.employee_profile_id IN (SELECT id FROM employee_profiles WHERE linked_user_id=%s)'
        scope_args = [iid, uid]
        if conditions:
            full_where = 'WHERE ' + scope_clause + ' AND ' + ' AND '.join(conditions)
        else:
            full_where = 'WHERE ' + scope_clause
        rows = query(f"""
            SELECT p.*, u.full_name as created_by_name
            FROM predictions p
            JOIN users u ON u.id=p.created_by
            {full_where} ORDER BY p.created_at DESC LIMIT 100
        """, scope_args + args)
    else:
        # HR Head / HR Officer / Manager — see all institution predictions
        scope_clause = 'p.institution_id=%s'
        scope_args = [iid]
        if conditions:
            full_where = 'WHERE ' + scope_clause + ' AND ' + ' AND '.join(conditions)
        else:
            full_where = 'WHERE ' + scope_clause
        rows = query(f"""
            SELECT p.*, u.full_name as created_by_name
            FROM predictions p
            JOIN users u ON u.id=p.created_by
            {full_where} ORDER BY p.created_at DESC LIMIT 100
        """, scope_args + args)
    if rows:
        for r in rows:
            score          = get_health_score(r)
            label, color   = get_health_label(score)
            r['health_score'] = score
            r['health_label'] = label
            r['health_color'] = color
    return render_template('history.html', rows=rows)

@app.route('/history/export')
@login_required
def export_csv():
    import csv
    iid  = session.get('institution_id')
    role = session.get('role')
    if role == 'super_admin':
        rows = query("""
            SELECT p.*, u.full_name as created_by_name, i.name as institution_name
            FROM predictions p JOIN users u ON u.id=p.created_by
            JOIN institutions i ON i.id=p.institution_id ORDER BY p.created_at DESC
        """)
    else:
        rows = query("""
            SELECT p.*, u.full_name as created_by_name
            FROM predictions p JOIN users u ON u.id=p.created_by
            WHERE p.institution_id=%s ORDER BY p.created_at DESC
        """, (iid,))
    output = io.StringIO()
    writer = csv.writer(output)
    if rows:
        writer.writerow(rows[0].keys())
        writer.writerows([r.values() for r in rows])
    output.seek(0)
    return send_file(io.BytesIO(output.getvalue().encode()), mimetype='text/csv',
                     as_attachment=True, download_name='churnsense_predictions.csv')

@app.route('/notifications/read/<int:nid>', methods=['POST'])
@login_required
def mark_read(nid):
    execute("UPDATE notifications SET is_read=1 WHERE id=%s AND user_id=%s", (nid, session['user_id']))
    return jsonify({'ok': True})

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user    = current_user()
    error   = None
    success = None
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'update_profile':
            full_name  = request.form.get('full_name', '').strip()
            department = request.form.get('department', '').strip()
            execute("UPDATE users SET full_name=%s, department=%s WHERE id=%s", (full_name, department, user['id']))
            session['full_name'] = full_name
            log_audit('UPDATE_PROFILE', f"Updated profile: {full_name}")
            success = 'Profile updated successfully.'
        elif action == 'update_recovery':
            recovery_email = request.form.get('recovery_email', '').strip().lower() or None
            if recovery_email:
                if recovery_email == user['email']:
                    error = 'Recovery email must be different from your login email.'
                else:
                    taken, msg = is_email_taken(recovery_email, exclude_user_id=user['id'], check_recovery=True)
                    if taken:
                        error = f'⚠️ {msg}'
            if not error:
                execute("UPDATE users SET recovery_email=%s WHERE id=%s", (recovery_email, user['id']))
                existing_mgr = query("SELECT id FROM institution_managers WHERE user_id=%s", (user['id'],), one=True)
                if existing_mgr:
                    execute("UPDATE institution_managers SET recovery_email=%s WHERE user_id=%s", (recovery_email, user['id']))
                existing_head = query("SELECT id FROM hr_heads WHERE user_id=%s", (user['id'],), one=True)
                if existing_head:
                    execute("UPDATE hr_heads SET recovery_email=%s WHERE user_id=%s", (recovery_email, user['id']))
                log_audit('UPDATE_RECOVERY_EMAIL', 'Recovery email updated')
                success = 'Recovery email saved successfully.'
        elif action == 'change_password':
            old_pw  = request.form.get('old_password', '')
            new_pw  = request.form.get('new_password', '')
            new_pw2 = request.form.get('new_password2', '')
            if not check_password_hash(user['password_hash'], old_pw):
                error = 'Current password is incorrect.'
            elif len(new_pw) < 8:
                error = 'New password must be at least 8 characters.'
            elif new_pw != new_pw2:
                error = 'New passwords do not match.'
            else:
                execute("UPDATE users SET password_hash=%s WHERE id=%s", (generate_password_hash(new_pw), user['id']))
                log_audit('CHANGE_PASSWORD', 'Password changed')
                success = 'Password changed successfully.'
        user = current_user()

    # ── جلب كود التسجيل المستخدم (للـ hr_employee فقط) ──
    used_code = None
    if user and user.get('role') == 'hr_officer':
        reg_req = query(
            "SELECT invitation_token FROM registration_requests WHERE email=%s AND status='approved' ORDER BY created_at DESC LIMIT 1",
            (user['email'],), one=True
        )
        if reg_req and reg_req.get('invitation_token'):
            used_code = reg_req['invitation_token']

    return render_template('profile.html', user=user, error=error, success=success, used_code=used_code)

@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload_csv():
    # Audit Fix A: Restrict bulk upload to authorized roles
    user_role = session.get('role', '')
    allowed = ('hr_head', 'institution_manager', 'super_admin')
    if user_role not in allowed:
        flash(f'Only HR Head, Manager, or Super Admin can bulk upload. Your role: {user_role}', 'error')
        return redirect(url_for('predict'))
    import csv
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

                                # Use V2 encoder (16 features) - V2 models are loaded at startup
                                try:
                                    features = encode_v2_input(
                                        age, sal, yrs,
                                        DEPT_LABELS.get(dept, 'Hr'),
                                        bal, job_sat,
                                        ot_label,
                                        monthly_ot, distance, last_promo, performance,
                                        job_category,
                                        completion_rate if completion_rate > 0 else 100.0,
                                        certs_count, courses_count, training_hrs,
                                    )
                                except (NameError, Exception) as enc_err:
                                    # Fallback to V1 if V2 encoder fails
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
    return render_template('upload.html', results=results, error=error, success=success, error_rows=error_rows, all_institutions=all_institutions, is_super_admin=is_super_admin)

@app.route('/upload/template')
@login_required
def download_template():
    import csv
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['employee_name','age','salary','years','department','overtime',
                     'work_life_balance','job_satisfaction','monthly_overtime',
                     'distance_from_home','last_promotion_years','performance_rating'])
    writer.writerow(['John Smith',35,8500,5,'IT','No',3,3,0,10,2,3])
    writer.writerow(['Sara Ahmed',28,6000,2,'HR','Yes',2,2,15,25,4,2])
    output.seek(0)
    return send_file(io.BytesIO(output.getvalue().encode()), mimetype='text/csv',
                     as_attachment=True, download_name='churnsense_template.csv')

@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    """Universal Settings page - all users get account settings; super_admin also gets SMTP"""
    uid = session.get('user_id')
    role = session.get('role')
    is_admin = (role == 'super_admin')
    
    error = None
    success = None
    
    # Load current user info
    user = safe_query("SELECT id, full_name, email, phone, recovery_email, role, employee_code, department FROM users WHERE id=%s", (uid,), one=True, default={})
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        # ─── Change Password (all users) ───
        if action == 'change_password':
            from werkzeug.security import check_password_hash, generate_password_hash
            current_pw = request.form.get('current_password', '')
            new_pw = request.form.get('new_password', '')
            confirm_pw = request.form.get('confirm_password', '')
            
            if not current_pw or not new_pw or not confirm_pw:
                error = 'All password fields are required.'
            elif new_pw != confirm_pw:
                error = 'New passwords do not match.'
            elif len(new_pw) < 8:
                error = 'New password must be at least 8 characters.'
            else:
                # Verify current password
                row = safe_query("SELECT password_hash FROM users WHERE id=%s", (uid,), one=True, default={})
                if not row or not check_password_hash(row.get('password_hash', ''), current_pw):
                    error = 'Current password is incorrect.'
                else:
                    execute("UPDATE users SET password_hash=%s WHERE id=%s", (generate_password_hash(new_pw), uid))
                    success = '🔑 Password changed successfully.'
        
        # ─── Update Account Info (all users) ───
        elif action == 'update_account':
            full_name = request.form.get('full_name', '').strip()
            phone = request.form.get('phone', '').strip() or None
            recovery_email = request.form.get('recovery_email', '').strip() or None
            
            if not full_name:
                error = 'Name is required.'
            else:
                try:
                    execute("UPDATE users SET full_name=%s, phone=%s, recovery_email=%s WHERE id=%s",
                            (full_name, phone, recovery_email, uid))
                except Exception:
                    try:
                        execute("UPDATE users SET full_name=%s, phone=%s WHERE id=%s", (full_name, phone, uid))
                    except Exception:
                        execute("UPDATE users SET full_name=%s WHERE id=%s", (full_name, uid))
                session['full_name'] = full_name
                success = '✅ Account info updated.'
        
        # ─── SMTP Settings (super_admin only) ───
        elif action == 'save_smtp' and is_admin:
            try:
                import email_service as es
                es.SMTP_HOST = request.form.get('smtp_host', '').strip()
                es.SMTP_PORT = int(request.form.get('smtp_port', 587))
                es.SMTP_USER = request.form.get('smtp_user', '').strip()
                es.SMTP_PASS = request.form.get('smtp_pass', '').strip()
                try:
                    log_audit('UPDATE_SMTP', 'SMTP settings updated')
                except Exception:
                    pass
                success = '📧 SMTP settings saved.'
            except Exception as e:
                error = f'SMTP error: {e}'
        
        elif action == 'test_email' and is_admin:
            try:
                import email_service as es
                test_to = request.form.get('test_to', '').strip() or session.get('email')
                es.send_email(test_to, 'ChurnSense Test', 'Test from ChurnSense Settings page.', 'Test from ChurnSense Settings page.')
                success = f'📨 Test email sent to {test_to}.'
            except Exception as e:
                error = f'Email error: {e}'
        
        # Refresh user after any update
        user = safe_query("SELECT id, full_name, email, phone, recovery_email, role, employee_code, department FROM users WHERE id=%s", (uid,), one=True, default={})
    
    # SMTP config for admin
    smtp_config = {}
    if is_admin:
        try:
            import email_service as es
            smtp_config = {
                'host': getattr(es, 'SMTP_HOST', ''),
                'port': getattr(es, 'SMTP_PORT', 587),
                'user': getattr(es, 'SMTP_USER', ''),
                'pass_set': bool(getattr(es, 'SMTP_PASS', ''))
            }
        except Exception:
            pass
    
    return render_template('settings.html', user=user, is_admin=is_admin, 
                          smtp_config=smtp_config, error=error, success=success)


@app.route('/admin/users')
@login_required
def admin_users():
    role = session.get('role')
    iid  = session.get('institution_id')
    if role not in ('super_admin', 'institution_manager', 'hr_head', 'dept_head'):
        # Allow hr_officer with manage_users permission
        if not (role == 'hr_officer' and can_user_do('manage_users')):
            return redirect(url_for('dashboard'))
    # Dept Head can only invite staff_member in their own department
    if role == 'dept_head':
        user_role = 'staff_member'
        inst_id = iid
    if role == 'super_admin':
        super_admins = query("""
            SELECT u.*, i.short_name as inst_short FROM users u
            LEFT JOIN institutions i ON i.id=u.institution_id
            WHERE u.role='super_admin' ORDER BY u.created_at DESC
        """)
        managers = query("""
            SELECT u.*, i.short_name as inst_short, i.name as inst_name FROM users u
            LEFT JOIN institutions i ON i.id=u.institution_id
            WHERE u.role='institution_manager' ORDER BY u.created_at DESC
        """)
        hr_heads = query("""
            SELECT u.*, i.short_name as inst_short, i.name as inst_name FROM users u
            LEFT JOIN institutions i ON i.id=u.institution_id
            WHERE u.role='hr_head' ORDER BY u.created_at DESC
        """)
        hr_officers = query("""
            SELECT u.*, i.short_name as inst_short, i.name as inst_name FROM users u
            LEFT JOIN institutions i ON i.id=u.institution_id
            WHERE u.role='hr_officer' ORDER BY u.created_at DESC
        """)
        institutions = query("SELECT * FROM institutions ORDER BY name")
    elif role == 'institution_manager':
        super_admins = []
        managers = query("""
            SELECT u.*, i.short_name as inst_short, i.name as inst_name FROM users u
            LEFT JOIN institutions i ON i.id=u.institution_id
            WHERE u.role='institution_manager' AND u.institution_id=%s ORDER BY u.created_at DESC
        """, (iid,))
        hr_heads = query("""
            SELECT u.*, i.short_name as inst_short, i.name as inst_name FROM users u
            LEFT JOIN institutions i ON i.id=u.institution_id
            WHERE u.role='hr_head' AND u.institution_id=%s ORDER BY u.created_at DESC
        """, (iid,))
        hr_officers = query("""
            SELECT u.*, i.short_name as inst_short, i.name as inst_name FROM users u
            LEFT JOIN institutions i ON i.id=u.institution_id
            WHERE u.role='hr_officer' AND u.institution_id=%s ORDER BY u.created_at DESC
        """, (iid,))
        institutions = query("SELECT * FROM institutions WHERE id=%s", (iid,))
    else:
        super_admins = []
        managers     = []
        hr_heads     = []
        hr_officers = query("""
            SELECT u.*, i.short_name as inst_short, i.name as inst_name FROM users u
            LEFT JOIN institutions i ON i.id=u.institution_id
            WHERE u.role='hr_officer' AND u.institution_id=%s ORDER BY u.created_at DESC
        """, (iid,))
        institutions = query("SELECT * FROM institutions WHERE id=%s", (iid,))
    # Get departments for invitation form dropdowns
    _user_inst = iid
    if session.get('role') == 'super_admin':
        if institutions and len(institutions) > 0:
            _user_inst = institutions[0]['id']
    available_departments = get_departments_for_institution(_user_inst) if _user_inst else []
    return render_template('admin_users.html', super_admins=super_admins, managers=managers,
        hr_heads=hr_heads, hr_officers=hr_officers, institutions=institutions, available_departments=available_departments, hr_officer_types=HR_OFFICER_TYPES)

# ══════════════════════════════════════════════
#  ADD USER — ✅ Invitation System
# ══════════════════════════════════════════════
@app.route('/admin/users/add', methods=['POST'])
@login_required
def admin_add_user():
    from datetime import datetime, timedelta
    role           = session.get('role')
    iid            = session.get('institution_id')
    uid            = session.get('user_id')
    full_name      = request.form.get('full_name', '').strip()
    email          = request.form.get('email', '').strip().lower()
    user_role      = request.form.get('role', 'hr_officer')
    department     = request.form.get('department', '').strip()
    inst_id        = request.form.get('institution_id', iid)

    if role not in ('super_admin', 'institution_manager', 'hr_head', 'dept_head'):
        # Allow hr_officer with manage_users permission
        if not (role == 'hr_officer' and can_user_do('manage_users')):
            return redirect(url_for('dashboard'))
    # Dept Head can only invite staff_member in their own department
    if role == 'dept_head':
        user_role = 'staff_member'
        inst_id = iid
    if role == 'hr_head':
        user_role = 'hr_officer'
        inst_id   = iid
    if role != 'super_admin':
        inst_id = iid

    # ── فحص الإيميل ──
    taken, msg = is_email_taken(email)
    if taken:
        return redirect(url_for('admin_users') + f'?error={msg}')

    # ── فحص دعوة موجودة مسبقاً ──
    existing_inv = query("SELECT id FROM invitations WHERE email=%s AND used=0", (email,), one=True)
    if existing_inv:
        return redirect(url_for('admin_users') + '?error=An invitation was already sent to this email.')

    # ── أنشئ الدعوة ──
    token      = secrets.token_urlsafe(32)
    expires_at = datetime.now() + timedelta(hours=48)
    gen_code = generate_invitation_code()
    job_title = request.form.get('job_title', '').strip() or None
    hr_officer_type_val = request.form.get('hr_officer_type') if user_role == 'hr_officer' else None
    execute(
        "INSERT INTO invitations "
        "(email, full_name, role, institution_id, department, job_title, token, "
        "generation_code, invited_by, expires_at, hr_officer_type) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (email, full_name, user_role, inst_id, department, job_title, token, 
         gen_code, uid, expires_at, hr_officer_type_val)
    )

    # ── أرسل إيميل الدعوة ──
    invite_url  = url_for('accept_invite', token=token, _external=True)
    inst        = query("SELECT name FROM institutions WHERE id=%s", (inst_id,), one=True)
    inviter     = query("SELECT full_name FROM users WHERE id=%s", (uid,), one=True)
    inst_name   = inst['name']         if inst    else 'ChurnSense'
    inviter_name = inviter['full_name'] if inviter else 'Admin'

    send_invitation_email(email, full_name, user_role, inst_name, invite_url, inviter_name)
    log_audit('ADD_USER', f"Invitation sent to: {full_name} ({email}) as {user_role}")
    return redirect(url_for('admin_users') + '?success=Invitation sent successfully!')

@app.route('/admin/users/toggle/<int:uid>', methods=['POST'])
@login_required
def toggle_user(uid):
    target = query("SELECT full_name, is_active FROM users WHERE id=%s", (uid,), one=True)
    execute("UPDATE users SET is_active = NOT is_active WHERE id=%s", (uid,))
    if target:
        status = 'deactivated' if target['is_active'] else 'activated'
        log_audit('TOGGLE_USER', f"{status.capitalize()} user: {target['full_name']}")
    return redirect(url_for('admin_users'))

@app.route('/admin/institutions')
@login_required
def admin_institutions():
    if session.get('role') != 'super_admin':
        return redirect(url_for('dashboard'))
    insts = query("""
        SELECT i.*, COUNT(u.id) as user_count FROM institutions i
        LEFT JOIN users u ON u.institution_id=i.id
        GROUP BY i.id ORDER BY i.name
    """)
    return render_template('admin_institutions.html', institutions=insts)

@app.route('/admin/institutions/add', methods=['POST'])
@login_required
def admin_add_institution():
    if session.get('role') != 'super_admin':
        return redirect(url_for('dashboard'))
    name       = request.form.get('name', '').strip()
    short_name = request.form.get('short_name', '').strip().upper()
    execute("INSERT INTO institutions (name, short_name) VALUES (%s,%s)", (name, short_name))
    log_audit('ADD_INSTITUTION', f"Added institution: {name} ({short_name})")
    return redirect(url_for('admin_institutions'))

@app.route('/admin/institutions/toggle/<int:iid>', methods=['POST'])
@login_required
def admin_toggle_institution(iid):
    if session.get('role') != 'super_admin':
        return redirect(url_for('dashboard'))
    inst = query("SELECT name, is_active FROM institutions WHERE id=%s", (iid,), one=True)
    execute("UPDATE institutions SET is_active = NOT is_active WHERE id=%s", (iid,))
    if inst:
        status = 'deactivated' if inst['is_active'] else 'activated'
        log_audit('TOGGLE_INSTITUTION', f"{status.capitalize()} institution: {inst['name']}")
    return redirect(url_for('admin_institutions'))

@app.route('/predictions/delete/<int:pred_id>', methods=['POST'])
@login_required
def delete_prediction(pred_id):
    role = session.get('role')
    iid  = session.get('institution_id')
    uid  = session.get('user_id')
    pred = query("SELECT * FROM predictions WHERE id=%s", (pred_id,), one=True)
    if not pred:
        return redirect(url_for('history'))
    if role == 'super_admin':
        execute("DELETE FROM predictions WHERE id=%s", (pred_id,))
        log_audit('DELETE_PREDICTION', f"Deleted prediction #{pred_id} for {pred.get('employee_name','—')}")
    elif role in ('institution_manager', 'hr_head') and pred['institution_id'] == iid:
        execute("DELETE FROM predictions WHERE id=%s", (pred_id,))
        log_audit('DELETE_PREDICTION', f"Deleted prediction #{pred_id} for {pred.get('employee_name','—')}")
    elif role == 'hr_officer' and pred['created_by'] == uid:
        execute("DELETE FROM predictions WHERE id=%s", (pred_id,))
        log_audit('DELETE_PREDICTION', f"Deleted prediction #{pred_id} for {pred.get('employee_name','—')}")
    return redirect(url_for('history'))

@app.route('/predictions/edit/<int:pred_id>', methods=['GET', 'POST'])
@login_required
def edit_prediction(pred_id):
    role = session.get('role')
    iid  = session.get('institution_id')
    uid  = session.get('user_id')
    pred = query("SELECT * FROM predictions WHERE id=%s", (pred_id,), one=True)
    if not pred:
        return redirect(url_for('history'))
    can_edit = (
        role == 'super_admin' or
        (role in ('institution_manager', 'hr_head') and pred['institution_id'] == iid) or
        (role == 'hr_officer' and pred['created_by'] == uid) or
        (role == 'dept_head' and pred['institution_id'] == iid and pred.get('created_by') == uid)
    )
    if not can_edit:
        return redirect(url_for('history'))
    # V40_MODEAWARE: Detect prediction method to choose template
    method = pred.get('prediction_method') or 'quick_view'
    
    if request.method == 'POST':
        notes    = request.form.get('notes', '')
        emp_name = request.form.get('employee_name', '').strip()
        
        # V40_MODEAWARE: For smart_fusion, also save audit_decision and audit_reason
        if method == 'smart_fusion':
            audit_decision = request.form.get('audit_decision', 'pending')
            audit_reason   = request.form.get('audit_reason', '').strip()
            execute(
                "UPDATE predictions SET notes=%s, employee_name=%s, audit_decision=%s, audit_reason=%s, audited_by=%s, audited_at=NOW() WHERE id=%s",
                (notes, emp_name, audit_decision, audit_reason, uid, pred_id)
            )
            log_audit('EDIT_SMART_PREDICTION', f"Audited #{pred_id} ({emp_name or '—'}) -> {audit_decision}")
        else:
            execute("UPDATE predictions SET notes=%s, employee_name=%s WHERE id=%s", (notes, emp_name, pred_id))
            log_audit('EDIT_PREDICTION', f"Edited prediction #{pred_id} for {emp_name or '—'}")
        return redirect(url_for('history'))
    
    health_score               = get_health_score(pred)
    health_label, health_color = get_health_label(health_score)
    action_plan                = get_action_plan(pred.get('risk_level', 'LOW'))
    
    # V40_MODEAWARE: Smart fusion shows triangulation data
    if method == 'smart_fusion':
        # Try to find related assessment & triangulation data
        assessment = None
        hod_review = None
        staff_perf = None
        discrepancy = None
        
        # Match by employee_profile_id + recent assessment
        if pred.get('employee_profile_id'):
            assessment = query(
                """SELECT a.*, u.full_name AS staff_name, u.department AS staff_dept
                   FROM employee_self_assessments a JOIN users u ON u.id=a.user_id
                   WHERE a.user_id=%s ORDER BY a.id DESC LIMIT 1""",
                (pred['employee_profile_id'],), one=True
            )
            if assessment:
                aid = assessment['id']
                hod_review  = query("SELECT * FROM manager_performance_review WHERE assessment_id=%s", (aid,), one=True)
                staff_perf  = query("SELECT * FROM employee_performance_self WHERE assessment_id=%s", (aid,), one=True)
                discrepancy = query("SELECT * FROM prediction_discrepancy_metrics WHERE assessment_id=%s", (aid,), one=True)
        
        return render_template('edit_prediction_smart.html',
            pred=pred, health_score=health_score,
            health_label=health_label, health_color=health_color, action_plan=action_plan,
            assessment=assessment, hod_review=hod_review, staff_perf=staff_perf, discrepancy=discrepancy,
        )
    
    return render_template('edit_prediction.html',
        pred=pred, health_score=health_score,
        health_label=health_label, health_color=health_color, action_plan=action_plan,
    )

@app.route('/predictions/pdf/<int:pred_id>')
@login_required
def prediction_pdf(pred_id):
    role = session.get('role')
    iid  = session.get('institution_id')
    uid  = session.get('user_id')
    pred = query("SELECT * FROM predictions WHERE id=%s", (pred_id,), one=True)
    if not pred:
        return redirect(url_for('history'))
    can_view = (
        role == 'super_admin' or
        (role in ('institution_manager', 'hr_head') and pred['institution_id'] == iid) or
        (role == 'hr_officer' and pred['created_by'] == uid) or
        (role == 'dept_head' and pred['institution_id'] == iid)
    )
    if not can_view:
        return redirect(url_for('history'))
    inst    = query("SELECT name FROM institutions WHERE id=%s", (pred['institution_id'],), one=True)
    creator = query("SELECT full_name FROM users WHERE id=%s", (pred['created_by'],), one=True)
    
    # V40_MODEAWARE: Choose PDF generator based on prediction_method
    method = pred.get('prediction_method') or 'quick_view'
    
    if method == 'smart_fusion':
        # Gather triangulation data for the smart fusion PDF
        assessment = None
        hod_review = None
        hod_parallel = None
        staff_perf = None
        discrepancy = None
        
        if pred.get('employee_profile_id'):
            assessment = query(
                """SELECT a.*, u.full_name AS staff_name, u.department AS staff_dept
                   FROM employee_self_assessments a JOIN users u ON u.id=a.user_id
                   WHERE a.user_id=%s ORDER BY a.id DESC LIMIT 1""",
                (pred['employee_profile_id'],), one=True
            )
            if assessment:
                aid = assessment['id']
                hod_review   = query("SELECT * FROM manager_performance_review WHERE assessment_id=%s", (aid,), one=True)
                hod_parallel = query("SELECT * FROM hod_parallel_assessment WHERE assessment_id=%s", (aid,), one=True)
                staff_perf   = query("SELECT * FROM employee_performance_self WHERE assessment_id=%s", (aid,), one=True)
                discrepancy  = query("SELECT * FROM prediction_discrepancy_metrics WHERE assessment_id=%s", (aid,), one=True)
        
        from pdf_report import generate_smart_fusion_pdf
        pdf_bytes = generate_smart_fusion_pdf(
            pred,
            inst['name']         if inst    else 'ChurnSense',
            creator['full_name'] if creator else 'HR Team',
            assessment=assessment, hod_review=hod_review, hod_parallel=hod_parallel,
            staff_perf=staff_perf, discrepancy=discrepancy,
        )
    else:
        from pdf_report import generate_prediction_pdf
        pdf_bytes = generate_prediction_pdf(
            pred,
            inst['name']         if inst    else 'ChurnSense',
            creator['full_name'] if creator else 'HR Team'
        )
    emp_name = (pred.get('employee_name') or 'report').replace(' ', '_')
    log_audit('EXPORT_PDF', f"Exported PDF for prediction #{pred_id} — {pred.get('employee_name','—')}")
    return send_file(io.BytesIO(pdf_bytes), mimetype='application/pdf',
                     as_attachment=True, download_name=f'ChurnSense_{emp_name}_{pred_id}.pdf')

@app.route('/predictions/pdf-bulk', methods=['POST'])
@login_required
def prediction_pdf_bulk():
    from pdf_report import generate_bulk_pdf
    role = session.get('role')
    iid  = session.get('institution_id')
    uid  = session.get('user_id')
    selected_ids = request.form.getlist('selected_ids')
    mode         = request.form.get('mode', 'selected')
    if mode == 'all' or not selected_ids:
        if role == 'super_admin':
            preds = query("""
                SELECT p.*, u.full_name as created_by_name, i.name as inst_name
                FROM predictions p JOIN users u ON u.id=p.created_by
                JOIN institutions i ON i.id=p.institution_id ORDER BY p.created_at DESC
            """)
        else:
            preds = query("""
                SELECT p.*, u.full_name as created_by_name
                FROM predictions p JOIN users u ON u.id=p.created_by
                WHERE p.institution_id=%s ORDER BY p.created_at DESC
            """, (iid,))
        filters_label = 'All Predictions'
    else:
        ids_placeholder = ','.join(['%s'] * len(selected_ids))
        if role == 'super_admin':
            preds = query(f"""
                SELECT p.*, u.full_name as created_by_name, i.name as inst_name
                FROM predictions p JOIN users u ON u.id=p.created_by
                JOIN institutions i ON i.id=p.institution_id
                WHERE p.id IN ({ids_placeholder}) ORDER BY p.created_at DESC
            """, selected_ids)
        elif role == 'hr_officer':
            preds = query(f"""
                SELECT p.*, u.full_name as created_by_name
                FROM predictions p JOIN users u ON u.id=p.created_by
                WHERE p.id IN ({ids_placeholder}) AND p.institution_id=%s AND p.created_by=%s
                ORDER BY p.created_at DESC
            """, selected_ids + [iid, uid])
        else:
            preds = query(f"""
                SELECT p.*, u.full_name as created_by_name
                FROM predictions p JOIN users u ON u.id=p.created_by
                WHERE p.id IN ({ids_placeholder}) AND p.institution_id=%s
                ORDER BY p.created_at DESC
            """, selected_ids + [iid])
        filters_label = f'Selected {len(selected_ids)} Predictions'
    if not preds:
        return redirect(url_for('history'))
    inst    = query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True)
    creator = query("SELECT full_name FROM users WHERE id=%s", (uid,), one=True)
    pdf_bytes = generate_bulk_pdf(
        preds,
        inst['name']         if inst    else 'ChurnSense',
        creator['full_name'] if creator else 'HR Team',
        filters_label
    )
    log_audit('EXPORT_BULK_PDF', f"Exported bulk PDF: {filters_label} ({len(preds)} records)")
    return send_file(io.BytesIO(pdf_bytes), mimetype='application/pdf',
                     as_attachment=True, download_name=f'ChurnSense_Bulk_{len(preds)}_predictions.pdf')

@app.route('/users/delete/<int:uid>', methods=['POST'])
@login_required
def delete_user(uid):
    role = session.get('role')
    iid  = session.get('institution_id')
    if uid == session.get('user_id'):
        return redirect(url_for('admin_users'))
    target = query("SELECT * FROM users WHERE id=%s", (uid,), one=True)
    if not target:
        return redirect(url_for('admin_users'))
    if role == 'super_admin' or (role in ('institution_manager', 'hr_head') and target['institution_id'] == iid):
        # Clean up ALL related records so the email can be re-used
        target_email = target.get('email', '').lower().strip()
        target_emp_id = target.get('employee_id')

        execute("DELETE FROM notifications       WHERE user_id=%s", (uid,))
        execute("DELETE FROM audit_logs          WHERE user_id=%s", (uid,))
        execute("DELETE FROM user_sessions       WHERE user_id=%s", (uid,))
        execute("DELETE FROM password_resets     WHERE user_id=%s", (uid,))
        execute("DELETE FROM institution_managers WHERE user_id=%s", (uid,))
        execute("DELETE FROM hr_heads            WHERE user_id=%s", (uid,))

        # ── NEW: clean orphan records that prevent re-registration ──
        execute("DELETE FROM otp_codes               WHERE user_id=%s OR email=%s", (uid, target_email))
        execute("DELETE FROM messages                WHERE sender_id=%s OR receiver_id=%s", (uid, uid))
        execute("DELETE FROM secret_codes            WHERE created_by=%s", (uid,))
        execute("DELETE FROM personal_secret_codes   WHERE email=%s OR created_by=%s", (target_email, uid))
        execute("DELETE FROM registration_requests   WHERE email=%s", (target_email,))
        if target_emp_id:
            execute("DELETE FROM registration_requests WHERE employee_id=%s", (target_emp_id,))
        execute("DELETE FROM institution_managers WHERE email=%s", (target_email,))
        execute("DELETE FROM hr_heads            WHERE email=%s", (target_email,))

        execute("DELETE FROM users               WHERE id=%s",      (uid,))
        log_audit('DELETE_USER', f"Deleted user + cleaned orphan records: {target['full_name']} ({target['email']})")
    return redirect(url_for('admin_users'))

@app.route('/users/edit/<int:uid>', methods=['GET', 'POST'])
@login_required
def edit_user(uid):
    role   = session.get('role')
    iid    = session.get('institution_id')
    target = query("SELECT * FROM users WHERE id=%s", (uid,), one=True)
    if not target:
        return redirect(url_for('admin_users'))
    if role not in ('super_admin', 'institution_manager', 'hr_head', 'dept_head'):
        # Allow hr_officer with manage_users permission
        if not (role == 'hr_officer' and can_user_do('manage_users')):
            return redirect(url_for('dashboard'))
    # Dept Head can only invite staff_member in their own department
    if role == 'dept_head':
        user_role = 'staff_member'
        inst_id = iid
    error = None
    if request.method == 'POST':
        full_name      = request.form.get('full_name', '').strip()
        department     = request.form.get('department', '').strip()
        new_role       = request.form.get('role', target['role'])
        is_active      = 1 if request.form.get('is_active') else 0
        recovery_email = request.form.get('recovery_email', '').strip().lower() or None
        if recovery_email:
            if recovery_email == target['email']:
                error = 'Recovery email must be different from login email.'
            else:
                taken, msg = is_email_taken(recovery_email, exclude_user_id=uid, check_recovery=True)
                if taken:
                    error = f'⚠️ {msg}'
        if not error:
            execute(
                "UPDATE users SET full_name=%s, department=%s, role=%s, is_active=%s, recovery_email=%s WHERE id=%s",
                (full_name, department, new_role, is_active, recovery_email, uid)
            )
            existing_mgr = query("SELECT id FROM institution_managers WHERE user_id=%s", (uid,), one=True)
            if existing_mgr:
                execute("UPDATE institution_managers SET full_name=%s, recovery_email=%s WHERE user_id=%s", (full_name, recovery_email, uid))
            existing_head = query("SELECT id FROM hr_heads WHERE user_id=%s", (uid,), one=True)
            if existing_head:
                execute("UPDATE hr_heads SET full_name=%s, recovery_email=%s WHERE user_id=%s", (full_name, recovery_email, uid))
            log_audit('EDIT_USER', f"Edited user: {full_name} | Role: {new_role} | Active: {bool(is_active)}")
            return redirect(url_for('admin_users'))
    institutions = query("SELECT * FROM institutions ORDER BY name")
    return render_template('edit_user.html', user=target, institutions=institutions, error=error)

@app.route('/institutions/delete/<int:iid>', methods=['POST'])
@login_required
def delete_institution(iid):
    if session.get('role') != 'super_admin':
        return redirect(url_for('dashboard'))
    inst = query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True)
    execute("DELETE FROM institutions WHERE id=%s", (iid,))
    if inst:
        log_audit('DELETE_INSTITUTION', f"Deleted institution: {inst['name']}")
    return redirect(url_for('admin_institutions'))

@app.route('/institutions/edit/<int:iid>', methods=['GET', 'POST'])
@login_required
def edit_institution(iid):
    if session.get('role') != 'super_admin':
        return redirect(url_for('dashboard'))
    inst = query("SELECT * FROM institutions WHERE id=%s", (iid,), one=True)
    if not inst:
        return redirect(url_for('admin_institutions'))
    if request.method == 'POST':
        name       = request.form.get('name', '').strip()
        short_name = request.form.get('short_name', '').strip().upper()
        is_active  = 1 if request.form.get('is_active') else 0
        execute(
            "UPDATE institutions SET name=%s, short_name=%s, is_active=%s WHERE id=%s",
            (name, short_name, is_active, iid)
        )
        log_audit('EDIT_INSTITUTION', f"Edited institution: {name} ({short_name})")
        return redirect(url_for('admin_institutions'))
    return render_template('edit_institution.html', inst=inst)

@app.route('/audit-log')
@login_required
def audit_log():
    role = session.get('role')
    iid  = session.get('institution_id')
    if role not in ('super_admin', 'institution_manager', 'hr_head', 'dept_head'):
        # Allow hr_officer with manage_users permission
        if not (role == 'hr_officer' and can_user_do('manage_users')):
            return redirect(url_for('dashboard'))
    # Dept Head can only invite staff_member in their own department
    if role == 'dept_head':
        user_role = 'staff_member'
        inst_id = iid
    search = request.args.get('search', '')
    action = request.args.get('action', '')
    conditions = []
    args       = []
    if role == 'institution_manager':
        conditions.append('a.institution_id=%s')
        args.append(iid)
    elif role == 'hr_head':
        conditions.append('a.institution_id=%s')
        args.append(iid)
        conditions.append("""a.action IN (
            'LOGIN','LOGOUT',
            'ADD_PREDICTION','DELETE_PREDICTION','EDIT_PREDICTION',
            'BULK_UPLOAD','EXPORT_PDF','EXPORT_BULK_PDF'
        )""")
    if search:
        conditions.append('(u.full_name LIKE %s OR a.detail LIKE %s)')
        args += [f'%{search}%', f'%{search}%']
    if action:
        conditions.append('a.action=%s')
        args.append(action)
    where = ('WHERE ' + ' AND '.join(conditions)) if conditions else ''
    logs = query(f"""
        SELECT a.*, u.full_name as user_name, u.role as user_role,
               i.short_name as inst_short
        FROM audit_logs a
        LEFT JOIN users u ON u.id=a.user_id
        LEFT JOIN institutions i ON i.id=a.institution_id
        {where} ORDER BY a.created_at DESC LIMIT 200
    """, args)
    if role == 'hr_head':
        actions = query("""
            SELECT DISTINCT action FROM audit_logs
            WHERE action IN ('LOGIN','LOGOUT','ADD_PREDICTION','DELETE_PREDICTION',
                             'EDIT_PREDICTION','BULK_UPLOAD','EXPORT_PDF','EXPORT_BULK_PDF')
            ORDER BY action
        """)
    elif role == 'institution_manager':
        actions = query("SELECT DISTINCT action FROM audit_logs WHERE institution_id=%s ORDER BY action", (iid,))
    else:
        actions = query("SELECT DISTINCT action FROM audit_logs ORDER BY action")
    return render_template('audit_log.html', logs=logs, actions=actions, role=role)

@app.route('/analytics')
@login_required
def analytics():
    iid  = session.get('institution_id')
    role = session.get('role')
    where_inst = '' if role == 'super_admin' else 'WHERE p.institution_id=%s'
    args       = [] if role == 'super_admin' else [iid]
    monthly_trend = query(f"""
        SELECT DATE_FORMAT(created_at, '%%Y-%%m') as month,
               COUNT(*) as total, SUM(churn_result='Yes') as churn_yes,
               SUM(churn_result='No') as churn_no
        FROM predictions p {where_inst}
        GROUP BY DATE_FORMAT(created_at, '%%Y-%%m') ORDER BY month DESC LIMIT 12
    """, args)
    monthly_trend = list(reversed(monthly_trend)) if monthly_trend else []
    dept_churn = query(f"""
        SELECT department, COUNT(*) as total,
               SUM(churn_result='Yes') as churn_yes,
               ROUND(SUM(churn_result='Yes') / COUNT(*) * 100, 1) as churn_rate
        FROM predictions p {where_inst}
        GROUP BY department ORDER BY churn_rate DESC
    """, args)
    risk_trend = query(f"""
        SELECT DATE_FORMAT(created_at, '%%Y-%%m') as month,
               SUM(risk_level='LOW') as low, SUM(risk_level='MEDIUM') as medium,
               SUM(risk_level='HIGH') as high, SUM(risk_level='CRITICAL') as critical
        FROM predictions p {where_inst}
        GROUP BY DATE_FORMAT(created_at, '%%Y-%%m') ORDER BY month DESC LIMIT 12
    """, args)
    risk_trend = list(reversed(risk_trend)) if risk_trend else []
    health_trend_raw = query(f"""
        SELECT DATE_FORMAT(created_at, '%%Y-%%m') as month,
               AVG(job_satisfaction) as avg_sat, AVG(work_life_balance) as avg_bal,
               AVG(performance_rating) as avg_perf, AVG(probability) as avg_prob
        FROM predictions p {where_inst}
        GROUP BY DATE_FORMAT(created_at, '%%Y-%%m') ORDER BY month DESC LIMIT 12
    """, args)
    health_trend_raw = list(reversed(health_trend_raw)) if health_trend_raw else []
    health_trend = []
    for row in health_trend_raw:
        try:
            sat   = ((float(row['avg_sat'])  - 1) / 3) * 100
            bal   = ((float(row['avg_bal'])  - 1) / 3) * 100
            perf  = ((float(row['avg_perf']) - 1) / 3) * 100
            stab  = 100 - float(row['avg_prob'])
            score = round((sat + bal + perf + stab) / 4)
            health_trend.append({'month': row['month'], 'score': max(0, min(100, score))})
        except:
            health_trend.append({'month': row['month'], 'score': 0})
    summary = query(f"""
        SELECT COUNT(*) as total, SUM(churn_result='Yes') as total_churn,
               ROUND(SUM(churn_result='Yes') / COUNT(*) * 100, 1) as churn_rate,
               SUM(risk_level='CRITICAL') as critical_count
        FROM predictions p {where_inst}
    """, args, one=True)
    return render_template('analytics.html',
        monthly_trend=monthly_trend, dept_churn=dept_churn,
        risk_trend=risk_trend, health_trend=health_trend, summary=summary,
    )

@app.errorhandler(404)
def not_found(e):
    return redirect(url_for('home'))

@app.errorhandler(500)
def server_error(e):
    return redirect(url_for('home'))

import random


def generate_otp():
    return str(random.randint(100000, 999999))



@app.route('/verify-otp/resend', methods=['POST'])
def resend_otp():
    from datetime import datetime, timedelta

    from email_service import send_otp_email
    if 'otp_user_id' not in session:
        return redirect(url_for('login'))
    user = get_user_by_id(session['otp_user_id'])
    if not user:
        return redirect(url_for('login'))
    code       = generate_otp()
    expires_at = datetime.now() + timedelta(minutes=10)
    execute("UPDATE otp_codes SET used=1 WHERE user_id=%s AND purpose='login'", (user['id'],))
    execute(
        "INSERT INTO otp_codes (user_id, email, code, purpose, expires_at) VALUES (%s,%s,%s,'login',%s)",
        (user['id'], user.get('recovery_email') or user['email'], code, expires_at)
    )
    send_otp_email(user.get('recovery_email') or user['email'], user['full_name'], code, 'login')
    # DISABLED FOR TESTING: return redirect(url_for('dashboard'))  # 2FA DISABLED FOR TESTING

# ══════════════════════════════════════════════
#  PENDING APPROVALS — HR Head Dashboard
# ══════════════════════════════════════════════
@app.route('/admin/registrations')
@login_required
def pending_registrations():
    role = session.get('role')
    iid  = session.get('institution_id')
    if role not in ('super_admin', 'institution_manager', 'hr_head', 'dept_head'):
        # Allow hr_officer with manage_users permission
        if not (role == 'hr_officer' and can_user_do('manage_users')):
            return redirect(url_for('dashboard'))
    # Dept Head can only invite staff_member in their own department
    if role == 'dept_head':
        user_role = 'staff_member'
        inst_id = iid
    if role == 'super_admin':
        pending  = query("SELECT r.*, i.name as inst_name FROM registration_requests r LEFT JOIN institutions i ON i.id=r.institution_id WHERE r.status='pending' AND r.otp_verified=1 ORDER BY r.created_at DESC")
        approved = query("SELECT r.*, i.name as inst_name FROM registration_requests r LEFT JOIN institutions i ON i.id=r.institution_id WHERE r.status='approved' ORDER BY r.created_at DESC LIMIT 50")
        rejected = query("SELECT r.*, i.name as inst_name FROM registration_requests r LEFT JOIN institutions i ON i.id=r.institution_id WHERE r.status='rejected' ORDER BY r.created_at DESC LIMIT 50")
    else:
        pending  = query("SELECT r.*, i.name as inst_name FROM registration_requests r LEFT JOIN institutions i ON i.id=r.institution_id WHERE r.status='pending' AND r.otp_verified=1 AND r.institution_id=%s ORDER BY r.created_at DESC", (iid,))
        approved = query("SELECT r.*, i.name as inst_name FROM registration_requests r LEFT JOIN institutions i ON i.id=r.institution_id WHERE r.status='approved' AND r.institution_id=%s ORDER BY r.created_at DESC LIMIT 50", (iid,))
        rejected = query("SELECT r.*, i.name as inst_name FROM registration_requests r LEFT JOIN institutions i ON i.id=r.institution_id WHERE r.status='rejected' AND r.institution_id=%s ORDER BY r.created_at DESC LIMIT 50", (iid,))
    return render_template('pending_registrations.html',
        pending=pending, approved=approved, rejected=rejected)


@app.route('/university/<short_code>')
def university_portal(short_code):
    inst = query("""
        SELECT i.*, d.staff_domain, d.student_domain, d.separation_type
        FROM institutions i
        LEFT JOIN institution_domains d ON d.institution_id = i.id
        WHERE i.short_code = %s OR i.short_name = %s
        AND i.is_active = 1
    """, (short_code, short_code), one=True)

    if not inst:
        return redirect(url_for('home'))

    announcements = query("""
        SELECT * FROM university_announcements
        WHERE institution_id = %s AND is_active = 1
        ORDER BY created_at DESC LIMIT 5
    """, (inst['id'],))

    # ── فحص لو في Smart Join Link نشط ──
    join_link = query("""
        SELECT * FROM join_links
        WHERE institution_id = %s AND is_active = 1
        AND expires_at > NOW()
        ORDER BY created_at DESC LIMIT 1
    """, (inst['id'],), one=True)

    return render_template('university_portal.html',
        inst=inst,
        announcements=announcements,
        join_link=join_link
    )



@app.route('/register/employee/<short_code>', methods=['GET', 'POST'])
def employee_register(short_code):
    from datetime import datetime
    inst = query("""
        SELECT i.*, d.staff_domain, d.student_domain, d.separation_type
        FROM institutions i
        LEFT JOIN institution_domains d ON d.institution_id = i.id
        WHERE (i.short_code = %s OR i.short_name = %s)
        AND i.is_active = 1
    """, (short_code, short_code), one=True)

    if not inst:
        return redirect(url_for('institutions_page'))

    error   = None
    success = None

    if request.method == 'POST':
        full_name    = request.form.get('full_name', '').strip()
        email        = request.form.get('email', '').strip().lower()
        employee_id  = request.form.get('employee_id', '').strip().upper()
        department   = request.form.get('department', '').strip()
        password     = request.form.get('password', '')
        password2    = request.form.get('password2', '')
        secret_code  = request.form.get('secret_code', '').strip()

        # ── فحص الحقول الفارغة ──
        if not all([full_name, email, employee_id, password]):
            error = 'All fields are required.'

        elif len(password) < 8:
            error = 'Password must be at least 8 characters.'

        elif password != password2:
            error = 'Passwords do not match.'

        # ── فحص Employee ID ──
        elif not _re.match(r'^[A-Z0-9\-]+$', employee_id):
            error = 'Employee ID can only contain letters, numbers, and dashes.'

        else:
            # ── فحص تكرار الإيميل ──
            existing_user = get_user_by_email(email)
            if existing_user and existing_user.get('is_active'):
                error = 'This email is already registered. Please sign in.'
            elif existing_user and not existing_user.get('is_active'):
                error = 'Your account is inactive. Please contact your HR Head to reactivate your account.'

            # ── فحص تكرار Employee ID ──
            elif query("SELECT id FROM users WHERE employee_id=%s", (employee_id,), one=True):
                error = f'Employee ID "{employee_id}" is already registered.'

            elif query("SELECT id FROM registration_requests WHERE employee_id=%s AND status != 'rejected'", (employee_id,), one=True):
                error = f'Employee ID "{employee_id}" already has a pending registration.'

            # ── فحص Domain الإيميل ──
            elif '@' not in email or email.split('@')[1].lower() != (inst.get('staff_domain') or '').lower():
                domain = email.split('@')[1] if '@' in email else 'unknown'
                error = f'Email domain "@{domain}" does not match this institution. Please use your official work email @{inst.get("staff_domain", "")}.'

            # ── فحص Student Email ──
            elif detect_user_type(email, inst['id']) == 'student':
                error = 'Student emails are not permitted. Please use your official staff email.'

            # ── فحص Secret Code — شخصي أولاً ثم عام ──
            else:
                # ── خطوة 1: فحص لو الكود المُدخل كود شخصي ──
                personal_code_record = None
                if secret_code:
                    personal_code_record = query("""
                        SELECT * FROM personal_secret_codes
                        WHERE code=%s AND email=%s AND institution_id=%s
                        AND used=0 AND revoked=0 AND expires_at > NOW()
                    """, (secret_code, email, inst['id']), one=True)

                # ── خطوة 2: لو ما في كود مُدخل — جلب الكود العام التلقائي ──
                # ── فحص لو هذا الإيميل سبق واستخدم كود ──
                already_used = query(
                    "SELECT code FROM secret_codes WHERE used_by_email=%s AND institution_id=%s",
                    (email, inst['id']), one=True
                )
                if already_used:
                    error = 'This email has already completed registration. Contact your HR Head to re-register.'

                if not error and not secret_code:
                    auto_code = query("""
                        SELECT code FROM secret_codes
                        WHERE institution_id=%s
                        AND is_active=1
                        AND expires_at > NOW()
                        AND use_count < max_uses
                        ORDER BY created_at DESC LIMIT 1
                    """, (inst['id'],), one=True)
                    if auto_code:
                        secret_code = auto_code['code']
                    else:
                        error = 'No active secret code found. Please contact your HR Head.'

                if not error:
                    # ── خطوة 3: تحقق من الكود ──
                    if personal_code_record:
                        # ✅ كود شخصي صحيح — يُستخدم مرة واحدة فقط
                        code_valid, code_msg = True, "Valid personal code"
                    else:
                        # ── تحقق من الكود العام ──
                        code_valid, code_msg = validate_secret_code(secret_code, inst['id'])
                        # ── لو بدأ بـ P- يعني كود شخصي بإيميل غلط ──
                        if not code_valid and secret_code.startswith('P-'):
                            code_msg = 'This personal code is not valid for your email. Use the code sent to YOUR email only.'
                    if not code_valid:
                        error = code_msg
                    else:
                        # ── كل شي صح — ارسل Pool Code على Email ──
                        from datetime import timedelta

                        import email_service as es

                        phone_number = request.form.get('phone_number', '').strip()

                        # ── لو كود شخصي — سجّل استخدامه الآن (pre-mark) ──
                        is_personal_code = personal_code_record is not None
                        if is_personal_code:
                            execute(
                                "UPDATE personal_secret_codes SET used=1, used_at=NOW() WHERE id=%s",
                                (personal_code_record['id'],)
                            )

                        # ── احفظ Pool Code في otp_codes للتحقق لاحقاً ──
                        expires_at = datetime.now() + timedelta(minutes=30)
                        execute("DELETE FROM otp_codes WHERE email=%s AND purpose='sms_registration'", (email,))
                        execute(
                            "INSERT INTO otp_codes (user_id, email, code, purpose, expires_at) VALUES (%s,%s,%s,'sms_registration',%s)",
                            (0, email, secret_code, expires_at)
                        )

                        # ── احفظ بيانات التسجيل في session ──
                        session['reg_data'] = {
                            'full_name'        : full_name,
                            'email'            : email,
                            'employee_id'      : employee_id,
                            'department'       : department,
                            'password'         : generate_password_hash(password),
                            'institution_id'   : inst['id'],
                            'short_code'       : short_code,
                            'secret_code'      : secret_code,
                            'is_personal_code' : is_personal_code,
                            'phone_number'     : phone_number,
                        }

                        # ── أرسل Pool Code على Email ──
                        inst_name = inst.get('name', 'ChurnSense')
                        es.send_pool_code_email(email, full_name, secret_code, inst_name)
                        logging.info(f"Pool code sent via Email to {email}")

                        return redirect(url_for('verify_sms_registration'))

    # ── توليد Employee ID تلقائي ──
    auto_emp_id = generate_employee_id(inst.get('short_code') or inst.get('short_name'))

    return render_template('employee_register.html',
        inst=inst,
        auto_emp_id=auto_emp_id,
        error=error,
        success=success
    )


# ══════════════════════════════════════════════
#  VERIFY SMS REGISTRATION CODE (Pool Code via SMS)
# ══════════════════════════════════════════════
@app.route('/register/verify-sms', methods=['GET', 'POST'])
def verify_sms_registration():
    from datetime import datetime
    reg_data = session.get('reg_data')
    if not reg_data:
        return redirect(url_for('institutions_page'))

    error   = None
    success = None
    phone   = reg_data.get('phone_number', '')

    if request.method == 'POST':
        action = request.form.get('action', 'verify')

        if action == 'resend':
            # ── إعادة إرسال الكود على Email ──
            from datetime import timedelta

            import email_service as es
            expires_at = datetime.now() + timedelta(minutes=30)
            execute("DELETE FROM otp_codes WHERE email=%s AND purpose='sms_registration'", (reg_data['email'],))
            execute(
                "INSERT INTO otp_codes (user_id, email, code, purpose, expires_at) VALUES (%s,%s,%s,'sms_registration',%s)",
                (0, reg_data['email'], reg_data['secret_code'], expires_at)
            )
            inst = query("SELECT name FROM institutions WHERE id=%s", (reg_data['institution_id'],), one=True)
            inst_name = inst['name'] if inst else 'ChurnSense'
            es.send_pool_code_email(reg_data['email'], reg_data['full_name'], reg_data['secret_code'], inst_name)
            success = 'Verification code resent to your email.'

        else:
            entered = request.form.get('sms_code', '').strip().upper()
            otp_rec = query(
                "SELECT * FROM otp_codes WHERE email=%s AND purpose='sms_registration' AND used=0 ORDER BY created_at DESC LIMIT 1",
                (reg_data['email'],), one=True
            )
            if not otp_rec:
                error = 'Invalid or expired code. Please request a new one.'
            elif otp_rec['expires_at'] < datetime.now():
                error = 'Code has expired. Please request a new one.'
            elif otp_rec['code'].upper() != entered:
                error = 'Incorrect code. Please check your SMS.'
            else:
                # ── SMS Code صحيح ✅ ──
                execute("UPDATE otp_codes SET used=1 WHERE id=%s", (otp_rec['id'],))
                session['reg_data']['sms_verified'] = True
                logging.info(f"SMS registration code verified for {reg_data['email']}")
                return redirect(url_for('verify_registration_otp'))

    # ── Mask email ──
    email = reg_data.get('email', '')
    if '@' in email:
        parts = email.split('@')
        name  = parts[0]
        masked_email = name[:2] + '*' * max(2, len(name)-2) + '@' + parts[1]
    else:
        masked_email = email

    return render_template('verify_sms_registration.html',
        masked_email = masked_email,
        full_name    = reg_data.get('full_name', ''),
        error        = error,
        success      = success
    )


# ══════════════════════════════════════════════
#  VERIFY REGISTRATION OTP
# ══════════════════════════════════════════════
@app.route('/register/verify-otp', methods=['GET', 'POST'])
def verify_registration_otp():
    from datetime import datetime
    reg_data = session.get('reg_data')
    if not reg_data:
        return redirect(url_for('institutions_page'))

    error   = None
    success = None

    if request.method == 'POST':
        action = request.form.get('action', 'verify')

        if action == 'resend':
            import random
            from datetime import timedelta

            import email_service as es
            otp_code   = str(random.randint(100000, 999999))
            expires_at = datetime.now() + timedelta(minutes=5)
            execute("DELETE FROM otp_codes WHERE email=%s AND purpose='registration'", (reg_data['email'],))
            execute(
                "INSERT INTO otp_codes (user_id, email, code, purpose, expires_at) VALUES (%s,%s,%s,'registration',%s)",
                (0, reg_data['email'], otp_code, expires_at)
            )
            es.send_otp_email(reg_data['email'], otp_code, reg_data['full_name'])
            success = 'A new code has been sent to your email.'

        else:
            entered = request.form.get('otp_code', '').strip()
            otp_rec = query(
                "SELECT * FROM otp_codes WHERE email=%s AND purpose='registration' AND used=0 ORDER BY created_at DESC LIMIT 1",
                (reg_data['email'],), one=True
            )
            if not otp_rec:
                error = 'Invalid or expired code.'
            elif otp_rec['expires_at'] < datetime.now():
                error = 'Code has expired. Please request a new one.'
            elif otp_rec['code'] != entered:
                error = 'Incorrect code. Please check your email.'
            else:
                # ── OTP صحيح — نطبّق Auto-Approval Engine ──
                execute("UPDATE otp_codes SET used=1 WHERE id=%s", (otp_rec['id'],))

                sc_valid, _ = validate_secret_code(reg_data['secret_code'], reg_data['institution_id'])
                decision, reason = auto_approve_decision(
                    reg_data['email'],
                    reg_data['institution_id'],
                    sc_valid, True
                )

                if decision == 'rejected':
                    session.pop('reg_data', None)
                    return render_template('registration_result.html',
                        status='rejected', reason=reason
                    )

                # ── أضف للـ registration_requests ──
                existing = query("SELECT id FROM registration_requests WHERE email=%s", (reg_data['email'],), one=True)
                if not existing:
                    req_id = execute(
                        """INSERT INTO registration_requests
                        (full_name, email, employee_id, password_hash, institution_id,
                         department, invitation_token, status, otp_verified)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,1)""",
                        (reg_data['full_name'], reg_data['email'],
                         reg_data['employee_id'], reg_data['password'],
                         reg_data['institution_id'], reg_data.get('department',''),
                         reg_data.get('secret_code',''), decision)
                    )

                # ── تحديث use_count + used_by_email + used_at للكود المستخدم ──
                used_code = reg_data.get('secret_code', '')
                if used_code and not reg_data.get('is_personal_code'):
                    execute(
                        """UPDATE secret_codes
                        SET use_count = use_count + 1,
                            used_by_email = %s,
                            used_at = NOW()
                        WHERE code=%s AND institution_id=%s""",
                        (reg_data['email'], used_code, reg_data['institution_id'])
                    )
                    # ── لو الكود وصل الحد الأقصى (max_uses=1) — عطّله تلقائياً ──
                    execute("""
                        UPDATE secret_codes SET is_active=0
                        WHERE code=%s AND institution_id=%s AND use_count >= max_uses
                    """, (used_code, reg_data['institution_id']))

                # ── لو approved — أضف للـ users مباشرة ──
                if decision == 'approved':
                    execute(
                        """INSERT INTO users
                        (institution_id, full_name, email, password_hash,
                         role, department, employee_id, is_active, phone_number)
                        VALUES (%s,%s,%s,%s,'hr_officer',%s,%s,1,%s)""",
                        (reg_data['institution_id'], reg_data['full_name'],
                         reg_data['email'], reg_data['password'],
                         reg_data.get('department',''), reg_data['employee_id'],
                         reg_data.get('phone_number','') or None)
                    )
                    # ── Save to hr_officers role table ──
                    _new_emp = get_user_by_email(reg_data['email'])
                    if _new_emp:
                        sync_role_table(
                            _new_emp['id'], reg_data['institution_id'],
                            reg_data['full_name'], reg_data['email'],
                            'hr_officer', reg_data.get('department','')
                        )
                    # ── حدّث registration_requests بـ reviewed_at ──
                    execute(
                        "UPDATE registration_requests SET reviewed_at=NOW() WHERE email=%s",
                        (reg_data['email'],)
                    )
                    # ── أرسل إيميل موافقة للموظف ──
                    import email_service as _es
                    _inst = query("SELECT name FROM institutions WHERE id=%s", (reg_data['institution_id'],), one=True)
                    _es.send_approval_email(
                        reg_data['email'], reg_data['full_name'],
                        _inst['name'] if _inst else 'ChurnSense'
                    )
                    # ── أرسل إشعار للـ HR Head ──
                    hr_heads = query(
                        "SELECT id FROM users WHERE institution_id=%s AND role='hr_head' AND is_active=1",
                        (reg_data['institution_id'],)
                    )
                    for hh in hr_heads:
                        create_notification(
                            hh['id'], reg_data['institution_id'],
                            '✅ New Employee Auto-Approved',
                            f"{reg_data['full_name']} (ID: {reg_data['employee_id']}) registered & auto-approved."
                        )

                elif decision == 'pending':
                    # ── أرسل إشعار للـ HR Head ──
                    hr_heads = query(
                        "SELECT id FROM users WHERE institution_id=%s AND role='hr_head' AND is_active=1",
                        (reg_data['institution_id'],)
                    )
                    for hh in hr_heads:
                        create_notification(
                            hh['id'], reg_data['institution_id'],
                            '⏳ New Registration Request',
                            f"{reg_data['full_name']} (ID: {reg_data['employee_id']}) is awaiting approval."
                        )

                session.pop('reg_data', None)
                return render_template('registration_result.html',
                    status=decision, reason=reason,
                    full_name=reg_data['full_name']
                )

    # ── Mask email ──
    email = reg_data['email']
    parts = email.split('@')
    name  = parts[0]
    masked = name[:2] + '*' * max(2, len(name)-2) + '@' + parts[1]

    return render_template('verify_otp_registration.html',
        masked_email=masked,
        full_name=reg_data['full_name'],
        error=error,
        success=success
    )


@app.route('/api/gen-employee-id/<short_code>')
def api_gen_employee_id(short_code):
    emp_id = generate_employee_id(short_code)
    return jsonify({'employee_id': emp_id})


# ══════════════════════════════════════════════
#  SECRET CODE MANAGEMENT
# ══════════════════════════════════════════════
@app.route('/hr/secret-codes')
@login_required
def hr_secret_codes():
    role = session.get('role')
    iid  = session.get('institution_id')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    if role == 'super_admin':
        codes = query("""
            SELECT sc.*, i.name as inst_name, u.full_name as created_by_name
            FROM secret_codes sc
            LEFT JOIN institutions i ON i.id = sc.institution_id
            LEFT JOIN users u ON u.id = sc.created_by
            ORDER BY sc.created_at DESC
        """)
    else:
        codes = query("""
            SELECT sc.*, i.name as inst_name, u.full_name as created_by_name
            FROM secret_codes sc
            LEFT JOIN institutions i ON i.id = sc.institution_id
            LEFT JOIN users u ON u.id = sc.created_by
            WHERE sc.institution_id = %s
            ORDER BY sc.created_at DESC
        """, (iid,))

    inst = query("SELECT * FROM institutions WHERE id=%s", (iid,), one=True) if iid else None

    # جلب الأكواد الشخصية
    if role == 'super_admin':
        personal_codes = query("""
            SELECT pc.*, i.name as inst_name, u.full_name as created_by_name
            FROM personal_secret_codes pc
            LEFT JOIN institutions i ON i.id = pc.institution_id
            LEFT JOIN users u ON u.id = pc.created_by
            ORDER BY pc.created_at DESC LIMIT 100
        """)
    else:
        personal_codes = query("""
            SELECT pc.*, i.name as inst_name, u.full_name as created_by_name
            FROM personal_secret_codes pc
            LEFT JOIN institutions i ON i.id = pc.institution_id
            LEFT JOIN users u ON u.id = pc.created_by
            WHERE pc.institution_id = %s
            ORDER BY pc.created_at DESC LIMIT 100
        """, (iid,))

    # قراءة الكود الجديد من URL params للعرض على الشاشة
    new_code  = request.args.get('new_code', '')
    new_email = request.args.get('new_email', '')
    new_name  = request.args.get('new_name', '')

    # ── جلب قائمة المؤسسات للـ super_admin ──
    institutions = query("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY name") if role == 'super_admin' else []

    return render_template('hr_secret_codes.html',
        codes=codes,
        personal_codes=personal_codes or [],
        inst=inst,
        role=role,
        institutions=institutions or [],
        new_code=new_code,
        new_email=new_email,
        new_name=new_name
    )


@app.route('/hr/secret-codes/generate', methods=['POST'])
@login_required
def hr_generate_secret_code():
    from datetime import datetime, timedelta
    role = session.get('role')
    iid  = session.get('institution_id')
    uid  = session.get('user_id')

    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    # ── قراءة البيانات من الفورم ──
    custom_code = request.form.get('custom_code', '').strip().upper()
    expiry_days = int(request.form.get('expiry_days', 30))
    max_uses    = int(request.form.get('max_uses', 500))
    inst_id     = request.form.get('institution_id', iid)

    if role != 'super_admin':
        inst_id = iid

    # ── توليد الكود ──
    if custom_code:
        code = custom_code
    else:
        import random as _random
        import string
        inst = query("SELECT short_code, short_name FROM institutions WHERE id=%s", (inst_id,), one=True)
        inst_code = (inst.get('short_code') or inst.get('short_name') or 'HR').upper() if inst else 'HR'
        year = datetime.now().year
        rand = ''.join(_random.choices(string.ascii_uppercase, k=5))
        code = f"{inst_code}-HR-{year}-{rand}"

    # ── فحص تكرار ──
    existing = query("SELECT id FROM secret_codes WHERE code=%s", (code,), one=True)
    if existing:
        return redirect(url_for('hr_secret_codes') + '?error=Code already exists')

    expires_at = datetime.now() + timedelta(days=expiry_days)

    execute(
        """INSERT INTO secret_codes
        (institution_id, created_by, code, expires_at, max_uses, is_active)
        VALUES (%s,%s,%s,%s,%s,1)""",
        (inst_id, uid, code, expires_at, max_uses)
    )

    log_audit('GENERATE_SECRET_CODE', f"Generated code: {code} | Expires: {expires_at.strftime('%d %b %Y')} | Max: {max_uses}")
    return redirect(url_for('hr_secret_codes') + f'?success=Code "{code}" generated successfully!')


@app.route('/hr/secret-codes/toggle/<int:code_id>', methods=['POST'])
@login_required
def hr_toggle_secret_code(code_id):
    role = session.get('role')
    iid  = session.get('institution_id')

    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    sc = query("SELECT * FROM secret_codes WHERE id=%s", (code_id,), one=True)
    if not sc:
        return redirect(url_for('hr_secret_codes'))

    if role != 'super_admin' and sc['institution_id'] != iid:
        return redirect(url_for('hr_secret_codes'))

    new_status = 0 if sc['is_active'] else 1
    execute("UPDATE secret_codes SET is_active=%s WHERE id=%s", (new_status, code_id))
    action = 'Activated' if new_status else 'Deactivated'
    log_audit('TOGGLE_SECRET_CODE', f"{action} code: {sc['code']}")
    return redirect(url_for('hr_secret_codes'))


@app.route('/hr/secret-codes/delete/<int:code_id>', methods=['POST'])
@login_required
def hr_delete_secret_code(code_id):
    role = session.get('role')
    iid  = session.get('institution_id')

    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    sc = query("SELECT * FROM secret_codes WHERE id=%s", (code_id,), one=True)
    if not sc:
        return redirect(url_for('hr_secret_codes'))

    if role != 'super_admin' and sc['institution_id'] != iid:
        return redirect(url_for('hr_secret_codes'))

    execute("DELETE FROM secret_codes WHERE id=%s", (code_id,))
    log_audit('DELETE_SECRET_CODE', f"Deleted code: {sc['code']}")
    return redirect(url_for('hr_secret_codes'))


# ══════════════════════════════════════════════
#  AUTO-GENERATE POOL — يولّد دفعة أكواد دفعة واحدة
# ══════════════════════════════════════════════
@app.route('/hr/secret-codes/generate-pool', methods=['POST'])
@login_required
def hr_generate_pool():
    import random as _random
    import string
    from datetime import datetime, timedelta

    role = session.get('role')
    iid  = session.get('institution_id')
    uid  = session.get('user_id')

    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    pool_size   = int(request.form.get('pool_size', 50))
    expiry_days = int(request.form.get('expiry_days', 30))
    inst_id     = request.form.get('institution_id', iid)

    if role != 'super_admin':
        inst_id = iid

    pool_size = min(pool_size, 500)

    inst = query("SELECT short_code, short_name FROM institutions WHERE id=%s", (inst_id,), one=True)
    inst_code  = (inst.get('short_code') or inst.get('short_name') or 'HR').upper() if inst else 'HR'
    year       = datetime.now().year
    expires_at = datetime.now() + timedelta(days=expiry_days)

    generated = 0
    for _ in range(pool_size):
        rand = ''.join(_random.choices(string.ascii_uppercase + string.digits, k=6))
        code = f"{inst_code}-{year}-{rand}"
        existing = query("SELECT id FROM secret_codes WHERE code=%s", (code,), one=True)
        if existing:
            continue
        execute(
            """INSERT INTO secret_codes
            (institution_id, created_by, code, expires_at, max_uses, is_active)
            VALUES (%s,%s,%s,%s,1,1)""",
            (inst_id, uid, code, expires_at)
        )
        generated += 1

    log_audit('GENERATE_POOL', f"Auto-generated pool of {generated} codes | Expires: {expires_at.strftime('%d %b %Y')}")
    return redirect(url_for('hr_secret_codes') + f'?success=✅ {generated} codes generated! Employees can now register automatically.')


# ══════════════════════════════════════════════
#  PERSONAL SECRET CODE — كود شخصي لكل موظف
# ══════════════════════════════════════════════
@app.route('/hr/secret-codes/generate-personal', methods=['POST'])
@login_required
def hr_generate_personal_code():
    """
    يولّد كود سري شخصي فريد لكل موظف:
    - مرتبط بإيميل محدد (لا يقبل إيميل آخر)
    - استخدام مرة واحدة فقط (single-use)
    - ينتهي خلال 72 ساعة
    - يُرسل بالإيميل تلقائياً + يظهر على الشاشة
    - 32 حرف cryptographically secure
    """
    import string
    from datetime import datetime, timedelta

    role = session.get('role')
    iid  = session.get('institution_id')
    uid  = session.get('user_id')

    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    employee_email     = request.form.get('employee_email', '').strip().lower()
    employee_full_name = request.form.get('employee_full_name', '').strip()
    inst_id            = request.form.get('institution_id', iid)

    if role != 'super_admin':
        inst_id = iid

    # ── فحص الإيميل ──
    if not employee_email or '@' not in employee_email:
        return redirect(url_for('hr_secret_codes') + '?error=Please enter a valid employee email.')

    if not employee_full_name:
        return redirect(url_for('hr_secret_codes') + '?error=Please enter the employee full name.')

    # ── فحص لو في كود نشط لهذا الإيميل بالفعل ──
    existing_personal = query("""
        SELECT id, code FROM personal_secret_codes
        WHERE email=%s AND institution_id=%s AND used=0 AND expires_at > NOW()
    """, (employee_email, inst_id), one=True)

    if existing_personal:
        # ── إلغاء القديم وإنشاء جديد ──
        execute("UPDATE personal_secret_codes SET revoked=1 WHERE email=%s AND institution_id=%s AND used=0",
                (employee_email, inst_id))
        log_audit('REVOKE_PERSONAL_CODE', f"Revoked old personal code for: {employee_email}")

    # ── توليد الكود الشخصي — 32 حرف cryptographically secure ──
    inst = query("SELECT short_code, short_name FROM institutions WHERE id=%s", (inst_id,), one=True)
    inst_code  = (inst.get('short_code') or inst.get('short_name') or 'HR').upper() if inst else 'HR'
    year       = datetime.now().year

    # ── الجزء الأول: Institution prefix ──
    # ── الجزء الثاني: 20 حرف عشوائي cryptographically secure ──
    rand_part  = secrets.token_urlsafe(15).upper().replace('-', '').replace('_', '')[:16]
    # ── الجزء الثالث: hash أول 4 أحرف من الإيميل ──
    email_hash = ''.join([c.upper() for c in employee_email if c.isalpha()][:4]).ljust(4, 'X')
    # ── الكود النهائي ──
    personal_code = f"P-{inst_code}-{year}-{rand_part}-{email_hash}"

    expires_at = datetime.now() + timedelta(hours=72)

    # ── احفظ في جدول personal_secret_codes ──
    execute("""
        INSERT INTO personal_secret_codes
        (institution_id, created_by, email, full_name, code, expires_at, used, revoked)
        VALUES (%s, %s, %s, %s, %s, %s, 0, 0)
    """, (inst_id, uid, employee_email, employee_full_name, personal_code, expires_at))

    # ── جلب معلومات المُرسِل والمؤسسة ──
    sender = query("SELECT full_name FROM users WHERE id=%s", (uid,), one=True)
    sender_name = sender['full_name'] if sender else 'HR Head'
    inst_info   = query("SELECT name FROM institutions WHERE id=%s", (inst_id,), one=True)
    inst_name   = inst_info['name'] if inst_info else 'ChurnSense'

    # ── بناء رابط التسجيل ──
    register_url = url_for('employee_register', short_code=inst_code, _external=True)

    # ── إرسال الكود بالإيميل تلقائياً ──
    import email_service as es
    email_sent = es.send_personal_code_email(
        recipient_email  = employee_email,
        full_name        = employee_full_name,
        personal_code    = personal_code,
        institution_name = inst_name,
        sender_name      = sender_name,
        register_url     = register_url,
        expires_hours    = 72
    )

    log_audit('GENERATE_PERSONAL_CODE',
              f"Personal code for: {employee_full_name} ({employee_email}) | Code: {personal_code[:20]}... | Email sent: {email_sent}")

    # ── أرجع مع الكود الجديد للعرض على الشاشة ──
    msg = f"✅ Personal code generated for {employee_full_name}"
    if email_sent:
        msg += " — Email sent successfully!"
    else:
        msg += " — (Email delivery failed, please share manually)"

    return redirect(url_for('hr_secret_codes') + f'?success={msg}&new_code={personal_code}&new_email={employee_email}&new_name={employee_full_name}')


@app.route('/hr/secret-codes/personal/revoke/<int:code_id>', methods=['POST'])
@login_required
def hr_revoke_personal_code(code_id):
    """إلغاء كود شخصي"""
    role = session.get('role')
    iid  = session.get('institution_id')

    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    pc = query("SELECT * FROM personal_secret_codes WHERE id=%s", (code_id,), one=True)
    if not pc:
        return redirect(url_for('hr_secret_codes'))

    if role != 'super_admin' and pc['institution_id'] != iid:
        return redirect(url_for('hr_secret_codes'))

    execute("UPDATE personal_secret_codes SET revoked=1 WHERE id=%s", (code_id,))
    log_audit('REVOKE_PERSONAL_CODE', f"Revoked personal code for: {pc['email']}")
    return redirect(url_for('hr_secret_codes') + '?success=Code revoked successfully.')




@app.route('/hr/secret-codes/personal/resend/<int:code_id>', methods=['POST'])
@login_required
def hr_resend_personal_code(code_id):
    """إعادة إرسال الكود الشخصي بالإيميل"""
    from datetime import datetime
    role = session.get('role')
    iid  = session.get('institution_id')
    uid  = session.get('user_id')

    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    pc = query("SELECT * FROM personal_secret_codes WHERE id=%s", (code_id,), one=True)
    if not pc:
        return redirect(url_for('hr_secret_codes') + '?error=Code not found.')

    if role != 'super_admin' and pc['institution_id'] != iid:
        return redirect(url_for('hr_secret_codes'))

    # ── تحقق أنه لا يزال صالحاً ──
    if pc['used'] or pc['revoked']:
        return redirect(url_for('hr_secret_codes') + '?error=This code is already used or revoked.')
    if pc['expires_at'] < datetime.now():
        return redirect(url_for('hr_secret_codes') + '?error=This code has expired. Please generate a new one.')

    # ── جلب معلومات المُرسِل والمؤسسة ──
    sender     = query("SELECT full_name FROM users WHERE id=%s", (uid,), one=True)
    sender_name = sender['full_name'] if sender else 'HR Head'
    inst_info   = query("SELECT name, short_code, short_name FROM institutions WHERE id=%s", (pc['institution_id'],), one=True)
    inst_name   = inst_info['name'] if inst_info else 'ChurnSense'
    short_code  = (inst_info.get('short_code') or inst_info.get('short_name') or 'HR').upper() if inst_info else 'HR'
    register_url = url_for('employee_register', short_code=short_code, _external=True)

    import email_service as es
    email_sent = es.send_personal_code_email(
        recipient_email  = pc['email'],
        full_name        = pc['full_name'],
        personal_code    = pc['code'],
        institution_name = inst_name,
        sender_name      = sender_name,
        register_url     = register_url,
        expires_hours    = 72
    )

    log_audit('RESEND_PERSONAL_CODE', f"Resent personal code to: {pc['email']}")

    if email_sent:
        msg = f"✅ Code re-sent to {pc['email']} successfully!"
    else:
        msg = f"⚠️ Email delivery failed. Code: {pc['code']}"

    return redirect(url_for('hr_secret_codes') + f'?success={msg}')

# ══════════════════════════════════════════════
#  UNIVERSITY PORTAL MANAGEMENT
# ══════════════════════════════════════════════
@app.route('/hr/portal')
@login_required
def hr_portal_manage():
    role = session.get('role')
    iid  = session.get('institution_id')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    # ── Super Admin: show ChurnSense global inst info ──
    if role == 'super_admin':
        inst = {'id': None, 'name': 'ChurnSense (Global)', 'staff_domain': None}
        announcements = query("""
            SELECT a.*, u.full_name as created_by_name, i.name as institution_name
            FROM university_announcements a
            LEFT JOIN users u ON u.id = a.created_by
            LEFT JOIN institutions i ON i.id = a.institution_id
            ORDER BY a.created_at DESC
        """)
        join_links = query("""
            SELECT jl.*, u.full_name as created_by_name, i.name as institution_name
            FROM join_links jl
            LEFT JOIN users u ON u.id = jl.created_by
            LEFT JOIN institutions i ON i.id = jl.institution_id
            ORDER BY jl.created_at DESC LIMIT 20
        """)
        # Super Admin sees ALL active users across ALL institutions
        employees = query("""
            SELECT u.id, u.full_name, u.email, u.department, u.role, i.name as institution_name
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            WHERE u.is_active=1
              AND u.role IN ('hr_officer', 'hr_head', 'institution_manager')
              AND u.email IS NOT NULL AND u.email != ''
            ORDER BY i.name, u.full_name ASC
        """) or []
    else:
        inst = query("""
            SELECT i.*, d.staff_domain
            FROM institutions i
            LEFT JOIN institution_domains d ON d.institution_id = i.id
            WHERE i.id = %s
        """, (iid,), one=True)

        announcements = query("""
            SELECT a.*, u.full_name as created_by_name
            FROM university_announcements a
            LEFT JOIN users u ON u.id = a.created_by
            WHERE a.institution_id = %s
            ORDER BY a.created_at DESC
        """, (iid,))

        join_links = query("""
            SELECT jl.*, u.full_name as created_by_name
            FROM join_links jl
            LEFT JOIN users u ON u.id = jl.created_by
            WHERE jl.institution_id = %s
            ORDER BY jl.created_at DESC LIMIT 10
        """, (iid,))

        # HR Head / Manager: show only their institution employees
        if role == 'institution_manager':
            # IM: sees HR heads + employees in their institution
            employees = query("""
                SELECT id, full_name, email, department, role
                FROM users
                WHERE institution_id=%s AND is_active=1
                  AND role IN ('hr_head','hr_officer')
                  AND email IS NOT NULL AND email != ''
                ORDER BY full_name ASC
            """, (iid,)) or []
        else:
            # HR Head: sees only employees in their institution
            employees = query("""
                SELECT id, full_name, email, department, role
                FROM users
                WHERE institution_id=%s AND is_active=1
                  AND role='hr_officer'
                  AND email IS NOT NULL AND email != ''
                ORDER BY full_name ASC
            """, (iid,)) or []

    return render_template('hr_portal_manage.html',
        inst=inst,
        announcements=announcements,
        join_links=join_links,
        employees=employees,
        role=role
    )


@app.route('/hr/portal/announcement/add', methods=['POST'])
@login_required
def hr_add_announcement():
    role = session.get('role')
    iid  = session.get('institution_id')
    uid  = session.get('user_id')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    title       = request.form.get('title', '').strip()
    content     = request.form.get('content', '').strip()
    send_mode   = request.form.get('send_mode', 'none')
    recipient_ids = request.form.getlist('recipient_ids')

    if not title:
        return redirect(url_for('hr_portal_manage'))

    # ── Super Admin: institution_id is NULL (global announcement) ──
    # HR Head / Manager: use their institution_id
    ann_iid = iid if role != 'super_admin' else None
    execute(
        "INSERT INTO university_announcements (institution_id, created_by, title, content, is_active) VALUES (%s,%s,%s,%s,1)",
        (ann_iid, uid, title, content)
    )

    sent_count = 0

    # ── أرسل الإيميلات ──
    if send_mode in ('all', 'select'):
        import email_service as es

        # ── جلب المرسل ──
        sender = get_user_by_id(uid)
        role_label = {'super_admin':'Super Admin','institution_manager':'Institution Manager','hr_head':'HR Head'}.get(role, 'ChurnSense Team')
        sender_name = sender['full_name'] if sender else role_label

        # ── جلب اسم المؤسسة ──
        if role == 'super_admin':
            inst_name = 'ChurnSense (All Institutions)'
        else:
            inst = query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True)
            inst_name = inst['name'] if inst else 'Institution'

        # ── جلب المستلمين ──
        if send_mode == 'all':
            if role == 'super_admin':
                # Super Admin → ALL active users across ALL institutions
                employees = query(
                    "SELECT full_name, email FROM users WHERE is_active=1 AND role IN ('hr_officer','hr_head','institution_manager') AND email IS NOT NULL AND email != ''"
                )
            elif role == 'institution_manager':
                employees = query(
                    "SELECT full_name, email FROM users WHERE institution_id=%s AND is_active=1 AND role IN ('hr_head','hr_officer') AND email IS NOT NULL AND email != ''",
                    (iid,)
                )
            else:
                employees = query(
                    "SELECT full_name, email FROM users WHERE institution_id=%s AND is_active=1 AND role='hr_officer' AND email IS NOT NULL AND email != ''",
                    (iid,)
                )
        else:
            # ── select mode — فقط المختارين ──
            if recipient_ids:
                placeholders = ','.join(['%s'] * len(recipient_ids))
                if role == 'super_admin':
                    employees = query(
                        f"SELECT full_name, email FROM users WHERE id IN ({placeholders}) AND is_active=1 AND email IS NOT NULL AND email != ''",
                        tuple(recipient_ids)
                    )
                else:
                    employees = query(
                        f"SELECT full_name, email FROM users WHERE id IN ({placeholders}) AND institution_id=%s AND is_active=1 AND email IS NOT NULL AND email != ''",
                        (*recipient_ids, iid)
                    )
            else:
                employees = []

        if employees:
            recipients = [(e['full_name'], e['email']) for e in employees]
            sent_count = es.send_announcement_email(
                recipients, title, content, inst_name, sender_name
            )

    log_audit('ADD_ANNOUNCEMENT', f"Posted: '{title}' | Sent to: {sent_count} employees")

    msg = f"Announcement posted!"
    if sent_count > 0:
        msg = f"Announcement posted and emailed to {sent_count} employees!"

    return redirect(url_for('hr_portal_manage') + f'?success={msg}')


@app.route('/hr/portal/announcement/delete/<int:ann_id>', methods=['POST'])
@login_required
def hr_delete_announcement(ann_id):
    role = session.get('role')
    iid  = session.get('institution_id')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    ann = query("SELECT * FROM university_announcements WHERE id=%s", (ann_id,), one=True)
    if ann and (role == 'super_admin' or ann['institution_id'] == iid):
        execute("DELETE FROM university_announcements WHERE id=%s", (ann_id,))
        log_audit('DELETE_ANNOUNCEMENT', f"Deleted announcement: {ann['title']}")
    return redirect(url_for('hr_portal_manage'))


@app.route('/hr/portal/announcement/toggle/<int:ann_id>', methods=['POST'])
@login_required
def hr_toggle_announcement(ann_id):
    role = session.get('role')
    iid  = session.get('institution_id')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    ann = query("SELECT * FROM university_announcements WHERE id=%s", (ann_id,), one=True)
    if ann and (role == 'super_admin' or ann['institution_id'] == iid):
        execute("UPDATE university_announcements SET is_active = NOT is_active WHERE id=%s", (ann_id,))
    return redirect(url_for('hr_portal_manage'))


@app.route('/hr/portal/join-link/generate', methods=['POST'])
@login_required
def hr_generate_join_link():
    from datetime import datetime, timedelta
    role = session.get('role')
    iid  = session.get('institution_id')
    uid  = session.get('user_id')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    expiry_days = int(request.form.get('expiry_days', 7))
    max_uses    = int(request.form.get('max_uses', 500))

    # ── عطّل كل الروابط القديمة ──
    execute(
        "UPDATE join_links SET is_active=0 WHERE institution_id=%s",
        (iid,)
    )

    # ── أنشئ رابط جديد ──
    token      = secrets.token_urlsafe(32)
    expires_at = datetime.now() + timedelta(days=expiry_days)
    execute(
        """INSERT INTO join_links
        (institution_id, created_by, token, expires_at, is_active, max_uses)
        VALUES (%s,%s,%s,%s,1,%s)""",
        (iid, uid, token, expires_at, max_uses)
    )

    log_audit('GENERATE_JOIN_LINK', f"Generated join link | Expires: {expires_at.strftime('%d %b %Y')}")
    return redirect(url_for('hr_portal_manage') + '?success=Join link generated!')


@app.route('/hr/portal/join-link/deactivate/<int:link_id>', methods=['POST'])
@login_required
def hr_deactivate_join_link(link_id):
    role = session.get('role')
    iid  = session.get('institution_id')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    jl = query("SELECT * FROM join_links WHERE id=%s", (link_id,), one=True)
    if jl and (role == 'super_admin' or jl['institution_id'] == iid):
        execute("UPDATE join_links SET is_active=0 WHERE id=%s", (link_id,))
        log_audit('DEACTIVATE_JOIN_LINK', f"Deactivated join link #{link_id}")
    return redirect(url_for('hr_portal_manage'))


# ── Smart Join Link — employee يفتحه ──
@app.route('/join/<token>')
def smart_join(token):
    from datetime import datetime
    jl = query(
        "SELECT jl.*, i.short_code, i.short_name FROM join_links jl LEFT JOIN institutions i ON i.id=jl.institution_id WHERE jl.token=%s AND jl.is_active=1",
        (token,), one=True
    )
    if not jl:
        return render_template('join_invalid.html', reason='This join link is invalid or has been deactivated.')
    if jl['expires_at'] < datetime.now():
        return render_template('join_invalid.html', reason='This join link has expired.')
    if jl['use_count'] >= jl['max_uses']:
        return render_template('join_invalid.html', reason='This join link has reached its maximum usage.')

    # ── زد العداد ──
    execute("UPDATE join_links SET use_count = use_count + 1 WHERE id=%s", (jl['id'],))

    short_code = jl.get('short_code') or jl.get('short_name')
    return redirect(url_for('employee_register', short_code=short_code))



# ══════════════════════════════════════════════
#  ID CARD OCR VERIFICATION
# ══════════════════════════════════════════════
@app.route('/api/verify-id-card', methods=['POST'])
def verify_id_card():
    import os
    import re
    import tempfile

    try:
        import cv2
        import pytesseract
        from PIL import Image
    except ImportError as e:
        return jsonify({'success': False, 'message': 'OCR not available', 'detail': str(e)})

    # ── احصل على البيانات ──
    expected_name = request.form.get('expected_name', '').strip().upper()
    expected_nid  = request.form.get('expected_nid', '').strip()
    id_card_file  = request.files.get('id_card')

    if not id_card_file:
        return jsonify({'success': False, 'message': 'No image uploaded'})

    logging.info(f"VERIFY REQUEST: name='{expected_name}' nid='{expected_nid}' file={id_card_file}")
    if not expected_name or not expected_nid:
        return jsonify({'success': False, 'message': f'Missing: name={bool(expected_name)} nid={bool(expected_nid)}'})

    # ── احفظ الملف مؤقتاً ──
    try:
        # اقرأ محتوى الملف
        file_bytes = id_card_file.read()
        filename   = (id_card_file.filename or '').lower()

        # تحقق من نوع الملف بالمحتوى (magic bytes)
        is_pdf = file_bytes[:4] == b'%PDF' or filename.endswith('.pdf')

        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf' if is_pdf else '.jpg') as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name

        logging.info(f"File: {filename}, is_pdf={is_pdf}, size={len(file_bytes)}")

        if is_pdf:
            try:
                from pdf2image import convert_from_path
                pages = convert_from_path(tmp_path, dpi=300)
                if not pages:
                    return jsonify({'success': False, 'message': 'Could not read PDF'})
                all_page_texts = []
                for page in pages:
                    # جرّب عدة configs للحصول على أفضل نتيجة
                    best_text = ''
                    for cfg in ['--psm 6 --oem 3', '--psm 3 --oem 3', '--psm 11 --oem 3']:
                        t = pytesseract.image_to_string(page, config=cfg)
                        if len(t) > len(best_text):
                            best_text = t
                    all_page_texts.append(best_text)
                    logging.info(f"Page text: {best_text[:200]}")
                text       = '\n'.join(all_page_texts)
                text_upper = text.upper()
                logging.info(f"PDF pages: {len(pages)}, total text: {len(text)}")
                img = None
            except Exception as pdf_err:
                logging.error(f"PDF error: {pdf_err}")
                return jsonify({'success': False, 'message': 'Could not process PDF', 'detail': str(pdf_err)})
        else:
            img = cv2.imread(tmp_path)
            if img is None:
                # جرّب PIL مباشرة
                from PIL import Image as PILImage
                pil_img    = PILImage.open(tmp_path)
                text       = pytesseract.image_to_string(pil_img, config='--psm 6 --oem 3')
                text_upper = text.upper()
                img        = None

        if img is not None:
            # ── تحسين جودة الصورة للـ OCR — متعدد المحاولات ──
            gray  = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            # محاولة 1: تكبير + OTSU
            large = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            _, t1 = cv2.threshold(large, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            # محاولة 2: adaptive threshold
            t2 = cv2.adaptiveThreshold(large, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                        cv2.THRESH_BINARY, 31, 2)
            # محاولة 3: الصورة الأصلية مكبّرة
            t3 = large

            configs = [
                '--psm 6 --oem 3',
                '--psm 11 --oem 3',
                '--psm 3 --oem 3',
                '--psm 4 --oem 3',
            ]

            all_texts = []
            for img_variant in [t1, t2, t3]:
                pil_v = Image.fromarray(img_variant)
                for cfg in configs:
                    try:
                        t = pytesseract.image_to_string(pil_v, config=cfg)
                        all_texts.append(t)
                    except:
                        pass

            # ── أيضاً جرّب الصورة الأصلية بدون معالجة ──
            pil_orig = Image.fromarray(gray)
            for cfg in configs:
                try:
                    t = pytesseract.image_to_string(pil_orig, config=cfg)
                    all_texts.append(t)
                except:
                    pass

            # ── ادمج كل النصوص ──
            text = '\n'.join(all_texts)
            text_upper = text.upper()
            logging.info(f"OCR combined text length: {len(text_upper)}")
        elif 'text_upper' not in dir():
            return jsonify({'success': False, 'message': 'Could not read file'})

        logging.info(f"OCR extracted text: {text_upper[:200]}")

        # ── استخرج رقم الهوية ──
        # البطاقة العُمانية الأمامية: "CIVIL NUMBER 18752102"
        # الخلفية MRZ: "IDOMN18752102"
        nid_civil = re.search(r'CIVIL\s*NUMBER\s*(\d{6,10})', text_upper)
        nid_mrz   = re.search(r'IDOMN(\d{8})', text_upper)
        nid_any   = re.findall(r'\d{8}', text)

        if nid_civil:
            extracted_nid = nid_civil.group(1)
        elif nid_mrz:
            extracted_nid = nid_mrz.group(1)
        elif nid_any:
            extracted_nid = nid_any[0]
        else:
            extracted_nid = ''

        # ── تحقق من رقم الهوية ──
        nid_match = (expected_nid == extracted_nid) or (expected_nid in text)

        # ── استخرج الاسم ──
        # من "NAME MOHSIN MOHAMED MAQBOOL AL LAWATI"
        name_line = re.search(r'NAME\s+([A-Z][A-Z\s]+)', text_upper)
        # من MRZ: "MOHSIN<MOHAMED<MAQBOOL<<AL<LAW"
        mrz_line  = re.search(r'MOHSIN[<\s][A-Z<\s]+', text_upper)

        extracted_name_from_card = ''
        if name_line:
            extracted_name_from_card = name_line.group(1).strip()
        elif mrz_line:
            extracted_name_from_card = mrz_line.group(0).replace('<', ' ').strip()

        # ── تنظيف النص ──
        clean_text = re.sub(r'[^A-Z\s]', ' ', text_upper)
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()

        # ── تحقق من الاسم ──
        name_parts = [p for p in expected_name.split() if len(p) > 1]
        name_found_count = 0
        for part in name_parts:
            if part in clean_text:
                name_found_count += 1
            elif part in extracted_name_from_card:
                name_found_count += 1
            else:
                # تحقق جزئي
                for word in clean_text.split():
                    if len(word) >= 3 and len(part) >= 3:
                        common = sum(1 for a,b in zip(part, word) if a==b)
                        if common >= len(part) - 1:
                            name_found_count += 0.8
                            break

        name_match = name_found_count >= max(0.8, len(name_parts) * 0.4)

        logging.info(f"NID: expected={expected_nid} extracted={extracted_nid} match={nid_match}")
        logging.info(f"Name: expected={expected_name} card={extracted_name_from_card} found={name_found_count}/{len(name_parts)} match={name_match}")

        logging.info(f"Name: expected={expected_name} mrz={mrz_name} found={name_found_count}/{len(name_parts)} match={name_match}")



        # ── حذف الملف المؤقت ──
        os.unlink(tmp_path)

        # ── النتيجة حسب الوجه ──
        side = request.form.get('side', 'front')

        if side == 'front':
            # تحقق من رقم الهوية فقط
            if nid_match:
                return jsonify({
                    'success'      : True,
                    'extracted_nid': extracted_nid,
                    'message'      : 'ID number verified'
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'ID number not found or does not match',
                    'detail' : f'Expected: {expected_nid}, Found: {extracted_nid or "not detected on front side"}'
                })
        else:
            # تحقق من الاسم فقط (الوجه الخلفي)
            if name_match:
                return jsonify({
                    'success'       : True,
                    'extracted_name': expected_name,
                    'extracted_nid' : expected_nid,
                    'message'       : 'Name verified successfully'
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Name does not match the ID card',
                    'detail' : f'Please ensure your name matches exactly as written on your ID card in English'
                })

    except Exception as e:
        logging.error(f"OCR error: {e}")
        return jsonify({'success': False, 'message': 'Error processing image', 'detail': str(e)})


@app.route('/api/get-secret-code/<int:institution_id>')
def api_get_secret_code(institution_id):
    """API يرجع الكود للموظف بعد التحقق من إيميله"""
    email = request.args.get('email', '').strip().lower()

    if not email or '@' not in email:
        return jsonify({'success': False, 'message': 'Invalid email.'})

    # ── تحقق من Domain ──
    domain_info = query(
        "SELECT * FROM institution_domains WHERE institution_id=%s",
        (institution_id,), one=True
    )
    if not domain_info:
        return jsonify({'success': False, 'message': 'Institution not configured.'})

    email_domain = email.split('@')[1].lower()
    staff_domain = (domain_info.get('staff_domain') or '').lower()

    if email_domain != staff_domain:
        return jsonify({'success': False, 'message': f'Email must end with @{staff_domain}'})

    # ── تحقق إنه مو طالب ──
    user_type = detect_user_type(email, institution_id)
    if user_type == 'student':
        return jsonify({'success': False, 'message': 'Student emails are not permitted.'})

    # ── جلب الكود النشط ──
    sc = query("""
        SELECT code FROM secret_codes
        WHERE institution_id=%s
        AND is_active=1
        AND expires_at > NOW()
        AND use_count < max_uses
        ORDER BY created_at DESC LIMIT 1
    """, (institution_id,), one=True)

    if not sc:
        return jsonify({'success': False, 'message': 'No active code found. Please contact your HR Head.'})

    return jsonify({'success': True, 'code': sc['code']})


@app.route('/hr/code-usage')
@login_required
def code_usage_log():
    role = session.get('role')
    iid  = session.get('institution_id')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    search  = request.args.get('search', '').strip()
    status  = request.args.get('status', '')
    inst_id = request.args.get('inst_id', '')

    conditions = []
    args       = []

    if role != 'super_admin':
        conditions.append('sc.institution_id = %s')
        args.append(iid)
    elif inst_id:
        conditions.append('sc.institution_id = %s')
        args.append(inst_id)

    if search:
        conditions.append('(sc.code LIKE %s OR sc.used_by_email LIKE %s)')
        args += [f'%{search}%', f'%{search}%']

    if status == 'used':
        conditions.append('sc.use_count >= sc.max_uses')
    elif status == 'active':
        conditions.append('sc.is_active = 1 AND sc.use_count < sc.max_uses AND sc.expires_at > NOW()')
    elif status == 'inactive':
        conditions.append('sc.is_active = 0 AND sc.use_count < sc.max_uses')
    elif status == 'expired':
        conditions.append('sc.expires_at <= NOW() AND sc.use_count < sc.max_uses')

    where = ('WHERE ' + ' AND '.join(conditions)) if conditions else ''

    codes = query(f"""
        SELECT sc.*,
               i.name  as inst_name,
               u.full_name as created_by_name,
               emp.full_name as emp_name,
               emp.department as emp_dept
        FROM secret_codes sc
        LEFT JOIN institutions i  ON i.id  = sc.institution_id
        LEFT JOIN users u         ON u.id  = sc.created_by
        LEFT JOIN users emp       ON emp.email = sc.used_by_email
                                  AND emp.institution_id = sc.institution_id
        {where}
        ORDER BY sc.used_at DESC, sc.created_at DESC
        LIMIT 200
    """, args)

    # ── Stats ──
    if role == 'super_admin':
        stats = query("""
            SELECT
              SUM(use_count >= max_uses)                                  as total_used,
              SUM(is_active=1 AND use_count < max_uses AND expires_at > NOW()) as total_active,
              SUM(is_active=0 AND use_count < max_uses)                   as total_inactive,
              SUM(expires_at <= NOW() AND use_count < max_uses)           as total_expired
            FROM secret_codes
        """, one=True)
    else:
        stats = query("""
            SELECT
              SUM(use_count >= max_uses)                                  as total_used,
              SUM(is_active=1 AND use_count < max_uses AND expires_at > NOW()) as total_active,
              SUM(is_active=0 AND use_count < max_uses)                   as total_inactive,
              SUM(expires_at <= NOW() AND use_count < max_uses)           as total_expired
            FROM secret_codes
            WHERE institution_id = %s
        """, (iid,), one=True)

    institutions = query("SELECT id, name FROM institutions ORDER BY name") if role == 'super_admin' else []

    return render_template('code_usage_log.html',
        codes          = codes or [],
        role           = role,
        institutions   = institutions or [],
        total_used     = int(stats['total_used']     or 0) if stats else 0,
        total_active   = int(stats['total_active']   or 0) if stats else 0,
        total_inactive = int(stats['total_inactive'] or 0) if stats else 0,
        total_expired  = int(stats['total_expired']  or 0) if stats else 0,
    )


# ══════════════════════════════════════════════
#  REACTIVATE RETURNING EMPLOYEE
# ══════════════════════════════════════════════
@app.route('/admin/users/reactivate/<int:target_uid>', methods=['POST'])
@login_required
def reactivate_user(target_uid):
    role   = session.get('role')
    iid    = session.get('institution_id')

    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return redirect(url_for('dashboard'))

    target = query("SELECT * FROM users WHERE id=%s", (target_uid,), one=True)
    if not target:
        return redirect(url_for('admin_users') + '?error=User not found.')

    if role != 'super_admin' and target['institution_id'] != iid:
        return redirect(url_for('admin_users') + '?error=Unauthorized.')

    # ── تفعيل الحساب ──
    execute("UPDATE users SET is_active=1 WHERE id=%s", (target_uid,))

    # ── حذف الكود القديم عشان يقدر يسجّل من جديد ──
    execute(
        "UPDATE secret_codes SET used_by_email=NULL, used_at=NULL, use_count=0 WHERE used_by_email=%s AND institution_id=%s",
        (target['email'], target['institution_id'])
    )

    # ── سحب كود جديد من Pool ──
    inst = query("SELECT name FROM institutions WHERE id=%s", (target['institution_id'],), one=True)
    inst_name = inst['name'] if inst else 'ChurnSense'

    new_code = query("""
        SELECT code FROM secret_codes
        WHERE institution_id=%s AND is_active=1
        AND expires_at > NOW() AND use_count < max_uses
        ORDER BY created_at DESC LIMIT 1
    """, (target['institution_id'],), one=True)

    import email_service as es
    if new_code:
        es.send_pool_code_email(target['email'], target['full_name'], new_code['code'], inst_name)
        log_audit('REACTIVATE_USER', f"Reactivated: {target['full_name']} | Code: {new_code['code']}")
        msg = f"✅ {target['full_name']} reactivated — New code sent to their email!"
    else:
        log_audit('REACTIVATE_USER', f"Reactivated: {target['full_name']} | No pool code")
        msg = f"✅ {target['full_name']} reactivated — Generate a pool code for re-registration."

    create_notification(
        target_uid, target['institution_id'],
        '🔄 Account Reactivated',
        'Your account has been reactivated. Check your email for re-registration instructions.'
    )

    return redirect(url_for('admin_users') + f'?success={msg}')









# ══════════════════════════════════════════════
#  CHAT SYSTEM
# ══════════════════════════════════════════════
@app.route('/chat/contacts')
@login_required
def chat_contacts():
    uid  = session.get('user_id')
    iid  = session.get('institution_id')
    role = session.get('role')

    # ── جلب المستخدمين حسب الدور ──
    if role == 'super_admin':
        # super_admin يرى كل المستخدمين من كل المؤسسات
        users = query("""
            SELECT u.id, u.full_name, u.role, u.institution_id,
                   i.name as inst_name, i.short_name as inst_short
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            WHERE u.id != %s
            AND u.is_active = 1
            AND u.role != 'super_admin'
            ORDER BY i.name ASC, u.role ASC, u.full_name ASC
        """, (uid,))

    elif role == 'institution_manager':
        # manager يرى hr_heads + hr_officers في مؤسسته + super_admins
        users = query("""
            SELECT u.id, u.full_name, u.role, u.institution_id,
                   i.name as inst_name, i.short_name as inst_short
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            WHERE u.id != %s
            AND u.is_active = 1
            AND (
                u.institution_id = %s
                OR u.role = 'super_admin'
            )
            ORDER BY u.role ASC, u.full_name ASC
        """, (uid, iid))

    elif role == 'hr_head':
        # hr_head يرى manager + hr_officers في مؤسسته
        users = query("""
            SELECT u.id, u.full_name, u.role, u.institution_id,
                   i.name as inst_name, i.short_name as inst_short
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            WHERE u.id != %s
            AND u.is_active = 1
            AND u.institution_id = %s
            ORDER BY u.role ASC, u.full_name ASC
        """, (uid, iid))

    else:
        # hr_employee يرى hr_head + institution_manager في مؤسسته فقط
        users = query("""
            SELECT u.id, u.full_name, u.role, u.institution_id,
                   i.name as inst_name, i.short_name as inst_short
            FROM users u
            LEFT JOIN institutions i ON i.id = u.institution_id
            WHERE u.id != %s
            AND u.is_active = 1
            AND u.institution_id = %s
            AND u.role IN ('hr_head', 'institution_manager')
            ORDER BY u.role ASC, u.full_name ASC
        """, (uid, iid))

    # ── احسب الرسائل غير المقروءة لكل مستخدم ──
    contacts = []
    for u in (users or []):
        unread = query(
            "SELECT COUNT(*) as cnt FROM messages WHERE sender_id=%s AND receiver_id=%s AND is_read=0",
            (u['id'], uid), one=True
        )
        # ── اسم المؤسسة للـ super_admin عشان يعرف من أي institution ──
        display_name = u['full_name']
        inst_label   = u.get('inst_short') or u.get('inst_name') or ''

        contacts.append({
            'id'          : u['id'],
            'full_name'   : display_name,
            'role'        : u['role'],
            'inst'        : inst_label,
            'unread'      : unread['cnt'] if unread else 0,
        })

    return jsonify({'contacts': contacts})


@app.route('/chat/messages/<int:receiver_id>')
@login_required
def chat_messages(receiver_id):
    uid   = session.get('user_id')
    after = int(request.args.get('after', 0))

    # جلب الرسائل بين المستخدمين
    msgs = query("""
        SELECT id, sender_id, message,
               DATE_FORMAT(created_at, '%%H:%%i') as time,
               is_read
        FROM messages
        WHERE id > %s
        AND (
            (sender_id=%s AND receiver_id=%s)
            OR
            (sender_id=%s AND receiver_id=%s)
        )
        ORDER BY created_at ASC
        LIMIT 100
    """, (after, uid, receiver_id, receiver_id, uid))

    # علّم الرسائل الواردة كمقروءة
    execute(
        "UPDATE messages SET is_read=1 WHERE sender_id=%s AND receiver_id=%s AND is_read=0",
        (receiver_id, uid)
    )

    result = []
    for m in (msgs or []):
        result.append({
            'id'     : m['id'],
            'message': m['message'],
            'time'   : m['time'],
            'is_mine': m['sender_id'] == uid,
        })

    return jsonify({'messages': result})


@app.route('/chat/send', methods=['POST'])
@login_required
def chat_send():
    uid  = session.get('user_id')
    iid  = session.get('institution_id')
    data = request.get_json()

    receiver_id = data.get('receiver_id')
    message     = (data.get('message') or '').strip()

    if not receiver_id or not message:
        return jsonify({'success': False, 'error': 'Missing data'})

    if len(message) > 1000:
        return jsonify({'success': False, 'error': 'Message too long'})

    # تحقق أن المستخدم موجود
    receiver = get_user_by_id(receiver_id)
    if not receiver:
        return jsonify({'success': False, 'error': 'User not found'})

    execute(
        "INSERT INTO messages (sender_id, receiver_id, institution_id, message) VALUES (%s,%s,%s,%s)",
        (uid, receiver_id, iid, message)
    )

    # إشعار داخلي للمستلم
    sender = get_user_by_id(uid)
    sender_name = sender['full_name'] if sender else 'Someone'
    create_notification(
        receiver_id, iid,
        f'💬 New message from {sender_name}',
        message[:60] + ('...' if len(message) > 60 else '')
    )

    return jsonify({'success': True})


@app.route('/chat/unread-count')
@login_required
def chat_unread_count():
    uid = session.get('user_id')
    res = query(
        "SELECT COUNT(*) as cnt FROM messages WHERE receiver_id=%s AND is_read=0",
        (uid,), one=True
    )
    return jsonify({'count': res['cnt'] if res else 0})







# ═══════════════════════════════════════════════════════
#  PHASE 3: DOCUMENT LIBRARY ROUTES
# ═══════════════════════════════════════════════════════

@app.route('/documents')
@login_required
def documents_library():
    """Display all documents for the user's institution."""
    role = session.get('role')
    iid = session.get('institution_id')
    uid = session.get('user_id')

    # Filter parameters
    doc_type = request.args.get('type', '').strip()
    search   = request.args.get('search', '').strip()

    # Build query based on role
    if role == 'super_admin':
        # Super Admin sees all documents
        sql = """
            SELECT pd.*, p.employee_name, p.job_category, p.job_subtype,
                   p.created_at AS prediction_date, p.risk_level,
                   u.full_name AS uploader_name, i.name AS institution_name
            FROM prediction_documents pd
            JOIN predictions p ON p.id = pd.prediction_id
            LEFT JOIN users u ON u.id = p.created_by
            LEFT JOIN institutions i ON i.id = p.institution_id
            WHERE 1=1
        """
        params = []
    else:
        # Others see only their institution's documents
        sql = """
            SELECT pd.*, p.employee_name, p.job_category, p.job_subtype,
                   p.created_at AS prediction_date, p.risk_level,
                   u.full_name AS uploader_name
            FROM prediction_documents pd
            JOIN predictions p ON p.id = pd.prediction_id
            LEFT JOIN users u ON u.id = p.created_by
            WHERE p.institution_id = %s
        """
        params = [iid]

    if doc_type:
        sql += " AND pd.document_type = %s"
        params.append(doc_type)
    if search:
        sql += " AND (p.employee_name LIKE %s OR pd.file_name LIKE %s)"
        params.append(f'%{search}%')
        params.append(f'%{search}%')

    sql += " ORDER BY pd.uploaded_at DESC LIMIT 200"

    docs = query(sql, tuple(params))

    # Stats
    stats_sql = """
        SELECT pd.document_type, COUNT(*) AS count
        FROM prediction_documents pd
        JOIN predictions p ON p.id = pd.prediction_id
    """
    if role != 'super_admin':
        stats_sql += " WHERE p.institution_id = %s"
        stats_params = (iid,)
    else:
        stats_params = ()
    stats_sql += " GROUP BY pd.document_type"
    stats = query(stats_sql, stats_params)
    stats_dict = {s['document_type']: s['count'] for s in stats}
    total_docs = sum(stats_dict.values())

    return render_template('documents_library.html',
                           documents=docs,
                           stats=stats_dict,
                           total_docs=total_docs,
                           current_type=doc_type,
                           current_search=search,
                           role=role)


@app.route('/documents/<int:doc_id>/view')
@login_required
def document_view(doc_id):
    """View a document inline (browser-renderable)."""
    role = session.get('role')
    iid = session.get('institution_id')

    doc = query("""
        SELECT pd.*, p.institution_id
        FROM prediction_documents pd
        JOIN predictions p ON p.id = pd.prediction_id
        WHERE pd.id = %s
    """, (doc_id,), one=True)

    if not doc:
        abort(404)
    # Security: non-super-admins can only view their institution's docs
    if role != 'super_admin' and doc['institution_id'] != iid:
        abort(403)

    if not os.path.exists(doc['file_path']):
        abort(404)

    log_audit('VIEW_DOCUMENT', f"Doc #{doc_id}: {doc['file_name']}")
    return send_file(doc['file_path'],
                     mimetype=doc.get('mime_type'),
                     as_attachment=False,
                     download_name=doc['file_name'])


@app.route('/documents/<int:doc_id>/download')
@login_required
def document_download(doc_id):
    """Force download a document."""
    role = session.get('role')
    iid = session.get('institution_id')

    doc = query("""
        SELECT pd.*, p.institution_id
        FROM prediction_documents pd
        JOIN predictions p ON p.id = pd.prediction_id
        WHERE pd.id = %s
    """, (doc_id,), one=True)

    if not doc:
        abort(404)
    if role != 'super_admin' and doc['institution_id'] != iid:
        abort(403)
    if not os.path.exists(doc['file_path']):
        abort(404)

    log_audit('DOWNLOAD_DOCUMENT', f"Doc #{doc_id}: {doc['file_name']}")
    return send_file(doc['file_path'],
                     as_attachment=True,
                     download_name=doc['file_name'])


@app.route('/documents/<int:doc_id>/delete', methods=['POST'])
@login_required
def document_delete(doc_id):
    """Delete a document (file + DB record)."""
    role = session.get('role')
    iid = session.get('institution_id')

    if role not in ('super_admin', 'institution_manager', 'hr_head'):
        abort(403)

    doc = query("""
        SELECT pd.*, p.institution_id
        FROM prediction_documents pd
        JOIN predictions p ON p.id = pd.prediction_id
        WHERE pd.id = %s
    """, (doc_id,), one=True)

    if not doc:
        abort(404)
    if role != 'super_admin' and doc['institution_id'] != iid:
        abort(403)

    # Delete physical file
    try:
        if os.path.exists(doc['file_path']):
            os.remove(doc['file_path'])
    except Exception as e:
        log.error(f"Failed to delete file {doc['file_path']}: {e}")

    # Delete DB record
    execute("DELETE FROM prediction_documents WHERE id=%s", (doc_id,))
    log_audit('DELETE_DOCUMENT', f"Doc #{doc_id}: {doc['file_name']}")

    return redirect(request.referrer or url_for('documents_library'))


@app.route('/predictions/<int:pred_id>/documents')
@login_required
def prediction_documents(pred_id):
    """View all documents associated with a specific prediction."""
    role = session.get('role')
    iid = session.get('institution_id')

    pred = query("SELECT * FROM predictions WHERE id=%s", (pred_id,), one=True)
    if not pred:
        abort(404)
    if role != 'super_admin' and pred['institution_id'] != iid:
        abort(403)

    docs = query("""
        SELECT * FROM prediction_documents
        WHERE prediction_id = %s
        ORDER BY uploaded_at DESC
    """, (pred_id,))

    return render_template('prediction_documents.html',
                           prediction=pred,
                           documents=docs,
                           role=role)




# ═══════════════════════════════════════════════════════
#  PHASE 5: Category Analytics + Comparative Insights
# ═══════════════════════════════════════════════════════

@app.route('/analytics/by-category')
@login_required
def analytics_by_category():
    """Show churn analytics broken down by job category."""
    role = session.get('role')
    iid = session.get('institution_id')

    # Filter by institution unless super admin
    if role == 'super_admin':
        where_clause = "1=1"
        params = []
    else:
        where_clause = "institution_id = %s"
        params = [iid]

    # ── 1. Counts per category ──
    category_stats = query(f"""
        SELECT
            COALESCE(NULLIF(job_category, ''), 'unspecified') AS category,
            COUNT(*) AS total,
            SUM(CASE WHEN risk_level='LOW'      THEN 1 ELSE 0 END) AS low_count,
            SUM(CASE WHEN risk_level='MEDIUM'   THEN 1 ELSE 0 END) AS medium_count,
            SUM(CASE WHEN risk_level='HIGH'     THEN 1 ELSE 0 END) AS high_count,
            SUM(CASE WHEN risk_level='CRITICAL' THEN 1 ELSE 0 END) AS critical_count,
            AVG(probability) AS avg_prob,
            AVG(adjusted_probability) AS avg_adj_prob
        FROM predictions
        WHERE {where_clause}
        GROUP BY COALESCE(NULLIF(job_category, ''), 'unspecified')
        ORDER BY total DESC
    """, tuple(params))

    # ── 2. Counts per subtype ──
    subtype_stats = query(f"""
        SELECT
            job_category,
            COALESCE(NULLIF(job_subtype, ''), 'Unspecified') AS subtype,
            COUNT(*) AS total,
            AVG(probability) AS avg_prob,
            SUM(CASE WHEN risk_level IN ('HIGH','CRITICAL') THEN 1 ELSE 0 END) AS high_risk_count
        FROM predictions
        WHERE {where_clause} AND job_category IS NOT NULL AND job_category != ''
        GROUP BY job_category, COALESCE(NULLIF(job_subtype, ''), 'Unspecified')
        ORDER BY high_risk_count DESC
        LIMIT 15
    """, tuple(params))

    # ── 3. Risk heatmap (Department × Risk) ──
    heatmap = query(f"""
        SELECT
            department,
            risk_level,
            COUNT(*) AS count
        FROM predictions
        WHERE {where_clause}
        GROUP BY department, risk_level
        ORDER BY department
    """, tuple(params))

    # Format heatmap as nested dict
    heatmap_data = {}
    for row in heatmap:
        dept = row['department'] or 'Unknown'
        if dept not in heatmap_data:
            heatmap_data[dept] = {'LOW': 0, 'MEDIUM': 0, 'HIGH': 0, 'CRITICAL': 0}
        heatmap_data[dept][row['risk_level']] = row['count']

    # ── 4. Total predictions ──
    total = query(f"SELECT COUNT(*) AS c FROM predictions WHERE {where_clause}", tuple(params), one=True)
    total_predictions = total['c'] if total else 0

    return render_template('analytics_by_category.html',
                           category_stats=category_stats,
                           subtype_stats=subtype_stats,
                           heatmap_data=heatmap_data,
                           total_predictions=total_predictions,
                           role=role)


@app.route('/employee-profile/<employee_name>')
@login_required
def employee_profile(employee_name):
    """Show full profile of an employee — all predictions + documents."""
    role = session.get('role')
    iid = session.get('institution_id')

    if role == 'super_admin':
        where_clause = "employee_name = %s"
        params = [employee_name]
    else:
        where_clause = "employee_name = %s AND institution_id = %s"
        params = [employee_name, iid]

    predictions = query(f"""
        SELECT * FROM predictions
        WHERE {where_clause}
        ORDER BY created_at DESC
    """, tuple(params))

    if not predictions:
        flash(f'No records found for employee: {employee_name}')
        return redirect(url_for('history'))

    pred_ids = [p['id'] for p in predictions]
    documents = []
    if pred_ids:
        placeholders = ','.join(['%s'] * len(pred_ids))
        documents = query(f"""
            SELECT pd.*, p.employee_name
            FROM prediction_documents pd
            JOIN predictions p ON p.id = pd.prediction_id
            WHERE pd.prediction_id IN ({placeholders})
            ORDER BY pd.uploaded_at DESC
        """, tuple(pred_ids))

    # Stats
    avg_prob = sum(p['probability'] or 0 for p in predictions) / len(predictions)
    high_risk_count = sum(1 for p in predictions if p['risk_level'] in ('HIGH', 'CRITICAL'))

    return render_template('employee_profile.html',
                           employee_name=employee_name,
                           predictions=predictions,
                           documents=documents,
                           avg_prob=avg_prob,
                           high_risk_count=high_risk_count,
                           role=role)



# ═══════════════════════════════════════════════════════════════
#  PHASE 1: Employee Profile Routes
# ═══════════════════════════════════════════════════════════════

@app.route('/employees')
@login_required
def employees_list():
    """List all employee profiles in the institution."""
    # === HOD REDIRECT GUARD ===
    if session.get('role') == 'dept_head':
        return redirect(url_for('my_staff'))
    # === END GUARD ===
    iid = session.get('institution_id')
    uid = session.get('user_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    # PERMISSION SCOPE — Smart filtering by role
    # • super_admin: sees all employees (all institutions)
    # • hr_head/hr_officer/manager: sees all in their institution
    # • dept_head: sees ONLY their own department
    # • staff_member: sees ONLY themselves
    if is_super_admin:
        employees = query("""
            SELECT ep.*, i.name AS institution_name,
                   u.full_name AS supervisor_name,
                   d.name AS dept_full_name, d.code AS dept_code
            FROM employee_profiles ep
            LEFT JOIN institutions i ON i.id = ep.institution_id
            LEFT JOIN users u ON u.id = ep.supervisor_id
            LEFT JOIN departments d ON d.id = ep.department_id
            WHERE ep.is_active = 1
            ORDER BY ep.created_at DESC
            LIMIT 500
        """)
    elif user_role == 'dept_head':
        # Dept Head sees ONLY their own department
        user_dept_id = get_user_department_id()
        if user_dept_id:
            employees = query("""
                SELECT ep.*, u.full_name AS supervisor_name,
                       d.name AS dept_full_name, d.code AS dept_code
                FROM employee_profiles ep
                LEFT JOIN users u ON u.id = ep.supervisor_id
                LEFT JOIN departments d ON d.id = ep.department_id
                WHERE ep.institution_id = %s
                  AND ep.department_id = %s
                  AND ep.is_active = 1
                ORDER BY ep.created_at DESC
                LIMIT 500
            """, (iid, user_dept_id))
        else:
            employees = []  # Dept head not linked to any dept
    elif user_role == 'staff_member':
        # Staff member sees only themselves
        employees = query("""
            SELECT ep.*, u.full_name AS supervisor_name,
                   d.name AS dept_full_name, d.code AS dept_code
            FROM employee_profiles ep
            LEFT JOIN users u ON u.id = ep.supervisor_id
            LEFT JOIN departments d ON d.id = ep.department_id
            WHERE ep.institution_id = %s
              AND ep.linked_user_id = %s
              AND ep.is_active = 1
        """, (iid, uid))
    else:
        # HR Head / HR Officer / Manager — see all employees in institution
        employees = query("""
            SELECT ep.*, u.full_name AS supervisor_name,
                   d.name AS dept_full_name, d.code AS dept_code
            FROM employee_profiles ep
            LEFT JOIN users u ON u.id = ep.supervisor_id
            LEFT JOIN departments d ON d.id = ep.department_id
            WHERE ep.institution_id = %s AND ep.is_active = 1
            ORDER BY ep.created_at DESC
            LIMIT 500
        """, (iid,))

    return render_template('employees.html', employees=employees, is_super_admin=is_super_admin)


@app.route('/employees/new', methods=['GET', 'POST'])
@login_required
def employee_new():
    """Add a new employee profile."""
    # === HOD REDIRECT GUARD ===
    # HoD uses /my-staff invitation flow, not direct creation form
    if session.get('role') == 'dept_head':
        flash('Use My Employee page to invite new staff members.', 'info')
        return redirect(url_for('my_staff'))
    # === END GUARD ===
    # Audit Fix A: Restrict employee creation to authorized roles
    user_role = session.get('role', '')
    allowed_create = ('hr_head', 'institution_manager', 'super_admin', 'dept_head')
    if user_role not in allowed_create:
        flash(f'Only HR Head, Manager, or Super Admin can add employees. Your role: {user_role}', 'error')
        return redirect(url_for('employees_list'))
    iid = session.get('institution_id')
    uid = session.get('user_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    error = None
    form = {}

    # Load institutions for super admin
    all_institutions = []
    if is_super_admin:
        all_institutions = query("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY name") or []

    # Load possible supervisors (users in the institution who are heads/managers)
    supervisors = []
    target_iid = iid
    if is_super_admin and request.method == 'POST':
        try:
            sel = int(request.form.get('institution_id', 0) or 0)
            if sel > 0:
                target_iid = sel
        except (ValueError, TypeError):
            pass
    if target_iid:
        supervisors = query("""
            SELECT id, full_name, role FROM users
            WHERE institution_id = %s AND role IN ('hr_head','institution_manager','super_admin')
            AND is_active = 1
            ORDER BY full_name
        """, (target_iid,)) or []

    if request.method == 'POST':
        form = request.form.to_dict()
        try:
            employee_code = form.get('employee_code', '').strip()
            full_name     = form.get('full_name', '').strip()
            email         = form.get('email', '').strip() or None
            phone         = form.get('phone', '').strip() or None
            department    = form.get('department', '').strip()
            job_category  = form.get('job_category', 'administrative').strip().lower()
            job_subtype   = form.get('job_subtype', '').strip() or None
            doe           = form.get('date_of_employment', '').strip() or None
            years         = int(form.get('years_at_company', 0) or 0)
            salary        = float(form.get('salary', 0) or 0)
            age           = int(form.get('age', 0) or 0)
            supervisor_id = form.get('supervisor_id', '').strip()
            supervisor_id = int(supervisor_id) if supervisor_id and supervisor_id.isdigit() else None

            final_iid = iid
            if is_super_admin:
                sel = form.get('institution_id', '').strip()
                if sel.isdigit():
                    final_iid = int(sel)

            if not employee_code or not full_name or not department:
                error = 'Employee code, name, and department are required.'
            elif job_category not in ('academic', 'administrative', 'support'):
                error = 'Job category must be Academic, Administrative, or Support.'
            else:
                # Check duplicate code
                existing = query(
                    "SELECT id FROM employee_profiles WHERE institution_id=%s AND employee_code=%s",
                    (final_iid, employee_code), one=True
                )
                if existing:
                    error = f'Employee code "{employee_code}" already exists in this institution.'
                else:
                    new_id = execute("""
                        INSERT INTO employee_profiles
                        (institution_id, employee_code, full_name, email, phone,
                         department, job_category, job_subtype,
                         date_of_employment, years_at_company, salary, age,
                         supervisor_id, created_by)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """, (final_iid, employee_code, full_name, email, phone,
                          department, job_category, job_subtype,
                          doe, years, salary, age,
                          supervisor_id, uid))
                    log_audit(f'CREATE employee {full_name} ({employee_code})')
                    return redirect(url_for('employees_list'))
        except (ValueError, TypeError) as ve:
            error = f'Invalid input: {ve}'
        except Exception as e:
            error = f'Error: {e}'
            log.error(f"employee_new error: {e}")

    # Get departments for dropdown — Super Admin uses selected institution if any
    _dept_iid = iid
    if session.get('role') == 'super_admin' and not iid:
        # Super Admin without institution context — show empty dropdown
        # User should select institution first via a picker
        _dept_iid = request.args.get('institution_id', type=int)
    available_departments = get_departments_for_institution(_dept_iid) if _dept_iid else []
    return render_template('employee_new.html',
                           error=error, form=form,
                           supervisors=supervisors,
                           all_institutions=all_institutions,
                           is_super_admin=is_super_admin, available_departments=available_departments)


@app.route('/employees/<int:emp_id>')
@login_required
def employee_view(emp_id):
    """View one employee's profile + their prediction history."""
    # PERMISSION CHECK — uses employee_in_user_scope() helper
    # • super_admin: always allowed
    # • manager/hr: same institution
    # • dept_head: same department only
    # • staff_member: only own profile
    if not employee_in_user_scope(emp_id):
        flash('You do not have permission to view this employee.', 'error')
        return redirect(url_for('employees_list'))

    iid = session.get('institution_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    # Fetch
    if is_super_admin:
        emp = query("""
            SELECT ep.*, i.name AS institution_name,
                   u.full_name AS supervisor_name
            FROM employee_profiles ep
            LEFT JOIN institutions i ON i.id = ep.institution_id
            LEFT JOIN users u ON u.id = ep.supervisor_id
            WHERE ep.id = %s
        """, (emp_id,), one=True)
    else:
        emp = query("""
            SELECT ep.*, u.full_name AS supervisor_name
            FROM employee_profiles ep
            LEFT JOIN users u ON u.id = ep.supervisor_id
            WHERE ep.id = %s AND ep.institution_id = %s
        """, (emp_id, iid), one=True)

    if not emp:
        flash('Employee not found.', 'error')
        return redirect(url_for('employees_list'))

    # Get prediction history
    predictions = query("""
        SELECT * FROM predictions
        WHERE employee_profile_id = %s
        ORDER BY created_at DESC
        LIMIT 100
    """, (emp_id,)) or []

    # STAGE 5: compute health score

    health_score = compute_employee_health(emp_id)


    return render_template('employee_view.html',
                           emp=emp, predictions=predictions,
                           is_super_admin=is_super_admin, health_score=health_score)


@app.route('/api/employees/search')
@login_required
def api_employees_search():
    """AJAX: search employees by name/code."""
    q = request.args.get('q', '').strip()
    iid = session.get('institution_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    # Super admin: optionally filter by institution
    target_iid_str = request.args.get('institution_id', '').strip()
    target_iid = iid
    if is_super_admin and target_iid_str.isdigit():
        target_iid = int(target_iid_str)

    if not q or len(q) < 1:
        return jsonify({'results': []})

    if is_super_admin and not target_iid:
        # Search all institutions
        rows = query("""
            SELECT id, employee_code, full_name, department, job_category, job_subtype
            FROM employee_profiles
            WHERE is_active=1 AND (full_name LIKE %s OR employee_code LIKE %s)
            ORDER BY full_name
            LIMIT 20
        """, (f'%{q}%', f'%{q}%')) or []
    else:
        rows = query("""
            SELECT id, employee_code, full_name, department, job_category, job_subtype
            FROM employee_profiles
            WHERE institution_id=%s AND is_active=1
              AND (full_name LIKE %s OR employee_code LIKE %s)
            ORDER BY full_name
            LIMIT 20
        """, (target_iid, f'%{q}%', f'%{q}%')) or []

    return jsonify({'results': rows or []})


@app.route('/api/employees/<int:emp_id>')
@login_required
def api_employee_get(emp_id):
    """AJAX: fetch full employee profile for auto-fill."""
    iid = session.get('institution_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    if is_super_admin:
        emp = query("SELECT * FROM employee_profiles WHERE id=%s",
                    (emp_id,), one=True)
    else:
        emp = query("SELECT * FROM employee_profiles WHERE id=%s AND institution_id=%s",
                    (emp_id, iid), one=True)

    if not emp:
        return jsonify({'error': 'Not found'}), 404

    # Convert datetime fields to strings
    for k, v in emp.items():
        if hasattr(v, 'isoformat'):
            emp[k] = v.isoformat()
    return jsonify(emp)


# ═══════════════════════════════════════════════════════════════
#  END PHASE 1 routes
# ═══════════════════════════════════════════════════════════════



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
    # RBAC: who can CREATE reviews (Workday standard: managers/heads only)
    can_create_review = role in ('hr_head', 'institution_manager', 'super_admin')
    return render_template('reviews_list.html', reviews=reviews,
                           is_super_admin=is_super_admin,
                           can_create_review=can_create_review,
                           current_role=role)


@app.route('/reviews/new', methods=['GET', 'POST'])
@login_required
def review_new():
    """Initiate a new review request."""
    log.info(f"DEBUG: review_new called, role={session.get('role')}, uid={session.get('user_id')}")
    iid = session.get('institution_id')
    uid = session.get('user_id')
    role = session.get('role', '')
    is_super_admin = (role == 'super_admin')

    # Audit Fix B: Restrict review creation to HR Head, Manager, Super Admin ONLY
    # (hr_employee removed - they shouldn't create formal reviews)
    allowed_roles = ('hr_head', 'institution_manager', 'super_admin')
    if role not in allowed_roles:
        log.warning(f"review_new: user {uid} with role '{role}' denied access")
        flash('Performance reviews are created by HR Heads and Managers. You have view-only access on this page.', 'error')
        return redirect(url_for('reviews_list'))

    error = None
    form = {}

    # STAGE 2: pre-fetch prediction if linked
    pre_pred_id = request.args.get('prediction_id', '').strip()
    pre_pred = None
    pre_emp_from_pred = None
    if pre_pred_id.isdigit():
        pre_pred = query(
            "SELECT * FROM predictions WHERE id=%s",
            (int(pre_pred_id),), one=True
        )
        if pre_pred and pre_pred.get('employee_profile_id'):
            pre_emp_from_pred = pre_pred['employee_profile_id']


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


    # Audit Fix C: Build dept->head_user_id map for auto-suggestion
    dept_heads_map = {}
    if target_iid:
        rows = query("SELECT department, head_user_id FROM department_heads WHERE institution_id=%s", (target_iid,)) or []
        dept_heads_map = {r['department']: r['head_user_id'] for r in rows}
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
                # Audit Fix B: Auto-link or create employee user account
                emp_user_id = link_employee_to_user(emp_id)
                if emp_user_id:
                    log.info(f"Review {emp_id} → employee user_id={emp_user_id}")

                # STAGE 2: include prediction_id if from prediction
                _pred_id_from_form = request.form.get('prediction_id', '').strip()
                _link_pred_id = int(_pred_id_from_form) if _pred_id_from_form.isdigit() else None

                new_id = execute(
                    "INSERT INTO review_requests "
                    "(institution_id, employee_profile_id, prediction_id, employee_user_id, "
                    "supervisor_user_id, initiated_by, cycle_label, deadline, status) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    (final_iid, emp_id, _link_pred_id, emp_user_id, sup_id, uid,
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
                           is_super_admin=is_super_admin, dept_heads_map=dept_heads_map, pre_pred=pre_pred, pre_emp_from_pred=pre_emp_from_pred)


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


    # STAGE 3: Fetch linked ML prediction if any
    linked_prediction = None
    if rr.get('prediction_id'):
        linked_prediction = query(
            "SELECT * FROM predictions WHERE id=%s",
            (rr['prediction_id'],), one=True
        )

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

        # STAGE 7: fetch action recommendations
    action_recommendations = get_action_recommendations(review_request_id=review_id)

    return render_template('review_view.html',
                           rr=rr, self_rating=self_rating, sup_rating=sup_rating,
                           discrepancies=discrepancies,
                           current_user_id=uid, current_role=role, linked_prediction=linked_prediction, action_recommendations=action_recommendations)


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

    # Phase 3 FIX: Allow current user to fill self-assessment if:
    #   - they ARE the employee (matched by employee_user_id), OR
    #   - they are HR/Manager (acting on behalf), OR  
    #   - they are super_admin, OR
    #   - they are hr_employee (for now, to enable testing)
    log.info(f"review_fill_self: review_id={review_id}, role={role}, uid={uid}, emp_user_id={rr.get('employee_user_id')}")
    # Audit Fix B: Only the actual employee (matched by employee_user_id) or admin override
    is_the_employee = (rr.get('employee_user_id') == uid)
    is_admin_override = (role in ('hr_head', 'institution_manager', 'super_admin'))
    can_fill = is_the_employee or is_admin_override
    if can_fill and not is_the_employee:
        log.info(f"Self-assessment filled on behalf by admin (role={role})")
    if not can_fill:
        log.warning(f"review_fill_self DENIED: role={role}, not in {allowed_roles}")
        flash(f'Access denied. Your role: {role}. This review is for employee user_id={rr.get("employee_user_id")}.', 'error')
        return redirect(url_for('review_view', review_id=review_id))

    # Already submitted?
    existing = get_review_ratings(review_id, 'self')
    log.info(f"review_fill_self: existing={bool(existing)}, locked_at={existing.get('locked_at') if existing else None}")
    if existing and existing.get('locked_at'):
        flash('Self-assessment already submitted and locked. Showing read-only view.', 'info')
        # Show as read-only instead of redirecting
        # return redirect(url_for('review_view', review_id=review_id))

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

    log.info(f"review_fill_supervisor: role={role}, uid={uid}, sup_user_id={rr.get('supervisor_user_id')}")
    # Audit Fix B: Only the assigned supervisor (or super_admin override) can fill supervisor rating
    is_assigned_supervisor = (rr.get('supervisor_user_id') == uid)
    is_admin_override = (role in ('hr_head', 'institution_manager', 'super_admin'))
    can_fill = is_assigned_supervisor or is_admin_override
    if can_fill and not is_assigned_supervisor:
        log.info(f"Supervisor rating filled by admin override (role={role}) instead of assigned supervisor")
    if not can_fill:
        log.warning(f"review_fill_supervisor DENIED: role={role}")
        flash(f'You are not the assigned supervisor. Your role: {role}.', 'error')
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
                # STAGE 4: Risk-adapted smart weights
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
                ml_risk_val = _linked_pred.get('probability') if _linked_pred else None
                final = compute_final_composite(self_score, sup_score, ml_risk_val, weights)
                final_level = _level_from_score(final)

                log.info(f"Smart weights for review {review_id}: "
                         f"Self={_self_w*100:.0f}% Sup={_sup_w*100:.0f}% ML={_ml_w*100:.0f}% "
                         f"reason='{_reason}'")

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



# ═══════════════════════════════════════════════════════════════
#  PHASE 4: Employee Edit/Delete + Run Prediction
# ═══════════════════════════════════════════════════════════════

@app.route('/employees/<int:emp_id>/edit', methods=['GET', 'POST'])
@login_required
def employee_edit(emp_id):
    """Edit an existing employee profile."""
    log.info(f"employee_edit: emp_id={emp_id}, role={session.get('role')}, uid={session.get('user_id')}")
    iid = session.get('institution_id')
    uid = session.get('user_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    # Fetch
    if is_super_admin:
        emp = query("SELECT * FROM employee_profiles WHERE id=%s", (emp_id,), one=True)
    else:
        emp = query("SELECT * FROM employee_profiles WHERE id=%s AND institution_id=%s",
                    (emp_id, iid), one=True)

    if not emp:
        flash('Employee not found.', 'error')
        return redirect(url_for('employees_list'))

    # Permission check (allow all logged-in users to edit for now)
    allowed_roles = ('hr_head', 'institution_manager', 'super_admin', 'hr_officer')
    if user_role not in allowed_roles:
        log.warning(f"employee_edit denied: user role={user_role}")
        flash(f'Your role ({user_role}) cannot edit employees.', 'error')
        return redirect(url_for('employee_view', emp_id=emp_id))

    error = None

    # Phase 4 FIX: Convert date_of_employment to string for HTML input
    if emp.get('date_of_employment'):
        from datetime import date, datetime
        if isinstance(emp['date_of_employment'], (date, datetime)):
            emp['date_of_employment_str'] = emp['date_of_employment'].strftime('%Y-%m-%d')
        else:
            emp['date_of_employment_str'] = str(emp['date_of_employment'])
    else:
        emp['date_of_employment_str'] = ''

    form = dict(emp)


    # Load possible supervisors
    target_iid = emp['institution_id']
    supervisors = query(
        "SELECT id, full_name, role FROM users "
        "WHERE institution_id=%s AND role IN ('hr_head','institution_manager','super_admin') "
        "AND is_active=1 ORDER BY full_name",
        (target_iid,)
    ) or []

    all_institutions = []
    if is_super_admin:
        all_institutions = query("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY name") or []

    if request.method == 'POST':
        form = request.form.to_dict()
        try:
            employee_code = form.get('employee_code', '').strip()
            full_name     = form.get('full_name', '').strip()
            email         = form.get('email', '').strip() or None
            phone         = form.get('phone', '').strip() or None
            department    = form.get('department', '').strip()
            job_category  = form.get('job_category', 'administrative').strip().lower()
            job_subtype   = form.get('job_subtype', '').strip() or None
            doe           = form.get('date_of_employment', '').strip() or None
            years         = int(form.get('years_at_company', 0) or 0)
            salary        = float(form.get('salary', 0) or 0)
            age           = int(form.get('age', 0) or 0)
            supervisor_id = form.get('supervisor_id', '').strip()
            supervisor_id = int(supervisor_id) if supervisor_id and supervisor_id.isdigit() else None

            if not employee_code or not full_name or not department:
                error = 'Employee code, name, and department are required.'
            elif job_category not in ('academic', 'administrative', 'support'):
                error = 'Invalid job category.'
            else:
                # Check duplicate code (excluding self)
                existing = query(
                    "SELECT id FROM employee_profiles WHERE institution_id=%s AND employee_code=%s AND id!=%s",
                    (emp['institution_id'], employee_code, emp_id), one=True
                )
                if existing:
                    error = f'Employee code "{employee_code}" already exists.'
                else:
                    execute(
                        "UPDATE employee_profiles SET "
                        "employee_code=%s, full_name=%s, email=%s, phone=%s, "
                        "department=%s, job_category=%s, job_subtype=%s, "
                        "date_of_employment=%s, years_at_company=%s, salary=%s, age=%s, "
                        "supervisor_id=%s "
                        "WHERE id=%s",
                        (employee_code, full_name, email, phone,
                         department, job_category, job_subtype,
                         doe, years, salary, age, supervisor_id, emp_id)
                    )
                    log_audit(f'UPDATE employee {full_name} ({employee_code})')
                    flash('Employee updated successfully.', 'success')
                    return redirect(url_for('employee_view', emp_id=emp_id))
        except (ValueError, TypeError) as ve:
            error = f'Invalid input: {ve}'
        except Exception as e:
            error = f'Error: {e}'
            log.error(f"employee_edit error: {e}")

    return render_template('employee_edit.html',
                           emp=emp, error=error, form=form,
                           supervisors=supervisors,
                           all_institutions=all_institutions,
                           is_super_admin=is_super_admin)


@app.route('/employees/<int:emp_id>/delete', methods=['POST'])
@login_required
def employee_delete(emp_id):
    """Soft-delete an employee (sets is_active = 0)."""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    user_role = session.get('role', '')
    is_super_admin = (user_role == 'super_admin')

    if user_role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('You do not have permission to delete staff.', 'error')
        return redirect(url_for('employees_list'))

    # Fetch
    if is_super_admin:
        emp = query("SELECT * FROM employee_profiles WHERE id=%s", (emp_id,), one=True)
    else:
        emp = query("SELECT * FROM employee_profiles WHERE id=%s AND institution_id=%s",
                    (emp_id, iid), one=True)

    if not emp:
        flash('Employee not found.', 'error')
        return redirect(url_for('employees_list'))

    # Soft delete
    execute("UPDATE employee_profiles SET is_active=0 WHERE id=%s", (emp_id,))
    log_audit(f'DELETE (soft) employee {emp["full_name"]}')
    flash(f'Employee {emp["full_name"]} deactivated.', 'success')
    return redirect(url_for('employees_list'))


@app.route('/employees/<int:emp_id>/predict')
@login_required
def employee_predict(emp_id):
    """Shortcut: redirect to /predict with employee pre-selected."""
    return redirect(url_for('predict') + '?employee_id=' + str(emp_id))


# ═══════════════════════════════════════════════════════════════
#  END PHASE 4 routes
# ═══════════════════════════════════════════════════════════════



# ═══════════════════════════════════════════════════════════════
#  AUDIT FIX C: Department Heads routes
# ═══════════════════════════════════════════════════════════════

@app.route('/admin/dept-heads')
@login_required
def dept_heads_list():
    """List all department heads in the institution."""
    iid = session.get('institution_id')
    role = session.get('role', '')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))

    is_sa = (role == 'super_admin')
    if is_sa:
        heads = query("""
            SELECT dh.*, u.full_name AS head_name, u.email AS head_email,
                   u.role AS head_role, i.name AS inst_name
            FROM department_heads dh
            LEFT JOIN users u ON u.id = dh.head_user_id
            LEFT JOIN institutions i ON i.id = dh.institution_id
            ORDER BY i.name, dh.department
        """) or []
    else:
        heads = query("""
            SELECT dh.*, u.full_name AS head_name, u.email AS head_email,
                   u.role AS head_role
            FROM department_heads dh
            LEFT JOIN users u ON u.id = dh.head_user_id
            WHERE dh.institution_id = %s
            ORDER BY dh.department
        """, (iid,)) or []

    return render_template('dept_heads.html', heads=heads, is_super_admin=is_sa)


@app.route('/admin/dept-heads/assign', methods=['GET', 'POST'])
@login_required
def dept_head_assign():
    """Assign a Department Head to a department."""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    role = session.get('role', '')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))

    is_sa = (role == 'super_admin')
    error = None

    DEPARTMENTS = ['Finance', 'HR', 'IT', 'Sales', 'Education',
                   'Administration', 'Operations', 'Marketing',
                   'Library', 'Computing']

    all_institutions = []
    if is_sa:
        all_institutions = query("SELECT id, name FROM institutions WHERE is_active=1 ORDER BY name") or []

    # Pick the institution
    target_iid = iid
    if is_sa and request.method == 'POST':
        sel = request.form.get('target_institution_id', '').strip()
        if sel.isdigit():
            target_iid = int(sel)

    # Available HoD candidates (heads + managers + super admins of this institution)
    candidates = []
    if target_iid:
        candidates = query("""
            SELECT id, full_name, role, email FROM users
            WHERE institution_id=%s
            AND role IN ('hr_head','institution_manager','super_admin','hr_officer')
            AND is_active=1
            ORDER BY full_name
        """, (target_iid,)) or []

    if request.method == 'POST':
        try:
            dept = request.form.get('department', '').strip()
            head_id = request.form.get('head_user_id', '').strip()
            if not dept or not head_id.isdigit():
                error = 'Please select both a department and a head user.'
            else:
                head_id = int(head_id)
                # Upsert
                existing = query(
                    "SELECT id FROM department_heads WHERE institution_id=%s AND department=%s",
                    (target_iid, dept), one=True
                )
                if existing:
                    execute(
                        "UPDATE department_heads SET head_user_id=%s, assigned_by=%s, assigned_at=NOW() WHERE id=%s",
                        (head_id, uid, existing['id'])
                    )
                else:
                    execute(
                        "INSERT INTO department_heads (institution_id, department, head_user_id, assigned_by) "
                        "VALUES (%s, %s, %s, %s)",
                        (target_iid, dept, head_id, uid)
                    )
                log_audit(f'Assigned department head: {dept}')
                flash(f'Department Head for {dept} assigned successfully.', 'success')
                return redirect(url_for('dept_heads_list'))
        except Exception as e:
            error = f'Error: {e}'

    return render_template('dept_head_assign.html',
                           departments=DEPARTMENTS,
                           candidates=candidates,
                           error=error,
                           all_institutions=all_institutions,
                           is_super_admin=is_sa)


@app.route('/admin/dept-heads/remove/<int:dh_id>', methods=['POST'])
@login_required
def dept_head_remove(dh_id):
    """Remove a department head assignment."""
    role = session.get('role', '')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))

    iid = session.get('institution_id')
    dh = query("SELECT * FROM department_heads WHERE id=%s", (dh_id,), one=True)
    if not dh:
        flash('Not found.', 'error')
    elif role != 'super_admin' and dh['institution_id'] != iid:
        flash('Access denied.', 'error')
    else:
        execute("DELETE FROM department_heads WHERE id=%s", (dh_id,))
        log_audit(f'Removed dept head for {dh["department"]}')
        flash('Department Head removed.', 'success')
    return redirect(url_for('dept_heads_list'))


def get_dept_head(institution_id, department):
    """Helper: lookup HoD for a (institution, department) pair."""
    row = query(
        "SELECT head_user_id FROM department_heads WHERE institution_id=%s AND department=%s",
        (institution_id, department), one=True
    )
    return row['head_user_id'] if row else None


# ═══════════════════════════════════════════════════════════════
#  END AUDIT FIX C routes
# ═══════════════════════════════════════════════════════════════



# ═══════════════════════════════════════════════════════════════
#  ULTRA 4: Global Search API
# ═══════════════════════════════════════════════════════════════

@app.route('/api/global-search')
@login_required
def api_global_search():
    """Search across employees, predictions, and reviews."""
    q = request.args.get('q', '').strip()
    if not q or len(q) < 2:
        return jsonify({'results': {}})

    iid = session.get('institution_id')
    role = session.get('role', '')
    is_sa = (role == 'super_admin')

    like_pat = f'%{q}%'
    results = {'employees': [], 'predictions': [], 'reviews': []}

    # Employees
    if is_sa:
        emps = query(
            "SELECT id, full_name, employee_code, department, job_category "
            "FROM employee_profiles WHERE is_active=1 "
            "AND (full_name LIKE %s OR employee_code LIKE %s) LIMIT 5",
            (like_pat, like_pat)
        ) or []
    else:
        emps = query(
            "SELECT id, full_name, employee_code, department, job_category "
            "FROM employee_profiles WHERE institution_id=%s AND is_active=1 "
            "AND (full_name LIKE %s OR employee_code LIKE %s) LIMIT 5",
            (iid, like_pat, like_pat)
        ) or []
    results['employees'] = emps

    # Predictions
    if is_sa:
        preds = query(
            "SELECT id, employee_name, risk_level, churn_result, created_at "
            "FROM predictions WHERE employee_name LIKE %s "
            "ORDER BY created_at DESC LIMIT 5",
            (like_pat,)
        ) or []
    else:
        preds = query(
            "SELECT id, employee_name, risk_level, churn_result, created_at "
            "FROM predictions WHERE institution_id=%s AND employee_name LIKE %s "
            "ORDER BY created_at DESC LIMIT 5",
            (iid, like_pat)
        ) or []
    # Convert datetime
    for p in preds:
        if p.get('created_at') and hasattr(p['created_at'], 'isoformat'):
            p['created_at'] = p['created_at'].isoformat()
    results['predictions'] = preds

    # Reviews
    if is_sa:
        revs = query(
            "SELECT rr.id, rr.cycle_label, rr.status, ep.full_name AS emp_name "
            "FROM review_requests rr "
            "LEFT JOIN employee_profiles ep ON ep.id = rr.employee_profile_id "
            "WHERE ep.full_name LIKE %s ORDER BY rr.created_at DESC LIMIT 5",
            (like_pat,)
        ) or []
    else:
        revs = query(
            "SELECT rr.id, rr.cycle_label, rr.status, ep.full_name AS emp_name "
            "FROM review_requests rr "
            "LEFT JOIN employee_profiles ep ON ep.id = rr.employee_profile_id "
            "WHERE rr.institution_id=%s AND ep.full_name LIKE %s "
            "ORDER BY rr.created_at DESC LIMIT 5",
            (iid, like_pat)
        ) or []
    results['reviews'] = revs

    return jsonify({'results': results, 'query': q})


# ═══════════════════════════════════════════════════════════════
#  END ULTRA 4 routes
# ═══════════════════════════════════════════════════════════════



# ═══════════════════════════════════════════════════════════════
#  ULTRA 7: Notifications API
# ═══════════════════════════════════════════════════════════════

def push_notification(user_id, type_, title, message, link=None):
    """Helper to create a notification."""
    try:
        execute(
            "INSERT INTO notifications (user_id, type, title, message, link) "
            "VALUES (%s, %s, %s, %s, %s)",
            (user_id, type_, title, message, link)
        )
    except Exception as e:
        log.error(f"push_notification failed: {e}")


@app.route('/api/notifications')
@login_required
def api_notifications():
    """Get recent notifications for current user."""
    uid = session.get('user_id')
    notifs = query(
        "SELECT id, notification_type AS type, title, message, "
        "related_url AS link, is_read, created_at "
        "FROM notifications WHERE user_id=%s "
        "ORDER BY created_at DESC LIMIT 15",
        (uid,)
    ) or []
    # Format datetime
    for n in notifs:
        if n.get('created_at') and hasattr(n['created_at'], 'isoformat'):
            n['created_at'] = n['created_at'].isoformat()
    unread_count = sum(1 for n in notifs if not n.get('is_read'))
    return jsonify({'notifications': notifs, 'unread_count': unread_count})


@app.route('/api/notifications/unread-count')
@login_required
def api_notifications_unread():
    """Get just the unread count (for polling)."""
    uid = session.get('user_id')
    row = query(
        "SELECT COUNT(*) AS cnt FROM notifications WHERE user_id=%s AND is_read=0",
        (uid,), one=True
    )
    return jsonify({'unread_count': (row['cnt'] if row else 0)})


@app.route('/api/notifications/<int:nid>/read', methods=['POST'])
@login_required
def api_notifications_read(nid):
    """Mark a notification as read."""
    uid = session.get('user_id')
    execute("UPDATE notifications SET is_read=1 WHERE id=%s AND user_id=%s", (nid, uid))
    return jsonify({'ok': True})


@app.route('/api/notifications/mark-all-read', methods=['POST'])
@login_required
def api_notifications_mark_all_read():
    """Mark all notifications as read."""
    uid = session.get('user_id')
    execute("UPDATE notifications SET is_read=1 WHERE user_id=%s AND is_read=0", (uid,))
    return jsonify({'ok': True})



# ═══════════════════════════════════════════════════════════════
#  STAGE 6: Smart Workflow Route
# ═══════════════════════════════════════════════════════════════

@app.route('/smart-check', methods=['GET', 'POST'])
@login_required
def smart_check():
    """
    Smart workflow: predict → auto-suggest review for HIGH/CRITICAL.
    Acts as a wrapper around /predict with intelligent post-processing.
    """
    # Just redirect to predict with a flag, then the result page reads the flag
    return redirect(url_for('predict') + '?smart_mode=1')



# ═══════════════════════════════════════════════════════════════
#  STAGE 8: Intervention Tracking
# ═══════════════════════════════════════════════════════════════

@app.route('/employees/<int:emp_id>/log-intervention', methods=['GET', 'POST'])
@login_required
def log_intervention(emp_id):
    """Log an HR intervention applied to an employee."""
    role = session.get('role', '')
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('Only HR Head / Manager / Super Admin can log interventions.', 'error')
        return redirect(url_for('employee_view', emp_id=emp_id))

    iid = session.get('institution_id')
    uid = session.get('user_id')

    emp = query("SELECT * FROM employee_profiles WHERE id=%s", (emp_id,), one=True)
    if not emp:
        flash('Employee not found.', 'error')
        return redirect(url_for('employees_list'))

    error = None
    if request.method == 'POST':
        try:
            i_type = request.form.get('intervention_type', '').strip()
            desc = request.form.get('description', '').strip()
            cost = request.form.get('cost_estimate', '').strip()
            expected = request.form.get('expected_impact', '').strip()
            notes = request.form.get('notes', '').strip()

            cost_val = float(cost) if cost else None

            # Snapshot current health score
            current_health = compute_employee_health(emp_id)
            score_before = current_health['score'] if current_health else None

            new_id = execute(
                "INSERT INTO intervention_history "
                "(institution_id, employee_profile_id, intervention_type, "
                " description, cost_estimate, applied_by, expected_impact, "
                " health_score_before, notes) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (emp['institution_id'], emp_id, i_type, desc, cost_val,
                 uid, expected, score_before, notes)
            )
            log_audit(f'Logged intervention #{new_id} for emp {emp["full_name"]}')
            flash(f'Intervention logged. Health score will be measured in 30 days.', 'success')
            return redirect(url_for('employee_view', emp_id=emp_id))
        except Exception as e:
            error = f'Error: {e}'
            log.error(f'log_intervention: {e}')

    return render_template('log_intervention.html', emp=emp, error=error)


@app.route('/employees/<int:emp_id>/interventions')
@login_required
def employee_interventions(emp_id):
    """View intervention history with measured impact."""
    iid = session.get('institution_id')

    emp = query("SELECT * FROM employee_profiles WHERE id=%s", (emp_id,), one=True)
    if not emp:
        flash('Not found.', 'error')
        return redirect(url_for('employees_list'))

    interventions = query(
        "SELECT i.*, u.full_name AS applied_by_name "
        "FROM intervention_history i "
        "LEFT JOIN users u ON u.id = i.applied_by "
        "WHERE i.employee_profile_id=%s "
        "ORDER BY i.applied_at DESC",
        (emp_id,)
    ) or []

    # For each intervention without after-score, compute impact if 30+ days old
    from datetime import datetime, timedelta
    now = datetime.now()
    for i in interventions:
        if i.get('health_score_after') is None and i.get('applied_at'):
            applied = i['applied_at']
            if isinstance(applied, str):
                continue
            days_since = (now - applied).days
            if days_since >= 30:
                # Compute current score and update
                current = compute_employee_health(emp_id)
                if current:
                    score_after = current['score']
                    delta = score_after - (i.get('health_score_before') or 60)
                    execute(
                        "UPDATE intervention_history SET health_score_after=%s, impact_delta=%s WHERE id=%s",
                        (score_after, delta, i['id'])
                    )
                    i['health_score_after'] = score_after
                    i['impact_delta'] = delta

    return render_template('interventions_history.html', emp=emp, interventions=interventions)



# ═══════════════════════════════════════════════════
# STAFF SELF-ASSESSMENT (Phase D)
# ═══════════════════════════════════════════════════
@app.route('/self-assessment', methods=['GET', 'POST'])
@login_required
def self_assessment():
    """Staff fills out monthly self-assessment"""
    user_id = session.get('user_id')
    inst_id = session.get('institution_id')
    role = session.get('role')
    
    # Allow any role to take it (but mainly for staff_member)
    if role not in ('staff_member', 'hr_officer', 'dept_head'):
        # Other roles can also take it for testing
        pass
    
    error = None
    success = False
    
    if request.method == 'POST':
        try:
            # Extract 12 question responses
            responses = {}
            question_keys = [
                'js_q1','js_q2','js_q3','wlb_q1','wlb_q2',
                'mgr_q1','mgr_q2','cg_q1','cg_q2','cf_q1','em_q1','em_q2'
            ]
            for key in question_keys:
                val = request.form.get(key)
                if not val or not val.isdigit() or int(val) not in (1,2,3,4,5):
                    error = f"Please answer all questions (missing: {key})"
                    return render_template('self_assessment.html', error=error)
                responses[key] = int(val)
            
            open_feedback = request.form.get('open_feedback', '').strip() or None
            
            # Compute sub-scores
            js_score = (responses['js_q1'] + responses['js_q2'] + responses['js_q3']) / 3.0
            wlb_score = (responses['wlb_q1'] + responses['wlb_q2']) / 2.0
            mgr_score = (responses['mgr_q1'] + responses['mgr_q2']) / 2.0
            cg_score = (responses['cg_q1'] + responses['cg_q2']) / 2.0
            cf_score = float(responses['cf_q1'])
            em_score = (responses['em_q1'] + responses['em_q2']) / 2.0
            overall = sum(responses.values()) / 12.0
            
            # Risk level based on overall
            if overall >= 4.0:
                risk = 'low'
            elif overall >= 3.0:
                risk = 'medium'
            elif overall >= 2.0:
                risk = 'high'
            else:
                risk = 'critical'
            
            # Insert
            conn = None
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO employee_self_assessments 
                (user_id, institution_id, 
                 js_q1, js_q2, js_q3, wlb_q1, wlb_q2, mgr_q1, mgr_q2,
                 cg_q1, cg_q2, cf_q1, em_q1, em_q2, open_feedback,
                 overall_score, js_score, wlb_score, mgr_score, cg_score, cf_score, em_score,
                 risk_level)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                user_id, inst_id,
                responses['js_q1'], responses['js_q2'], responses['js_q3'],
                responses['wlb_q1'], responses['wlb_q2'],
                responses['mgr_q1'], responses['mgr_q2'],
                responses['cg_q1'], responses['cg_q2'],
                responses['cf_q1'],
                responses['em_q1'], responses['em_q2'],
                open_feedback,
                overall, js_score, wlb_score, mgr_score, cg_score, cf_score, em_score,
                risk
            ))
            
            # V40: Capture new assessment id for redirect
            new_assessment_id = cur.lastrowid
            
            # Update user's avg score & last assessment date
            cur.execute("""
                UPDATE users SET 
                    assessment_score = (
                        SELECT AVG(overall_score) FROM employee_self_assessments 
                        WHERE user_id = %s
                    ),
                    last_assessment_date = NOW()
                WHERE id = %s
            """, (user_id, user_id))
            
            conn.commit()
            cur.close()
            
            flash('✅ Assessment saved! Now complete your performance details.', 'success')
            return redirect(url_for('my_performance', assessment_id=new_assessment_id))
        except Exception as e:
            error = f"Error saving assessment: {e}"
            print(f"[self_assessment] {e}")
    
    return render_template('self_assessment.html', error=error, success=success)


@app.route('/my-assessments', methods=['GET','POST'])
@login_required
def my_assessments():
    """View own assessment history"""
    # === UNIFIED: forward POST to self_assessment handler ===
    if request.method == 'POST':
        return self_assessment()
    user_id = session.get('user_id')
    try:
        conn = None
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT * FROM employee_self_assessments 
            WHERE user_id = %s 
            ORDER BY created_at DESC
            LIMIT 24
        """, (user_id,))
        assessments = cur.fetchall()
        cur.close()
    except Exception as e:
        print(f"[my_assessments] {e}")
        assessments = []
    
    return render_template('my_assessments.html', assessments=assessments)
# End Self-Assessment routes

# ═══════════════════════════════════════════════════════════
# HR TYPE-SPECIFIC ROUTES (Sprint 2)
# All routes require hr_officer role + correct type
# ═══════════════════════════════════════════════════════════
def _require_hr_type(*allowed_types):
    """Decorator: only allow specific HR Officer types"""
    from functools import wraps
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if session.get('role') != 'hr_officer':
                flash('⛔ HR Officer role required', 'error')
                return redirect(url_for('dashboard'))
            ot = session.get('hr_officer_type')
            # Allow if: officer's type is explicitly permitted, OR officer is a
            # generalist (all-rounder who can access any HR function — SHRM standard).
            if ot not in allowed_types and ot != 'generalist':
                flash(f'⛔ This page is for {", ".join(allowed_types)} only', 'error')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return wrapper
    return decorator


# ─── HR OPERATIONS (4 pages) ────────────────────────────────
@app.route('/operations/records')
@login_required
@_require_hr_type('operations', 'generalist')
def ops_records():
    iid = session.get('institution_id')
    search = request.args.get('q', '').strip()
    dept_filter = request.args.get('dept', '').strip()
    sql = """SELECT id, employee_code, full_name, email, department, role, 
                    hire_date, TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years, is_active, status, salary
             FROM users WHERE institution_id=%s"""
    params = [iid]
    if search:
        sql += " AND (full_name LIKE %s OR email LIKE %s OR employee_code LIKE %s)"
        like = f"%{search}%"
        params.extend([like, like, like])
    if dept_filter:
        sql += " AND department=%s"
        params.append(dept_filter)
    sql += " ORDER BY full_name LIMIT 200"
    employees = safe_query(sql, tuple(params), default=[])
    depts = safe_query("SELECT DISTINCT department FROM users WHERE institution_id=%s AND department IS NOT NULL", (iid,), default=[])
    stats = {
        'total': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
        'active': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND is_active=1", (iid,), one=True, default={'c':0}).get('c', 0),
        'inactive': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND is_active=0", (iid,), one=True, default={'c':0}).get('c', 0),
        'new_hires_30d': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND hire_date >= DATE_SUB(NOW(), INTERVAL 30 DAY)", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/ops_records.html', employees=employees, stats=stats, departments=depts, search=search, dept_filter=dept_filter)

@app.route('/operations/attendance')
@login_required
@_require_hr_type('operations', 'generalist')
def ops_attendance():
    from datetime import datetime, date, timedelta
    iid = session.get('institution_id')
    
    # Date filter (default: today)
    date_str = request.args.get('date', date.today().isoformat())
    dept_filter = request.args.get('dept', '').strip()
    try:
        view_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except:
        view_date = date.today()
    
    # Build employee list with their attendance status for that date
    sql_emps = """
        SELECT u.id, u.full_name, u.email, u.employee_code, u.department, u.role,
               a.check_in, a.check_out, a.status AS att_status, a.hours_worked,
               (SELECT 1 FROM leave_requests lr 
                WHERE lr.employee_id=u.id AND lr.status='approved' 
                AND %s BETWEEN lr.start_date AND lr.end_date LIMIT 1) AS on_leave
        FROM users u
        LEFT JOIN attendance_log a ON a.employee_id=u.id AND a.attendance_date=%s
        WHERE u.institution_id=%s AND u.is_active=1
    """
    params = [view_date, view_date, iid]
    if dept_filter:
        sql_emps += " AND u.department=%s"
        params.append(dept_filter)
    sql_emps += " ORDER BY u.full_name LIMIT 200"
    
    employees = safe_query(sql_emps, tuple(params), default=[])
    
    # Build derived status for each
    for e in employees:
        if e.get('att_status') == 'present':
            e['derived_status'] = 'present'
        elif e.get('att_status') == 'remote':
            e['derived_status'] = 'remote'
        elif e.get('on_leave'):
            e['derived_status'] = 'leave'
        elif view_date == date.today():
            e['derived_status'] = 'absent_today'
        else:
            e['derived_status'] = 'absent'
    
    # Stats for this date
    total_emps = len(employees)
    stats = {
        'date_str': view_date.isoformat(),
        'date_display': view_date.strftime('%A, %B %d, %Y'),
        'is_today': view_date == date.today(),
        'total': total_emps,
        'present': sum(1 for e in employees if e['derived_status'] in ['present', 'remote']),
        'on_leave': sum(1 for e in employees if e['derived_status'] == 'leave'),
        'absent': sum(1 for e in employees if e['derived_status'] in ['absent', 'absent_today']),
    }
    stats['attendance_rate'] = round((stats['present'] / total_emps * 100), 1) if total_emps else 0
    
    # Quick date navigation
    stats['prev_date'] = (view_date - timedelta(days=1)).isoformat()
    stats['next_date'] = (view_date + timedelta(days=1)).isoformat()
    stats['today_str'] = date.today().isoformat()
    
    # Department breakdown for this date
    dept_breakdown = {}
    for e in employees:
        dept = e.get('department') or 'Unassigned'
        if dept not in dept_breakdown:
            dept_breakdown[dept] = {'total': 0, 'present': 0, 'leave': 0, 'absent': 0}
        dept_breakdown[dept]['total'] += 1
        if e['derived_status'] in ['present', 'remote']:
            dept_breakdown[dept]['present'] += 1
        elif e['derived_status'] == 'leave':
            dept_breakdown[dept]['leave'] += 1
        else:
            dept_breakdown[dept]['absent'] += 1
    
    # Sort by total desc
    dept_summary = sorted(
        [{'name': k, **v} for k, v in dept_breakdown.items()],
        key=lambda x: -x['total']
    )[:10]
    
    # Department list for filter
    departments = safe_query("SELECT DISTINCT department FROM users WHERE institution_id=%s AND department IS NOT NULL", (iid,), default=[])
    
    return render_template('hr_types/ops_attendance.html', 
        employees=employees, stats=stats, dept_summary=dept_summary,
        departments=departments, dept_filter=dept_filter, view_date=view_date)


@app.route('/operations/leave')
@login_required
@_require_hr_type('operations', 'generalist')
def ops_leave():
    iid = session.get('institution_id')
    pending = safe_query("""
        SELECT lr.*, u.full_name AS employee_name, u.department, u.email
        FROM leave_requests lr
        LEFT JOIN users u ON u.id = lr.employee_id
        WHERE lr.institution_id=%s AND lr.status='pending'
        ORDER BY lr.requested_at DESC LIMIT 50
    """, (iid,), default=[])
    recent_approved = safe_query("""
        SELECT lr.*, u.full_name AS employee_name, u.department
        FROM leave_requests lr
        LEFT JOIN users u ON u.id = lr.employee_id
        WHERE lr.institution_id=%s AND lr.status IN ('approved','rejected')
        ORDER BY lr.reviewed_at DESC LIMIT 20
    """, (iid,), default=[])
    stats = {
        'pending': len(pending),
        'approved_this_month': safe_query("SELECT COUNT(*) AS c FROM leave_requests WHERE institution_id=%s AND status='approved' AND MONTH(reviewed_at)=MONTH(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
        'rejected_this_month': safe_query("SELECT COUNT(*) AS c FROM leave_requests WHERE institution_id=%s AND status='rejected' AND MONTH(reviewed_at)=MONTH(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/ops_leave.html', pending=pending, recent_approved=recent_approved, stats=stats)

@app.route('/operations/documents')
@login_required
@_require_hr_type('operations', 'generalist')
def ops_documents():
    iid = session.get('institution_id')
    recent_users = safe_query("SELECT id, full_name, email, employee_code, department FROM users WHERE institution_id=%s ORDER BY created_at DESC LIMIT 20", (iid,), default=[])
    return render_template('hr_types/ops_documents.html', recent_users=recent_users)


# ─── HR RECRUITER (5 pages) ────────────────────────────────
@app.route('/recruiter/jobs')
@login_required
@_require_hr_type('recruiter', 'generalist')
def rec_jobs():
    iid = session.get('institution_id')
    depts = safe_query("SELECT name, code, category FROM departments WHERE institution_id=%s LIMIT 50", (iid,), default=[])
    open_jobs = safe_query("""
        SELECT * FROM job_postings WHERE institution_id=%s AND status='open'
        ORDER BY posted_at DESC LIMIT 30
    """, (iid,), default=[])
    stats = {
        'open': safe_query("SELECT COUNT(*) AS c FROM job_postings WHERE institution_id=%s AND status='open'", (iid,), one=True, default={'c':0}).get('c', 0),
        'closed_this_month': safe_query("SELECT COUNT(*) AS c FROM job_postings WHERE institution_id=%s AND status='closed' AND MONTH(closed_at)=MONTH(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
        'total_applicants': safe_query("SELECT IFNULL(SUM(applicant_count),0) AS c FROM job_postings WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/rec_jobs.html', departments=depts, open_jobs=open_jobs, stats=stats)

@app.route('/recruiter/candidates')
@login_required
@_require_hr_type('recruiter', 'generalist')
def rec_candidates():
    iid = session.get('institution_id')
    candidates = safe_query("""
        SELECT * FROM candidates WHERE institution_id=%s 
        ORDER BY applied_at DESC LIMIT 50
    """, (iid,), default=[])
    # Group by stage
    by_stage = {}
    for c in candidates:
        stage = c.get('stage', 'applied')
        by_stage.setdefault(stage, []).append(c)
    open_jobs = safe_query("SELECT id, title FROM job_postings WHERE institution_id=%s AND status='open'", (iid,), default=[])
    return render_template('hr_types/rec_candidates.html', candidates=candidates, by_stage=by_stage, open_jobs=open_jobs)


@app.route('/recruiter/interviews')
@login_required
@_require_hr_type('recruiter', 'generalist')
def rec_interviews():
    iid = session.get('institution_id')
    upcoming = safe_query("""
        SELECT i.*, c.full_name AS candidate_name, c.email AS candidate_email
        FROM interviews i LEFT JOIN candidates c ON c.id=i.candidate_id
        WHERE i.institution_id=%s AND i.status='scheduled' AND i.interview_date >= NOW()
        ORDER BY i.interview_date ASC LIMIT 20
    """, (iid,), default=[])
    completed = safe_query("""
        SELECT i.*, c.full_name AS candidate_name
        FROM interviews i LEFT JOIN candidates c ON c.id=i.candidate_id
        WHERE i.institution_id=%s AND i.status='completed'
        ORDER BY i.interview_date DESC LIMIT 10
    """, (iid,), default=[])
    candidates = safe_query("SELECT id, full_name FROM candidates WHERE institution_id=%s AND stage IN ('screening','interview','offer')", (iid,), default=[])
    return render_template('hr_types/rec_interviews.html', upcoming=upcoming, completed=completed, candidates=candidates)


@app.route('/recruiter/onboarding')
@login_required
@_require_hr_type('recruiter', 'generalist')
def rec_onboarding():
    iid = session.get('institution_id')
    new_hires = safe_query("""
        SELECT id, full_name, email, department, role, hire_date, employee_code
        FROM users WHERE institution_id=%s AND hire_date >= DATE_SUB(NOW(), INTERVAL 90 DAY)
        ORDER BY hire_date DESC LIMIT 30
    """, (iid,), default=[])
    return render_template('hr_types/rec_onboarding.html', new_hires=new_hires)

@app.route('/recruiter/new-hires')
@login_required
@_require_hr_type('recruiter', 'generalist')
def rec_new_hires():
    iid = session.get('institution_id')
    recent = safe_query("""
        SELECT full_name, email, department, role, hire_date, created_at, employee_code 
        FROM users WHERE institution_id=%s 
        ORDER BY COALESCE(hire_date, created_at) DESC LIMIT 30
    """, (iid,), default=[])
    stats = {
        'total': len(recent),
        'this_month': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND hire_date >= DATE_FORMAT(NOW(), '%%Y-%%m-01')", (iid,), one=True, default={'c':0}).get('c', 0),
        'this_year': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND hire_date >= DATE_FORMAT(NOW(), '%%Y-01-01')", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/rec_new_hires.html', recent=recent, stats=stats)


# ─── HR BUSINESS PARTNER (5 pages) ────────────────────────────────
@app.route('/hrbp/departments')
@app.route('/business-partner/departments')
@login_required
@_require_hr_type('business_partner', 'generalist')
def hrbp_departments():
    iid = session.get('institution_id')
    depts = safe_query("""
        SELECT d.*, 
               (SELECT COUNT(*) FROM users u WHERE u.department=d.name COLLATE utf8mb4_unicode_ci AND u.institution_id=%s AND u.role='staff_member') AS emp_count,
               (SELECT COUNT(*) FROM predictions p WHERE p.department=d.name COLLATE utf8mb4_unicode_ci AND p.institution_id=%s AND p.probability > 0.6) AS at_risk,
               (SELECT IFNULL(AVG(p.probability),0) FROM predictions p WHERE p.department=d.name COLLATE utf8mb4_unicode_ci AND p.institution_id=%s) AS avg_risk
        FROM departments d WHERE d.institution_id=%s
        ORDER BY emp_count DESC LIMIT 20
    """, (iid, iid, iid, iid), default=[])
    # Summary stats
    total_emps = safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND role='staff_member'", (iid,), one=True, default={'c':0}).get('c', 0)
    total_at_risk = sum(int(d.get('at_risk') or 0) for d in depts)
    return render_template('hr_types/hrbp_departments.html', departments=depts,
        total_emps=total_emps, total_at_risk=total_at_risk, dept_count=len(depts))

@app.route('/hrbp/at-risk')
@login_required
@_require_hr_type('business_partner', 'generalist')
def hrbp_at_risk():
    iid = session.get('institution_id')
    at_risk = safe_query("""
        SELECT id, employee_name, department, probability, risk_level, created_at, advice
        FROM predictions WHERE institution_id=%s AND probability > 0.6
        ORDER BY probability DESC LIMIT 50
    """, (iid,), default=[])
    stats = {
        'critical': sum(1 for r in at_risk if r.get('risk_level') == 'critical'),
        'high': sum(1 for r in at_risk if r.get('risk_level') == 'high'),
        'total': len(at_risk),
    }
    return render_template('hr_types/hrbp_at_risk.html', at_risk=at_risk, stats=stats)

@app.route('/hrbp/interventions')
@login_required
@_require_hr_type('business_partner', 'generalist')
def hrbp_interventions():
    iid = session.get('institution_id')
    interventions = safe_query("""
        SELECT ih.*, u.full_name AS employee_name
        FROM intervention_history ih
        LEFT JOIN users u ON u.id = ih.employee_profile_id
        WHERE ih.institution_id=%s ORDER BY ih.applied_at DESC LIMIT 30
    """, (iid,), default=[])
    stats = {
        'total': len(interventions),
        'positive': sum(1 for i in interventions if (i.get('impact_delta') or 0) > 0),
        'total_cost': sum(float(i.get('cost_estimate') or 0) for i in interventions),
    }
    return render_template('hr_types/hrbp_interventions.html', interventions=interventions, stats=stats)

@app.route('/hrbp/insights')
@app.route('/business-partner/insights')
@login_required
@_require_hr_type('business_partner', 'generalist')
def hrbp_insights():
    iid = session.get('institution_id')
    insights = {
        'total_predictions': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
        'high_risk_count': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND risk_level IN ('high','critical')", (iid,), one=True, default={'c':0}).get('c', 0),
        'avg_composite': safe_query("SELECT IFNULL(AVG(composite_score),0) AS c FROM predictions WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/hrbp_insights.html', insights=insights)

@app.route('/hrbp/reports')
@app.route('/business-partner/reports')
@login_required
@_require_hr_type('business_partner', 'generalist')
def hrbp_reports():
    return render_template('hr_types/hrbp_reports.html')


# ─── TALENT MANAGEMENT (5 pages) ────────────────────────────────
@app.route('/talent/pool')
@login_required
@_require_hr_type('talent_management', 'generalist')
def tm_pool():
    iid = session.get('institution_id')
    high_performers = safe_query("""
        SELECT u.id, u.full_name, u.email, u.department, u.role, u.employee_code,
               TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years, u.assessment_score
        FROM users u
        WHERE u.institution_id=%s AND u.is_active=1
        AND (u.assessment_score >= 80 OR u.role IN ('manager','dept_head','hr_head'))
        ORDER BY u.assessment_score DESC LIMIT 30
    """, (iid,), default=[])
    stats = {
        'total_top_talent': len(high_performers),
        'with_assessment': sum(1 for h in high_performers if h.get('assessment_score')),
        'avg_tenure': round(sum((h.get('years') or 0) for h in high_performers) / len(high_performers), 1) if high_performers else 0,
    }
    return render_template('hr_types/tm_pool.html', high_performers=high_performers, stats=stats)


@app.route('/talent/approvals')
@login_required
@_require_hr_type('talent_management', 'generalist')
def tm_approvals():
    iid = session.get('institution_id')
    pending = safe_query("""
        SELECT ih.*, u.full_name AS employee_name
        FROM intervention_history ih
        LEFT JOIN users u ON u.id = ih.employee_profile_id
        WHERE ih.institution_id=%s 
        AND (ih.notes IS NULL OR (ih.notes NOT LIKE '%%[APPROVED%%' AND ih.notes NOT LIKE '%%[REJECTED%%'))
        AND ih.applied_at >= DATE_SUB(NOW(), INTERVAL 60 DAY)
        ORDER BY ih.applied_at DESC LIMIT 30
    """, (iid,), default=[])
    return render_template('hr_types/tm_approvals.html', pending=pending)

@app.route('/talent/recognition')
@login_required
@_require_hr_type('talent_management', 'generalist')
def tm_recognition():
    iid = session.get('institution_id')
    recent = safe_query("""
        SELECT r.*, u.full_name AS employee_name, u.department, g.full_name AS giver_name
        FROM recognitions r
        LEFT JOIN users u ON u.id=r.employee_id
        LEFT JOIN users g ON g.id=r.given_by
        WHERE r.institution_id=%s ORDER BY r.awarded_at DESC LIMIT 20
    """, (iid,), default=[])
    top_recipients = safe_query("""
        SELECT u.id, u.full_name, u.department, COUNT(r.id) AS award_count, SUM(r.points) AS total_points
        FROM recognitions r LEFT JOIN users u ON u.id=r.employee_id
        WHERE r.institution_id=%s GROUP BY u.id ORDER BY total_points DESC LIMIT 5
    """, (iid,), default=[])
    employees = safe_query("SELECT id, full_name, department FROM users WHERE institution_id=%s AND is_active=1 ORDER BY full_name LIMIT 100", (iid,), default=[])
    stats = {
        'total': safe_query("SELECT COUNT(*) AS c FROM recognitions WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
        'this_month': safe_query("SELECT COUNT(*) AS c FROM recognitions WHERE institution_id=%s AND MONTH(awarded_at)=MONTH(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/tm_recognition.html', recent=recent, top_recipients=top_recipients, employees=employees, stats=stats)


@app.route('/talent/career-paths')
@login_required
@_require_hr_type('talent_management', 'generalist')
def tm_career_paths():
    iid = session.get('institution_id')
    employees = safe_query("""
        SELECT id, full_name, role, department, employee_code,
               TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years
        FROM users WHERE institution_id=%s AND is_active=1
        ORDER BY years DESC LIMIT 20
    """, (iid,), default=[])
    career_levels = [
        {'level': 'Entry Level', 'years': '0-2', 'count': sum(1 for e in employees if (e.get('years') or 0) <= 2)},
        {'level': 'Mid Level', 'years': '3-5', 'count': sum(1 for e in employees if 3 <= (e.get('years') or 0) <= 5)},
        {'level': 'Senior', 'years': '6-10', 'count': sum(1 for e in employees if 6 <= (e.get('years') or 0) <= 10)},
        {'level': 'Lead/Expert', 'years': '11+', 'count': sum(1 for e in employees if (e.get('years') or 0) >= 11)},
    ]
    return render_template('hr_types/tm_career_paths.html', employees=employees, career_levels=career_levels)

@app.route('/talent/succession')
@login_required
@_require_hr_type('talent_management', 'generalist')
def tm_succession():
    iid = session.get('institution_id')
    key_positions = safe_query("""
        SELECT id, full_name, role, department, employee_code,
               TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years
        FROM users 
        WHERE institution_id=%s AND is_active=1
        AND role IN ('manager','dept_head','hr_head','institution_manager','hr_officer')
        ORDER BY years DESC LIMIT 20
    """, (iid,), default=[])
    return render_template('hr_types/tm_succession.html', key_positions=key_positions)



@app.route('/comp/salary')
@app.route('/compensation/salary')
@login_required
@_require_hr_type('compensation_benefits', 'generalist')
def cb_salary():
    iid = session.get('institution_id')
    salaries = safe_query("""
        SELECT id, full_name, employee_code, department, role, salary, hire_date,
               TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years
        FROM users WHERE institution_id=%s AND salary IS NOT NULL AND salary > 0
        ORDER BY salary DESC LIMIT 50
    """, (iid,), default=[])
    stats = {
        'total_payroll': sum(float(s.get('salary') or 0) for s in salaries),
        'avg_salary': round(sum(float(s.get('salary') or 0) for s in salaries) / len(salaries), 2) if salaries else 0,
        'count': len(salaries),
    }
    return render_template('hr_types/cb_salary.html', salaries=salaries, stats=stats)

@app.route('/comp/equity')
@app.route('/compensation/equity')
@login_required
@_require_hr_type('compensation_benefits', 'generalist')
def cb_equity():
    iid = session.get('institution_id')
    by_dept = safe_query("""
        SELECT department, COUNT(*) AS emp_count, AVG(salary) AS avg_salary
        FROM users WHERE institution_id=%s AND is_active=1 AND salary > 0 AND department IS NOT NULL
        GROUP BY department ORDER BY avg_salary DESC LIMIT 10
    """, (iid,), default=[])
    by_gender = safe_query("""
        SELECT gender, COUNT(*) AS emp_count, AVG(salary) AS avg_salary
        FROM users WHERE institution_id=%s AND is_active=1 AND salary > 0
        GROUP BY gender ORDER BY avg_salary DESC
    """, (iid,), default=[])
    return render_template('hr_types/cb_equity.html', by_dept=by_dept, by_gender=by_gender)



@app.route('/comp/benefits')
@app.route('/compensation/benefits')
@login_required
@_require_hr_type('compensation_benefits', 'generalist')
def cb_benefits():
    iid = session.get('institution_id')
    enrollments = safe_query("""
        SELECT be.*, u.full_name AS employee_name, u.department
        FROM benefits_enrollment be LEFT JOIN users u ON u.id=be.employee_id
        WHERE be.institution_id=%s AND be.active=1 ORDER BY be.enrolled_at DESC LIMIT 50
    """, (iid,), default=[])
    employees = safe_query("SELECT id, full_name, department FROM users WHERE institution_id=%s AND is_active=1 ORDER BY full_name LIMIT 100", (iid,), default=[])
    stats = {
        'total_enrolled': len(enrollments),
        'total_cost': sum((e.get('employer_contribution') or 0) for e in enrollments),
        'by_type': {},
    }
    for e in enrollments:
        t = e.get('benefit_type', 'other')
        stats['by_type'][t] = stats['by_type'].get(t, 0) + 1
    return render_template('hr_types/cb_benefits.html', enrollments=enrollments, employees=employees, stats=stats)


@app.route('/comp/bonuses')
@app.route('/compensation/bonuses')
@login_required
@_require_hr_type('compensation_benefits', 'generalist')
def cb_bonuses():
    iid = session.get('institution_id')
    recent_bonuses = safe_query("""
        SELECT b.*, u.full_name AS employee_name, u.department
        FROM bonuses b LEFT JOIN users u ON u.id=b.employee_id
        WHERE b.institution_id=%s ORDER BY b.granted_at DESC LIMIT 30
    """, (iid,), default=[])
    employees = safe_query("SELECT id, full_name, department FROM users WHERE institution_id=%s AND is_active=1 ORDER BY full_name LIMIT 100", (iid,), default=[])
    stats = {
        'total_paid': safe_query("SELECT IFNULL(SUM(amount),0) AS c FROM bonuses WHERE institution_id=%s AND YEAR(granted_at)=YEAR(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
        'count_this_year': safe_query("SELECT COUNT(*) AS c FROM bonuses WHERE institution_id=%s AND YEAR(granted_at)=YEAR(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
        'avg_amount': safe_query("SELECT IFNULL(AVG(amount),0) AS c FROM bonuses WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/cb_bonuses.html', recent_bonuses=recent_bonuses, employees=employees, stats=stats)


@app.route('/comp/benchmarks')
@app.route('/compensation/benchmarks')
@login_required
@_require_hr_type('compensation_benefits', 'generalist')
def cb_benchmarks():
    return render_template('hr_types/cb_benchmarks.html')


# ─── EMPLOYEE RELATIONS (5 pages) ────────────────────────────────
@app.route('/relations/cases')
@login_required
@_require_hr_type('employee_relations', 'generalist')
def er_cases():
    iid = session.get('institution_id')
    open_cases = safe_query("""
        SELECT ec.*, u.full_name AS employee_name, u.department
        FROM er_cases ec LEFT JOIN users u ON u.id=ec.employee_id
        WHERE ec.institution_id=%s AND ec.status IN ('open','investigating')
        ORDER BY 
            CASE ec.priority WHEN 'urgent' THEN 1 WHEN 'high' THEN 2 WHEN 'medium' THEN 3 ELSE 4 END,
            ec.opened_at DESC LIMIT 30
    """, (iid,), default=[])
    resolved = safe_query("""
        SELECT ec.*, u.full_name AS employee_name
        FROM er_cases ec LEFT JOIN users u ON u.id=ec.employee_id
        WHERE ec.institution_id=%s AND ec.status IN ('resolved','closed')
        ORDER BY ec.resolved_at DESC LIMIT 10
    """, (iid,), default=[])
    employees = safe_query("SELECT id, full_name FROM users WHERE institution_id=%s AND is_active=1 LIMIT 100", (iid,), default=[])
    stats = {
        'open': len(open_cases),
        'urgent': sum(1 for c in open_cases if c.get('priority') == 'urgent'),
        'resolved_month': safe_query("SELECT COUNT(*) AS c FROM er_cases WHERE institution_id=%s AND status='resolved' AND MONTH(resolved_at)=MONTH(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/er_cases.html', open_cases=open_cases, resolved=resolved, employees=employees, stats=stats)


@app.route('/relations/grievances')
@login_required
@_require_hr_type('employee_relations', 'generalist')
def er_grievances():
    iid = session.get('institution_id')
    grievances = safe_query("""
        SELECT ec.*, u.full_name AS employee_name, u.department
        FROM er_cases ec LEFT JOIN users u ON u.id = ec.employee_id
        WHERE ec.institution_id=%s AND ec.case_type IN ('grievance','complaint','conflict')
        ORDER BY FIELD(ec.status,'open','investigating','escalated','resolved','closed'), ec.opened_at DESC LIMIT 50
    """, (iid,), default=[])
    employees = safe_query("""SELECT id, full_name, department FROM users
        WHERE institution_id=%s AND role='staff_member' AND is_active=1 ORDER BY full_name LIMIT 100""", (iid,), default=[])
    return render_template('hr_types/er_grievances.html', grievances=grievances, employees=employees)

@app.route('/relations/investigations')
@login_required
@_require_hr_type('employee_relations', 'generalist')
def er_investigations():
    iid = session.get('institution_id')
    investigations = safe_query("""
        SELECT ec.*, u.full_name AS employee_name, u.department
        FROM er_cases ec LEFT JOIN users u ON u.id = ec.employee_id
        WHERE ec.institution_id=%s AND ec.case_type IN ('investigation','harassment','disciplinary')
        AND ec.status NOT IN ('resolved','closed')
        ORDER BY FIELD(ec.priority,'urgent','high','medium','low'), ec.opened_at DESC LIMIT 50
    """, (iid,), default=[])
    employees = safe_query("""SELECT id, full_name, department FROM users
        WHERE institution_id=%s AND role='staff_member' AND is_active=1 ORDER BY full_name LIMIT 100""", (iid,), default=[])
    stats = {
        'total': len(investigations),
        'urgent': sum(1 for i in investigations if i.get('priority')=='urgent'),
        'investigating': sum(1 for i in investigations if i.get('status')=='investigating'),
    }
    return render_template('hr_types/er_investigations.html',
        investigations=investigations, employees=employees, stats=stats)

@app.route('/relations/exits')
@login_required
@_require_hr_type('employee_relations', 'generalist')
def er_exits():
    iid = session.get('institution_id')
    inactive = safe_query("""
        SELECT id, full_name, email, employee_code, department, role, hire_date,
               TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years
        FROM users 
        WHERE institution_id=%s AND is_active=0
        ORDER BY id DESC LIMIT 50
    """, (iid,), default=[])
    
    total_emps = safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0)
    total_exits = len(inactive)
    this_year = safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND is_active=0 AND YEAR(hire_date)=YEAR(NOW())", (iid,), one=True, default={'c':0}).get('c', 0)
    
    from datetime import datetime
    stats = {
        'total_exits': total_exits,
        'this_year': this_year,
        'current_year': datetime.now().year,
        'turnover_rate': round((total_exits / total_emps * 100), 1) if total_emps else 0,
    }
    
    return render_template('hr_types/er_exits.html', exits=inactive, stats=stats)



@app.route('/relations/policies')
@login_required
@_require_hr_type('employee_relations', 'generalist')
def er_policies():
    return render_template('hr_types/er_policies.html')


# ─── LD COURSE CATALOG (single source of truth) ───
LD_CATALOG = [
    {'icon': '💻', 'name': 'Python Advanced', 'category': 'technical', 'hours': 40},
    {'icon': '🗣️', 'name': 'Effective Communication', 'category': 'soft_skills', 'hours': 16},
    {'icon': '👔', 'name': 'Leadership Foundations', 'category': 'leadership', 'hours': 24},
    {'icon': '🛡️', 'name': 'Cybersecurity Awareness', 'category': 'compliance', 'hours': 8},
    {'icon': '📊', 'name': 'Data Analysis with Excel', 'category': 'technical', 'hours': 20},
    {'icon': '🎯', 'name': 'Time Management', 'category': 'soft_skills', 'hours': 12},
    {'icon': '🤝', 'name': 'Conflict Resolution', 'category': 'leadership', 'hours': 16},
    {'icon': '💼', 'name': 'Project Management (PMP Prep)', 'category': 'certification', 'hours': 60},
    {'icon': '🌐', 'name': 'Customer Service Excellence', 'category': 'soft_skills', 'hours': 14},
    {'icon': '🔐', 'name': 'GDPR & Data Privacy', 'category': 'compliance', 'hours': 6},
]

# ─── LEARNING & DEVELOPMENT (5 pages) ────────────────────────────────
@app.route('/ld/catalog')
@app.route('/learning/catalog')
@login_required
@_require_hr_type('learning_development', 'generalist')
def ld_catalog():
    return render_template('hr_types/ld_catalog.html', catalog=LD_CATALOG)

@app.route('/ld/skills')
@app.route('/learning/skills')
@login_required
@_require_hr_type('learning_development', 'generalist')
def ld_skills():
    iid = session.get('institution_id')
    completed = safe_query("""
        SELECT ta.*, u.full_name AS employee_name, u.department
        FROM training_assignments ta LEFT JOIN users u ON u.id=ta.employee_id
        WHERE ta.institution_id=%s AND ta.status='completed'
        ORDER BY ta.completed_at DESC LIMIT 50
    """, (iid,), default=[])
    by_category = {}
    for c in completed:
        cat = c.get('course_category', 'other')
        by_category[cat] = by_category.get(cat, 0) + 1
    stats = {
        'completed': len(completed),
        'categories': len(by_category),
    }
    return render_template('hr_types/ld_skills.html', completed=completed, by_category=by_category, stats=stats)


@app.route('/ld/assignments')
@app.route('/learning/assignments')
@login_required
@_require_hr_type('learning_development', 'generalist')
def ld_assignments():
    iid = session.get('institution_id')
    # Auto-mark overdue (deadline passed, not completed)
    execute("""UPDATE training_assignments SET status='overdue'
               WHERE institution_id=%s AND status IN ('assigned','in_progress')
               AND deadline IS NOT NULL AND deadline < CURDATE()""", (iid,))
    assignments = safe_query("""
        SELECT ta.*, u.full_name AS employee_name, u.department
        FROM training_assignments ta
        LEFT JOIN users u ON u.id = ta.employee_id
        WHERE ta.institution_id=%s AND ta.status != 'cancelled'
        ORDER BY ta.assigned_at DESC LIMIT 100
    """, (iid,), default=[])
    employees = safe_query("""SELECT id, full_name, department FROM users
        WHERE institution_id=%s AND role='staff_member' AND is_active=1
        ORDER BY full_name LIMIT 100""", (iid,), default=[])
    stats = {
        'total': len(assignments),
        'completed': sum(1 for a in assignments if a.get('status')=='completed'),
        'in_progress': sum(1 for a in assignments if a.get('status') in ('assigned','in_progress')),
        'overdue': sum(1 for a in assignments if a.get('status')=='overdue'),
    }
    return render_template('hr_types/ld_assignments.html',
        assignments=assignments, employees=employees, catalog=LD_CATALOG, stats=stats)

@app.route('/ld/certifications')
@app.route('/learning/certifications')
@login_required
@_require_hr_type('learning_development', 'generalist')
def ld_certifications():
    return render_template('hr_types/ld_certifications.html')

@app.route('/ld/gaps')
@app.route('/learning/gaps')
@login_required
@_require_hr_type('learning_development', 'generalist')
def ld_gaps():
    iid = session.get('institution_id')
    overdue = safe_query("""
        SELECT ta.*, u.full_name AS employee_name, u.department,
               DATEDIFF(NOW(), ta.deadline) AS days_overdue
        FROM training_assignments ta LEFT JOIN users u ON u.id=ta.employee_id
        WHERE ta.institution_id=%s AND ta.status NOT IN ('completed','cancelled')
        AND ta.deadline < CURDATE()
        ORDER BY ta.deadline ASC LIMIT 30
    """, (iid,), default=[])
    pending = safe_query("""
        SELECT ta.*, u.full_name AS employee_name, u.department
        FROM training_assignments ta LEFT JOIN users u ON u.id=ta.employee_id
        WHERE ta.institution_id=%s AND ta.status='assigned'
        ORDER BY ta.deadline ASC LIMIT 20
    """, (iid,), default=[])
    return render_template('hr_types/ld_gaps.html', overdue=overdue, pending=pending)


@app.route('/analyst/report/quarterly-churn/print')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_quarterly_churn_print():
    from datetime import datetime
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    risk_dist = safe_query("""
        SELECT 
            SUM(CASE WHEN risk_level='critical' THEN 1 ELSE 0 END) AS critical,
            SUM(CASE WHEN risk_level='high' THEN 1 ELSE 0 END) AS high,
            SUM(CASE WHEN risk_level='medium' THEN 1 ELSE 0 END) AS medium,
            SUM(CASE WHEN risk_level='low' THEN 1 ELSE 0 END) AS low
        FROM predictions WHERE institution_id=%s
    """, (iid,), one=True, default={'critical': 0, 'high': 0, 'medium': 0, 'low': 0})
    
    top_risk = safe_query("""
        SELECT employee_name, department, probability, risk_level, created_at
        FROM predictions WHERE institution_id=%s 
        ORDER BY probability DESC LIMIT 10
    """, (iid,), default=[])
    
    dept_data = safe_query("""
        SELECT COALESCE(department, 'Unassigned') AS dept, COUNT(*) AS total,
               SUM(CASE WHEN probability > 0.6 THEN 1 ELSE 0 END) AS at_risk
        FROM predictions WHERE institution_id=%s
        GROUP BY department ORDER BY total DESC LIMIT 8
    """, (iid,), default=[])
    
    total_predictions = sum([int(risk_dist.get(k, 0) or 0) for k in ['critical','high','medium','low']])
    total_at_risk = int(risk_dist.get('critical') or 0) + int(risk_dist.get('high') or 0)
    
    return render_template('hr_types/print_quarterly_churn.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        risk_dist=risk_dist, top_risk=top_risk, dept_data=dept_data,
        total_predictions=total_predictions, total_at_risk=total_at_risk
    )


@app.route('/analyst/report/workforce-demographics/print')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_workforce_print():
    from datetime import datetime
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    total = safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND role='staff_member'", (iid,), one=True, default={'c': 0}).get('c', 0)
    
    gender = safe_query("""
        SELECT 
            SUM(CASE WHEN gender='male' THEN 1 ELSE 0 END) AS male,
            SUM(CASE WHEN gender='female' THEN 1 ELSE 0 END) AS female,
            SUM(CASE WHEN gender='other' OR gender IS NULL THEN 1 ELSE 0 END) AS other
        FROM users WHERE institution_id=%s AND role='staff_member'
    """, (iid,), one=True, default={'male': 0, 'female': 0, 'other': 0})
    
    tenure = safe_query("""
        SELECT 
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) < 1 THEN 1 ELSE 0 END) AS lt_1,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) BETWEEN 1 AND 2 THEN 1 ELSE 0 END) AS y_1_3,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) BETWEEN 3 AND 4 THEN 1 ELSE 0 END) AS y_3_5,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) BETWEEN 5 AND 9 THEN 1 ELSE 0 END) AS y_5_10,
            SUM(CASE WHEN TIMESTAMPDIFF(YEAR, hire_date, NOW()) >= 10 THEN 1 ELSE 0 END) AS gt_10
        FROM users WHERE institution_id=%s AND hire_date IS NOT NULL
    """, (iid,), one=True, default={})
    
    dept_count = safe_query("""
        SELECT COALESCE(department, 'Unassigned') AS dept, COUNT(*) AS c
        FROM users WHERE institution_id=%s AND role='staff_member'
        GROUP BY department ORDER BY c DESC LIMIT 10
    """, (iid,), default=[])
    
    t = tenure or {}
    total_t = int(t.get('lt_1') or 0)+int(t.get('y_1_3') or 0)+int(t.get('y_3_5') or 0)+int(t.get('y_5_10') or 0)+int(t.get('gt_10') or 0)
    weighted = int(t.get('lt_1') or 0)*0.5+int(t.get('y_1_3') or 0)*2+int(t.get('y_3_5') or 0)*4+int(t.get('y_5_10') or 0)*7+int(t.get('gt_10') or 0)*12
    avg_tenure = round(weighted/total_t, 1) if total_t else 0
    
    return render_template('hr_types/print_workforce.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        total_employees=total, gender=gender, tenure=tenure,
        dept_count=dept_count, avg_tenure=avg_tenure
    )


@app.route('/analyst/report/engagement/print')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_engagement_print():
    from datetime import datetime
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    total_assess = safe_query("SELECT COUNT(*) AS c FROM employee_self_assessments WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0)
    
    avg_scores = safe_query("""
        SELECT AVG(js_score) AS js, AVG(wlb_score) AS wlb, AVG(mgr_score) AS mgr,
               AVG(cg_score) AS cg, AVG(cf_score) AS cf, AVG(em_score) AS em,
               AVG(overall_score) AS overall
        FROM employee_self_assessments WHERE institution_id=%s
    """, (iid,), one=True, default={})
    
    risk_dist = safe_query("""
        SELECT 
            SUM(CASE WHEN risk_level='critical' THEN 1 ELSE 0 END) AS critical,
            SUM(CASE WHEN risk_level='high' THEN 1 ELSE 0 END) AS high,
            SUM(CASE WHEN risk_level='medium' THEN 1 ELSE 0 END) AS medium,
            SUM(CASE WHEN risk_level='low' THEN 1 ELSE 0 END) AS low
        FROM employee_self_assessments WHERE institution_id=%s
    """, (iid,), one=True, default={})
    
    recent = safe_query("""
        SELECT a.overall_score, a.risk_level, a.created_at, u.full_name, u.department
        FROM employee_self_assessments a
        LEFT JOIN users u ON u.id = a.user_id
        WHERE a.institution_id=%s ORDER BY a.created_at DESC LIMIT 10
    """, (iid,), default=[])
    
    return render_template('hr_types/print_engagement.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        total_assessments=total_assess,
        avg_scores=avg_scores, risk_dist=risk_dist, recent=recent
    )


@app.route('/analyst/report/retention/print')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_retention_print():
    from datetime import datetime
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    total = safe_query("SELECT COUNT(*) AS c FROM intervention_history WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0)
    
    types_breakdown = safe_query("""
        SELECT intervention_type, COUNT(*) AS c, 
               AVG(impact_delta) AS avg_impact, AVG(cost_estimate) AS avg_cost
        FROM intervention_history WHERE institution_id=%s
        GROUP BY intervention_type ORDER BY c DESC
    """, (iid,), default=[])
    
    recent = safe_query("""
        SELECT intervention_type, description, applied_at,
               health_score_before, health_score_after, impact_delta, cost_estimate
        FROM intervention_history WHERE institution_id=%s ORDER BY applied_at DESC LIMIT 15
    """, (iid,), default=[])
    
    total_cost = safe_query("SELECT SUM(cost_estimate) AS s FROM intervention_history WHERE institution_id=%s", (iid,), one=True, default={'s': 0})
    avg_impact = safe_query("SELECT AVG(impact_delta) AS a FROM intervention_history WHERE institution_id=%s AND impact_delta IS NOT NULL", (iid,), one=True, default={'a': 0})
    
    return render_template('hr_types/print_retention.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        total_interventions=total, types_breakdown=types_breakdown, recent=recent,
        total_cost=float(total_cost.get('s') or 0),
        avg_impact=round(float(avg_impact.get('a') or 0), 1)
    )


@app.route('/analyst/report/department-snapshot/print')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_department_print():
    from datetime import datetime
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    departments = safe_query("""
        SELECT d.id, d.name, d.code, d.category,
               (SELECT COUNT(*) FROM users u WHERE u.department=d.name AND u.institution_id=%s) AS employee_count,
               (SELECT COUNT(*) FROM predictions p WHERE p.department=d.name AND p.institution_id=%s AND p.probability > 0.6) AS at_risk_count,
               (SELECT AVG(p.probability) FROM predictions p WHERE p.department=d.name AND p.institution_id=%s) AS avg_risk
        FROM departments d WHERE d.institution_id=%s
        ORDER BY employee_count DESC
    """, (iid, iid, iid, iid), default=[])
    
    total_emps = sum([(d.get('employee_count') or 0) for d in departments])
    total_at_risk = sum([(d.get('at_risk_count') or 0) for d in departments])
    
    return render_template('hr_types/print_department.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        departments=departments,
        total_departments=len(departments),
        total_employees=total_emps,
        total_at_risk=total_at_risk
    )


@app.route('/analyst/report/executive/print')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_executive_print():
    from datetime import datetime
    iid = session.get('institution_id')
    inst = safe_query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True, default={'name': 'Institution'})
    
    kpis = {
        'total_predictions': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0),
        'total_employees': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND role='staff_member'", (iid,), one=True, default={'c': 0}).get('c', 0),
        'departments': safe_query("SELECT COUNT(*) AS c FROM departments WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0),
        'assessments': safe_query("SELECT COUNT(*) AS c FROM employee_self_assessments WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0),
        'interventions': safe_query("SELECT COUNT(*) AS c FROM intervention_history WHERE institution_id=%s", (iid,), one=True, default={'c': 0}).get('c', 0),
        'at_risk': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND probability > 0.6", (iid,), one=True, default={'c': 0}).get('c', 0),
    }
    churn_rate = round((kpis['at_risk'] / kpis['total_predictions'] * 100), 1) if kpis['total_predictions'] else 0
    
    risk_dist = safe_query("""
        SELECT 
            SUM(CASE WHEN risk_level='critical' THEN 1 ELSE 0 END) AS critical,
            SUM(CASE WHEN risk_level='high' THEN 1 ELSE 0 END) AS high,
            SUM(CASE WHEN risk_level='medium' THEN 1 ELSE 0 END) AS medium,
            SUM(CASE WHEN risk_level='low' THEN 1 ELSE 0 END) AS low
        FROM predictions WHERE institution_id=%s
    """, (iid,), one=True, default={})
    
    dept_health = safe_query("""
        SELECT COALESCE(department, 'Unassigned') AS dept, COUNT(*) AS total,
               SUM(CASE WHEN probability > 0.6 THEN 1 ELSE 0 END) AS at_risk
        FROM predictions WHERE institution_id=%s
        GROUP BY department ORDER BY total DESC LIMIT 6
    """, (iid,), default=[])
    
    return render_template('hr_types/print_executive.html',
        institution_name=inst.get('name', 'Institution'),
        generated_at=datetime.now(),
        kpis=kpis, churn_rate=churn_rate,
        risk_dist=risk_dist, dept_health=dept_health
    )


# End Print Routes

# ═══════════════════════════════════════════════════════════
# ULTRA APIs - Production-Grade CRUD Endpoints
# ═══════════════════════════════════════════════════════════

# ─── LEAVE REQUESTS ─────────────────────────────────────────
@app.route('/api/leave/submit', methods=['POST'])
@login_required
def api_leave_submit():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        leave_type = request.form.get('leave_type', 'annual')
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        reason = request.form.get('reason', '')
        # Calculate days
        from datetime import datetime as dt
        sd = dt.strptime(start_date, '%Y-%m-%d')
        ed = dt.strptime(end_date, '%Y-%m-%d')
        days = max(1, (ed - sd).days + 1)
        execute("""
            INSERT INTO leave_requests (institution_id, employee_id, leave_type, start_date, end_date, days_requested, reason, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'pending')
        """, (iid, uid, leave_type, start_date, end_date, days, reason))
        return jsonify({'success': True, 'message': 'Leave request submitted successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/leave/<int:req_id>/approve', methods=['POST'])
@login_required
def api_leave_approve(req_id):
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        execute("""
            UPDATE leave_requests SET status='approved', reviewed_by=%s, reviewed_at=NOW()
            WHERE id=%s AND institution_id=%s
        """, (uid, req_id, iid))
        return jsonify({'success': True, 'message': 'Leave approved'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/leave/<int:req_id>/reject', methods=['POST'])
@login_required
def api_leave_reject(req_id):
    iid = session.get('institution_id')
    uid = session.get('user_id')
    notes = request.form.get('notes', '')
    try:
        execute("""
            UPDATE leave_requests SET status='rejected', reviewed_by=%s, reviewed_at=NOW(), review_notes=%s
            WHERE id=%s AND institution_id=%s
        """, (uid, notes, req_id, iid))
        return jsonify({'success': True, 'message': 'Leave rejected'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── ATTENDANCE ─────────────────────────────────────────────
@app.route('/api/attendance/checkin', methods=['POST'])
@login_required
def api_attendance_checkin():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        execute("""
            INSERT INTO attendance_log (institution_id, employee_id, attendance_date, check_in, status)
            VALUES (%s, %s, CURDATE(), NOW(), 'present')
            ON DUPLICATE KEY UPDATE check_in=IFNULL(check_in, NOW())
        """, (iid, uid))
        return jsonify({'success': True, 'message': 'Checked in successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/attendance/checkout', methods=['POST'])
@login_required
def api_attendance_checkout():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        execute("""
            UPDATE attendance_log 
            SET check_out=NOW(), 
                hours_worked=TIMESTAMPDIFF(MINUTE, check_in, NOW())/60.0
            WHERE employee_id=%s AND attendance_date=CURDATE() AND institution_id=%s
        """, (uid, iid))
        return jsonify({'success': True, 'message': 'Checked out successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── DOCUMENTS ──────────────────────────────────────────────

@app.route('/api/attendance/mark', methods=['POST'])
@login_required
def api_attendance_mark():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        emp_id = int(request.form.get('employee_id'))
        att_date = request.form.get('date')
        att_status = request.form.get('status', 'present')
        check_in = request.form.get('check_in') or None
        check_out = request.form.get('check_out') or None
        notes = request.form.get('notes', '')
        
        # Build datetime strings if times provided
        ci_dt = f"{att_date} {check_in}:00" if check_in else None
        co_dt = f"{att_date} {check_out}:00" if check_out else None
        
        # Calculate hours
        hours = 0
        if ci_dt and co_dt:
            try:
                from datetime import datetime as dt
                ci = dt.strptime(ci_dt, '%Y-%m-%d %H:%M:%S')
                co = dt.strptime(co_dt, '%Y-%m-%d %H:%M:%S')
                hours = (co - ci).total_seconds() / 3600
            except: pass
        
        execute("""
            INSERT INTO attendance_log (institution_id, employee_id, attendance_date, check_in, check_out, status, hours_worked, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE 
                check_in=VALUES(check_in), check_out=VALUES(check_out),
                status=VALUES(status), hours_worked=VALUES(hours_worked), notes=VALUES(notes)
        """, (iid, emp_id, att_date, ci_dt, co_dt, att_status, hours, notes))
        
        return jsonify({'success': True, 'message': 'Attendance recorded'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/attendance/bulk-mark-present', methods=['POST'])
@login_required
def api_attendance_bulk_mark():
    """Mark all active employees as present for given date (testing/quick action)"""
    iid = session.get('institution_id')
    try:
        att_date = request.form.get('date')
        if not att_date:
            from datetime import date
            att_date = date.today().isoformat()
        execute("""
            INSERT IGNORE INTO attendance_log (institution_id, employee_id, attendance_date, check_in, check_out, status, hours_worked)
            SELECT %s, id, %s, CONCAT(%s, ' 08:30:00'), CONCAT(%s, ' 17:00:00'), 'present', 8.5
            FROM users WHERE institution_id=%s AND is_active=1
        """, (iid, att_date, att_date, att_date, iid))
        return jsonify({'success': True, 'message': 'All staff marked present for ' + att_date})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/documents/generate', methods=['POST'])
@login_required
def api_documents_generate():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        emp_id = request.form.get('employee_id')
        doc_type = request.form.get('document_type', 'employment_letter')
        execute("""
            INSERT INTO generated_documents (institution_id, employee_id, document_type, generated_by)
            VALUES (%s, %s, %s, %s)
        """, (iid, emp_id, doc_type, uid))
        return jsonify({'success': True, 'message': 'Document generated', 'print_url': url_for('document_print', emp_id=emp_id, doc_type=doc_type)})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/document/print/<int:emp_id>/<doc_type>')
@login_required
def document_print(emp_id, doc_type):
    from datetime import datetime
    iid = session.get('institution_id')
    employee = safe_query("SELECT * FROM users WHERE id=%s AND institution_id=%s", (emp_id, iid), one=True, default={})
    institution = safe_query("SELECT * FROM institutions WHERE id=%s", (iid,), one=True, default={})
    return render_template('hr_types/print_document.html', 
        employee=employee, institution=institution, doc_type=doc_type,
        generated_at=datetime.now())


# ─── JOB POSTINGS ───────────────────────────────────────────
@app.route('/api/jobs/create', methods=['POST'])
@login_required
def api_jobs_create():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        title = request.form.get('title')
        dept = request.form.get('department', '')
        job_type = request.form.get('job_type', 'full_time')
        salary_min = float(request.form.get('salary_min') or 0)
        salary_max = float(request.form.get('salary_max') or 0)
        description = request.form.get('description', '')
        requirements = request.form.get('requirements', '')
        execute("""
            INSERT INTO job_postings (institution_id, title, department, job_type, salary_min, salary_max, description, requirements, posted_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (iid, title, dept, job_type, salary_min, salary_max, description, requirements, uid))
        return jsonify({'success': True, 'message': 'Job posted successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/jobs/<int:job_id>/close', methods=['POST'])
@login_required
def api_jobs_close(job_id):
    iid = session.get('institution_id')
    try:
        execute("UPDATE job_postings SET status='closed', closed_at=NOW() WHERE id=%s AND institution_id=%s", (job_id, iid))
        return jsonify({'success': True, 'message': 'Job closed'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

# ─── JOB DETAILS GET (V4.5) ─────────────────────────────────
@app.route('/api/jobs/<int:job_id>', methods=['GET'])
@login_required
def api_jobs_get(job_id):
    iid = session.get('institution_id')
    try:
        job = safe_query(
            "SELECT * FROM job_postings WHERE id=%s AND institution_id=%s",
            (job_id, iid), one=True, default=None
        )
        if not job:
            return jsonify({'success': False, 'message': 'Job not found'}), 404
        # Convert datetime fields to strings for JSON
        for k in ('posted_at', 'closed_at'):
            if job.get(k):
                job[k] = job[k].strftime('%Y-%m-%d %H:%M') if hasattr(job[k], 'strftime') else str(job[k])
        # Convert Decimal to float
        for k in ('salary_min', 'salary_max'):
            if job.get(k) is not None:
                job[k] = float(job[k])
        return jsonify({'success': True, 'job': job})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

# ─── RECRUITER V4.5: CANDIDATES, INTERVIEWS, ONBOARDING APIs ───
@app.route('/api/candidates/create', methods=['POST'])
@login_required
def api_candidates_create():
    iid = session.get('institution_id')
    try:
        full_name = request.form.get('full_name','').strip()
        if not full_name:
            return jsonify({'success': False, 'message': 'Full name is required'}), 400
        job_id = request.form.get('job_id') or None
        email = request.form.get('email','').strip() or None
        phone = request.form.get('phone','').strip() or None
        stage = request.form.get('stage','applied')
        exp = request.form.get('experience_years') or None
        salary = request.form.get('expected_salary') or None
        source = request.form.get('source','').strip() or None
        notes = request.form.get('notes','').strip() or None
        execute("""
            INSERT INTO candidates (institution_id, job_id, full_name, email, phone, stage, experience_years, expected_salary, source, notes)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (iid, job_id, full_name, email, phone, stage, exp, salary, source, notes))
        # Bump applicant_count on job if linked
        if job_id:
            execute("UPDATE job_postings SET applicant_count=COALESCE(applicant_count,0)+1 WHERE id=%s AND institution_id=%s", (job_id, iid))
        return jsonify({'success': True, 'message': 'Candidate added'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/candidates/<int:cid>/stage', methods=['POST'])
@login_required
def api_candidates_stage(cid):
    iid = session.get('institution_id')
    try:
        new_stage = request.form.get('stage') or (request.json or {}).get('stage')
        if new_stage not in ('applied','screening','interview','offer','hired','rejected'):
            return jsonify({'success': False, 'message': 'Invalid stage'}), 400
        execute("UPDATE candidates SET stage=%s, updated_at=NOW() WHERE id=%s AND institution_id=%s", (new_stage, cid, iid))
        return jsonify({'success': True, 'message': f'Moved to {new_stage}'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/candidates/<int:cid>', methods=['GET'])
@login_required
def api_candidates_get(cid):
    iid = session.get('institution_id')
    try:
        c = safe_query("""
            SELECT c.*, j.title AS job_title
            FROM candidates c LEFT JOIN job_postings j ON j.id=c.job_id
            WHERE c.id=%s AND c.institution_id=%s
        """, (cid, iid), one=True, default=None)
        if not c:
            return jsonify({'success': False, 'message': 'Candidate not found'}), 404
        for k in ('applied_at','updated_at'):
            if c.get(k):
                c[k] = c[k].strftime('%Y-%m-%d %H:%M') if hasattr(c[k],'strftime') else str(c[k])
        if c.get('expected_salary') is not None:
            c['expected_salary'] = float(c['expected_salary'])
        return jsonify({'success': True, 'candidate': c})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/interviews/schedule', methods=['POST'])
@login_required
def api_interviews_schedule():
    iid = session.get('institution_id')
    try:
        candidate_id = request.form.get('candidate_id')
        interview_date = request.form.get('interview_date')
        interviewer = request.form.get('interviewer_name','').strip() or None
        itype = request.form.get('interview_type','video')
        notes = request.form.get('notes','').strip() or None
        if not candidate_id or not interview_date:
            return jsonify({'success': False, 'message': 'Candidate and date required'}), 400
        execute("""
            INSERT INTO interviews (institution_id, candidate_id, interview_date, interviewer_name, interview_type, notes)
            VALUES (%s,%s,%s,%s,%s,%s)
        """, (iid, candidate_id, interview_date, interviewer, itype, notes))
        # Move candidate to 'interview' stage
        execute("UPDATE candidates SET stage='interview', updated_at=NOW() WHERE id=%s AND institution_id=%s", (candidate_id, iid))
        return jsonify({'success': True, 'message': 'Interview scheduled'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/interviews/<int:iid_>/complete', methods=['POST'])
@login_required
def api_interviews_complete(iid_):
    inst = session.get('institution_id')
    try:
        rating = request.form.get('rating') or (request.json or {}).get('rating')
        notes = request.form.get('notes') or (request.json or {}).get('notes')
        execute("""
            UPDATE interviews SET status='completed', rating=%s, notes=COALESCE(%s, notes)
            WHERE id=%s AND institution_id=%s
        """, (rating, notes, iid_, inst))
        return jsonify({'success': True, 'message': 'Interview marked completed'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/interviews/<int:iid_>/cancel', methods=['POST'])
@login_required
def api_interviews_cancel(iid_):
    inst = session.get('institution_id')
    try:
        execute("UPDATE interviews SET status='cancelled' WHERE id=%s AND institution_id=%s", (iid_, inst))
        return jsonify({'success': True, 'message': 'Interview cancelled'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/interviews/<int:iid_>', methods=['GET'])
@login_required
def api_interviews_get(iid_):
    inst = session.get('institution_id')
    try:
        i = safe_query("""
            SELECT i.*, c.full_name AS candidate_name, c.email AS candidate_email, c.phone AS candidate_phone
            FROM interviews i LEFT JOIN candidates c ON c.id=i.candidate_id
            WHERE i.id=%s AND i.institution_id=%s
        """, (iid_, inst), one=True, default=None)
        if not i:
            return jsonify({'success': False, 'message': 'Interview not found'}), 404
        for k in ('interview_date','created_at'):
            if i.get(k):
                i[k] = i[k].strftime('%Y-%m-%d %H:%M') if hasattr(i[k],'strftime') else str(i[k])
        return jsonify({'success': True, 'interview': i})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/onboarding/<int:user_id>/welcome', methods=['POST'])
@login_required
def api_onboarding_welcome(user_id):
    inst = session.get('institution_id')
    try:
        # Mark welcome step done (we use last_login_at as proxy or a status field)
        execute("UPDATE users SET is_active=1 WHERE id=%s AND institution_id=%s", (user_id, inst))
        return jsonify({'success': True, 'message': 'Welcome step recorded'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400
# ─── END RECRUITER V4.5 APIs ───



# ─── TRAINING ASSIGNMENTS ───────────────────────────────────
@app.route('/api/training/assign', methods=['POST'])
@login_required
def api_training_assign():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        emp_id = request.form.get('employee_id')
        course = request.form.get('course_name')
        category = request.form.get('course_category', 'other')
        deadline = request.form.get('deadline') or None
        execute("""
            INSERT INTO training_assignments (institution_id, employee_id, course_name, course_category, assigned_by, deadline)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (iid, emp_id, course, category, uid, deadline))
        # Notify the employee they have a new course (closes the L&D loop)
        try:
            notify(recipient_id=int(emp_id), notif_type='training_assigned',
                   title='New training assigned',
                   message=f'You have been assigned: {course}. Open My Training to start.',
                   related_url=url_for('my_training'), priority='medium')
        except Exception as _e:
            print(f"[training notify warning] {_e}")
        return jsonify({'success': True, 'message': 'Training assigned'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/training/<int:assign_id>/complete', methods=['POST'])
@login_required
def api_training_complete(assign_id):
    iid = session.get('institution_id')
    try:
        _exists = query("SELECT id FROM training_assignments WHERE id=%s AND institution_id=%s", (assign_id, iid), one=True)
        if not _exists:
            return jsonify({'success': False, 'message': 'Assignment not found'}), 404
        execute("""
            UPDATE training_assignments SET status='completed', progress_pct=100, completed_at=NOW()
            WHERE id=%s AND institution_id=%s
        """, (assign_id, iid))
        return jsonify({'success': True, 'message': 'Course marked complete'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── ER CASES ───────────────────────────────────────────────

@app.route('/api/training/<int:assign_id>/cancel', methods=['POST'])
@login_required
def api_training_cancel(assign_id):
    iid = session.get('institution_id')
    try:
        _exists = query("SELECT id FROM training_assignments WHERE id=%s AND institution_id=%s", (assign_id, iid), one=True)
        if not _exists:
            return jsonify({'success': False, 'message': 'Assignment not found'}), 404
        execute("UPDATE training_assignments SET status='cancelled' WHERE id=%s AND institution_id=%s", (assign_id, iid))
        return jsonify({'success': True, 'message': 'Assignment cancelled'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/er-case/create', methods=['POST'])
@login_required
def api_er_case_create():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        emp_id = request.form.get('employee_id')
        case_type = request.form.get('case_type', 'grievance')
        priority = request.form.get('priority', 'medium')
        subject = request.form.get('subject')
        description = request.form.get('description', '')
        execute("""
            INSERT INTO er_cases (institution_id, employee_id, case_type, priority, subject, description, opened_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (iid, emp_id, case_type, priority, subject, description, uid))
        return jsonify({'success': True, 'message': 'Case opened successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/er-case/<int:case_id>/resolve', methods=['POST'])
@login_required
def api_er_case_resolve(case_id):
    iid = session.get('institution_id')
    notes = request.form.get('notes', '')
    try:
        _exists = query("SELECT id FROM er_cases WHERE id=%s AND institution_id=%s", (case_id, iid), one=True)
        if not _exists:
            return jsonify({'success': False, 'message': 'Case not found'}), 404
        execute("""
            UPDATE er_cases SET status='resolved', resolved_at=NOW(), resolution_notes=%s
            WHERE id=%s AND institution_id=%s
        """, (notes, case_id, iid))
        return jsonify({'success': True, 'message': 'Case resolved'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── INTERVENTIONS (Real Approve/Reject) ────────────────────

@app.route('/api/er-case/<int:case_id>/status', methods=['POST'])
@login_required
def api_er_case_status(case_id):
    iid = session.get('institution_id')
    new_status = request.form.get('status', 'investigating')
    try:
        _exists = query("SELECT id FROM er_cases WHERE id=%s AND institution_id=%s", (case_id, iid), one=True)
        if not _exists:
            return jsonify({'success': False, 'message': 'Case not found'}), 404
        execute("UPDATE er_cases SET status=%s WHERE id=%s AND institution_id=%s", (new_status, case_id, iid))
        return jsonify({'success': True, 'message': f'Status updated to {new_status}'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/intervention/<int:int_id>/approve', methods=['POST'])
@login_required
def api_intervention_approve(int_id):
    iid = session.get('institution_id')
    try:
        # Mark as positive impact by adding note
        execute("""
            UPDATE intervention_history SET notes=CONCAT(IFNULL(notes, ''), '\n[APPROVED ', NOW(), ']')
            WHERE id=%s AND institution_id=%s
        """, (int_id, iid))
        return jsonify({'success': True, 'message': 'Intervention approved'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/intervention/<int:int_id>/reject', methods=['POST'])
@login_required
def api_intervention_reject(int_id):
    iid = session.get('institution_id')
    try:
        execute("""
            UPDATE intervention_history SET notes=CONCAT(IFNULL(notes, ''), '\n[REJECTED ', NOW(), ']')
            WHERE id=%s AND institution_id=%s
        """, (int_id, iid))
        return jsonify({'success': True, 'message': 'Intervention rejected'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── EMPLOYEE UPDATES (Salary, etc.) ────────────────────────
@app.route('/api/employee/<int:emp_id>/update-salary', methods=['POST'])
@login_required
def api_employee_update_salary(emp_id):
    iid = session.get('institution_id')
    try:
        new_salary = float(request.form.get('salary'))
        execute("UPDATE users SET salary=%s WHERE id=%s AND institution_id=%s", (new_salary, emp_id, iid))
        return jsonify({'success': True, 'message': 'Salary updated'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# End ULTRA APIs

@app.route('/my-attendance')
@login_required
def my_attendance():
    """Self check-in page accessible to ALL users (employees, HR, managers)"""
    from datetime import datetime, date, timedelta
    iid = session.get('institution_id')
    uid = session.get('user_id')
    
    # Get current user info
    user = safe_query("SELECT id, full_name, employee_code, department, role FROM users WHERE id=%s", (uid,), one=True, default={})
    
    # Today's record
    today_record = safe_query("""
        SELECT * FROM attendance_log 
        WHERE employee_id=%s AND attendance_date=CURDATE()
    """, (uid,), one=True, default=None)
    
    # Check if on approved leave today
    on_leave = safe_query("""
        SELECT * FROM leave_requests 
        WHERE employee_id=%s AND status='approved' 
        AND CURDATE() BETWEEN start_date AND end_date
    """, (uid,), one=True, default=None)
    
    # Last 7 days history
    history = safe_query("""
        SELECT a.*, 
               (SELECT 1 FROM leave_requests lr 
                WHERE lr.employee_id=%s AND lr.status='approved' 
                AND a.attendance_date BETWEEN lr.start_date AND lr.end_date LIMIT 1) AS on_leave
        FROM attendance_log a
        WHERE a.employee_id=%s AND a.attendance_date >= DATE_SUB(CURDATE(), INTERVAL 14 DAY)
        ORDER BY a.attendance_date DESC LIMIT 14
    """, (uid, uid), default=[])
    
    # Calculate monthly stats
    month_stats = safe_query("""
        SELECT 
            COUNT(*) AS days_present,
            SUM(hours_worked) AS total_hours,
            AVG(hours_worked) AS avg_hours
        FROM attendance_log 
        WHERE employee_id=%s 
        AND MONTH(attendance_date)=MONTH(NOW()) 
        AND YEAR(attendance_date)=YEAR(NOW())
        AND status IN ('present', 'remote')
    """, (uid,), one=True, default={'days_present': 0, 'total_hours': 0, 'avg_hours': 0})
    
    # Pending leave requests
    pending_leave = safe_query("""
        SELECT * FROM leave_requests 
        WHERE employee_id=%s AND status='pending' 
        ORDER BY requested_at DESC LIMIT 5
    """, (uid,), default=[])
    
    return render_template('my_attendance.html',
        user=user, today_record=today_record, on_leave=on_leave,
        history=history, month_stats=month_stats, pending_leave=pending_leave,
        today_str=date.today().strftime('%A, %B %d, %Y'),
        current_time=datetime.now().strftime('%H:%M'))




# ═══════════════════════════════════════════════════════════════
# ULTRA: Missing Routes
# ═══════════════════════════════════════════════════════════════

# === V40_DISABLED_DUPLICATE START (was /recruiter/new-hires) ===
# @app.route('/recruiter/new-hires')
# @login_required
# @_require_hr_type('recruiter', 'generalist')
# def rec_newhires():
#     iid = session.get('institution_id')
#     new_hires = safe_query("""
#         SELECT id, full_name, email, employee_code, department, role, hire_date,
#                DATEDIFF(NOW(), hire_date) AS days_since_hire
#         FROM users 
#         WHERE institution_id=%s AND hire_date >= DATE_SUB(NOW(), INTERVAL 90 DAY)
#         ORDER BY hire_date DESC LIMIT 30
#     """, (iid,), default=[])
#     stats = {
#         'last_30d': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND hire_date >= DATE_SUB(NOW(), INTERVAL 30 DAY)", (iid,), one=True, default={'c':0}).get('c', 0),
#         'last_90d': len(new_hires),
#         'this_year': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND YEAR(hire_date)=YEAR(NOW())", (iid,), one=True, default={'c':0}).get('c', 0),
#     }
#     return render_template('hr_types/rec_newhires.html', new_hires=new_hires, stats=stats)


# === V40_DISABLED_DUPLICATE END ===
@app.route('/business-partner/dashboard')
@login_required
@_require_hr_type('business_partner', 'generalist')
def hrbp_dashboard():
    iid = session.get('institution_id')
    # Overall metrics
    total_emps = safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND is_active=1", (iid,), one=True, default={'c':0}).get('c', 0)
    high_risk = safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND risk_level IN ('high','critical')", (iid,), one=True, default={'c':0}).get('c', 0)
    interventions_active = safe_query("SELECT COUNT(*) AS c FROM intervention_history WHERE institution_id=%s AND applied_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)", (iid,), one=True, default={'c':0}).get('c', 0)
    
    # Top departments by risk
    risky_depts = safe_query("""
        SELECT department, COUNT(*) AS at_risk_count, AVG(probability) AS avg_prob
        FROM predictions WHERE institution_id=%s AND risk_level IN ('high','critical')
        GROUP BY department ORDER BY at_risk_count DESC LIMIT 5
    """, (iid,), default=[])
    
    # Recent activity
    recent_interventions = safe_query("""
        SELECT ih.*, u.full_name AS employee_name
        FROM intervention_history ih
        LEFT JOIN users u ON u.id=ih.employee_profile_id
        WHERE ih.institution_id=%s ORDER BY ih.applied_at DESC LIMIT 8
    """, (iid,), default=[])
    
    stats = {
        'total_emps': total_emps, 'high_risk': high_risk,
        'interventions_active': interventions_active,
        'risk_rate': round((high_risk/total_emps*100), 1) if total_emps else 0,
    }
    return render_template('hr_types/hrbp_dashboard.html', stats=stats, risky_depts=risky_depts, recent_interventions=recent_interventions)



# ─── ANALYST PAGES (V4.5) ───────────────────────────────────
@app.route('/analyst/advanced')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_advanced():
    iid = session.get('institution_id')
    total_emps = safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0)
    at_risk_count = safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND probability>0.6", (iid,), one=True, default={'c':0}).get('c', 0)
    total_pred = safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0)
    churn_rate = round((at_risk_count / total_pred * 100) if total_pred else 0, 1)
    avg_health_score = safe_query("SELECT IFNULL(AVG(assessment_score),0) AS a FROM users WHERE institution_id=%s", (iid,), one=True, default={'a':0}).get('a', 0)
    avg_health_score = round(float(avg_health_score or 0), 1)
    dept_rows = safe_query("""
        SELECT department AS name, COUNT(*) AS total,
               SUM(CASE WHEN probability>0.6 THEN 1 ELSE 0 END) AS at_risk
        FROM predictions WHERE institution_id=%s AND department IS NOT NULL
        GROUP BY department ORDER BY total DESC LIMIT 15
    """, (iid,), default=[])
    dept_stats = [{'name': r['name'], 'total': int(r['total']), 'at_risk': int(r['at_risk'] or 0)} for r in dept_rows]
    tenure_dist = [
        {'label': '0-2 yrs', 'count': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND TIMESTAMPDIFF(YEAR,hire_date,NOW())<=2", (iid,), one=True, default={'c':0}).get('c',0)},
        {'label': '3-5 yrs', 'count': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND TIMESTAMPDIFF(YEAR,hire_date,NOW()) BETWEEN 3 AND 5", (iid,), one=True, default={'c':0}).get('c',0)},
        {'label': '6-10 yrs', 'count': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND TIMESTAMPDIFF(YEAR,hire_date,NOW()) BETWEEN 6 AND 10", (iid,), one=True, default={'c':0}).get('c',0)},
        {'label': '11+ yrs', 'count': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND TIMESTAMPDIFF(YEAR,hire_date,NOW())>=11", (iid,), one=True, default={'c':0}).get('c',0)},
    ]
    monthly_trend = [{'month': r['m'], 'count': int(r['c'])} for r in safe_query("""
        SELECT DATE_FORMAT(created_at,'%%Y-%%m') AS m, COUNT(*) AS c
        FROM predictions WHERE institution_id=%s GROUP BY m ORDER BY m DESC LIMIT 6
    """, (iid,), default=[])][::-1]
    return render_template('hr_types/an_advanced.html',
        total_emps=total_emps, at_risk_count=at_risk_count, churn_rate=churn_rate,
        avg_health_score=avg_health_score, dept_stats=dept_stats,
        tenure_dist=tenure_dist, monthly_trend=monthly_trend)

@app.route('/analyst/ml-insights')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_ml_insights():
    iid = session.get('institution_id')
    total_predictions = safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0)
    last_pred = safe_query("SELECT MAX(created_at) AS d FROM predictions WHERE institution_id=%s", (iid,), one=True, default={'d':None})
    last_prediction_date = last_pred.get('d') if last_pred else None
    tp = safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND probability>0.6 AND churn_prediction=1", (iid,), one=True, default={'c':0}).get('c', 0)
    fp = safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND probability>0.6 AND churn_prediction=0", (iid,), one=True, default={'c':0}).get('c', 0)
    fn = safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND probability<=0.6 AND churn_prediction=1", (iid,), one=True, default={'c':0}).get('c', 0)
    tn = safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND probability<=0.6 AND churn_prediction=0", (iid,), one=True, default={'c':0}).get('c', 0)
    cm_data = {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn}
    confidence_dist = {
        'bucket_0_20': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND probability<0.2", (iid,), one=True, default={'c':0}).get('c', 0),
        'bucket_20_40': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND probability>=0.2 AND probability<0.4", (iid,), one=True, default={'c':0}).get('c', 0),
        'bucket_40_60': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND probability>=0.4 AND probability<0.6", (iid,), one=True, default={'c':0}).get('c', 0),
        'bucket_60_80': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND probability>=0.6 AND probability<0.8", (iid,), one=True, default={'c':0}).get('c', 0),
        'bucket_80_100': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s AND probability>=0.8", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/an_ml_insights.html',
        total_predictions=total_predictions, rf_accuracy=97, nn_accuracy=93,
        ensemble_accuracy=95, feature_count=16, training_rows=500,
        last_prediction_date=last_prediction_date, cm_data=cm_data,
        confidence_dist=confidence_dist)

@app.route('/analyst/reports')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_reports():
    iid = session.get('institution_id')
    counts = {
        'predictions': safe_query("SELECT COUNT(*) AS c FROM predictions WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
        'employees': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
        'departments': safe_query("SELECT COUNT(*) AS c FROM departments WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0),
        'assessments': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND assessment_score>0", (iid,), one=True, default={'c':0}).get('c', 0),
    }
    return render_template('hr_types/an_reports.html', counts=counts)

@app.route('/analyst/exports')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_exports():
    iid = session.get('institution_id')
    def info(table, has_date=True):
        c = safe_query(f"SELECT COUNT(*) AS c FROM {table} WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c', 0)
        last = None
        if has_date:
            col = 'created_at'
            r = safe_query(f"SELECT MAX({col}) AS d FROM {table} WHERE institution_id=%s", (iid,), one=True, default={'d':None})
            last = r.get('d') if r else None
        return {'c': c, 'last': last}
    exports_info = {
        'predictions': info('predictions'),
        'employees': info('users'),
        'assessments': {'c': safe_query("SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND assessment_score>0", (iid,), one=True, default={'c':0}).get('c',0), 'last': None},
        'interventions': info('intervention_history'),
        'departments': {'c': safe_query("SELECT COUNT(*) AS c FROM departments WHERE institution_id=%s", (iid,), one=True, default={'c':0}).get('c',0), 'last': None},
    }
    return render_template('hr_types/an_exports.html', exports_info=exports_info)

@app.route('/analyst/features')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_features():
    features = [
        {'name': 'Years at Company', 'importance': 14.2, 'category': 'tenure'},
        {'name': 'Monthly Salary', 'importance': 12.8, 'category': 'compensation'},
        {'name': 'Job Satisfaction', 'importance': 11.5, 'category': 'engagement'},
        {'name': 'Work-Life Balance', 'importance': 9.7, 'category': 'engagement'},
        {'name': 'Distance From Home', 'importance': 8.3, 'category': 'logistics'},
        {'name': 'Years Since Promotion', 'importance': 7.9, 'category': 'growth'},
        {'name': 'Training Hours', 'importance': 6.8, 'category': 'development'},
        {'name': 'Overtime', 'importance': 6.2, 'category': 'workload'},
        {'name': 'Years With Manager', 'importance': 5.4, 'category': 'relationship'},
        {'name': 'Age', 'importance': 4.8, 'category': 'demographic'},
        {'name': 'Stock Options', 'importance': 3.9, 'category': 'compensation'},
        {'name': 'Num Companies', 'importance': 3.2, 'category': 'history'},
        {'name': 'Education Level', 'importance': 2.8, 'category': 'demographic'},
        {'name': 'Marital Status', 'importance': 2.1, 'category': 'demographic'},
        {'name': 'Business Travel', 'importance': 1.8, 'category': 'logistics'},
        {'name': 'Gender', 'importance': 0.6, 'category': 'demographic'},
    ]
    return render_template('hr_types/an_features.html', features=features)
# ─── END ANALYST PAGES ───

# ─── ANALYST REPORT ALIASES (V4.5) ──────────────────────────
@app.route('/analyst/report/quarterly-churn')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_quarterly_churn():
    return an_report_quarterly_churn_print()

@app.route('/analyst/report/workforce')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_workforce():
    return an_report_workforce_print()

@app.route('/analyst/report/engagement-view')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_engagement():
    return an_report_engagement_print()

@app.route('/analyst/report/retention-view')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_retention():
    return an_report_retention_print()

@app.route('/analyst/report/department')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_department():
    return an_report_department_print()

@app.route('/analyst/report/executive-view')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_report_executive():
    return an_report_executive_print()

@app.route('/analyst/export/csv')
@login_required
@_require_hr_type('analyst', 'generalist')
def an_export_csv():
    import csv, io
    from flask import Response
    iid = session.get('institution_id')
    rows = safe_query("SELECT employee_name, department, probability, risk_level, created_at FROM predictions WHERE institution_id=%s ORDER BY created_at DESC LIMIT 500", (iid,), default=[])
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Employee', 'Department', 'Probability', 'Risk Level', 'Date'])
    for r in rows:
        writer.writerow([r.get('employee_name',''), r.get('department',''), r.get('probability',''), r.get('risk_level',''), r.get('created_at','')])
    return Response(output.getvalue(), mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=predictions_export.csv'})
# ─── END ANALYST REPORT ALIASES ───







@app.route('/api/candidate/create', methods=['POST'])
@login_required
def api_candidate_create():
    iid = session.get('institution_id')
    try:
        execute("""
            INSERT INTO candidates (institution_id, job_id, full_name, email, phone, experience_years, expected_salary, source, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (iid, request.form.get('job_id') or None, request.form.get('full_name'),
              request.form.get('email'), request.form.get('phone'),
              int(request.form.get('experience_years') or 0),
              float(request.form.get('expected_salary') or 0),
              request.form.get('source'), request.form.get('notes')))
        return jsonify({'success': True, 'message': 'Candidate added'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/candidate/<int:cid>/stage', methods=['POST'])
@login_required
def api_candidate_stage(cid):
    iid = session.get('institution_id')
    try:
        new_stage = request.form.get('stage')
        execute("UPDATE candidates SET stage=%s WHERE id=%s AND institution_id=%s", (new_stage, cid, iid))
        return jsonify({'success': True, 'message': f'Moved to {new_stage}'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/interview/schedule', methods=['POST'])
@login_required
def api_interview_schedule():
    iid = session.get('institution_id')
    try:
        execute("""
            INSERT INTO interviews (institution_id, candidate_id, interview_date, interviewer_name, interview_type, notes)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (iid, int(request.form.get('candidate_id')),
              request.form.get('interview_date'),
              request.form.get('interviewer_name'),
              request.form.get('interview_type', 'video'),
              request.form.get('notes')))
        return jsonify({'success': True, 'message': 'Interview scheduled'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/interview/<int:iid_>/complete', methods=['POST'])
@login_required
def api_interview_complete(iid_):
    iid = session.get('institution_id')
    try:
        execute("""
            UPDATE interviews SET status='completed', rating=%s, notes=CONCAT(IFNULL(notes,''), '\n', %s)
            WHERE id=%s AND institution_id=%s
        """, (int(request.form.get('rating') or 0), request.form.get('notes', ''), iid_, iid))
        return jsonify({'success': True, 'message': 'Interview completed'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/recognition/give', methods=['POST'])
@login_required
def api_recognition_give():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        execute("""
            INSERT INTO recognitions (institution_id, employee_id, given_by, award_type, title, message, points)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (iid, int(request.form.get('employee_id')), uid,
              request.form.get('award_type', 'outstanding'),
              request.form.get('title'),
              request.form.get('message'),
              int(request.form.get('points') or 10)))
        return jsonify({'success': True, 'message': 'Recognition given!'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/bonus/grant', methods=['POST'])
@login_required
def api_bonus_grant():
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        execute("""
            INSERT INTO bonuses (institution_id, employee_id, bonus_type, amount, reason, approved_by)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (iid, int(request.form.get('employee_id')),
              request.form.get('bonus_type', 'performance'),
              float(request.form.get('amount')),
              request.form.get('reason'), uid))
        return jsonify({'success': True, 'message': 'Bonus granted'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/benefit/enroll', methods=['POST'])
@login_required
def api_benefit_enroll():
    iid = session.get('institution_id')
    try:
        execute("""
            INSERT INTO benefits_enrollment (institution_id, employee_id, benefit_type, plan_name, monthly_cost, employer_contribution)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (iid, int(request.form.get('employee_id')),
              request.form.get('benefit_type'),
              request.form.get('plan_name'),
              float(request.form.get('monthly_cost') or 0),
              float(request.form.get('employer_contribution') or 0)))
        return jsonify({'success': True, 'message': 'Benefit enrolled'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400



# ═══════════════════════════════════════════════════════════════
# WORKFLOW: Staff + Department Head + HR Decisions
# ═══════════════════════════════════════════════════════════════

def notify(recipient_id, notif_type, title, message, related_employee_id=None, related_url=None, priority='medium'):
    """Send in-app notification to a user. recipient_id maps to notifications.user_id."""
    try:
        iid = session.get('institution_id')
        execute("""
            INSERT INTO notifications 
            (institution_id, user_id, notification_type, title, message, related_employee_id, related_url, priority)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (iid, recipient_id, notif_type, title, message, related_employee_id, related_url, priority))
        return True
    except Exception as e:
        print(f"[notify error] {e}")
        return False


# ─── STAFF MEMBER ROUTES ───────────────────────────────────────


@app.route('/api/benefit/<int:benefit_id>/remove', methods=['POST'])
@login_required
def api_benefit_remove(benefit_id):
    """Soft-delete a benefit enrollment (active=0)."""
    iid = session.get('institution_id')
    try:
        _exists = query("SELECT id FROM benefits_enrollment WHERE id=%s AND institution_id=%s", (benefit_id, iid), one=True)
        if not _exists:
            return jsonify({'success': False, 'message': 'Benefit not found'}), 404
        execute("UPDATE benefits_enrollment SET active=0 WHERE id=%s AND institution_id=%s", (benefit_id, iid))
        return jsonify({'success': True})
    except Exception as e:
        log.error(f"benefit remove error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500



@app.route('/api/benefit/<int:benefit_id>/update', methods=['POST'])
@login_required
def api_benefit_update(benefit_id):
    """Update a benefit enrollment."""
    iid = session.get('institution_id')
    try:
        execute("""UPDATE benefits_enrollment SET benefit_type=%s, plan_name=%s, monthly_cost=%s, employer_contribution=%s
                   WHERE id=%s AND institution_id=%s""",
                (request.form.get('benefit_type'), request.form.get('plan_name'),
                 float(request.form.get('monthly_cost') or 0),
                 float(request.form.get('employer_contribution') or 0),
                 benefit_id, iid))
        return jsonify({'success': True, 'message': 'Benefit updated'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/bonus/<int:bonus_id>/update', methods=['POST'])
@login_required
def api_bonus_update(bonus_id):
    """Update a bonus."""
    iid = session.get('institution_id')
    try:
        execute("""UPDATE bonuses SET bonus_type=%s, amount=%s, reason=%s
                   WHERE id=%s AND institution_id=%s""",
                (request.form.get('bonus_type', 'performance'),
                 float(request.form.get('amount')),
                 request.form.get('reason'), bonus_id, iid))
        return jsonify({'success': True, 'message': 'Bonus updated'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/my-assessment')
@login_required
def my_assessment():
    """Staff self-assessment form"""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    user = safe_query("SELECT * FROM users WHERE id=%s", (uid,), one=True, default={})
    
    # Check if assessment already submitted recently (within 30 days)
    recent = safe_query("""
        SELECT * FROM employee_self_assessments 
        WHERE user_id=%s AND created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
        ORDER BY created_at DESC LIMIT 1
    """, (uid,), one=True, default=None)
    
    # Past assessments
    history = safe_query("""
        SELECT id, overall_score, risk_level, workflow_status, created_at
        FROM employee_self_assessments 
        WHERE user_id=%s 
        ORDER BY created_at DESC LIMIT 10
    """, (uid,), default=[])
    
    return render_template('staff/my_assessment.html', 
                          user=user, recent=recent, history=history)


@app.route('/api/assessment/submit', methods=['POST'])
@login_required
def api_assessment_submit():
    """Submit a self-assessment"""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    
    try:
        # Get all question scores
        scores = {}
        for key in ['js_q1','js_q2','js_q3','wlb_q1','wlb_q2','mgr_q1','mgr_q2',
                   'cg_q1','cg_q2','cf_q1','em_q1','em_q2']:
            scores[key] = int(request.form.get(key, 3))
        
        open_feedback = request.form.get('open_feedback', '').strip()
        
        # Calculate dimension scores (average of 1-5 questions)
        js_score = (scores['js_q1'] + scores['js_q2'] + scores['js_q3']) / 3
        wlb_score = (scores['wlb_q1'] + scores['wlb_q2']) / 2
        mgr_score = (scores['mgr_q1'] + scores['mgr_q2']) / 2
        cg_score = (scores['cg_q1'] + scores['cg_q2']) / 2
        cf_score = scores['cf_q1']
        em_score = (scores['em_q1'] + scores['em_q2']) / 2
        
        overall_score = (js_score + wlb_score + mgr_score + cg_score + cf_score + em_score) / 6
        
        # Risk level
        if overall_score >= 4: risk_level = 'low'
        elif overall_score >= 3: risk_level = 'medium'
        elif overall_score >= 2: risk_level = 'high'
        else: risk_level = 'critical'
        
        # Insert
        execute("""
            INSERT INTO employee_self_assessments 
            (user_id, institution_id, js_q1, js_q2, js_q3, wlb_q1, wlb_q2,
             mgr_q1, mgr_q2, cg_q1, cg_q2, cf_q1, em_q1, em_q2,
             open_feedback, overall_score, js_score, wlb_score, mgr_score,
             cg_score, cf_score, em_score, risk_level, workflow_status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, 'submitted')
        """, (uid, iid, scores['js_q1'], scores['js_q2'], scores['js_q3'],
              scores['wlb_q1'], scores['wlb_q2'], scores['mgr_q1'], scores['mgr_q2'],
              scores['cg_q1'], scores['cg_q2'], scores['cf_q1'], scores['em_q1'], scores['em_q2'],
              open_feedback, overall_score, js_score, wlb_score, mgr_score,
              cg_score, cf_score, em_score, risk_level))
        
        # Find user's department head and notify them
        user = safe_query("SELECT full_name, department FROM users WHERE id=%s", (uid,), one=True, default={})
        dept_head = safe_query("""
            SELECT id, full_name FROM users 
            WHERE institution_id=%s AND role='dept_head' AND department=%s
            LIMIT 1
        """, (iid, user.get('department')), one=True, default=None)
        
        if dept_head:
            notify(
                recipient_id=dept_head['id'],
                notif_type='assessment_submitted',
                title=f"New self-assessment from {user.get('full_name')}",
                message=f"Risk level: {risk_level.upper()}. Please review.",
                related_employee_id=uid,
                related_url=url_for('dh_reviews'),
                priority='high' if risk_level in ['high','critical'] else 'medium'
            )
        
        return jsonify({'success': True, 'message': 'Assessment submitted successfully',
                       'risk_level': risk_level, 'score': round(overall_score, 2)})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/my-profile')
@login_required
def my_profile():
    """Staff home — richer dashboard with radar, trend, next actions."""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))

    def _g(row, key, default=None):
        if row is None:
            return default
        if isinstance(row, dict):
            return row.get(key, default)
        try:
            return row[key]
        except (KeyError, IndexError, TypeError):
            return default

    def _num(v, d=0.0):
        try:
            return float(v) if v is not None else d
        except (TypeError, ValueError):
            return d

    # ── Robust user fetch: try multiple shapes ──
    user = {}
    try:
        u_row = safe_query(
            "SELECT id, full_name, email, role, employee_code, phone, department_id, institution_id FROM users WHERE id = %s",
            (user_id,), one=True
        )
        if isinstance(u_row, dict):
            user = dict(u_row)
        elif u_row:
            cols = ['id','full_name','email','role','employee_code','phone','department_id','institution_id']
            user = dict(zip(cols, u_row))
    except Exception as _e:
        print(f"[my_profile] user fetch error: {_e}")

    # Backfill role from session as safety net
    if not user.get('role'):
        user['role'] = session.get('role', 'staff_member')
    if not user.get('full_name'):
        user['full_name'] = session.get('full_name') or session.get('user_name') or 'Staff member'

    # Enrich with department name (separate query — never fails the page)
    if user.get('department_id'):
        try:
            d_row = safe_query("SELECT name FROM departments WHERE id = %s",
                              (user['department_id'],), one=True)
            if isinstance(d_row, dict):
                user['dept_name'] = d_row.get('name')
            elif d_row:
                user['dept_name'] = d_row[0]
        except Exception:
            pass

    # Enrich with institution name
    if user.get('institution_id'):
        try:
            i_row = safe_query("SELECT short_name, full_name FROM institutions WHERE id = %s",
                              (user['institution_id'],), one=True)
            if isinstance(i_row, dict):
                user['inst_short'] = i_row.get('short_name')
                user['inst_full'] = i_row.get('full_name')
            elif i_row:
                user['inst_short'] = i_row[0]
                user['inst_full'] = i_row[1] if len(i_row) > 1 else None
        except Exception:
            pass

    print(f"[my_profile] DEBUG user keys: {list(user.keys())}, full_name={user.get('full_name')!r}, role={user.get('role')!r}")

    # Latest assessment + scores
    latest = safe_query("""
        SELECT id, created_at, overall_score, risk_level, workflow_status,
               purpose_score, clarity_score, growth_score, empowerment_score,
               connection_score, wellbeing_score, respect_feedback_score,
               js_score, wlb_score, mgr_score, cg_score, cf_score, em_score
        FROM employee_self_assessments
        WHERE user_id = %s AND COALESCE(archived_by_staff, 0) = 0
        ORDER BY created_at DESC
        LIMIT 1
    """, (user_id,), one=True)
    latest_dict = latest if isinstance(latest, dict) else {}

    # Score trend — last 6 assessments
    trend_rows = safe_query("""
        SELECT id, created_at, overall_score, risk_level
        FROM employee_self_assessments
        WHERE user_id = %s AND COALESCE(archived_by_staff, 0) = 0
        ORDER BY created_at DESC
        LIMIT 6
    """, (user_id,)) or []
    trend = []
    for r in trend_rows:
        trend.append({
            'id': _g(r, 'id'),
            'date': _g(r, 'created_at'),
            'score': _num(_g(r, 'overall_score')),
            'risk': _g(r, 'risk_level') or 'low',
        })
    trend.reverse()  # chronological

    # Count submissions
    cnt_row = safe_query(
        "SELECT COUNT(*) AS c FROM employee_self_assessments WHERE user_id = %s AND COALESCE(archived_by_staff, 0) = 0",
        (user_id,), one=True
    )
    total_submissions = _g(cnt_row, 'c', 0) if isinstance(cnt_row, dict) else (cnt_row[0] if cnt_row else 0)

    # Pending performance (latest assessment without perf)
    pending_perf = None
    if latest_dict:
        perf_check = safe_query("""
            SELECT id, is_complete, is_draft
            FROM employee_performance_self
            WHERE assessment_id = %s
        """, (latest_dict.get('id'),), one=True)
        if not perf_check or not _g(perf_check, 'is_complete'):
            pending_perf = latest_dict.get('id')

    # HoD feedback (if any review exists)
    hod_feedback = None
    if latest_dict:
        try:
            fb = safe_query("""
                SELECT decision, notes, reviewed_at
                FROM hod_parallel_assessment
                WHERE assessment_id = %s
                ORDER BY id DESC LIMIT 1
            """, (latest_dict.get('id'),), one=True)
            if fb:
                hod_feedback = {
                    'decision': _g(fb, 'decision'),
                    'notes': _g(fb, 'notes'),
                    'reviewed_at': _g(fb, 'reviewed_at'),
                }
        except Exception:
            pass

    # Recent docs (across all assessments) - top 4
    docs_recent = safe_query("""
        SELECT ad.id, ad.file_name, ad.doc_type, ad.detected_type,
               ad.uploaded_at, ad.mime_type, ad.type_matches_claim
        FROM assessment_documents ad
        JOIN employee_self_assessments esa ON esa.id = ad.assessment_id
        WHERE esa.user_id = %s
        ORDER BY ad.uploaded_at DESC
        LIMIT 4
    """, (user_id,)) or []
    recent_docs = []
    for d in docs_recent:
        recent_docs.append({
            'id': _g(d, 'id'),
            'file_name': _g(d, 'file_name'),
            'doc_type': _g(d, 'doc_type'),
            'detected_type': _g(d, 'detected_type'),
            'uploaded_at': _g(d, 'uploaded_at'),
            'mime_type': _g(d, 'mime_type'),
            'verified': _g(d, 'type_matches_claim') == 1,
        })

    # Leave balance (simple)
    leaves_used = 0
    leave_row = safe_query("""
        SELECT COALESCE(SUM(days_count), 0) AS used
        FROM leave_requests
        WHERE user_id = %s AND status = 'approved'
        AND YEAR(start_date) = YEAR(CURDATE())
    """, (user_id,), one=True)
    if leave_row:
        leaves_used = _g(leave_row, 'used', 0) or 0
    leave_balance = 30 - int(leaves_used)

    # Pending leaves
    pending_leaves_row = safe_query(
        "SELECT COUNT(*) AS c FROM leave_requests WHERE user_id = %s AND status = 'pending'",
        (user_id,), one=True
    )
    pending_leaves = _g(pending_leaves_row, 'c', 0) if pending_leaves_row else 0

    # Training assignments
    trainings_raw = safe_query("""
        SELECT id, training_name, assigned_at, due_date, status
        FROM training_assignments
        WHERE user_id = %s AND status IN ('assigned','in_progress')
        ORDER BY due_date ASC LIMIT 4
    """, (user_id,)) or []
    trainings = []
    for t in trainings_raw:
        trainings.append({
            'id': _g(t, 'id'),
            'name': _g(t, 'training_name'),
            'due': _g(t, 'due_date'),
            'status': _g(t, 'status'),
        })

    # Recognitions
    recognitions_raw = safe_query("""
        SELECT id, title, description, awarded_at, badge_icon
        FROM recognitions
        WHERE user_id = %s
        ORDER BY awarded_at DESC LIMIT 3
    """, (user_id,)) or []
    recognitions = []
    for r in recognitions_raw:
        recognitions.append({
            'title': _g(r, 'title'),
            'description': _g(r, 'description'),
            'awarded_at': _g(r, 'awarded_at'),
            'icon': _g(r, 'badge_icon') or '🏆',
        })

    # Notifications
    notes_raw = safe_query("""
        SELECT id, title, message, created_at, is_read
        FROM notifications
        WHERE user_id = %s
        ORDER BY created_at DESC LIMIT 5
    """, (user_id,)) or []
    notifications = []
    for n in notes_raw:
        notifications.append({
            'id': _g(n, 'id'),
            'title': _g(n, 'title'),
            'message': _g(n, 'message'),
            'created_at': _g(n, 'created_at'),
            'is_read': _g(n, 'is_read'),
        })
    unread_count = sum(1 for n in notifications if not n['is_read'])

    # Build next-actions list
    next_actions = []
    if not latest_dict:
        next_actions.append({
            'icon': '📝', 'title': 'Take your first self-assessment',
            'sub': '20 questions, about 5 minutes',
            'url': '/self-assessment', 'urgent': True,
        })
    else:
        if pending_perf:
            next_actions.append({
                'icon': '📊', 'title': 'Complete your performance details',
                'sub': f"For assessment #{pending_perf}",
                'url': f'/my-performance/{pending_perf}', 'urgent': True,
            })
        if latest_dict.get('risk_level') in ('high', 'critical'):
            next_actions.append({
                'icon': '⚠', 'title': 'Review your wellbeing dimensions',
                'sub': f"Latest risk: {latest_dict.get('risk_level').upper()}",
                'url': f"/my-submission/{latest_dict.get('id')}", 'urgent': False,
            })
    if pending_leaves:
        next_actions.append({
            'icon': '🏖', 'title': f"{pending_leaves} leave request(s) awaiting approval",
            'sub': 'Check status', 'url': '/my-leaves', 'urgent': False,
        })
    if hod_feedback:
        next_actions.append({
            'icon': '💬', 'title': 'New HoD feedback on your submission',
            'sub': 'Click to review', 'url': f"/my-submission/{latest_dict.get('id')}",
            'urgent': False,
        })

    return render_template('staff/my_profile.html',
                           user=user,
                           latest=latest_dict,
                           trend=trend,
                           total_submissions=total_submissions,
                           pending_perf=pending_perf,
                           hod_feedback=hod_feedback,
                           recent_docs=recent_docs,
                           leave_balance=leave_balance,
                           pending_leaves=pending_leaves,
                           trainings=trainings,
                           recognitions=recognitions,
                           notifications=notifications,
                           unread_count=unread_count,
                           next_actions=next_actions)

def _require_dept_head(f):
    from functools import wraps
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get('role') not in ['dept_head', 'institution_manager']:
            flash('⛔ Department Head access required', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return wrapper


@app.route('/dept-head/dashboard')
@login_required
@_require_dept_head
def dh_dashboard():
    """Department head main dashboard"""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    user = safe_query("SELECT * FROM users WHERE id=%s", (uid,), one=True, default={})
    dept = user.get('department')
    
    # Team size
    team_size = safe_query("""
        SELECT COUNT(*) AS c FROM users WHERE institution_id=%s AND department=%s AND is_active=1 AND role='staff_member'
    """, (iid, dept), one=True, default={'c':0}).get('c', 0)
    
    # Pending reviews
    pending_reviews = safe_query("""
        SELECT COUNT(*) AS c FROM employee_self_assessments esa
        JOIN users u ON u.id=esa.user_id
        WHERE u.department=%s AND esa.workflow_status='submitted'
    """, (dept,), one=True, default={'c':0}).get('c', 0)
    
    # High risk in team
    high_risk = safe_query("""
        SELECT COUNT(*) AS c FROM employee_self_assessments esa
        JOIN users u ON u.id=esa.user_id
        WHERE u.department=%s AND esa.risk_level IN ('high','critical')
        AND esa.created_at >= DATE_SUB(NOW(), INTERVAL 90 DAY)
    """, (dept,), one=True, default={'c':0}).get('c', 0)
    
    # Recent assessments from team
    recent = safe_query("""
        SELECT esa.*, u.full_name AS employee_name, u.email
        FROM employee_self_assessments esa
        JOIN users u ON u.id=esa.user_id
        WHERE u.department=%s
        ORDER BY esa.created_at DESC LIMIT 10
    """, (dept,), default=[])
    
    stats = {
        'team_size': team_size,
        'pending_reviews': pending_reviews,
        'high_risk': high_risk,
        'department': dept
    }
    
    return render_template('staff/dh_dashboard.html', stats=stats, recent=recent, user=user)


@app.route('/dept-head/team')
@login_required
@_require_dept_head
def dh_team():
    """View all team members"""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    user = safe_query("SELECT department FROM users WHERE id=%s", (uid,), one=True, default={})
    dept = user.get('department')
    
    team = safe_query("""
        SELECT u.*, 
               (SELECT MAX(created_at) FROM employee_self_assessments WHERE user_id=u.id) AS last_assessment_at,
               (SELECT risk_level FROM employee_self_assessments WHERE user_id=u.id ORDER BY created_at DESC LIMIT 1) AS risk_level,
               (SELECT overall_score FROM employee_self_assessments WHERE user_id=u.id ORDER BY created_at DESC LIMIT 1) AS overall_score,
               TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years
        FROM users u
        WHERE u.institution_id=%s AND u.department=%s AND u.is_active=1 AND u.role='staff_member'
        ORDER BY u.full_name
    """, (iid, dept), default=[])
    
    return render_template('staff/dh_team.html', team=team, dept=dept)


@app.route('/dept-head/reviews')
@login_required
@_require_dept_head
def dh_reviews():
    """Pending assessment reviews"""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    user = safe_query("SELECT department FROM users WHERE id=%s", (uid,), one=True, default={})
    dept = user.get('department')
    
    pending = safe_query("""
        SELECT esa.*, u.full_name AS employee_name, u.email, u.employee_code, u.department,
               TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years
        FROM employee_self_assessments esa
        JOIN users u ON u.id=esa.user_id
        WHERE u.department=%s AND esa.workflow_status IN ('submitted','staff_perf_done')
        ORDER BY 
            CASE esa.risk_level
                WHEN 'critical' THEN 1
                WHEN 'high' THEN 2
                WHEN 'medium' THEN 3
                ELSE 4
            END,
            esa.created_at DESC LIMIT 30
    """, (dept,), default=[])
    
    return render_template('staff/dh_reviews.html', pending=pending, dept=dept)


# === V40_LEGACY_REVIEW_DISABLED START ===
# Legacy /dept-head/review/<id> disabled by HoD workflow unification
# Use /hod-parallel-assessment/<id> instead (the V4.0 Phase B flow)
# @app.route('/dept-head/review/<int:assessment_id>')
# @login_required
# @_require_dept_head

# def dh_review_detail(assessment_id):
#     """View single assessment details"""
#     iid = session.get('institution_id')
    
#     assessment = safe_query("""
#         SELECT esa.*, u.full_name AS employee_name, u.email, u.employee_code, u.department, u.role,
#                u.hire_date, u.salary, TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years
#         FROM employee_self_assessments esa
#         JOIN users u ON u.id=esa.user_id
#         WHERE esa.id=%s
#     """, (assessment_id,), one=True, default=None)
    
#     if not assessment:
#         flash('Assessment not found', 'error')
#         return redirect(url_for('dh_reviews'))
    
#     return render_template('staff/dh_review_detail.html', assessment=assessment)


# === V40_LEGACY_REVIEW_DISABLED END ===

# @app.route('/api/dept-head/review', methods=['POST'])
# @login_required
def api_dept_head_review():
    """Submit dept head review"""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    
    try:
        assessment_id = int(request.form.get('assessment_id'))
        employee_id = int(request.form.get('employee_id'))
        performance_rating = int(request.form.get('performance_rating'))
        productivity = int(request.form.get('productivity_score', 3))
        teamwork = int(request.form.get('teamwork_score', 3))
        initiative = int(request.form.get('initiative_score', 3))
        manager_notes = request.form.get('manager_notes', '')
        flag_for_hr = request.form.get('flag_for_hr') == 'on'
        flag_reason = request.form.get('flag_reason', '')
        
        # Insert review
        execute("""
            INSERT INTO assessment_reviews
            (institution_id, assessment_id, employee_id, reviewer_id, reviewer_role,
             performance_rating, productivity_score, teamwork_score, initiative_score,
             manager_notes, flag_for_hr, flag_reason)
            VALUES (%s, %s, %s, %s, 'dept_head', %s, %s, %s, %s, %s, %s, %s)
        """, (iid, assessment_id, employee_id, uid, performance_rating,
              productivity, teamwork, initiative, manager_notes, flag_for_hr, flag_reason))
        
        # Update assessment workflow status
        execute("""
            UPDATE employee_self_assessments 
            SET workflow_status='reviewed_by_dept', 
                reviewed_by_dept_at=NOW(), 
                reviewed_by_dept_id=%s
            WHERE id=%s
        """, (uid, assessment_id))
        
        # Notify HR Analyst
        hr_analyst = safe_query("""
            SELECT id FROM users WHERE institution_id=%s 
            AND role='hr_officer' AND hr_officer_type='analyst' LIMIT 1
        """, (iid,), one=True, default=None)
        
        if hr_analyst:
            employee = safe_query("SELECT full_name FROM users WHERE id=%s", (employee_id,), one=True, default={})
            notify(
                recipient_id=hr_analyst['id'],
                notif_type='review_ready',
                title=f"Review ready: {employee.get('full_name')}",
                message=f"Department head reviewed. Run ML prediction.",
                related_employee_id=employee_id,
                related_url=url_for('an_pending_predictions'),
                priority='high' if flag_for_hr else 'medium'
            )
        
        return jsonify({'success': True, 'message': 'Review submitted'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── HR ANALYST WORKFLOW ───────────────────────────────────────

@app.route('/analyst/pending-predictions')
@login_required
@_require_hr_type('analyst', 'business_partner', 'generalist')
def an_pending_predictions():
    """Reviewed assessments ready for ML prediction"""
    iid = session.get('institution_id')
    
    pending = safe_query("""
        SELECT esa.*, u.full_name AS employee_name, u.email, u.department, u.employee_code,
               u.salary, u.hire_date, TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years,
               ar.performance_rating, ar.manager_notes, ar.flag_for_hr
        FROM employee_self_assessments esa
        JOIN users u ON u.id=esa.user_id
        LEFT JOIN assessment_reviews ar ON ar.assessment_id=esa.id
        WHERE u.institution_id=%s AND esa.workflow_status='reviewed_by_dept'
        ORDER BY ar.flag_for_hr DESC, esa.reviewed_by_dept_at DESC LIMIT 30
    """, (iid,), default=[])
    
    return render_template('staff/an_pending_predictions.html', pending=pending)


@app.route('/api/workflow/predict', methods=['POST'])
@login_required
def api_workflow_predict():
    """Mark assessment as predicted (after running ML)"""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        assessment_id = int(request.form.get('assessment_id'))
        prediction_id = request.form.get('prediction_id') or None
        
        execute("""
            UPDATE employee_self_assessments
            SET workflow_status='predicted', predicted_at=NOW(), prediction_id=%s
            WHERE id=%s
        """, (prediction_id, assessment_id))
        
        # Get employee info & notify business partner
        emp = safe_query("""
            SELECT u.id, u.full_name, esa.risk_level FROM employee_self_assessments esa
            JOIN users u ON u.id=esa.user_id WHERE esa.id=%s
        """, (assessment_id,), one=True, default=None)
        
        if emp and emp.get('risk_level') in ['high','critical']:
            bp = safe_query("""
                SELECT id FROM users WHERE institution_id=%s 
                AND role='hr_officer' AND hr_officer_type='business_partner' LIMIT 1
            """, (iid,), one=True, default=None)
            if bp:
                notify(
                    recipient_id=bp['id'],
                    notif_type='decision_needed',
                    title=f"High risk: {emp.get('full_name')}",
                    message=f"Risk: {emp.get('risk_level').upper()}. Decision needed.",
                    related_employee_id=emp.get('id'),
                    related_url=url_for('bp_decisions'),
                    priority='urgent' if emp.get('risk_level')=='critical' else 'high'
                )
        
        return jsonify({'success': True, 'message': 'Marked as predicted'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── BUSINESS PARTNER DECISIONS ───────────────────────────────────

@app.route('/business-partner/decisions')
@login_required
@_require_hr_type('business_partner', 'generalist')
def bp_decisions():
    """Final decision hub for high-risk employees"""
    iid = session.get('institution_id')
    
    pending = safe_query("""
        SELECT esa.*, u.full_name AS employee_name, u.email, u.department, u.employee_code,
               u.salary, u.hire_date, TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years,
               ar.performance_rating, ar.manager_notes, ar.flag_for_hr,
               p.probability, p.risk_level AS ml_risk, p.advice
        FROM employee_self_assessments esa
        JOIN users u ON u.id=esa.user_id
        LEFT JOIN assessment_reviews ar ON ar.assessment_id=esa.id
        LEFT JOIN predictions p ON p.id=esa.prediction_id
        WHERE u.institution_id=%s AND esa.workflow_status='predicted'
        ORDER BY 
            CASE esa.risk_level
                WHEN 'critical' THEN 1
                WHEN 'high' THEN 2
                WHEN 'medium' THEN 3
                ELSE 4
            END, esa.predicted_at DESC LIMIT 30
    """, (iid,), default=[])
    
    return render_template('staff/bp_decisions.html', pending=pending)


@app.route('/api/workflow/decide', methods=['POST'])
@login_required
def api_workflow_decide():
    """Business partner makes final decision"""
    iid = session.get('institution_id')
    uid = session.get('user_id')
    try:
        assessment_id = int(request.form.get('assessment_id'))
        employee_id = int(request.form.get('employee_id'))
        action_type = request.form.get('action_type')
        notes = request.form.get('notes', '')
        assigned_to_type = request.form.get('assigned_to_type')
        
        # Update workflow status
        execute("""
            UPDATE employee_self_assessments
            SET workflow_status='action_taken', action_taken_at=NOW(), action_taken_by=%s
            WHERE id=%s
        """, (uid, assessment_id))
        
        # Create intervention record
        execute("""
            INSERT INTO intervention_history
            (institution_id, employee_profile_id, intervention_type, description, applied_by, notes)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (iid, employee_id, action_type, f"Decision from BP review", uid, notes))
        
        # Notify specialist HR officer
        if assigned_to_type:
            specialist = safe_query("""
                SELECT id FROM users WHERE institution_id=%s 
                AND role='hr_officer' AND hr_officer_type=%s LIMIT 1
            """, (iid, assigned_to_type), one=True, default=None)
            
            if specialist:
                emp = safe_query("SELECT full_name FROM users WHERE id=%s", (employee_id,), one=True, default={})
                notify(
                    recipient_id=specialist['id'],
                    notif_type='action_assigned',
                    title=f"Action assigned: {emp.get('full_name')}",
                    message=f"Type: {action_type}. Notes: {notes[:100]}",
                    related_employee_id=employee_id,
                    priority='high'
                )
        
        # Notify employee too
        notify(
            recipient_id=employee_id,
            notif_type='general',
            title="HR has reviewed your assessment",
            message="A retention plan has been created for you. Your HR team will be in touch.",
            priority='medium'
        )
        
        return jsonify({'success': True, 'message': 'Decision recorded'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


# ─── NOTIFICATIONS API ───────────────────────────────────────

@app.route('/api/notifications/list')
@login_required
def api_notifications_list():
    """Get user's notifications"""
    uid = session.get('user_id')
    notifs = safe_query("""
        SELECT * FROM notifications WHERE recipient_id=%s
        ORDER BY is_read ASC, created_at DESC LIMIT 20
    """, (uid,), default=[])
    return jsonify({'notifications': [
        {
            'id': n['id'],
            'type': n['notification_type'],
            'title': n['title'],
            'message': n['message'],
            'url': n.get('related_url'),
            'priority': n['priority'],
            'is_read': bool(n['is_read']),
            'created_at': n['created_at'].strftime('%Y-%m-%d %H:%M') if n.get('created_at') else None
        } for n in notifs
    ]})


# === V40_DISABLED_DUPLICATE START (was /api/notifications/<int:nid>/read) ===
# @app.route('/api/notifications/<int:nid>/read', methods=['POST'])
# @login_required
# def api_notification_read(nid):
#     """Mark notification as read"""
#     uid = session.get('user_id')
#     try:
#         execute("UPDATE notifications SET is_read=1, read_at=NOW() WHERE id=%s AND recipient_id=%s", (nid, uid))
#         return jsonify({'success': True})
#     except Exception as e:
#         return jsonify({'success': False, 'message': str(e)}), 400



# === V40_DISABLED_DUPLICATE END ===
@app.route('/api/profile/update', methods=['POST'])
@login_required
def api_profile_update():
    """Update user's editable profile fields"""
    uid = session.get('user_id')
    try:
        full_name = request.form.get('full_name', '').strip()
        recovery_email = request.form.get('recovery_email', '').strip() or None
        phone = request.form.get('phone', '').strip() or None
        
        if not full_name:
            return jsonify({'success': False, 'message': 'Name is required'}), 400
        
        # Try update with all fields; fall back if columns don't exist
        try:
            execute("UPDATE users SET full_name=%s, recovery_email=%s, phone=%s WHERE id=%s",
                    (full_name, recovery_email, phone, uid))
        except Exception:
            try:
                execute("UPDATE users SET full_name=%s, phone=%s WHERE id=%s",
                        (full_name, phone, uid))
            except Exception:
                execute("UPDATE users SET full_name=%s WHERE id=%s", (full_name, uid))
        
        session['full_name'] = full_name
        return jsonify({'success': True, 'message': 'Profile updated'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400



@app.route('/api/assessment/submit-v2', methods=['POST'])
@login_required
def api_assessment_submit_v2():
    """
    Submit new 20-question self-assessment (Microsoft Viva 6-Elements + Gallup Q12+)
    """
    uid = session.get('user_id')
    iid = session.get('institution_id')
    
    try:
        # Collect all 20 question responses
        questions = {
            'purpose': ['purpose_q1', 'purpose_q2'],
            'clarity': ['clarity_q1', 'clarity_q2'],
            'growth': ['growth_q1', 'growth_q2', 'growth_q3'],
            'empowerment': ['empowerment_q1', 'empowerment_q2', 'empowerment_q3'],
            'connection': ['connection_q1', 'connection_q2', 'connection_q3', 'connection_q4'],
            'wellbeing': ['wellbeing_q1', 'wellbeing_q2', 'wellbeing_q3', 'wellbeing_q4'],
            'respect_feedback': ['respect_q1', 'feedback_q1']
        }
        
        answers = {}
        dimension_scores = {}
        
        for dim, qs in questions.items():
            dim_total = 0
            for q in qs:
                val = request.form.get(q)
                if not val:
                    return jsonify({'success': False, 'message': f'Missing answer for {q}'}), 400
                val_int = int(val)
                if val_int < 1 or val_int > 5:
                    return jsonify({'success': False, 'message': f'Invalid value for {q}'}), 400
                answers[q] = val_int
                dim_total += val_int
            dimension_scores[f'{dim}_score'] = round(dim_total / len(qs), 2)
        
        # Compute overall score
        overall_score = round(sum(dimension_scores.values()) / len(dimension_scores), 2)
        
        # Determine risk level based on overall
        if overall_score >= 4.0:
            risk_level = 'low'
        elif overall_score >= 3.0:
            risk_level = 'medium'
        elif overall_score >= 2.0:
            risk_level = 'high'
        else:
            risk_level = 'critical'
        
        # Additional: identify weakest dimension as risk amplifier
        weakest_dim = min(dimension_scores, key=dimension_scores.get)
        weakest_score = dimension_scores[weakest_dim]
        if weakest_score < 2.5 and risk_level == 'medium':
            risk_level = 'high'  # Amplify if any dimension critically low
        
        # Open feedback
        improvement_suggestion = request.form.get('improvement_suggestion', '').strip() or None
        open_feedback = request.form.get('open_feedback', '').strip() or None
        
        # Also fill legacy columns for backward compat
        # Legacy mapping: purpose_q1 → js_q1 etc (approximate)
        legacy_map = {
            'js_q1': answers.get('purpose_q1'),
            'js_q2': answers.get('clarity_q1'),
            'js_q3': answers.get('clarity_q2'),
            'wlb_q1': answers.get('wellbeing_q2'),
            'wlb_q2': answers.get('wellbeing_q1'),
            'mgr_q1': answers.get('connection_q2'),
            'mgr_q2': answers.get('feedback_q1'),
            'cg_q1': answers.get('growth_q1'),
            'cg_q2': answers.get('growth_q2'),
            'cf_q1': 3,  # No compensation Q in new survey; default neutral
            'em_q1': answers.get('connection_q1'),
            'em_q2': answers.get('connection_q4'),
        }
        
        legacy_scores = {
            'js_score': round((legacy_map['js_q1'] + legacy_map['js_q2'] + legacy_map['js_q3']) / 3, 2),
            'wlb_score': round((legacy_map['wlb_q1'] + legacy_map['wlb_q2']) / 2, 2),
            'mgr_score': round((legacy_map['mgr_q1'] + legacy_map['mgr_q2']) / 2, 2),
            'cg_score': round((legacy_map['cg_q1'] + legacy_map['cg_q2']) / 2, 2),
            'cf_score': 3.0,
            'em_score': round((legacy_map['em_q1'] + legacy_map['em_q2']) / 2, 2),
        }
        
        # Insert into employee_self_assessments
        execute("""
            INSERT INTO employee_self_assessments (
                user_id, institution_id,
                js_q1, js_q2, js_q3, wlb_q1, wlb_q2, mgr_q1, mgr_q2,
                cg_q1, cg_q2, cf_q1, em_q1, em_q2,
                purpose_q1, purpose_q2, clarity_q1, clarity_q2,
                growth_q1, growth_q2, growth_q3,
                empowerment_q1, empowerment_q2, empowerment_q3,
                connection_q1, connection_q2, connection_q3, connection_q4,
                wellbeing_q1, wellbeing_q2, wellbeing_q3, wellbeing_q4,
                respect_q1, feedback_q1,
                purpose_score, clarity_score, growth_score, empowerment_score,
                connection_score, wellbeing_score, respect_feedback_score,
                js_score, wlb_score, mgr_score, cg_score, cf_score, em_score,
                overall_score, risk_level,
                open_feedback, improvement_suggestion,
                workflow_status, assessment_version, content_hash, submission_duration_seconds, submission_ip, anomaly_score, anomaly_flags, created_at
            ) VALUES (
                %s, %s,
                %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s,
                %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s,
                %s, %s, %s, %s, %s, %s,
                %s, %s,
                %s, %s,
                'submitted', '2.0', %s, %s, %s, %s, %s, NOW()
            )
        """, (
            uid, iid,
            legacy_map['js_q1'], legacy_map['js_q2'], legacy_map['js_q3'],
            legacy_map['wlb_q1'], legacy_map['wlb_q2'],
            legacy_map['mgr_q1'], legacy_map['mgr_q2'],
            legacy_map['cg_q1'], legacy_map['cg_q2'], legacy_map['cf_q1'],
            legacy_map['em_q1'], legacy_map['em_q2'],
            answers['purpose_q1'], answers['purpose_q2'],
            answers['clarity_q1'], answers['clarity_q2'],
            answers['growth_q1'], answers['growth_q2'], answers['growth_q3'],
            answers['empowerment_q1'], answers['empowerment_q2'], answers['empowerment_q3'],
            answers['connection_q1'], answers['connection_q2'], answers['connection_q3'], answers['connection_q4'],
            answers['wellbeing_q1'], answers['wellbeing_q2'], answers['wellbeing_q3'], answers['wellbeing_q4'],
            answers['respect_q1'], answers['feedback_q1'],
            dimension_scores['purpose_score'], dimension_scores['clarity_score'],
            dimension_scores['growth_score'], dimension_scores['empowerment_score'],
            dimension_scores['connection_score'], dimension_scores['wellbeing_score'],
            dimension_scores['respect_feedback_score'],
            legacy_scores['js_score'], legacy_scores['wlb_score'], legacy_scores['mgr_score'],
            legacy_scores['cg_score'], legacy_scores['cf_score'], legacy_scores['em_score'],
            overall_score, risk_level,
            open_feedback, improvement_suggestion,
            __import__('hashlib').sha256(str(answers).encode()).hexdigest()[:32],  # content_hash
            int(request.form.get('duration_seconds', 0)) if request.form.get('duration_seconds') else 0,  # submission_duration_seconds
            request.remote_addr,  # submission_ip
            0.0,  # anomaly_score
            None  # anomaly_flags
        ))
        
        # Build dimension summary for response
        dim_labels = {
            'purpose_score': '🎯 Purpose',
            'clarity_score': '🧭 Clarity',
            'growth_score': '📈 Growth',
            'empowerment_score': '💪 Empowerment',
            'connection_score': '🤝 Connection',
            'wellbeing_score': '🌱 Wellbeing',
            'respect_feedback_score': '⭐ Respect/Feedback'
        }
        sorted_dims = sorted(dimension_scores.items(), key=lambda x: -x[1])[:3]
        dim_summary = '\n'.join([f"  {dim_labels.get(k, k)}: {v}" for k, v in sorted_dims])
        
        # Get the just-inserted assessment ID
        try:
            _last = safe_query("SELECT id FROM employee_self_assessments WHERE user_id = %s ORDER BY id DESC LIMIT 1", (uid,), one=True, default=None)
            _new_aid = _last['id'] if _last else 0
        except Exception as _e_aid:
            print(f"[submit-v2] _new_aid error: {_e_aid}")
            _new_aid = 0
        # Notify the employee's department head — start the workflow
        try:
            _u = safe_query("SELECT full_name, department FROM users WHERE id=%s", (uid,), one=True, default={})
            _hod = safe_query("""SELECT id FROM users WHERE institution_id=%s AND role='dept_head'
                                  AND department=%s AND is_active=1 LIMIT 1""",
                              (iid, _u.get('department')), one=True, default=None)
            if _hod:
                notify(recipient_id=_hod['id'], notif_type='assessment_submitted',
                       title=f"New self-assessment from {_u.get('full_name','an employee')}",
                       message=f"Risk level: {risk_level.upper()}. Please review and run prediction.",
                       related_employee_id=uid, related_url=url_for('dh_reviews'),
                       priority='high' if risk_level in ['high','critical'] else 'medium')
        except Exception as _e:
            print(f"[submit-v2 notify warn] {_e}")
        return jsonify({
            'success': True,
            'message': 'Assessment submitted',
            'assessment_id': _new_aid,
            'next_url': f'/my-performance/{_new_aid}',
            'score': overall_score,
            'risk_level': risk_level,
            'dimensions': dimension_scores,
            'dimension_summary': dim_summary,
            'weakest_dimension': weakest_dim.replace('_', ' ').title()
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 400



# ═══════════════════════════════════════════════════════════════════
# MANAGER 360° INPUT SYSTEM (Phase 3)
# ═══════════════════════════════════════════════════════════════════

def _require_manager_role(f):
    """Decorator: only allow managers, HR officers, HR head"""
    from functools import wraps
    @wraps(f)
    def wrapper(*args, **kwargs):
        role = session.get('role')
        if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
            flash('⛔ Manager role required', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return wrapper


@app.route('/manager-360')
@login_required
@_require_manager_role
def mgr360_hub():
    """Manager 360 Hub - list of team members to assess"""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    # Determine team scope based on role
    if role == 'dept_head':
        # Dept head sees their department
        my_dept_row = safe_query("SELECT department FROM users WHERE id=%s", (uid,), one=True, default={})
        my_dept = my_dept_row.get('department')
        team = safe_query("""
            SELECT id, full_name, email, employee_code, department, role,
                   (SELECT MAX(created_at) FROM manager_360_inputs WHERE employee_id=u.id) AS last_360,
                   (SELECT manager_recommendation FROM manager_360_inputs WHERE employee_id=u.id ORDER BY created_at DESC LIMIT 1) AS last_recommendation,
                   (SELECT risk_level FROM employee_self_assessments WHERE user_id=u.id ORDER BY created_at DESC LIMIT 1) AS self_risk,
                   DATEDIFF(NOW(), (SELECT MAX(created_at) FROM manager_360_inputs WHERE employee_id=u.id)) AS days_since_360
            FROM users u
            WHERE u.institution_id=%s AND u.department=%s AND u.role='staff_member' AND u.is_active=1
            ORDER BY u.full_name
        """, (iid, my_dept), default=[])
    else:
        # HR/Manager sees institution-wide
        team = safe_query("""
            SELECT id, full_name, email, employee_code, department, role,
                   (SELECT MAX(created_at) FROM manager_360_inputs WHERE employee_id=u.id) AS last_360,
                   (SELECT manager_recommendation FROM manager_360_inputs WHERE employee_id=u.id ORDER BY created_at DESC LIMIT 1) AS last_recommendation,
                   (SELECT risk_level FROM employee_self_assessments WHERE user_id=u.id ORDER BY created_at DESC LIMIT 1) AS self_risk,
                   DATEDIFF(NOW(), (SELECT MAX(created_at) FROM manager_360_inputs WHERE employee_id=u.id)) AS days_since_360
            FROM users u
            WHERE u.institution_id=%s AND u.role='staff_member' AND u.is_active=1
            ORDER BY u.department, u.full_name
            LIMIT 100
        """, (iid,), default=[])
    
    stats = {
        'total': len(team),
        'recent': sum(1 for m in team if m.get('days_since_360') is not None and m.get('days_since_360') <= 90),
        'stale': sum(1 for m in team if m.get('days_since_360') is not None and m.get('days_since_360') > 90),
        'never': sum(1 for m in team if m.get('last_360') is None),
    }
    
    return render_template('staff/mgr360_hub.html', team=team, stats=stats)


@app.route('/manager-360/employee/<int:employee_id>')
@login_required
@_require_manager_role
def mgr360_form(employee_id):
    """Manager 360 input form for a specific employee"""
    iid = session.get('institution_id')
    
    emp = safe_query("""
        SELECT id, full_name, email, employee_code, department, role, hire_date,
               salary, overtime_hours_monthly, distance_from_home_km, business_travel,
               years_since_last_promotion, years_with_current_manager,
               training_hours_last_year, last_salary_hike_percent,
               months_since_last_raise, salary_market_position, recognition_count_6m,
               TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years_at_company
        FROM users WHERE id=%s AND institution_id=%s
    """, (employee_id, iid), one=True, default=None)
    
    if not emp:
        flash('Employee not found', 'error')
        return redirect(url_for('mgr360_hub'))
    
    last = safe_query("""
        SELECT * FROM manager_360_inputs WHERE employee_id=%s
        ORDER BY created_at DESC LIMIT 1
    """, (employee_id,), one=True, default=None)
    
    # last_360_frozen_check
    # Note: If last 360 exists and is frozen, that's expected (audit trail). 
    # New submission creates new record, doesn't overwrite frozen one.
    # We just inform the user.
    if last and last.get('is_frozen'):
        # Don't pre-fill from frozen record; force fresh entry
        pass  # last remains for "Last 360" display only
    
    db_values = {
        'months_since_last_raise_db': emp.get('months_since_last_raise') if emp else None,
        'months_since_last_promotion_db': int((emp.get('years_since_last_promotion') or 0) * 12) if emp and emp.get('years_since_last_promotion') else None,
        'training_hours_db': emp.get('training_hours_last_year') if emp else None,
        'recognition_count_db': emp.get('recognition_count_6m') if emp else None,
        'salary_market_db': emp.get('salary_market_position') if emp else None,
    }
    return render_template('staff/mgr360_form.html', emp=emp, last=last, db_values=db_values)


@app.route('/api/manager-360/submit', methods=['POST'])
@login_required
@require_role_strict(['dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'])
@_require_manager_role
def api_mgr360_submit():
    """Save manager 360 input with anti-cheat protections."""
    manager_id = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    try:
        employee_id = int(request.form.get('employee_id'))
        
        # ── Rate limit ──
        ok, reason = check_rate_limit(manager_id, 'mgr360_submit', min_seconds_between=30, max_per_24h=30)
        if not ok:
            log_security_incident('rapid_submission', 'medium', f'Manager 360 rate limit hit: {reason}')
            return jsonify({'success': False, 'message': reason}), 429
        
        # ── Verify employee in same institution ──
        emp_check = safe_query("SELECT institution_id, department, full_name FROM users WHERE id=%s",
                              (employee_id,), one=True, default=None)
        if not emp_check:
            return jsonify({'success': False, 'message': 'Employee not found'}), 404
        
        if emp_check.get('institution_id') != iid and role != 'super_admin':
            log_security_incident('cross_dept_access_attempt', 'critical',
                                 f'Cross-institution 360 submission attempt',
                                 target_resource=f'employee:{employee_id}')
            return jsonify({'success': False, 'message': 'Cross-institution denied'}), 403
        
        # ── Cross-dept check for dept_head ──
        if role == 'dept_head':
            my_dept = safe_query("SELECT department FROM users WHERE id=%s", (manager_id,),
                                one=True, default={}).get('department')
            if emp_check.get('department') != my_dept:
                log_security_incident('cross_dept_access_attempt', 'high',
                                     f'Dept head from {my_dept} tried 360 on employee in {emp_check.get("department")}',
                                     target_resource=f'employee:{employee_id}')
                return jsonify({'success': False, 'message': 'Cross-department denied'}), 403
        
        # ── Collect form values ──
        recommendation = request.form.get('manager_recommendation', 'retain_standard')
        
        values = {
            'quality_of_work': int(request.form.get('quality_of_work', 3)),
            'goal_achievement_pct': int(request.form.get('goal_achievement_pct', 70)),
            'skills_proficiency': int(request.form.get('skills_proficiency', 3)),
            'initiative_shown': int(request.form.get('initiative_shown', 3)),
            'reliability_score': int(request.form.get('reliability_score', 3)),
            'absences_last_30d': int(request.form.get('absences_last_30d', 0)),
            'late_arrivals_last_30d': int(request.form.get('late_arrivals_last_30d', 0)),
            'sick_leave_frequency': request.form.get('sick_leave_frequency', 'normal'),
            'visible_disengagement': request.form.get('visible_disengagement') == '1',
            'conflict_incidents': int(request.form.get('conflict_incidents', 0)),
            'manager_recommendation': recommendation,
        }
        
        # ── Anomaly detection ──
        anomaly_score, anomaly_flags = detect_mgr360_anomalies(values, manager_id, iid)
        
        # ── Compute content hash ──
        content_hash = compute_content_hash(values)
        
        # ── Insert manager 360 record ──
        latest_assess = safe_query("""
            SELECT id FROM employee_self_assessments WHERE user_id=%s
            ORDER BY created_at DESC LIMIT 1
        """, (employee_id,), one=True, default=None)
        assessment_id = latest_assess['id'] if latest_assess else None
        
        # Compute review cycle (e.g., "2026-Q2")
        now = _dt.now()
        quarter = (now.month - 1) // 3 + 1
        review_cycle = f"{now.year}-Q{quarter}"
        
        _cursorbomb_id = execute("""
            INSERT INTO manager_360_inputs (
                employee_id, institution_id, manager_id, assessment_id,
                quality_of_work, goal_achievement_pct, skills_proficiency,
                initiative_shown, reliability_score,
                absences_last_30d, late_arrivals_last_30d, sick_leave_frequency,
                visible_disengagement, conflict_incidents,
                months_since_last_raise_obs, last_bonus_amount,
                recognition_count_6m_obs, salary_vs_market,
                months_since_last_promotion_obs, training_hours_completed_obs,
                internal_mobility_offered, skills_gap_identified, skills_gap_notes,
                manager_recommendation, confidential_notes,
                content_hash, submission_ip, anomaly_score, anomaly_flags,
                review_cycle
            ) VALUES (
                %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s,
                %s, %s, %s, %s,
                %s
            )
        """, (
            employee_id, iid, manager_id, assessment_id,
            values['quality_of_work'], values['goal_achievement_pct'], values['skills_proficiency'],
            values['initiative_shown'], values['reliability_score'],
            values['absences_last_30d'], values['late_arrivals_last_30d'], values['sick_leave_frequency'],
            values['visible_disengagement'], values['conflict_incidents'],
            int(request.form.get('months_since_last_raise_obs') or 0) or None,
            float(request.form.get('last_bonus_amount', 0)),
            int(request.form.get('recognition_count_6m_obs', 0)),
            request.form.get('salary_vs_market', 'unknown'),
            int(request.form.get('months_since_last_promotion_obs') or 0) or None,
            float(request.form.get('training_hours_completed_obs', 0)),
            int(request.form.get('internal_mobility_offered', 0)),
            request.form.get('skills_gap_identified') == '1',
            request.form.get('skills_gap_notes', '').strip() or None,
            recommendation,
            request.form.get('confidential_notes', '').strip() or None,
            content_hash, request.remote_addr, anomaly_score,
            _json_str.dumps(anomaly_flags) if anomaly_flags else None,
            review_cycle
        ))
        
        new_360_id = _cursorbomb_id
        
        # ── Sync to users table ──
        try:
            mths_raise = request.form.get('months_since_last_raise_obs')
            mths_promo = request.form.get('months_since_last_promotion_obs')
            train_hrs = request.form.get('training_hours_completed_obs')
            rec_count = request.form.get('recognition_count_6m_obs')
            market_pos = request.form.get('salary_vs_market')
            
            execute("""
                UPDATE users SET
                    months_since_last_raise = COALESCE(%s, months_since_last_raise),
                    years_since_last_promotion = CASE WHEN %s IS NOT NULL AND %s > 0 THEN %s/12.0 ELSE years_since_last_promotion END,
                    training_hours_last_year = COALESCE(%s, training_hours_last_year),
                    recognition_count_6m = COALESCE(%s, recognition_count_6m),
                    salary_market_position = COALESCE(%s, salary_market_position)
                WHERE id=%s
            """, (
                int(mths_raise) if mths_raise else None,
                int(mths_promo) if mths_promo else None,
                int(mths_promo) if mths_promo else None,
                int(mths_promo) if mths_promo else None,
                float(train_hrs) if train_hrs else None,
                int(rec_count) if rec_count else None,
                market_pos if market_pos and market_pos != 'unknown' else None,
                employee_id
            ))
        except Exception as e:
            print(f"Sync warning: {e}")
        
        # ── If "let_go", create approval chain ──
        approval_chain_id = None
        if recommendation == 'let_go':
            try:
                _cursorbomb_id = execute("""
                    INSERT INTO approval_chain (
                        institution_id, employee_id, decision_type,
                        initiated_by, manager_360_id, initiator_reason,
                        cooling_period_ends
                    ) VALUES (
                        %s, %s, 'let_go', %s, %s, %s,
                        DATE_ADD(NOW(), INTERVAL 30 DAY)
                    )
                """, (iid, employee_id, manager_id, new_360_id,
                      request.form.get('confidential_notes', 'No reason provided')))
                approval_chain_id = _cursorbomb_id
                
                # Update mgr360 with approval_chain_id
                execute("UPDATE manager_360_inputs SET approval_chain_id=%s WHERE id=%s",
                       (approval_chain_id, new_360_id))
            except Exception as e:
                print(f"Approval chain creation warning: {e}")
        
        # ── If linked from quick-approval (from_quick param), update assessment ──
        from_quick = request.form.get('from_quick') or request.args.get('from_quick')
        if from_quick:
            try:
                execute("""
                    UPDATE employee_self_assessments
                    SET linked_360_id=%s, workflow_status='predicted'
                    WHERE id=%s AND institution_id=%s
                """, (new_360_id, int(from_quick), iid))
            except Exception:
                pass
        
        # ── Audit log ──
        audit_action('mgr360_submit', target_employee_id=employee_id,
                    target_resource=f'mgr360:{new_360_id}',
                    metadata={
                        'recommendation': recommendation,
                        'anomaly_score': anomaly_score,
                        'has_flags': bool(anomaly_flags),
                        'review_cycle': review_cycle,
                        'approval_chain_id': approval_chain_id
                    },
                    risk_level='high' if recommendation == 'let_go' else 
                              ('medium' if anomaly_score >= 0.4 else 'low'))
        
        # ── If anomaly score high, log incident ──
        if anomaly_score >= 0.5:
            log_security_incident(
                'identical_pattern_submission' if any(f.get('type') == 'identical_responses' for f in anomaly_flags) 
                else 'bias_pattern_detected',
                'high' if anomaly_score >= 0.7 else 'medium',
                f'Manager 360 anomaly score {anomaly_score} for employee {employee_id}',
                target_resource=f'mgr360:{new_360_id}',
                metadata={'flags': anomaly_flags, 'manager_id': manager_id}
            )
        
        msg = f'Manager 360 saved (review_cycle: {review_cycle})'
        if recommendation == 'let_go':
            msg += '. ⚠ Two-eyes approval required from HR Head before action.'
        if anomaly_score >= 0.4:
            msg += f' ⚠ Anomaly score {int(anomaly_score*100)}% — flagged for review.'
        
        return jsonify({
            'success': True,
            'message': msg,
            'anomaly_score': anomaly_score,
            'requires_approval': recommendation == 'let_go',
            'approval_chain_id': approval_chain_id
        })
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 400


# ═══════════════════════════════════════════════════════════════════
# 5-DIMENSION RISK DECOMPOSITION ENGINE (Phase 4 - Peakon-style)
# ═══════════════════════════════════════════════════════════════════

def compute_5dim_risk(employee_id, save_history=True):
    """
    Compute 5-dimensional risk decomposition for an employee.
    
    Returns dict with:
        - overall_risk (0-100)
        - risk_level (low/medium/high/critical)
        - dimensions: {engagement, performance, compensation, career, behavioral}
        - top_drivers: [{factor, impact, direction}, ...]
    """
    # Fetch comprehensive employee data
    emp = safe_query("""
        SELECT u.*, 
               TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years_at_company
        FROM users u WHERE u.id=%s
    """, (employee_id,), one=True, default={})
    
    if not emp:
        return None
    
    # Latest self-assessment
    assess = safe_query("""
        SELECT * FROM employee_self_assessments WHERE user_id=%s
        ORDER BY created_at DESC LIMIT 1
    """, (employee_id,), one=True, default={})
    
    # Latest manager 360
    mgr360 = safe_query("""
        SELECT * FROM manager_360_inputs WHERE employee_id=%s
        ORDER BY created_at DESC LIMIT 1
    """, (employee_id,), one=True, default={})
    
    # ──────────────────────────────────────────────────────
    # DIMENSION 1: ENGAGEMENT RISK (0-100, higher = more risk)
    # ──────────────────────────────────────────────────────
    engagement_risk = 50.0  # neutral default
    if assess:
        # Average all dimension scores (1-5 scale)
        dim_scores = []
        for f in ['purpose_score', 'clarity_score', 'growth_score',
                  'empowerment_score', 'connection_score', 'wellbeing_score',
                  'respect_feedback_score', 'js_score', 'wlb_score',
                  'mgr_score', 'cg_score', 'em_score']:
            if assess.get(f) is not None:
                dim_scores.append(float(assess[f]))
        
        if dim_scores:
            avg_score = sum(dim_scores) / len(dim_scores)
            # Convert 1-5 score → 0-100 risk (inverse: 5=0% risk, 1=100% risk)
            engagement_risk = round((5 - avg_score) / 4 * 100, 2)
            engagement_risk = max(0, min(100, engagement_risk))
    
    # ──────────────────────────────────────────────────────
    # DIMENSION 2: PERFORMANCE RISK (from manager 360)
    # ──────────────────────────────────────────────────────
    performance_risk = 50.0
    if mgr360:
        # Inverse: high performance = low risk
        quality = float(mgr360.get('quality_of_work') or 3)
        skills = float(mgr360.get('skills_proficiency') or 3)
        initiative = float(mgr360.get('initiative_shown') or 3)
        reliability = float(mgr360.get('reliability_score') or 3)
        goal_pct = float(mgr360.get('goal_achievement_pct') or 70)
        
        # Average performance (1-5 scale) → risk
        perf_avg = (quality + skills + initiative + reliability) / 4
        perf_from_ratings = (5 - perf_avg) / 4 * 100
        
        # Goal achievement (0-100% → reverse to risk)
        perf_from_goals = 100 - goal_pct
        
        performance_risk = round((perf_from_ratings * 0.7) + (perf_from_goals * 0.3), 2)
        performance_risk = max(0, min(100, performance_risk))
    
    # ──────────────────────────────────────────────────────
    # DIMENSION 3: COMPENSATION RISK
    # ──────────────────────────────────────────────────────
    compensation_risk = 30.0  # default low if unknown
    
    market_pos = emp.get('salary_market_position') or 'unknown'
    if mgr360 and mgr360.get('salary_vs_market'):
        market_pos = mgr360.get('salary_vs_market')
    
    if market_pos == 'below':
        compensation_risk = 75
    elif market_pos == 'at':
        compensation_risk = 35
    elif market_pos == 'above':
        compensation_risk = 15
    
    # Months since raise
    mths_raise = emp.get('months_since_last_raise')
    if mgr360 and mgr360.get('months_since_last_raise_obs'):
        mths_raise = mgr360.get('months_since_last_raise_obs')
    
    if mths_raise:
        mths_raise = int(mths_raise)
        if mths_raise > 24:
            compensation_risk = min(100, compensation_risk + 20)
        elif mths_raise > 18:
            compensation_risk = min(100, compensation_risk + 10)
        elif mths_raise > 12:
            compensation_risk = min(100, compensation_risk + 5)
    
    # Last bonus boost
    if mgr360 and mgr360.get('last_bonus_amount'):
        if float(mgr360.get('last_bonus_amount') or 0) > 0:
            compensation_risk = max(0, compensation_risk - 10)
    
    compensation_risk = round(compensation_risk, 2)
    
    # ──────────────────────────────────────────────────────
    # DIMENSION 4: CAREER RISK (Workday 2025: #1 driver)
    # ──────────────────────────────────────────────────────
    career_risk = 30.0
    
    # Years since last promotion
    years_since_promo = emp.get('years_since_last_promotion')
    if mgr360 and mgr360.get('months_since_last_promotion_obs'):
        years_since_promo = (mgr360.get('months_since_last_promotion_obs') or 0) / 12.0
    
    if years_since_promo is not None:
        years_since_promo = float(years_since_promo)
        if years_since_promo > 4:
            career_risk = 85
        elif years_since_promo > 3:
            career_risk = 70
        elif years_since_promo > 2:
            career_risk = 55
        elif years_since_promo > 1.5:
            career_risk = 40
        else:
            career_risk = 20
    
    # Training boost
    training_hrs = emp.get('training_hours_last_year') or 0
    if mgr360 and mgr360.get('training_hours_completed_obs') is not None:
        training_hrs = mgr360.get('training_hours_completed_obs') or 0
    training_hrs = float(training_hrs)
    
    if training_hrs < 5:
        career_risk = min(100, career_risk + 10)
    elif training_hrs > 40:
        career_risk = max(0, career_risk - 10)
    
    # Internal mobility
    if mgr360:
        mobility = int(mgr360.get('internal_mobility_offered') or 0)
        if mobility == 0:
            career_risk = min(100, career_risk + 5)
        elif mobility >= 2:
            career_risk = max(0, career_risk - 10)
    
    # Skills gap penalty
    if mgr360 and mgr360.get('skills_gap_identified'):
        career_risk = min(100, career_risk + 10)
    
    # Growth dimension from self-assessment
    if assess and assess.get('growth_score') is not None:
        growth_score = float(assess['growth_score'])
        if growth_score < 2.5:
            career_risk = min(100, career_risk + 15)
        elif growth_score > 4.0:
            career_risk = max(0, career_risk - 10)
    
    career_risk = round(career_risk, 2)
    
    # ──────────────────────────────────────────────────────
    # DIMENSION 5: BEHAVIORAL RISK
    # ──────────────────────────────────────────────────────
    behavioral_risk = 20.0
    if mgr360:
        absences = int(mgr360.get('absences_last_30d') or 0)
        lates = int(mgr360.get('late_arrivals_last_30d') or 0)
        sick = mgr360.get('sick_leave_frequency') or 'normal'
        conflicts = int(mgr360.get('conflict_incidents') or 0)
        disengaged = bool(mgr360.get('visible_disengagement'))
        
        if absences > 5:
            behavioral_risk += 25
        elif absences > 3:
            behavioral_risk += 15
        elif absences > 1:
            behavioral_risk += 5
        
        if lates > 5:
            behavioral_risk += 15
        elif lates > 3:
            behavioral_risk += 8
        
        if sick == 'high':
            behavioral_risk += 20
        elif sick == 'low':
            behavioral_risk -= 5
        
        if conflicts > 2:
            behavioral_risk += 20
        elif conflicts > 0:
            behavioral_risk += 10
        
        if disengaged:
            behavioral_risk += 25
    
    behavioral_risk = max(0, min(100, round(behavioral_risk, 2)))
    
    # ──────────────────────────────────────────────────────
    # OVERALL COMPOSITE (weighted average)
    # ──────────────────────────────────────────────────────
    # Weights: Career & Engagement matter most (Workday 2025 findings)
    weights = {
        'engagement': 0.25,
        'performance': 0.15,
        'compensation': 0.20,
        'career': 0.25,
        'behavioral': 0.15
    }
    
    overall = round(
        engagement_risk * weights['engagement'] +
        performance_risk * weights['performance'] +
        compensation_risk * weights['compensation'] +
        career_risk * weights['career'] +
        behavioral_risk * weights['behavioral'],
        2
    )
    
    if overall >= 70:
        risk_level = 'critical'
    elif overall >= 50:
        risk_level = 'high'
    elif overall >= 30:
        risk_level = 'medium'
    else:
        risk_level = 'low'
    
    # ──────────────────────────────────────────────────────
    # TOP DRIVERS (SHAP-style explanations)
    # ──────────────────────────────────────────────────────
    drivers = []
    
    # Check each significant risk factor
    if years_since_promo is not None and years_since_promo > 2:
        drivers.append({
            'factor': f"{years_since_promo:.1f} years since last promotion",
            'impact': round(min(25, years_since_promo * 6), 1),
            'direction': 'up',
            'dimension': 'career'
        })
    
    if mths_raise and int(mths_raise) > 18:
        drivers.append({
            'factor': f"{mths_raise} months since last raise",
            'impact': round(min(20, int(mths_raise) * 0.8), 1),
            'direction': 'up',
            'dimension': 'compensation'
        })
    
    if market_pos == 'below':
        drivers.append({
            'factor': "Salary below market rate",
            'impact': 18.0,
            'direction': 'up',
            'dimension': 'compensation'
        })
    
    if assess and assess.get('growth_score') and float(assess['growth_score']) < 2.5:
        drivers.append({
            'factor': "Very low growth/development score",
            'impact': 22.0,
            'direction': 'up',
            'dimension': 'engagement'
        })
    
    if assess and assess.get('wellbeing_score') and float(assess['wellbeing_score']) < 2.5:
        drivers.append({
            'factor': "Poor wellbeing/burnout indicators",
            'impact': 20.0,
            'direction': 'up',
            'dimension': 'engagement'
        })
    
    if assess and assess.get('connection_q4') and int(assess['connection_q4']) <= 2:
        drivers.append({
            'factor': "Would not recommend workplace (low eNPS)",
            'impact': 24.0,
            'direction': 'up',
            'dimension': 'engagement'
        })
    
    if mgr360 and mgr360.get('visible_disengagement'):
        drivers.append({
            'factor': "Manager observed disengagement signs",
            'impact': 20.0,
            'direction': 'up',
            'dimension': 'behavioral'
        })
    
    if mgr360 and mgr360.get('manager_recommendation') == 'high_risk':
        drivers.append({
            'factor': "Manager flagged as high risk",
            'impact': 22.0,
            'direction': 'up',
            'dimension': 'performance'
        })
    
    # Positive (risk-reducing) drivers
    if mgr360 and mgr360.get('quality_of_work') and int(mgr360['quality_of_work']) >= 4:
        drivers.append({
            'factor': "Strong work quality rating",
            'impact': -8.0,
            'direction': 'down',
            'dimension': 'performance'
        })
    
    if assess and assess.get('connection_q2') and int(assess['connection_q2']) >= 4:
        drivers.append({
            'factor': "Strong manager relationship",
            'impact': -10.0,
            'direction': 'down',
            'dimension': 'engagement'
        })
    
    if training_hrs > 40:
        drivers.append({
            'factor': "High training engagement (40+ hours)",
            'impact': -8.0,
            'direction': 'down',
            'dimension': 'career'
        })
    
    # Sort by absolute impact, keep top 5
    drivers.sort(key=lambda d: -abs(d['impact']))
    drivers = drivers[:5]
    
    result = {
        'overall_risk_score': overall,
        'risk_level': risk_level,
        'dimensions': {
            'engagement': engagement_risk,
            'performance': performance_risk,
            'compensation': compensation_risk,
            'career': career_risk,
            'behavioral': behavioral_risk
        },
        'top_drivers': drivers,
        'has_self_assessment': bool(assess),
        'has_manager_360': bool(mgr360)
    }
    
    # Save to history if requested
    if save_history:
        try:
            import json as _json
            assess_id = assess.get('id') if assess else None
            mgr360_id = mgr360.get('id') if mgr360 else None
            execute("""
                INSERT INTO risk_score_history (
                    employee_id, institution_id,
                    overall_risk_score, risk_level,
                    engagement_risk, performance_risk, compensation_risk,
                    career_risk, behavioral_risk,
                    top_drivers, assessment_id, manager_360_id,
                    computed_by, computed_at
                ) VALUES (
                    %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, 'auto', NOW()
                )
            """, (
                employee_id, emp.get('institution_id'),
                overall, risk_level,
                engagement_risk, performance_risk, compensation_risk,
                career_risk, behavioral_risk,
                _json.dumps(drivers), assess_id, mgr360_id
            ))
        except Exception as e:
            print(f"Warning: could not save risk history: {e}")
    
    return result


@app.route('/api/risk-decomposition/<int:employee_id>')
@login_required
def api_risk_decomposition(employee_id):
    """Get 5-dimension risk decomposition for an employee"""
    role = session.get('role')
    uid = session.get('user_id')
    iid = session.get('institution_id')
    
    # Permission: self, manager, HR
    if employee_id != uid:
        if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
            return jsonify({'success': False, 'message': 'Permission denied'}), 403
    
    # Verify same institution
    emp_inst = safe_query("SELECT institution_id FROM users WHERE id=%s", (employee_id,), one=True, default={})
    if emp_inst.get('institution_id') != iid and role != 'super_admin':
        return jsonify({'success': False, 'message': 'Permission denied'}), 403
    
    result = compute_5dim_risk(employee_id, save_history=False)
    if result is None:
        return jsonify({'success': False, 'message': 'Employee not found'}), 404
    
    return jsonify({'success': True, 'risk': result})


@app.route('/risk-profile/<int:employee_id>')
@login_required
def view_risk_profile(employee_id):
    """View detailed 5-dim risk profile page"""
    role = session.get('role')
    uid = session.get('user_id')
    iid = session.get('institution_id')
    
    if employee_id != uid:
        if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
            flash('Permission denied', 'error')
            return redirect(url_for('dashboard'))
    
    emp = safe_query("""
        SELECT id, full_name, email, employee_code, department, role, hire_date,
               TIMESTAMPDIFF(YEAR, hire_date, NOW()) AS years
        FROM users WHERE id=%s AND institution_id=%s
    """, (employee_id, iid), one=True, default=None)
    
    if not emp:
        flash('Employee not found', 'error')
        return redirect(url_for('dashboard'))
    
    risk = compute_5dim_risk(employee_id, save_history=True)
    
    # History trend (last 10 entries)
    history = safe_query("""
        SELECT overall_risk_score, risk_level, computed_at
        FROM risk_score_history WHERE employee_id=%s
        ORDER BY computed_at DESC LIMIT 10
    """, (employee_id,), default=[])
    
    return render_template('staff/risk_profile.html', emp=emp, risk=risk, history=history)




# ═══════════════════════════════════════════════════════════════════
# 🛡️ QUICK APPROVAL SYSTEM (Phase 3 - replaces Pending Reviews)
# ═══════════════════════════════════════════════════════════════════

@app.route('/quick-approvals')
@login_required
@require_role_strict(['dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'])
def quick_approvals_hub():
    """List of submissions awaiting quick review."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    audit_action('quick_review_view', metadata={'page': 'hub'})
    
    # Scope: dept head sees own dept; HR sees institution
    if role == 'dept_head':
        my_dept = safe_query("SELECT department FROM users WHERE id=%s", (uid,), 
                            one=True, default={}).get('department')
        scope_filter = "AND u.department = %s"
        scope_param = (iid, my_dept)
    else:
        scope_filter = ""
        scope_param = (iid,)
    
    base_q = f"""
        SELECT a.id, a.user_id, a.overall_score, a.risk_level AS self_risk,
               a.anomaly_score, a.anomaly_flags,
               a.created_at, a.workflow_status, a.linked_360_id,
               a.purpose_score, a.clarity_score, a.growth_score,
               a.empowerment_score, a.connection_score, a.wellbeing_score,
               u.full_name, u.email, u.employee_code, u.department,
               DATEDIFF(NOW(), (SELECT MAX(created_at) FROM manager_360_inputs 
                                WHERE employee_id=u.id)) AS last_360_days
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        WHERE a.institution_id = %s
          AND a.workflow_status IN ('submitted', 'deep_360_required')
          AND a.is_frozen = 0
          {scope_filter}
        ORDER BY a.created_at DESC
        LIMIT 50
    """
    submissions = safe_query(base_q, scope_param, default=[])
    
    # Process each: determine force_deep_360 + dimension summary
    for s in submissions:
        s['force_deep_360'] = False
        # Mandatory Deep 360 if:
        # 1. self_risk = 'critical'
        # 2. last_360_days is None or > 90
        if s.get('self_risk') == 'critical':
            s['force_deep_360'] = True
        elif s.get('last_360_days') is None:
            s['force_deep_360'] = True
        elif s.get('last_360_days', 0) > 90:
            s['force_deep_360'] = True
        
        # Build dimension summary
        dim_parts = []
        for label, key in [('Purpose', 'purpose_score'), ('Clarity', 'clarity_score'),
                           ('Growth', 'growth_score'), ('Empowerment', 'empowerment_score'),
                           ('Connection', 'connection_score'), ('Wellbeing', 'wellbeing_score')]:
            v = s.get(key)
            if v:
                color = '#22c55e' if v >= 4 else ('#f59e0b' if v >= 3 else '#ef4444')
                dim_parts.append(f'<span style="color:{color}">{label}: {float(v):.1f}</span>')
        s['dimension_summary'] = ' • '.join(dim_parts) if dim_parts else None
    
    # Stats
    stats = {
        'pending': len(submissions),
        'need_360': sum(1 for s in submissions if s.get('force_deep_360')),
        'anomalies': sum(1 for s in submissions if (s.get('anomaly_score') or 0) >= 0.4),
        'reviewed_week': safe_query("""
            SELECT COUNT(*) AS c FROM employee_self_assessments
            WHERE institution_id=%s AND quick_reviewed_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
        """, (iid,), one=True, default={}).get('c', 0)
    }
    
    return render_template('staff/quick_approvals.html', submissions=submissions, stats=stats)


@app.route('/api/quick-approval/submit', methods=['POST'])
@login_required
@require_role_strict(['dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'])
def api_quick_approval_submit():
    """Submit a quick approval decision."""
    reviewer_id = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    try:
        assessment_id = int(request.form.get('assessment_id'))
        decision = request.form.get('decision', '').strip()
        notes = request.form.get('notes', '').strip()
        
        if decision not in ('agree', 'concerned', 'disagree'):
            return jsonify({'success': False, 'message': 'Invalid decision'}), 400
        
        if decision in ('concerned', 'disagree') and len(notes) < 10:
            return jsonify({'success': False, 'message': 'Notes required (min 10 chars) for concerned/disagree'}), 400
        
        # Rate limit
        ok, reason = check_rate_limit(reviewer_id, 'quick_review', min_seconds_between=5, max_per_24h=200)
        if not ok:
            return jsonify({'success': False, 'message': reason}), 429
        
        # Fetch assessment + verify scope
        assess = safe_query("""
            SELECT a.id, a.user_id, a.institution_id, a.is_frozen, a.workflow_status,
                   a.risk_level, u.department
            FROM employee_self_assessments a
            JOIN users u ON u.id = a.user_id
            WHERE a.id = %s
        """, (assessment_id,), one=True, default=None)
        
        if not assess:
            log_security_incident('role_mismatch_request', 'medium', f'Tried to review non-existent assessment {assessment_id}')
            return jsonify({'success': False, 'message': 'Not found'}), 404
        
        # Cross-institution check
        if assess.get('institution_id') != iid and role != 'super_admin':
            log_security_incident('cross_dept_access_attempt', 'critical',
                                 f'Reviewer from inst {iid} tried to approve assessment from inst {assess.get("institution_id")}',
                                 target_resource=f'assessment:{assessment_id}')
            return jsonify({'success': False, 'message': 'Cross-institution denied'}), 403
        
        # Cross-dept check for dept_head
        if role == 'dept_head':
            my_dept = safe_query("SELECT department FROM users WHERE id=%s", (reviewer_id,), 
                                one=True, default={}).get('department')
            if assess.get('department') != my_dept:
                log_security_incident('cross_dept_access_attempt', 'high',
                                     f'Dept head from {my_dept} tried to approve assessment in {assess.get("department")}',
                                     target_resource=f'assessment:{assessment_id}')
                return jsonify({'success': False, 'message': 'Cross-department denied'}), 403
        
        # Frozen check
        if assess.get('is_frozen'):
            return jsonify({'success': False, 'message': 'This assessment is frozen and cannot be modified'}), 403
        
        if assess.get('workflow_status') not in ('submitted', 'deep_360_required'):
            return jsonify({'success': False, 'message': f'Assessment is in status {assess.get("workflow_status")}, cannot quick-review'}), 400
        
        # Determine next workflow_status
        if decision == 'disagree':
            new_status = 'deep_360_required'
        elif decision == 'concerned':
            new_status = 'deep_360_required' if assess.get('risk_level') in ('high', 'critical') else 'quick_reviewed'
        else:
            new_status = 'quick_reviewed'
        
        # Update
        execute("""
            UPDATE employee_self_assessments SET
                quick_review_decision = %s,
                quick_review_notes = %s,
                quick_reviewed_by = %s,
                quick_reviewed_at = NOW(),
                workflow_status = %s
            WHERE id = %s
        """, (decision, notes or None, reviewer_id, new_status, assessment_id))
        
        # Audit
        audit_action('quick_review_submit', target_employee_id=assess.get('user_id'),
                    target_resource=f'assessment:{assessment_id}',
                    metadata={'decision': decision, 'has_notes': bool(notes), 'new_status': new_status},
                    risk_level='medium' if decision == 'disagree' else 'low')
        
        # Response
        resp = {'success': True, 'message': f'Decision recorded: {decision}'}
        if new_status == 'deep_360_required':
            resp['redirect_to_360'] = url_for('mgr360_form', employee_id=assess.get('user_id'))
        return jsonify(resp)
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 400



# ═══════════════════════════════════════════════════════════════════
# IMMUTABILITY LOCKS API (Phase 5)
# ═══════════════════════════════════════════════════════════════════

@app.route('/api/freeze-record', methods=['POST'])
@login_required
@require_role_strict(['hr_head', 'institution_manager', 'super_admin'])
def api_freeze_record():
    """Mark a record as frozen (read-only). HR Head only."""
    actor_id = session.get('user_id')
    iid = session.get('institution_id')
    
    try:
        table = request.form.get('table')
        record_id = int(request.form.get('record_id'))
        reason = request.form.get('reason', '').strip()
        
        if not reason or len(reason) < 10:
            return jsonify({'success': False, 'message': 'Reason required (min 10 chars)'}), 400
        
        if table == 'self_assessment':
            target = safe_query("SELECT id, user_id, institution_id, is_frozen FROM employee_self_assessments WHERE id=%s",
                              (record_id,), one=True, default=None)
            tbl_name = 'employee_self_assessments'
        elif table == 'manager_360':
            target = safe_query("SELECT id, employee_id AS user_id, institution_id, is_frozen FROM manager_360_inputs WHERE id=%s",
                              (record_id,), one=True, default=None)
            tbl_name = 'manager_360_inputs'
        else:
            return jsonify({'success': False, 'message': 'Invalid table'}), 400
        
        if not target:
            return jsonify({'success': False, 'message': 'Record not found'}), 404
        
        if target.get('institution_id') != iid and session.get('role') != 'super_admin':
            return jsonify({'success': False, 'message': 'Cross-institution denied'}), 403
        
        if target.get('is_frozen'):
            return jsonify({'success': False, 'message': 'Already frozen'}), 400
        
        execute(f"""
            UPDATE {tbl_name} SET is_frozen=1, frozen_at=NOW(), frozen_reason=%s
            WHERE id=%s
        """, (reason, record_id))
        
        audit_action('mgr360_update' if table == 'manager_360' else 'self_assessment_view',
                    target_employee_id=target.get('user_id'),
                    target_resource=f'{table}:{record_id}',
                    metadata={'action': 'freeze', 'reason': reason},
                    risk_level='medium')
        
        return jsonify({'success': True, 'message': f'Record frozen successfully'})
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/auto-freeze-predicted', methods=['POST'])
@login_required
@require_role_strict(['hr_officer', 'hr_head', 'institution_manager', 'super_admin'])
def api_auto_freeze_predicted():
    """Automatically freeze all 'predicted' status records (called after ML prediction batch)."""
    iid = session.get('institution_id')
    
    try:
        # Freeze all assessments in 'predicted' or 'decided' status that aren't frozen yet
        _cursorbomb_id = execute("""
            UPDATE employee_self_assessments 
            SET is_frozen=1, frozen_at=NOW(), frozen_reason='Auto-frozen after ML prediction'
            WHERE institution_id=%s 
              AND workflow_status IN ('predicted', 'decided')
              AND is_frozen=0
        """, (iid,))
        count_assess = cursor.rowcount
        
        audit_action('mgr360_update',
                    target_resource=f'institution:{iid}',
                    metadata={'action': 'auto_freeze_predicted', 'count': count_assess},
                    risk_level='low')
        
        return jsonify({'success': True, 'frozen_count': count_assess})
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400



# ═══════════════════════════════════════════════════════════════════
# BIAS MONITORING DASHBOARD (Phase 6)
# ═══════════════════════════════════════════════════════════════════

@app.route('/compliance/bias-monitor')
@login_required
@require_role_strict(['hr_head', 'institution_manager', 'super_admin'])
def bias_monitor():
    """Statistical bias detection dashboard."""
    iid = session.get('institution_id')
    
    audit_action('sensitive_view', target_resource='bias_monitor', risk_level='low')
    
    # Compute institution average rating
    inst_stat = safe_query("""
        SELECT AVG((quality_of_work + skills_proficiency + initiative_shown + reliability_score) / 4.0) AS avg_rating,
               COUNT(*) AS total_reviews
        FROM manager_360_inputs
        WHERE institution_id=%s
          AND created_at >= DATE_SUB(NOW(), INTERVAL 90 DAY)
    """, (iid,), one=True, default={'avg_rating': 3.0, 'total_reviews': 0})
    
    inst_avg = float(inst_stat.get('avg_rating') or 3.0)
    total_reviews = inst_stat.get('total_reviews') or 0
    
    # Per-manager stats
    manager_stats = safe_query("""
        SELECT 
            u.id AS manager_id,
            u.full_name AS manager_name,
            u.department,
            COUNT(m360.id) AS review_count,
            AVG((m360.quality_of_work + m360.skills_proficiency + m360.initiative_shown + m360.reliability_score) / 4.0) AS avg_rating,
            SUM(CASE WHEN m360.manager_recommendation='let_go' THEN 1 ELSE 0 END) AS let_go_count
        FROM users u
        INNER JOIN manager_360_inputs m360 ON m360.manager_id = u.id
        WHERE u.institution_id=%s
          AND m360.created_at >= DATE_SUB(NOW(), INTERVAL 90 DAY)
        GROUP BY u.id, u.full_name, u.department
        HAVING review_count >= 1
        ORDER BY review_count DESC
    """, (iid,), default=[])
    
    # Determine bias severity per manager
    for m in manager_stats:
        avg = float(m.get('avg_rating') or 0)
        let_go = int(m.get('let_go_count') or 0)
        review_cnt = int(m.get('review_count') or 0)
        
        deviation = abs(avg - inst_avg)
        
        if deviation > 1.5 or let_go >= 5:
            m['bias_severity'] = 'high'
        elif deviation > 1.0 or let_go >= 3:
            m['bias_severity'] = 'medium'
        else:
            m['bias_severity'] = 'clean'
        
        # Auto-create bias_flags entry if not already there for high cases
        if m['bias_severity'] in ('high', 'medium') and review_cnt >= 3:
            existing_flag = safe_query("""
                SELECT id FROM bias_flags 
                WHERE flagged_user_id=%s 
                  AND created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
                  AND status='new'
            """, (m['manager_id'],), one=True, default=None)
            
            if not existing_flag:
                bias_type = 'low_rating_outlier' if avg < inst_avg else 'consistent_extremes'
                if let_go >= 3:
                    bias_type = 'high_let_go_rate'
                
                try:
                    execute("""
                        INSERT INTO bias_flags 
                        (institution_id, flagged_user_id, bias_type, metric_value, threshold_value,
                         sample_size, severity, notes, period_start, period_end)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 
                                DATE_SUB(NOW(), INTERVAL 90 DAY), NOW())
                    """, (iid, m['manager_id'], bias_type, avg, inst_avg,
                          review_cnt, m['bias_severity'],
                          f"Auto-detected: avg {avg:.2f} vs inst {inst_avg:.2f}, let_go: {let_go}"))
                except Exception as e:
                    print(f"bias_flags insert warning: {e}")
    
    # Stats
    clean_count = sum(1 for m in manager_stats if m.get('bias_severity') == 'clean')
    high_count = sum(1 for m in manager_stats if m.get('bias_severity') == 'high')
    
    open_flags = safe_query("""
        SELECT bf.*, u.full_name AS manager_name
        FROM bias_flags bf
        JOIN users u ON u.id = bf.flagged_user_id
        WHERE bf.institution_id=%s AND bf.status='new'
        ORDER BY bf.severity DESC, bf.created_at DESC
        LIMIT 20
    """, (iid,), default=[])
    
    stats = {
        'open_flags': len(open_flags),
        'high_severity': high_count,
        'managers_total': len(manager_stats),
        'clean_managers': clean_count,
        'total_reviews': total_reviews
    }
    
    # FIX: cast Decimal → float to avoid Jinja Decimal-float TypeError
    try:
        inst_avg = float(inst_avg or 0)
        for _m in manager_stats:
            if _m.get('avg_rating') is not None:
                _m['avg_rating'] = float(_m['avg_rating'])
    except Exception as _e:
        print(f"bias cast warning: {_e}")
    return render_template('staff/bias_monitor.html',
                          manager_stats=manager_stats,
                          inst_avg=inst_avg,
                          stats=stats,
                          open_flags=open_flags)



# ═══════════════════════════════════════════════════════════════════
# CROSS-VALIDATION ENGINE (Phase 7)
# ═══════════════════════════════════════════════════════════════════

def cross_validate_self_vs_mgr(employee_id):
    """
    Compare latest self-assessment vs latest manager 360.
    Returns dict with discrepancy_score (0-1) + list of issues.
    """
    discrepancies = []
    discrepancy_score = 0.0
    
    try:
        # Latest self-assessment
        assess = safe_query("""
            SELECT id, overall_score, risk_level,
                   wellbeing_score, growth_score, connection_score, empowerment_score,
                   connection_q4
            FROM employee_self_assessments WHERE user_id=%s
            ORDER BY created_at DESC LIMIT 1
        """, (employee_id,), one=True, default=None)
        
        if not assess:
            return None
        
        # Latest manager 360
        mgr360 = safe_query("""
            SELECT quality_of_work, skills_proficiency, initiative_shown, reliability_score,
                   visible_disengagement, manager_recommendation, last_bonus_amount,
                   goal_achievement_pct
            FROM manager_360_inputs WHERE employee_id=%s
            ORDER BY created_at DESC LIMIT 1
        """, (employee_id,), one=True, default=None)
        
        if not mgr360:
            return None
        
        # ── Check 1: Self high wellbeing but manager sees disengagement ──
        wellbeing = float(assess.get('wellbeing_score') or 3)
        if wellbeing >= 4.0 and mgr360.get('visible_disengagement'):
            discrepancy_score += 0.4
            discrepancies.append({
                'type': 'wellbeing_vs_disengagement',
                'severity': 'high',
                'detail': f'Self wellbeing {wellbeing:.1f}/5 but manager observes disengagement',
                'recommendation': 'Schedule 1:1 to understand gap'
            })
        
        # ── Check 2: Self low growth but manager recommends retain_priority ──
        growth = float(assess.get('growth_score') or 3)
        if growth <= 2.5 and mgr360.get('manager_recommendation') == 'retain_priority':
            discrepancy_score += 0.3
            discrepancies.append({
                'type': 'growth_vs_recommendation',
                'severity': 'medium',
                'detail': f'Self growth {growth:.1f}/5 but manager wants to retain as priority',
                'recommendation': 'Discuss career path concerns'
            })
        
        # ── Check 3: High self-rating but manager wants let_go ──
        overall = float(assess.get('overall_score') or 3)
        if overall >= 4.0 and mgr360.get('manager_recommendation') == 'let_go':
            discrepancy_score += 0.5
            discrepancies.append({
                'type': 'self_high_mgr_let_go',
                'severity': 'critical',
                'detail': f'Self overall {overall:.1f}/5 but manager recommends termination',
                'recommendation': 'CRITICAL: Investigate manager bias or hidden issues'
            })
        
        # ── Check 4: eNPS high but performance low ──
        enps = int(assess.get('connection_q4') or 3)
        quality = int(mgr360.get('quality_of_work') or 3)
        if enps >= 4 and quality <= 2:
            discrepancy_score += 0.25
            discrepancies.append({
                'type': 'enps_vs_quality',
                'severity': 'medium',
                'detail': f'Would recommend workplace ({enps}/5) but quality of work is {quality}/5',
                'recommendation': 'Employee may need skills training'
            })
        
        # ── Check 5: Low self-rating but high goal achievement ──
        goal_pct = int(mgr360.get('goal_achievement_pct') or 70)
        if overall <= 2.5 and goal_pct >= 90:
            discrepancy_score += 0.2
            discrepancies.append({
                'type': 'low_self_high_goals',
                'severity': 'low',
                'detail': f'Low self-rating ({overall:.1f}/5) but {goal_pct}% goal achievement',
                'recommendation': 'May indicate imposter syndrome or undervaluing self'
            })
        
        # Log to security_incidents if significant
        if discrepancy_score >= 0.4:
            try:
                log_security_incident(
                    'bias_pattern_detected',
                    'high' if discrepancy_score >= 0.6 else 'medium',
                    f'Self vs Manager discrepancy detected for employee {employee_id}',
                    target_resource=f'employee:{employee_id}',
                    metadata={'score': discrepancy_score, 'issues': discrepancies}
                )
            except Exception:
                pass
        
        return {
            'discrepancy_score': round(min(1.0, discrepancy_score), 2),
            'discrepancies': discrepancies,
            'employee_id': employee_id
        }
    
    except Exception as e:
        print(f"cross_validate warning: {e}")
        return None


@app.route('/api/cross-validate/<int:employee_id>')
@login_required
@require_role_strict(['dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'])
def api_cross_validate(employee_id):
    """Run cross-validation between self-assessment and manager 360."""
    iid = session.get('institution_id')
    role = session.get('role')
    
    # Same institution check
    target_inst = safe_query("SELECT institution_id, department FROM users WHERE id=%s",
                            (employee_id,), one=True, default={})
    if target_inst.get('institution_id') != iid and role != 'super_admin':
        log_security_incident('cross_dept_access_attempt', 'high',
                             f'Cross-validate attempted on employee in different institution',
                             target_resource=f'employee:{employee_id}')
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    # Dept head must be same dept
    if role == 'dept_head':
        my_dept = safe_query("SELECT department FROM users WHERE id=%s", (session.get('user_id'),),
                            one=True, default={}).get('department')
        if target_inst.get('department') != my_dept:
            return jsonify({'success': False, 'message': 'Cross-department denied'}), 403
    
    result = cross_validate_self_vs_mgr(employee_id)
    audit_action('sensitive_view', target_employee_id=employee_id,
                target_resource='cross_validation',
                metadata={'discrepancy_score': result.get('discrepancy_score') if result else 0})
    
    if result is None:
        return jsonify({'success': True, 'has_data': False, 'message': 'Insufficient data (need both self-assessment and manager 360)'})
    
    return jsonify({'success': True, 'has_data': True, 'result': result})



# ═══════════════════════════════════════════════════════════════════
# GLOBAL AUDIT HANDLER (Phase 8 - logs sensitive page access)
# ═══════════════════════════════════════════════════════════════════

@app.before_request
def _audit_before_request():
    """Log access to sensitive endpoints."""
    try:
        from flask import request as _r, session as _s
        
        if not _s.get('user_id'):
            return  # not logged in
        
        # List of endpoints to audit (with their risk levels)
        sensitive_endpoints = {
            'view_risk_profile': ('sensitive_view', 'low'),
            'mgr360_form': ('mgr360_view', 'low'),
            'mgr360_hub': ('mgr360_view', 'info'),
            'quick_approvals_hub': ('quick_review_view', 'info'),
            'bias_monitor': ('sensitive_view', 'low'),
            'manage_users': ('sensitive_view', 'medium'),
            'pending_approvals': ('sensitive_view', 'medium'),
            'compliance_dashboard': ('sensitive_view', 'low'),
            'analytics': ('sensitive_view', 'low'),
            'performance_reviews': ('sensitive_view', 'low'),
        }
        
        ep = _r.endpoint
        if ep in sensitive_endpoints:
            action_type, risk = sensitive_endpoints[ep]
            
            # Extract target if present
            target_id = None
            for key in ('employee_id', 'user_id', 'assessment_id'):
                v = _r.view_args.get(key) if _r.view_args else None
                if v:
                    target_id = v
                    break
            
            try:
                audit_action(action_type, target_employee_id=target_id,
                            target_resource=ep, risk_level=risk)
            except Exception:
                pass
    except Exception:
        # Don't crash request on audit failure
        pass



@app.route('/security/incidents')
@login_required
@require_role_strict(['hr_head', 'institution_manager', 'super_admin'])
def security_incidents_page():
    """View open security incidents."""
    iid = session.get('institution_id')
    
    audit_action('sensitive_view', target_resource='security_incidents')
    
    incidents = safe_query("""
        SELECT si.*, u.full_name AS actor_name, u.email AS actor_email, u.role AS actor_role
        FROM security_incidents si
        LEFT JOIN users u ON u.id = si.actor_user_id
        WHERE si.institution_id=%s
        ORDER BY 
          CASE si.severity 
            WHEN 'critical' THEN 1 
            WHEN 'high' THEN 2 
            WHEN 'medium' THEN 3 
            ELSE 4 
          END,
          si.created_at DESC
        LIMIT 100
    """, (iid,), default=[])
    
    stats = {
        'critical': sum(1 for i in incidents if i.get('severity') == 'critical'),
        'high': sum(1 for i in incidents if i.get('severity') == 'high'),
        'open': sum(1 for i in incidents if i.get('status') == 'open'),
        'total': len(incidents)
    }
    
    return render_template('staff/security_incidents.html', incidents=incidents, stats=stats)



# ═══════════════════════════════════════════════════════════════════
# COMPLIANCE DASHBOARD (Phase 9)
# ═══════════════════════════════════════════════════════════════════

@app.route('/compliance')
@login_required
@require_role_strict(['hr_head', 'institution_manager', 'super_admin'])
def compliance_home():
    """Compliance Center homepage with quick stats."""
    iid = session.get('institution_id')
    
    audit_action('sensitive_view', target_resource='compliance_home')
    
    stats = {
        'bias_flags': safe_query(
            "SELECT COUNT(*) AS c FROM bias_flags WHERE institution_id=%s AND status='new'",
            (iid,), one=True, default={}).get('c', 0),
        'security_open': safe_query(
            "SELECT COUNT(*) AS c FROM security_incidents WHERE institution_id=%s AND status='open'",
            (iid,), one=True, default={}).get('c', 0),
        'pending_approvals': safe_query(
            "SELECT COUNT(*) AS c FROM approval_chain WHERE institution_id=%s AND final_status='pending'",
            (iid,), one=True, default={}).get('c', 0),
        'audit_today': safe_query(
            "SELECT COUNT(*) AS c FROM audit_log WHERE institution_id=%s AND created_at >= CURDATE()",
            (iid,), one=True, default={}).get('c', 0),
    }
    
    recent_incidents = safe_query("""
        SELECT * FROM security_incidents 
        WHERE institution_id=%s AND severity IN ('high','critical')
        ORDER BY created_at DESC LIMIT 5
    """, (iid,), default=[])
    
    recent_audit = safe_query("""
        SELECT al.*, u.full_name AS actor_name
        FROM audit_log al
        LEFT JOIN users u ON u.id = al.actor_user_id
        WHERE al.institution_id=%s
        ORDER BY al.created_at DESC LIMIT 10
    """, (iid,), default=[])
    
    return render_template('staff/compliance_home.html',
                          stats=stats, recent_incidents=recent_incidents, recent_audit=recent_audit)


@app.route('/compliance/approval-chain')
@login_required
@require_role_strict(['hr_head', 'institution_manager', 'super_admin'])
def approval_chain_page():
    """Pending let-go approvals."""
    iid = session.get('institution_id')
    
    chains = safe_query("""
        SELECT ac.*, 
               u.full_name AS employee_name,
               m.full_name AS initiator_name
        FROM approval_chain ac
        JOIN users u ON u.id = ac.employee_id
        LEFT JOIN users m ON m.id = ac.initiated_by
        WHERE ac.institution_id=%s
        ORDER BY ac.final_status, ac.created_at DESC
        LIMIT 50
    """, (iid,), default=[])
    
    return render_template('staff/approval_chain.html', chains=chains)


@app.route('/compliance/audit-log')
@login_required
@require_role_strict(['hr_head', 'institution_manager', 'super_admin'])
def audit_log_page():
    """View audit log."""
    iid = session.get('institution_id')
    
    logs = safe_query("""
        SELECT al.*, u.full_name AS actor_name
        FROM audit_log al
        LEFT JOIN users u ON u.id = al.actor_user_id
        WHERE al.institution_id=%s
        ORDER BY al.created_at DESC
        LIMIT 200
    """, (iid,), default=[])
    
    return render_template('staff/audit_log.html', logs=logs)


@app.route('/api/approval-chain/decide', methods=['POST'])
@login_required
@require_role_strict(['hr_head', 'institution_manager', 'super_admin'])
def api_approval_chain_decide():
    """HR Head approves/rejects a let_go."""
    actor_id = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    try:
        chain_id = int(request.form.get('chain_id'))
        decision = request.form.get('decision')  # 'approved' or 'rejected'
        notes = request.form.get('notes', '').strip()
        
        if decision not in ('approved', 'rejected'):
            return jsonify({'success': False, 'message': 'Invalid decision'}), 400
        
        if not notes or len(notes) < 10:
            return jsonify({'success': False, 'message': 'Notes required (min 10 chars)'}), 400
        
        chain = safe_query("SELECT * FROM approval_chain WHERE id=%s AND institution_id=%s",
                          (chain_id, iid), one=True, default=None)
        if not chain:
            return jsonify({'success': False, 'message': 'Not found'}), 404
        
        if role == 'hr_head':
            execute("""
                UPDATE approval_chain SET 
                    hr_head_approver_id=%s, hr_head_decision=%s, 
                    hr_head_notes=%s, hr_head_decided_at=NOW(),
                    final_status=%s
                WHERE id=%s
            """, (actor_id, decision, notes, decision, chain_id))
        else:
            execute("""
                UPDATE approval_chain SET 
                    inst_mgr_approver_id=%s, inst_mgr_decision=%s,
                    inst_mgr_decided_at=NOW(),
                    final_status=%s
                WHERE id=%s
            """, (actor_id, decision, decision, chain_id))
        
        audit_action('hr_decision', target_employee_id=chain.get('employee_id'),
                    target_resource=f'approval_chain:{chain_id}',
                    metadata={'decision': decision, 'role': role},
                    risk_level='high')
        
        return jsonify({'success': True, 'message': f'Decision recorded: {decision}'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400



# ═══════════════════════════════════════════════════════════════════
# 🎯 PHASE 2: SIDE-BY-SIDE DEPT HEAD REVIEW
# ═══════════════════════════════════════════════════════════════════

# Dimension definitions: staff column → manager column → label/icon
OBSERVER_QUESTIONS = {
    'purpose': [
        "This employee understands how their work creates real impact.",
        "They connect their daily tasks to the team's bigger goals.",
    ],
    'clarity': [
        "This employee is clear about what is expected of them.",
        "They know how their performance is measured.",
    ],
    'growth': [
        "This employee actively seeks opportunities to learn and grow.",
        "They have shown measurable skill development recently.",
        "I see a clear growth path for this employee here.",
    ],
    'empowerment': [
        "This employee is trusted to make decisions in their role.",
        "They take ownership without needing constant direction.",
        "They have the autonomy needed to do their job well.",
    ],
    'connection': [
        "This employee collaborates well with the team.",
        "They feel like a valued part of the department.",
        "They build positive working relationships.",
        "They communicate openly with colleagues.",
    ],
    'wellbeing': [
        "This employee maintains a healthy, sustainable workload.",
        "They show consistent energy and engagement.",
        "They manage stress and pressure effectively.",
        "Their wellbeing appears stable and supported.",
    ],
    'recognition': [
        "This employee receives fair recognition for good work.",
        "Their contributions are visible and acknowledged.",
    ],
}


DIMENSION_MAP = [
    {'key': 'purpose',     'staff_col': 'purpose_score',     'mgr_col': 'mgr_purpose',     'label': 'Purpose & Meaning',  'icon': '🎯'},
    {'key': 'clarity',     'staff_col': 'clarity_score',     'mgr_col': 'mgr_clarity',     'label': 'Clarity & Direction', 'icon': '🧭'},
    {'key': 'growth',      'staff_col': 'growth_score',      'mgr_col': 'mgr_growth',      'label': 'Growth & Development','icon': '📈'},
    {'key': 'empowerment', 'staff_col': 'empowerment_score', 'mgr_col': 'mgr_empowerment', 'label': 'Empowerment',         'icon': '⚡'},
    {'key': 'connection',  'staff_col': 'connection_score',  'mgr_col': 'mgr_connection',  'label': 'Connection & Belonging','icon': '🤝'},
    {'key': 'wellbeing',   'staff_col': 'wellbeing_score',   'mgr_col': 'mgr_wellbeing',   'label': 'Wellbeing',           'icon': '💚'},
    {'key': 'recognition', 'staff_col': 'recognition_score', 'mgr_col': 'mgr_recognition', 'label': 'Recognition',         'icon': '🏆'},
]


@app.route('/dept-review/<int:assessment_id>')
@login_required
def dept_review_page(assessment_id):
    """Side-by-side review: staff self-assessment vs dept head ratings."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ You do not have permission to review assessments', 'error')
        return redirect(url_for('dashboard'))
    
    # Fetch assessment + employee
    assessment = safe_query("""
        SELECT a.*, u.full_name, u.email, u.department, u.employee_code, u.institution_id AS emp_inst_id
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        WHERE a.id = %s
    """, (assessment_id,), one=True, default=None)
    
    if not assessment:
        flash('⛔ Assessment not found', 'error')
        return redirect(url_for('dashboard'))
    
    # Cross-institution check
    if assessment.get('emp_inst_id') != iid and role != 'super_admin':
        try:
            log_security_incident('cross_dept_access_attempt', 'critical',
                                 f'Cross-institution dept review attempt for assessment {assessment_id}',
                                 target_resource=f'assessment:{assessment_id}')
        except Exception:
            pass
        flash('⛔ Cross-institution access denied', 'error')
        return redirect(url_for('dashboard'))
    
    # Cross-department check for dept_head
    if role == 'dept_head':
        my_dept = safe_query("SELECT department FROM users WHERE id=%s", (uid,),
                            one=True, default={}).get('department')
        if assessment.get('department') != my_dept:
            flash('⛔ You can only review staff in your department', 'error')
            return redirect(url_for('dashboard'))
    
    # Build employee dict
    employee = {
        'id': assessment.get('user_id'),
        'full_name': assessment.get('full_name'),
        'email': assessment.get('email'),
        'department': assessment.get('department'),
        'employee_code': assessment.get('employee_code'),
    }
    
    # Build dimensions list for template
    DIM_DESC = {
        'purpose': 'Does this employee find meaning and impact in their work?',
        'clarity': 'Is this employee clear on expectations and how success is measured?',
        'growth': 'Is this employee learning, developing, and progressing?',
        'empowerment': 'Is this employee trusted and autonomous in their role?',
        'connection': 'Is this employee well-connected and valued in the team?',
        'wellbeing': 'Is this employee wellbeing and workload sustainable?',
        'recognition': 'Is this employee fairly recognised for good work?',
    }
    DIM_PROMPT = {
        'purpose': 'Rate how strongly this employee demonstrates purpose & meaning.',
        'clarity': 'Rate how clearly this employee understands their role & goals.',
        'growth': 'Rate this employee growth and development trajectory.',
        'empowerment': 'Rate how empowered and autonomous this employee is.',
        'connection': 'Rate how connected and engaged this employee is with the team.',
        'wellbeing': 'Rate the sustainability of this employee wellbeing & workload.',
        'recognition': 'Rate how well this employee is recognised for their work.',
    }
    DIM_COLORS = {
        'purpose': '#6366f1', 'clarity': '#3b82f6', 'growth': '#f59e0b',
        'empowerment': '#a855f7', 'connection': '#ec4899', 'wellbeing': '#22c55e',
        'recognition': '#eab308',
    }
    dimensions = []
    for d in DIMENSION_MAP:
        staff_val = assessment.get(d['staff_col'])
        try:
            staff_val = round(float(staff_val), 1) if staff_val is not None else None
        except (TypeError, ValueError):
            staff_val = None
        dimensions.append({
            'key': d['key'],
            'label': d['label'],
            'icon': d['icon'],
            'desc': DIM_DESC.get(d['key'], ''),
            'prompt': DIM_PROMPT.get(d['key'], 'Rate this dimension 1-5.'),
            'color': DIM_COLORS.get(d['key'], '#6366f1'),
            'staff_score': staff_val,
            'field_name': "mgr_" + d['key'],
        })
    
    audit_action('quick_review_view', target_employee_id=assessment.get('user_id'),
                target_resource=f'dept_review:{assessment_id}')
    
    # Read-only guard: once the case has advanced past the HoD review stage,
    # render the comprehensive RESULT page INLINE (no redirect hop — avoids
    # any session/redirect interaction that was bouncing users to dashboard).
    _ws = (assessment.get('workflow_status') or '')
    _locked_states = ('predicted', 'officer_review_pending', 'hr_head_pending',
                      'decision_sent', 'implemented', 'closed')
    if _ws in _locked_states and role == 'dept_head':
        _mgr360 = safe_query(
            "SELECT * FROM manager_360_inputs WHERE assessment_id=%s ORDER BY id DESC LIMIT 1",
            (assessment_id,), one=True, default={}) or {}
        _pred = safe_query(
            "SELECT p.* FROM predictions p JOIN employee_self_assessments esa "
            "ON esa.prediction_id = p.id WHERE esa.id = %s LIMIT 1",
            (assessment_id,), one=True, default={}) or {}
        _ml = {}
        try:
            _raw = assessment.get('prediction_inputs_json')
            if _raw:
                _ml = _json_str.loads(_raw) if isinstance(_raw, str) else _raw
        except Exception:
            _ml = {}
        _churn_pct = int(round(float(_ml.get('churn_probability') or _pred.get('probability') or 0) * 100))
        _risk = _ml.get('risk_level') or _pred.get('risk_level') or 'medium'
        _drivers = _ml.get('top_drivers') or []
        _dims = []
        for d in DIMENSION_MAP:
            _sv = assessment.get(d['staff_col'])
            _mv = _mgr360.get(d['mgr_col'])
            _dims.append({'label': d['label'], 'icon': d['icon'],
                          'staff': (round(float(_sv), 1) if _sv is not None else None),
                          'mgr': (_mv if _mv is not None else None)})
        _officers = safe_query(
            "SELECT wa.* FROM workflow_assignments wa WHERE wa.assessment_id=%s ORDER BY wa.id ASC",
            (assessment_id,), default=[]) or []
        _features = (_ml.get('features') if isinstance(_ml, dict) else None) or {}
        return render_template('staff/prediction_result.html',
                               assessment=assessment, mgr360=_mgr360, pred=_pred,
                               churn_pct=_churn_pct, risk_level=_risk,
                               top_drivers=_drivers, dims=_dims, officers=_officers,
                               features=_features, advice=_pred.get('advice'),
                               manager_recommendation=_mgr360.get('manager_recommendation'))

    return render_template('staff/dept_review.html',
                          assessment=assessment, employee=employee, dimensions=dimensions)


@app.route('/api/dept-review/submit', methods=['POST'])
@login_required
def api_dept_review_submit():
    """Save the dept head review with side-by-side ratings."""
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
            ok, reason = check_rate_limit(uid, 'dept_review', min_seconds_between=10, max_per_24h=100)
            if not ok:
                return jsonify({'success': False, 'message': reason}), 429
        except Exception:
            pass
        
        # Verify assessment
        assess = safe_query("""
            SELECT a.id, a.user_id, a.institution_id, a.workflow_status, a.is_frozen,
                   u.department, u.institution_id AS emp_inst_id
            FROM employee_self_assessments a
            JOIN users u ON u.id = a.user_id
            WHERE a.id = %s
        """, (assessment_id,), one=True, default=None)
        
        if not assess:
            return jsonify({'success': False, 'message': 'Assessment not found'}), 404
        
        if assess.get('emp_inst_id') != iid and role != 'super_admin':
            return jsonify({'success': False, 'message': 'Cross-institution denied'}), 403
        
        if assess.get('is_frozen'):
            return jsonify({'success': False, 'message': 'Assessment is frozen'}), 403
        
        # Collect dimension ratings + notes
        dim_ratings = {}
        dim_notes_combined = []
        for d in DIMENSION_MAP:
            val = request.form.get(f"mgr_{d['key']}")
            note = request.form.get(f"note_{d['key']}", '').strip()
            if val:
                try:
                    dim_ratings[d['mgr_col']] = int(val)
                except ValueError:
                    dim_ratings[d['mgr_col']] = 3
            if note:
                dim_notes_combined.append(f"[{d['label']}]: {note}")
        
        dim_notes_text = "\n".join(dim_notes_combined) if dim_notes_combined else None
        
        # Collect manager fields
        try:
            quality = int(request.form.get('quality_of_work', 3))
            reliability = int(request.form.get('reliability_score', 3))
            initiative = int(request.form.get('initiative_shown', 3))
            skills = int(request.form.get('skills_proficiency', 3))
            goal_pct = int(request.form.get('goal_achievement_pct', 70))
            disengagement = request.form.get('visible_disengagement', '0') == '1'
            recommendation = request.form.get('manager_recommendation', 'retain_standard')
            general_notes = request.form.get('general_notes', '').strip() or None
        except ValueError as e:
            return jsonify({'success': False, 'message': f'Invalid input: {e}'}), 400
        
        # Detect anomalies
        try:
            values_for_anomaly = {
                'quality_of_work': quality, 'reliability_score': reliability,
                'manager_recommendation': recommendation,
                'visible_disengagement': disengagement,
            }
            anomaly_score, anomaly_flags = detect_mgr360_anomalies(values_for_anomaly, uid, iid)
        except Exception:
            anomaly_score, anomaly_flags = 0.0, []
        
        # Compute review cycle
        from datetime import datetime as _dt
        now = _dt.now()
        quarter = (now.month - 1) // 3 + 1
        review_cycle = f"{now.year}-Q{quarter}"
        
        # Compute hash
        try:
            all_values = dict(dim_ratings)
            all_values.update({'quality': quality, 'reliability': reliability,
                              'recommendation': recommendation})
            content_hash = compute_content_hash(all_values)
        except Exception:
            content_hash = None
        
        # Insert into manager_360_inputs
        _cursorbomb_id = execute("""
            INSERT INTO manager_360_inputs (
                employee_id, institution_id, manager_id, assessment_id,
                quality_of_work, skills_proficiency, initiative_shown,
                reliability_score, goal_achievement_pct,
                visible_disengagement, manager_recommendation,
                confidential_notes,
                mgr_purpose, mgr_clarity, mgr_growth, mgr_empowerment,
                mgr_connection, mgr_wellbeing, mgr_recognition,
                dimension_notes,
                content_hash, submission_ip, anomaly_score, anomaly_flags,
                review_cycle
            ) VALUES (
                %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s,
                %s,
                %s, %s, %s, %s,
                %s
            )
        """, (
            employee_id, iid, uid, assessment_id,
            quality, skills, initiative, reliability, goal_pct,
            disengagement, recommendation, general_notes,
            dim_ratings.get('mgr_purpose'), dim_ratings.get('mgr_clarity'),
            dim_ratings.get('mgr_growth'), dim_ratings.get('mgr_empowerment'),
            dim_ratings.get('mgr_connection'), dim_ratings.get('mgr_wellbeing'),
            dim_ratings.get('mgr_recognition'),
            dim_notes_text,
            content_hash, request.remote_addr, anomaly_score,
            _json_str.dumps(anomaly_flags) if anomaly_flags else None,
            review_cycle
        ))
        new_mgr360_id = _cursorbomb_id
        
        # Update assessment status + link
        execute("""
            UPDATE employee_self_assessments
            SET workflow_status = 'dept_reviewed',
                active_mgr360_id = %s
            WHERE id = %s
        """, (new_mgr360_id, assessment_id))
        
        # Audit
        try:
            audit_action('mgr360_submit', target_employee_id=employee_id,
                        target_resource=f'mgr360:{new_mgr360_id}',
                        metadata={
                            'recommendation': recommendation,
                            'review_cycle': review_cycle,
                            'anomaly_score': anomaly_score,
                            'has_notes': bool(dim_notes_text),
                        },
                        risk_level='high' if recommendation == 'let_go' else 'low')
        except Exception:
            pass
        
        # Determine next URL
        next_url = url_for('prediction_form_page', assessment_id=assessment_id)
        
        return jsonify({
            'success': True,
            'mgr360_id': new_mgr360_id,
            'next_url': next_url,
            'message': 'Review saved'
        })
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 400



# ═══════════════════════════════════════════════════════════════════
# 🧠 PHASE 3: HYBRID PREDICTION FORM
# ═══════════════════════════════════════════════════════════════════

def smart_blend(staff_score, manager_score, staff_weight=0.4, manager_weight=0.6):
    """
    Blend staff self-rating with manager rating.
    Default: Staff 40% + Manager 60% (manager has more objective view).
    Returns tuple (blended_value, source_desc).
    """
    if staff_score is None and manager_score is None:
        return None, "no data"
    if staff_score is None:
        return float(manager_score), f"manager only ({manager_score})"
    if manager_score is None:
        return float(staff_score), f"staff only ({staff_score})"
    
    staff_score = float(staff_score)
    manager_score = float(manager_score)
    
    diff = abs(staff_score - manager_score)
    
    if diff <= 1:
        # Agreement
        blended = staff_score * staff_weight + manager_score * manager_weight
        desc = f"blended (staff {staff_score:.1f} × 40% + mgr {manager_score:.1f} × 60%)"
    elif diff <= 2:
        # Mild disagreement → lean toward manager
        blended = staff_score * 0.3 + manager_score * 0.7
        desc = f"weighted toward manager (gap: {diff:.1f})"
    else:
        # Major disagreement → mostly manager + flag
        blended = staff_score * 0.25 + manager_score * 0.75
        desc = f"⚠ major gap ({diff:.1f}) — heavily weighted to manager"
    
    return round(blended, 2), desc


def build_prediction_inputs(assessment, mgr360, user_data):
    """
    Build the 16 ML features with auto-fill + smart blend.
    Returns list of dicts: [{key, label, raw_value, display_value, confidence, source_desc, is_auto}, ...]
    """
    from datetime import date as _date
    
    auto_fields = []
    
    # Direct DB fields (8) - HIGH confidence
    # 1. Age (computed from hire_date if not present)
    age = user_data.get('age')
    if not age and user_data.get('hire_date'):
        try:
            age = (_date.today() - user_data['hire_date']).days // 365 + 22  # estimate
        except Exception:
            age = 30
    age = age or 30
    auto_fields.append({
        'key': 'age', 'label': 'Age', 'raw_value': age, 'display_value': f"{age} years",
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 2. Gender
    gender = user_data.get('gender') or 'Male'
    auto_fields.append({
        'key': 'gender', 'label': 'Gender', 'raw_value': gender, 'display_value': gender,
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 3. Marital status
    marital = user_data.get('marital_status') or 'Single'
    auto_fields.append({
        'key': 'marital_status', 'label': 'Marital Status', 'raw_value': marital, 'display_value': marital,
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 4. Education level
    edu = user_data.get('education_level') or 'Bachelor'
    auto_fields.append({
        'key': 'education_level', 'label': 'Education', 'raw_value': edu, 'display_value': edu,
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 5. Department
    dept = user_data.get('department') or 'Operations'
    auto_fields.append({
        'key': 'department', 'label': 'Department', 'raw_value': dept, 'display_value': dept,
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 6. Job level
    job_level = user_data.get('job_level') or 2
    auto_fields.append({
        'key': 'job_level', 'label': 'Job Level', 'raw_value': job_level, 'display_value': f"Level {job_level}",
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 7. Monthly salary
    salary = user_data.get('monthly_salary') or 500
    auto_fields.append({
        'key': 'monthly_salary', 'label': 'Monthly Salary', 'raw_value': float(salary), 'display_value': f"{float(salary):.0f} OMR",
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 8. Distance from home
    distance = user_data.get('distance_from_home_km') or 10
    auto_fields.append({
        'key': 'distance_from_home_km', 'label': 'Distance from Home', 'raw_value': float(distance), 'display_value': f"{float(distance):.0f} km",
        'confidence': 'high', 'source_desc': 'from HR records', 'is_auto': True
    })
    
    # 9. Years at company (computed)
    hire_date = user_data.get('hire_date')
    if hire_date:
        try:
            years_at = (_date.today() - hire_date).days / 365.0
        except Exception:
            years_at = 1.0
    else:
        years_at = 1.0
    auto_fields.append({
        'key': 'years_at_company', 'label': 'Years at Company', 'raw_value': round(years_at, 1), 
        'display_value': f"{years_at:.1f} years",
        'confidence': 'high', 'source_desc': 'computed from hire date', 'is_auto': True
    })
    
    # 10. Years since last promotion
    ysp = user_data.get('years_since_last_promotion')
    if ysp is None:
        ysp = max(0, years_at - 0.5)
    auto_fields.append({
        'key': 'years_since_last_promotion', 'label': 'Years Since Promotion', 
        'raw_value': round(float(ysp), 1), 'display_value': f"{float(ysp):.1f} years",
        'confidence': 'medium', 'source_desc': 'from HR records (medium confidence)', 'is_auto': True
    })
    
    # 11-13. SMART BLENDED FIELDS
    
    # 11. Job Satisfaction (staff wellbeing + mgr wellbeing)
    staff_wb = assessment.get('wellbeing_score')
    mgr_wb = mgr360.get('mgr_wellbeing') if mgr360 else None
    blended, desc = smart_blend(staff_wb, mgr_wb)
    if blended is None:
        blended = 3.0
        desc = "default (no data)"
    auto_fields.append({
        'key': 'job_satisfaction', 'label': 'Job Satisfaction', 
        'raw_value': blended, 'display_value': f"{blended:.2f}/5",
        'confidence': 'medium', 'source_desc': desc, 'is_auto': True
    })
    
    # 12. Work-Life Balance (staff wellbeing + mgr wellbeing, equal weight)
    blended_wlb, desc_wlb = smart_blend(staff_wb, mgr_wb, staff_weight=0.5, manager_weight=0.5)
    if blended_wlb is None:
        blended_wlb = 3.0
        desc_wlb = "default"
    auto_fields.append({
        'key': 'work_life_balance', 'label': 'Work-Life Balance',
        'raw_value': blended_wlb, 'display_value': f"{blended_wlb:.2f}/5",
        'confidence': 'medium', 'source_desc': f"50/50 blend: {desc_wlb}", 'is_auto': True
    })
    
    # 13. Performance Rating (mgr quality 70% + mgr reliability 30%)
    if mgr360:
        quality = float(mgr360.get('quality_of_work') or 3)
        reliability = float(mgr360.get('reliability_score') or 3)
        perf = round(quality * 0.7 + reliability * 0.3, 2)
        perf_desc = f"mgr quality {quality:.0f} × 70% + reliability {reliability:.0f} × 30%"
    else:
        perf = 3.0
        perf_desc = "default (no manager data)"
    auto_fields.append({
        'key': 'performance_rating', 'label': 'Performance Rating',
        'raw_value': perf, 'display_value': f"{perf:.2f}/5",
        'confidence': 'high' if mgr360 else 'low', 'source_desc': perf_desc, 'is_auto': True
    })
    
    # MANUAL FIELDS (5): handled by template — not in auto_fields
    manual_fields = [
        {'key': 'overtime_hours_monthly', 'label': 'Overtime Hours / Month'},
        {'key': 'training_hours_last_year', 'label': 'Training Hours Last Year'},
        {'key': 'business_travel', 'label': 'Business Travel Frequency'},
        {'key': 'num_companies_worked_before', 'label': 'Companies Worked Before'},
        {'key': 'risk_factors_notes', 'label': 'Risk Factors Notes'},
    ]
    
    return auto_fields, manual_fields


@app.route('/predictions/pending')
@login_required
def predictions_pending():
    """List assessments ready for ML prediction (dept_reviewed status)."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        flash('Permission denied', 'error')
        return redirect(url_for('dashboard'))
    
    where_clause = "a.workflow_status = 'dept_reviewed' AND a.institution_id = %s"
    params = [iid]
    
    if role == 'dept_head':
        dept_row = query("SELECT department FROM users WHERE id = %s", (uid,), one=True)
        if dept_row and dept_row.get('department'):
            where_clause += " AND u.department = %s"
            params.append(dept_row['department'])
    
    assessments = query(f"""
        SELECT a.id, a.user_id, a.workflow_status, a.created_at AS staff_submitted_at,
               ROUND(a.overall_score, 2) AS overall_score,
               a.risk_level,
               u.full_name, u.email, u.department, u.employee_code,
               m.id AS mgr360_id, m.manager_recommendation, m.created_at AS mgr_reviewed_at
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        LEFT JOIN manager_360_inputs m ON m.assessment_id = a.id
        WHERE {where_clause}
        ORDER BY a.id DESC
        LIMIT 100
    """, tuple(params)) or []
    
    return render_template('staff/predictions_pending.html', 
                          assessments=assessments,
                          role=role)

@app.route('/prediction/<int:assessment_id>')
@login_required
def prediction_form_page(assessment_id):
    """Hybrid prediction form: auto-filled + manual fields."""
    import traceback
    try:
        uid = session.get('user_id')
        iid = session.get('institution_id')
        role = session.get('role')
        
        if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
            return f"<h1>Permission denied</h1><p>Role: {role}</p><a href='/dashboard'>Back</a>", 403
        
        assessment = safe_query("""
            SELECT a.*, u.full_name, u.email, u.department, u.employee_code,
                   NULL AS age, u.gender, u.marital_status, u.education_level,
                   u.job_level, NULL AS monthly_salary, u.distance_from_home_km,
                   u.hire_date, u.years_since_last_promotion,
                   u.institution_id AS emp_inst_id
            FROM employee_self_assessments a
            JOIN users u ON u.id = a.user_id
            WHERE a.id = %s
        """, (assessment_id,), one=True, default=None)
        
        if not assessment:
            return f"<h1>Assessment not found</h1><p>ID: {assessment_id}</p><a href='/dashboard'>Back</a>", 404
        
        if assessment.get('emp_inst_id') != iid and role != 'super_admin':
            return f"<h1>Cross-institution denied</h1><p>emp_inst={assessment.get('emp_inst_id')}, your iid={iid}</p>", 403
        
        mgr360 = safe_query("""
            SELECT * FROM manager_360_inputs
            WHERE assessment_id=%s OR (employee_id=%s AND assessment_id IS NULL)
            ORDER BY created_at DESC LIMIT 1
        """, (assessment_id, assessment.get('user_id')), one=True, default=None)
        
        if not mgr360:
            return f"<h1>No manager review found</h1><p><a href='/dept-review/{assessment_id}'>Do review first</a></p>", 404
        
        user_data = {
            'age': assessment.get('age'),
            'gender': assessment.get('gender'),
            'marital_status': assessment.get('marital_status'),
            'education_level': assessment.get('education_level'),
            'department': assessment.get('department'),
            'job_level': assessment.get('job_level'),
            'monthly_salary': assessment.get('monthly_salary'),
            'distance_from_home_km': assessment.get('distance_from_home_km'),
            'hire_date': assessment.get('hire_date'),
            'years_since_last_promotion': assessment.get('years_since_last_promotion'),
        }
        
        try:
            auto_fields, manual_fields = build_prediction_inputs(assessment, mgr360, user_data)
        except Exception as bp_err:
            return f"<h1>build_prediction_inputs failed</h1><pre>{traceback.format_exc()}</pre>", 500
        
        employee = {
            'id': assessment.get('user_id'),
            'full_name': assessment.get('full_name'),
            'email': assessment.get('email'),
            'department': assessment.get('department'),
            'employee_code': assessment.get('employee_code'),
        }
        
        high_conf = sum(1 for f in auto_fields if f.get('confidence') == 'high')
        confidence_pct = int(100 * high_conf / max(len(auto_fields), 1))
        
        try:
            audit_action('sensitive_view', target_employee_id=assessment.get('user_id'),
                        target_resource=f'prediction_form:{assessment_id}')
        except Exception:
            pass
        
        try:
            return render_template('staff/prediction_form.html',
                                  assessment=assessment, employee=employee, mgr360=mgr360,
                                  auto_fields=auto_fields, manual_fields=manual_fields,
                                  confidence_pct=confidence_pct)
        except Exception as rt_err:
            return f"<h1>Template render failed</h1><pre>{traceback.format_exc()}</pre>", 500
    
    except Exception as e:
        return f"<h1>Unexpected error in prediction_form_page</h1><pre>{traceback.format_exc()}</pre>", 500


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
        
        # ── Save to the predictions table (correct schema) + link it ──
        # This is what triage_assessment() joins on (esa.prediction_id).
        # NOTE: uses only vars that exist in THIS function scope (assess,
        # employee_id, features). status enum = open/in_review/resolved/closed.
        new_prediction_id = None
        try:
            _advice = ('retain' if churn_prob < 0.5
                       else ('monitor' if churn_prob < 0.75 else 'intervene'))
            _emp_name = (assess.get('full_name') if isinstance(assess, dict) else None) \
                        or safe_query("SELECT full_name FROM users WHERE id=%s",
                                      (employee_id,), one=True, default={}).get('full_name') \
                        or 'Employee'
            # Resolve department_id so History / My-Team (which filter by
            # department_id) can see this prediction.
            _dept_id = None
            try:
                _emp_row = safe_query("SELECT department_id, department FROM users WHERE id=%s",
                                      (employee_id,), one=True, default={}) or {}
                _dept_id = _emp_row.get('department_id')
                if not _dept_id:
                    _dn = _emp_row.get('department') or features.get('department')
                    if _dn:
                        _dr = safe_query("SELECT id FROM departments WHERE institution_id=%s AND name=%s LIMIT 1",
                                         (iid, _dn), one=True, default={}) or {}
                        _dept_id = _dr.get('id')
            except Exception:
                _dept_id = None
            new_prediction_id = execute("""
                INSERT INTO predictions (
                    institution_id, created_by, employee_profile_id, employee_name,
                    created_at, age, salary, years, department, department_id,
                    overtime, work_life_balance, job_satisfaction,
                    distance_from_home, last_promotion_years, performance_rating,
                    churn_result, probability, risk_level, advice,
                    status, prediction_method, notes
                ) VALUES (
                    %s, %s, %s, %s,
                    NOW(), %s, %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s, %s,
                    'open', %s, %s
                )
            """, (
                iid, uid, employee_id, _emp_name,
                features.get('age'), features.get('monthly_salary'),
                features.get('years_at_company'), features.get('department'), _dept_id,
                features.get('overtime_hours_monthly'), features.get('work_life_balance'),
                features.get('job_satisfaction'),
                features.get('distance_from_home_km'), features.get('years_since_last_promotion'),
                features.get('performance_rating'),
                ('Yes' if churn_prob >= 0.5 else 'No'), churn_prob, risk_level, _advice,
                'smart_fusion',  # enum: smart_fusion/existing_employee/quick_view
                _json_str.dumps(prediction_inputs_data)
            ))
        except Exception as e:
            import traceback as _tb; _tb.print_exc()
            print(f"predictions insert warning: {e}")

        # Link the prediction to the assessment so triage can find it
        if new_prediction_id:
            try:
                execute("UPDATE employee_self_assessments SET prediction_id=%s WHERE id=%s",
                        (new_prediction_id, assessment_id))
            except Exception as e:
                print(f"link prediction_id warning: {e}")
        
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
        
        # ── Determine next URL (role-aware) ──
        # HoD: prediction done + case auto-routed to officers → back to their
        # dashboard (the officer audit page is officer/HR-only). Officers/HR
        # go straight to the audit detail.
        if role in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
            next_url = url_for('hr_officer_audit_page', assessment_id=assessment_id)
        else:
            # HoD: go to the comprehensive result page (not the bare dashboard)
            try:
                next_url = url_for('dept_review_page', assessment_id=assessment_id)
            except Exception:
                next_url = url_for('dashboard')
        
        # ═══════════════════════════════════════════════════════════════
        # 🚀 WORLD-CLASS WORKFLOW TRIGGER
        # When HoD completes ML prediction → auto-route to HR officers
        # via smart triage engine (parallel routing, SLA tracking)
        # ═══════════════════════════════════════════════════════════════
        triage_result = None
        workflow_assignments_count = 0
        try:
            # Use the prediction row we just created (predictions has no
            # assessment_id column; it's linked via esa.prediction_id).
            pred_id = new_prediction_id if 'new_prediction_id' in locals() else None
            if not pred_id:
                _row = safe_query(
                    "SELECT prediction_id FROM employee_self_assessments WHERE id=%s",
                    (assessment_id,), one=True, default=None)
                pred_id = (_row or {}).get('prediction_id')
            
            # Only trigger if HoD just completed (avoid re-triggering)
            existing_assignments = safe_query(
                "SELECT COUNT(*) as cnt FROM workflow_assignments WHERE assessment_id=%s",
                (assessment_id,), one=True, default={'cnt': 0}
            )
            if (existing_assignments or {}).get('cnt', 0) == 0:
                # Run triage + create assignments
                triage_result = triage_assessment(assessment_id)
                _wf = create_workflow_assignments(assessment_id, pred_id)
                if isinstance(_wf, dict):
                    workflow_assignments_count = _wf.get('count', 0)
                    _routed_types = _wf.get('mandatory', []) + _wf.get('conditional', [])
                else:
                    workflow_assignments_count = _wf or 0
                    _routed_types = []
                log.info(f"[Workflow] Triggered for assessment {assessment_id}: "
                         f"{workflow_assignments_count} assignments created")
            else:
                log.info(f"[Workflow] Skipped — already has assignments for assessment {assessment_id}")
        except Exception as we:
            log.error(f"[Workflow] Trigger failed: {we}")
            # Don't fail the prediction; workflow can be retried later
        
        try:
            _result_url = url_for('dept_review_page', assessment_id=assessment_id)
        except Exception:
            _result_url = next_url
        return jsonify({
            'success': True,
            'churn_pct': int(churn_prob * 100),
            'risk_level': risk_level,
            'top_drivers': top_drivers[:3],  # send top 3 for display
            'next_url': next_url,
            'result_url': _result_url,
            'ml_error': ml_error,
            'workflow_triggered': workflow_assignments_count > 0,
            'officers_assigned': workflow_assignments_count,
            'routed_officer_types': [t.replace('_',' ').title() for t in (_routed_types if '_routed_types' in locals() else [])],
            'message': f'Prediction complete. Churn risk: {int(churn_prob * 100)}%' + 
                       (f' • Routed to {workflow_assignments_count} HR officers' if workflow_assignments_count > 0 else '')
        })
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 400



# ═══════════════════════════════════════════════════════════════════
# 🔍 PHASE 5: HR OFFICER AUDIT
# ═══════════════════════════════════════════════════════════════════

@app.route('/hr-audits')
@login_required
def hr_audits_hub():
    """List pending HR audits."""
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ Permission denied', 'error')
        return redirect(url_for('dashboard'))
    
    audit_action('sensitive_view', target_resource='hr_audits_hub')
    
    # Fetch predicted assessments awaiting validation
    audits = safe_query("""
        SELECT a.id, a.user_id, a.workflow_status, a.risk_level, a.prediction_locked_at,
               a.prediction_inputs_json,
               u.full_name, u.department, u.email,
               m.manager_recommendation AS manager_rec
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        LEFT JOIN manager_360_inputs m ON m.id = a.active_mgr360_id
        WHERE a.institution_id=%s
          AND a.workflow_status = 'predicted'
          AND (a.hr_officer_decision IS NULL OR a.hr_officer_decision = 'send_back')
        ORDER BY a.prediction_locked_at DESC
        LIMIT 100
    """, (iid,), default=[])
    
    # Parse JSON + extract churn_pct
    for a in audits:
        try:
            pred_data = _json_str.loads(a.get('prediction_inputs_json') or '{}')
            a['churn_pct'] = round(float(pred_data.get('churn_probability', 0)) * 100)
            a['has_overrides'] = bool(pred_data.get('overrides'))
        except Exception:
            a['churn_pct'] = 0
            a['has_overrides'] = False
    
    stats = {
        'pending': len(audits),
        'high_risk': sum(1 for a in audits if a.get('risk_level') in ('high', 'critical')),
        'let_go': sum(1 for a in audits if a.get('manager_rec') == 'let_go'),
        'validated_week': safe_query("""
            SELECT COUNT(*) AS c FROM employee_self_assessments
            WHERE institution_id=%s AND hr_officer_decision='validate'
              AND hr_officer_reviewed_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
        """, (iid,), one=True, default={}).get('c', 0)
    }
    
    return render_template('staff/hr_audits_hub.html', audits=audits, stats=stats)


@app.route('/hr-audit/<int:assessment_id>')
@login_required
def hr_officer_audit_page(assessment_id):
    """HR Officer audit detail page."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ Permission denied', 'error')
        return redirect(url_for('dashboard'))
    
    # Fetch full data
    assessment = safe_query("""
        SELECT a.*, u.full_name, u.email, u.department, u.employee_code,
               u.institution_id AS emp_inst_id
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        WHERE a.id = %s
    """, (assessment_id,), one=True, default=None)
    
    if not assessment:
        flash('⛔ Not found', 'error')
        return redirect(url_for('hr_audits_hub'))
    
    if assessment.get('emp_inst_id') != iid and role != 'super_admin':
        flash('⛔ Cross-institution denied', 'error')
        return redirect(url_for('dashboard'))
    
    # Fetch active manager 360
    mgr360 = safe_query("""
        SELECT * FROM manager_360_inputs WHERE id = %s
    """, (assessment.get('active_mgr360_id'),), one=True, default={}) if assessment.get('active_mgr360_id') else {}
    
    # Parse prediction JSON
    pred = {}
    try:
        pred = _json_str.loads(assessment.get('prediction_inputs_json') or '{}')
    except Exception:
        pass
    
    # Build dimensions comparison
    employee = {
        'id': assessment.get('user_id'),
        'full_name': assessment.get('full_name'),
        'department': assessment.get('department'),
    }
    
    dimensions = []
    for d in DIMENSION_MAP:
        staff_s = float(assessment.get(d['staff_col']) or 3)
        mgr_s = mgr360.get(d['mgr_col']) if mgr360 else None
        mgr_s_num = float(mgr_s) if mgr_s is not None else None
        gap = abs(staff_s - mgr_s_num) if mgr_s_num is not None else 0
        
        dimensions.append({
            'key': d['key'], 'label': d['label'], 'icon': d['icon'],
            'staff_score': staff_s, 'mgr_score': mgr_s_num, 'gap': gap
        })
    
    # Build alerts (auto-detect issues)
    alerts = []
    
    # Alert 1: Large dimension gaps
    big_gaps = [d for d in dimensions if d['gap'] > 2]
    if big_gaps:
        alerts.append({
            'title': f'Large self vs manager gaps detected ({len(big_gaps)} dimensions)',
            'detail': ', '.join(f"{d['label']}: gap {d['gap']:.1f}" for d in big_gaps[:3])
        })
    
    # Alert 2: Manager recommends let_go but staff self-rates high
    if mgr360.get('manager_recommendation') == 'let_go' and float(assessment.get('overall_score') or 0) >= 4:
        alerts.append({
            'title': 'Manager recommends LET_GO but staff self-rating is high',
            'detail': f"Staff overall: {assessment.get('overall_score'):.1f}/5, but manager recommends termination"
        })
    
    # Alert 3: Overrides present
    if pred.get('overrides'):
        alerts.append({
            'title': f'Auto fields were overridden ({len(pred["overrides"])} fields)',
            'detail': 'Review override reasons before validating'
        })
    
    # Alert 4: Anomaly score high in mgr360
    if mgr360.get('anomaly_score') and float(mgr360.get('anomaly_score', 0)) >= 0.4:
        alerts.append({
            'title': f"Manager 360 anomaly score: {float(mgr360.get('anomaly_score')) * 100:.0f}%",
            'detail': 'Suspicious patterns detected - review manager ratings'
        })
    
    # Cross-validation
    try:
        cross_val = cross_validate_self_vs_mgr(assessment.get('user_id'))
        if cross_val and cross_val.get('discrepancy_score', 0) >= 0.3:
            alerts.append({
                'title': f"Cross-validation flag: {cross_val['discrepancy_score'] * 100:.0f}% discrepancy",
                'detail': '; '.join(d['detail'] for d in cross_val.get('discrepancies', [])[:2])
            })
    except Exception:
        pass
    
    audit_action('sensitive_view', target_employee_id=assessment.get('user_id'),
                target_resource=f'hr_audit:{assessment_id}')
    
    return render_template('staff/hr_audit_detail.html',
                          assessment=assessment, employee=employee,
                          mgr360=mgr360, pred=pred,
                          dimensions=dimensions, alerts=alerts)


@app.route('/api/hr-audit/submit', methods=['POST'])
@login_required
def api_hr_audit_submit():
    """Submit HR Officer audit decision."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        return jsonify({'success': False, 'message': 'Permission denied'}), 403
    
    try:
        assessment_id = int(request.form.get('assessment_id'))
        decision = request.form.get('decision', '').strip()
        notes = request.form.get('hr_officer_notes', '').strip()
        send_back_reason = request.form.get('send_back_reason', '').strip()
        
        if decision not in ('validate', 'send_back', 'flag_urgent'):
            return jsonify({'success': False, 'message': 'Invalid decision'}), 400
        
        if len(notes) < 20:
            return jsonify({'success': False, 'message': 'Notes must be at least 20 characters'}), 400
        
        if decision == 'send_back' and len(send_back_reason) < 15:
            return jsonify({'success': False, 'message': 'Send-back reason must be at least 15 characters'}), 400
        
        # Verify assessment
        assess = safe_query("""
            SELECT a.*, u.institution_id AS emp_inst_id, u.id AS user_id_check
            FROM employee_self_assessments a
            JOIN users u ON u.id = a.user_id
            WHERE a.id = %s
        """, (assessment_id,), one=True, default=None)
        
        if not assess:
            return jsonify({'success': False, 'message': 'Not found'}), 404
        
        if assess.get('emp_inst_id') != iid and role != 'super_admin':
            return jsonify({'success': False, 'message': 'Cross-institution denied'}), 403
        
        # Determine new workflow_status
        if decision == 'validate':
            new_status = 'hr_officer_validated'
        elif decision == 'send_back':
            new_status = 'hr_officer_sent_back'
        else:  # flag_urgent
            new_status = 'hr_officer_validated'  # forwards to HR Head with flag
        
        # If send_back, also unfreeze assessment so Dept Head can re-edit
        if decision == 'send_back':
            send_back_count = (assess.get('send_back_count') or 0) + 1
            execute("""
                UPDATE employee_self_assessments
                SET hr_officer_id = %s,
                    hr_officer_decision = %s,
                    hr_officer_notes = %s,
                    hr_officer_send_back_reason = %s,
                    hr_officer_reviewed_at = NOW(),
                    workflow_status = %s,
                    send_back_count = %s,
                    is_frozen = 0,
                    frozen_at = NULL,
                    frozen_reason = NULL
                WHERE id = %s
            """, (uid, decision, notes, send_back_reason, new_status, send_back_count, assessment_id))
        else:
            execute("""
                UPDATE employee_self_assessments
                SET hr_officer_id = %s,
                    hr_officer_decision = %s,
                    hr_officer_notes = %s,
                    hr_officer_reviewed_at = NOW(),
                    workflow_status = %s
                WHERE id = %s
            """, (uid, decision, notes, new_status, assessment_id))
        
        # Audit
        try:
            audit_action('hr_decision', target_employee_id=assess.get('user_id'),
                        target_resource=f'hr_audit:{assessment_id}',
                        metadata={'decision': decision, 'new_status': new_status},
                        risk_level='high' if decision == 'flag_urgent' else 'medium')
        except Exception:
            pass
        
        # Build response
        if decision == 'validate':
            msg = '✅ Validated. Forwarded to HR Head.'
            next_url = url_for('hr_audits_hub')
        elif decision == 'send_back':
            msg = '🔄 Sent back to Dept Head for review.'
            next_url = url_for('hr_audits_hub')
        else:
            msg = '⚠ Flagged as urgent for HR Head priority review.'
            next_url = url_for('hr_audits_hub')
        
        return jsonify({'success': True, 'message': msg, 'next_url': next_url})
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 400



# ═══════════════════════════════════════════════════════════════════
# 🎯 PHASE 6: HR HEAD FINAL DECISION
# ═══════════════════════════════════════════════════════════════════

@app.route('/hr-decisions')
@login_required
def hr_decisions_hub():
    """List of assessments awaiting HR Head final decision."""
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ Permission denied — HR Head only', 'error')
        return redirect(url_for('dashboard'))
    
    audit_action('sensitive_view', target_resource='hr_decisions_hub')
    
    decisions = safe_query("""
        SELECT a.id, a.user_id, a.workflow_status, a.risk_level,
               a.prediction_inputs_json,
               a.hr_officer_decision, a.hr_officer_reviewed_at,
               u.full_name, u.department, u.email
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        WHERE a.institution_id=%s
          AND a.workflow_status = 'hr_officer_validated'
          AND a.hr_head_decision IS NULL
        ORDER BY 
            CASE WHEN a.hr_officer_decision = 'flag_urgent' THEN 0 ELSE 1 END,
            a.hr_officer_reviewed_at DESC
        LIMIT 100
    """, (iid,), default=[])
    
    for d in decisions:
        try:
            p = _json_str.loads(d.get('prediction_inputs_json') or '{}')
            d['churn_pct'] = round(float(p.get('churn_probability', 0)) * 100)
        except Exception:
            d['churn_pct'] = 0
    
    stats = {
        'pending': len(decisions),
        'urgent': sum(1 for d in decisions if d.get('hr_officer_decision') == 'flag_urgent'),
        'active_interventions': safe_query("""
            SELECT COUNT(*) AS c FROM intervention_plans
            WHERE institution_id=%s AND follow_up_status IN ('pending', 'in_progress')
        """, (iid,), one=True, default={}).get('c', 0),
        'decided_month': safe_query("""
            SELECT COUNT(*) AS c FROM employee_self_assessments
            WHERE institution_id=%s AND hr_head_decided_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
        """, (iid,), one=True, default={}).get('c', 0),
    }
    
    return render_template('staff/hr_decisions_hub.html', decisions=decisions, stats=stats)


@app.route('/hr-decision/<int:assessment_id>')
@login_required
def hr_head_decision_page(assessment_id):
    """HR Head final decision page."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ Permission denied — HR Head only', 'error')
        return redirect(url_for('dashboard'))
    
    assessment = safe_query("""
        SELECT a.*, u.full_name, u.email, u.department, u.employee_code,
               u.institution_id AS emp_inst_id
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        WHERE a.id = %s
    """, (assessment_id,), one=True, default=None)
    
    if not assessment:
        flash('⛔ Not found', 'error')
        return redirect(url_for('hr_decisions_hub'))
    
    if assessment.get('emp_inst_id') != iid and role != 'super_admin':
        flash('⛔ Cross-institution denied', 'error')
        return redirect(url_for('dashboard'))
    
    mgr360 = safe_query("SELECT * FROM manager_360_inputs WHERE id=%s",
                      (assessment.get('active_mgr360_id'),), one=True, default={}) if assessment.get('active_mgr360_id') else {}
    
    pred = {}
    try:
        pred = _json_str.loads(assessment.get('prediction_inputs_json') or '{}')
    except Exception:
        pass
    
    employee = {
        'id': assessment.get('user_id'),
        'full_name': assessment.get('full_name'),
        'department': assessment.get('department'),
    }
    
    # 90 day follow-up date
    from datetime import date as _date, timedelta as _td
    follow_up_date = (_date.today() + _td(days=90)).strftime('%b %d, %Y')
    
    audit_action('sensitive_view', target_employee_id=assessment.get('user_id'),
                target_resource=f'hr_decision:{assessment_id}', risk_level='medium')
    
    return render_template('staff/hr_head_decision.html',
                          assessment=assessment, employee=employee,
                          mgr360=mgr360, pred=pred, follow_up_date=follow_up_date)


@app.route('/api/hr-decision/submit', methods=['POST'])
@login_required
def api_hr_decision_submit():
    """Submit HR Head's final decision."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    
    if role not in ('hr_head', 'institution_manager', 'super_admin'):
        return jsonify({'success': False, 'message': 'Permission denied'}), 403
    
    try:
        assessment_id = int(request.form.get('assessment_id'))
        decision = request.form.get('decision', '').strip()
        notes = request.form.get('hr_head_notes', '').strip()
        
        if decision not in ('retain', 'intervene', 'escalate'):
            return jsonify({'success': False, 'message': 'Invalid decision'}), 400
        
        if len(notes) < 25:
            return jsonify({'success': False, 'message': 'Notes must be at least 25 characters'}), 400
        
        # Verify
        assess = safe_query("""
            SELECT a.*, u.institution_id AS emp_inst_id
            FROM employee_self_assessments a
            JOIN users u ON u.id = a.user_id
            WHERE a.id = %s
        """, (assessment_id,), one=True, default=None)
        
        if not assess:
            return jsonify({'success': False, 'message': 'Not found'}), 404
        
        if assess.get('emp_inst_id') != iid and role != 'super_admin':
            return jsonify({'success': False, 'message': 'Cross-institution denied'}), 403
        
        # Update assessment
        execute("""
            UPDATE employee_self_assessments
            SET hr_head_id = %s,
                hr_head_decision = %s,
                hr_head_notes = %s,
                hr_head_decided_at = NOW(),
                workflow_status = 'decided',
                is_frozen = 1,
                frozen_at = NOW(),
                frozen_reason = 'Permanently frozen after HR Head final decision'
            WHERE id = %s
        """, (uid, decision, notes, assessment_id))
        
        intervention_id = None
        approval_chain_id = None
        
        # ── Handle decision-specific actions ──
        if decision == 'intervene':
            # Build intervention plan
            from datetime import date as _date, timedelta as _td
            follow_up = _date.today() + _td(days=90)
            
            training_recommended = request.form.get('training_recommended') == '1'
            mentor_assigned = request.form.get('mentor_assigned') == '1'
            salary_review = request.form.get('salary_review') == '1'
            transfer_recommended = request.form.get('transfer_recommended') == '1'
            stretch_project = request.form.get('stretch_project') == '1'
            
            # Build summary
            summary_parts = []
            if training_recommended:
                summary_parts.append(f"Training: {request.form.get('training_hours_target', '?')}h on {request.form.get('training_focus', 'general')}")
            if mentor_assigned:
                summary_parts.append("Mentor assigned")
            if salary_review:
                summary_parts.append(f"Salary: {request.form.get('salary_action', 'review')}")
            if transfer_recommended:
                summary_parts.append(f"Transfer to {request.form.get('transfer_to_department', '?')}")
            if stretch_project:
                summary_parts.append(f"Stretch: {request.form.get('stretch_project_desc', '?')}")
            
            plan_summary = " | ".join(summary_parts) if summary_parts else "Monitoring + check-in"
            
            try:
                _cursorbomb_id = execute("""
                    INSERT INTO intervention_plans (
                        institution_id, employee_id, assessment_id, created_by,
                        training_recommended, training_hours_target, training_focus,
                        mentor_assigned,
                        salary_review, salary_action,
                        transfer_recommended, transfer_to_department,
                        stretch_project, stretch_project_desc,
                        plan_summary, follow_up_date
                    ) VALUES (%s, %s, %s, %s,
                              %s, %s, %s,
                              %s,
                              %s, %s,
                              %s, %s,
                              %s, %s,
                              %s, %s)
                """, (
                    iid, assess.get('user_id'), assessment_id, uid,
                    training_recommended,
                    int(request.form.get('training_hours_target') or 0) or None,
                    request.form.get('training_focus', '').strip() or None,
                    mentor_assigned,
                    salary_review, request.form.get('salary_action', 'none'),
                    transfer_recommended, request.form.get('transfer_to_department', '').strip() or None,
                    stretch_project, request.form.get('stretch_project_desc', '').strip() or None,
                    plan_summary, follow_up,
                ))
                intervention_id = _cursorbomb_id
            except Exception as e:
                print(f"intervention plan insert warning: {e}")
        
        elif decision == 'escalate':
            # Create approval_chain entry (two-eyes principle)
            try:
                from datetime import date as _date, timedelta as _td
                cooling_end = _date.today() + _td(days=30)
                
                _cursorbomb_id = execute("""
                    INSERT INTO approval_chain (
                        institution_id, employee_id, decision_type,
                        initiated_by, manager_360_id, initiator_reason,
                        cooling_period_ends, final_status
                    ) VALUES (
                        %s, %s, 'let_go', %s, %s, %s, %s, 'pending'
                    )
                """, (iid, assess.get('user_id'), uid,
                      assess.get('active_mgr360_id'), notes, cooling_end))
                approval_chain_id = _cursorbomb_id
            except Exception as e:
                print(f"approval_chain insert warning: {e}")
        
        # Audit
        try:
            audit_action('hr_decision', target_employee_id=assess.get('user_id'),
                        target_resource=f'assessment:{assessment_id}',
                        metadata={
                            'decision': decision,
                            'intervention_id': intervention_id,
                            'approval_chain_id': approval_chain_id,
                        },
                        risk_level='critical' if decision == 'escalate' else 'medium')
        except Exception:
            pass
        
        msg = {
            'retain': '✅ Decision recorded: RETAIN. Employee will continue without intervention.',
            'intervene': f'🟡 Intervention plan created. Follow-up scheduled for 90 days.',
            'escalate': '🔴 Escalated for two-eyes approval. Institution Manager must co-approve. 30-day cooling period applies.',
        }.get(decision, 'Decision recorded')
        
        return jsonify({
            'success': True,
            'message': msg,
            'intervention_id': intervention_id,
            'approval_chain_id': approval_chain_id,
            'next_url': url_for('hr_decisions_hub')
        })
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 400



# ═══════════════════════════════════════════════════════════════════
# 🧹 PHASE 7: HUB ROUTES + LEGACY REDIRECTS
# ═══════════════════════════════════════════════════════════════════

@app.route('/dept-reviews')
@app.route('/dept-review')
@login_required
def dept_review_pending_list():
    """Unified: redirect to the canonical HoD review inbox (dh_reviews)."""
    role = session.get('role')
    if role == 'dept_head':
        return redirect(url_for('dh_reviews'))
    # Non-HoD roles fall through to the legacy listing below.
    uid = session.get('user_id')
    iid = session.get('institution_id')
    
    if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        flash('⛔ Permission denied', 'error')
        return redirect(url_for('dashboard'))
    
    # Get dept_head's department
    my_dept = None
    if role == 'dept_head':
        my_dept = safe_query("SELECT department FROM users WHERE id=%s", (uid,),
                            one=True, default={}).get('department')
    
    # Find pending assessments
    if role == 'dept_head' and my_dept:
        pending = safe_query("""
            SELECT a.id, a.user_id, a.workflow_status, a.risk_level, a.overall_score,
                   a.created_at, u.full_name, u.department, u.email,
                   CASE WHEN a.active_mgr360_id IS NULL THEN 'needs_review' ELSE 'needs_prediction' END AS stage
            FROM employee_self_assessments a
            JOIN users u ON u.id = a.user_id
            WHERE a.institution_id=%s
              AND u.department=%s
              AND a.workflow_status IN ('submitted', 'dept_reviewed', 'hr_officer_sent_back')
            ORDER BY a.created_at DESC
            LIMIT 100
        """, (iid, my_dept), default=[])
    else:
        pending = safe_query("""
            SELECT a.id, a.user_id, a.workflow_status, a.risk_level, a.overall_score,
                   a.created_at, u.full_name, u.department, u.email,
                   CASE WHEN a.active_mgr360_id IS NULL THEN 'needs_review' ELSE 'needs_prediction' END AS stage
            FROM employee_self_assessments a
            JOIN users u ON u.id = a.user_id
            WHERE a.institution_id=%s
              AND a.workflow_status IN ('submitted', 'dept_reviewed', 'hr_officer_sent_back')
            ORDER BY a.created_at DESC
            LIMIT 100
        """, (iid,), default=[])
    
    stats = {
        'pending': len(pending),
        'needs_review': sum(1 for p in pending if p.get('stage') == 'needs_review'),
        'needs_prediction': sum(1 for p in pending if p.get('stage') == 'needs_prediction'),
        'sent_back': sum(1 for p in pending if p.get('workflow_status') == 'hr_officer_sent_back'),
    }
    
    audit_action('sensitive_view', target_resource='dept_review_hub')
    
    return render_template('staff/dept_review_hub.html', pending=pending, stats=stats)

# === V40_DISABLED_DUPLICATE START (was /manager-360) ===

# Legacy redirects
# @app.route('/manager-360')
# def legacy_manager_360_redirect():
#     """Redirect old Manager 360 standalone page to new workflow."""
#     flash('💡 Manager 360 has been integrated into the Side-by-Side Review workflow.', 'info')
# === V40_DISABLED_DUPLICATE START (was /quick-approvals) ===
#     return redirect(url_for('dept_review_pending_list'))


# === V40_DISABLED_DUPLICATE END ===
# @app.route('/quick-approvals')
# @app.route('/quick-reviews')
# def legacy_quick_approvals_redirect():
#     """Redirect old Quick Approvals to new dept-review hub."""
#     return redirect(url_for('dept_review_pending_list'))


# ChurnSense Workflow V3.5 — Triangulated Prediction System
# Added: Tue May 19 03:39:26 +04 2026
# ═══════════════════════════════════════════════════════════════════════


# === V35_NOTIFY_HOD_NEW_PERF — Helper for cross-role notifications ===
# === V40_DISABLED_DUPLICATE END ===
def _v35_notify_hod_of_staff_perf(assessment_id, staff_user_id):
    """When staff completes performance, notify their HoD."""
    try:
        staff_info = safe_query(
            "SELECT department, institution_id, full_name FROM users WHERE id = %s",
            (staff_user_id,), one=True, default=None
        )
        if not staff_info:
            return
        
        hods = safe_query(
            """SELECT id FROM users 
               WHERE role = 'dept_head' 
               AND department = %s 
               AND institution_id = %s 
               AND status = 'active'""",
            (staff_info.get('department'), staff_info.get('institution_id')),
            default=[]
        )
        for hod in hods:
            try:
                query(
                    """INSERT INTO notifications 
                       (user_id, title, body, link, created_at)
                       VALUES (%s, %s, %s, %s, NOW())""",
                    (
                        hod['id'],
                        '📊 New performance review needed',
                        f"{staff_info.get('full_name','Staff')} completed their performance form. Review and run ML prediction.",
                        f'/dept-performance/{assessment_id}',
                    )
                )
            except Exception as _e:
                pass
    except Exception as e:
        try:
            log.warning(f'v35 notify HoD failed: {e}')
        except Exception:
            pass


def _v35_notify_staff_of_review(assessment_id, staff_user_id, hod_user_id):
    """When HoD completes review, notify the staff."""
    try:
        hod_info = safe_query(
            "SELECT full_name FROM users WHERE id = %s",
            (hod_user_id,), one=True, default=None
        )
        hod_name = (hod_info or {}).get('full_name', 'Your HoD')
        query(
            """INSERT INTO notifications 
               (user_id, title, body, link, created_at)
               VALUES (%s, %s, %s, %s, NOW())""",
            (
                staff_user_id,
                '✓ Your performance was reviewed',
                f"{hod_name} reviewed your performance assessment.",
                f'/my-performance/{assessment_id}',
            )
        )
    except Exception as e:
        try:
            log.warning(f'v35 notify staff failed: {e}')
        except Exception:
            pass

# ═══════════════════════════════════════════════════════════════════════
# ChurnSense Workflow V3.5 — Backend Routes
# ═══════════════════════════════════════════════════════════════════════
# PURPOSE: Add triangulated workflow (Staff perf + HoD perf + Fusion ML)
# 
# DEPLOYMENT: This file's contents should be APPENDED to existing app.py
#             OR imported as a blueprint (see end of file)
#
# DEPENDENCIES (already in app.py):
#   - Flask app object, db (mysql connection helpers)
#   - session, request, redirect, url_for, render_template, flash
#   - login_required decorator
#   - current_user(), safe_query(), query() helpers
#   - Existing predict() route logic for ML inference
#
# NEW DEPENDENCIES:
#   - discrepancy_engine.py (must be in same directory as app.py)
#   - /uploads/ directory writable
# ═══════════════════════════════════════════════════════════════════════


# ──────────────────────────────────────────────────────────────────────
# IMPORTS (add to top of app.py if not present)
# ──────────────────────────────────────────────────────────────────────
# import os
# from werkzeug.utils import secure_filename
# from discrepancy_engine import compute_discrepancy, apply_fusion_adjustment


# ──────────────────────────────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────────────────────────────
UPLOAD_FOLDER_WORKFLOW = 'static/uploads/assessments'
ALLOWED_DOC_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'doc', 'docx'}
MAX_DOC_SIZE_MB = 10


def _allowed_doc(filename):
    """Validate uploaded file extension."""
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in ALLOWED_DOC_EXTENSIONS


def _ensure_upload_dir(assessment_id):
    """Create per-assessment upload folder."""
    import os
    path = os.path.join(UPLOAD_FOLDER_WORKFLOW, str(assessment_id))
    os.makedirs(path, exist_ok=True)
    return path


# ═══════════════════════════════════════════════════════════════════════
# STAFF SIDE — Performance Self-Form + Documents
# ═══════════════════════════════════════════════════════════════════════

@app.route('/my-performance/<int:assessment_id>', methods=['GET', 'POST'])
@login_required
def my_performance(assessment_id):
    """
    Staff completes performance self-evaluation for their assessment.
    Optional but recommended after submitting self-assessment.
    """
    user = current_user()
    if not user:
        return redirect(url_for('login'))
    
    # Verify ownership
    assessment = safe_query(
        "SELECT * FROM employee_self_assessments WHERE id = %s AND user_id = %s",
        (assessment_id, user['id']), one=True, default=None
    )
    if not assessment:
        flash('Assessment not found or access denied.', 'error')
        return redirect(url_for('dashboard'))
    
    # Get existing performance data
    existing = safe_query(
        "SELECT * FROM employee_performance_self WHERE assessment_id = %s",
        (assessment_id,), one=True, default=None
    )
    
    if request.method == 'POST':
        try:
            # Check if user clicked Save Draft or Submit
            _action = request.form.get('action', 'submit')
            _is_draft = (_action == 'draft')
            
            # No-docs handling
            _no_docs = request.form.get('no_supporting_docs') == '1'
            _no_docs_reason = request.form.get('no_docs_reason', '').strip() if _no_docs else None
            
            data = {
                'tasks_assigned_self':       int(request.form.get('tasks_assigned', 0) or 0),
                'tasks_completed_self':      int(request.form.get('tasks_completed', 0) or 0),
                'certifications_count_self': int(request.form.get('certifications_count', 0) or 0),
                'courses_completed_self':    int(request.form.get('courses_completed', 0) or 0),
                'training_hours_self':       int(request.form.get('training_hours', 0) or 0),
                'skills_score_self':         float(request.form.get('skills_score') or 0) or None,
                'achievements_text':         request.form.get('achievements_text', '').strip(),
                'challenges_text':           request.form.get('challenges_text', '').strip(),
                'growth_goals_text':         request.form.get('growth_goals_text', '').strip(),
                'staff_jobsat_explicit':     int(request.form.get('staff_jobsat_explicit')) if request.form.get('staff_jobsat_explicit') else None,
                'staff_overtime_weekly_hrs': int(request.form.get('staff_overtime_weekly_hrs', 0) or 0),
                'tasks_on_time':             int(request.form.get('tasks_on_time')) if request.form.get('tasks_on_time') else None,
                'work_quality_rating':       int(request.form.get('work_quality_rating')) if request.form.get('work_quality_rating') else None,
                'no_supporting_docs':        1 if _no_docs else 0,
                'no_docs_reason':            _no_docs_reason,
                'is_draft':                  1 if _is_draft else 0,
                'is_complete':               not _is_draft,
            }
            
            # Only set submitted_at if NOT a draft
            if not _is_draft:
                from datetime import datetime as _dt
                data['submitted_at'] = _dt.now()
            
            if existing:
                # Update
                placeholders = ', '.join(f'{k} = %s' for k in data.keys())
                params = list(data.values()) + [assessment_id]
                query(
                    f"UPDATE employee_performance_self SET {placeholders} WHERE assessment_id = %s",
                    tuple(params)
                )
            else:
                # Insert
                data['assessment_id'] = assessment_id
                data['staff_user_id'] = user['id']
                cols = ', '.join(data.keys())
                phs = ', '.join(['%s'] * len(data))
                query(
                    f"INSERT INTO employee_performance_self ({cols}) VALUES ({phs})",
                    tuple(data.values())
                )
            
            # Advance workflow status if currently 'submitted'
            if assessment['workflow_status'] == 'submitted':
                query(
                    "UPDATE employee_self_assessments SET workflow_status = 'staff_perf_done' WHERE id = %s",
                    (assessment_id,)
                )
            # === V35: Notify HoD ===
            try:
                _v35_notify_hod_of_staff_perf(assessment_id, user['id'])
            except Exception:
                pass
            
            if _is_draft:
                flash('💾 Draft saved. You can continue editing anytime.', 'info')
                return redirect(url_for('my_performance', assessment_id=assessment_id))
            else:
                flash('✅ Performance saved. Your submission is complete!', 'success')
                return redirect(url_for('my_submission', assessment_id=assessment_id))
            
        except Exception as e:
            log.error(f'[my_performance] Error: {e}')
            flash(f'Error saving: {e}', 'error')
    
    # Get documents uploaded by this staff member
    docs = safe_query(
        """SELECT * FROM assessment_documents 
           WHERE assessment_id = %s AND uploader_role = 'staff_member' 
           ORDER BY uploaded_at DESC""",
        (assessment_id,), default=[]
    )
    
    return render_template(
        'staff_performance.html',
        assessment=assessment,
        performance=existing or {},
        documents=docs,
    )


# ═══════════════════════════════════════════════════════════════════════
# HoD SIDE — Performance Review + Verification
# ═══════════════════════════════════════════════════════════════════════


@app.route('/my-submission/<int:assessment_id>')
@login_required
def my_submission(assessment_id):
    """Detailed view of a single assessment submission — 5 tabs of data."""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))

    asmt = safe_query("""
        SELECT * FROM employee_self_assessments
        WHERE id = %s AND user_id = %s
    """, (assessment_id, user_id), one=True)

    if not asmt:
        flash("Assessment not found or you don't have access.", "error")
        return redirect(url_for('my_history'))

    # Coerce to dict
    if isinstance(asmt, dict):
        assessment = asmt
    else:
        col_row = safe_query("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = DATABASE() AND table_name = 'employee_self_assessments'
            ORDER BY ordinal_position
        """) or []
        cols = []
        for c in col_row:
            if isinstance(c, dict):
                cols.append(c.get('column_name') or c.get('COLUMN_NAME'))
            else:
                cols.append(c[0])
        assessment = dict(zip(cols, asmt))

    perf_row = safe_query(
        "SELECT * FROM employee_performance_self WHERE assessment_id = %s",
        (assessment_id,), one=True
    )
    performance = None
    if perf_row:
        if isinstance(perf_row, dict):
            performance = perf_row
        else:
            perf_cols_raw = safe_query("""
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = DATABASE() AND table_name = 'employee_performance_self'
                ORDER BY ordinal_position
            """) or []
            perf_cols = []
            for c in perf_cols_raw:
                if isinstance(c, dict):
                    perf_cols.append(c.get('column_name') or c.get('COLUMN_NAME'))
                else:
                    perf_cols.append(c[0])
            performance = dict(zip(perf_cols, perf_row))

    docs_raw = safe_query("""
        SELECT id, doc_type, doc_title, file_name, file_path, file_size_kb,
               mime_type, is_verified, uploaded_at, detected_type,
               ai_confidence, ai_summary, type_matches_claim, ai_matched_keywords
        FROM assessment_documents
        WHERE assessment_id = %s
        ORDER BY uploaded_at DESC
    """, (assessment_id,)) or []
    doc_cols = ['id','doc_type','doc_title','file_name','file_path','file_size_kb',
                'mime_type','is_verified','uploaded_at','detected_type',
                'ai_confidence','ai_summary','type_matches_claim','ai_matched_keywords']
    documents = []
    for d in docs_raw:
        if isinstance(d, dict):
            documents.append(d)
        else:
            documents.append(dict(zip(doc_cols, d)))

    enr_raw = safe_query("""
        SELECT id, activity_name, provider, activity_type, hours, status,
               enrollment_url, expected_completion, verified_by, verified_at
        FROM declared_activities
        WHERE assessment_id = %s
        ORDER BY id DESC
    """, (assessment_id,)) or []
    enr_cols = ['id','activity_name','provider','activity_type','hours','status',
                'enrollment_url','expected_completion','verified_by','verified_at']
    enrollments = []
    for e in enr_raw:
        if isinstance(e, dict):
            enrollments.append(e)
        else:
            enrollments.append(dict(zip(enr_cols, e)))
    for e in enrollments:
        e['is_verified'] = bool(e.get('verified_by') and e.get('verified_at'))

    QUESTIONS_META = [
        ('purpose_q1', 'Purpose', 'My work makes a real difference.'),
        ('purpose_q2', 'Purpose', "I can see how my work supports the organization's goals."),
        ('clarity_q1', 'Clarity', 'I understand what success looks like in my role.'),
        ('clarity_q2', 'Clarity', 'My priorities and goals are clear.'),
        ('growth_q1',  'Growth',  'I can see a clear path to grow my career here.'),
        ('growth_q2',  'Growth',  'I receive opportunities to learn and develop new skills.'),
        ('growth_q3',  'Growth',  'Someone has talked to me about my progress recently.'),
        ('empowerment_q1', 'Empowerment', 'I have the tools and resources to do my work well.'),
        ('empowerment_q2', 'Empowerment', 'I have the authority I need to make decisions in my role.'),
        ('empowerment_q3', 'Empowerment', 'My opinions are valued and considered.'),
        ('connection_q1', 'Connection', 'I feel a sense of belonging at work.'),
        ('connection_q2', 'Connection', 'My teammates support each other.'),
        ('connection_q3', 'Connection', 'My manager cares about me as a person.'),
        ('connection_q4', 'Connection', 'I have a friend or trusted colleague at work.'),
        ('wellbeing_q1', 'Wellbeing', 'I have a healthy work-life balance.'),
        ('wellbeing_q2', 'Wellbeing', 'My workload feels manageable.'),
        ('wellbeing_q3', 'Wellbeing', 'I rarely feel exhausted or burned out from work.'),
        ('wellbeing_q4', 'Wellbeing', 'I have time and energy for personal life outside work.'),
        ('respect_q1',   'Respect',   'I am treated with respect at work.'),
        ('feedback_q1',  'Feedback',  'I receive useful feedback that helps me improve.'),
    ]

    answers = []
    for fname, dim, qtext in QUESTIONS_META:
        v = assessment.get(fname)
        answers.append({
            'field': fname, 'dimension': dim, 'text': qtext,
            'value': int(v) if v is not None else None,
        })

    V1_META = [
        ('js_q1','Job Satisfaction','I enjoy the tasks I perform'),
        ('js_q2','Job Satisfaction','My work has meaning'),
        ('js_q3','Job Satisfaction','I feel valued at work'),
        ('wlb_q1','Work-Life Balance','I have good work-life balance'),
        ('wlb_q2','Work-Life Balance','My workload is manageable'),
        ('mgr_q1','Manager','My manager supports me'),
        ('mgr_q2','Manager','I receive helpful feedback'),
        ('cg_q1','Career Growth','I see opportunities for growth'),
        ('cg_q2','Career Growth','I am developing new skills'),
        ('cf_q1','Compensation','I am fairly compensated'),
        ('em_q1','Engagement','I am motivated to do my best'),
        ('em_q2','Engagement','I feel engaged at work'),
    ]
    v1_answers = []
    for fname, dim, qtext in V1_META:
        v = assessment.get(fname)
        v1_answers.append({
            'field': fname, 'dimension': dim, 'text': qtext,
            'value': int(v) if v is not None else None,
        })

    return render_template('staff/my_submission.html',
                           assessment=assessment,
                           performance=performance,
                           documents=documents,
                           enrollments=enrollments,
                           answers=answers,
                           v1_answers=v1_answers)

@app.route('/delete-assessment-doc/<int:assessment_id>/<int:doc_id>', methods=['POST'])
@login_required
def delete_assessment_doc(assessment_id, doc_id):
    """Delete an uploaded document. Only owner can delete."""
    user = current_user()
    if not user:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    
    # Verify ownership: assessment belongs to this user
    assessment = safe_query(
        "SELECT * FROM employee_self_assessments WHERE id = %s AND user_id = %s",
        (assessment_id, user['id']), one=True, default=None
    )
    if not assessment:
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    # Get the document
    doc = safe_query(
        "SELECT * FROM assessment_documents WHERE id = %s AND assessment_id = %s",
        (doc_id, assessment_id), one=True, default=None
    )
    if not doc:
        return jsonify({'success': False, 'message': 'Document not found'}), 404
    
    # Try to delete the file from disk (if exists)
    try:
        import os as _os
        file_path = doc.get('file_path') or doc.get('stored_path') or doc.get('path')
        if file_path and _os.path.exists(file_path):
            _os.remove(file_path)
    except Exception as _e_del:
        print(f"[delete_doc] file delete error (non-fatal): {_e_del}")
    
    # Delete the DB record
    try:
        query("DELETE FROM assessment_documents WHERE id = %s", (doc_id,))
        log_audit('DELETE_DOC', f"Deleted document #{doc_id} from assessment #{assessment_id}")
        return jsonify({'success': True, 'message': 'Document deleted'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500



@app.route('/download-assessment-pdf/<int:assessment_id>')
@login_required
def download_assessment_pdf(assessment_id):
    """
    Generate and download PDF report for a staff member's assessment.
    Uses the existing prediction PDF if available, otherwise generates
    a basic assessment summary PDF.
    """
    user = current_user()
    if not user:
        return redirect(url_for('login'))
    
    # Verify ownership
    assessment = safe_query(
        """SELECT a.*, u.full_name, u.email, u.employee_code, u.department, u.role,
                  u.institution_id
           FROM employee_self_assessments a
           JOIN users u ON u.id = a.user_id
           WHERE a.id = %s AND a.user_id = %s""",
        (assessment_id, user['id']), one=True, default=None
    )
    
    if not assessment:
        # Debug: check if assessment exists at all
        _dbg = safe_query("SELECT id, user_id FROM employee_self_assessments WHERE id = %s", (assessment_id,), one=True, default=None)
        if _dbg:
            print(f"[my_performance] Assessment {assessment_id} exists with user_id={_dbg.get('user_id')}, current user={user['id']}")
        else:
            print(f"[my_performance] Assessment {assessment_id} does not exist in DB")
        flash(f'Assessment #{assessment_id} not found. It may have been deleted.', 'error')
        return redirect(url_for('my_history'))
    
    # Look for existing prediction
    prediction = safe_query(
        """SELECT * FROM predictions 
           WHERE employee_id = %s 
           ORDER BY ABS(TIMESTAMPDIFF(MINUTE, created_at, %s)) ASC
           LIMIT 1""",
        (user['id'], assessment.get('created_at')), one=True, default=None
    )
    
    # Get institution name
    institution_name = "ChurnSense Institution"
    if assessment.get('institution_id'):
        inst = safe_query(
            "SELECT name FROM institutions WHERE id = %s",
            (assessment.get('institution_id'),), one=True, default=None
        )
        if inst:
            institution_name = inst.get('name', institution_name)
    
    # Try using existing prediction PDF first
    if prediction:
        try:
            from pdf_report import generate_pdf_report
            from io import BytesIO
            
            buf = BytesIO()
            
            pred_data = dict(prediction)
            pred_data['employee_name'] = assessment.get('full_name', 'Staff Member')
            pred_data['employee_email'] = assessment.get('email', '')
            pred_data['employee_code'] = assessment.get('employee_code', '')
            pred_data['department'] = assessment.get('department', '')
            
            generate_pdf_report(
                buf,
                pred_data,
                institution_name=institution_name,
                created_by=user.get('full_name', 'Staff')
            )
            
            buf.seek(0)
            filename = f"assessment_{assessment_id}_{datetime.now().strftime('%Y%m%d')}.pdf"
            
            from flask import send_file
            return send_file(
                buf,
                mimetype='application/pdf',
                as_attachment=True,
                download_name=filename
            )
        except Exception as e:
            print(f"[download_assessment_pdf] generate_pdf_report failed: {e}")
            # Fall through to basic PDF
    
    # Fallback: Generate basic PDF with reportlab directly
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
        from reportlab.lib.units import cm
        from io import BytesIO
        
        buf = BytesIO()
        c = canvas.Canvas(buf, pagesize=A4)
        width, height = A4
        
        # Header
        c.setFillColorRGB(0.2, 0.3, 0.7)
        c.rect(0, height - 3*cm, width, 3*cm, fill=1, stroke=0)
        c.setFillColorRGB(1, 1, 1)
        c.setFont("Helvetica-Bold", 18)
        c.drawString(2*cm, height - 1.5*cm, f"ChurnSense Assessment Report")
        c.setFont("Helvetica", 11)
        c.drawString(2*cm, height - 2.3*cm, f"Assessment #{assessment_id}")
        
        # Reset color for body
        c.setFillColorRGB(0, 0, 0)
        y = height - 4.5*cm
        
        # Employee info
        c.setFont("Helvetica-Bold", 13)
        c.drawString(2*cm, y, "Employee Information")
        y -= 0.7*cm
        c.setFont("Helvetica", 10)
        c.drawString(2*cm, y, f"Name: {assessment.get('full_name', '—')}")
        y -= 0.5*cm
        c.drawString(2*cm, y, f"Email: {assessment.get('email', '—')}")
        y -= 0.5*cm
        c.drawString(2*cm, y, f"Employee Code: {assessment.get('employee_code', '—')}")
        y -= 0.5*cm
        c.drawString(2*cm, y, f"Department: {assessment.get('department', '—')}")
        y -= 0.5*cm
        c.drawString(2*cm, y, f"Role: {assessment.get('role', '—').replace('_', ' ').title()}")
        y -= 1*cm
        
        # Assessment details
        c.setFont("Helvetica-Bold", 13)
        c.drawString(2*cm, y, "Assessment Details")
        y -= 0.7*cm
        c.setFont("Helvetica", 10)
        c.drawString(2*cm, y, f"Date: {assessment.get('created_at').strftime('%B %d, %Y') if assessment.get('created_at') else '—'}")
        y -= 0.5*cm
        c.drawString(2*cm, y, f"Overall Score: {assessment.get('overall_score', 0):.1f} / 5.0")
        y -= 0.5*cm
        c.drawString(2*cm, y, f"Risk Level: {(assessment.get('risk_level') or 'Pending').upper()}")
        y -= 0.5*cm
        c.drawString(2*cm, y, f"Status: {(assessment.get('workflow_status') or 'submitted').replace('_', ' ').title()}")
        y -= 1*cm
        
        # Performance summary
        perf = safe_query(
            "SELECT * FROM employee_performance_self WHERE assessment_id = %s",
            (assessment_id,), one=True, default=None
        )
        
        if perf:
            c.setFont("Helvetica-Bold", 13)
            c.drawString(2*cm, y, "Performance Summary")
            y -= 0.7*cm
            c.setFont("Helvetica", 10)
            c.drawString(2*cm, y, f"Tasks Assigned: {perf.get('tasks_assigned_self', 0)}")
            y -= 0.5*cm
            c.drawString(2*cm, y, f"Tasks Completed: {perf.get('tasks_completed_self', 0)}")
            y -= 0.5*cm
            assigned = perf.get('tasks_assigned_self', 0) or 0
            completed = perf.get('tasks_completed_self', 0) or 0
            rate = (completed / assigned * 100) if assigned > 0 else 0
            c.drawString(2*cm, y, f"Completion Rate: {rate:.0f}%")
            y -= 0.5*cm
            c.drawString(2*cm, y, f"Certifications: {perf.get('certifications_count_self', 0)}")
            y -= 0.5*cm
            c.drawString(2*cm, y, f"Training Hours: {perf.get('training_hours_self', 0)}")
            y -= 0.5*cm
            c.drawString(2*cm, y, f"Skills Score: {perf.get('skills_score_self', 0)} / 5")
            y -= 1*cm
        
        # Footer
        c.setFont("Helvetica-Oblique", 8)
        c.setFillColorRGB(0.5, 0.5, 0.5)
        c.drawString(2*cm, 1.5*cm, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} • ChurnSense")
        c.drawRightString(width - 2*cm, 1.5*cm, institution_name)
        
        c.showPage()
        c.save()
        buf.seek(0)
        
        filename = f"assessment_{assessment_id}_{datetime.now().strftime('%Y%m%d')}.pdf"
        from flask import send_file
        return send_file(
            buf,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        flash(f'PDF generation failed: {str(e)}', 'error')
        return redirect(url_for('my_history'))



# ═══════════════════════════════════════════════════════════════════
# SMART SKILLS API
# ═══════════════════════════════════════════════════════════════════

@app.route('/api/skills/compute/<int:assessment_id>')
@login_required
def api_compute_skills(assessment_id):
    """Compute skills score from documents + declared activities."""
    user = current_user()
    if not user:
        return jsonify({'error': 'Not logged in'}), 401
    
    # Verify ownership
    assess = safe_query(
        "SELECT id FROM employee_self_assessments WHERE id = %s AND user_id = %s",
        (assessment_id, user['id']), one=True, default=None
    )
    if not assess:
        return jsonify({'error': 'Access denied'}), 403
    
    docs = safe_query(
        "SELECT * FROM assessment_documents WHERE assessment_id = %s",
        (assessment_id,), default=[]
    ) or []
    
    declared = safe_query(
        "SELECT * FROM declared_activities WHERE assessment_id = %s",
        (assessment_id,), default=[]
    ) or []
    
    # Get current manual values if any
    perf = safe_query(
        "SELECT skills_score_self, skills_score_source FROM employee_performance_self WHERE assessment_id = %s",
        (assessment_id,), one=True, default=None
    )
    
    manual_override = None
    if perf and perf.get('skills_score_source') == 'manual':
        manual_override = {'skills_score': perf.get('skills_score_self')}
    
    result = compute_skills_from_evidence(docs, declared, manual_override)
    
    return jsonify(result)


@app.route('/api/declared-activities/<int:assessment_id>', methods=['GET', 'POST'])
@login_required
def api_declared_activities(assessment_id):
    """List or create declared activities."""
    user = current_user()
    if not user:
        return jsonify({'error': 'Not logged in'}), 401
    
    assess = safe_query(
        "SELECT id FROM employee_self_assessments WHERE id = %s AND user_id = %s",
        (assessment_id, user['id']), one=True, default=None
    )
    if not assess:
        return jsonify({'error': 'Access denied'}), 403
    
    if request.method == 'GET':
        activities = safe_query(
            "SELECT * FROM declared_activities WHERE assessment_id = %s ORDER BY created_at DESC",
            (assessment_id,), default=[]
        ) or []
        
        # Serialize datetime fields
        for a in activities:
            for k, v in list(a.items()):
                if hasattr(v, 'isoformat'):
                    a[k] = v.isoformat()
        
        return jsonify({'activities': activities})
    
    # POST: create new
    data = request.get_json() or request.form
    
    name = (data.get('activity_name') or '').strip()
    if not name:
        return jsonify({'error': 'Activity name required'}), 400
    
    provider = (data.get('provider') or '').strip() or None
    activity_type = (data.get('activity_type') or 'course').strip()
    hours = data.get('hours')
    try:
        hours = int(hours) if hours else None
    except (ValueError, TypeError):
        hours = None
    
    notes = (data.get('notes') or '').strip() or None
    
    try:
        query(
            """INSERT INTO declared_activities 
               (assessment_id, user_id, activity_name, provider, activity_type, hours, notes)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (assessment_id, user['id'], name, provider, activity_type, hours, notes)
        )
        log_audit('DECLARED_ACTIVITY', f"Added: {name}")
        return jsonify({'success': True, 'message': 'Activity added'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/declared-activities/<int:assessment_id>/<int:activity_id>', methods=['DELETE'])
@login_required
def api_delete_declared(assessment_id, activity_id):
    """Delete a declared activity."""
    user = current_user()
    if not user:
        return jsonify({'error': 'Not logged in'}), 401
    
    assess = safe_query(
        "SELECT id FROM employee_self_assessments WHERE id = %s AND user_id = %s",
        (assessment_id, user['id']), one=True, default=None
    )
    if not assess:
        return jsonify({'error': 'Access denied'}), 403
    
    try:
        query("DELETE FROM declared_activities WHERE id = %s AND assessment_id = %s",
              (activity_id, assessment_id))
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@app.route('/api/doc-analysis-status/<int:assessment_id>')
@login_required
def api_doc_analysis_status(assessment_id):
    """
    Return the latest documents with their AI analysis status.
    Used by frontend polling to update UI when analysis completes.
    """
    user = current_user()
    if not user:
        return jsonify({'error': 'Not logged in'}), 401
    
    assess = safe_query(
        "SELECT id FROM employee_self_assessments WHERE id = %s AND user_id = %s",
        (assessment_id, user['id']), one=True, default=None
    )
    if not assess:
        return jsonify({'error': 'Access denied'}), 403
    
    docs = safe_query(
        """SELECT id, file_name AS original_filename, file_name AS filename, 
                  doc_type, file_size_kb AS file_size,
                  detected_type, ai_confidence, ai_summary, type_matches_claim,
                  ai_analyzed_at,
                  CASE WHEN ai_analyzed_at IS NOT NULL THEN 1 ELSE 0 END AS analyzed
           FROM assessment_documents 
           WHERE assessment_id = %s 
           ORDER BY id DESC""",
        (assessment_id,), default=[]
    ) or []
    
    # Serialize
    result = []
    for d in docs:
        item = dict(d)
        for k, v in list(item.items()):
            if hasattr(v, 'isoformat'):
                item[k] = v.isoformat()
            elif v is None:
                item[k] = None
                # Determine status badge info (priority order matters!)
        analyzed = item.get('analyzed') == 1
        detected = item.get('detected_type')
        
        if not analyzed:
            item['status'] = 'analyzing'
            item['badge'] = 'Analyzing...'
            item['badge_color'] = 'blue'
        elif detected == 'image_unverified':
            item['status'] = 'image'
            item['badge'] = 'Image (HoD reviews)'
            item['badge_color'] = 'orange'
        elif detected in ('identification', 'personal_finance', 'medical', 'personal_other'):
            item['status'] = 'rejected'
            item['badge'] = 'Rejected: ' + detected.replace('_', ' ').title()
            item['badge_color'] = 'red'
        elif item.get('type_matches_claim') == 1 and item.get('ai_confidence') and float(item['ai_confidence']) > 0:
            confidence_pct = int(float(item['ai_confidence']) * 100)
            item['status'] = 'verified'
            item['badge'] = 'Verified (' + str(confidence_pct) + '%)'
            item['badge_color'] = 'green'
        elif detected and detected != 'unknown':
            item['status'] = 'mismatch'
            item['badge'] = 'Detected as: ' + detected.replace('_', ' ').title()
            item['badge_color'] = 'orange'
        else:
            item['status'] = 'inconclusive'
            item['badge'] = 'Inconclusive'
            item['badge_color'] = 'gray'
        
        result.append(item)
    
    return jsonify({'documents': result})


@app.route('/my-history')
@login_required
def my_history():
    """My assessment history — list view with enriched per-row data."""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))

    user = safe_query("SELECT id, full_name, email, role FROM users WHERE id = %s", (user_id,), one=True)

    def _g(row, key, default=None):
        """Safe get that works with both dict and tuple rows."""
        if row is None:
            return default
        if isinstance(row, dict):
            return row.get(key, default)
        try:
            return row[key]
        except (KeyError, IndexError, TypeError):
            return default

    view = request.args.get('view', 'active')  # 'active' | 'archived'
    archived_filter = 1 if view == 'archived' else 0
    rows = safe_query("""
        SELECT id, created_at, overall_score, risk_level, workflow_status,
               js_score, wlb_score, mgr_score, cg_score, cf_score, em_score,
               purpose_score, clarity_score, growth_score, empowerment_score,
               connection_score, wellbeing_score, respect_feedback_score,
               archived_by_staff, archived_at
        FROM employee_self_assessments
        WHERE user_id = %s AND COALESCE(archived_by_staff, 0) = %s
        ORDER BY created_at DESC
    """, (user_id, archived_filter)) or []
    
    # Count archived for badge
    arc_row = safe_query(
        "SELECT COUNT(*) AS c FROM employee_self_assessments WHERE user_id = %s AND archived_by_staff = 1",
        (user_id,), one=True
    )
    archived_count = arc_row.get('c', 0) if isinstance(arc_row, dict) else (arc_row[0] if arc_row else 0)
    active_row = safe_query(
        "SELECT COUNT(*) AS c FROM employee_self_assessments WHERE user_id = %s AND COALESCE(archived_by_staff, 0) = 0",
        (user_id,), one=True
    )
    active_count = active_row.get('c', 0) if isinstance(active_row, dict) else (active_row[0] if active_row else 0)

    history = []
    for r in rows:
        aid = _g(r, 'id') if isinstance(r, dict) else r[0]

        doc_count_row = safe_query(
            "SELECT COUNT(*) AS c FROM assessment_documents WHERE assessment_id = %s",
            (aid,), one=True
        )
        if isinstance(doc_count_row, dict):
            doc_count = doc_count_row.get('c', 0)
        elif doc_count_row:
            try:
                doc_count = doc_count_row[0]
            except (KeyError, IndexError, TypeError):
                doc_count = 0
        else:
            doc_count = 0

        perf = safe_query(
            "SELECT id, is_complete, is_draft, tasks_completed_self, training_hours_self, skills_score_self FROM employee_performance_self WHERE assessment_id = %s",
            (aid,), one=True
        )
        perf_status = 'pending'
        perf_id = None
        if perf:
            if isinstance(perf, dict):
                perf_id = perf.get('id')
                is_complete = perf.get('is_complete')
                is_draft = perf.get('is_draft')
            else:
                perf_id = perf[0]
                is_complete = perf[1] if len(perf) > 1 else 0
                is_draft = perf[2] if len(perf) > 2 else 0
            if is_complete:
                perf_status = 'complete'
            elif is_draft:
                perf_status = 'draft'
            else:
                perf_status = 'in_progress'

        enr_row = safe_query(
            "SELECT COUNT(*) AS c FROM declared_activities WHERE assessment_id = %s",
            (aid,), one=True
        )
        if isinstance(enr_row, dict):
            enr_count = enr_row.get('c', 0)
        elif enr_row:
            try:
                enr_count = enr_row[0]
            except (KeyError, IndexError, TypeError):
                enr_count = 0
        else:
            enr_count = 0

        def _num(v, d=0.0):
            try:
                return float(v) if v is not None else d
            except (TypeError, ValueError):
                return d

        if isinstance(r, dict):
            history.append({
                'id': r.get('id'),
                'created_at': r.get('created_at'),
                'overall_score': _num(r.get('overall_score')),
                'risk_level': r.get('risk_level') or 'low',
                'workflow_status': r.get('workflow_status') or 'submitted',
                'js_score': _num(r.get('js_score')),
                'wlb_score': _num(r.get('wlb_score')),
                'mgr_score': _num(r.get('mgr_score')),
                'cg_score': _num(r.get('cg_score')),
                'cf_score': _num(r.get('cf_score')),
                'em_score': _num(r.get('em_score')),
                'purpose_score': _num(r.get('purpose_score')),
                'clarity_score': _num(r.get('clarity_score')),
                'growth_score': _num(r.get('growth_score')),
                'empowerment_score': _num(r.get('empowerment_score')),
                'connection_score': _num(r.get('connection_score')),
                'wellbeing_score': _num(r.get('wellbeing_score')),
                'respect_feedback_score': _num(r.get('respect_feedback_score')),
                'doc_count': doc_count,
                'enr_count': enr_count,
                'perf_status': perf_status,
                'perf_id': perf_id,
            })
        else:
            history.append({
                'id': r[0],
                'created_at': r[1],
                'overall_score': _num(r[2]),
                'risk_level': r[3] or 'low',
                'workflow_status': r[4] or 'submitted',
                'js_score': _num(r[5]),
                'wlb_score': _num(r[6]),
                'mgr_score': _num(r[7]),
                'cg_score': _num(r[8]),
                'cf_score': _num(r[9]),
                'em_score': _num(r[10]),
                'purpose_score': _num(r[11]),
                'clarity_score': _num(r[12]),
                'growth_score': _num(r[13]),
                'empowerment_score': _num(r[14]),
                'connection_score': _num(r[15]),
                'wellbeing_score': _num(r[16]),
                'respect_feedback_score': _num(r[17]),
                'doc_count': doc_count,
                'enr_count': enr_count,
                'perf_status': perf_status,
                'perf_id': perf_id,
            })

    return render_template('staff/my_history.html', history=history, user=user, view=view, archived_count=archived_count, active_count=active_count)

@app.route('/dept-performance/<int:assessment_id>', methods=['GET', 'POST'])
@login_required
def dept_performance(assessment_id):
    """
    HoD reviews staff performance, verifies claims, uploads docs.
    """
    user = current_user()
    if not user or user.get('role') != 'dept_head':
        flash('Only Department Heads can access this page.', 'error')
        return redirect(url_for('dashboard'))
    
    # Verify HoD scope (same department)
    assessment = safe_query(
        """SELECT a.*, u.full_name AS staff_name, u.department AS staff_dept,
                  u.employee_code, u.email AS staff_email
           FROM employee_self_assessments a
           JOIN users u ON u.id = a.user_id
           WHERE a.id = %s""",
        (assessment_id,), one=True, default=None
    )
    if not assessment:
        flash('Assessment not found.', 'error')
        return redirect(url_for('dashboard'))
    
    # Scope check: HoD's department
    hod_dept = safe_query(
        "SELECT department FROM users WHERE id = %s",
        (user['id'],), one=True, default=None
    )
    if hod_dept and assessment.get('staff_dept') != hod_dept.get('department'):
        flash('You can only review staff in your department.', 'error')
        return redirect(url_for('dashboard'))
    

        # === V40_COMPFIX: Read-only check ===
        if assessment.get('workflow_status') in ('ml_predicted', 'hr_audited', 'hr_officer_validated', 'hr_head_decided', 'decided'):
            if request.method == 'POST':
                flash(f"This assessment is locked (status: {assessment['workflow_status']}). View only.", 'warning')
                return redirect(url_for('dept_performance', assessment_id=assessment_id))
        # === END V40_COMPFIX ===
    # Get staff performance for comparison
    staff_perf = safe_query(
        "SELECT * FROM employee_performance_self WHERE assessment_id = %s",
        (assessment_id,), one=True, default=None
    )
    
    # Get existing HoD review
    existing_review = safe_query(
        "SELECT * FROM manager_performance_review WHERE assessment_id = %s",
        (assessment_id,), one=True, default=None
    )
    
    if request.method == 'POST':
        try:
            data = {
                'tasks_assigned_observed':    int(request.form.get('tasks_assigned', 0) or 0),
                'tasks_completed_observed':   int(request.form.get('tasks_completed', 0) or 0),
                'certifications_verified':    int(request.form.get('certifications_verified', 0) or 0),
                'courses_verified':           int(request.form.get('courses_verified', 0) or 0),
                'training_hours_verified':    int(request.form.get('training_hours_verified', 0) or 0),
                'skills_score_observed':      float(request.form.get('skills_score') or 0) or None,
                'hod_narrative':              request.form.get('hod_narrative', '').strip(),
                'discrepancy_notes':          request.form.get('discrepancy_notes', '').strip(),
                'accuracy_rating':            request.form.get('accuracy_rating', 'accurate'),
                'is_complete':                True,
            }
            
            if existing_review:
                placeholders = ', '.join(f'{k} = %s' for k in data.keys())
                params = list(data.values()) + [assessment_id]
                query(
                    f"UPDATE manager_performance_review SET {placeholders} WHERE assessment_id = %s",
                    tuple(params)
                )
            else:
                data['assessment_id'] = assessment_id
                data['hod_user_id'] = user['id']
                cols = ', '.join(data.keys())
                phs = ', '.join(['%s'] * len(data))
                query(
                    f"INSERT INTO manager_performance_review ({cols}) VALUES ({phs})",
                    tuple(data.values())
                )
            
            # Advance workflow
            new_status = 'hod_perf_done'
            if assessment['workflow_status'] in ('submitted', 'staff_perf_done', 'dept_reviewed'):
                query(
                    "UPDATE employee_self_assessments SET workflow_status = %s WHERE id = %s",
                    (new_status, assessment_id)
                )
            # === V35: Notify staff ===
            try:
                _v35_notify_staff_of_review(assessment_id, assessment['user_id'], user['id'])
            except Exception:
                pass
            
            flash('✅ Performance review saved. You can now run ML prediction.', 'success')
            return redirect(url_for('predict_smart', assessment_id=assessment_id))
            
        except Exception as e:
            log.error(f'[dept_performance] Error: {e}')
            flash(f'Error: {e}', 'error')
    
    # Get all documents for this assessment (staff's + HoD's previous uploads)
    documents = safe_query(
        "SELECT * FROM assessment_documents WHERE assessment_id = %s ORDER BY uploaded_at DESC",
        (assessment_id,), default=[]
    )
    
    # Get staff self-assessment scores
    mgr_360 = safe_query(
        "SELECT * FROM manager_360_inputs WHERE assessment_id = %s",
        (assessment_id,), one=True, default=None
    )
    
    return render_template(
        'hod_performance.html',
        assessment=assessment,
        staff_performance=staff_perf or {},
        hod_review=existing_review or {},
        documents=documents,
        mgr_360=mgr_360 or {},
    )


# ═══════════════════════════════════════════════════════════════════════
# DOCUMENT UPLOAD — Shared by Staff and HoD
# ═══════════════════════════════════════════════════════════════════════

@app.route('/assessment/<int:assessment_id>/upload-doc', methods=['POST'])
@login_required
def upload_assessment_doc(assessment_id):
    """Generic document upload. Role auto-detected. Returns JSON for AJAX, redirect otherwise."""
    import os
    from werkzeug.utils import secure_filename
    from flask import jsonify
    
    user = current_user()
    if not user:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': False, 'error': 'Not logged in'}), 401
        return redirect(url_for('login'))
    
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.form.get('ajax') == '1'
    
    # Validate file
    if 'file' not in request.files:
        if is_ajax:
            return jsonify({'success': False, 'error': 'No file selected'}), 400
        flash('No file selected.', 'error')
        return redirect(request.referrer or url_for('dashboard'))
    
    f = request.files['file']
    if not f or not f.filename:
        if is_ajax:
            return jsonify({'success': False, 'error': 'No file selected'}), 400
        flash('No file selected.', 'error')
        return redirect(request.referrer or url_for('dashboard'))
    
    if not _allowed_doc(f.filename):
        msg = f'File type not allowed. Use: {", ".join(ALLOWED_DOC_EXTENSIONS)}'
        if is_ajax:
            return jsonify({'success': False, 'error': msg}), 400
        flash(msg, 'error')
        return redirect(request.referrer or url_for('dashboard'))
    
    # Save file
    new_doc_id = None
    saved_filename = None
    
    try:
        upload_path = _ensure_upload_dir(assessment_id)
        safe_name = secure_filename(f.filename)
        from datetime import datetime as _dt
        ts = _dt.now().strftime('%Y%m%d_%H%M%S')
        final_name = f"{ts}_{safe_name}"
        full_path = os.path.join(upload_path, final_name)
        f.save(full_path)
        
        size_kb = int(os.path.getsize(full_path) / 1024)
        if size_kb > MAX_DOC_SIZE_MB * 1024:
            os.remove(full_path)
            msg = f'File too large (max {MAX_DOC_SIZE_MB}MB)'
            if is_ajax:
                return jsonify({'success': False, 'error': msg}), 400
            flash(msg, 'error')
            return redirect(request.referrer or url_for('dashboard'))
        
        role_map = {
            'staff_member': 'staff_member',
            'dept_head':    'dept_head',
            'hr_officer':   'hr_officer',
            'hr_head':      'hr_head',
        }
        uploader_role = role_map.get(user.get('role'), 'staff_member')
        
        doc_type_value = request.form.get('doc_type', 'other')
        
        # Save DB record
        query(
            """INSERT INTO assessment_documents 
               (assessment_id, uploaded_by_user_id, uploader_role, doc_type, 
                doc_title, doc_description, file_name, file_path, 
                file_size_kb, mime_type)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (
                assessment_id,
                user['id'],
                uploader_role,
                doc_type_value,
                request.form.get('doc_title', '').strip()[:255],
                request.form.get('doc_description', '').strip(),
                safe_name[:255],
                f"{assessment_id}/{final_name}",
                size_kb,
                f.mimetype or 'application/octet-stream',
            )
        )
        
        saved_filename = safe_name
        print(f"[upload_assessment_doc] Saved {safe_name} for assessment {assessment_id}")
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[upload_assessment_doc] ERROR: {e}")
        if is_ajax:
            return jsonify({'success': False, 'error': str(e)}), 500
        flash(f'Upload error: {e}', 'error')
        return redirect(request.referrer or url_for('dashboard'))
    
    # AI analyze the uploaded doc (runs AFTER successful save)
    try:
        _last_doc = safe_query(
            "SELECT id, file_path FROM assessment_documents WHERE assessment_id = %s ORDER BY id DESC LIMIT 1",
            (assessment_id,), one=True, default=None
        )
        if _last_doc and _last_doc.get('file_path'):
            new_doc_id = _last_doc.get('id')
            # Build absolute path
            from flask import current_app as _ca
            ai_file_path = os.path.join(
                _ensure_upload_dir(assessment_id),
                os.path.basename(_last_doc['file_path'])
            )
            
            print(f"[AI analysis] Starting for doc {new_doc_id} at {ai_file_path}")
            _ai_result = _ai_analyze_doc(ai_file_path, claimed_type=doc_type_value)
            print(f"[AI analysis] Result: detected={_ai_result.get('detected_type')}, conf={_ai_result.get('confidence')}")
            
            # Always update - even if not successful, mark as analyzed
            query(
                """UPDATE assessment_documents 
                   SET detected_type=%s, ai_confidence=%s, ai_summary=%s,
                       ai_matched_keywords=%s, ai_dates_found=%s,
                       type_matches_claim=%s, ai_analyzed_at=NOW()
                   WHERE id=%s""",
                (
                    _ai_result.get('detected_type', 'unknown'),
                    _ai_result.get('confidence', 0),
                    (_ai_result.get('summary', '') or '')[:500],
                    ','.join(_ai_result.get('matched_keywords', []))[:200],
                    str(_ai_result.get('dates', []))[:200],
                    1 if _ai_result.get('type_matches', True) else 0,
                    new_doc_id
                )
            )
            print(f"[AI analysis] Updated doc {new_doc_id} in DB")
    except Exception as _e_ai:
        import traceback
        traceback.print_exc()
        print(f"[AI analysis] FAILED: {_e_ai}")
        # Still mark as analyzed so polling stops
        if new_doc_id:
            try:
                query(
                    "UPDATE assessment_documents SET ai_analyzed_at=NOW(), detected_type='unknown' WHERE id=%s",
                    (new_doc_id,)
                )
            except Exception:
                pass
    
    # Success response
    if is_ajax:
        return jsonify({
            'success': True, 
            'message': f'Uploaded: {saved_filename}',
            'doc_id': new_doc_id,
            'filename': saved_filename
        })
    
    flash(f'Document uploaded: {saved_filename}', 'success')
    return redirect(request.referrer or url_for('my_performance', assessment_id=assessment_id))



@app.route('/assessment/<int:assessment_id>/doc/<int:doc_id>/download')
@login_required
def download_assessment_doc(assessment_id, doc_id):
    """Download a document (with access control)."""
    import os
    from flask import send_from_directory
    
    user = current_user()
    if not user:
        return redirect(url_for('login'))
    
    doc = safe_query(
        "SELECT * FROM assessment_documents WHERE id = %s AND assessment_id = %s",
        (doc_id, assessment_id), one=True, default=None
    )
    if not doc:
        flash('Document not found.', 'error')
        return redirect(request.referrer or url_for('dashboard'))
    
    # Access control: own assessment OR HoD/HR roles
    can_access = False
    role = user.get('role')
    if role in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        can_access = True
    else:
        # Staff: only own assessment
        own = safe_query(
            "SELECT 1 FROM employee_self_assessments WHERE id = %s AND user_id = %s",
            (assessment_id, user['id']), one=True, default=None
        )
        can_access = bool(own)
    
    if not can_access:
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))
    
    # Serve file
    full_path = os.path.join(UPLOAD_FOLDER_WORKFLOW, doc['file_path'])
    directory = os.path.dirname(full_path)
    filename = os.path.basename(full_path)
    return send_from_directory(directory, filename, as_attachment=True, download_name=doc['file_name'])


@app.route('/assessment/<int:assessment_id>/doc/<int:doc_id>/verify', methods=['POST'])
@login_required
def verify_assessment_doc(assessment_id, doc_id):
    """HoD verifies a document uploaded by staff."""
    user = current_user()
    if not user or user.get('role') != 'dept_head':
        return {'error': 'Only HoD can verify'}, 403
    
    from datetime import datetime as _dt
    query(
        """UPDATE assessment_documents 
           SET is_verified = TRUE, verified_by_user_id = %s, 
               verified_at = %s, verification_notes = %s
           WHERE id = %s AND assessment_id = %s""",
        (user['id'], _dt.now(), 
         request.form.get('notes', '').strip(), 
         doc_id, assessment_id)
    )
    flash('Document verified.', 'success')
    return redirect(request.referrer or url_for('dashboard'))


# ═══════════════════════════════════════════════════════════════════════
# SMART FUSION PREDICTION — The Innovation
# ═══════════════════════════════════════════════════════════════════════

@app.route('/predict-smart/<int:assessment_id>', methods=['GET', 'POST'])
@login_required
def predict_smart(assessment_id):
    """
    Smart fusion prediction — auto-fills everything, computes discrepancy,
    applies fusion adjustment to ML output.
    
    This is the page HoD sees after completing dept_performance review.
    """
    user = current_user()
    if not user or user.get('role') not in ('dept_head', 'hr_head', 'institution_manager', 'super_admin'):
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))
    
    # Gather everything
    assessment = safe_query(
        """SELECT a.*, u.full_name AS staff_name, u.department AS staff_dept,
                  u.employee_code, u.email AS staff_email, u.gender,
                  u.marital_status, u.education_level, u.job_level,
                  u.distance_from_home_km, u.hire_date, u.years_since_last_promotion,
                  u.salary AS salary_annual, u.institution_id AS staff_inst
           FROM employee_self_assessments a
           JOIN users u ON u.id = a.user_id
           WHERE a.id = %s""",
        (assessment_id,), one=True, default=None
    )
    if not assessment:
        flash('Assessment not found.', 'error')
        return redirect(url_for('dashboard'))
    
    staff_perf = safe_query(
        "SELECT * FROM employee_performance_self WHERE assessment_id = %s",
        (assessment_id,), one=True, default=None
    ) or {}
    
    hod_review = safe_query(
        "SELECT * FROM manager_performance_review WHERE assessment_id = %s",
        (assessment_id,), one=True, default=None
    ) or {}
    
    # V40 POLISH: HoD's 20-question parallel assessment
    hod_parallel = safe_query(
        "SELECT * FROM hod_parallel_assessment WHERE assessment_id = %s",
        (assessment_id,), one=True, default=None
    ) or {}
    
    # V40_TRIANGULATION: auto-fill + triangulated features
    try:
        # V40 FIX: Fetch full user data for overtime/dob from users table
        _user_full = safe_query(
            "SELECT date_of_birth, salary, hire_date, distance_from_home_km, overtime_hours_monthly, years_since_last_promotion FROM users WHERE id = %s",
            (assessment.get('user_id'),), one=True, default=None
        ) if assessment else None
        
        _user_data = {
            'date_of_birth': (_user_full or {}).get('date_of_birth') or (assessment.get('date_of_birth') if assessment else None),
            'salary': (_user_full or {}).get('salary') or (assessment.get('salary_annual') if assessment else None),
            'hire_date': (_user_full or {}).get('hire_date') or (assessment.get('hire_date') if assessment else None),
            'distance_from_home_km': (_user_full or {}).get('distance_from_home_km') or (assessment.get('distance_from_home_km') if assessment else None),
            'overtime_hours_monthly': (_user_full or {}).get('overtime_hours_monthly'),
            'years_since_last_promotion': (_user_full or {}).get('years_since_last_promotion') or (assessment.get('years_since_last_promotion') if assessment else None),
            'department': assessment.get('staff_dept') if assessment else None,
            'job_level': assessment.get('job_level') if assessment else None,
            'education_level': assessment.get('education_level') if assessment else None,
            'marital_status': assessment.get('marital_status') if assessment else None,
            'gender': assessment.get('gender') if assessment else None,
        }
        autofill = get_db_autofill(_user_data, assessment, staff_perf) if assessment else {}
        triangulation = triangulate_features(
            staff_data=autofill,
            hod_data=hod_parallel,
            hr_data=_user_data,
            hod_review=hod_review
        )
    except Exception as _e_tri:
        autofill = {}
        triangulation = {'final_features': {}, 'gap_metrics': {}, 'discrepancy_boost': 1.0, 'sources_used': {}}
    # END V40_TRIANGULATION
    
    mgr_360 = safe_query(
        "SELECT * FROM manager_360_inputs WHERE assessment_id = %s",
        (assessment_id,), one=True, default=None
    ) or {}
    
    documents = safe_query(
        "SELECT * FROM assessment_documents WHERE assessment_id = %s ORDER BY uploaded_at DESC",
        (assessment_id,), default=[]
    )
    
    # Compute discrepancy
    try:
        from discrepancy_engine import compute_discrepancy, apply_fusion_adjustment
        discrepancy = compute_discrepancy(
            staff_perf=staff_perf,
            hod_review=hod_review,
            self_assessment=assessment,
            mgr_360=mgr_360,
            documents=documents,
        )
    except Exception as e:
        log.error(f'[predict_smart] Discrepancy error: {e}')
        discrepancy = {
            'discrepancy_score': 0.0,
            'alignment_level': 'aligned',
            'prediction_adjustment_factor': 1.0,
            'trust_factor': 1.0,
            'ml_interpretation_note': 'Discrepancy engine unavailable; using raw ML output.',
        }
    
    # Save discrepancy metrics
    try:
        # Upsert
        existing_disc = safe_query(
            "SELECT id FROM prediction_discrepancy_metrics WHERE assessment_id = %s",
            (assessment_id,), one=True, default=None
        )
        
        disc_data = {
            'tasks_completion_diff_pct':    discrepancy.get('tasks_completion_diff_pct', 0),
            'skills_score_diff':            discrepancy.get('skills_score_diff', 0),
            'certifications_diff':          discrepancy.get('certifications_diff', 0),
            'training_hours_diff':          discrepancy.get('training_hours_diff', 0),
            'self_satisfaction_score':      discrepancy.get('self_satisfaction_score'),
            'hod_quality_score':            discrepancy.get('hod_quality_score'),
            'satisfaction_vs_quality_diff': discrepancy.get('satisfaction_vs_quality_diff'),
            'alignment_level':              discrepancy.get('alignment_level', 'aligned'),
            'discrepancy_score':            discrepancy.get('discrepancy_score', 0),
            'trust_factor':                 discrepancy.get('trust_factor', 1.0),
            'staff_docs_count':             discrepancy.get('staff_docs_count', 0),
            'hod_docs_count':               discrepancy.get('hod_docs_count', 0),
            'verified_docs_count':          discrepancy.get('verified_docs_count', 0),
            'evidence_strength':            discrepancy.get('evidence_strength', 'weak'),
            'prediction_adjustment_factor': discrepancy.get('prediction_adjustment_factor', 1.0),
            'ml_interpretation_note':       discrepancy.get('ml_interpretation_note', ''),
        }
        
        if existing_disc:
            placeholders = ', '.join(f'{k} = %s' for k in disc_data.keys())
            params = list(disc_data.values()) + [assessment_id]
            query(
                f"UPDATE prediction_discrepancy_metrics SET {placeholders} WHERE assessment_id = %s",
                tuple(params)
            )
        else:
            disc_data['assessment_id'] = assessment_id
            cols = ', '.join(disc_data.keys())
            phs = ', '.join(['%s'] * len(disc_data))
            query(
                f"INSERT INTO prediction_discrepancy_metrics ({cols}) VALUES ({phs})",
                tuple(disc_data.values())
            )
    except Exception as e:
        log.error(f'[predict_smart] Save discrepancy error: {e}')
    
    # POST = run ML prediction (V40 robust version)
    if request.method == 'POST':
        try:
            import numpy as np
            import pandas as pd
            
            # Build features dict from available data (inline, no external helper)
            features_dict = {
                'job_satisfaction':       float(assessment.get('js_score') or 3.0),
                'work_life_balance':      float(assessment.get('wlb_score') or 3.0),
                'relationship_with_mgr':  float(assessment.get('mgr_score') or 3.0),
                'career_growth':          float(assessment.get('cg_score') or 3.0),
                'compensation':           float(assessment.get('cf_score') or 3.0),
                'engagement_score':       float(assessment.get('em_score') or 3.0),
                'years_at_company':       float(assessment.get('years_at_company') or 1),
                'job_level':              int(assessment.get('job_level') or 1),
                'monthly_salary':         float(assessment.get('salary_annual') or 0) / 12.0,
                'distance_from_home':     float(assessment.get('distance_from_home_km') or 5.0),
                'years_since_last_promotion': float(assessment.get('years_since_last_promotion') or 0),
                'gender':                 str(assessment.get('gender') or 'male'),
                'marital_status':         str(assessment.get('marital_status') or 'single'),
                'education_level':        str(assessment.get('education_level') or 'bachelor'),
                'department':             str(assessment.get('staff_dept') or 'Computer Science'),
                'overtime':               'no',
            }
            
            # Try to call ML models directly
            try:
                # Build a single-row DataFrame for the model
                X = pd.DataFrame([features_dict])
                
                # Encode categorical columns using existing encoders
                for col, encoder in (encoders or {}).items():
                    if col in X.columns:
                        try:
                            X[col] = encoder.transform(X[col].astype(str))
                        except Exception:
                            X[col] = 0  # unknown category fallback
                
                # Ensure all feature columns exist in correct order
                if feature_columns:
                    for col in feature_columns:
                        if col not in X.columns:
                            X[col] = 0
                    X = X[feature_columns]
                
                # Scale
                if scaler is not None:
                    X_scaled = scaler.transform(X)
                else:
                    X_scaled = X.values
                
                # Ensemble prediction (RF 60% + NN 40%)
                rf_prob = float(model_rf.predict_proba(X_scaled)[0][1]) if model_rf else 0.5
                nn_prob = float(model_nn.predict_proba(X_scaled)[0][1]) if model_nn else 0.5
                raw_prob = (0.6 * rf_prob) + (0.4 * nn_prob)
                
            except Exception as ml_err:
                log.warning(f'[predict_smart] ML inference fallback: {ml_err}')
                # Fallback: use discrepancy-based estimation
                avg_score = float(assessment.get('overall_score') or 3.0)
                raw_prob = max(0.0, min(1.0, (5.0 - avg_score) / 5.0))
            
            # Apply V40 discrepancy adjustment
            adjustment_factor = 1.0
            alignment_level = 'aligned'
            try:
                # Use discrepancy from page context (already computed above)
                if discrepancy:
                    adjustment_factor = float(discrepancy.get('prediction_adjustment_factor', 1.0))
                    alignment_level = str(discrepancy.get('alignment_level', 'aligned'))
            except Exception:
                pass
            
            adjusted_prob = max(0.0, min(1.0, raw_prob * adjustment_factor))
            
            # Determine risk band
            if adjusted_prob >= 0.75:
                risk_band = 'critical'
            elif adjusted_prob >= 0.50:
                risk_band = 'high'
            elif adjusted_prob >= 0.25:
                risk_band = 'medium'
            else:
                risk_band = 'low'
            
            fused = {
                'raw_probability': round(raw_prob, 4),
                'adjusted_probability': round(adjusted_prob, 4),
                'adjustment_factor': round(adjustment_factor, 3),
                'alignment_level': alignment_level,
                'risk_band': risk_band,
                'risk_percent': round(adjusted_prob * 100, 1),
            }
            
            # === V40_COMPFIX: Save FULL prediction data ===
            try:
                from datetime import datetime as _dt
                
                # Get columns that exist in predictions table
                pred_cols_result = safe_query(
                    """SELECT COLUMN_NAME FROM information_schema.COLUMNS
                       WHERE TABLE_SCHEMA = DATABASE()
                       AND TABLE_NAME = 'predictions'""",
                    default=[]
                )
                pred_cols = {r['COLUMN_NAME'] for r in pred_cols_result} if pred_cols_result else set()
                
                pred_data = {}
                
                # IDs
                if 'user_id' in pred_cols:
                    pred_data['user_id'] = assessment['user_id']
                if 'employee_id' in pred_cols:
                    pred_data['employee_id'] = assessment['user_id']
                if 'employee_profile_id' in pred_cols:
                    pred_data['employee_profile_id'] = assessment['user_id']
                if 'assessment_id' in pred_cols:
                    pred_data['assessment_id'] = assessment_id
                if 'institution_id' in pred_cols:
                    pred_data['institution_id'] = assessment.get('staff_inst') or assessment.get('institution_id')
                
                # Employee identity (so History shows the name!)
                if 'employee_name' in pred_cols:
                    pred_data['employee_name'] = assessment.get('staff_name', '')
                if 'department' in pred_cols:
                    pred_data['department'] = assessment.get('staff_dept', '')
                
                # Demographics
                if 'age' in pred_cols:
                    pred_data['age'] = None  # column doesn't exist in users
                if 'salary' in pred_cols:
                    pred_data['salary'] = float(assessment.get('salary_annual') or 0)
                if 'years' in pred_cols:
                    pred_data['years'] = int(assessment.get('years_at_company') or 1)
                if 'distance_from_home' in pred_cols:
                    pred_data['distance_from_home'] = int(float(assessment.get('distance_from_home_km') or 5))
                if 'last_promotion_years' in pred_cols:
                    pred_data['last_promotion_years'] = int(float(assessment.get('years_since_last_promotion') or 0))
                
                # Scores (from staff assessment)
                if 'work_life_balance' in pred_cols:
                    pred_data['work_life_balance'] = int(float(assessment.get('wlb_score') or 3))
                if 'job_satisfaction' in pred_cols:
                    pred_data['job_satisfaction'] = int(float(assessment.get('js_score') or 3))
                if 'performance_rating' in pred_cols:
                    pred_data['performance_rating'] = int(float(hod_review.get('skills_score_observed') or 3)) if hod_review else 3
                
                # Prediction results
                if 'probability' in pred_cols:
                    pred_data['probability'] = float(fused['adjusted_probability'])
                if 'adjusted_probability' in pred_cols:
                    pred_data['adjusted_probability'] = float(fused['adjusted_probability'])
                if 'churn_result' in pred_cols:
                    pred_data['churn_result'] = 'Yes' if fused['adjusted_probability'] >= 0.5 else 'No'
                if 'risk_level' in pred_cols:
                    pred_data['risk_level'] = risk_band
                if 'composite_score' in pred_cols:
                    pred_data['composite_score'] = round(float(assessment.get('overall_score') or 3) * 20, 2)
                
                # Workflow
                if 'created_by' in pred_cols:
                    pred_data['created_by'] = user['id']
                if 'predicted_by' in pred_cols:
                    pred_data['predicted_by'] = user['id']
                if 'predicted_by_user_id' in pred_cols:
                    pred_data['predicted_by_user_id'] = user['id']
                if 'created_at' in pred_cols:
                    pred_data['created_at'] = _dt.now()
                if 'predicted_at' in pred_cols:
                    pred_data['predicted_at'] = _dt.now()
                if 'status' in pred_cols:
                    pred_data['status'] = 'open'
                if 'job_category' in pred_cols:
                    pred_data['job_category'] = 'academic'

                if 'prediction_method' in pred_cols:
                    pred_data['prediction_method'] = 'smart_fusion'
                
                # Other
                if 'overtime' in pred_cols:
                    pred_data['overtime'] = 'no'
                if 'certifications_count' in pred_cols:
                    pred_data['certifications_count'] = int(hod_review.get('certifications_verified') or 0) if hod_review else 0
                if 'training_hours' in pred_cols:
                    pred_data['training_hours'] = int(hod_review.get('training_hours_verified') or 0) if hod_review else 0
                
                # Advice based on risk
                if 'advice' in pred_cols:
                    advice_map = {
                        'low': 'Continue current engagement strategies. Monitor periodically.',
                        'medium': 'Schedule 1-on-1 to understand concerns. Consider growth opportunities.',
                        'high': 'Immediate intervention recommended. Discuss with HR for retention plan.',
                        'critical': 'URGENT: High risk of departure. Escalate to HR Head immediately.'
                    }
                    pred_data['advice'] = advice_map.get(risk_band, '')
                
                if pred_data:
                    cols_str = ', '.join(pred_data.keys())
                    phs = ', '.join(['%s'] * len(pred_data))
                    query(
                        f"INSERT INTO predictions ({cols_str}) VALUES ({phs})",
                        tuple(pred_data.values())
                    )
                    log.info(f'[predict_smart] Saved full prediction for {assessment.get("staff_name")}')
            except Exception as save_err:
                log.warning(f'[predict_smart] Save prediction warning: {save_err}')
                import traceback
                traceback.print_exc()
            # === END V40_COMPFIX ===
            
            # Advance workflow
            try:
                query(
                    "UPDATE employee_self_assessments SET workflow_status = 'ml_predicted' WHERE id = %s",
                    (assessment_id,)
                )
            except Exception as wf_err:
                log.warning(f'[predict_smart] Workflow update warning: {wf_err}')
            
            flash(f'Smart Fusion Prediction: {risk_band.upper()} risk ({fused["risk_percent"]}%)', 'success')
            
            return render_template(
                'predict_smart_fusion.html',
                assessment=assessment,
                staff_performance=staff_perf,
                hod_review=hod_review,
                mgr_360=mgr_360,
                documents=documents,
                discrepancy=discrepancy,
                prediction=fused,
                prediction_done=True,
                hod_parallel=hod_parallel,
        autofill=autofill,
        triangulation=triangulation,
            )
            
        except Exception as e:
            log.error(f'[predict_smart POST] {e}')
            import traceback
            traceback.print_exc()
            flash(f'Prediction error: {e}', 'error')
    
    # GET: render the fusion preview page
    return render_template(
        'predict_smart_fusion.html',
        assessment=assessment,
        staff_performance=staff_perf,
        hod_review=hod_review,
        mgr_360=mgr_360,
        documents=documents,
        discrepancy=discrepancy,
        prediction=None,
        prediction_done=False,
        hod_parallel=hod_parallel,
        autofill=autofill,
        triangulation=triangulation,
    )

def _build_ml_features_from_fusion(assessment, staff_perf, hod_review, mgr_360):
    """
    Build the 16-feature dict the existing ML model expects.
    Priority: HoD's observed > Staff's self-reported > defaults.
    """
    # NOTE: Adapt these keys to match your existing feature list in app.py
    return {
        'age':                  assessment.get('age') or 30,
        'salary':               assessment.get('salary_annual') or 0,
        'years_at_company':     _calc_years(assessment.get('hire_date')),
        'distance':             assessment.get('distance_from_home_km') or 0,
        'last_promo':           assessment.get('years_since_last_promotion') or 0,
        'tasks_assigned':       hod_review.get('tasks_assigned_observed') or 
                                staff_perf.get('tasks_assigned_self') or 0,
        'tasks_completed':      hod_review.get('tasks_completed_observed') or 
                                staff_perf.get('tasks_completed_self') or 0,
        'certifications':       hod_review.get('certifications_verified') or 
                                staff_perf.get('certifications_count_self') or 0,
        'courses_completed':    hod_review.get('courses_verified') or 
                                staff_perf.get('courses_completed_self') or 0,
        'training_hours':       hod_review.get('training_hours_verified') or 
                                staff_perf.get('training_hours_self') or 0,
        'skills_score':         hod_review.get('skills_score_observed') or 
                                staff_perf.get('skills_score_self') or 3.0,
        'department':           assessment.get('staff_dept', 'Unknown'),
        'gender':               assessment.get('gender', 'Unknown'),
        'marital_status':       assessment.get('marital_status', 'Unknown'),
        'education_level':      assessment.get('education_level', 'Bachelor'),
        'job_level':            assessment.get('job_level', 'Junior'),
    }


def _calc_years(hire_date):
    if not hire_date:
        return 0
    try:
        from datetime import datetime as _dt
        if isinstance(hire_date, str):
            hire_date = _dt.strptime(hire_date, '%Y-%m-%d').date()
        today = _dt.now().date()
        return max(0, (today - hire_date).days // 365)
    except Exception:
        return 0


def _run_ml_inference(features):
    """
    Stub: call your existing ML pipeline.
    Adapt this to call your loaded models (rf_v2, mlp_v2) and ensemble.
    """
    # PLACEHOLDER — replace with actual model call from your app.py
    # Example structure:
    #   import numpy as np
    #   X = encode_features(features, encoders_v2, scaler_v2, feature_columns_v2)
    #   p_rf = rf_v2.predict_proba(X)[0][1]
    #   p_nn = mlp_v2.predict_proba(X)[0][1]
    #   ensemble = 0.6 * p_rf + 0.4 * p_nn
    #   return {'probability': ensemble}
    
    # SAFE FALLBACK for first deployment (returns medium-ish risk):
    # Replace this with your actual ML logic during integration.
    base = 0.40
    # Simple heuristic for testing:
    if features.get('skills_score', 3) < 2.5:
        base += 0.20
    if features.get('tasks_assigned', 0) and features.get('tasks_completed', 0):
        completion = features['tasks_completed'] / max(features['tasks_assigned'], 1)
        if completion < 0.6:
            base += 0.15
    
    return {'probability': min(max(base, 0.05), 0.95)}


def _notify_hr_officer_of_prediction(assessment_id, institution_id):
    """Send notification to HR Officer(s) when prediction is done."""
    try:
        # Find HR Officers in this institution
        hr_officers = safe_query(
            """SELECT id FROM users 
               WHERE role = 'hr_officer' AND institution_id = %s 
               AND status = 'active'""",
            (institution_id,), default=[]
        )
        for officer in hr_officers:
            query(
                """INSERT INTO notifications 
                   (user_id, title, body, link, created_at)
                   VALUES (%s, %s, %s, %s, NOW())""",
                (
                    officer['id'],
                    'New prediction ready for audit',
                    f'Assessment #{assessment_id} ML prediction is ready for your audit.',
                    f'/audit/prediction/{assessment_id}',
                )
            )
    except Exception as e:
        log.warning(f'[_notify_hr_officer] {e}')


# ═══════════════════════════════════════════════════════════════════════
# WORKFLOW DASHBOARD PARTIALS (used by sidebar/dashboard)
# ═══════════════════════════════════════════════════════════════════════

@app.route('/api/workflow/staff-pending-perf-count')
@login_required
def api_staff_pending_perf_count():
    """For staff: how many submitted assessments lack performance form."""
    user = current_user()
    if not user:
        return {'count': 0}
    
    res = safe_query(
        """SELECT COUNT(*) AS cnt FROM employee_self_assessments a
           LEFT JOIN employee_performance_self p ON p.assessment_id = a.id
           WHERE a.user_id = %s AND a.workflow_status = 'submitted'
           AND (p.id IS NULL OR p.is_complete = FALSE)""",
        (user['id'],), one=True, default={'cnt': 0}
    )
    return {'count': res.get('cnt', 0)}


# ═══════════════════════════════════════════════════════════════════════
# END OF WORKFLOW ROUTES
# ═══════════════════════════════════════════════════════════════════════



# ═══════════════════════════════════════════════════════════════════════
# V35_CONTEXT_PROCESSOR — Inject sidebar variables for V3.5 nav
# ═══════════════════════════════════════════════════════════════════════
@app.context_processor
def _v35_sidebar_context():
    """Provide V3.5 sidebar context: latest assessment, perf-needed flag."""
    try:
        uid = session.get('user_id')
        role = session.get('role')
        if not uid:
            return {}
        
        ctx = {}
        
        # For staff: their latest assessment id and whether perf form is missing
        if role == 'staff_member':
            latest = safe_query(
                """SELECT a.id, eps.is_complete AS perf_done
                   FROM employee_self_assessments a
                   LEFT JOIN employee_performance_self eps ON eps.assessment_id = a.id
                   WHERE a.user_id = %s 
                   ORDER BY a.created_at DESC LIMIT 1""",
                (uid,), one=True, default=None
            )
            if latest:
                ctx['v35_staff_assess_id'] = latest.get('id')
                ctx['v35_staff_perf_needed'] = not bool(latest.get('perf_done'))
            else:
                ctx['v35_staff_assess_id'] = 0
                ctx['v35_staff_perf_needed'] = False
        
        # For HoD: count of pending reviews
        if role == 'dept_head':
            user_row = safe_query(
                "SELECT department FROM users WHERE id = %s",
                (uid,), one=True, default=None
            )
            dept = (user_row or {}).get('department', '')
            count_row = safe_query(
                """SELECT COUNT(*) AS cnt
                   FROM employee_self_assessments a
                   JOIN users u ON u.id = a.user_id
                   LEFT JOIN manager_performance_review mpr ON mpr.assessment_id = a.id
                   WHERE u.department = %s
                   AND u.role = 'staff_member'
                   AND a.workflow_status IN ('submitted','staff_perf_done','dept_reviewed')
                   AND (mpr.is_complete IS NULL OR mpr.is_complete = 0)""",
                (dept,), one=True, default={'cnt': 0}
            )
            ctx['v35_hod_pending_count'] = count_row.get('cnt', 0)
        
        return ctx
    except Exception as e:
        try:
            log.warning(f'v35 context processor failed: {e}')
        except Exception:
            pass
        return {}


# === V40_CONTEXT_PROCESSOR START ===
@app.context_processor
def _v40_sidebar_context():
    """V4.0: Provides variables for staff sidebar and banner."""
    defaults = {
        'v40_show_perf_link': False,
        'v40_latest_assessment_id': 0,
        'v40_perf_pending': False,
    }
    try:
        uid = session.get('user_id')
        role = session.get('role')
        
        if not uid:
            return defaults

        # V40_HUB_HOD_PENDING: list of staff assessments needing review
        if role == 'dept_head':
            try:
                hod_dept = safe_query(
                    "SELECT department FROM users WHERE id = %s",
                    (uid,), one=True, default={}
                ).get('department', '')
                pending = safe_query(
                    """SELECT 
                         a.id AS assessment_id,
                         u.full_name AS staff_name,
                         u.employee_code,
                         a.created_at
                       FROM employee_self_assessments a
                       JOIN users u ON u.id = a.user_id
                       LEFT JOIN manager_performance_review mpr 
                         ON mpr.assessment_id = a.id
                       WHERE u.department = %s
                         AND u.role = 'staff_member'
                         AND (mpr.is_complete IS NULL OR mpr.is_complete = 0)
                       ORDER BY a.created_at DESC
                       LIMIT 10""",
                    (hod_dept,), default=[]
                )
                return {
                    'v40_show_perf_link': False,
                    'v40_latest_assessment_id': 0,
                    'v40_perf_pending': False,
                    'v40_hod_pending_list': pending,
                    'v40_hod_pending_count': len(pending),
                }
            except Exception:
                pass

        
        # Get latest assessment + check if perf form is filled
        latest = safe_query(
            """SELECT 
                a.id, 
                eps.is_complete AS perf_done
               FROM employee_self_assessments a
               LEFT JOIN employee_performance_self eps 
                 ON eps.assessment_id = a.id
               WHERE a.user_id = %s 
               ORDER BY a.created_at DESC 
               LIMIT 1""",
            (uid,), one=True, default=None
        )
        
        if not latest:
            return defaults
        
        return {
            'v40_show_perf_link': True,
            'v40_latest_assessment_id': latest.get('id', 0),
            'v40_perf_pending': not bool(latest.get('perf_done')),
        }
    except Exception as e:
        try:
            log.warning(f'v40 context processor: {e}')
        except Exception:
            pass
        return defaults
# === V40_CONTEXT_PROCESSOR END ===


# === V40_PHASE_B_HOD_20Q START ===
@app.route('/hod-parallel-assessment/<int:assessment_id>', methods=['GET', 'POST'])
@login_required
def hod_parallel_assessment(assessment_id):
    """V4.0 Phase B: HoD answers same 20Q from their perspective."""
    user = current_user()
    if not user or user.get('role') != 'dept_head':
        flash('Only Department Heads can access this page.', 'error')
        return redirect(url_for('dashboard'))
    
    # Load staff assessment
    assessment = safe_query(
        """SELECT a.*, u.full_name AS staff_name, u.employee_code,
                  u.department AS staff_dept, u.email AS staff_email
           FROM employee_self_assessments a
           JOIN users u ON u.id = a.user_id
           WHERE a.id = %s""",
        (assessment_id,), one=True, default=None
    )
    
    if not assessment:
        flash('Assessment not found.', 'error')
        return redirect(url_for('dashboard'))
    
    # Department scope check
    hod_dept = (user or {}).get('department', '')
    if hod_dept and assessment.get('staff_dept') != hod_dept:
        flash('You can only review staff in your department.', 'error')
        return redirect(url_for('dashboard'))
    
    # Existing HoD parallel data
    existing = safe_query(
        "SELECT * FROM hod_parallel_assessment WHERE assessment_id = %s",
        (assessment_id,), one=True, default=None
    )
    
    if request.method == 'POST':
        try:
            # Map form qXX to actual column names
            column_map = {
                'q01': 'q01_meaningful_impact_hod',
                'q02': 'q02_org_mission_hod',
                'q03': 'q03_role_success_hod',
                'q04': 'q04_priorities_clear_hod',
                'q05': 'q05_workload_manageable_hod',
                'q06': 'q06_work_life_balance_hod',
                'q07': 'q07_stress_managed_hod',
                'q08': 'q08_team_collaboration_hod',
                'q09': 'q09_belonging_hod',
                'q10': 'q10_communication_hod',
                'q11': 'q11_autonomy_hod',
                'q12': 'q12_decisions_input_hod',
                'q13': 'q13_resources_adequate_hod',
                'q14': 'q14_learning_opportunities_hod',
                'q15': 'q15_career_development_hod',
                'q16': 'q16_skills_growth_hod',
                'q17': 'q17_respected_at_work_hod',
                'q18': 'q18_meaningful_feedback_hod',
                'q19': 'q19_recognition_hod',
                'q20': 'q20_opinions_valued_hod',
            }
            
            data = {}
            scores = []
            for q_key, col_name in column_map.items():
                val = request.form.get(q_key)
                if val and val.isdigit() and int(val) in (1, 2, 3, 4, 5):
                    data[col_name] = int(val)
                    scores.append(int(val))
                else:
                    data[col_name] = None
            
            data['hod_narrative'] = request.form.get('hod_narrative', '').strip()
            data['alignment_notes'] = request.form.get('alignment_notes', '').strip()
            
            # V40 NEW: Quantitative HoD ratings for ML triangulation
            _perf = request.form.get('hod_perf_rating_observed', '').strip()
            _wlb = request.form.get('hod_wlb_observed', '').strip()
            _ot = request.form.get('hod_overtime_observed_hrs', '').strip()
            data['hod_perf_rating_observed'] = int(_perf) if _perf else None
            data['hod_wlb_observed'] = int(_wlb) if _wlb else None
            data['hod_overtime_observed_hrs'] = int(_ot) if _ot else 0
            data['hod_perception_score'] = round(sum(scores) / len(scores), 2) if scores else None
            data['is_complete'] = True
            
            if existing:
                set_clause = ', '.join(f'{k} = %s' for k in data.keys())
                params = list(data.values()) + [assessment_id]
                query(
                    f"UPDATE hod_parallel_assessment SET {set_clause} WHERE assessment_id = %s",
                    tuple(params)
                )
            else:
                data['assessment_id'] = assessment_id
                data['hod_user_id'] = user['id']
                data['staff_user_id'] = assessment['user_id']
                cols = ', '.join(data.keys())
                phs = ', '.join(['%s'] * len(data))
                query(
                    f"INSERT INTO hod_parallel_assessment ({cols}) VALUES ({phs})",
                    tuple(data.values())
                )
            
            flash('✅ HoD parallel assessment saved successfully.', 'success')

            # V40 Phase E hook: calculate and store discrepancy
            try:
                _v40_staff_ans = safe_query(
                    "SELECT * FROM employee_self_assessments WHERE id = %s",
                    (assessment_id,), one=True, default={}
                ) or {}
                _v40_hod_ans = data.copy()
                _v40_metrics = v40_calculate_discrepancy(_v40_staff_ans, _v40_hod_ans)
                v40_store_discrepancy_metrics(assessment_id, _v40_metrics)
                flash(f"Discrepancy: {_v40_metrics['overall_diff']}/5 avg, adjustment factor {_v40_metrics['adjustment_factor']}x", 'info')
            except Exception as _e_v40:
                print(f"[v40 hook] {_e_v40}")
            
            return redirect(url_for('dept_performance', assessment_id=assessment_id))
            
        except Exception as e:
            try:
                log.error(f'[hod_parallel POST] {e}')
            except Exception:
                pass
            flash(f'Save error: {e}', 'error')
    
    # Load staff's answers from existing data
    staff_answers = safe_query(
        "SELECT * FROM employee_self_assessments WHERE id = %s",
        (assessment_id,), one=True, default={}
    )
    
    return render_template(
        'hod_parallel_assessment.html',
        assessment=assessment,
        staff_answers=staff_answers,
        hod_parallel=existing or {},
    )

# === V40_PHASE_B_HOD_20Q END ===


# === V40_PHASE_EF_START ===
# Smart Fusion Engine (Phase E + F)
# Calculates discrepancy between staff and HoD perspectives,
# stores metrics, and provides ML adjustment factor for predictions.

def v40_calculate_discrepancy(staff_answers, hod_answers):
    """
    Calculate per-dimension and overall discrepancy.
    
    Args:
        staff_answers: dict with keys like purpose_q1, clarity_q1, etc.
        hod_answers: dict with keys like q01_meaningful_impact_hod, etc.
    
    Returns:
        dict with:
          - per_question: list of (qkey, staff_val, hod_val, diff)
          - per_dimension: dict (dimension -> avg_diff)
          - overall_diff: float (avg of all diffs)
          - signed_diff: float (HoD - staff average, negative = HoD lower)
          - adjustment_factor: float (0.5 - 2.0) for ML multiplication
          - alignment_quality: str (excellent/good/moderate/concerning/critical)
    """
    
    # The mapping between HoD columns and staff columns (Phase D)
    mapping = [
        ('q01_meaningful_impact_hod',     'purpose_q1',     'Purpose'),
        ('q02_org_mission_hod',           'purpose_q2',     'Purpose'),
        ('q03_role_success_hod',          'clarity_q1',     'Clarity'),
        ('q04_priorities_clear_hod',      'clarity_q2',     'Clarity'),
        ('q05_workload_manageable_hod',   'wellbeing_q1',   'Wellbeing'),
        ('q06_work_life_balance_hod',     'wellbeing_q2',   'Wellbeing'),
        ('q07_stress_managed_hod',        'wellbeing_q3',   'Wellbeing'),
        ('q08_team_collaboration_hod',    'connection_q1',  'Connection'),
        ('q09_belonging_hod',             'connection_q2',  'Connection'),
        ('q10_communication_hod',         'connection_q3',  'Connection'),
        ('q11_autonomy_hod',              'empowerment_q1', 'Empowerment'),
        ('q12_decisions_input_hod',       'empowerment_q2', 'Empowerment'),
        ('q13_resources_adequate_hod',    'empowerment_q3', 'Empowerment'),
        ('q14_learning_opportunities_hod','growth_q1',      'Growth'),
        ('q15_career_development_hod',    'growth_q2',      'Growth'),
        ('q16_skills_growth_hod',         'growth_q3',      'Growth'),
        ('q17_respected_at_work_hod',     'respect_q1',     'Respect'),
        ('q18_meaningful_feedback_hod',   'feedback_q1',    'Respect'),
        ('q19_recognition_hod',           'connection_q4',  'Respect'),
        ('q20_opinions_valued_hod',       'wellbeing_q4',   'Respect'),
    ]
    
    per_question = []
    per_dim = {}
    all_diffs = []
    all_signed = []
    
    for hod_col, staff_col, dim in mapping:
        s_val = staff_answers.get(staff_col) if staff_answers else None
        h_val = hod_answers.get(hod_col) if hod_answers else None
        
        if s_val is None or h_val is None:
            continue
        
        try:
            s_val = int(s_val)
            h_val = int(h_val)
        except (ValueError, TypeError):
            continue
        
        diff = abs(h_val - s_val)
        signed = h_val - s_val  # negative = HoD rates lower
        
        per_question.append({
            'qkey': hod_col,
            'staff': s_val,
            'hod': h_val,
            'diff': diff,
            'signed': signed,
        })
        
        all_diffs.append(diff)
        all_signed.append(signed)
        
        if dim not in per_dim:
            per_dim[dim] = []
        per_dim[dim].append(diff)
    
    # Per-dimension averages
    dim_avg = {d: round(sum(v)/len(v), 2) for d, v in per_dim.items() if v}
    
    # Overall metrics
    n = len(all_diffs)
    overall_diff = round(sum(all_diffs) / n, 2) if n > 0 else 0.0
    signed_diff = round(sum(all_signed) / n, 2) if n > 0 else 0.0
    
    # Adjustment factor formula
    # signed_diff in [-4, +4]
    # When HoD rates LOWER than staff (negative signed) → staff may be inflating → HIGHER risk
    # When HoD rates HIGHER than staff (positive signed) → staff may be humble → LOWER risk
    # Magnitude of overall_diff also matters (high diff = uncertainty)
    
    if signed_diff <= -2.0:
        # HoD sees much worse than staff reports - critical discrepancy
        adjustment_factor = 2.0
        alignment = 'critical'
    elif signed_diff <= -1.0:
        adjustment_factor = 1.5
        alignment = 'concerning'
    elif signed_diff <= -0.5:
        adjustment_factor = 1.2
        alignment = 'moderate'
    elif signed_diff >= 1.0:
        # HoD sees better than staff - staff may be humble
        adjustment_factor = 0.7
        alignment = 'good'
    elif overall_diff <= 0.5:
        # High alignment, low discrepancy
        adjustment_factor = 1.0
        alignment = 'excellent'
    else:
        # Mixed signals
        adjustment_factor = 1.1
        alignment = 'moderate'
    
    return {
        'per_question': per_question,
        'per_dimension': dim_avg,
        'overall_diff': overall_diff,
        'signed_diff': signed_diff,
        'adjustment_factor': adjustment_factor,
        'alignment_quality': alignment,
        'questions_compared': n,
    }


def v40_store_discrepancy_metrics(assessment_id, metrics):
    """Store discrepancy metrics in prediction_discrepancy_metrics table.
    
    Maps our internal metric names to the actual DB column names:
      - overall_diff           -> discrepancy_score
      - signed_diff            -> satisfaction_vs_quality_diff
      - adjustment_factor      -> prediction_adjustment_factor + trust_factor
      - alignment_quality      -> alignment_level (enum)
      - questions_compared     -> stored in ml_interpretation_note
      - per_dimension          -> stored in ml_interpretation_note (JSON)
    """
    try:
        import json as _json
        from datetime import datetime as _dt
        
        # Map our alignment_quality (5 levels) to DB's alignment_level enum (5 levels)
        # DB enum: 'highly_aligned','aligned','minor_disagreement','major_disagreement','suspicious'
        alignment_map = {
            'excellent':  'highly_aligned',
            'good':       'aligned',
            'moderate':   'minor_disagreement',
            'concerning': 'major_disagreement',
            'critical':   'suspicious',
        }
        db_alignment = alignment_map.get(metrics.get('alignment_quality'), 'aligned')
        
        # Map our factor to evidence_strength enum
        # DB enum: 'weak','moderate','strong'
        factor = metrics.get('adjustment_factor', 1.0)
        if factor >= 1.5 or factor <= 0.7:
            evidence = 'strong'  # high discrepancy = strong evidence of bias
        elif factor >= 1.2 or factor <= 0.85:
            evidence = 'moderate'
        else:
            evidence = 'weak'
        
        # Build interpretation note with extra info
        note_parts = [
            f"questions_compared: {metrics.get('questions_compared', 0)}",
            f"per_dimension: {_json.dumps(metrics.get('per_dimension', {}))}",
            f"raw_alignment: {metrics.get('alignment_quality', 'unknown')}",
            f"calculated_at: {_dt.now().isoformat()}",
        ]
        ml_note = " | ".join(note_parts)
        
        # Check if record exists
        existing = safe_query(
            "SELECT id FROM prediction_discrepancy_metrics WHERE assessment_id = %s",
            (assessment_id,), one=True, default=None
        )
        
        # Data to insert/update - using ACTUAL DB column names
        data = {
            'discrepancy_score': metrics.get('overall_diff', 0.0),
            'satisfaction_vs_quality_diff': metrics.get('signed_diff', 0.0),
            'prediction_adjustment_factor': metrics.get('adjustment_factor', 1.0),
            'trust_factor': metrics.get('adjustment_factor', 1.0),
            'alignment_level': db_alignment,
            'evidence_strength': evidence,
            'ml_interpretation_note': ml_note,
        }
        
        if existing:
            # UPDATE
            set_clause = ', '.join(f'{k} = %s' for k in data.keys())
            params = list(data.values()) + [assessment_id]
            query(
                f"UPDATE prediction_discrepancy_metrics SET {set_clause} WHERE assessment_id = %s",
                tuple(params)
            )
            return True
        else:
            # INSERT - add assessment_id
            data['assessment_id'] = assessment_id
            cols = ', '.join(data.keys())
            phs = ', '.join(['%s'] * len(data))
            query(
                f"INSERT INTO prediction_discrepancy_metrics ({cols}) VALUES ({phs})",
                tuple(data.values())
            )
            return True
            
    except Exception as e:
        print(f"[v40_store_discrepancy_metrics] Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def v40_gather_triangulated_data(assessment_id):
    """
    Phase F: Gather ALL data needed for prediction:
      - Staff self-assessment (20Q)
      - Staff performance form
      - HoD parallel 20Q
      - HoD performance review
      - Discrepancy metrics
    
    Returns:
      dict with all data, or None if assessment not found
    """
    try:
        # Staff self-assessment
        staff_assessment = safe_query(
            """SELECT a.*, u.full_name AS staff_name, u.employee_code,
                      u.department AS staff_dept, u.email AS staff_email,
                      u.gender, u.marital_status, u.education_level, u.job_level,
                      u.distance_from_home_km, u.hire_date, u.salary,
                      u.years_since_last_promotion,
                      TIMESTAMPDIFF(YEAR, u.hire_date, NOW()) AS years_at_company
               FROM employee_self_assessments a
               JOIN users u ON u.id = a.user_id
               WHERE a.id = %s""",
            (assessment_id,), one=True, default=None
        )
        
        if not staff_assessment:
            return None
        
        # Staff performance form
        staff_perf = safe_query(
            "SELECT * FROM employee_performance_self WHERE assessment_id = %s",
            (assessment_id,), one=True, default={}
        ) or {}
        
        # HoD parallel 20Q
        hod_parallel = safe_query(
            "SELECT * FROM hod_parallel_assessment WHERE assessment_id = %s",
            (assessment_id,), one=True, default={}
        ) or {}
        
        # HoD performance review
        hod_perf = safe_query(
            "SELECT * FROM manager_performance_review WHERE assessment_id = %s",
            (assessment_id,), one=True, default={}
        ) or {}
        
        # Documents
        docs = safe_query(
            "SELECT * FROM assessment_documents WHERE assessment_id = %s",
            (assessment_id,), default=[]
        ) or []
        
        # Calculate fresh discrepancy
        discrepancy = v40_calculate_discrepancy(staff_assessment, hod_parallel)
        
        # Stored metrics (if any)
        stored_metrics = safe_query(
            "SELECT * FROM prediction_discrepancy_metrics WHERE assessment_id = %s",
            (assessment_id,), one=True, default={}
        ) or {}
        
        return {
            'assessment': staff_assessment,
            'staff_perf': staff_perf,
            'hod_parallel': hod_parallel,
            'hod_perf': hod_perf,
            'documents': docs,
            'discrepancy': discrepancy,
            'stored_metrics': stored_metrics,
            'has_hod_assessment': bool(hod_parallel.get('is_complete')),
            'has_hod_perf': bool(hod_perf.get('is_complete')),
        }
    except Exception as e:
        print(f"[v40_gather_triangulated_data] Error: {e}")
        return None


def v40_apply_adjustment(base_risk_percent, adjustment_factor):
    """
    Apply ML adjustment factor to base risk.
    
    Args:
        base_risk_percent: 0.0 to 100.0 (the raw ML output)
        adjustment_factor: 0.5 to 2.0 (from discrepancy analysis)
    
    Returns:
        adjusted_risk: 0.0 to 100.0 (capped)
    """
    try:
        base = float(base_risk_percent) if base_risk_percent else 0.0
        factor = float(adjustment_factor) if adjustment_factor else 1.0
        adjusted = base * factor
        # Cap at 0-100
        return max(0.0, min(100.0, round(adjusted, 1)))
    except Exception:
        return float(base_risk_percent) if base_risk_percent else 0.0

# === V40_PHASE_EF_END ===


# ── ENROLLMENT_API_V4 START ──
# ════════════════════════════════════════════════════════════════
# Course Enrollments API (V4) — status-aware declared activities
# ════════════════════════════════════════════════════════════════

ENROLLMENT_VALID_STATUSES = {"completed", "enrolled", "in_progress", "completed_no_cert"}


@app.route("/api/enrollments/<int:assessment_id>", methods=["GET"])
def api_enrollments_list(assessment_id):
    """List all enrollments/activities for an assessment, grouped by status."""
    if "user_id" not in session:
        return jsonify({"error": "auth required"}), 401
    try:
        rows = safe_query(
            """SELECT id, activity_name, provider, activity_type, hours,
                      status, enrollment_url, expected_completion,
                      verified_by, verified_at, verification_notes
               FROM declared_activities
               WHERE assessment_id = %s
               ORDER BY
                 CASE status
                   WHEN 'completed' THEN 1
                   WHEN 'completed_no_cert' THEN 2
                   WHEN 'in_progress' THEN 3
                   WHEN 'enrolled' THEN 4
                 END,
                 id DESC""",
            (assessment_id,)
        )
        items = []
        for r in (rows or []):
            items.append({
                "id": r[0],
                "activity_name": r[1],
                "provider": r[2],
                "activity_type": r[3],
                "hours": r[4],
                "status": r[5] or "completed",
                "enrollment_url": r[6],
                "expected_completion": str(r[7]) if r[7] else None,
                "verified_by": r[8],
                "verified_at": str(r[9]) if r[9] else None,
                "verification_notes": r[10],
                "is_verified": bool(r[8] and r[9]),
            })
        return jsonify({"success": True, "items": items, "count": len(items)})
    except Exception as e:
        print(f"[api_enrollments_list] {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/enrollments/<int:assessment_id>", methods=["POST"])
def api_enrollments_add(assessment_id):
    """Add a new enrollment or completed activity."""
    if "user_id" not in session:
        return jsonify({"error": "auth required"}), 401
    uid = session["user_id"]
    data = request.get_json(silent=True) or request.form.to_dict()

    name = (data.get("activity_name") or "").strip()
    if not name:
        return jsonify({"error": "activity_name required"}), 400

    status = (data.get("status") or "completed").lower()
    if status not in ENROLLMENT_VALID_STATUSES:
        return jsonify({"error": f"invalid status: {status}"}), 400

    provider = (data.get("provider") or "").strip()[:100] or None
    activity_type = (data.get("activity_type") or "course").strip()[:50]
    hours_raw = data.get("hours")
    try:
        hours = int(hours_raw) if hours_raw not in (None, "") else 0
    except (ValueError, TypeError):
        hours = 0
    enrollment_url = (data.get("enrollment_url") or "").strip()[:500] or None
    expected_completion = (data.get("expected_completion") or "").strip() or None

    try:
        safe_query(
            """INSERT INTO declared_activities
                 (assessment_id, user_id, activity_name, provider, activity_type,
                  hours, status, enrollment_url, expected_completion)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (assessment_id, uid, name, provider, activity_type, hours, status,
             enrollment_url, expected_completion)
        )
        new_row = safe_query(
            "SELECT id FROM declared_activities WHERE assessment_id=%s ORDER BY id DESC LIMIT 1",
            (assessment_id,)
        , one=True)
        new_id = new_row[0] if new_row else None
        return jsonify({"success": True, "id": new_id, "status": status})
    except Exception as e:
        print(f"[api_enrollments_add] {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/enrollments/<int:assessment_id>/<int:enrollment_id>", methods=["PATCH"])
def api_enrollments_update(assessment_id, enrollment_id):
    """Update enrollment status (staff promotes enrolled → in_progress → completed_no_cert)."""
    if "user_id" not in session:
        return jsonify({"error": "auth required"}), 401
    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").lower()
    if new_status not in ENROLLMENT_VALID_STATUSES:
        return jsonify({"error": "invalid status"}), 400
    try:
        safe_query(
            "UPDATE declared_activities SET status=%s WHERE id=%s AND assessment_id=%s",
            (new_status, enrollment_id, assessment_id)
        )
        return jsonify({"success": True, "status": new_status})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/enrollments/<int:assessment_id>/<int:enrollment_id>", methods=["DELETE"])
def api_enrollments_delete(assessment_id, enrollment_id):
    if "user_id" not in session:
        return jsonify({"error": "auth required"}), 401
    try:
        safe_query(
            "DELETE FROM declared_activities WHERE id=%s AND assessment_id=%s",
            (enrollment_id, assessment_id)
        )
        return jsonify({"success": True, "deleted": enrollment_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/enrollments/<int:assessment_id>/<int:enrollment_id>/verify", methods=["POST"])
def api_enrollments_verify(assessment_id, enrollment_id):
    """HoD (or higher) verifies a declared enrollment → confidence boost."""
    if "user_id" not in session:
        return jsonify({"error": "auth required"}), 401
    uid = session["user_id"]
    role_row = safe_query("SELECT role FROM users WHERE id=%s", (uid,), one=True)
    role = (role_row[0] if role_row else "").lower()
    if role not in ("dept_head", "hr_head", "institution_manager", "super_admin"):
        return jsonify({"error": "insufficient role to verify"}), 403

    data = request.get_json(silent=True) or {}
    notes = (data.get("notes") or "").strip()[:255] or None
    try:
        safe_query(
            """UPDATE declared_activities
               SET verified_by=%s, verified_at=NOW(), verification_notes=%s
               WHERE id=%s AND assessment_id=%s""",
            (uid, notes, enrollment_id, assessment_id)
        )
        return jsonify({"success": True, "verified_by": uid})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/enrollments/<int:assessment_id>/<int:enrollment_id>/unverify", methods=["POST"])
def api_enrollments_unverify(assessment_id, enrollment_id):
    if "user_id" not in session:
        return jsonify({"error": "auth required"}), 401
    uid = session["user_id"]
    role_row = safe_query("SELECT role FROM users WHERE id=%s", (uid,), one=True)
    role = (role_row[0] if role_row else "").lower()
    if role not in ("dept_head", "hr_head", "institution_manager", "super_admin"):
        return jsonify({"error": "insufficient role"}), 403
    try:
        safe_query(
            """UPDATE declared_activities
               SET verified_by=NULL, verified_at=NULL, verification_notes=NULL
               WHERE id=%s AND assessment_id=%s""",
            (enrollment_id, assessment_id)
        )
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
# ── ENROLLMENT_API_V4 END ──




@app.route('/doc-preview/<int:doc_id>')
@login_required
def serve_assessment_doc(doc_id):
    """Serve uploaded document inline for preview (PDF/image)."""
    user_id = session.get('user_id')
    doc = safe_query("""
        SELECT ad.file_path, ad.file_name, ad.mime_type, ad.assessment_id
        FROM assessment_documents ad
        JOIN employee_self_assessments esa ON esa.id = ad.assessment_id
        WHERE ad.id = %s AND (esa.user_id = %s OR %s IN (
            SELECT id FROM users WHERE role IN ('hod','hr_officer','hr_head','super_admin')
        ))
    """, (doc_id, user_id, user_id), one=True)
    if not doc:
        return "Not found", 404
    from flask import send_file
    fpath = doc[0]
    if not os.path.isabs(fpath):
        fpath = os.path.join(app.root_path, fpath)
    if not os.path.exists(fpath):
        return "File missing on disk", 404
    return send_file(fpath, mimetype=doc[2] or 'application/octet-stream',
                     as_attachment=False, download_name=doc[1])




@app.route('/my-insights')
@login_required
def my_insights():
    """Deep analytics dashboard for staff — trends, comparisons, drill-downs."""
    user_id = session.get('user_id')
    inst_id = session.get('institution_id')
    dept_id = session.get('department_id')
    if not user_id:
        return redirect(url_for('login'))

    def _g(row, key, default=None):
        if row is None:
            return default
        if isinstance(row, dict):
            return row.get(key, default)
        try:
            return row[key]
        except (KeyError, IndexError, TypeError):
            return default

    def _num(v, d=0.0):
        try:
            return float(v) if v is not None else d
        except (TypeError, ValueError):
            return d

    user = safe_query("""
        SELECT u.*, d.name AS dept_name
        FROM users u
        LEFT JOIN departments d ON d.id = u.department_id
        WHERE u.id = %s
    """, (user_id,), one=True) or {}
    if not isinstance(user, dict):
        user = {}

    # All assessments for trend
    asmts_raw = safe_query("""
        SELECT id, created_at, overall_score, risk_level,
               purpose_score, clarity_score, growth_score, empowerment_score,
               connection_score, wellbeing_score, respect_feedback_score,
               js_score, wlb_score, mgr_score, cg_score, cf_score, em_score
        FROM employee_self_assessments
        WHERE user_id = %s AND COALESCE(archived_by_staff, 0) = 0
        ORDER BY created_at ASC
    """, (user_id,)) or []
    
    assessments = []
    for r in asmts_raw:
        # Use V2 if any > 0 else fall back to V1
        v2_scores = [
            _num(_g(r, 'purpose_score')),
            _num(_g(r, 'clarity_score')),
            _num(_g(r, 'growth_score')),
            _num(_g(r, 'empowerment_score')),
            _num(_g(r, 'connection_score')),
            _num(_g(r, 'wellbeing_score')),
            _num(_g(r, 'respect_feedback_score')),
        ]
        if not any(v2_scores):
            # Map V1 → 7 dims
            v2_scores = [
                _num(_g(r, 'js_score')),
                _num(_g(r, 'em_score')),
                _num(_g(r, 'cg_score')),
                _num(_g(r, 'mgr_score')),
                _num(_g(r, 'mgr_score')),
                _num(_g(r, 'wlb_score')),
                _num(_g(r, 'cf_score')),
            ]
        assessments.append({
            'id': _g(r, 'id'),
            'date': _g(r, 'created_at'),
            'overall': _num(_g(r, 'overall_score')),
            'risk': _g(r, 'risk_level') or 'low',
            'dims': v2_scores,
        })

    # Dept average (anonymized) - latest score per peer
    dept_avg = None
    dept_count = 0
    if dept_id:
        try:
            dept_q = safe_query("""
                SELECT AVG(latest.overall_score) AS avg_score, COUNT(*) AS peer_count
                FROM (
                    SELECT esa.overall_score
                    FROM employee_self_assessments esa
                    JOIN users u ON u.id = esa.user_id
                    JOIN (
                        SELECT user_id, MAX(created_at) AS max_dt
                        FROM employee_self_assessments
                        GROUP BY user_id
                    ) latest_dt ON latest_dt.user_id = esa.user_id AND latest_dt.max_dt = esa.created_at
                    WHERE u.department_id = %s AND u.id != %s AND u.role = 'staff_member'
                ) latest
            """, (dept_id, user_id), one=True)
            if dept_q:
                dept_avg = _num(_g(dept_q, 'avg_score'))
                dept_count = _g(dept_q, 'peer_count', 0) or 0
        except Exception:
            pass

    # ML prediction (if exists)
    ml_pred = None
    try:
        pred = safe_query("""
            SELECT churn_probability, risk_level, churn_result, created_at
            FROM predictions
            WHERE employee_id = %s
            ORDER BY id DESC LIMIT 1
        """, (user_id,), one=True)
        if pred:
            ml_pred = {
                'probability': _num(_g(pred, 'churn_probability')),
                'risk': _g(pred, 'risk_level'),
                'result': _g(pred, 'churn_result'),
                'date': _g(pred, 'created_at'),
            }
    except Exception:
        pass

    # Performance correlation — match perf to each assessment
    perf_correlation = []
    for a in assessments:
        try:
            p = safe_query("""
                SELECT tasks_completed_self, skills_score_self, training_hours_self
                FROM employee_performance_self
                WHERE assessment_id = %s
            """, (a['id'],), one=True)
            if p:
                perf_correlation.append({
                    'wellbeing': a['overall'],
                    'tasks': _g(p, 'tasks_completed_self', 0),
                    'skills': _num(_g(p, 'skills_score_self')),
                    'training': _g(p, 'training_hours_self', 0),
                    'date': a['date'],
                })
        except Exception:
            pass

    # Compute insights (smart suggestions)
    insights = []
    if len(assessments) >= 2:
        first = assessments[0]['overall']
        last = assessments[-1]['overall']
        delta = last - first
        if delta > 0.5:
            insights.append({
                'icon': '📈', 'type': 'positive',
                'title': 'Your wellbeing is trending up',
                'sub': f'+{delta:.1f} points from your first assessment'
            })
        elif delta < -0.5:
            insights.append({
                'icon': '📉', 'type': 'warning',
                'title': 'Your wellbeing has declined',
                'sub': f'{delta:.1f} points since your first assessment'
            })
    
    if assessments:
        latest = assessments[-1]
        # Lowest dimension
        labels = ['Purpose','Clarity','Growth','Empowerment','Connection','Wellbeing','Respect']
        min_idx = latest['dims'].index(min(latest['dims']))
        if latest['dims'][min_idx] < 3:
            insights.append({
                'icon': '⚠', 'type': 'warning',
                'title': f'{labels[min_idx]} is your lowest dimension',
                'sub': f'Score: {latest["dims"][min_idx]:.1f}/5 — consider focusing here'
            })
        max_idx = latest['dims'].index(max(latest['dims']))
        if latest['dims'][max_idx] >= 4:
            insights.append({
                'icon': '⭐', 'type': 'positive',
                'title': f'{labels[max_idx]} is your strongest area',
                'sub': f'Score: {latest["dims"][max_idx]:.1f}/5 — keep it up!'
            })

    if dept_avg and assessments:
        diff = assessments[-1]['overall'] - dept_avg
        if abs(diff) > 0.3:
            insights.append({
                'icon': '🏢', 'type': 'info',
                'title': f'You score {"above" if diff > 0 else "below"} department average',
                'sub': f'You: {assessments[-1]["overall"]:.1f} · Dept avg: {dept_avg:.1f} ({dept_count} peers)'
            })

    return render_template('staff/my_insights.html',
                           user=user,
                           assessments=assessments,
                           dept_avg=dept_avg,
                           dept_count=dept_count,
                           ml_pred=ml_pred,
                           perf_correlation=perf_correlation,
                           insights=insights)




@app.route('/send-to-hod/<int:assessment_id>', methods=['POST'])
@login_required
def send_assessment_to_hod(assessment_id):
    """Staff sends their finalized assessment+performance package to HoD."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'ok': False, 'error': 'Not authenticated'}), 401

    def _g(row, key, default=None):
        if row is None: return default
        if isinstance(row, dict): return row.get(key, default)
        try: return row[key]
        except: return default

    # Verify ownership
    asmt = safe_query("""
        SELECT id, user_id, workflow_status
        FROM employee_self_assessments
        WHERE id = %s AND user_id = %s
    """, (assessment_id, user_id), one=True)
    if not asmt:
        return jsonify({'ok': False, 'error': 'Assessment not found or not yours'}), 404

    current_status = _g(asmt, 'workflow_status') or 'submitted'
    if current_status in ('dept_reviewed', 'prediction_ready', 'predicted',
                          'hr_officer_validated', 'hr_head_decided', 'decided',
                          'frozen', 'hr_audited'):
        return jsonify({'ok': False, 'error': f'Already in status: {current_status}'}), 400

    # Find HoD of this user's department
    staff = safe_query("""
        SELECT u.full_name, u.department_id, u.institution_id, d.name AS dept_name
        FROM users u
        LEFT JOIN departments d ON d.id = u.department_id
        WHERE u.id = %s
    """, (user_id,), one=True)
    if not staff:
        return jsonify({'ok': False, 'error': 'Staff record not found'}), 404

    dept_id = _g(staff, 'department_id')
    staff_name = _g(staff, 'full_name', 'Staff')
    dept_name = _g(staff, 'dept_name', 'department')

    hods = safe_query("""
        SELECT id, full_name
        FROM users
        WHERE role = 'dept_head' AND department_id = %s AND status = 'active'
    """, (dept_id,)) or []

    if not hods:
        return jsonify({'ok': False, 'error': f'No active HoD found for {dept_name}'}), 404

    # Update workflow_status (don't overwrite if already past)
    try:
        safe_query("""
            UPDATE employee_self_assessments
            SET workflow_status = 'submitted'
            WHERE id = %s AND workflow_status = 'draft'
        """, (assessment_id,))
    except Exception:
        pass

    # Send notification to each HoD
    sent = 0
    for h in hods:
        hod_id = _g(h, 'id')
        if not hod_id:
            continue
        try:
            safe_query("""
                INSERT INTO notifications
                (user_id, title, message, link, is_read, created_at)
                VALUES (%s, %s, %s, %s, 0, NOW())
            """, (
                hod_id,
                f'New submission from {staff_name}',
                f'{staff_name} has finalized assessment #{assessment_id} and is requesting your review.',
                f'/hod/review-staff/{user_id}'
            ))
            sent += 1
        except Exception as e:
            print(f"[send_to_hod] notif insert failed: {e}")

    # Confirmation notification to staff
    try:
        safe_query("""
            INSERT INTO notifications
            (user_id, title, message, link, is_read, created_at)
            VALUES (%s, %s, %s, %s, 0, NOW())
        """, (
            user_id,
            '✓ Assessment sent to HoD',
            f'Your assessment #{assessment_id} was sent to {sent} HoD reviewer(s) successfully.',
            f'/my-submission/{assessment_id}'
        ))
    except Exception:
        pass

    return jsonify({
        'ok': True,
        'sent_count': sent,
        'message': f'Sent to {sent} HoD reviewer(s)'
    })


@app.route('/api/assessment-status/<int:assessment_id>')
@login_required
def get_assessment_status(assessment_id):
    """Return current workflow status + whether HoD was notified."""
    user_id = session.get('user_id')
    asmt = safe_query("""
        SELECT workflow_status FROM employee_self_assessments
        WHERE id = %s AND user_id = %s
    """, (assessment_id, user_id), one=True)
    if not asmt:
        return jsonify({'ok': False}), 404
    
    status = asmt['workflow_status'] if isinstance(asmt, dict) else asmt[0]
    
    # Check if any HoD notification was created for this
    sent = safe_query("""
        SELECT COUNT(*) AS c FROM notifications n
        JOIN users u ON u.id = n.user_id
        WHERE u.role = 'dept_head'
        AND n.title LIKE %s
        AND n.created_at >= (
            SELECT created_at FROM employee_self_assessments WHERE id = %s
        )
    """, (f'%submission from%', assessment_id), one=True)
    
    sent_count = 0
    if sent:
        sent_count = sent['c'] if isinstance(sent, dict) else sent[0]
    
    return jsonify({
        'ok': True,
        'status': status,
        'sent_to_hod': sent_count > 0,
        'sent_count': sent_count
    })



@app.route('/my-training')
@login_required
def my_training():
    """Employee view of their assigned training courses."""
    if session.get('role') != 'staff_member':
        flash('This page is for employees.', 'error')
        return redirect(url_for('dashboard'))
    uid = session.get('user_id')
    iid = session.get('institution_id')
    # Auto-mark overdue
    execute("""UPDATE training_assignments SET status='overdue'
               WHERE employee_id=%s AND status IN ('assigned','in_progress')
               AND deadline IS NOT NULL AND deadline < CURDATE()""", (uid,))
    courses = safe_query("""
        SELECT ta.*, u.full_name AS assigned_by_name
        FROM training_assignments ta
        LEFT JOIN users u ON u.id = ta.assigned_by
        WHERE ta.employee_id=%s AND ta.status != 'cancelled'
        ORDER BY FIELD(ta.status,'overdue','in_progress','assigned','completed'), ta.deadline ASC
    """, (uid,), default=[])
    stats = {
        'total': len(courses),
        'completed': sum(1 for c in courses if c.get('status')=='completed'),
        'in_progress': sum(1 for c in courses if c.get('status')=='in_progress'),
        'pending': sum(1 for c in courses if c.get('status') in ('assigned','overdue')),
    }
    return render_template('staff/my_training.html', courses=courses, stats=stats)


@app.route('/api/my-training/<int:assign_id>/progress', methods=['POST'])
@login_required
def api_my_training_progress(assign_id):
    """Employee updates their own course progress."""
    if session.get('role') != 'staff_member':
        return jsonify({'success': False, 'message': 'Employees only'}), 403
    uid = session.get('user_id')
    try:
        # Verify ownership
        owned = query("SELECT id FROM training_assignments WHERE id=%s AND employee_id=%s", (assign_id, uid), one=True)
        if not owned:
            return jsonify({'success': False, 'message': 'Course not found'}), 404
        progress = int(request.form.get('progress', 0))
        progress = max(0, min(100, progress))
        if progress >= 100:
            execute("""UPDATE training_assignments SET progress_pct=100, status='completed',
                       completed_at=NOW() WHERE id=%s AND employee_id=%s""", (assign_id, uid))
            msg = 'Course completed! 🎉'
        else:
            new_status = 'in_progress' if progress > 0 else 'assigned'
            execute("""UPDATE training_assignments SET progress_pct=%s, status=%s
                       WHERE id=%s AND employee_id=%s""", (progress, new_status, assign_id, uid))
            msg = f'Progress updated to {progress}%'
        return jsonify({'success': True, 'message': msg})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/my-leaves')
@login_required
def my_leaves():
    """Staff: view and manage own leave requests."""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))

    def _g(row, key, default=None):
        if row is None: return default
        if isinstance(row, dict): return row.get(key, default)
        try: return row[key]
        except: return default

    user = safe_query("""
        SELECT u.*, d.name AS dept_name
        FROM users u LEFT JOIN departments d ON d.id = u.department_id
        WHERE u.id = %s
    """, (user_id,), one=True) or {}

    leaves_raw = safe_query("""
        SELECT id, leave_type, start_date, end_date, days_count,
               reason, status, created_at, approved_by, approved_at,
               rejection_reason
        FROM leave_requests
        WHERE user_id = %s
        ORDER BY created_at DESC
    """, (user_id,)) or []

    leaves = []
    for l in leaves_raw:
        leaves.append({
            'id': _g(l, 'id'),
            'type': _g(l, 'leave_type') or 'annual',
            'start_date': _g(l, 'start_date'),
            'end_date': _g(l, 'end_date'),
            'days': _g(l, 'days_count', 0) or 0,
            'reason': _g(l, 'reason') or '',
            'status': _g(l, 'status') or 'pending',
            'created_at': _g(l, 'created_at'),
            'approved_at': _g(l, 'approved_at'),
            'rejection_reason': _g(l, 'rejection_reason'),
        })

    # Stats
    pending = sum(1 for l in leaves if l['status'] == 'pending')
    approved = sum(1 for l in leaves if l['status'] == 'approved')
    used_days = sum(l['days'] for l in leaves if l['status'] == 'approved')
    balance = 30 - int(used_days)

    return render_template('staff/my_leaves.html',
                           user=user, leaves=leaves,
                           pending=pending, approved=approved,
                           used_days=used_days, balance=balance)


@app.route('/my-leaves/request', methods=['POST'])
@login_required
def submit_leave_request():
    """Submit a new leave request + notify HoD."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'ok': False}), 401

    def _g(row, key, default=None):
        if row is None: return default
        if isinstance(row, dict): return row.get(key, default)
        try: return row[key]
        except: return default

    leave_type = request.form.get('leave_type', 'annual')
    start_date = request.form.get('start_date')
    end_date = request.form.get('end_date')
    reason = request.form.get('reason', '').strip()

    if not start_date or not end_date:
        flash('Start and end dates are required', 'error')
        return redirect(url_for('my_leaves'))

    try:
        from datetime import datetime as _dt
        sd = _dt.strptime(start_date, '%Y-%m-%d').date()
        ed = _dt.strptime(end_date, '%Y-%m-%d').date()
        if ed < sd:
            flash('End date cannot be before start date', 'error')
            return redirect(url_for('my_leaves'))
        days = (ed - sd).days + 1
    except Exception:
        flash('Invalid date format', 'error')
        return redirect(url_for('my_leaves'))

    try:
        safe_query("""
            INSERT INTO leave_requests
            (user_id, leave_type, start_date, end_date, days_count, reason, status, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, 'pending', NOW())
        """, (user_id, leave_type, start_date, end_date, days, reason))

        # Notify HoD
        staff = safe_query("""
            SELECT u.full_name, u.department_id
            FROM users u WHERE u.id = %s
        """, (user_id,), one=True)
        if staff:
            dept_id = _g(staff, 'department_id')
            staff_name = _g(staff, 'full_name', 'Staff')
            hods = safe_query("""
                SELECT id FROM users
                WHERE role = 'dept_head' AND department_id = %s AND status = 'active'
            """, (dept_id,)) or []
            for h in hods:
                hod_id = _g(h, 'id')
                if hod_id:
                    try:
                        safe_query("""
                            INSERT INTO notifications
                            (user_id, title, message, link, is_read, created_at)
                            VALUES (%s, %s, %s, %s, 0, NOW())
                        """, (
                            hod_id,
                            f'🏖 Leave request from {staff_name}',
                            f'{staff_name} requested {days}-day {leave_type} leave ({start_date} → {end_date}).',
                            '/hod/leave-approvals'
                        ))
                    except Exception:
                        pass

        flash('✓ Leave request submitted', 'success')
    except Exception as e:
        flash(f'Error: {e}', 'error')

    return redirect(url_for('my_leaves'))




@app.route('/archive-assessment/<int:assessment_id>', methods=['POST'])
@login_required
def archive_assessment(assessment_id):
    """Soft-delete: staff archives a submission. HR/HoD still see it."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'ok': False}), 401
    try:
        safe_query("""
            UPDATE employee_self_assessments
            SET archived_by_staff = 1, archived_at = NOW()
            WHERE id = %s AND user_id = %s
        """, (assessment_id, user_id))
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500


@app.route('/restore-assessment/<int:assessment_id>', methods=['POST'])
@login_required
def restore_assessment(assessment_id):
    """Restore from archive."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'ok': False}), 401
    try:
        safe_query("""
            UPDATE employee_self_assessments
            SET archived_by_staff = 0, archived_at = NULL
            WHERE id = %s AND user_id = %s
        """, (assessment_id, user_id))
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500




# ════════════════════════════════════════════════════════════════════
# HOD MY-STAFF: Department Head's staff management page
# (Add/invite staff via existing invitations system)
# ════════════════════════════════════════════════════════════════════
@app.route('/my-staff')
@login_required
def my_staff():
    """HoD's staff management page — list active staff + pending invitations."""
    role = session.get('role')
    iid  = session.get('user_id')  # placeholder to fix
    iid  = session.get('institution_id')
    uid  = session.get('user_id')
    
    if role != 'dept_head':
        flash('This page is for Department Heads only.', 'error')
        return redirect(url_for('dashboard'))
    
    # Get HoD's department
    hod = query("SELECT department, full_name FROM users WHERE id=%s", (uid,), one=True)
    if not hod or not hod.get('department'):
        flash('Your department is not set. Contact HR Head.', 'error')
        return redirect(url_for('dashboard'))
    
    dept_name = hod['department']
    
    # Active staff in this department
    active_staff = query("""
        SELECT u.id, u.full_name, u.email, u.employee_code, u.status, u.last_login,
               u.is_active, u.created_at
        FROM users u
        WHERE u.institution_id=%s AND u.department=%s AND u.role='staff_member'
        ORDER BY u.full_name
    """, (iid, dept_name)) or []
    
    # Pending invitations
    pending_invites = query("""
        SELECT i.id, i.email, i.full_name, i.token, i.generation_code,
               i.expires_at, i.created_at,
               CASE WHEN i.expires_at < NOW() THEN 1 ELSE 0 END as is_expired
        FROM invitations i
        WHERE i.institution_id=%s AND i.department=%s AND i.role='staff_member'
              AND i.used=0
        ORDER BY i.created_at DESC
    """, (iid, dept_name)) or []
    
    # Stats
    stats = {
        'active_count': len(active_staff),
        'pending_count': sum(1 for p in pending_invites if not p.get('is_expired')),
        'expired_count': sum(1 for p in pending_invites if p.get('is_expired')),
    }
    
    return render_template('my_staff.html',
                           active_staff=active_staff,
                           pending_invites=pending_invites,
                           stats=stats,
                           dept_name=dept_name,
                           hod_name=hod.get('full_name', ''))


@app.route('/my-staff/invite', methods=['POST'])
@login_required
def my_staff_invite():
    """HoD sends a staff invitation. Reuses admin_add_user logic."""
    from datetime import datetime, timedelta
    role = session.get('role')
    iid  = session.get('institution_id')
    uid  = session.get('user_id')
    
    if role != 'dept_head':
        flash('Permission denied.', 'error')
        return redirect(url_for('dashboard'))
    
    # Get HoD's department (force staff to be in same dept)
    hod = query("SELECT department FROM users WHERE id=%s", (uid,), one=True)
    if not hod or not hod.get('department'):
        flash('Your department is not set.', 'error')
        return redirect(url_for('my_staff'))
    
    full_name = request.form.get('full_name', '').strip()
    email     = request.form.get('email', '').strip().lower()
    job_title = request.form.get('job_title', '').strip() or None
    
    if not full_name or not email:
        flash('Name and email are required.', 'error')
        return redirect(url_for('my_staff'))
    
    # Email validation
    taken, msg = is_email_taken(email)
    if taken:
        flash(msg, 'error')
        return redirect(url_for('my_staff'))
    
    # Check existing invitation
    existing = query("SELECT id FROM invitations WHERE email=%s AND used=0", (email,), one=True)
    if existing:
        flash('An invitation was already sent to this email.', 'error')
        return redirect(url_for('my_staff'))
    
    # Create invitation
    token      = secrets.token_urlsafe(32)
    expires_at = datetime.now() + timedelta(hours=72)  # 3-day window
    gen_code   = generate_invitation_code()
    
    execute(
        """INSERT INTO invitations
        (email, full_name, role, institution_id, department, job_title, token,
         generation_code, invited_by, expires_at)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (email, full_name, 'staff_member', iid, hod['department'], job_title,
         token, gen_code, uid, expires_at)
    )
    
    invite_url = url_for('accept_invite', token=token, _external=True)
    
    # Hybrid send: try SMTP, always provide copy-link
    email_sent = False
    email_error = None
    try:
        import email_service as es
        inst = query("SELECT name FROM institutions WHERE id=%s", (iid,), one=True)
        inviter = query("SELECT full_name FROM users WHERE id=%s", (uid,), one=True)
        subject = f"You're invited to {inst['name'] if inst else 'ChurnSense'} - {hod['department']} Department"
        text_body = f"""Hello {full_name},

You have been invited by {inviter['full_name'] if inviter else 'your Department Head'} to join {inst['name'] if inst else 'ChurnSense'} as a staff member in the {hod['department']} department.

Please click this link to complete your registration (expires in 72 hours):
{invite_url}

Your pre-assigned access code: {gen_code}

If you have questions, please contact your Department Head directly.
"""
        html_body = f"""<html><body style="font-family:Arial,sans-serif;background:#0b1220;color:#e2e8f0;padding:20px;">
<div style="max-width:600px;margin:auto;background:#0f172a;border-radius:12px;padding:30px;border:1px solid rgba(148,163,184,.2);">
<h2 style="color:#6366f1;margin-top:0;">📋 Welcome to ChurnSense</h2>
<p>Hello <strong>{full_name}</strong>,</p>
<p>You have been invited by <strong>{inviter['full_name'] if inviter else 'your Department Head'}</strong> to join <strong>{inst['name'] if inst else 'ChurnSense'}</strong> as a staff member in the <strong>{hod['department']}</strong> department.</p>
<div style="text-align:center;margin:30px 0;">
<a href="{invite_url}" style="background:linear-gradient(135deg,#6366f1,#4f46e5);color:white;padding:14px 28px;border-radius:8px;text-decoration:none;font-weight:600;display:inline-block;">✓ Complete Registration</a>
</div>
<p style="color:#94a3b8;font-size:13px;">This link expires in <strong>72 hours</strong>.</p>
<p style="color:#94a3b8;font-size:13px;">Your pre-assigned access code: <code style="background:#111c33;padding:4px 8px;border-radius:4px;color:#a5b4fc;">{gen_code}</code></p>
<hr style="border:none;border-top:1px solid rgba(148,163,184,.2);margin:24px 0;">
<p style="color:#64748b;font-size:11px;">If the button doesn't work, copy this link:<br><code style="background:#111c33;padding:6px;border-radius:4px;color:#94a3b8;font-size:11px;word-break:break-all;">{invite_url}</code></p>
</div></body></html>"""
        email_sent = es.send_email(email, subject, text_body, html_body)
    except Exception as e:
        email_error = str(e)
        log.warning(f"Email send failed for {email}: {e}")
    
    # Always show copy-link as backup
    flash(f'invite_created::{token}::{email_sent}', 'success')
    return redirect(url_for('my_staff'))


@app.route('/my-staff/invite/<int:inv_id>/resend', methods=['POST'])
@login_required
def my_staff_invite_resend(inv_id):
    """Resend an existing invitation (extend expiry + resend email)."""
    from datetime import datetime, timedelta
    role = session.get('role')
    uid  = session.get('user_id')
    iid  = session.get('institution_id')
    
    if role != 'dept_head':
        return redirect(url_for('dashboard'))
    
    inv = query("SELECT * FROM invitations WHERE id=%s AND invited_by=%s AND used=0",
                (inv_id, uid), one=True)
    if not inv:
        flash('Invitation not found or already used.', 'error')
        return redirect(url_for('my_staff'))
    
    # Extend expiry
    new_expires = datetime.now() + timedelta(hours=72)
    execute("UPDATE invitations SET expires_at=%s WHERE id=%s", (new_expires, inv_id))
    
    flash(f'invite_resent::{inv["token"]}', 'success')
    return redirect(url_for('my_staff'))


@app.route('/my-staff/invite/<int:inv_id>/revoke', methods=['POST'])
@login_required
def my_staff_invite_revoke(inv_id):
    """Cancel a pending invitation."""
    role = session.get('role')
    uid  = session.get('user_id')
    
    if role != 'dept_head':
        return redirect(url_for('dashboard'))
    
    execute("DELETE FROM invitations WHERE id=%s AND invited_by=%s AND used=0",
            (inv_id, uid))
    
    flash('Invitation revoked.', 'success')
    return redirect(url_for('my_staff'))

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
    el.append(Paragraph((r.get('notes') or '—').replace('\n','<br/>'), Body))
    el.append(Paragraph('Final Recommendation', Sec))
    el.append(Paragraph((r.get('recommendation') or '—').replace('\n','<br/>'), Body))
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


if __name__ == '__main__':
    port  = int(os.environ.get('PORT', 5002))
    debug = os.environ.get('FLASK_DEBUG', 'true').lower() == 'true'
    log.info(f"ChurnSense starting on http://127.0.0.1:{port}")
    app.run(host='0.0.0.0', port=port, debug=debug)

@app.route('/manager/users')
@login_required
@role_required('institution_manager')
def manager_manage_users():
    """Institution Manager: manage HR Heads and Dept Heads in their institution."""
    iid = session.get('institution_id')
    
    users = query("""
        SELECT u.*, d.name as dept_name
        FROM users u
        LEFT JOIN departments d ON d.id = u.department_id
        WHERE u.institution_id = %s 
        AND u.role IN ('hr_head', 'dept_head')
        ORDER BY u.role DESC, u.full_name
    """, (iid,)) or []
    
    pending_invites = query("""
        SELECT i.*, u.full_name as inviter_name
        FROM invitations i
        LEFT JOIN users u ON u.id = i.invited_by
        WHERE i.institution_id = %s 
        AND i.used = 0
        AND i.role IN ('hr_head', 'dept_head')
        AND i.expires_at > NOW()
        ORDER BY i.id DESC
    """, (iid,)) or []
    
    stats = {
        'total': len(users),
        'active': sum(1 for u in users if u.get('status') == 'active'),
        'pending': sum(1 for u in users if u.get('status') == 'pending'),
        'hr_heads': sum(1 for u in users if u.get('role') == 'hr_head'),
        'dept_heads': sum(1 for u in users if u.get('role') == 'dept_head'),
        'pending_invites': len(pending_invites),
    }
    
    departments = query(
        "SELECT id, name, code FROM departments WHERE institution_id=%s AND is_active=1 ORDER BY name",
        (iid,)
    ) or []
    
    return render_template('manage_users_manager.html',
                         users=users,
                         pending_invites=pending_invites,
                         stats=stats,
                         departments=departments)



# ═══════════════════════════════════════════════════════════════════════


@app.route('/prediction-result/<int:assessment_id>')
@login_required
def prediction_result_page(assessment_id):
    """Comprehensive post-prediction result: staff answers + HoD ratings +
    ML result + routed officers. Visible to HoD/HR/manager/super_admin."""
    uid = session.get('user_id')
    iid = session.get('institution_id')
    role = session.get('role')
    if role not in ('dept_head', 'hr_officer', 'hr_head', 'institution_manager', 'super_admin'):
        flash('\u26d4 Permission denied', 'error')
        return redirect(url_for('dashboard'))

    assessment = safe_query("""
        SELECT a.*, u.full_name, u.email, u.department, u.employee_code,
               u.institution_id AS emp_inst_id
        FROM employee_self_assessments a
        JOIN users u ON u.id = a.user_id
        WHERE a.id = %s
    """, (assessment_id,), one=True, default=None)
    if not assessment:
        flash('Assessment not found', 'error')
        return redirect(url_for('dashboard'))

    mgr360 = safe_query("""
        SELECT * FROM manager_360_inputs
        WHERE assessment_id=%s ORDER BY id DESC LIMIT 1
    """, (assessment_id,), one=True, default={}) or {}

    pred = safe_query("""
        SELECT p.* FROM predictions p
        JOIN employee_self_assessments esa ON esa.prediction_id = p.id
        WHERE esa.id = %s LIMIT 1
    """, (assessment_id,), one=True, default={}) or {}

    # Parse the ML JSON for drivers / probability
    ml = {}
    try:
        raw = assessment.get('prediction_inputs_json')
        if raw:
            ml = _json_str.loads(raw) if isinstance(raw, str) else raw
    except Exception:
        ml = {}

    churn_pct = int(round(float(ml.get('churn_probability') or pred.get('probability') or 0) * 100))
    risk_level = ml.get('risk_level') or pred.get('risk_level') or 'medium'
    top_drivers = ml.get('top_drivers') or []

    # Build the 7-dimension comparison (staff vs HoD)
    dims = []
    for d in DIMENSION_MAP:
        staff_v = assessment.get(d['staff_col'])
        mgr_v = mgr360.get(d['mgr_col'])
        dims.append({
            'label': d['label'], 'icon': d['icon'],
            'staff': (round(float(staff_v), 1) if staff_v is not None else None),
            'mgr': (mgr_v if mgr_v is not None else None),
        })

    # Routed officers
    officers = safe_query("""
        SELECT wa.* FROM workflow_assignments wa
        WHERE wa.assessment_id=%s
        ORDER BY wa.id ASC
    """, (assessment_id,), default=[]) or []

    _features = (ml.get('features') if isinstance(ml, dict) else None) or {}
    return render_template('staff/prediction_result.html',
                           assessment=assessment, mgr360=mgr360, pred=pred,
                           churn_pct=churn_pct, risk_level=risk_level,
                           top_drivers=top_drivers, dims=dims, officers=officers,
                           features=_features, advice=pred.get('advice'),
                           manager_recommendation=mgr360.get('manager_recommendation'))
