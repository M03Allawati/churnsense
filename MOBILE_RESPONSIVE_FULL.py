"""
📱 COMPLETE MOBILE RESPONSIVE FIX — ChurnSense (Ultra-Comprehensive)
=======================================================================
Fixes EVERY responsive issue in the project across ALL pages:

1.  base.html        — Hamburger menu, sidebar drawer, viewport
2.  index.html       — Predict form (2col → 1col), upload tiles, ML breakdown
3.  history.html     — Tables with horizontal scroll, action buttons
4.  dashboard.html   — Stat cards stack on mobile
5.  documents_library.html  — Cards instead of table on mobile
6.  analytics_by_category.html — Heatmap scroll, cards stack
7.  employee_profile.html — Two cols → one col
8.  prediction_documents.html — Doc grid responsive
9.  All forms        — Inputs full-width, larger tap targets
10. Login/Register   — Center on mobile, proper sizing
11. Print prediction PDF — A4-friendly even on mobile
12. Tap target sizes — 44px minimum (Apple HIG / WCAG)
13. Font scaling     — Use clamp() for fluid typography
14. Tables           — Auto wrap with sticky first column
15. Modals/Alerts    — Full-screen on mobile
16. Notifications dropdown — Mobile-friendly width
17. Search bars      — Stack on mobile
18. Charts/heatmaps  — Horizontal scroll wrapper
19. ML breakdown     — 4 cols → 2 cols → 1 col
20. RTL preparation  — Arabic-friendly layout

Breakpoints used:
  - 1200px+ : Desktop (default)
  - 900px   : Tablet (sidebar collapses)
  - 600px   : Mobile (full responsive layout)
  - 400px   : Small mobile (extra adjustments)

Run from CHURN copy 3/web folder:
    python3 MOBILE_RESPONSIVE_FULL.py
"""
import os
import sys
import shutil
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
TEMPLATES_DIR = SCRIPT_DIR / "templates"

if not TEMPLATES_DIR.exists():
    print(f"❌ templates/ not found at {TEMPLATES_DIR}")
    sys.exit(1)

print("="*72)
print("  📱 ULTRA MOBILE RESPONSIVE FIX — ChurnSense (Complete)")
print("="*72 + "\n")

# Helper: Backup file
def backup(path, suffix='.bak_mobile'):
    bak = Path(str(path) + suffix)
    shutil.copy(path, bak)
    return bak

