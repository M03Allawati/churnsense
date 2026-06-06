import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

log = logging.getLogger(__name__)

SMTP_HOST = os.environ.get('SMTP_HOST', 'smtp.gmail.com')
SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
SMTP_USER = os.environ.get('SMTP_USER', 'churnsense.oman@gmail.com')
SMTP_PASS = os.environ.get('SMTP_PASS', 'hmozxzokjpnpvdwd')

RISK_COLORS = {
    'LOW'     : '#22c55e',
    'MEDIUM'  : '#eab308',
    'HIGH'    : '#f97316',
    'CRITICAL': '#ef4444',
}

ROLE_COLORS = {
    'super_admin'         : '#8b5cf6',
    'institution_manager' : '#3b82f6',
    'hr_head'             : '#eab308',
    'hr_officer'         : '#22c55e',
}

ROLE_LABELS = {
    'super_admin'         : 'Super Admin',
    'institution_manager' : 'Institution Manager',
    'hr_head'             : 'HR Head',
    'hr_officer'         : 'HR Officer',
}

def _send(recipients, subject, html):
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
        print(f"\n❌ SMTP AUTH FAILED — Gmail App Password invalid or expired")
        print(f"   User: {SMTP_USER}")
        print(f"   → Generate new: https://myaccount.google.com/apppasswords")
        print(f"   → Then update email_service.py line 12\n")
        return False
    except Exception as e:
        log.error(f"❌ Email failed: {type(e).__name__}: {e}")
        print(f"❌ Email error: {type(e).__name__}: {e}")
        return False


# ══════════════════════════════════════════════
#  1. RESET PASSWORD EMAIL
# ══════════════════════════════════════════════
def send_reset_email(recipient_email, reset_url, full_name):
    html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:500px;margin:32px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.08);">
  <div style="background:#0f172a;padding:24px 32px;">
    <h1 style="color:#fff;margin:0;font-size:20px;font-weight:700;">Churn<span style="color:#3b82f6;">Sense</span></h1>
    <p style="color:#64748b;margin:4px 0 0;font-size:12px;">Password Reset Request</p>
  </div>
  <div style="padding:32px;">
    <p style="color:#475569;font-size:14px;margin:0 0 16px;">Hi <strong>{full_name}</strong>,</p>
    <p style="color:#475569;font-size:14px;margin:0 0 24px;">
      We received a request to reset your ChurnSense password.
    </p>
    <div style="text-align:center;margin:24px 0;">
      <a href="{reset_url}" style="background:#3b82f6;color:#fff;padding:12px 32px;border-radius:10px;text-decoration:none;font-weight:700;font-size:14px;display:inline-block;">
        🔒 Reset My Password
      </a>
    </div>
    <p style="color:#94a3b8;font-size:12px;margin:16px 0 0;text-align:center;">
      This link expires in 24 hours.
    </p>
  </div>
  <div style="background:#f8fafc;padding:14px 32px;border-top:1px solid #e2e8f0;text-align:center;">
    <p style="margin:0;color:#94a3b8;font-size:10px;">ChurnSense — For internal HR use only</p>
  </div>
</div>
</body>
</html>"""
    return _send(recipient_email, 'ChurnSense — Reset Your Password', html)


# ══════════════════════════════════════════════
#  2. PREDICTION EMAIL
# ══════════════════════════════════════════════
def send_prediction_email(recipients, prediction, institution_name, created_by_name):
    risk_color  = RISK_COLORS.get(prediction['risk_level'], '#64748b')
    churn_label = 'Likely to CHURN' if prediction['churn_result'] == 'Yes' else 'Likely to STAY'
    churn_color = '#ef4444' if prediction['churn_result'] == 'Yes' else '#22c55e'

    html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:600px;margin:32px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.08);">
  <div style="background:#0f172a;padding:24px 32px;">
    <h1 style="color:#fff;margin:0;font-size:20px;font-weight:700;">Churn<span style="color:#3b82f6;">Sense</span></h1>
    <p style="color:#64748b;margin:4px 0 0;font-size:12px;">Employee Retention Intelligence</p>
  </div>
  <div style="background:#1e293b;padding:8px 32px;">
    <p style="color:#94a3b8;margin:0;font-size:11px;letter-spacing:.08em;text-transform:uppercase;">{institution_name}</p>
  </div>
  <div style="padding:28px 32px;">
    <p style="color:#475569;font-size:13px;margin:0 0 20px;">
      A new prediction was submitted by <strong>{created_by_name}</strong>.
    </p>
    <div style="background:#f8fafc;border:1.5px solid {churn_color};border-radius:12px;padding:18px 22px;margin-bottom:20px;text-align:center;">
      <p style="margin:0 0 4px;color:#64748b;font-size:11px;text-transform:uppercase;letter-spacing:.08em;">Prediction Result</p>
      <h2 style="margin:0;color:{churn_color};font-size:22px;font-weight:700;">{churn_label}</h2>
      <p style="margin:8px 0 0;color:#475569;font-size:13px;">
        Probability: <strong style="color:{churn_color};">{prediction['probability']}%</strong>
        &nbsp;
        <span style="background:{risk_color}22;color:{risk_color};padding:2px 10px;border-radius:99px;font-size:11px;font-weight:600;">
          {prediction['risk_level']} RISK
        </span>
      </p>
    </div>
    <table style="width:100%;border-collapse:collapse;font-size:12px;">
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:7px 0;color:#64748b;width:45%;">Employee Name</td>
        <td style="padding:7px 0;color:#1e293b;font-weight:500;">{prediction.get('employee_name','—')}</td>
      </tr>
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:7px 0;color:#64748b;">Department</td>
        <td style="padding:7px 0;color:#1e293b;font-weight:500;">{prediction.get('department','—')}</td>
      </tr>
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:7px 0;color:#64748b;">Age</td>
        <td style="padding:7px 0;color:#1e293b;font-weight:500;">{prediction.get('age','—')}</td>
      </tr>
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:7px 0;color:#64748b;">Salary</td>
        <td style="padding:7px 0;color:#1e293b;font-weight:500;">OMR {prediction.get('salary','—')}</td>
      </tr>
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:7px 0;color:#64748b;">Overtime</td>
        <td style="padding:7px 0;color:#1e293b;font-weight:500;">{prediction.get('overtime','—')}</td>
      </tr>
      <tr>
        <td style="padding:7px 0;color:#64748b;">Performance</td>
        <td style="padding:7px 0;color:#1e293b;font-weight:500;">{prediction.get('performance_rating','—')}/4</td>
      </tr>
    </table>
    <div style="background:#eff6ff;border-left:4px solid #3b82f6;border-radius:0 8px 8px 0;padding:12px 16px;margin-top:20px;">
      <p style="margin:0;color:#1e40af;font-size:12px;font-weight:500;">Recommended Action</p>
      <p style="margin:5px 0 0;color:#1d4ed8;font-size:12px;">{prediction.get('advice','')}</p>
    </div>
  </div>
  <div style="background:#f8fafc;padding:14px 32px;border-top:1px solid #e2e8f0;text-align:center;">
    <p style="margin:0;color:#94a3b8;font-size:10px;">ChurnSense — For internal HR use only — {institution_name}</p>
  </div>
</div>
</body>
</html>"""

    subject = f"[ChurnSense] {'⚠️ CRITICAL' if prediction['risk_level']=='CRITICAL' else '📊'} Churn Alert — {prediction.get('employee_name','Employee')} ({prediction['risk_level']} Risk)"
    return _send(recipients, subject, html)


