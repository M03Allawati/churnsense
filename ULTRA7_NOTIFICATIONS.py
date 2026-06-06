"""
🎯 ULTRA 7 — Live Notifications Dropdown
==========================================
Adds a notification bell in the header with live unread count and
dropdown showing recent notifications. Auto-refreshes every 30s.
"""
import os, sys, shutil, ast, re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY = SCRIPT_DIR / "app.py"
BASE_HTML = SCRIPT_DIR / "templates" / "base.html"

print("="*72)
print("  🎯 ULTRA 7 — Live Notifications")
print("="*72 + "\n")

# ═══════════════════════════════════════════════════════════════
# STEP 1: Ensure notifications table exists + add API
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 1: Notifications table + API ...\n")

import subprocess
migration = '''
import pymysql
DB_CONFIG = {
    'host': '127.0.0.1', 'port': 3308,
    'user': 'churn_user', 'password': os.getenv('DB_PASS',''),
    'db': 'churn_db_v2', 'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor, 'autocommit': True,
}
conn = pymysql.connect(**DB_CONFIG)
try:
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                type VARCHAR(50),
                title VARCHAR(200),
                message TEXT,
                link VARCHAR(255),
                is_read TINYINT(1) DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_user_unread (user_id, is_read),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        print('  notifications table OK')
finally:
    conn.close()
print('Done.')
'''

mig_path = SCRIPT_DIR / "_ultra7_mig.py"
with open(mig_path, 'w') as f: f.write(migration)
result = subprocess.run([sys.executable, str(mig_path)], capture_output=True, text=True)
print(result.stdout)
try: mig_path.unlink()
except: pass

# ═══════════════════════════════════════════════════════════════
# STEP 2: Add /api/notifications routes
# ═══════════════════════════════════════════════════════════════
print("\n🔨 Step 2: Adding notification API routes ...\n")

shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak_ultra7'))
with open(APP_PY, 'r') as f:
    code = f.read()

api_routes = '''

# ═══════════════════════════════════════════════════════════════
#  ULTRA 7: Notifications API
# ═══════════════════════════════════════════════════════════════

def push_notification(user_id, type_, title, message, link=None):
    """Helper to create a notification."""
    try:
        execute(
            "INSERT INTO notifications (user_id, type, title, message, link) "
            "VALUES (%s, %s, %s, %s, %s)",
            (user_id, type_, title, message, link)
        )
    except Exception as e:
        log.error(f"push_notification failed: {e}")


@app.route('/api/notifications')
@login_required
def api_notifications():
    """Get recent notifications for current user."""
    uid = session.get('user_id')
    notifs = query(
        "SELECT id, type, title, message, link, is_read, created_at "
        "FROM notifications WHERE user_id=%s "
        "ORDER BY created_at DESC LIMIT 15",
        (uid,)
    ) or []
    # Format datetime
    for n in notifs:
        if n.get('created_at') and hasattr(n['created_at'], 'isoformat'):
            n['created_at'] = n['created_at'].isoformat()
    unread_count = sum(1 for n in notifs if not n.get('is_read'))
    return jsonify({'notifications': notifs, 'unread_count': unread_count})


@app.route('/api/notifications/unread-count')
@login_required
def api_notifications_unread():
    """Get just the unread count (for polling)."""
    uid = session.get('user_id')
    row = query(
        "SELECT COUNT(*) AS cnt FROM notifications WHERE user_id=%s AND is_read=0",
        (uid,), one=True
    )
    return jsonify({'unread_count': (row['cnt'] if row else 0)})


@app.route('/api/notifications/<int:nid>/read', methods=['POST'])
@login_required
def api_notifications_read(nid):
    """Mark a notification as read."""
    uid = session.get('user_id')
    execute("UPDATE notifications SET is_read=1 WHERE id=%s AND user_id=%s", (nid, uid))
    return jsonify({'ok': True})


@app.route('/api/notifications/mark-all-read', methods=['POST'])
@login_required
def api_notifications_mark_all_read():
    """Mark all notifications as read."""
    uid = session.get('user_id')
    execute("UPDATE notifications SET is_read=1 WHERE user_id=%s AND is_read=0", (uid,))
    return jsonify({'ok': True})

'''

