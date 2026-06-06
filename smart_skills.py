"""
═══════════════════════════════════════════════════════════════════════
ChurnSense — Smart Skills Computation Engine

Computes:
  - Cert count, course count, training hours
  - Skills Score (1.0 - 5.0)
  
Logic:
  base = 2.5
  + cert_boost (max 1.5)
  + course_boost (max 1.5)
  + award_boost (max 1.0)
  + declared_boost (max 0.6 with 30% weight)
  × ai_confidence (0.5 → 1.0)
═══════════════════════════════════════════════════════════════════════
"""

import re


# Document type categorization
CERT_TYPES = {'certificate', 'professional_certificate'}
COURSE_TYPES = {'training', 'course', 'workshop', 'conference', 'training_course'}
AWARD_TYPES = {'award', 'recognition', 'employee_of', 'testimonial', 'peer_recognition'}

# Hours estimation from doc type
DEFAULT_HOURS_PER_TYPE = {
    'certificate': 20,
    'training': 15,
    'workshop': 8,
    'conference': 12,
    'course': 30,
}


def extract_hours_from_text(text):
    """Extract training hours from AI summary text."""
    if not text:
        return None
    
    patterns = [
        r'(\d+)\s*hours?',
        r'(\d+)\s*hrs',
        r'(\d+)h\s+',
        r'duration[:\s]+(\d+)',
    ]
    
    for p in patterns:
        m = re.search(p, text.lower())
        if m:
            try:
                hrs = int(m.group(1))
                if 1 <= hrs <= 200:
                    return hrs
            except (ValueError, IndexError):
                continue
    
    return None


def categorize_document(doc):
    """Return one of: cert, course, award, other."""
    doc_type = (doc.get('doc_type') or '').lower()
    detected = (doc.get('detected_type') or '').lower()
    
    # Prefer detected_type if AI was confident
    confidence = float(doc.get('ai_confidence') or 0)
    effective_type = detected if (confidence >= 0.5 and detected) else doc_type
    
    if any(t in effective_type for t in CERT_TYPES):
        return 'cert'
    if any(t in effective_type for t in COURSE_TYPES):
        return 'course'
    if any(t in effective_type for t in AWARD_TYPES):
        return 'award'
    return 'other'


def compute_skills_from_evidence(documents, declared_activities=None, manual_override=None):
    """
    Compute skills metrics from documents + declared activities.
    
    Args:
        documents: list of dicts with keys: doc_type, detected_type, ai_confidence, ai_summary
        declared_activities: list of dicts with keys: name, hours, type
        manual_override: dict with optional 'skills_score' to compare against
    
    Returns:
        {
            'certs': int,
            'courses': int,
            'training_hours': int,
            'skills_score': float (1.0-5.0),
            'breakdown': dict,
            'avg_confidence': float,
            'has_manual_override': bool,
            'override_warning': str or None,
            'sources': list
        }
    """
    if documents is None:
        documents = []
    if declared_activities is None:
        declared_activities = []
    
    certs = 0
    courses = 0
    awards = 0
    training_hours = 0
    confidences = []
    sources = []
    
    for doc in documents:
        # Skip rejected documents (passport, ID, etc.)
        detected = (doc.get('detected_type') or '').lower()
        REJECTED_TYPES = ['identification', 'personal_finance', 'medical', 'personal_other', 'image_unverified']
        if detected in REJECTED_TYPES:
            continue  # Don't count toward stats
        
        cat = categorize_document(doc)
        confidence = float(doc.get('ai_confidence') or 0.5)
        confidences.append(confidence)
        
        if cat == 'cert':
            certs += 1
            sources.append(f"📜 Cert: {doc.get('original_filename', 'unnamed')}")
        elif cat == 'course':
            courses += 1
            sources.append(f"🎓 Course: {doc.get('original_filename', 'unnamed')}")
        elif cat == 'award':
            awards += 1
            sources.append(f"🏆 Award: {doc.get('original_filename', 'unnamed')}")
        
        # Try to extract hours
        hrs = extract_hours_from_text(doc.get('ai_summary', ''))
        if not hrs:
            doc_type_for_hrs = (doc.get('doc_type') or '').lower()
            for key, default in DEFAULT_HOURS_PER_TYPE.items():
                if key in doc_type_for_hrs:
                    hrs = default
                    break
        
        if hrs and cat in ('cert', 'course'):
            training_hours += hrs
    
    # Add declared activities (30% weight)
    declared_courses = 0
    declared_hours = 0
    for act in declared_activities:
        act_type = (act.get('type') or '').lower()
        if 'cert' in act_type or 'course' in act_type or 'training' in act_type:
            declared_courses += 1
            hrs = int(act.get('hours') or 0)
            if hrs > 0:
                declared_hours += hrs
            sources.append(f"📝 Declared: {act.get('name', 'unnamed')}")
    
    # Hours total includes declared at 30% weight
    total_hours = training_hours + int(declared_hours * 0.3)
    
    # Calculate score
    has_any_evidence = (certs > 0) or (courses > 0) or (awards > 0) or (declared_courses > 0)
    
    if not has_any_evidence:
        # No evidence: return a neutral default (don't penalize)
        base_score = 3.0  # neutral default
        cert_boost = 0
        course_boost = 0
        award_boost = 0
        declared_boost = 0
        raw_score = base_score
    else:
        base_score = 2.5
        cert_boost = min(1.5, certs * 0.5)
        course_boost = min(1.5, courses * 0.4)
        award_boost = min(1.0, awards * 0.5)
        declared_boost = min(0.6, declared_courses * 0.15) * 0.3  # 30% weight
        raw_score = base_score + cert_boost + course_boost + award_boost + declared_boost
    
    # AI confidence multiplier (only when evidence exists)
    avg_confidence = sum(confidences) / len(confidences) if confidences else 1.0
    if has_any_evidence:
        confidence_mult = 0.7 + avg_confidence * 0.3  # 0.7 → 1.0 range (less harsh)
        skills_score = raw_score * confidence_mult
    else:
        confidence_mult = 1.0
        skills_score = raw_score  # 3.0 default
    skills_score = round(min(5.0, max(1.0, skills_score)), 1)
    
    breakdown = {
        'base': base_score,
        'cert_boost': round(cert_boost, 2),
        'course_boost': round(course_boost, 2),
        'award_boost': round(award_boost, 2),
        'declared_boost': round(declared_boost, 2),
        'confidence_mult': round(confidence_mult, 2),
        'raw': round(raw_score, 2),
        'final': skills_score,
    }
    
    # Override warning
    has_override = False
    override_warning = None
    if manual_override and manual_override.get('skills_score'):
        try:
            manual_val = float(manual_override['skills_score'])
            if abs(manual_val - skills_score) > 0.5:
                has_override = True
                if manual_val > skills_score:
                    override_warning = f"⚠️ Manual score ({manual_val}) is higher than computed ({skills_score}). HoD will review."
                else:
                    override_warning = f"ℹ️ Manual score ({manual_val}) is lower than computed ({skills_score})."
        except (ValueError, TypeError):
            pass
    
    return {
        'certs': certs + declared_courses if declared_courses else certs,
        'certs_verified': certs,
        'certs_declared': declared_courses,
        'courses': courses,
        'training_hours': total_hours,
        'awards': awards,
        'skills_score': skills_score,
        'breakdown': breakdown,
        'avg_confidence': round(avg_confidence, 2),
        'has_manual_override': has_override,
        'override_warning': override_warning,
        'sources': sources,
    }