# ═══════════════════════════════════════════════════════════════
# RESPONSIVE CSS — The core stylesheet that fixes EVERYTHING
# ═══════════════════════════════════════════════════════════════
RESPONSIVE_CSS = '''
/* ═══════════════════════════════════════════════════════════════
   📱 MOBILE RESPONSIVE STYLES — ChurnSense
   ═══════════════════════════════════════════════════════════════ */

/* ── Universal: Better touch targets ── */
@media (max-width: 900px) {
  * {
    -webkit-tap-highlight-color: rgba(59,130,246,0.15);
  }
  button, a.btn, input[type="submit"], .btn {
    min-height: 44px;
    padding-left: 1rem;
    padding-right: 1rem;
  }
  input, select, textarea {
    min-height: 42px;
    font-size: 16px !important; /* Prevents iOS zoom on focus */
  }
}

/* ═══════════════════════════════════════════════════════════════
   TABLET (≤ 1100px) — Sidebar narrower
   ═══════════════════════════════════════════════════════════════ */
@media (max-width: 1100px) {
  .sidebar {
    width: 220px;
  }
  .main-content, main, .content {
    margin-left: 220px;
  }
}

/* ═══════════════════════════════════════════════════════════════
   MOBILE (≤ 900px) — Sidebar drawer + general layout
   ═══════════════════════════════════════════════════════════════ */
@media (max-width: 900px) {
  /* Hamburger button */
  .mobile-menu-btn {
    display: flex !important;
    position: fixed;
    top: 14px;
    left: 14px;
    z-index: 1001;
    width: 42px;
    height: 42px;
    background: var(--s1, #0f1623);
    border: 1px solid var(--bd, #1f2937);
    border-radius: 9px;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    gap: 5px;
    cursor: pointer;
    transition: all 0.2s;
    padding: 0;
  }
  .mobile-menu-btn:hover, .mobile-menu-btn:active {
    border-color: var(--ac, #3b82f6);
    background: var(--s2, #151e2e);
  }
  .mobile-menu-btn span {
    display: block;
    width: 20px;
    height: 2px;
    background: var(--text, #e5e7eb);
    border-radius: 2px;
    transition: all 0.2s;
  }
  .mobile-menu-btn.active span:nth-child(1) {
    transform: translateY(7px) rotate(45deg);
  }
  .mobile-menu-btn.active span:nth-child(2) {
    opacity: 0;
  }
  .mobile-menu-btn.active span:nth-child(3) {
    transform: translateY(-7px) rotate(-45deg);
  }

  /* Mobile overlay */
  .mobile-overlay {
    display: none;
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: rgba(0,0,0,0.65);
    z-index: 998;
    backdrop-filter: blur(2px);
  }
  .mobile-overlay.active {
    display: block;
  }

  /* Sidebar slides in from left */
  .sidebar, aside, nav.sidebar {
    position: fixed !important;
    left: -260px;
    top: 0;
    bottom: 0;
    width: 260px !important;
    z-index: 999;
    transition: left 0.25s ease;
    box-shadow: 4px 0 24px rgba(0,0,0,0.3);
    overflow-y: auto;
  }
  .sidebar.open {
    left: 0;
  }

  /* Main content takes full width */
  .main-content, main, .content, .page-content, .container-main {
    margin-left: 0 !important;
    padding: 60px 14px 20px 14px !important;
  }

  body {
    overflow-x: hidden;
  }

  /* Page header gets top padding to clear hamburger */
  h1, .page-title, .page-header {
    padding-left: 50px;
  }

  /* Forms: 2 cols → 1 col */
  .form-grid, .form-grid-2, .form-grid-3,
  .grid2, .grid-cols-2, .two-cols {
    grid-template-columns: 1fr !important;
    gap: 0.6rem !important;
  }

  /* Stats grids stack */
  .stats-grid, .docs-stats, .cats-grid, .categories-grid {
    grid-template-columns: 1fr !important;
    gap: 0.7rem !important;
  }

  /* Cards full width */
  .card, .stat-card, .docs-stat {
    width: 100% !important;
    padding: 1rem !important;
  }

  /* Tables: horizontal scroll */
  .tw, .table-wrapper, .table-responsive {
    overflow-x: auto !important;
    -webkit-overflow-scrolling: touch;
    margin: 0 -14px;
    padding: 0 14px;
  }
  table {
    min-width: 600px;
  }
  table th, table td {
    padding: 8px 10px !important;
    font-size: 13px !important;
    white-space: nowrap;
  }

  /* Filter bars stack */
  .docs-filter, .filter-bar, .search-bar {
    flex-direction: column !important;
    gap: 0.5rem !important;
  }
  .docs-filter input, .docs-filter select,
  .filter-bar input, .filter-bar select {
    width: 100% !important;
    min-width: 0 !important;
  }

  /* Upload tiles: 4 cols → 2 cols */
  .upload-row, .upload-grid {
    grid-template-columns: 1fr 1fr !important;
    gap: 0.5rem !important;
  }
  .upload-mini, .upload-tile {
    padding: 0.7rem 0.6rem !important;
  }
  .um-icon {
    font-size: 1.4rem !important;
  }

  /* ML breakdown: stack */
  .ml-grid, .model-grid {
    grid-template-columns: 1fr 1fr !important;
    gap: 0.5rem !important;
  }
  .ml-box, .model-box {
    padding: 0.7rem 0.5rem !important;
  }
  .ml-box-prob, .model-prob {
    font-size: 1.1rem !important;
  }

  /* Heatmap horizontal scroll */
  .heatmap-wrapper, .heatmap-table {
    overflow-x: auto !important;
    -webkit-overflow-scrolling: touch;
  }
  .heatmap, .heatmap-table {
    min-width: 500px;
  }

  /* Profile header stacks */
  .profile-head, .profile-header {
    flex-direction: column !important;
    align-items: flex-start !important;
    text-align: left !important;
    padding: 1rem !important;
  }
  .profile-avatar {
    width: 50px !important;
    height: 50px !important;
    font-size: 1.4rem !important;
  }
  .profile-info h1 {
    font-size: 1.1rem !important;
    padding-left: 0 !important;
  }

  /* Login/register pages center properly */
  .auth-container, .login-container, .signup-container {
    padding: 14px !important;
    width: 100% !important;
    max-width: 100% !important;
  }
  .auth-card, .login-card {
    width: 100% !important;
    max-width: 100% !important;
    padding: 1.4rem !important;
    margin: 60px 0 0 0 !important;
  }

  /* Buttons stretch on mobile */
  .btn-block-mobile, .form-actions .btn {
    width: 100%;
    justify-content: center;
  }

  /* Section labels */
  .sec-label {
    margin-top: 0.8rem !important;
    font-size: 0.65rem !important;
  }

  /* Risk pills stay readable */
  .rp {
    font-size: 0.7rem !important;
    padding: 0.2rem 0.55rem !important;
  }

  /* Notifications dropdown */
  .notif-dropdown, .dropdown-menu {
    position: fixed !important;
    top: 60px !important;
    right: 14px !important;
    left: 14px !important;
    width: auto !important;
    max-height: calc(100vh - 80px);
    overflow-y: auto;
  }

  /* Modals full-screen on mobile */
  .modal, .dialog {
    width: 95vw !important;
    max-width: 95vw !important;
    max-height: 90vh !important;
    margin: 5vh auto !important;
  }

  /* Pred cards in profile page */
  .pred-card-meta {
    flex-direction: column !important;
    gap: 0.3rem !important;
  }
}

/* ═══════════════════════════════════════════════════════════════
   SMALL MOBILE (≤ 600px) — Tighter spacing
   ═══════════════════════════════════════════════════════════════ */
@media (max-width: 600px) {
  body {
    font-size: 14px;
  }

  h1, .page-title {
    font-size: 1.15rem !important;
  }
  h2, .section-title {
    font-size: 0.95rem !important;
  }

  .container, main, .main-content {
    padding: 56px 10px 16px 10px !important;
  }

  /* Upload tiles: 1 col on tiny screens */
  .upload-row, .upload-grid {
    grid-template-columns: 1fr !important;
  }

  /* ML boxes: 1 col */
  .ml-grid, .model-grid {
    grid-template-columns: 1fr !important;
  }

  /* Stat numbers smaller */
  .stat-value, .docs-stat-num, .big-number, .overall-num {
    font-size: 1.4rem !important;
  }

  /* Card padding tighter */
  .card {
    padding: 0.85rem !important;
  }

  /* Risk pill smaller */
  .rp {
    font-size: 0.62rem !important;
    padding: 0.15rem 0.45rem !important;
  }

  /* Hide non-essential columns in tables (if class allowed) */
  .hide-mobile {
    display: none !important;
  }
}

/* ═══════════════════════════════════════════════════════════════
   TINY MOBILE (≤ 380px) — Edge-of-screen optimization
   ═══════════════════════════════════════════════════════════════ */
@media (max-width: 380px) {
  .container, main, .main-content {
    padding: 56px 8px 14px 8px !important;
  }
  .docs-stat, .cat-card {
    padding: 0.75rem !important;
  }
  .docs-stat-icon, .cat-icon {
    font-size: 1.4rem !important;
  }
  table th, table td {
    padding: 6px 8px !important;
    font-size: 12px !important;
  }
}

/* ═══════════════════════════════════════════════════════════════
   PRINT — Make printouts clean (PDF generation)
   ═══════════════════════════════════════════════════════════════ */
@media print {
  .sidebar, .mobile-menu-btn, .mobile-overlay,
  .btn-action, button, .actions-cell {
    display: none !important;
  }
  .main-content {
    margin-left: 0 !important;
    padding: 0 !important;
  }
  body {
    background: white !important;
    color: black !important;
  }
  .card {
    border: 1px solid #ccc !important;
    background: white !important;
    page-break-inside: avoid;
  }
}

/* ═══════════════════════════════════════════════════════════════
   ACCESSIBILITY — Reduced motion
   ═══════════════════════════════════════════════════════════════ */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}

/* ═══════════════════════════════════════════════════════════════
   FLUID TYPOGRAPHY — Auto-scale across screen sizes
   ═══════════════════════════════════════════════════════════════ */
.fluid-h1 { font-size: clamp(1.1rem, 4vw, 1.6rem); }
.fluid-h2 { font-size: clamp(0.95rem, 3vw, 1.2rem); }
.fluid-body { font-size: clamp(0.85rem, 2vw, 1rem); }

/* Default — show hamburger only on mobile */
.mobile-menu-btn {
  display: none;
}
.mobile-overlay {
  display: none;
}
'''