if 'def api_notifications():' not in code:
    main_pos = code.find('\nif __name__ ==')
    if main_pos > 0:
        code = code[:main_pos] + api_routes + code[main_pos:]
    else:
        code += api_routes
    print("  ✅ Notification API routes added")

# Validate
try:
    ast.parse(code)
    with open(APP_PY, 'w') as f:
        f.write(code)
    print("  ✅ app.py valid\n")
except SyntaxError as e:
    print(f"  ❌ Syntax: {e.msg}")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# STEP 3: Add notification bell + dropdown to base.html
# ═══════════════════════════════════════════════════════════════
print("🔨 Step 3: Adding notification bell to header ...\n")

shutil.copy(BASE_HTML, BASE_HTML.with_suffix('.html.bak_ultra7'))
with open(BASE_HTML, 'r') as f:
    html = f.read()

bell_html = '''
<!-- ULTRA 7: Notification bell + dropdown -->
<div class="notif-wrapper">
  <button id="notif-bell" class="notif-bell" aria-label="Notifications">
    🔔
    <span id="notif-count" class="notif-count" style="display:none;">0</span>
  </button>
  <div id="notif-dropdown" class="notif-dropdown">
    <div class="notif-head">
      <strong>Notifications</strong>
      <button id="mark-all-read" class="notif-action">Mark all read</button>
    </div>
    <div id="notif-list" class="notif-list">
      <div class="notif-empty">Loading...</div>
    </div>
  </div>
</div>

<style>
.notif-wrapper { position: relative; }
.notif-bell {
  background: var(--s1);
  border: 1px solid var(--bd2);
  border-radius: 8px;
  padding: 0.45rem 0.7rem;
  cursor: pointer;
  font-size: 1.05rem;
  position: relative;
  transition: all 0.15s;
}
.notif-bell:hover { background: var(--s2); }
.notif-count {
  position: absolute;
  top: -4px; right: -4px;
  background: #ef4444;
  color: white;
  font-size: 0.6rem;
  font-weight: 700;
  padding: 0.1rem 0.35rem;
  border-radius: 10px;
  min-width: 16px;
  text-align: center;
}
.notif-dropdown {
  position: absolute;
  top: 100%; right: 0;
  margin-top: 0.4rem;
  width: 340px;
  max-height: 480px;
  background: var(--bg);
  border: 1px solid var(--bd2);
  border-radius: 10px;
  display: none;
  z-index: 1000;
  box-shadow: 0 10px 30px rgba(0,0,0,0.4);
  overflow: hidden;
}
.notif-dropdown.show { display: block; }
.notif-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.7rem 0.9rem;
  border-bottom: 1px solid var(--bd);
  background: var(--s1);
}
.notif-action {
  background: transparent;
  border: none;
  color: var(--ac);
  font-size: 0.72rem;
  cursor: pointer;
  text-decoration: underline;
}
.notif-list {
  max-height: 420px;
  overflow-y: auto;
}
.notif-item {
  padding: 0.7rem 0.9rem;
  border-bottom: 1px solid var(--bd);
  cursor: pointer;
  transition: background 0.15s;
}
.notif-item:hover { background: var(--s2); }
.notif-item.unread { background: rgba(59,130,246,0.05); border-left: 3px solid #3b82f6; }
.ni-title { font-size: 0.82rem; font-weight: 600; color: var(--text); }
.ni-msg { font-size: 0.74rem; color: var(--mut); margin-top: 0.2rem; line-height: 1.4; }
.ni-time { font-size: 0.65rem; color: var(--mut); margin-top: 0.25rem; }
.notif-empty { padding: 1.5rem; text-align: center; color: var(--mut); font-size: 0.8rem; }

@media (max-width: 768px) {
  .notif-dropdown { width: 280px; }
}
</style>

<script>
(function() {
  const bell = document.getElementById('notif-bell');
  const dropdown = document.getElementById('notif-dropdown');
  const countBadge = document.getElementById('notif-count');
  const list = document.getElementById('notif-list');
  const markAll = document.getElementById('mark-all-read');
  if (!bell) return;

  function loadNotifications() {
    fetch('/api/notifications')
      .then(r => r.json())
      .then(data => {
        const notifs = data.notifications || [];
        const unread = data.unread_count || 0;
        
        // Update badge
        if (unread > 0) {
          countBadge.textContent = unread > 9 ? '9+' : unread;
          countBadge.style.display = 'block';
        } else {
          countBadge.style.display = 'none';
        }
        
        // Render list
        if (notifs.length === 0) {
          list.innerHTML = '<div class="notif-empty">No notifications yet</div>';
          return;
        }
        list.innerHTML = notifs.map(n => {
          const unreadClass = n.is_read ? '' : ' unread';
          const link = n.link || '#';
          const time = n.created_at ? new Date(n.created_at).toLocaleString() : '';
          return '<div class="notif-item' + unreadClass + '" data-id="' + n.id + '" data-link="' + link + '">'
            + '<div class="ni-title">' + (n.title || n.type) + '</div>'
            + '<div class="ni-msg">' + (n.message || '') + '</div>'
            + '<div class="ni-time">' + time + '</div>'
            + '</div>';
        }).join('');
        
        // Click handler
        list.querySelectorAll('.notif-item').forEach(item => {
          item.addEventListener('click', function() {
            const id = this.dataset.id;
            const link = this.dataset.link;
            // Mark as read
            fetch('/api/notifications/' + id + '/read', {method: 'POST'});
            // Navigate
            if (link && link !== '#') window.location.href = link;
          });
        });
      })
      .catch(e => { list.innerHTML = '<div class="notif-empty">Failed to load</div>'; });
  }

  function checkUnread() {
    fetch('/api/notifications/unread-count')
      .then(r => r.json())
      .then(data => {
        const c = data.unread_count || 0;
        if (c > 0) {
          countBadge.textContent = c > 9 ? '9+' : c;
          countBadge.style.display = 'block';
        } else {
          countBadge.style.display = 'none';
        }
      })
      .catch(() => {});
  }

  bell.addEventListener('click', function(e) {
    e.stopPropagation();
    dropdown.classList.toggle('show');
    if (dropdown.classList.contains('show')) loadNotifications();
  });

  markAll.addEventListener('click', function(e) {
    e.stopPropagation();
    fetch('/api/notifications/mark-all-read', {method: 'POST'})
      .then(() => loadNotifications());
  });

  document.addEventListener('click', function(e) {
    if (!bell.contains(e.target) && !dropdown.contains(e.target)) {
      dropdown.classList.remove('show');
    }
  });

  // Initial + polling every 30 seconds
  checkUnread();
  setInterval(checkUnread, 30000);
})();
</script>
'''

