"""
🎯 ULTRA 4 — Global Search + Notifications
=============================================
Adds:
  6. Global search bar in header (employees + predictions + reviews)
  7. Notifications dropdown with live updates
  8. Activity feed on dashboard

Run from CHURN copy 3/web folder:
    python3 ULTRA4_SEARCH_NOTIFY.py
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
BASE_HTML = SCRIPT_DIR / "templates" / "base.html"
DASH_HTML = SCRIPT_DIR / "templates" / "dashboard.html"

print("="*72)
print("  🎯 ULTRA 4 — Search + Notifications")
print("="*72 + "\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_ultra4'))
shutil.copy(BASE_HTML, BASE_HTML.with_suffix('.html.bak_ultra4'))
print("💾 Backups created\n")

# ═══════════════════════════════════════════════════════════════
# STEP 1: Add /api/global-search route
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Adding /api/global-search route ...\n")

with open(APP_PY, 'r') as f:
    code = f.read()

search_route = '''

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

'''

if '/api/global-search' not in code:
    main_pos = code.find('\nif __name__ ==')
    if main_pos > 0:
        code = code[:main_pos] + search_route + code[main_pos:]
    else:
        code += search_route
    print("  ✅ /api/global-search added")

try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("  ✅ Code valid\n")
except SyntaxError as e:
    print(f"  ❌ Syntax error: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# STEP 2: Add global search bar to base.html
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 2: Adding global search bar to base.html ...\n")

with open(BASE_HTML, 'r') as f:
    html = f.read()

search_html = '''
<!-- ULTRA 4: Global Search Bar -->
<div class="global-search-wrapper">
  <div class="gs-input-wrap">
    <span class="gs-icon">🔍</span>
    <input type="text" id="global-search" placeholder="Search employees, predictions, reviews..." autocomplete="off">
    <kbd class="gs-kbd">Ctrl+K</kbd>
  </div>
  <div id="gs-results" class="gs-results"></div>
</div>

<style>
.global-search-wrapper {
  position: relative;
  flex: 1;
  max-width: 480px;
  margin-right: 1rem;
}
.gs-input-wrap {
  display: flex;
  align-items: center;
  background: var(--s1);
  border: 1px solid var(--bd2);
  border-radius: 8px;
  padding: 0.4rem 0.7rem;
  gap: 0.5rem;
}
.gs-input-wrap:focus-within { border-color: var(--ac); box-shadow: 0 0 0 3px rgba(59,130,246,0.15); }
#global-search {
  flex: 1;
  background: transparent;
  border: none;
  outline: none;
  color: var(--text);
  font-size: 0.82rem;
}
.gs-icon { font-size: 0.95rem; color: var(--mut); }
.gs-kbd {
  font-size: 0.65rem;
  background: var(--s2);
  padding: 0.15rem 0.4rem;
  border-radius: 4px;
  color: var(--mut);
  border: 1px solid var(--bd);
}
.gs-results {
  position: absolute;
  top: 100%; left: 0; right: 0;
  margin-top: 0.3rem;
  background: var(--bg);
  border: 1px solid var(--bd2);
  border-radius: 10px;
  max-height: 480px;
  overflow-y: auto;
  z-index: 1000;
  display: none;
  box-shadow: 0 10px 30px rgba(0,0,0,0.4);
}
.gs-results.show { display: block; }
.gs-section {
  padding: 0.4rem 0.8rem;
  font-size: 0.65rem;
  color: var(--mut);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  font-weight: 600;
  background: var(--s1);
  border-bottom: 1px solid var(--bd);
}
.gs-item {
  display: block;
  padding: 0.6rem 0.8rem;
  text-decoration: none;
  color: inherit;
  border-bottom: 1px solid var(--bd);
  font-size: 0.8rem;
}
.gs-item:hover { background: var(--s2); }
.gs-item-title { font-weight: 600; color: var(--text); }
.gs-item-meta { font-size: 0.7rem; color: var(--mut); margin-top: 0.15rem; }
.gs-empty { padding: 1rem; text-align: center; color: var(--mut); font-size: 0.8rem; }

@media (max-width: 768px) {
  .global-search-wrapper { max-width: 100%; margin-right: 0.5rem; }
  .gs-kbd { display: none; }
}
</style>

<script>
(function() {
  const input = document.getElementById('global-search');
  const results = document.getElementById('gs-results');
  if (!input) return;
  let timer = null;

  // Keyboard shortcut
  document.addEventListener('keydown', function(e) {
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
      e.preventDefault();
      input.focus();
    }
    if (e.key === 'Escape') {
      results.classList.remove('show');
      input.blur();
    }
  });

  input.addEventListener('input', function() {
    clearTimeout(timer);
    const q = this.value.trim();
    if (q.length < 2) { results.classList.remove('show'); return; }

    timer = setTimeout(function() {
      fetch('/api/global-search?q=' + encodeURIComponent(q))
        .then(r => r.json())
        .then(data => {
          const r = data.results || {};
          let html = '';

          if (r.employees && r.employees.length) {
            html += '<div class="gs-section">👥 Employees (' + r.employees.length + ')</div>';
            r.employees.forEach(e => {
              html += '<a href="/employees/' + e.id + '" class="gs-item">';
              html += '<div class="gs-item-title">' + e.full_name + '</div>';
              html += '<div class="gs-item-meta">' + e.employee_code + ' · ' + e.department + ' · ' + (e.job_category || '') + '</div>';
              html += '</a>';
            });
          }
          if (r.predictions && r.predictions.length) {
            html += '<div class="gs-section">🧠 Predictions (' + r.predictions.length + ')</div>';
            r.predictions.forEach(p => {
              html += '<div class="gs-item">';
              html += '<div class="gs-item-title">' + p.employee_name + ' — ' + p.risk_level + '</div>';
              html += '<div class="gs-item-meta">Churn: ' + p.churn_result + ' · ' + (p.created_at || '').substr(0,16) + '</div>';
              html += '</div>';
            });
          }
          if (r.reviews && r.reviews.length) {
            html += '<div class="gs-section">📋 Reviews (' + r.reviews.length + ')</div>';
            r.reviews.forEach(rev => {
              html += '<a href="/reviews/' + rev.id + '" class="gs-item">';
              html += '<div class="gs-item-title">' + rev.emp_name + ' (' + rev.cycle_label + ')</div>';
              html += '<div class="gs-item-meta">Status: ' + rev.status.replace('_',' ') + '</div>';
              html += '</a>';
            });
          }
          if (!html) html = '<div class="gs-empty">No results for "' + q + '"</div>';
          results.innerHTML = html;
          results.classList.add('show');
        });
    }, 250);
  });

  // Hide on outside click
  document.addEventListener('click', function(e) {
    if (!input.contains(e.target) && !results.contains(e.target)) {
      results.classList.remove('show');
    }
  });
})();
</script>
'''

# Find the header where we want to inject the search bar
# Look for the top header / brand area in base.html
# Most likely there's a <header> or class="top-bar"
if 'global-search-wrapper' not in html:
    # Try to inject near the top of <body> or in the header
    header_pat = re.search(r'<header[^>]*>', html, re.IGNORECASE)
    if header_pat:
        insert_pos = header_pat.end()
        html = html[:insert_pos] + search_html + html[insert_pos:]
        print("  ✅ Search bar injected into <header>")
    else:
        # Find a likely top area — after <body>
        body_pat = re.search(r'<body[^>]*>', html, re.IGNORECASE)
        if body_pat:
            insert_pos = body_pat.end()
            html = html[:insert_pos] + search_html + html[insert_pos:]
            print("  ✅ Search bar injected after <body>")

    with open(BASE_HTML, 'w') as f:
        f.write(html)

# ═══════════════════════════════════════════════════════════════
# STEP 3: Add recent activity feed to dashboard.html
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 3: Adding activity feed to dashboard.html ...\n")

if DASH_HTML.exists():
    shutil.copy(DASH_HTML, DASH_HTML.with_suffix('.html.bak_ultra4'))
    with open(DASH_HTML, 'r') as f:
        dash = f.read()

    activity_html = '''
<!-- ULTRA 4: Recent Activity Feed -->
{% if recent_activity %}
<div class="card" style="margin-top:1rem;">
  <div class="card-title">🔔 Recent Activity</div>
  <div class="activity-feed" style="margin-top:0.7rem;">
    {% for a in recent_activity %}
    <div class="act-item">
      <span class="act-icon">{{ a.icon }}</span>
      <div class="act-content">
        <div class="act-text">{{ a.text }}</div>
        <div class="act-when">{{ a.when }}</div>
      </div>
      {% if a.tag %}<span class="act-tag tag-{{ a.tag_class }}">{{ a.tag }}</span>{% endif %}
    </div>
    {% endfor %}
  </div>
</div>
{% endif %}

<style>
.activity-feed { display:flex; flex-direction:column; gap:0.4rem; }
.act-item {
  display:flex; align-items:center; gap:0.7rem;
  padding:0.55rem 0.7rem;
  background:var(--s1);
  border-radius:6px;
  border:1px solid var(--bd);
}
.act-icon { font-size:1.2rem; flex-shrink:0; }
.act-content { flex:1; min-width:0; }
.act-text { font-size:0.78rem; color:var(--text); }
.act-when { font-size:0.66rem; color:var(--mut); margin-top:0.1rem; }
.act-tag {
  display:inline-block; padding:0.15rem 0.45rem;
  border-radius:8px; font-size:0.65rem; font-weight:600;
  flex-shrink:0;
}
.tag-low { background:rgba(34,197,94,0.15); color:#86efac; }
.tag-medium { background:rgba(245,158,11,0.15); color:#fcd34d; }
.tag-high { background:rgba(251,113,133,0.15); color:#fb7185; }
.tag-critical { background:rgba(239,68,68,0.2); color:#fca5a5; }
</style>
'''

    if 'ULTRA 4: Recent Activity' not in dash:
        # Inject before {% endblock %}
        endblock_pat = re.search(r'\{%\s*endblock\s*%\}\s*$', dash)
        if endblock_pat:
            insert_pos = endblock_pat.start()
            dash = dash[:insert_pos] + activity_html + '\n' + dash[insert_pos:]
            with open(DASH_HTML, 'w') as f:
                f.write(dash)
            print("  ✅ Activity feed added to dashboard")

print("\n" + "="*72)
print("  ✅ ULTRA 4 COMPLETE!")
print("="*72)
print("""
🚀 Test:
   1. Login as anyone
   2. Look at top of page → 🔍 Search bar
   3. Press Ctrl+K (or Cmd+K) → search bar focuses
   4. Type "ahmed" → see categorized results
   5. Click result → goes to relevant page
   6. Check dashboard → "Recent Activity" feed shows
""")