# ══════════════════════════════════════════════
#  3. ✅ LOGIN ALERT — Cascading System
# ══════════════════════════════════════════════
def send_login_alert(user, institution_name, ip_address, login_time, supervisors):
    """
    يرسل إيميل login alert للمستخدم نفسه + مشرفيه + Super Admin
    user: dict من جدول users
    supervisors: list of dicts [{'email': ..., 'full_name': ..., 'role': ...}]
    """
    role        = user.get('role', '')
    role_label  = ROLE_LABELS.get(role, role)
    role_color  = ROLE_COLORS.get(role, '#64748b')
    full_name   = user.get('full_name', '—')
    email       = user.get('email', '—')
    time_str    = login_time.strftime('%d %b %Y — %I:%M %p') if login_time else '—'

    html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:520px;margin:32px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.08);">

  <!-- Header -->
  <div style="background:#0f172a;padding:22px 32px;display:flex;align-items:center;">
    <div>
      <h1 style="color:#fff;margin:0;font-size:18px;font-weight:700;">Churn<span style="color:#3b82f6;">Sense</span></h1>
      <p style="color:#64748b;margin:3px 0 0;font-size:11px;">Security Login Alert</p>
    </div>
  </div>

  <!-- Alert Banner -->
  <div style="background:#22c55e15;border-bottom:2px solid #22c55e;padding:14px 32px;display:flex;align-items:center;gap:10px;">
    <span style="font-size:20px;">✅</span>
    <div>
      <p style="margin:0;color:#15803d;font-size:13px;font-weight:700;">Successful Login Detected</p>
      <p style="margin:2px 0 0;color:#16a34a;font-size:11px;">{time_str}</p>
    </div>
  </div>

  <!-- User Info -->
  <div style="padding:24px 32px;">
    <table style="width:100%;border-collapse:collapse;font-size:13px;">
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:9px 0;color:#64748b;width:40%;">👤 Full Name</td>
        <td style="padding:9px 0;color:#0f172a;font-weight:600;">{full_name}</td>
      </tr>
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:9px 0;color:#64748b;">🎭 Role</td>
        <td style="padding:9px 0;">
          <span style="background:{role_color}20;color:{role_color};padding:2px 10px;border-radius:99px;font-size:11px;font-weight:600;">
            {role_label}
          </span>
        </td>
      </tr>
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:9px 0;color:#64748b;">🏛️ Institution</td>
        <td style="padding:9px 0;color:#0f172a;font-weight:500;">{institution_name}</td>
      </tr>
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:9px 0;color:#64748b;">📧 Email</td>
        <td style="padding:9px 0;color:#0f172a;font-weight:500;">{email}</td>
      </tr>
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:9px 0;color:#64748b;">🕐 Time</td>
        <td style="padding:9px 0;color:#0f172a;font-weight:500;">{time_str}</td>
      </tr>
      <tr>
        <td style="padding:9px 0;color:#64748b;">🌐 IP Address</td>
        <td style="padding:9px 0;color:#0f172a;font-weight:500;">{ip_address or '—'}</td>
      </tr>
    </table>

    <!-- Warning -->
    <div style="background:#fef2f2;border:1px solid #fecaca;border-radius:10px;padding:12px 16px;margin-top:20px;">
      <p style="margin:0;color:#dc2626;font-size:12px;font-weight:600;">⚠️ Security Notice</p>
      <p style="margin:6px 0 0;color:#b91c1c;font-size:11px;line-height:1.6;">
        If you did not perform this login, please contact your administrator immediately and change your password.
      </p>
    </div>
  </div>

  <!-- Footer -->
  <div style="background:#f8fafc;padding:14px 32px;border-top:1px solid #e2e8f0;text-align:center;">
    <p style="margin:0;color:#94a3b8;font-size:10px;">
      ChurnSense Security System — Automated Alert — Do not reply
    </p>
  </div>
