"""
📱 MOBILE RESPONSIVE FIX V2 — Targets ChurnSense exact CSS classes
=======================================================================
Based on ACTUAL base.html structure:
  - .sidebar (fixed, width: var(--nw)=220px)
  - .main (margin-left: var(--nw))
  - .topbar, .content
  - .nav, .nav-a, .nav-lbl
  - .sb-logo, .sb-foot, .user-chip
  - body { display: flex }

This script:
1. Adds responsive CSS at the END of <style> block (highest specificity)
2. Adds hamburger button + overlay
3. Adds JavaScript for sidebar toggle
4. Uses !important strategically to override existing rules
"""
import os, sys, shutil, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
TEMPLATES_DIR = SCRIPT_DIR / "templates"
BASE_HTML = TEMPLATES_DIR / "base.html"

if not BASE_HTML.exists():
    print(f"❌ base.html not found")
    sys.exit(1)

print("="*70)
print("  📱 MOBILE FIX V2 — Targets actual ChurnSense classes")
print("="*70 + "\n")

# Restore from any earlier backup if responsive CSS got messed up
backups = list(TEMPLATES_DIR.glob('base.html.bak*'))
print(f"💾 Existing backups found: {len(backups)}")

# Always make a fresh backup
shutil.copy(BASE_HTML, BASE_HTML.with_suffix('.html.bak_mobile_v2'))
print("💾 Backup: base.html.bak_mobile_v2\n")

with open(BASE_HTML, 'r', encoding='utf-8') as f:
    html = f.read()

# ═══════════════════════════════════════════════════════════════
# STEP 1: Remove any previous failed mobile CSS attempts
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Cleaning previous responsive attempts ...")

# Remove any block containing old responsive markers we added
patterns_to_remove = [
    r'/\* ═+\s*\n\s*📱 MOBILE RESPONSIVE STYLES.*?(?=/\* |</style>|\Z)',
    r'\.mobile-menu-btn\s*\{[^}]+\}',
    r'\.mobile-overlay\s*\{[^}]+\}',
    r'@media \(max-width: 900px\).*?(?=@media|</style>|\Z)',
    r'@media \(max-width: 1100px\).*?(?=@media|</style>|\Z)',
    r'@media \(max-width: 600px\).*?(?=@media|</style>|\Z)',
    r'@media \(max-width: 380px\).*?(?=@media|</style>|\Z)',
    r'@media print\s*\{.*?\}\s*\}',
]
removed_count = 0
for pat in patterns_to_remove:
    matches = re.findall(pat, html, re.DOTALL)
    for m in matches:
        html = html.replace(m, '')
        removed_count += 1

# Remove old hamburger HTML/JS
html = re.sub(r'<button id="mobile-menu-btn".*?</button>', '', html, flags=re.DOTALL)
html = re.sub(r'<div id="mobile-overlay".*?</div>', '', html, flags=re.DOTALL)
html = re.sub(r'<script>\s*function toggleSidebar.*?</script>', '', html, flags=re.DOTALL)

print(f"  ✅ Cleaned {removed_count} old fragments")

# ═══════════════════════════════════════════════════════════════
# STEP 2: Build comprehensive responsive CSS targeting EXACT classes
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Building targeted responsive CSS ...\n")

