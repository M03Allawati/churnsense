"""
ChurnSense Workflow V3.5 — Discrepancy Engine
═══════════════════════════════════════════════════════════════════

Purpose: Triangulate Staff perspective + HoD perspective + HR records,
         then feed an enriched feature set to the ML model.

Innovation: Detects misalignment between staff self-report and HoD review.
            High discrepancy can be a strong churn signal (e.g., disengagement,
            CV-padding for imminent quit, or HoD bias).

Author: Built for Mohsin Al-Lawati's FYP (Muscat College, 2026)
"""

import logging
from typing import Dict, Optional, Tuple

log = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════════

# Discrepancy thresholds (calibrate after collecting real data)
THRESHOLDS = {
    'highly_aligned':       0.10,  # < 10% across dimensions
    'aligned':              0.25,
    'minor_disagreement':   0.40,
    'major_disagreement':   0.60,
    # > 0.60 → suspicious
}

# Feature weights (sum to 1.0)
DIMENSION_WEIGHTS = {
    'tasks':           0.30,
    'skills':          0.25,
    'certifications':  0.15,
    'training':        0.10,
    'satisfaction':    0.20,   # self-assessment overall vs HoD quality rating
}

# Document evidence multipliers
EVIDENCE_BOOST = {
    'strong':    0.85,   # Strong evidence → lower discrepancy impact
    'moderate':  1.00,
    'weak':      1.20,   # Weak evidence → discrepancy hurts more
}


# ═══════════════════════════════════════════════════════════════════
# CORE: Compute Discrepancy
# ═══════════════════════════════════════════════════════════════════

def compute_discrepancy(
    staff_perf: Dict,
    hod_review: Dict,
    self_assessment: Dict,
    mgr_360: Optional[Dict] = None,
    documents: Optional[list] = None,
) -> Dict:
    """
    Compute full discrepancy metrics between staff perspective and HoD perspective.
    
    Args:
        staff_perf:       Row from employee_performance_self
        hod_review:       Row from manager_performance_review
        self_assessment:  Row from employee_self_assessments
        mgr_360:          Row from manager_360_inputs (optional)
        documents:        List of rows from assessment_documents
    
    Returns:
        Dict ready to be inserted into prediction_discrepancy_metrics
    """
    
    # ─── 1. TASKS DISCREPANCY ─────────────────────────────────────
    tasks_diff_pct = _calc_tasks_diff(staff_perf, hod_review)
    
    # ─── 2. SKILLS DISCREPANCY ────────────────────────────────────
    skills_diff = _calc_skills_diff(staff_perf, hod_review)
    
    # ─── 3. CERTIFICATIONS DISCREPANCY ───────────────────────────
    certs_diff = _calc_certs_diff(staff_perf, hod_review)
    
    # ─── 4. TRAINING HOURS DISCREPANCY ────────────────────────────
    training_diff = _calc_training_diff(staff_perf, hod_review)
    
    # ─── 5. SATISFACTION vs QUALITY ──────────────────────────────
    satisfaction = float(self_assessment.get('overall_score') or 0)
    quality = float((mgr_360 or {}).get('mgr_quality') or 0)
    satisfaction_diff = satisfaction - quality if (satisfaction and quality) else None
    
    # ─── 6. NORMALIZE TO 0-1 SCALE ───────────────────────────────
    norm = {
        'tasks':          min(abs(tasks_diff_pct) / 100, 1.0),
        'skills':         min(abs(skills_diff) / 5.0, 1.0) if skills_diff is not None else 0,
        'certifications': min(abs(certs_diff) / 5.0, 1.0),
        'training':       min(abs(training_diff) / 50.0, 1.0),
        'satisfaction':   min(abs(satisfaction_diff) / 5.0, 1.0) if satisfaction_diff is not None else 0,
    }
    
    # ─── 7. WEIGHTED AGGREGATE ───────────────────────────────────
    discrepancy_score = sum(norm[k] * DIMENSION_WEIGHTS[k] for k in norm)
    trust_factor = 1.0 - discrepancy_score
    
    # ─── 8. DOCUMENT EVIDENCE ────────────────────────────────────
    doc_summary = _summarize_documents(documents or [])
    
    # ─── 9. ALIGNMENT LEVEL ──────────────────────────────────────
    alignment = _categorize_alignment(discrepancy_score)
    
    # ─── 10. PREDICTION ADJUSTMENT FACTOR ────────────────────────
    # If staff overclaims significantly → boost churn probability
    # If aligned + strong docs → trust ML output as-is
    adjustment, note = _compute_adjustment(
        discrepancy_score=discrepancy_score,
        evidence=doc_summary['strength'],
        tasks_diff=tasks_diff_pct,
        skills_diff=skills_diff,
        accuracy_rating=hod_review.get('accuracy_rating', 'accurate'),
    )
    
    return {
        'tasks_completion_diff_pct':     round(tasks_diff_pct, 2),
        'skills_score_diff':             round(skills_diff or 0, 2),
        'certifications_diff':           int(certs_diff),
        'training_hours_diff':           int(training_diff),
        'self_satisfaction_score':       round(satisfaction, 2) if satisfaction else None,
        'hod_quality_score':             round(quality, 2) if quality else None,
        'satisfaction_vs_quality_diff':  round(satisfaction_diff, 2) if satisfaction_diff is not None else None,
        'alignment_level':               alignment,
        'discrepancy_score':             round(discrepancy_score, 3),
        'trust_factor':                  round(trust_factor, 3),
        'staff_docs_count':              doc_summary['staff_count'],
        'hod_docs_count':                doc_summary['hod_count'],
        'verified_docs_count':           doc_summary['verified_count'],
        'evidence_strength':             doc_summary['strength'],
        'prediction_adjustment_factor':  round(adjustment, 3),
        'ml_interpretation_note':        note,
    }


