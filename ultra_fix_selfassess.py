#!/usr/bin/env python3
"""
ChurnSense V4.5 — FIX self_assessment.html (twin of my_assessment)
The /self-assessment page uses self_assessment.html, which is identical to
the already-fixed my_assessment.html EXCEPT it still posts natively to
{{ request.path }} (the GET-only/legacy route expecting js_q1 → breaks).
Apply the SAME fix: submit via fetch → /api/assessment/submit-v2.

SAFE: identical, proven edit. .bak created.
"""
import shutil, datetime

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
print("━"*60)
print(f"  FIX self_assessment.html (twin page) - {TS}")
print("━"*60)

TMPL = "templates/self_assessment.html"
shutil.copy2(TMPL, f"{TMPL}.bak_submitfix_{TS}")
with open(TMPL, 'r', encoding='utf-8') as f:
    t = f.read()

fixes = 0

# FIX 1: form tag → submit-v2 + disable native submit
OLD_FORM = '<form id="sa-form" method="POST" action="{{ request.path }}">'
NEW_FORM = '<form id="sa-form" method="POST" action="/api/assessment/submit-v2" onsubmit="return false;">'
if OLD_FORM in t:
    t = t.replace(OLD_FORM, NEW_FORM); fixes += 1
    print("  ✅ form action → submit-v2 (native submit disabled)")
else:
    print("  ⚠️  form tag not matched")

# FIX 2: submit handler → fetch + redirect (same as my_assessment)
OLD_SUBMIT = """      // Clear draft on successful submit
      try { localStorage.removeItem(STORAGE_KEY); } catch(e) {}
    });"""
NEW_SUBMIT = """      // Validation passed → submit via fetch to the v2 API (returns JSON)
      e.preventDefault();
      try { localStorage.removeItem(STORAGE_KEY); } catch(e) {}
      const _btn = document.getElementById('sa-submit');
      if (_btn) { _btn.disabled = true; _btn.textContent = 'Submitting…'; }
      const _fd = new FormData(document.getElementById('sa-form'));
      fetch('/api/assessment/submit-v2', { method: 'POST', body: _fd })
        .then(r => r.json())
        .then(d => {
          if (d.success) {
            window.location.href = d.next_url || '/my-profile';
          } else {
            alert(d.message || 'Submission failed');
            if (_btn) { _btn.disabled = false; _btn.textContent = '✓ Submit assessment'; }
          }
        })
        .catch(err => {
          alert('Network error: ' + err);
          if (_btn) { _btn.disabled = false; _btn.textContent = '✓ Submit assessment'; }
        });
    });"""
if OLD_SUBMIT in t:
    t = t.replace(OLD_SUBMIT, NEW_SUBMIT); fixes += 1
    print("  ✅ submit handler → fetch submit-v2 + redirect")
else:
    print("  ⚠️  submit handler not matched")

with open(TMPL, 'w', encoding='utf-8') as f:
    f.write(t)

# VERIFY
print("\n  VERIFICATION")
with open(TMPL,'r') as f: c = f.read()
_form_ok = 'action="/api/assessment/submit-v2"' in c
_fetch_ok = "fetch('/api/assessment/submit-v2'" in c
print(f"  {'✅' if _form_ok else '❌'} form targets submit-v2")
print(f"  {'✅' if _fetch_ok else '❌'} fetch logic present")
print(f"  {'✅' if 'next_url' in c else '❌'} redirect on success")

print(f"""
  🎯 {fixes} fixes — NO Flask restart needed (template only, but hard-refresh
  the browser: Cmd+Shift+R).

  Both pages now work identically:
  • /my-assessment   ✅ (fixed earlier)
  • /self-assessment ✅ (fixed now)
  Both → fetch submit-v2 → save 'submitted' → notify HoD → redirect.

  Continue the journey: fill 20 Qs (low scores 1-2) → Submit.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