</div>
</body>
</html>"""

    # ── إرسال للمستخدم نفسه ──
    user_email = user.get('recovery_email') or user.get('email')
    if user_email:
        _send(
            [user_email],
            f'✅ ChurnSense — Login Alert: {full_name}',
            html
        )

    # ── إرسال للمشرفين ──
    supervisor_emails = []
    for s in (supervisors or []):
        e = s.get('recovery_email') or s.get('email')
        if e and e not in supervisor_emails:
            supervisor_emails.append(e)

    if supervisor_emails:
        supervisor_html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:520px;margin:32px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.08);">
  <div style="background:#0f172a;padding:22px 32px;">
    <h1 style="color:#fff;margin:0;font-size:18px;font-weight:700;">Churn<span style="color:#3b82f6;">Sense</span></h1>
    <p style="color:#64748b;margin:3px 0 0;font-size:11px;">Staff Login Notification</p>
  </div>
  <div style="background:#3b82f615;border-bottom:2px solid #3b82f6;padding:14px 32px;">
    <p style="margin:0;color:#1d4ed8;font-size:13px;font-weight:700;">🔔 Staff Member Logged In</p>
    <p style="margin:2px 0 0;color:#3b82f6;font-size:11px;">{time_str}</p>
  </div>
  <div style="padding:24px 32px;">
    <table style="width:100%;border-collapse:collapse;font-size:13px;">
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:9px 0;color:#64748b;width:40%;">👤 Name</td>
        <td style="padding:9px 0;color:#0f172a;font-weight:600;">{full_name}</td>
      </tr>
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:9px 0;color:#64748b;">🎭 Role</td>
        <td style="padding:9px 0;">
          <span style="background:{role_color}20;color:{role_color};padding:2px 10px;border-radius:99px;font-size:11px;font-weight:600;">{role_label}</span>
        </td>
      </tr>
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:9px 0;color:#64748b;">🏛️ Institution</td>
        <td style="padding:9px 0;color:#0f172a;font-weight:500;">{institution_name}</td>
      </tr>
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:9px 0;color:#64748b;">📧 Email</td>
        <td style="padding:9px 0;color:#0f172a;font-weight:500;">{email}</td>
      </tr>
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:9px 0;color:#64748b;">🕐 Time</td>
        <td style="padding:9px 0;color:#0f172a;font-weight:500;">{time_str}</td>
      </tr>
      <tr>
        <td style="padding:9px 0;color:#64748b;">🌐 IP</td>
        <td style="padding:9px 0;color:#0f172a;font-weight:500;">{ip_address or '—'}</td>
      </tr>
    </table>
  </div>
  <div style="background:#f8fafc;padding:14px 32px;border-top:1px solid #e2e8f0;text-align:center;">
    <p style="margin:0;color:#94a3b8;font-size:10px;">ChurnSense — Automated Staff Activity Alert</p>
  </div>
</div>
</body>
</html>"""
        _send(
            supervisor_emails,
            f'🔔 ChurnSense — {role_label} Login: {full_name}',
            supervisor_html
        )

    return True


