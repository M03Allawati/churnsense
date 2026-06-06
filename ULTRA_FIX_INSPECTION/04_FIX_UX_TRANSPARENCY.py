"""
═══════════════════════════════════════════════════════════════════════
FIX 4: UX TRANSPARENCY & VALIDATION
═══════════════════════════════════════════════════════════════════════
Fixes:
  - Manager notes transparency notice (employee knows HR sees them)
  - Warning if performance ratings all defaults (3/5)
  - Grammar fixes (1 years → 1 year)
  - Validation: skills_gap_identified requires notes
  - Better empty state messages
"""
import os, shutil, re
from datetime import datetime

os.chdir("/Users/mohsinallawati/Documents/CHURN copy 3/web")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

print("="*70)
print("✨ FIX 4: UX Transparency & Validation")
print("="*70)

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Fix dh_review_detail.html — transparency notice
# ═══════════════════════════════════════════════════════════════════
print("\n[1/3] Adding transparency notice to dh_review_detail.html ...")

target = 'templates/staff/dh_review_detail.html'
if os.path.exists(target):
    shutil.copy(target, f'{target}.bak_inspect4_{TS}')
    
    with open(target) as f:
        content = f.read()
    
    # Find "Manager Notes" label and add a privacy notice below
    notes_label_pattern = re.compile(
        r"(<label[^>]*>Manager Notes[^<]*</label>)",
        re.IGNORECASE
    )
    
    if 'Visibility:' not in content and notes_label_pattern.search(content):
        content = notes_label_pattern.sub(
            r'\1\n          <div style="font-size:.7rem; opacity:.65; margin-bottom:.3rem; padding:.4rem .55rem; background:#3b82f615; border-left:2px solid #3b82f6; border-radius:4px;">🔍 <strong>Visibility:</strong> These notes are shared with HR for retention decisions. The employee will NOT see them directly.</div>',
            content,
            count=1
        )
        print("   ✓ Manager Notes transparency notice added")
    elif 'Visibility:' in content:
        print("   ⏭️  Transparency notice already present")
    else:
        print("   ⚠️ Manager Notes label not found")
    
    # Add validation: warn if all performance ratings are 3/5 (default)
    js_validation = '''
<script>
(function() {
  const reviewForm = document.getElementById('reviewForm');
  if (!reviewForm) return;
  
  const oldHandler = reviewForm.onsubmit;
  reviewForm.addEventListener('submit', function(e) {
    const prod = parseInt(reviewForm.elements['productivity_score']?.value || 3);
    const team = parseInt(reviewForm.elements['teamwork_score']?.value || 3);
    const init = parseInt(reviewForm.elements['initiative_score']?.value || 3);
    const perfRating = parseInt(reviewForm.elements['performance_rating']?.value || 3);
    
    if (prod === 3 && team === 3 && init === 3 && perfRating === 3) {
      if (!confirm('⚠️ All performance ratings are at default (3/5).\\n\\nAre you sure you want to submit a "Meets Expectations" review without any custom ratings?\\n\\nClick OK to submit anyway, or Cancel to review.')) {
        e.preventDefault();
        e.stopImmediatePropagation();
        return false;
      }
    }
  }, true);
})();
</script>
'''
    
    if 'All performance ratings are at default' not in content:
        # Insert before {% endblock %}
        content = content.replace('{% endblock %}', js_validation + '\n{% endblock %}', 1)
        print("   ✓ Performance defaults warning added")
    
    with open(target, 'w') as f:
        f.write(content)
else:
    print(f"   ⚠️ {target} not found")

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Fix mgr360_form.html — skills_gap validation + grammar
# ═══════════════════════════════════════════════════════════════════
print("\n[2/3] Fixing mgr360_form.html validation ...")