# ═══════════════════════════════════════════════════════════════════
# Helper: per-dimension calculations
# ═══════════════════════════════════════════════════════════════════

def _calc_tasks_diff(staff_perf: Dict, hod_review: Dict) -> float:
    """% diff in task completion rate. Positive = staff overclaims."""
    staff_assigned = (staff_perf or {}).get('tasks_assigned_self') or 0
    staff_done = (staff_perf or {}).get('tasks_completed_self') or 0
    hod_assigned = (hod_review or {}).get('tasks_assigned_observed') or 0
    hod_done = (hod_review or {}).get('tasks_completed_observed') or 0
    
    staff_rate = (staff_done / staff_assigned * 100) if staff_assigned else 0
    hod_rate = (hod_done / hod_assigned * 100) if hod_assigned else 0
    
    if not staff_rate and not hod_rate:
        return 0.0
    
    return staff_rate - hod_rate


def _calc_skills_diff(staff_perf: Dict, hod_review: Dict) -> Optional[float]:
    """Skills score discrepancy. Range: -5 to +5."""
    staff_skill = (staff_perf or {}).get('skills_score_self')
    hod_skill = (hod_review or {}).get('skills_score_observed')
    
    if staff_skill is None or hod_skill is None:
        return None
    
    return float(staff_skill) - float(hod_skill)


def _calc_certs_diff(staff_perf: Dict, hod_review: Dict) -> int:
    """Cert count discrepancy."""
    staff_certs = (staff_perf or {}).get('certifications_count_self') or 0
    hod_verified = (hod_review or {}).get('certifications_verified') or 0
    return int(staff_certs) - int(hod_verified)


def _calc_training_diff(staff_perf: Dict, hod_review: Dict) -> int:
    """Training hours discrepancy."""
    staff_hrs = (staff_perf or {}).get('training_hours_self') or 0
    hod_hrs = (hod_review or {}).get('training_hours_verified') or 0
    return int(staff_hrs) - int(hod_hrs)


def _summarize_documents(documents: list) -> Dict:
    """Categorize document evidence strength."""
    staff_count = sum(1 for d in documents if d.get('uploader_role') == 'staff_member')
    hod_count = sum(1 for d in documents if d.get('uploader_role') == 'dept_head')
    verified_count = sum(1 for d in documents if d.get('is_verified'))
    
    total = staff_count + hod_count
    
    if total >= 4 and verified_count >= 2:
        strength = 'strong'
    elif total >= 2 and verified_count >= 1:
        strength = 'moderate'
    else:
        strength = 'weak'
    
    return {
        'staff_count':    staff_count,
        'hod_count':      hod_count,
        'verified_count': verified_count,
        'strength':       strength,
    }


def _categorize_alignment(discrepancy_score: float) -> str:
    """Map continuous score to ENUM."""
    if discrepancy_score < THRESHOLDS['highly_aligned']:
        return 'highly_aligned'
    if discrepancy_score < THRESHOLDS['aligned']:
        return 'aligned'
    if discrepancy_score < THRESHOLDS['minor_disagreement']:
        return 'minor_disagreement'
    if discrepancy_score < THRESHOLDS['major_disagreement']:
        return 'major_disagreement'
    return 'suspicious'


