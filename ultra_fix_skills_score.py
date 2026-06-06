#!/usr/bin/env python3
"""
ChurnSense V4.0 — ULTRA FIX: Skills Score Auto-Compute
=========================================================
Problem: Skills Score input is editable spinner (manual), should be auto like Certs/Courses/Train.hrs

Fix:
1. Find skills_score input in staff_performance.html
2. Replace with readonly + 🤖 badge + value pulled from /api/skills/compute/<id>
3. Add JS to update on doc upload/delete/declared activity changes
4. Show breakdown tooltip (base + cert_boost + course_boost + declared_boost)

Run: python3 ultra_fix_skills_score.py
"""

import os
import re
import shutil
import ast
import sys
from datetime import datetime

WEB_DIR = "/Users/mohsinallawati/Documents/CHURN copy 3/web"
TEMPLATE = os.path.join(WEB_DIR, "templates", "staff_performance.html")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
BACKUP = f"{TEMPLATE}.bak_skillsauto_{TS}"


def fail(msg):
    print(f"❌ {msg}")
    sys.exit(1)


def ok(msg):
    print(f"✅ {msg}")


def info(msg):
    print(f"ℹ️  {msg}")


# ────────────────────────────────────────────────────────────────
# Step 1: Safety checks
# ────────────────────────────────────────────────────────────────
if not os.path.exists(TEMPLATE):
    fail(f"Template not found: {TEMPLATE}")

shutil.copy2(TEMPLATE, BACKUP)
ok(f"Backup created: {os.path.basename(BACKUP)}")

with open(TEMPLATE, 'r', encoding='utf-8') as f:
    html = f.read()

original_size = len(html)
info(f"Template size: {original_size} chars")

# ────────────────────────────────────────────────────────────────
# Step 2: Locate the skills_score input block
# ────────────────────────────────────────────────────────────────
# Find any input with name="skills_score" or id="skills_score"
# Capture from the LABEL "SKILLS SCORE" through the closing </div> of its field group
patterns_to_try = [
    # Pattern A: typical form-field wrapper
    r'(<label[^>]*>\s*SKILLS\s*SCORE[^<]*</label>\s*<input[^>]*name=["\']skills_score["\'][^>]*/?>(?:\s*<[^>]+>[^<]*</[^>]+>)*)',
    # Pattern B: skills_score input by itself (with surrounding label sibling)
    r'(<input[^>]*(?:name|id)=["\']skills_score["\'][^>]*/?>)',
]

found_block = None
found_pattern_idx = None
for idx, pat in enumerate(patterns_to_try):
    m = re.search(pat, html, re.IGNORECASE | re.DOTALL)
    if m:
        found_block = m.group(0)
        found_pattern_idx = idx
        ok(f"Found skills_score block (pattern {idx})")
        break

if not found_block:
    # Fallback: search for any "skills_score" occurrences and report
    occurrences = [m.start() for m in re.finditer(r'skills_score', html)]
    if not occurrences:
        fail("No skills_score reference found in template. Check name/id attribute.")
    info(f"skills_score appears at offsets: {occurrences[:5]}")
    fail("Could not auto-locate input block. Run grep manually:\n"
         f"  grep -n 'skills_score' {TEMPLATE}")

print("\n--- Found block (original) ---")
print(found_block[:500])
print("--- end ---\n")

# ────────────────────────────────────────────────────────────────
# Step 3: Build the replacement — readonly + 🤖 + label
# ────────────────────────────────────────────────────────────────
# Use the SAME visual structure as Certs/Courses/Train.hrs so it looks consistent
replacement = '''<label class="form-label" style="display:flex;align-items:center;gap:6px;">
  SKILLS SCORE (1-5) <span title="Auto-computed from documents and declared activities">🤖</span>
</label>
<input type="text"
       id="skills_score"
       name="skills_score"
       value="3.0"
       readonly
       class="form-control auto-computed"
       style="background:rgba(34,197,94,.08);border-color:rgba(34,197,94,.35);color:#22c55e;font-weight:600;text-align:center;cursor:not-allowed;"
       data-auto="true"
       title="Auto-computed. Add certificates, training, or declared activities to increase this score.">
<small id="skills_score_breakdown" class="text-muted d-block mt-1" style="font-size:11px;color:#94a3b8;">
  Base 3.0 — no evidence yet
</small>'''

# ────────────────────────────────────────────────────────────────
# Step 4: Apply replacement
# ────────────────────────────────────────────────────────────────
new_html = html.replace(found_block, replacement, 1)

if new_html == html:
    fail("Replacement did not change file. Block matching issue.")

ok("Replaced skills_score block with auto-computed version")

# ────────────────────────────────────────────────────────────────
# Step 5: Inject JS to sync skills_score from API
# ────────────────────────────────────────────────────────────────
# Look for an existing <script> tag at end of body, or add one before </body>