# ══════════════════════════════════════════════
#  4. ✅ INVITATION EMAIL
# ══════════════════════════════════════════════
def send_invitation_email(recipient_email, full_name, role, institution_name, invite_url, invited_by_name):
    """
    يرسل إيميل دعوة للمستخدم الجديد
    """
    role_label = ROLE_LABELS.get(role, role)
    role_color = ROLE_COLORS.get(role, '#64748b')

    html = f"""

<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:520px;margin:32px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.08);">

  <!-- Header -->
  <div style="background:#0f172a;padding:24px 32px;">
    <h1 style="color:#fff;margin:0;font-size:20px;font-weight:700;">Churn<span style="color:#3b82f6;">Sense</span></h1>
    <p style="color:#64748b;margin:4px 0 0;font-size:12px;">You've been invited!</p>
  </div>

  <!-- Welcome Banner -->
  <div style="background:linear-gradient(135deg,#1e3a5f,#1e293b);padding:28px 32px;text-align:center;">
    <p style="margin:0 0 8px;color:#93c5fd;font-size:12px;letter-spacing:.1em;text-transform:uppercase;">Welcome to ChurnSense</p>
    <h2 style="margin:0;color:#fff;font-size:22px;font-weight:700;">Hi {full_name}! 👋</h2>
    <p style="margin:10px 0 0;color:#94a3b8;font-size:13px;">
      You've been invited to join <strong style="color:#fff;">{institution_name}</strong>
    </p>
    <div style="margin:12px auto 0;display:inline-block;background:{role_color}25;border:1px solid {role_color}50;border-radius:99px;padding:4px 16px;">
      <span style="color:{role_color};font-size:12px;font-weight:600;">{role_label}</span>
    </div>
  </div>

  <!-- Body -->
  <div style="padding:28px 32px;">
    <p style="color:#475569;font-size:13px;margin:0 0 10px;">
      <strong>{invited_by_name}</strong> has invited you to join ChurnSense — an AI-powered HR Officer Churn Prediction Platform.
    </p>
    <p style="color:#475569;font-size:13px;margin:0 0 24px;">
      Click the button below to activate your account and set your password:
    </p>

    <!-- CTA Button -->
    <div style="text-align:center;margin:24px 0;">
      <a href="{invite_url}"
         style="background:#3b82f6;color:#fff;padding:14px 36px;border-radius:10px;text-decoration:none;font-weight:700;font-size:14px;display:inline-block;letter-spacing:.02em;">
        🚀 Activate My Account
      </a>
    </div>

    <!-- Details -->
    <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:16px 20px;margin-top:20px;">
      <p style="margin:0 0 8px;color:#475569;font-size:12px;font-weight:600;">Your Account Details:</p>
      <table style="width:100%;font-size:12px;">
        <tr>
          <td style="color:#64748b;padding:4px 0;width:40%;">Institution</td>
          <td style="color:#0f172a;font-weight:500;">{institution_name}</td>
        </tr>
        <tr>
          <td style="color:#64748b;padding:4px 0;">Role</td>
          <td style="color:{role_color};font-weight:600;">{role_label}</td>
        </tr>
        <tr>
          <td style="color:#64748b;padding:4px 0;">Email</td>
          <td style="color:#0f172a;font-weight:500;">{recipient_email}</td>
        </tr>
      </table>
    </div>

    <!-- Expiry Warning -->
    <div style="background:#fefce8;border:1px solid #fde047;border-radius:10px;padding:12px 16px;margin-top:16px;">
      <p style="margin:0;color:#854d0e;font-size:12px;">
        ⏰ <strong>This invitation expires in 48 hours.</strong>
        If you did not expect this email, you can safely ignore it.
      </p>
    </div>
  </div>

  <!-- Footer -->
  <div style="background:#f8fafc;padding:14px 32px;border-top:1px solid #e2e8f0;text-align:center;">
    <p style="margin:0;color:#94a3b8;font-size:10px;">
      ChurnSense — ML-Powered HR Analytics Platform — For internal use only
    </p>
  </div>
</div>
</body>
</html>"""

    return _send(
        [recipient_email],
        f'🎉 You\'re invited to join ChurnSense as {role_label}',
        html
    )



# ══════════════════════════════════════════════
#  5. ✅ OTP VERIFICATION EMAIL
# ══════════════════════════════════════════════
def send_otp_email(recipient_email, full_name, otp_code, purpose='login'):
    purpose_label = 'Login Verification' if purpose == 'login' else 'Email Verification'
    html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:500px;margin:32px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.08);">
  <div style="background:#0f172a;padding:24px 32px;">
    <h1 style="color:#fff;margin:0;font-size:20px;font-weight:700;">Churn<span style="color:#3b82f6;">Sense</span></h1>
    <p style="color:#64748b;margin:4px 0 0;font-size:12px;">{purpose_label}</p>
  </div>
  <div style="padding:32px;">
    <p style="color:#475569;font-size:14px;margin:0 0 16px;">Hi <strong>{full_name}</strong>,</p>
    <p style="color:#475569;font-size:14px;margin:0 0 24px;">
      Your verification code is:
    </p>
    <div style="text-align:center;margin:24px 0;">
      <div style="display:inline-block;background:#f8fafc;border:2px solid #3b82f6;border-radius:16px;padding:20px 40px;">
        <span style="font-size:36px;font-weight:800;letter-spacing:12px;color:#0f172a;font-family:monospace;">{otp_code}</span>
      </div>
    </div>
    <p style="color:#94a3b8;font-size:12px;margin:16px 0 0;text-align:center;">
      ⏰ This code expires in <strong>10 minutes</strong>.
    </p>
    <p style="color:#94a3b8;font-size:12px;margin:8px 0 0;text-align:center;">
      If you didn't request this, ignore this email.
    </p>
  </div>
  <div style="background:#f8fafc;padding:14px 32px;border-top:1px solid #e2e8f0;text-align:center;">
    <p style="margin:0;color:#94a3b8;font-size:10px;">ChurnSense — For internal HR use only</p>
  </div>