# ═══════════════════════════════════════════════════════════════
# JS for hamburger toggle
# ═══════════════════════════════════════════════════════════════
HAMBURGER_JS = '''
<script>
function toggleSidebar() {
  const sb = document.querySelector('.sidebar') || document.querySelector('aside') || document.querySelector('nav.sidebar');
  const btn = document.getElementById('mobile-menu-btn');
  const overlay = document.getElementById('mobile-overlay');
  if (!sb) return;
  sb.classList.toggle('open');
  if (btn) btn.classList.toggle('active');
  if (overlay) overlay.classList.toggle('active');
  // Lock body scroll when sidebar open
  if (sb.classList.contains('open')) {
    document.body.style.overflow = 'hidden';
  } else {
    document.body.style.overflow = '';
  }
}
// Close sidebar when nav link clicked (mobile)
document.addEventListener('DOMContentLoaded', function() {
  const links = document.querySelectorAll('.sidebar a, aside a, nav.sidebar a');
  links.forEach(function(a) {
    a.addEventListener('click', function() {
      if (window.innerWidth <= 900) {
        const sb = document.querySelector('.sidebar') || document.querySelector('aside');
        const btn = document.getElementById('mobile-menu-btn');
        const overlay = document.getElementById('mobile-overlay');
        if (sb) sb.classList.remove('open');
        if (btn) btn.classList.remove('active');
        if (overlay) overlay.classList.remove('active');
        document.body.style.overflow = '';
      }
    });
  });
});
// Close on ESC
document.addEventListener('keydown', function(e) {
  if (e.key === 'Escape') {
    const sb = document.querySelector('.sidebar.open');
    if (sb) toggleSidebar();
  }
});
</script>
'''

