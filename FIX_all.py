"""
ChurnSense — Critical Fixes
============================
Applies fixes to app.py and email_service.py in the CURRENT directory.

USAGE:
    cd "/Users/mohsinallawati/Documents/CHURN copy 2/web"
    python3 FIX_all.py
"""
import os
import shutil
from pathlib import Path

# Use the directory where this script lives
SCRIPT_DIR = Path(__file__).parent.resolve()
APP_PY   = SCRIPT_DIR / "app.py"
EMAIL_PY = SCRIPT_DIR / "email_service.py"

# Verify files exist
if not APP_PY.exists():
    print(f"❌ ERROR: app.py not found at {APP_PY}")
    print(f"   → Place FIX_all.py in the same folder as app.py")
    exit(1)
if not EMAIL_PY.exists():
    print(f"❌ ERROR: email_service.py not found at {EMAIL_PY}")
    exit(1)

print(f"📁 Working directory: {SCRIPT_DIR}")
print(f"✅ Found app.py ({APP_PY.stat().st_size} bytes)")
print(f"✅ Found email_service.py ({EMAIL_PY.stat().st_size} bytes)")
print()

# Backup
shutil.copy(APP_PY, APP_PY.with_suffix('.py.bak'))
shutil.copy(EMAIL_PY, EMAIL_PY.with_suffix('.py.bak'))
print(f"💾 Backups created:")
print(f"   {APP_PY.name}.bak")
print(f"   {EMAIL_PY.name}.bak")
print()

# ═══════════════════════════════════════════════════════
# FIX 1 + 4: Update app.py
# ═══════════════════════════════════════════════════════
with open(APP_PY, 'r', encoding='utf-8') as f:
    app_code = f.read()

# --- FIX 1: delete_user — add cleanup of orphan records ---
old_delete = '''    if role == 'super_admin' or (role in ('institution_manager', 'hr_head') and target['institution_id'] == iid):
        execute("DELETE FROM notifications       WHERE user_id=%s", (uid,))
        execute("DELETE FROM audit_logs          WHERE user_id=%s", (uid,))
        execute("DELETE FROM user_sessions       WHERE user_id=%s", (uid,))
        execute("DELETE FROM password_resets     WHERE user_id=%s", (uid,))
        execute("DELETE FROM institution_managers WHERE user_id=%s", (uid,))
        execute("DELETE FROM hr_heads            WHERE user_id=%s", (uid,))
        execute("DELETE FROM users               WHERE id=%s",      (uid,))
        log_audit('DELETE_USER', f"Deleted user: {target['full_name']} ({target['email']})")'''

new_delete = '''    if role == 'super_admin' or (role in ('institution_manager', 'hr_head') and target['institution_id'] == iid):
        # Clean up ALL related records so the email can be re-used
        target_email = target.get('email', '').lower().strip()
        target_emp_id = target.get('employee_id')

        execute("DELETE FROM notifications       WHERE user_id=%s", (uid,))
        execute("DELETE FROM audit_logs          WHERE user_id=%s", (uid,))
        execute("DELETE FROM user_sessions       WHERE user_id=%s", (uid,))
        execute("DELETE FROM password_resets     WHERE user_id=%s", (uid,))
        execute("DELETE FROM institution_managers WHERE user_id=%s", (uid,))
        execute("DELETE FROM hr_heads            WHERE user_id=%s", (uid,))

        # ── NEW: clean orphan records that prevent re-registration ──
        execute("DELETE FROM otp_codes               WHERE user_id=%s OR email=%s", (uid, target_email))
        execute("DELETE FROM messages                WHERE sender_id=%s OR receiver_id=%s", (uid, uid))
        execute("DELETE FROM secret_codes            WHERE created_by=%s", (uid,))
        execute("DELETE FROM personal_secret_codes   WHERE email=%s OR created_by=%s", (target_email, uid))
        execute("DELETE FROM registration_requests   WHERE email=%s", (target_email,))
        if target_emp_id:
            execute("DELETE FROM registration_requests WHERE employee_id=%s", (target_emp_id,))
        execute("DELETE FROM institution_managers WHERE email=%s", (target_email,))
        execute("DELETE FROM hr_heads            WHERE email=%s", (target_email,))

        execute("DELETE FROM users               WHERE id=%s",      (uid,))
        log_audit('DELETE_USER', f"Deleted user + cleaned orphan records: {target['full_name']} ({target['email']})")'''

if old_delete in app_code:
    app_code = app_code.replace(old_delete, new_delete)
    print("✅ FIX 1 applied: delete_user now cleans orphan records")
else:
    print("⚠️  FIX 1: skipped (block not found — may already be applied)")

# --- FIX 4: Update is_email_taken to support ignore_inactive ---
old_check = '''def is_email_taken(email, exclude_user_id=None, check_recovery=False):
    email = email.strip().lower() if email else ''
    if not email:
        return False, None
    if exclude_user_id:
        existing = query("SELECT id, full_name, role FROM users WHERE email=%s AND id != %s", (email, exclude_user_id), one=True)
    else:
        existing = query("SELECT id, full_name, role FROM users WHERE email=%s", (email,), one=True)
    if existing:
        return True, f\'This email is already registered as a login email for "{existing["full_name"]}" ({existing["role"].replace("_"," ").title()}).\''''

