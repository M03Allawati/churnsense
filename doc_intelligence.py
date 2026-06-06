"""
═══════════════════════════════════════════════════════════════════════
ChurnSense — Document Intelligence Engine

Reads uploaded documents and:
  - Extracts text content
  - Detects document type (certificate, training, performance, etc.)
  - Extracts metadata (date, issuer, recipient)
  - Provides confidence score
  - Validates: claimed_type vs detected_type

Supported formats:
  - PDF (PyPDF2)
  - DOCX (python-docx)
  - Plain text (.txt)
  - Images: PNG, JPG (placeholder - returns minimal info)
═══════════════════════════════════════════════════════════════════════
"""

import os, re
from datetime import datetime


# ─── Keyword dictionaries for classification ─────────────────
TYPE_KEYWORDS = {
    'certificate': [
        'certificate', 'certify', 'certifies', 'certification',
        'is hereby presented', 'awarded to', 'has successfully completed',
        'this certifies'
    ],
    'training': [
        'training', 'course', 'workshop', 'completion', 'module',
        'enrolled', 'attended', 'curriculum', 'syllabus', 'learner'
    ],
    'performance_review': [
        'performance review', 'annual review', 'evaluation', 'appraisal',
        'mid-year', 'rating', 'objectives met', 'kpi', 'goals achieved',
        'manager comments', 'reviewer'
    ],
    'award': [
        'award', 'recognition', 'achievement', 'honor', 'excellence',
        'employee of', 'outstanding', 'best performer'
    ],
    'project_report': [
        'project report', 'project completion', 'deliverable', 'milestone',
        'scope', 'timeline', 'project status'
    ],
    'kpi_report': [
        'kpi', 'metrics', 'sales report', 'productivity', 'targets',
        'achievements vs target', 'quota'
    ],
    'testimonial': [
        'testimonial', 'feedback from', 'client said', 'customer review',
        'satisfaction', 'recommendation'
    ],
    'conference': [
        'conference', 'symposium', 'speaker', 'presentation',
        'attended on behalf'
    ]
}

# ─── REJECT keywords (personal/irrelevant docs) ─────
REJECT_KEYWORDS = {
    'identification': [
        'passport', 'identification', 'national id', 'id card',
        'driver license', 'driving license', 'birth certificate',
        'civil id', 'residency permit', 'visa',
    ],
    'personal_finance': [
        'bank statement', 'salary slip', 'payslip', 'invoice',
        'receipt', 'tax return',
    ],
    'medical': [
        'medical report', 'prescription', 'lab results', 'x-ray',
        'medical certificate', 'doctor note',
    ],
    'personal_other': [
        'marriage certificate', 'divorce decree', 'lease agreement',
        'rental contract', 'utility bill',
    ],
}


def check_rejection(text):
    """
    Check if document is in REJECT categories (passport, ID, personal, etc.)
    Returns: (is_rejected, reject_type, matched_keywords)
    """
    if not text:
        return False, None, []
    
    text_lower = text.lower()
    
    for reject_type, keywords in REJECT_KEYWORDS.items():
        matched = []
        for kw in keywords:
            if kw.lower() in text_lower:
                matched.append(kw)
        
        if len(matched) >= 1:
            # Strong match: at least 1 reject keyword
            # Check if there's ALSO valid keywords - prefer reject if more matches
            return True, reject_type, matched
    
    return False, None, []



# Date patterns (English + common formats)
DATE_PATTERNS = [
    r'\b(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})\b',  # DD/MM/YYYY or MM/DD/YYYY
    r'\b(\d{4})[/-](\d{1,2})[/-](\d{1,2})\b',     # YYYY/MM/DD
    r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}\b',
    r'\b\d{1,2}\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b',
]


def extract_text_pdf(file_path):
    """Extract text from PDF."""
    try:
        import PyPDF2
        text = ""
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages[:5]:  # First 5 pages only
                text += (page.extract_text() or "") + "\n"
        return text
    except ImportError:
        return None
    except Exception as e:
        return None


def extract_text_docx(file_path):
    """Extract text from DOCX."""
    try:
        import docx
        doc = docx.Document(file_path)
        text = "\n".join(p.text for p in doc.paragraphs if p.text)
        # Also tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + " "
                text += "\n"
        return text
    except ImportError:
        return None
    except Exception as e:
        return None


def extract_text_txt(file_path):
    """Extract text from plain text file."""
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    except Exception:
        return None


def extract_text(file_path):
    """Extract text from any supported file type."""
    if not file_path or not os.path.exists(file_path):
        return None
    
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == '.pdf':
        return extract_text_pdf(file_path)
    elif ext == '.docx':
        return extract_text_docx(file_path)
    elif ext in ('.txt', '.md'):
        return extract_text_txt(file_path)
    elif ext in ('.png', '.jpg', '.jpeg'):
        # Image - we can't OCR without tesseract, return None
        return None
    else:
        return None