</div>
</body>
</html>"""
    return _send(
        [recipient_email],
        f'🔐 ChurnSense — Your verification code: {otp_code}',
        html
    )


# ══════════════════════════════════════════════
#  6. ✅ PENDING APPROVAL NOTIFICATION
# ══════════════════════════════════════════════
def send_approval_notification(recipient_email, hr_name, employee_name, employee_id, institution_name, review_url):
    html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:520px;margin:32px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.08);">
  <div style="background:#0f172a;padding:24px 32px;">
    <h1 style="color:#fff;margin:0;font-size:20px;font-weight:700;">Churn<span style="color:#3b82f6;">Sense</span></h1>
    <p style="color:#64748b;margin:4px 0 0;font-size:12px;">New Registration Request</p>
  </div>
  <div style="background:#eab30815;border-bottom:2px solid #eab308;padding:14px 32px;">
    <p style="margin:0;color:#854d0e;font-size:13px;font-weight:700;">⏳ New Employee Registration Pending</p>
  </div>
  <div style="padding:24px 32px;">
    <p style="color:#475569;font-size:13px;margin:0 0 16px;">Hi <strong>{hr_name}</strong>,</p>
    <p style="color:#475569;font-size:13px;margin:0 0 20px;">
      A new employee has registered and is awaiting your approval:
    </p>
    <table style="width:100%;border-collapse:collapse;font-size:13px;">
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:9px 0;color:#64748b;width:40%;">👤 Name</td>
        <td style="padding:9px 0;color:#0f172a;font-weight:600;">{employee_name}</td>
      </tr>
      <tr style="border-bottom:1px solid #f1f5f9;">
        <td style="padding:9px 0;color:#64748b;">🪪 Employee ID</td>
        <td style="padding:9px 0;color:#0f172a;font-weight:500;">{employee_id}</td>
      </tr>
      <tr>
        <td style="padding:9px 0;color:#64748b;">🏛️ Institution</td>
        <td style="padding:9px 0;color:#0f172a;font-weight:500;">{institution_name}</td>
      </tr>
    </table>
    <div style="text-align:center;margin:24px 0;">
      <a href="{review_url}" style="background:#3b82f6;color:#fff;padding:12px 32px;border-radius:10px;text-decoration:none;font-weight:700;font-size:14px;display:inline-block;">
        👀 Review Registration
      </a>
    </div>
  </div>
  <div style="background:#f8fafc;padding:14px 32px;border-top:1px solid #e2e8f0;text-align:center;">
    <p style="margin:0;color:#94a3b8;font-size:10px;">ChurnSense — Automated Notification</p>
  </div>
</div>
</body>
</html>"""
    return _send(
        [recipient_email],
        f'⏳ ChurnSense — New Registration: {employee_name} ({employee_id})',
        html
    )


# ══════════════════════════════════════════════
#  7. ✅ APPROVAL/REJECTION EMAIL TO EMPLOYEE
# ══════════════════════════════════════════════
def send_registration_result(recipient_email, full_name, approved, institution_name, reason=''):
    status_color  = '#22c55e' if approved else '#ef4444'
    status_label  = 'Approved ✅' if approved else 'Rejected ❌'
    status_msg    = (
        'Your account has been approved! You can now sign in to ChurnSense.'
        if approved else
        f'Unfortunately your registration was not approved. {reason}'
    )
    html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:500px;margin:32px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.08);">
  <div style="background:#0f172a;padding:24px 32px;">
    <h1 style="color:#fff;margin:0;font-size:20px;font-weight:700;">Churn<span style="color:#3b82f6;">Sense</span></h1>
    <p style="color:#64748b;margin:4px 0 0;font-size:12px;">Registration Update</p>
  </div>
  <div style="background:{status_color}15;border-bottom:2px solid {status_color};padding:14px 32px;">
    <p style="margin:0;color:{status_color};font-size:13px;font-weight:700;">Registration {status_label}</p>
  </div>
  <div style="padding:24px 32px;">
    <p style="color:#475569;font-size:13px;margin:0 0 16px;">Hi <strong>{full_name}</strong>,</p>
    <p style="color:#475569;font-size:13px;margin:0 0 24px;">{status_msg}</p>
    {'<div style="text-align:center;"><a href="/login" style="background:#3b82f6;color:#fff;padding:12px 32px;border-radius:10px;text-decoration:none;font-weight:700;font-size:14px;display:inline-block;">🚀 Sign In Now</a></div>' if approved else ''}
  </div>
  <div style="background:#f8fafc;padding:14px 32px;border-top:1px solid #e2e8f0;text-align:center;">
    <p style="margin:0;color:#94a3b8;font-size:10px;">ChurnSense — {institution_name}</p>
  </div>
</div>
</body>
</html>"""
    return _send(
        [recipient_email],
        f'ChurnSense — Registration {status_label}',
        html
    )

# ══════════════════════════════════════════════
#  OTP EMAIL — 2FA Verification
# ══════════════════════════════════════════════
def send_otp_email(recipient_email, otp_code, full_name):
    html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:480px;margin:32px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.08);">
  <div style="background:#0f172a;padding:24px 32px;">
    <h1 style="color:#fff;margin:0;font-size:20px;font-weight:700;">Churn<span style="color:#3b82f6;">Sense</span></h1>
    <p style="color:#64748b;margin:4px 0 0;font-size:12px;">Two-Factor Authentication</p>
  </div>
  <div style="padding:32px;text-align:center;">
    <p style="color:#475569;font-size:14px;margin:0 0 8px;">Hi <strong>{full_name}</strong>,</p>
    <p style="color:#475569;font-size:13px;margin:0 0 28px;">Use the code below to complete your sign in:</p>
    <div style="background:#f8fafc;border:2px dashed #3b82f6;border-radius:14px;padding:24px;margin:0 auto 24px;display:inline-block;min-width:200px;">
      <div style="font-size:42px;font-weight:900;letter-spacing:12px;color:#0f172a;font-family:monospace;">{otp_code}</div>
    </div>
    <p style="color:#94a3b8;font-size:12px;margin:0 0 8px;">⏰ This code expires in <strong>10 minutes</strong></p>
    <p style="color:#94a3b8;font-size:12px;margin:0;">If you didn't try to sign in, ignore this email.</p>
    <div style="background:#fef2f2;border:1px solid #fecaca;border-radius:10px;padding:12px 16px;margin-top:20px;text-align:left;">
      <p style="margin:0;color:#dc2626;font-size:12px;">⚠️ Never share this code with anyone. ChurnSense will never ask for your code.</p>
    </div>
  </div>
  <div style="background:#f8fafc;padding:14px 32px;border-top:1px solid #e2e8f0;text-align:center;">
    <p style="margin:0;color:#94a3b8;font-size:10px;">ChurnSense Security — Automated Message</p>
  </div>
</div>
</body>
</html>"""
    return _send(
        [recipient_email],
        '🔐 ChurnSense — Your Login Code',
        html
    )

