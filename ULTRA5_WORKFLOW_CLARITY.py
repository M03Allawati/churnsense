"""
🎯 ULTRA 5 — Wizard Order Clarity + Workflow Diagrams
========================================================
Solves:
  Problem #4: Wizard Step 4 order confusing
  Problem #5: Predict vs Review unclear distinction
  Problem #8: No workflow diagrams

Adds:
  1. Clear step labels with sub-headings ("What you'll do here")
  2. Visual workflow diagram on /reviews/new
  3. Tooltip explaining each rating category
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
TEMPLATES_DIR = SCRIPT_DIR / "templates"

print("="*72)
print("  🎯 ULTRA 5 — Workflow Clarity")
print("="*72 + "\n")

# ═══════════════════════════════════════════════════════════════
# 1. Add workflow diagram to review_new.html
# ═══════════════════════════════════════════════════════════════
print("🔨 1. Workflow diagram on review_new.html ...\n")

REVIEW_NEW = TEMPLATES_DIR / "review_new.html"
if REVIEW_NEW.exists():
    shutil.copy(REVIEW_NEW, REVIEW_NEW.with_suffix('.html.bak_ultra5'))
    with open(REVIEW_NEW, 'r') as f:
        html = f.read()

    workflow_diagram = '''
<!-- ULTRA 5: Visual workflow diagram -->
{% if not form.get('employee_profile_id') %}
<div class="card" style="background:linear-gradient(135deg,rgba(202,138,4,0.06),rgba(245,158,11,0.04));border-left:3px solid #ca8a04;margin-bottom:1rem;">
  <div class="card-title" style="color:#fcd34d;">📋 How the Dual-Rating Workflow Works</div>
  <div class="workflow-diagram">
    <div class="wf-step">
      <div class="wf-num">1</div>
      <div class="wf-content">
        <div class="wf-title">You create</div>
        <div class="wf-desc">Pick employee + supervisor + cycle</div>
      </div>
    </div>
    <div class="wf-arrow">→</div>
    <div class="wf-step">
      <div class="wf-num" style="background:#3b82f6;">2</div>
      <div class="wf-content">
        <div class="wf-title">Employee self-rates</div>
        <div class="wf-desc">Fills Self column → locks on submit</div>
      </div>
    </div>
    <div class="wf-arrow">→</div>
    <div class="wf-step">
      <div class="wf-num" style="background:#7c3aed;">3</div>
      <div class="wf-content">
        <div class="wf-title">Supervisor rates</div>
        <div class="wf-desc">Sees Self for reference + rates independently</div>
      </div>
    </div>
    <div class="wf-arrow">→</div>
    <div class="wf-step">
      <div class="wf-num" style="background:#16a34a;">4</div>
      <div class="wf-content">
        <div class="wf-title">System finalizes</div>
        <div class="wf-desc">Final = Self×30% + Sup×70% + Discrepancy flag</div>
      </div>
    </div>
  </div>
</div>
{% endif %}

<style>
.workflow-diagram {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  margin-top: 0.8rem;
  flex-wrap: wrap;
  justify-content: center;
}
.wf-step {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.8rem;
  background: var(--s1);
  border: 1px solid var(--bd);
  border-radius: 8px;
  min-width: 140px;
  flex: 1;
  max-width: 200px;
}
.wf-num {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #ca8a04;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 0.85rem;
  flex-shrink: 0;
}
.wf-content { flex: 1; min-width: 0; }
.wf-title { font-size: 0.78rem; font-weight: 600; color: var(--text); }
.wf-desc { font-size: 0.65rem; color: var(--mut); margin-top: 0.1rem; line-height: 1.3; }
.wf-arrow {
  color: var(--mut);
  font-size: 1.4rem;
  font-weight: 700;
}
@media (max-width: 768px) {
  .workflow-diagram { flex-direction: column; }
  .wf-step { width: 100%; max-width: 100%; }
  .wf-arrow { transform: rotate(90deg); }
}
</style>
'''

    if 'workflow-diagram' not in html:
        # Inject after {% block content %}
        block_pat = re.search(r"\{%\s*block\s+content\s*%\}", html)
        if block_pat:
            insert_pos = block_pat.end()
            # Also find the first {% if error %} or first <div class="card"> to inject before
            first_card = html.find('<div class="card">', insert_pos)
            if first_card > 0:
                html = html[:first_card] + workflow_diagram + '\n' + html[first_card:]
            else:
                html = html[:insert_pos] + '\n' + workflow_diagram + html[insert_pos:]
            with open(REVIEW_NEW, 'w') as f:
                f.write(html)
            print("  ✅ Workflow diagram added to /reviews/new")

# ═══════════════════════════════════════════════════════════════
# 2. Add step subheadings to wizard (index.html)
# ═══════════════════════════════════════════════════════════════
print("\n🔨 2. Adding clear sub-headings to wizard steps ...\n")

INDEX_HTML = TEMPLATES_DIR / "index.html"
if INDEX_HTML.exists():
    shutil.copy(INDEX_HTML, INDEX_HTML.with_suffix('.html.bak_ultra5'))
    with open(INDEX_HTML, 'r') as f:
        html = f.read()

    # Find step headings and add explanatory subtext
    # The wizard has step titles like <h3>Step 1: Mode</h3>
    # Add a small description right under each

    step_descriptions = {
        'Step 1': 'Choose how to identify the employee',
        'Step 2': 'Their basic profile information',
        'Step 3': 'Daily workload + engagement metrics — main ML signals',
        'Step 4': 'Optional academic performance rubric (4 weighted categories)',
        'Step 5': 'Upload evidence files + submit for analysis',
    }

    changes = 0
    for step_label, desc in step_descriptions.items():
        # Find <h*>Step X: ... </h*> and add a small subtitle after it
        pattern = re.compile(
            r'(<h\d[^>]*>\s*' + re.escape(step_label) + r'[^<]*</h\d>)',
            re.IGNORECASE
        )
        match = pattern.search(html)
        if match and f'data-step-{step_label.lower().replace(" ", "-")}-desc' not in html:
            subtitle = (
                f'\n  <p class="step-desc" data-step-{step_label.lower().replace(" ", "-")}-desc '
                f'style="font-size:0.78rem;color:var(--mut);margin:0 0 0.7rem 0;font-style:italic;">'
                f'💡 {desc}</p>'
            )
            html = html.replace(match.group(0), match.group(0) + subtitle, 1)
            changes += 1

    if changes > 0:
        with open(INDEX_HTML, 'w') as f:
            f.write(html)
        print(f"  ✅ Added subheadings to {changes} wizard steps")
    else:
        print("  ℹ️  No step headings found or already updated")

# ═══════════════════════════════════════════════════════════════
# 3. Help tooltips for performance categories
# ═══════════════════════════════════════════════════════════════
print("\n🔨 3. Adding category help tooltips ...\n")

with open(INDEX_HTML, 'r') as f:
    html = f.read()

# Add a help banner explaining Performance categories
help_banner = '''
<!-- ULTRA 5: Performance category help -->
<div class="perf-help" style="background:rgba(59,130,246,0.06);border:1px solid rgba(59,130,246,0.2);border-radius:8px;padding:0.8rem 1rem;margin-bottom:0.9rem;font-size:0.78rem;color:var(--mut);line-height:1.5;">
  <strong style="color:#93c5fd;">💡 About these categories:</strong>
  These are the 4 weighted performance categories used in academic appraisal (matching the Omani college rubric). <strong>Optional</strong> — leave any category empty if it doesn't apply to this role. Composite score auto-calculates from filled categories with renormalized weights.
</div>
'''

# Find the start of performance section (Step 4)
# Use a marker that's specific to the performance section
markers = [
    '📚 Teaching',
    '🔬 Research',
    'Performance Evaluation',
    'class="perf-cat"',
]
for marker in markers:
    pos = html.find(marker)
    if pos > 0 and 'perf-help' not in html:
        # Walk back to find the parent step container
        section_start = html.rfind('<details', 0, pos)
        if section_start < 0:
            section_start = html.rfind('<div class="step-content"', 0, pos)
        if section_start < 0:
            section_start = pos
        # Inject before the section
        html = html[:section_start] + help_banner + '\n' + html[section_start:]
        with open(INDEX_HTML, 'w') as f:
            f.write(html)
        print(f"  ✅ Performance help banner added (anchor: {marker})")
        break
else:
    print("  ℹ️  Could not find performance section anchor")

print("\n" + "="*72)
print("  ✅ ULTRA 5 COMPLETE!")
print("="*72)