RESPONSIVE_CSS = '''

/* ═══════════════════════════════════════════════════════════════
   📱 MOBILE RESPONSIVE — Added by MOBILE_FIX_V2
   ═══════════════════════════════════════════════════════════════ */

/* Hamburger button - hidden on desktop */
.mb-toggle{
  display:none;
  position:fixed; top:12px; left:12px;
  width:40px; height:40px;
  background:var(--s1); border:1px solid var(--bd2); border-radius:8px;
  z-index:999;
  cursor:pointer; padding:0;
  flex-direction:column; align-items:center; justify-content:center; gap:4px;
}
.mb-toggle span{
  display:block; width:18px; height:2px; background:var(--text); border-radius:2px;
  transition:all .2s;
}
.mb-toggle.active span:nth-child(1){ transform:translateY(6px) rotate(45deg); }
.mb-toggle.active span:nth-child(2){ opacity:0; }
.mb-toggle.active span:nth-child(3){ transform:translateY(-6px) rotate(-45deg); }

.mb-overlay{
  display:none;
  position:fixed; inset:0;
  background:rgba(0,0,0,.6);
  z-index:48;
  backdrop-filter:blur(2px);
}
.mb-overlay.active{ display:block; }

/* ─── TABLET (<1100px) ─── */
@media (max-width:1100px){
  :root{ --nw:200px; }
  .content{ padding:1.2rem 1rem; }
}

/* ─── MOBILE (<900px) ─── */
@media (max-width:900px){
  /* Show hamburger */
  .mb-toggle{ display:flex !important; }

  /* Sidebar slides in from left */
  .sidebar{
    transform:translateX(-100%);
    transition:transform .25s ease;
    box-shadow:4px 0 20px rgba(0,0,0,.4);
    width:240px !important;
  }
  .sidebar.open{ transform:translateX(0); }

  /* Main takes full width */
  .main{ margin-left:0 !important; }

  /* Topbar makes room for hamburger */
  .topbar{
    padding:0 1rem 0 60px !important;
    height:52px !important;
  }
  .topbar-title{ font-size:.85rem !important; }

  /* Content padding */
  .content{ padding:1rem .9rem !important; }

  /* Fix all 2-col grids → 1 col */
  .form-grid, .grid2{
    grid-template-columns:1fr !important;
    gap:.6rem !important;
  }
  .fg.full{ grid-column:span 1 !important; }

  /* Cards full width */
  .card{ padding:1rem !important; }
  .card-title{ font-size:.65rem !important; }

  /* Tables — horizontal scroll */
  .tw{
    overflow-x:auto !important;
    -webkit-overflow-scrolling:touch;
    margin:0 -.5rem;
  }
  table{ min-width:560px; font-size:.78rem !important; }
  th, td{ padding:.5rem .55rem !important; white-space:nowrap; }

  /* Form inputs - larger touch targets */
  input, select, textarea{
    font-size:16px !important;  /* prevents iOS zoom */
    padding:.65rem .8rem !important;
    min-height:42px;
  }

  /* Buttons - larger tap targets */
  .btn{ padding:.55rem 1rem !important; font-size:.78rem !important; min-height:40px; }
  .btn-sm{ padding:.4rem .8rem !important; font-size:.72rem !important; min-height:36px; }

  /* Hide topbar title on small screens (icon button enough) */
  .topbar-title{ display:none; }

  /* Notifications dropdown - mobile-friendly */
  .notif-drop{
    position:fixed !important;
    top:55px !important;
    right:10px !important;
    left:10px !important;
    width:auto !important;
    max-height:70vh; overflow-y:auto;
  }

  /* Modals */
  .modal{
    width:92vw !important;
    max-width:92vw !important;
    padding:1.4rem !important;
  }

  /* Page headers */
  h1{ font-size:1.15rem !important; }
  h2{ font-size:1rem !important; }
  h3{ font-size:.9rem !important; }

  /* Section labels */
  .sec-label{ font-size:.62rem !important; padding-left:.2rem; }

  /* Risk pills */
  .rp{ font-size:.62rem !important; padding:.16rem .5rem !important; }

  /* User chip in sidebar foot */
  .user-name{ font-size:.74rem; }
  .user-role{ font-size:.6rem; }

  /* Filter bars */
  .docs-filter{ flex-direction:column !important; gap:.5rem !important; }
  .docs-filter > *{ width:100%; }

  /* Stats grids stack */
  .stats-grid, .docs-stats, .cats-grid{
    grid-template-columns:1fr !important;
    gap:.7rem !important;
  }

  /* Upload tiles 4 → 2 cols */
  .upload-row{
    grid-template-columns:1fr 1fr !important;
    gap:.5rem !important;
  }
  .upload-mini{ padding:.55rem !important; }
  .um-icon{ font-size:1.3rem !important; }
  .um-label{ font-size:.7rem !important; }
  .um-hint{ font-size:.55rem !important; }

  /* ML breakdown 4 → 2 cols */
  .ml-grid{
    grid-template-columns:1fr 1fr !important;
    gap:.5rem !important;
  }
  .ml-box{ padding:.7rem .55rem !important; }
  .ml-box-prob{ font-size:1.2rem !important; }

  /* Heatmap horizontal scroll */
  .heatmap{ min-width:480px; font-size:.75rem; }

  /* Profile head stacks */
  .profile-head{
    flex-direction:column !important;
    align-items:flex-start !important;
    padding:1rem !important;
    gap:.8rem !important;
  }
  .profile-info h1{ font-size:1.05rem !important; }

  /* Two-column grids stack */
  .two-cols{
    grid-template-columns:1fr !important;
    gap:1rem !important;
  }

  /* Pred card meta inline → stack */
  .pred-card-meta{
    flex-direction:column !important;
    gap:.3rem !important;
  }

  /* Login page */
  .auth-card, .login-card{
    width:90vw !important;
    max-width:380px !important;
    padding:1.4rem !important;
  }

  /* Empty state */
  .docs-empty, .empty-state{
    padding:2rem 1rem !important;
  }
}

/* ─── SMALL MOBILE (<600px) ─── */
@media (max-width:600px){
  body{ font-size:14px; }

  .content{ padding:.85rem .7rem !important; }

  /* Upload tiles 2 → 1 col */
  .upload-row{ grid-template-columns:1fr !important; }

  /* ML grid 2 → 1 col */
  .ml-grid{ grid-template-columns:1fr !important; }

  /* Stat numbers tighter */
  .docs-stat-num, .stat-value, .big-number{ font-size:1.3rem !important; }

  /* Button labels - icon only */
  .actions-cell .btn-sm{ padding:.4rem .55rem !important; }

  /* Notifications drop tighter */
  .notif-drop{ top:50px !important; right:6px !important; left:6px !important; }

  /* Sidebar wider on tiny screens (still readable) */
  .sidebar{ width:85vw !important; max-width:280px; }

  /* Modal almost full screen */
  .modal{ width:96vw !important; padding:1.2rem !important; }
}

/* ─── TINY MOBILE (<400px) ─── */
@media (max-width:400px){
  .content{ padding:.7rem .55rem !important; }
  .topbar{ padding:0 .8rem 0 56px !important; height:48px !important; }
  .mb-toggle{ width:36px; height:36px; top:10px; left:10px; }
  table{ font-size:.72rem !important; }
  th, td{ padding:.4rem .45rem !important; }
  .btn{ font-size:.72rem !important; padding:.5rem .85rem !important; }
  .card{ padding:.75rem !important; }
}

/* ─── PRINT (PDF generation) ─── */
@media print{
  .sidebar, .topbar, .mb-toggle, .mb-overlay,
  .btn, .actions-cell, .notif-wrap{ display:none !important; }
  .main{ margin-left:0 !important; }
  body{ background:white !important; color:black !important; display:block !important; }
  .card{ background:white !important; border:1px solid #ccc !important; page-break-inside:avoid; }
}

/* Reduced motion */
@media (prefers-reduced-motion:reduce){
  *,*::before,*::after{ animation-duration:.01ms !important; transition-duration:.01ms !important; }
}
'''