# ══════════════════════════════════════════════
#  APPROVAL EMAIL
# ══════════════════════════════════════════════
def send_approval_email(recipient_email, full_name, institution_name):
    html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:500px;margin:32px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.08);">
  <div style="background:#0f172a;padding:24px 32px;">
    <h1 style="color:#fff;margin:0;font-size:20px;font-weight:700;">Churn<span style="color:#3b82f6;">Sense</span></h1>
    <p style="color:#64748b;margin:4px 0 0;font-size:12px;">Registration Approved</p>
  </div>
  <div style="padding:32px;text-align:center;">
    <div style="font-size:3rem;margin-bottom:1rem;">✅</div>
    <h2 style="font-family:'Segoe UI',sans-serif;font-size:1.1rem;color:#0f172a;margin-bottom:.5rem;">Your Registration is Approved!</h2>
    <p style="color:#475569;font-size:14px;margin:0 0 8px;">Hi <strong>{full_name}</strong>,</p>
    <p style="color:#475569;font-size:13px;margin:0 0 24px;">
      Your registration for <strong>{institution_name}</strong> has been approved.
      You can now sign in to ChurnSense!
    </p>
    <div style="background:#f0fdf4;border:1px solid #bbf7d0;border-radius:10px;padding:16px;margin-bottom:20px;">
      <p style="margin:0;color:#15803d;font-size:13px;font-weight:600;">🎉 Welcome to the team!</p>
    </div>
  </div>
  <div style="background:#f8fafc;padding:14px 32px;border-top:1px solid #e2e8f0;text-align:center;">
    <p style="margin:0;color:#94a3b8;font-size:10px;">ChurnSense — For internal HR use only</p>
  </div>
</div>
</body>
</html>"""
    return _send([recipient_email], '✅ ChurnSense — Registration Approved!', html)


# ══════════════════════════════════════════════
#  REJECTION EMAIL
# ══════════════════════════════════════════════
def send_rejection_email(recipient_email, full_name, institution_name, reason=''):
    html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:500px;margin:32px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.08);">
  <div style="background:#0f172a;padding:24px 32px;">
    <h1 style="color:#fff;margin:0;font-size:20px;font-weight:700;">Churn<span style="color:#3b82f6;">Sense</span></h1>
    <p style="color:#64748b;margin:4px 0 0;font-size:12px;">Registration Update</p>
  </div>
  <div style="padding:32px;text-align:center;">
    <div style="font-size:3rem;margin-bottom:1rem;">❌</div>
    <h2 style="font-family:'Segoe UI',sans-serif;font-size:1.1rem;color:#0f172a;margin-bottom:.5rem;">Registration Not Approved</h2>
    <p style="color:#475569;font-size:14px;margin:0 0 8px;">Hi <strong>{full_name}</strong>,</p>
    <p style="color:#475569;font-size:13px;margin:0 0 20px;">
      Your registration for <strong>{institution_name}</strong> was not approved.
    </p>
    {f'<div style="background:#fef2f2;border:1px solid #fecaca;border-radius:10px;padding:14px;margin-bottom:20px;text-align:left;"><p style="margin:0;color:#dc2626;font-size:12px;"><strong>Reason:</strong> {reason}</p></div>' if reason else ''}
    <p style="color:#94a3b8;font-size:12px;">Please contact your HR Head for more information.</p>
  </div>
  <div style="background:#f8fafc;padding:14px 32px;border-top:1px solid #e2e8f0;text-align:center;">
    <p style="margin:0;color:#94a3b8;font-size:10px;">ChurnSense — For internal HR use only</p>
  </div>
</div>
</body>
</html>"""
    return _send([recipient_email], '❌ ChurnSense — Registration Update', html)