# Self-test
if __name__ == "__main__":
    test_docs = [
        {'doc_type': 'certificate', 'detected_type': 'certificate', 'ai_confidence': 0.9, 'ai_summary': 'Python certificate 20 hours'},
        {'doc_type': 'training', 'detected_type': 'training', 'ai_confidence': 0.8, 'ai_summary': 'Advanced training course'},
    ]
    test_declared = [
        {'name': 'Coursera ML Course', 'type': 'course', 'hours': 30},
    ]
    
    result = compute_skills_from_evidence(test_docs, test_declared)
    print(f"Certs: {result['certs']}")
    print(f"Courses: {result['courses']}")
    print(f"Training Hours: {result['training_hours']}")
    print(f"Skills Score: {result['skills_score']} / 5")
    print(f"Breakdown: {result['breakdown']}")


# ── ENROLLMENT_TIERS_V4 START ──
# Status-based confidence tiers for declared activities (V4 Enrollments feature)
ENROLLMENT_CONFIDENCE = {
    "enrolled":          0.30,   # Currently registered, not started/finished
    "in_progress":       0.40,   # >50% progress
    "completed_no_cert": 0.50,   # Finished but no certificate
    "completed":         0.50,   # Existing default — finished activity
}
# HoD verification bonus (additive, capped at 0.85)
HOD_VERIFY_BONUS = 0.35
HOD_VERIFY_CAP   = 0.85


def get_activity_confidence(activity):
    """
    Compute confidence multiplier for a single declared activity row.
    activity: dict-like with keys: status, verified_by, verified_at
    Returns: float in [0.0, 0.85]
    """
    status = (activity.get("status") or "completed").lower()
    base = ENROLLMENT_CONFIDENCE.get(status, 0.50)
    if activity.get("verified_by") and activity.get("verified_at"):
        base = min(base + HOD_VERIFY_BONUS, HOD_VERIFY_CAP)
    return round(base, 2)


def compute_declared_boost(declared_activities):
    """
    Returns total declared boost contribution (capped) AND a breakdown list.
    Each activity contributes: 0.06 * confidence (so a verified completed activity
    contributes 0.06*0.85 = 0.051, while a fresh enrollment contributes 0.06*0.30 = 0.018).
    Total declared boost capped at 0.50.
    """
    if not declared_activities:
        return 0.0, []
    total = 0.0
    breakdown = []
    for a in declared_activities:
        conf = get_activity_confidence(a)
        contribution = 0.06 * conf
        total += contribution
        breakdown.append({
            "id": a.get("id"),
            "name": a.get("activity_name"),
            "status": a.get("status", "completed"),
            "confidence": conf,
            "contribution": round(contribution, 3),
            "verified": bool(a.get("verified_by") and a.get("verified_at")),
        })
    total = min(total, 0.50)
    return round(total, 2), breakdown
# ── ENROLLMENT_TIERS_V4 END ──