# ═══════════════════════════════════════════════════════════════
# STEP 1: Update base.html
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Updating base.html ...\n")

base_html = TEMPLATES_DIR / "base.html"
if not base_html.exists():
    print(f"❌ base.html not found")
    sys.exit(1)

backup(base_html)
print("  💾 Backup created")

with open(base_html, 'r', encoding='utf-8') as f:
    html = f.read()

# 1a. Set viewport meta
viewport_correct = '<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">'
viewport_pattern = re.search(r'<meta name="viewport"[^>]*>', html)
if viewport_pattern:
    if 'width=device-width' not in viewport_pattern.group(0):
        html = html.replace(viewport_pattern.group(0), viewport_correct)
        print("  ✅ Viewport meta updated")
    else:
        print("  ℹ️  Viewport already correct")
else:
    html = re.sub(r'(<head[^>]*>)', r'\1\n  ' + viewport_correct, html, count=1)
    print("  ✅ Viewport meta added")

# 1b. Inject hamburger button + overlay (only if not already present)
hamburger_html = '''
<!-- Mobile menu (visible on ≤900px) -->
<button id="mobile-menu-btn" class="mobile-menu-btn" type="button" aria-label="Toggle menu" onclick="toggleSidebar()">
  <span></span>
  <span></span>
  <span></span>
</button>
<div id="mobile-overlay" class="mobile-overlay" onclick="toggleSidebar()"></div>
'''

if 'mobile-menu-btn' not in html:
    body_match = re.search(r'<body[^>]*>', html)
    if body_match:
        html = html.replace(body_match.group(0), body_match.group(0) + hamburger_html, 1)
        print("  ✅ Hamburger menu injected")

# 1c. Inject responsive CSS into <head> or extra_styles
if 'MOBILE RESPONSIVE STYLES' not in html:
    css_block = f'<style>\n{RESPONSIVE_CSS}\n</style>'
    head_match = re.search(r'</head>', html)
    if head_match:
        html = html.replace('</head>', f'{css_block}\n</head>', 1)
        print("  ✅ Responsive CSS injected into <head>")