# ══════════════════════════════════════════════
#  ANNOUNCEMENT EMAIL
# ══════════════════════════════════════════════
def send_announcement_email(recipients, title, content, institution_name, sender_name):
    """
    يرسل الإعلان لقائمة من الموظفين
    recipients: list of (full_name, email)
    """
    sent_count = 0
    for full_name, email in recipients:
        html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:520px;margin:32px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.08);">

  <!-- HEADER -->
  <div style="background:#0f172a;padding:24px 32px;border-bottom:3px solid #3b82f6;">
    <h1 style="color:#fff;margin:0;font-size:20px;font-weight:700;">
      Churn<span style="color:#3b82f6;">Sense</span>
    </h1>
    <p style="color:#64748b;margin:4px 0 0;font-size:12px;">HR Announcement · {institution_name}</p>
  </div>

  <!-- BODY -->
  <div style="padding:28px 32px;">
    <p style="color:#64748b;font-size:14px;margin:0 0 6px;">Hi <strong style="color:#0f172a;">{full_name}</strong>,</p>
    <p style="color:#64748b;font-size:13px;margin:0 0 20px;">
      You have a new announcement from <strong>{institution_name}</strong> HR:
    </p>

    <!-- ANNOUNCEMENT BOX -->
    <div style="background:#f8fafc;border:1px solid #e2e8f0;border-left:4px solid #3b82f6;border-radius:10px;padding:18px 20px;margin-bottom:20px;">
      <h2 style="color:#0f172a;font-size:16px;font-weight:700;margin:0 0 10px;">
        📢 {title}
      </h2>
      {f'<p style="color:#475569;font-size:14px;line-height:1.7;margin:0;">{content}</p>' if content else ''}
    </div>

    <p style="color:#94a3b8;font-size:12px;margin:0;">
      Posted by <strong>{sender_name}</strong> · {institution_name} HR Department
    </p>
  </div>

  <!-- FOOTER -->
  <div style="background:#f8fafc;padding:14px 32px;border-top:1px solid #e2e8f0;text-align:center;">
    <p style="margin:0;color:#94a3b8;font-size:10px;">
      ChurnSense · {institution_name} · For internal HR use only
    </p>
  </div>

</div>
</body>
</html>"""
        result = _send([email], f"📢 {institution_name} — {title}", html)
        if result:
            sent_count += 1

    return sent_count

# ══════════════════════════════════════════════
#  8. ✅ PERSONAL SECRET CODE EMAIL
# ══════════════════════════════════════════════
def send_personal_code_email(recipient_email, full_name, personal_code, institution_name,
                              sender_name, register_url, expires_hours=72):
    """
    يرسل الكود السري الشخصي للموظف:
    - الكود مرتبط بإيميله فقط
    - استخدام مرة واحدة
    - ينتهي خلال expires_hours ساعة
    """
    html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:540px;margin:32px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.10);">

  <!-- HEADER -->
  <div style="background:#0f172a;padding:24px 32px;border-bottom:3px solid #3b82f6;">
    <h1 style="color:#fff;margin:0;font-size:20px;font-weight:700;">
      Churn<span style="color:#3b82f6;">Sense</span>
    </h1>
    <p style="color:#64748b;margin:4px 0 0;font-size:12px;">🔐 Your Personal Registration Code</p>
  </div>

  <!-- WELCOME BANNER -->
  <div style="background:linear-gradient(135deg,#1e3a5f,#1e293b);padding:28px 32px;text-align:center;">
    <div style="font-size:2.5rem;margin-bottom:8px;">🎉</div>
    <h2 style="margin:0;color:#fff;font-size:20px;font-weight:700;">Hi {full_name}!</h2>
    <p style="margin:10px 0 0;color:#94a3b8;font-size:13px;">
      <strong style="color:#93c5fd;">{sender_name}</strong> from <strong style="color:#fff;">{institution_name}</strong><br/>
      has sent you a personal registration code.
    </p>
  </div>

  <!-- CODE SECTION -->
  <div style="padding:32px;text-align:center;">
    <p style="color:#475569;font-size:13px;margin:0 0 20px;">
      Use the code below to register your account on ChurnSense.<br/>
      <strong style="color:#dc2626;">This code is for your email only — it cannot be used by anyone else.</strong>
    </p>

    <!-- CODE BOX -->
    <div style="background:#f8fafc;border:2px dashed #3b82f6;border-radius:16px;padding:24px 20px;margin:0 auto 24px;display:inline-block;width:100%;max-width:420px;">
      <p style="margin:0 0 8px;color:#64748b;font-size:11px;letter-spacing:.1em;text-transform:uppercase;font-weight:600;">Your Personal Secret Code</p>
      <div style="background:#0f172a;border-radius:10px;padding:16px 12px;margin:0 auto;">
        <span style="font-size:16px;font-weight:900;letter-spacing:3px;color:#3b82f6;font-family:monospace;word-break:break-all;">{personal_code}</span>
      </div>
      <p style="margin:10px 0 0;color:#94a3b8;font-size:11px;">
        🔒 Single-use · Tied to this email only
      </p>
    </div>

    <!-- SECURITY BADGES -->
    <div style="display:flex;gap:10px;justify-content:center;margin-bottom:24px;flex-wrap:wrap;">
      <span style="background:#dcfce7;color:#15803d;padding:4px 12px;border-radius:99px;font-size:11px;font-weight:600;">✅ Single-Use Only</span>
      <span style="background:#dbeafe;color:#1d4ed8;padding:4px 12px;border-radius:99px;font-size:11px;font-weight:600;">🔗 Email-Locked</span>
      <span style="background:#fef3c7;color:#92400e;padding:4px 12px;border-radius:99px;font-size:11px;font-weight:600;">⏰ Expires in {expires_hours}h</span>
    </div>

    <!-- HOW TO USE -->
    <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:18px 20px;text-align:left;margin-bottom:24px;">
      <p style="margin:0 0 12px;color:#0f172a;font-size:13px;font-weight:700;">📋 How to Register:</p>
      <ol style="margin:0;padding-left:18px;color:#475569;font-size:12px;line-height:2;">
        <li>Click the <strong>Register Now</strong> button below</li>
        <li>Fill in your name, email, and Employee ID</li>
        <li>Enter this personal code in the "Secret Code" field</li>
        <li>Set your password and verify your email</li>
      </ol>
    </div>

    <!-- CTA BUTTON -->
    <div style="text-align:center;margin:20px 0;">
      <a href="{register_url}"
         style="background:#3b82f6;color:#fff;padding:14px 40px;border-radius:10px;
                text-decoration:none;font-weight:700;font-size:14px;display:inline-block;
                letter-spacing:.02em;">
        🚀 Register Now
      </a>
    </div>

    <!-- WARNING -->
    <div style="background:#fef2f2;border:1px solid #fecaca;border-radius:10px;padding:14px 16px;margin-top:16px;text-align:left;">
      <p style="margin:0;color:#dc2626;font-size:12px;font-weight:700;">⚠️ Important Security Notice</p>
      <ul style="margin:6px 0 0;padding-left:16px;color:#b91c1c;font-size:11px;line-height:1.8;">
        <li>Never share this code with anyone</li>
        <li>This code works ONLY with your email: <strong>{recipient_email}</strong></li>
        <li>If you did not expect this email, contact your HR department</li>
      </ul>
    </div>
  </div>

  <!-- FOOTER -->
  <div style="background:#f8fafc;padding:14px 32px;border-top:1px solid #e2e8f0;text-align:center;">
    <p style="margin:0;color:#94a3b8;font-size:10px;">
      ChurnSense · {institution_name} · Sent by {sender_name} · For internal HR use only
    </p>
  </div>

</div>
</body>
</html>"""
    return _send(
        [recipient_email],
        f'🔐 ChurnSense — Your Personal Registration Code | {institution_name}',
        html
    )