# Inject responsive CSS at the END of the <style> block (just before </style>)
# This gives us highest specificity over earlier rules
style_close = re.search(r'(\{% block extra_styles %\}\{% endblock %\}\s*)?\n*</style>', html)
if style_close:
    html = html.replace(style_close.group(0), RESPONSIVE_CSS + '\n' + style_close.group(0), 1)
    print("  ✅ Responsive CSS injected at end of <style>")
else:
    # Fallback - inject before </head>
    html = html.replace('</head>', f'<style>{RESPONSIVE_CSS}</style>\n</head>', 1)
    print("  ✅ Responsive CSS injected before </head>")

# ═══════════════════════════════════════════════════════════════
# STEP 3: Add hamburger button + overlay (right after <body>)
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 3: Adding hamburger button + overlay ...\n")

hamburger_html = '''
<!-- Mobile menu toggle -->
<button class="mb-toggle" id="mb-toggle" type="button" aria-label="Toggle menu" onclick="mbToggle()">
  <span></span><span></span><span></span>
</button>
<div class="mb-overlay" id="mb-overlay" onclick="mbToggle()"></div>
'''

body_open = re.search(r'<body[^>]*>', html)
if body_open:
    html = html.replace(body_open.group(0), body_open.group(0) + hamburger_html, 1)
    print("  ✅ Hamburger button + overlay added")