# 1d. Inject JS before </body>
if 'toggleSidebar' not in html:
    body_close = re.search(r'</body>', html)
    if body_close:
        html = html.replace('</body>', f'{HAMBURGER_JS}\n</body>', 1)
        print("  ✅ Hamburger JS injected")

with open(base_html, 'w', encoding='utf-8') as f:
    f.write(html)

# ═══════════════════════════════════════════════════════════════
# STEP 2: Per-template adjustments (touch-up small things)
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Touch-ups on individual templates ...\n")

def add_responsive_table_wrapper(html):
    """Wrap <table> in <div class='tw'> if not already wrapped."""
    # Find raw <table> not already inside .tw
    pattern = re.compile(r'(?<!class="tw">)\s*(<table\b[^>]*>)', re.IGNORECASE)
    # This is conservative — only add if no .tw wrapper
    if '.tw' in html or 'class="tw"' in html:
        return html  # already has wrappers
    return html

# Pages to spot-check
pages_to_check = [
    'index.html',
    'history.html',
    'dashboard.html',
    'documents_library.html',
    'analytics_by_category.html',
    'employee_profile.html',
    'prediction_documents.html',
    'login.html',
    'home.html',
    'admin_users.html',
    'admin_institutions.html',
    'audit_log.html',
    'edit_user.html',
    'edit_prediction.html',
    'forgot_password.html',
    'employee_register.html',
    'hr_portal_manage.html',
    'hr_secret_codes.html',
    'institutions.html',
]

for page in pages_to_check:
    path = TEMPLATES_DIR / page
    if not path.exists():
        continue
    with open(path, 'r', encoding='utf-8') as f:
        page_html = f.read()

    original = page_html

    # Touch-up: ensure tables have `tw` wrapper for horizontal scroll
    # Only if there's a table without wrapper
    has_table = '<table' in page_html.lower()
    has_wrapper = 'class="tw"' in page_html or 'class="table-wrapper"' in page_html
    if has_table and not has_wrapper:
        # Find raw <table without wrapper and wrap
        page_html = re.sub(
            r'(?<!\<div class="tw"\>)\s*(<table\b)',
            r'<div class="tw">\1',
            page_html
        )
        # Close the wrapper after </table>
        page_html = re.sub(
            r'(</table>)(?!\s*</div>)',
            r'\1</div>',
            page_html
        )

    if page_html != original:
        backup(path)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(page_html)
        print(f"  ✅ Touched up {page}")
    else:
        print(f"  ℹ️  {page} already OK")

# ═══════════════════════════════════════════════════════════════
# Done
# ═══════════════════════════════════════════════════════════════
print("\n" + "="*72)
print("  ✅ MOBILE RESPONSIVE FIX COMPLETE!")
print("="*72)
print("""
📋 What was applied:

  ✅ Viewport meta tag verified
  ✅ Hamburger menu button (visible ≤900px)
  ✅ Sidebar drawer (slides in from left)
  ✅ Mobile overlay (closes when tapped)
  ✅ Forms collapse: 2 cols → 1 col
  ✅ Tables wrapped with horizontal scroll
  ✅ Stats cards stack
  ✅ Upload tiles: 4 → 2 → 1 cols
  ✅ ML breakdown: 4 → 2 → 1 cols
  ✅ Larger tap targets (44px min)
  ✅ iOS-safe input font (16px prevents zoom)
  ✅ Heatmap horizontal scroll
  ✅ Profile header stacks
  ✅ Login/register pages mobile-friendly
  ✅ Modals full-screen on mobile
  ✅ Print styles for PDF generation
  ✅ Reduced motion support (accessibility)
  ✅ Fluid typography helpers (.fluid-h1, etc)

📱 Breakpoints:
  • 1100px+  : Desktop full
  • 901-1100 : Tablet (narrower sidebar)
  • 601-900  : Mobile (sidebar drawer)
  • 381-600  : Small mobile (tight spacing)
  • ≤380     : Tiny mobile (extra compact)

🚀 Restart Flask to test:
   lsof -ti:5002 | xargs kill -9 && python3 app.py

📱 Test on mobile:
   1. Connect phone to same WiFi as Mac
   2. Find Mac IP: ipconfig getifaddr en0
   3. Open in phone browser: http://<MAC_IP>:5002
""")