target = 'templates/staff/mgr360_form.html'
if os.path.exists(target):
    shutil.copy(target, f'{target}.bak_inspect4_{TS}')
    
    with open(target) as f:
        content = f.read()
    
    # Grammar fix: years
    content = re.sub(
        r"(\{\{\s*emp\.years_at_company[^}]*\}\})\s*years",
        r"\1 year{{ 's' if (emp.years_at_company or 0) != 1 else '' }}",
        content
    )
    
    # Validation: skills_gap requires notes
    js_validation = '''
<script>
(function() {
  const form = document.getElementById('mgr360Form');
  if (!form) return;
  
  form.addEventListener('submit', function(e) {
    const skillsGapCheck = document.getElementById('skillsGapCheck');
    const skillsGapNotes = form.elements['skills_gap_notes'];
    
    if (skillsGapCheck && skillsGapCheck.checked) {
      const notes = (skillsGapNotes?.value || '').trim();
      if (notes.length < 5) {
        alert('⚠️ You marked "Skills gap identified" but did not provide details.\\n\\nPlease describe what skills need development.');
        e.preventDefault();
        e.stopImmediatePropagation();
        skillsGapNotes?.focus();
        return false;
      }
    }
    
    // Validation: visible disengagement requires recommendation NOT to be "retain_priority"
    const disengageCheck = form.elements['visible_disengagement'];
    const recommendation = form.elements['manager_recommendation'];
    
    if (disengageCheck && disengageCheck.checked) {
      const selectedRec = form.querySelector('input[name="manager_recommendation"]:checked')?.value;
      if (selectedRec === 'retain_priority') {
        if (!confirm('⚠️ Logical inconsistency:\\n\\nYou marked "Visible disengagement" but recommend "Retain - Priority"?\\n\\nThese seem contradictory. Continue anyway?')) {
          e.preventDefault();
          e.stopImmediatePropagation();
          return false;
        }
      }
    }
  }, true);
})();
</script>
'''
    
    if 'Skills gap identified" but did not provide details' not in content:
        content = content.replace('{% endblock %}', js_validation + '\n{% endblock %}', 1)
        print("   ✓ Validation rules added (skills gap + disengagement)")
    
    # Add clear "HR-only" hint to confidential notes
    confidential_pattern = re.compile(
        r"(<label[^>]*>Confidential Notes[^<]*</label>)",
        re.IGNORECASE
    )
    if confidential_pattern.search(content) and 'employee cannot see' not in content.lower():
        content = confidential_pattern.sub(
            r'\1\n      <div style="font-size:.7rem; opacity:.65; margin-bottom:.3rem;">🔐 <strong>Privacy:</strong> Only HR roles can read. Employee cannot see.</div>',
            content,
            count=1
        )
        print("   ✓ Confidential notes privacy hint added")
    
    with open(target, 'w') as f:
        f.write(content)
else:
    print(f"   ⚠️ {target} not found")

# ═══════════════════════════════════════════════════════════════════
# STEP 3: Fix my_assessment.html — confirm submission notice
# ═══════════════════════════════════════════════════════════════════
print("\n[3/3] Adding submission privacy notice to my_assessment.html ...")

target = 'templates/staff/my_assessment.html'
if os.path.exists(target):
    shutil.copy(target, f'{target}.bak_inspect4_{TS}')
    
    with open(target) as f:
        content = f.read()
    
    if 'submission visibility' not in content.lower():
        # Add notice in the form intro
        intro_notice = '''
<div style="background:#22c55e15; border:1px solid #22c55e40; border-radius:8px; padding:.7rem 1rem; margin-bottom:1rem; font-size:.78rem;">
  🔒 <strong>Submission visibility:</strong> Your individual responses are visible only to your direct manager and HR. Aggregate data is anonymized. Open feedback may be summarized but never shared verbatim with peers.
</div>
'''
        # Insert just before the form
        form_start = content.find('<form id="assessmentForm"')
        if form_start > 0:
            content = content[:form_start] + intro_notice + '\n' + content[form_start:]
            print("   ✓ Submission privacy notice added")
    else:
        print("   ⏭️  Privacy notice already present")
    
    with open(target, 'w') as f:
        f.write(content)
else:
    print(f"   ⚠️ {target} not found")

print("\n" + "="*70)
print("✅ FIX 4 COMPLETE")
print("="*70)
print(f"""
📊 UX Improvements:
   ✓ Manager Notes: "🔍 Visibility: HR sees, not employee"
   ✓ Performance defaults warning (if all 3/5)
   ✓ Skills gap validation (requires notes)
   ✓ Disengagement vs retain_priority logical check
   ✓ Confidential notes: "🔐 Privacy: HR only"
   ✓ Self-assessment: privacy notice
   ✓ Grammar fixes

📦 Backups created (timestamp: {TS}):
   • dh_review_detail.html.bak_inspect4_{TS}
   • mgr360_form.html.bak_inspect4_{TS}
   • my_assessment.html.bak_inspect4_{TS}

➡️  Next: 05_FIX_REALISTIC_SEED.py
""")