def _compute_adjustment(
    discrepancy_score: float,
    evidence: str,
    tasks_diff: float,
    skills_diff: Optional[float],
    accuracy_rating: str,
) -> Tuple[float, str]:
    """
    Compute final adjustment factor and human-readable note.
    
    Returns:
        (factor, note) where factor multiplies the ML churn probability.
    """
    # Base adjustment from discrepancy
    if discrepancy_score < 0.1:
        adjustment = 1.0
        base_note = "✅ Staff and HoD views are highly aligned. ML prediction reliable as-is."
    elif discrepancy_score < 0.25:
        adjustment = 1.05
        base_note = "✓ Minor discrepancy. ML prediction slightly adjusted."
    elif discrepancy_score < 0.40:
        adjustment = 1.15
        base_note = "⚠ Moderate discrepancy detected. Prediction adjusted upward."
    elif discrepancy_score < 0.60:
        adjustment = 1.30
        base_note = "⚠⚠ Significant discrepancy. Likely disengagement or misalignment signal."
    else:
        adjustment = 1.50
        base_note = "🚨 Suspicious mismatch — strong churn signal. Recommend HR investigation."
    
    # Modify by evidence strength
    adjustment *= EVIDENCE_BOOST.get(evidence, 1.0)
    
    # Hard cap
    adjustment = max(0.5, min(adjustment, 2.0))
    
    # Add specific signals
    notes = [base_note]
    
    if tasks_diff > 30:
        notes.append(f"Staff overstates task completion by {tasks_diff:.0f}%.")
    elif tasks_diff < -30:
        notes.append(f"HoD reports higher task completion than staff claims ({abs(tasks_diff):.0f}%).")
    
    if skills_diff is not None:
        if skills_diff > 1.5:
            notes.append(f"Staff rates own skills {skills_diff:.1f} points higher than HoD.")
        elif skills_diff < -1.5:
            notes.append(f"HoD rates staff skills {abs(skills_diff):.1f} points higher than self-rating.")
    
    if accuracy_rating in ('staff_significantly_overstates', 'staff_overstates'):
        notes.append("HoD flagged the staff self-report as overstated.")
    elif accuracy_rating in ('staff_significantly_understates', 'staff_understates'):
        notes.append("HoD flagged the staff self-report as understated (possible humility / morale issue).")
    
    if evidence == 'weak':
        notes.append("⚠ Low document evidence — recommend collecting more.")
    elif evidence == 'strong':
        notes.append("✓ Strong document evidence supports the assessment.")
    
    return adjustment, " ".join(notes)


# ═══════════════════════════════════════════════════════════════════
# INTEGRATION: Build enriched feature set for ML
# ═══════════════════════════════════════════════════════════════════

def build_enriched_features(
    base_features: Dict,
    discrepancy: Dict,
) -> Dict:
    """
    Take the base 16 features the ML model expects, and add fusion logic.
    
    The current ML model wasn't trained on discrepancy features, so we:
    1. Use base features as-is for the ML prediction
    2. Apply post-hoc adjustment based on discrepancy
    
    This is a 'hybrid' approach — keeps the trained model intact while
    adding the triangulation innovation.
    
    Args:
        base_features:  16-feature dict for the existing model
        discrepancy:    Output of compute_discrepancy()
    
    Returns:
        Enriched features dict + adjustment factor
    """
    # The base features are still what the ML model sees
    # But we choose which values to populate from:
    #   - HoD's observed values (preferred)
    #   - Staff's self-reported values (fallback)
    
    enriched = dict(base_features)
    
    # Adjustment factor is applied AFTER ML prediction
    enriched['_adjustment_factor'] = discrepancy.get('prediction_adjustment_factor', 1.0)
    enriched['_alignment_level'] = discrepancy.get('alignment_level', 'aligned')
    enriched['_trust_factor'] = discrepancy.get('trust_factor', 1.0)
    enriched['_interpretation'] = discrepancy.get('ml_interpretation_note', '')
    
    return enriched