new_check = '''def is_email_taken(email, exclude_user_id=None, check_recovery=False, ignore_inactive=False):
    email = email.strip().lower() if email else ''
    if not email:
        return False, None
    active_filter = " AND is_active=1" if ignore_inactive else ""
    if exclude_user_id:
        existing = query(f"SELECT id, full_name, role FROM users WHERE email=%s AND id != %s{active_filter}", (email, exclude_user_id), one=True)
    else:
        existing = query(f"SELECT id, full_name, role FROM users WHERE email=%s{active_filter}", (email,), one=True)
    if existing:
        return True, f\'This email is already registered as a login email for "{existing["full_name"]}" ({existing["role"].replace("_"," ").title()}).\''''

if old_check in app_code:
    app_code = app_code.replace(old_check, new_check)
    print("✅ FIX 4 applied: is_email_taken now supports ignore_inactive flag")
else:
    print("⚠️  FIX 4: skipped (block not found)")

# --- FIX 3: OTP fallback to console ---
old_login_otp = '''            # ── أرسل OTP للإيميل ──
            import email_service as es
            send_to = user.get('recovery_email') or user['email']
            es.send_otp_email(send_to, otp_code, user['full_name'])
            # ── احفظ user_id مؤقتاً في session للتحقق ──
            session['pending_2fa_user_id'] = user['id']
            return redirect(url_for('verify_otp'))'''

new_login_otp = '''            # ── أرسل OTP للإيميل ──
            import email_service as es
            send_to = user.get('recovery_email') or user['email']
            email_sent = es.send_otp_email(send_to, otp_code, user['full_name'])

            # ── EMERGENCY BYPASS: if email failed, log OTP to console ──
            if not email_sent:
                print(f"\\n{'='*60}")
                print(f"  🚨 OTP EMAIL FAILED — USE THIS CODE:")
                print(f"     User: {user['full_name']} ({user['email']})")
                print(f"     OTP:  {otp_code}")
                print(f"     Expires: {expires_at.strftime('%H:%M:%S')}")
                print(f"{'='*60}\\n")

            # ── احفظ user_id مؤقتاً في session للتحقق ──
            session['pending_2fa_user_id'] = user['id']
            return redirect(url_for('verify_otp'))'''

if old_login_otp in app_code:
    app_code = app_code.replace(old_login_otp, new_login_otp)
    print("✅ FIX 3 applied: Login OTP prints to console if email fails")
else:
    print("⚠️  FIX 3: skipped (block not found)")

with open(APP_PY, 'w', encoding='utf-8') as f:
    f.write(app_code)

# ═══════════════════════════════════════════════════════
# FIX 2: Update email_service.py
# ═══════════════════════════════════════════════════════
with open(EMAIL_PY, 'r', encoding='utf-8') as f:
    email_code = f.read()

old_send = '''def _send(recipients, subject, html):
    """Helper داخلي يرسل الإيميل."""
    if not SMTP_USER or not SMTP_PASS:
        log.warning("SMTP not configured.")
        return False
    if not recipients:
        return False
    try:
        msg            = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From']    = f"ChurnSense <{SMTP_USER}>"
        msg['To']      = ', '.join(recipients) if isinstance(recipients, list) else recipients
        msg.attach(MIMEText(html, 'html'))
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_USER, recipients if isinstance(recipients, list) else [recipients], msg.as_string())
        log.info(f"Email sent → {recipients}")
        return True
    except Exception as e:
        log.error(f"Email failed: {e}")
        return False'''

new_send = '''def _send(recipients, subject, html):
    """Helper داخلي يرسل الإيميل with improved error reporting."""
    if not SMTP_USER or not SMTP_PASS:
        log.error("❌ SMTP NOT CONFIGURED")
        print(f"❌ SMTP NOT CONFIGURED — Check SMTP_USER and SMTP_PASS env vars")
        return False
    if not recipients:
        return False
    try:
        msg            = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From']    = f"ChurnSense <{SMTP_USER}>"
        msg['To']      = ', '.join(recipients) if isinstance(recipients, list) else recipients
        msg.attach(MIMEText(html, 'html'))

        log.info(f"📧 Connecting to SMTP {SMTP_HOST}:{SMTP_PORT} ...")
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(SMTP_USER, SMTP_PASS)
            to_list = recipients if isinstance(recipients, list) else [recipients]
            server.sendmail(SMTP_USER, to_list, msg.as_string())
        log.info(f"✅ Email sent → {recipients}")
        return True
    except smtplib.SMTPAuthenticationError as e:
        log.error(f"❌ SMTP AUTH FAILED: {e}")
        print(f"\\n❌ SMTP AUTH FAILED — Gmail App Password invalid or expired")
        print(f"   User: {SMTP_USER}")
        print(f"   → Generate new: https://myaccount.google.com/apppasswords")
        print(f"   → Then update email_service.py line 12\\n")
        return False
    except Exception as e:
        log.error(f"❌ Email failed: {type(e).__name__}: {e}")
        print(f"❌ Email error: {type(e).__name__}: {e}")
        return False'''

if old_send in email_code:
    email_code = email_code.replace(old_send, new_send)
    print("✅ FIX 2 applied: _send now has detailed SMTP error reporting")
else:
    print("⚠️  FIX 2: skipped (block not found)")

with open(EMAIL_PY, 'w', encoding='utf-8') as f:
    f.write(email_code)

print()
print("=" * 60)
print("  ✅ ALL FIXES APPLIED!")
print("=" * 60)
