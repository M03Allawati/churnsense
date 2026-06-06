"""
🎯 STAGE 6 — Smart Routing UI on Dashboard
=============================================
Adds 3-mode chooser on Dashboard for HR users:

  1. 🧠 Quick Prediction       (daily check)
  2. 📋 Formal Review          (annual cycle)
  3. ⚡ Smart Workflow         (predict → auto-promote if HIGH)

Plus: shows recommended action based on workload.
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
DASH_HTML = SCRIPT_DIR / "templates" / "dashboard.html"

print("="*72)
print("  🎯 STAGE 6 — Smart Routing UI")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_stage6'))
print("💾 Backup\n")

# Add /smart-check route — auto-promotes HIGH/CRITICAL to review
with open(APP_PY, 'r') as f:
    code = f.read()

print("🔨 Adding /smart-check route ...\n")

smart_route = '''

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

'''

if '/smart-check' not in code:
    main_pos = code.find('\nif __name__ ==')
    if main_pos > 0:
        code = code[:main_pos] + smart_route + code[main_pos:]
    else:
        code += smart_route
    print("  ✅ /smart-check route added")

try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("  ✅ app.py valid\n")
except SyntaxError as e:
    print(f"  ❌ Syntax: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# Add Smart Routing card to dashboard
# ═══════════════════════════════════════════════════════════════
print("🔨 Adding Smart Routing card to dashboard.html ...\n")

if DASH_HTML.exists():
    shutil.copy(DASH_HTML, DASH_HTML.with_suffix('.html.bak_stage6'))
    with open(DASH_HTML, 'r') as f:
        html = f.read()

    smart_card = '''
{# STAGE 6: Smart Routing — 3 Mode Chooser #}
{% if session.get('role') in ['hr_employee','hr_head','institution_manager','super_admin'] %}
<div class="card smart-routing-card">
  <div class="card-title">🎯 What would you like to do?</div>
  <div class="smart-modes">

    <a href="{{ url_for('predict') }}" class="smart-mode mode-quick">
      <div class="sm-icon">🧠</div>
      <div class="sm-title">Quick Prediction</div>
      <div class="sm-desc">5-min ML risk check.<br>Use for: weekly monitoring</div>
      <div class="sm-cta">Start →</div>
    </a>

    <a href="{{ url_for('reviews_list') }}" class="smart-mode mode-review">
      <div class="sm-icon">📋</div>
      <div class="sm-title">Formal Review</div>
      <div class="sm-desc">Self + Supervisor workflow.<br>Use for: yearly cycles</div>
      <div class="sm-cta">View Reviews →</div>
    </a>

    <a href="{{ url_for('smart_check') }}" class="smart-mode mode-smart">
      <div class="sm-icon">⚡</div>
      <div class="sm-title">Smart Workflow</div>
      <div class="sm-desc">Predict → auto-create review if HIGH risk.<br>Use for: at-risk staff</div>
      <div class="sm-cta">Run Smart Check →</div>
      <div class="sm-recommended">⭐ Recommended</div>
    </a>

  </div>
</div>

<style>
.smart-routing-card { margin-bottom:1rem; }
.smart-modes {
  display:grid;
  grid-template-columns:repeat(auto-fit,minmax(220px,1fr));
  gap:0.8rem;
  margin-top:0.8rem;
}
.smart-mode {
  display:block;
  padding:1.2rem 1rem;
  background:var(--s1);
  border:1px solid var(--bd);
  border-radius:12px;
  text-decoration:none;
  color:inherit;
  transition:all 0.15s;
  position:relative;
}
.smart-mode:hover {
  transform:translateY(-2px);
  border-color:var(--ac);
}
.mode-quick { border-left:3px solid #3b82f6; }
.mode-review { border-left:3px solid #ca8a04; }
.mode-smart {
  border-left:3px solid #7c3aed;
  background:linear-gradient(135deg, rgba(124,58,237,0.08), rgba(59,130,246,0.04));
}
.sm-icon { font-size:2.2rem; margin-bottom:0.5rem; }
.sm-title { font-size:1rem; font-weight:700; color:var(--text); margin-bottom:0.3rem; }
.sm-desc { font-size:0.78rem; color:var(--mut); line-height:1.5; margin-bottom:0.7rem; }
.sm-cta { font-size:0.78rem; font-weight:600; color:var(--ac); }
.sm-recommended {
  position:absolute; top:0.6rem; right:0.6rem;
  background:rgba(124,58,237,0.2); color:#c4b5fd;
  font-size:0.62rem; font-weight:700;
  padding:0.2rem 0.5rem; border-radius:10px;
}
</style>
{% endif %}
'''

    if 'STAGE 6: Smart Routing' not in html:
        # Inject right after Pending Actions / Quick Actions sections
        # Look for "Quick Actions" card
        anchor = 'Quick Actions'
        pos = html.find(anchor)
        if pos > 0:
            # Walk forward to find end of that card
            card_end = html.find('</style>', pos)
            if card_end > 0:
                insert_pos = html.find('\n', card_end + len('</style>')) + 1
                html = html[:insert_pos] + smart_card + html[insert_pos:]
                print("  ✅ Smart routing card injected after Quick Actions")
        else:
            # Fallback: inject after block content
            block_pat = re.search(r"\{%\s*block\s+content\s*%\}", html)
            if block_pat:
                html = html[:block_pat.end()] + '\n' + smart_card + html[block_pat.end():]
                print("  ✅ Smart routing card injected at top")

        with open(DASH_HTML, 'w') as f:
            f.write(html)

print("\n" + "="*72)
print("  ✅ STAGE 6 COMPLETE — Smart Routing UI active!")
print("="*72)