def send_pool_code_email(recipient_email, full_name, pool_code, institution_name):
    """
    يرسل Pool Code على إيميل الموظف عند التسجيل لأول مرة.
    الموظف يكتب هذا الكود للتحقق من هويته.
    """
    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:520px;margin:32px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.08);">

  <!-- HEADER -->
  <div style="background:linear-gradient(135deg,#1e3a5f,#3b82f6);padding:32px;text-align:center;">
    <div style="display:inline-block;background:rgba(255,255,255,.15);border-radius:12px;padding:10px 20px;margin-bottom:12px;">
      <span style="color:#fff;font-size:20px;font-weight:800;letter-spacing:1px;">CS ChurnSense</span>
    </div>
    <h1 style="margin:0;color:#fff;font-size:22px;font-weight:700;">Registration Verification Code</h1>
    <p style="margin:8px 0 0;color:rgba(255,255,255,.8);font-size:13px;">{institution_name}</p>
  </div>

  <!-- BODY -->
  <div style="padding:32px;">
    <p style="margin:0 0 20px;color:#0f172a;font-size:15px;">
      Hello <strong>{full_name}</strong>,
    </p>
    <p style="margin:0 0 24px;color:#475569;font-size:13px;line-height:1.7;">
      Your registration request has been received. Please enter the code below to verify
      your identity and complete your registration at <strong>{institution_name}</strong>.
    </p>

    <!-- CODE BOX -->
    <div style="background:#f0f7ff;border:2px dashed #3b82f6;border-radius:12px;padding:24px;text-align:center;margin:24px 0;">
      <p style="margin:0 0 8px;color:#64748b;font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;">
        Your Registration Code
      </p>
      <div style="font-family:'Courier New',monospace;font-size:18px;font-weight:800;color:#1e3a5f;
                  letter-spacing:3px;word-break:break-all;padding:12px;background:#fff;
                  border-radius:8px;border:1px solid #bfdbfe;">
        {pool_code}
      </div>
      <p style="margin:10px 0 0;color:#94a3b8;font-size:11px;">
        ⏰ This code expires in 30 minutes
      </p>
    </div>

    <!-- INSTRUCTIONS -->
    <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:16px 20px;margin-bottom:20px;">
      <p style="margin:0 0 10px;color:#0f172a;font-size:13px;font-weight:700;">📋 How to use this code:</p>
      <ol style="margin:0;padding-left:18px;color:#475569;font-size:12px;line-height:2;">
        <li>Go back to the registration page</li>
        <li>Enter the code above in the verification field</li>
        <li>Click <strong>Verify & Continue</strong></li>
      </ol>
    </div>

    <!-- WARNING -->
    <div style="background:#fef2f2;border:1px solid #fecaca;border-radius:10px;padding:14px 16px;">
      <p style="margin:0;color:#dc2626;font-size:12px;font-weight:700;">⚠️ Security Notice</p>
      <ul style="margin:6px 0 0;padding-left:16px;color:#b91c1c;font-size:11px;line-height:1.8;">
        <li>Never share this code with anyone</li>
        <li>This code can only be used once</li>
        <li>If you did not request this, contact HR immediately</li>
      </ul>
    </div>
  </div>

  <!-- FOOTER -->
  <div style="background:#f8fafc;padding:14px 32px;border-top:1px solid #e2e8f0;text-align:center;">
    <p style="margin:0;color:#94a3b8;font-size:10px;">
      ChurnSense · {institution_name} · This is an automated message · Do not reply
    </p>
  </div>

</div>
</body>
</html>"""

    return _send(
        [recipient_email],
        f'🔐 ChurnSense — Your Registration Verification Code | {institution_name}',
        html
    )