if 'notif-wrapper' not in html:
    # Try to inject in the header area
    # First try after search bar if it exists
    search_pos = html.find('global-search-wrapper')
    if search_pos > 0:
        # Find the closing </div> of the search wrapper
        # The search wrapper has its inner content first
        # Actually inject AFTER the entire search block (after script close)
        search_script_end = html.find('</script>', search_pos)
        if search_script_end > 0:
            insert_pos = search_script_end + len('</script>')
            html = html[:insert_pos] + bell_html + html[insert_pos:]
            print("  ✅ Notification bell injected after search bar")
    else:
        # Fall back: inject in <header>
        header_pat = re.search(r'<header[^>]*>', html, re.IGNORECASE)
        if header_pat:
            html = html[:header_pat.end()] + bell_html + html[header_pat.end():]
            print("  ✅ Notification bell injected in <header>")

    with open(BASE_HTML, 'w') as f:
        f.write(html)

print("\n" + "="*72)
print("  ✅ ULTRA 7 COMPLETE!")
print("="*72)
print("""
🚀 Test:
   1. Bell appears in header next to search
   2. Click bell → empty list (no notifications yet)
   3. To create test notification, in phpMyAdmin SQL:

      INSERT INTO notifications (user_id, type, title, message, link)
      VALUES (YOUR_ID, 'review', 'New review assigned',
              'You have a new performance review', '/reviews');

   4. Refresh → red badge shows '1' on bell
   5. Click bell → see notification → click → goes to /reviews
""")