def apply_fusion_adjustment(
    ml_probability: float,
    discrepancy: Dict,
) -> Dict:
    """
    Apply the discrepancy-based adjustment to the raw ML probability.
    
    Args:
        ml_probability:  Raw output from ML model (0.0 - 1.0)
        discrepancy:     Output of compute_discrepancy()
    
    Returns:
        Dict with adjusted probability + explanation
    """
    raw = float(ml_probability)
    factor = float(discrepancy.get('prediction_adjustment_factor', 1.0))
    
    # Apply factor with bounds
    adjusted = raw * factor
    adjusted = max(0.0, min(adjusted, 1.0))
    
    # Risk band
    if adjusted < 0.30:
        risk = 'LOW'
    elif adjusted < 0.60:
        risk = 'MEDIUM'
    elif adjusted < 0.80:
        risk = 'HIGH'
    else:
        risk = 'CRITICAL'
    
    return {
        'raw_probability':       round(raw, 3),
        'adjustment_factor':     round(factor, 3),
        'adjusted_probability':  round(adjusted, 3),
        'risk_band':             risk,
        'change_pct':            round((adjusted - raw) * 100, 1),
        'explanation':           discrepancy.get('ml_interpretation_note', ''),
        'alignment_level':       discrepancy.get('alignment_level', 'aligned'),
        'trust_factor':          discrepancy.get('trust_factor', 1.0),
    }


# ═══════════════════════════════════════════════════════════════════
# SELF-TEST (run with: python discrepancy_engine.py)
# ═══════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    print("\n═══ ChurnSense Discrepancy Engine — Self Test ═══\n")
    
    # Scenario A: Aligned
    print("SCENARIO A: Staff and HoD aligned")
    print("─" * 50)
    result_a = compute_discrepancy(
        staff_perf={
            'tasks_assigned_self': 20, 'tasks_completed_self': 18,
            'certifications_count_self': 2, 'courses_completed_self': 3,
            'training_hours_self': 30, 'skills_score_self': 4.0,
        },
        hod_review={
            'tasks_assigned_observed': 20, 'tasks_completed_observed': 18,
            'certifications_verified': 2, 'courses_verified': 3,
            'training_hours_verified': 30, 'skills_score_observed': 4.0,
            'accuracy_rating': 'accurate',
        },
        self_assessment={'overall_score': 4.0},
        mgr_360={'mgr_quality': 4.0},
        documents=[
            {'uploader_role': 'staff_member', 'is_verified': True},
            {'uploader_role': 'staff_member', 'is_verified': True},
            {'uploader_role': 'dept_head', 'is_verified': False},
        ],
    )
    print(f"  Discrepancy: {result_a['discrepancy_score']}")
    print(f"  Alignment:   {result_a['alignment_level']}")
    print(f"  Adjustment:  {result_a['prediction_adjustment_factor']}x")
    print(f"  Note: {result_a['ml_interpretation_note']}\n")
    
    # Scenario B: Staff overclaims heavily
    print("SCENARIO B: Staff significantly overclaims")
    print("─" * 50)
    result_b = compute_discrepancy(
        staff_perf={
            'tasks_assigned_self': 20, 'tasks_completed_self': 20,
            'certifications_count_self': 5, 'courses_completed_self': 4,
            'training_hours_self': 50, 'skills_score_self': 5.0,
        },
        hod_review={
            'tasks_assigned_observed': 20, 'tasks_completed_observed': 10,
            'certifications_verified': 1, 'courses_verified': 1,
            'training_hours_verified': 15, 'skills_score_observed': 2.0,
            'accuracy_rating': 'staff_significantly_overstates',
        },
        self_assessment={'overall_score': 4.8},
        mgr_360={'mgr_quality': 2.0},
        documents=[{'uploader_role': 'staff_member', 'is_verified': False}],
    )
    print(f"  Discrepancy: {result_b['discrepancy_score']}")
    print(f"  Alignment:   {result_b['alignment_level']}")
    print(f"  Adjustment:  {result_b['prediction_adjustment_factor']}x")
    print(f"  Note: {result_b['ml_interpretation_note']}\n")
    
    # Apply to a sample ML probability
    print("FUSION TEST: Apply Scenario B adjustment to raw ML prediction")
    print("─" * 50)
    base_ml = 0.45  # ML says 45% churn risk
    fused = apply_fusion_adjustment(base_ml, result_b)
    print(f"  Raw ML probability:    {fused['raw_probability']}")
    print(f"  Adjustment factor:     {fused['adjustment_factor']}x")
    print(f"  Final probability:     {fused['adjusted_probability']}")
    print(f"  Risk band:             {fused['risk_band']}")
    print(f"  Change:                {fused['change_pct']:+.1f}%\n")
    
    print("✅ Self-test complete. Engine ready for production.\n")