# ═══════════════════════════════════════════════════════════════
# STEP 4: Add JavaScript before </body>
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 4: Adding mobile menu JavaScript ...\n")

mobile_js = '''
<script>
function mbToggle(){
  var sb = document.querySelector('.sidebar');
  var btn = document.getElementById('mb-toggle');
  var ov = document.getElementById('mb-overlay');
  if(!sb) return;
  sb.classList.toggle('open');
  if(btn) btn.classList.toggle('active');
  if(ov) ov.classList.toggle('active');
  document.body.style.overflow = sb.classList.contains('open') ? 'hidden' : '';
}
// Close sidebar when nav link clicked on mobile
document.addEventListener('DOMContentLoaded', function(){
  document.querySelectorAll('.nav-a').forEach(function(a){
    a.addEventListener('click', function(){
      if(window.innerWidth <= 900){
        var sb = document.querySelector('.sidebar');
        if(sb && sb.classList.contains('open')){
          mbToggle();
        }
      }
    });
  });
});
// ESC closes
document.addEventListener('keydown', function(e){
  if(e.key === 'Escape'){
    var sb = document.querySelector('.sidebar.open');
    if(sb) mbToggle();
  }
});
</script>
'''

body_close = re.search(r'</body>', html)
if body_close:
    html = html.replace('</body>', mobile_js + '\n</body>', 1)
    print("  ✅ Mobile JavaScript added")

# ═══════════════════════════════════════════════════════════════
# Save
# ═══════════════════════════════════════════════════════════════
with open(BASE_HTML, 'w', encoding='utf-8') as f:
    f.write(html)

print("\n" + "="*70)
print("  ✅ MOBILE FIX V2 APPLIED!")
print("="*70)
print("""
📋 What changed in base.html:
  ✅ Cleaned old failed responsive attempts
  ✅ Added comprehensive responsive CSS (targets exact classes)
  ✅ Added hamburger button (.mb-toggle) - top-left
  ✅ Added overlay (.mb-overlay) - tap to close
  ✅ Added JavaScript (mbToggle function)
  ✅ Auto-close sidebar on link click (mobile)
  ✅ ESC key closes sidebar

📱 Breakpoints:
  • >1100px : Desktop full
  • 900-1100: Tablet (narrower sidebar)
  • 600-900 : Mobile (hamburger menu)
  • 400-600 : Small mobile (tighter)
  • <400    : Tiny (extra compact)

🚀 Restart Flask:
   lsof -ti:5002 | xargs kill -9; python3 app.py

📱 Test on iPhone:
   1. Make sure iPhone + Mac on same WiFi
   2. On iPhone: open http://<MAC_IP>:5002
   3. You should see:
      - Hamburger icon top-left
      - Tap it → sidebar slides in
      - Tap overlay → closes
      - Forms in 1 column
      - Tables scroll horizontally
      - Buttons larger (44px+)
""")