def classify_document(text):
    """
    Classify the document based on keyword matching.
    Returns: {'type': str, 'confidence': float, 'matched_keywords': list}
    """
    if not text:
        return {'type': 'unknown', 'confidence': 0.0, 'matched_keywords': []}
    
    text_lower = text.lower()
    
    scores = {}
    matched = {}
    
    for doc_type, keywords in TYPE_KEYWORDS.items():
        score = 0
        matches = []
        for kw in keywords:
            count = text_lower.count(kw.lower())
            if count > 0:
                score += count * (len(kw) ** 0.5)  # Longer keywords weighted more
                matches.append(kw)
        scores[doc_type] = score
        matched[doc_type] = matches
    
    # Find best match
    if not scores or max(scores.values()) == 0:
        return {'type': 'unknown', 'confidence': 0.0, 'matched_keywords': []}
    
    best_type = max(scores, key=scores.get)
    total_score = sum(scores.values())
    confidence = (scores[best_type] / total_score) if total_score > 0 else 0.0
    
    # Boost confidence if score is very high
    if scores[best_type] > 5:
        confidence = min(1.0, confidence * 1.2)
    
    return {
        'type': best_type,
        'confidence': round(confidence, 2),
        'matched_keywords': matched[best_type][:5]  # Top 5
    }


def extract_dates(text):
    """Extract dates from text."""
    if not text:
        return []
    
    dates_found = []
    for pattern in DATE_PATTERNS:
        matches = re.findall(pattern, text, re.IGNORECASE)
        dates_found.extend(matches)
    
    return dates_found[:5]  # Top 5


def extract_summary(text, max_chars=200):
    """Extract a brief summary (first non-trivial paragraph)."""
    if not text:
        return ""
    
    # Get first meaningful line
    lines = [l.strip() for l in text.split('\n') if len(l.strip()) > 30]
    if not lines:
        return text[:max_chars]
    
    return lines[0][:max_chars]


def analyze_document(file_path, claimed_type=None):
    """
    Full analysis pipeline.
    Returns:
    {
      'success': bool,
      'detected_type': str,
      'confidence': float,
      'claimed_type': str,
      'type_matches': bool,
      'dates': list,
      'summary': str,
      'matched_keywords': list,
      'text_length': int,
      'error': str (if any)
    }
    """
    result = {
        'success': False,
        'detected_type': 'unknown',
        'confidence': 0.0,
        'claimed_type': claimed_type,
        'type_matches': True,  # default True so we don't flag unnecessarily
        'dates': [],
        'summary': '',
        'matched_keywords': [],
        'text_length': 0,
        'error': None,
    }
    
    if not file_path or not os.path.exists(file_path):
        result['error'] = 'File not found'
        return result
    
    text = extract_text(file_path)
    if not text:
        ext = os.path.splitext(file_path)[1].lower()
        if ext in ('.png', '.jpg', '.jpeg'):
            result['summary'] = 'Image document - HoD will manually review'
            result['detected_type'] = 'image_unverified'
            result['confidence'] = 0.0
            result['type_matches'] = False
            result['success'] = True
            return result
        else:
            result['error'] = 'Could not extract text'
            result['detected_type'] = 'unknown'
            result['success'] = True
            return result
    
    result['text_length'] = len(text)
    
    # FIRST: Check if document is in REJECT categories (passport, ID, etc.)
    is_rejected, reject_type, reject_matches = check_rejection(text)
    if is_rejected:
        result['detected_type'] = reject_type
        result['confidence'] = 0.9  # High confidence it's NOT a valid skill doc
        result['type_matches'] = False
        result['rejected'] = True
        result['reject_reason'] = f"This appears to be a {reject_type.replace('_', ' ')} document, not a {claimed_type or 'skill evidence'}. Will NOT count toward Skills Score."
        result['matched_keywords'] = reject_matches
        result['summary'] = f"⚠️ Detected as {reject_type.replace('_', ' ')}: {', '.join(reject_matches[:3])}"
        result['dates'] = extract_dates(text)
        result['success'] = True
        return result
    
    # Classify (only if not rejected)
    cls = classify_document(text)
    result['detected_type'] = cls['type']
    result['confidence'] = cls['confidence']
    result['matched_keywords'] = cls['matched_keywords']
    
    # Compare with claimed type
    if claimed_type and cls['type'] != 'unknown':
        # Map claimed_type to our internal types
        claimed_lower = claimed_type.lower()
        result['type_matches'] = (
            claimed_lower == cls['type'].lower() or
            claimed_lower in cls['type'].lower() or
            cls['type'].lower() in claimed_lower
        )
    
    # Extract dates
    result['dates'] = extract_dates(text)
    
    # Summary
    result['summary'] = extract_summary(text)
    
    result['success'] = True
    return result


# ─── Self-test ─────────────────
if __name__ == "__main__":
    print("Document Intelligence Module")
    print("Test: analyzing a sample text...")
    
    sample = """
    This Certificate is hereby presented to John Doe
    for successfully completing the Python Advanced Training Course
    on January 15, 2026.
    """
    
    cls = classify_document(sample)
    print(f"Detected type: {cls['type']}")
    print(f"Confidence: {cls['confidence']}")
    print(f"Matched keywords: {cls['matched_keywords']}")
