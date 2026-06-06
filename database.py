import os

import pymysql
import pymysql.cursors
from flask import g

DB_CONFIG = {
    'host'       : os.environ.get('DB_HOST', '127.0.0.1'),
    'port'       : int(os.environ.get('DB_PORT', 3308)),
    'user'       : os.environ.get('DB_USER', 'churn_user'),
    'password'   : os.environ.get('DB_PASS', os.getenv('DB_PASS','')),
    'db'         : os.environ.get('DB_NAME', 'churn_db_v2'),
    'charset'    : 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit' : True,
}

def get_db():
    if 'db' not in g:
        g.db = pymysql.connect(**DB_CONFIG)
    return g.db

def close_db(e=None):
    db = g.pop('db', None)
    if db:
        db.close()

def query(sql, args=None, one=False):
    cur = get_db().cursor()
    cur.execute(sql, args or ())
    return cur.fetchone() if one else cur.fetchall()

def execute(sql, args=None):
    cur = get_db().cursor()
    cur.execute(sql, args or ())
    return cur.lastrowid

# ── User helpers ──────────────────────────────
def get_user_by_email(email):
    return query("SELECT * FROM users WHERE email=%s", (email,), one=True)

def get_user_by_id(uid):
    return query("SELECT * FROM users WHERE id=%s", (uid,), one=True)

def get_unread_notifications(user_id):
    return query(
        "SELECT * FROM notifications WHERE user_id=%s AND is_read=0 ORDER BY created_at DESC LIMIT 20",
        (user_id,)
    )

def create_notification(user_id, institution_id, title, message):
    execute(
        "INSERT INTO notifications (user_id, institution_id, title, message) VALUES (%s,%s,%s,%s)",
        (user_id, institution_id, title, message)
    )

def log_audit(user_id, institution_id, action, detail='', ip=''):
    pass  # سنضيفه لاحقاً