js_injection = '''
<script>
/* ════════════════════════════════════════════════════════════════
   Skills Score Auto-Sync — ChurnSense V4.0
   Fetches /api/skills/compute/<assessment_id> and updates UI
   ════════════════════════════════════════════════════════════════ */
(function() {
  const ASSESSMENT_ID = {{ assessment.id if assessment else 'null' }};
  if (!ASSESSMENT_ID) return;

  async function syncSkillsScore() {
    try {
      const r = await fetch(`/api/skills/compute/${ASSESSMENT_ID}`, {
        credentials: 'same-origin',
        headers: { 'Accept': 'application/json' }
      });
      if (!r.ok) {
        console.warn('[SkillsAutoSync] HTTP', r.status);
        return;
      }
      const data = await r.json();
      const input = document.getElementById('skills_score');
      const breakdown = document.getElementById('skills_score_breakdown');
      const certsEl = document.querySelector('[name="certifications_count"], #certifications_count');
      const coursesEl = document.querySelector('[name="courses_completed"], #courses_completed');
      const hoursEl = document.querySelector('[name="training_hours"], #training_hours');

      if (input && data.skills_score !== undefined) {
        input.value = Number(data.skills_score).toFixed(1);
      }
      if (certsEl && data.certs !== undefined) certsEl.value = data.certs;
      if (coursesEl && data.courses !== undefined) coursesEl.value = data.courses;
      if (hoursEl && data.training_hours !== undefined) hoursEl.value = data.training_hours;

      if (breakdown && data.breakdown) {
        const b = data.breakdown;
        const parts = [];
        if (b.base !== undefined) parts.push(`base ${b.base}`);
        if (b.cert_boost) parts.push(`+${b.cert_boost.toFixed(2)} certs`);
        if (b.course_boost) parts.push(`+${b.course_boost.toFixed(2)} courses`);
        if (b.award_boost) parts.push(`+${b.award_boost.toFixed(2)} awards`);
        if (b.declared_boost) parts.push(`+${b.declared_boost.toFixed(2)} declared`);
        breakdown.textContent = parts.join(' · ') || 'Base 3.0 — no evidence yet';
      }
    } catch (e) {
      console.error('[SkillsAutoSync] failed:', e);
    }
  }

  // Run on page load
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', syncSkillsScore);
  } else {
    syncSkillsScore();
  }

  // Expose globally so upload/delete/declared-activity handlers can trigger it
  window.refreshSkillsScore = syncSkillsScore;

  // Poll every 4s for 30s after page load (catches doc-AI analysis completion)
  let polls = 0;
  const poller = setInterval(() => {
    syncSkillsScore();
    if (++polls >= 8) clearInterval(poller);
  }, 4000);
})();
</script>
'''

# Insert before </body>, or append if no </body>
if '</body>' in new_html:
    new_html = new_html.replace('</body>', js_injection + '\n</body>', 1)
    ok("Injected sync JS before </body>")
else:
    new_html = new_html + '\n' + js_injection
    ok("Appended sync JS at end of file (no </body> found)")

# ────────────────────────────────────────────────────────────────
# Step 6: Write file
# ────────────────────────────────────────────────────────────────
with open(TEMPLATE, 'w', encoding='utf-8') as f:
    f.write(new_html)

new_size = len(new_html)
info(f"New template size: {new_size} chars (delta: {new_size - original_size:+d})")

# ────────────────────────────────────────────────────────────────
# Step 7: Quick sanity check
# ────────────────────────────────────────────────────────────────
checks = {
    'readonly input': 'id="skills_score"' in new_html and 'readonly' in new_html,
    'auto badge': 'data-auto="true"' in new_html,
    'breakdown line': 'skills_score_breakdown' in new_html,
    'sync JS': 'refreshSkillsScore' in new_html,
    'api endpoint ref': '/api/skills/compute/' in new_html,
}
print("\n🔍 Post-edit sanity checks:")
for k, v in checks.items():
    print(f"   {'✅' if v else '❌'} {k}")

if not all(checks.values()):
    fail("One or more checks failed — review template")

print(f"\n🎉 DONE. Backup: {os.path.basename(BACKUP)}")
print("\n📋 Next steps:")
print("   1. Hard refresh browser (Cmd+Shift+R) on /my-performance/13")
print("   2. Skills Score should show readonly 3.0 with 🤖 badge")
print("   3. Breakdown line under it shows 'base 3.0 — no evidence yet'")
print("   4. Upload a certificate → score updates within 4s")
print("\n🔧 If hook needed for upload/delete to trigger refresh:")
print("   Find your upload-success JS callback and add:")
print("      window.refreshSkillsScore && window.refreshSkillsScore();")
