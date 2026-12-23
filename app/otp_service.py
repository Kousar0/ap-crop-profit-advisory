"""Admin-only 6-digit OTP generation, Gmail SMTP delivery with branded HTML cover & logo."""
from datetime import datetime, timedelta, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import secrets
import smtplib
import uuid
from app.config import get_settings

settings = get_settings()

# In-memory OTP store: challenge_id -> {user_id, otp, expires_at, attempts}
_OTP_STORE: dict[str, dict] = {}


def mask_email(email: str) -> str:
    if "@" not in email:
        return "admin@email"
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        return f"{local[0]}***@{domain}"
    return f"{local[:2]}***{local[-1]}@{domain}"


def _build_otp_html(admin_name: str, otp: str) -> str:
    now_str = datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M UTC")
    return f"""<!doctype html>
<html>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:Arial,Helvetica,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="padding:24px 12px;">
    <tr>
      <td align="center">
        <table width="560" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:18px;overflow:hidden;border:1px solid #e2e8f0;box-shadow:0 8px 24px rgba(15,23,42,0.08);">
          <!-- Cover Photo / Hero Banner -->
          <tr>
            <td style="background:linear-gradient(135deg,#064e3b 0%,#065f46 55%,#0f766e 100%);padding:28px 24px;text-align:center;color:#ffffff;">
              <div style="display:inline-block;width:54px;height:54px;line-height:54px;border-radius:16px;background:rgba(255,255,255,0.16);border:1px solid rgba(255,255,255,0.3);font-size:28px;margin-bottom:10px;">🌾</div>
              <h1 style="margin:0;font-size:22px;font-weight:800;letter-spacing:0.3px;">KrishiProfit AI — Andhra Pradesh</h1>
              <p style="margin:6px 0 0;font-size:12px;color:#a7f3d0;">Admin Security Verification • Real-Time Smart Advisory</p>
            </td>
          </tr>
          <!-- Body -->
          <tr>
            <td style="padding:28px 28px 20px;color:#1e293b;">
              <p style="margin:0 0 12px;font-size:15px;">Hello <b>{admin_name}</b>,</p>
              <p style="margin:0 0 20px;font-size:14px;line-height:1.5;color:#475569;">
                A sign-in to the <b>Admin Console</b> was requested. Use the one-time verification code below to complete your login:
              </p>
              <div style="background:#ecfdf5;border:2px dashed #10b981;border-radius:14px;padding:18px;text-align:center;margin:0 0 20px;">
                <span style="font-size:34px;font-weight:800;letter-spacing:8px;color:#065f46;font-family:monospace;">{otp}</span>
                <p style="margin:8px 0 0;font-size:12px;color:#047857;">Valid for <b>5 minutes</b> • Single-use only</p>
              </div>
              <p style="margin:0;font-size:12px;color:#64748b;">
                Requested at: {now_str}<br/>
                If you did not request this login, please ignore this email and rotate your Admin password.
              </p>
            </td>
          </tr>
          <!-- Footer -->
          <tr>
            <td style="background:#f8fafc;padding:14px 24px;text-align:center;font-size:11px;color:#94a3b8;border-top:1px solid #e2e8f0;">
              KrishiProfit AI • Built by H. Kousar • Secure Admin 2FA
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def send_admin_otp_email(to_email: str, admin_name: str, otp: str) -> tuple[bool, str]:
    smtp_user = settings.SMTP_USER.strip()
    smtp_pass = settings.SMTP_APP_PASSWORD.replace(" ", "").strip()
    if not smtp_user or not smtp_pass or not to_email:
        return False, "SMTP not configured"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"KrishiProfit AI Admin OTP: {otp}"
    msg["From"] = f"KrishiProfit AI Security <{smtp_user}>"
    msg["To"] = to_email

    text_body = f"Hello {admin_name},\n\nYour KrishiProfit AI Admin OTP is: {otp}\nValid for 5 minutes.\n"
    html_body = _build_otp_html(admin_name, otp)
    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=12) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, [to_email], msg.as_string())
        return True, "sent"
    except Exception as exc:
        return False, str(exc)


def create_email_otp(email: str, name: str, purpose: str = "registration", user_id: int | None = None) -> dict:
    otp = f"{secrets.randbelow(900000) + 100000}"
    challenge_id = uuid.uuid4().hex
    clean_email = email.strip().lower()
    _OTP_STORE[challenge_id] = {
        "user_id": user_id,
        "email": clean_email,
        "purpose": purpose,
        "admin_name": name,
        "otp": otp,
        "expires_at": datetime.now(timezone.utc) + timedelta(minutes=10),
        "attempts": 0,
    }
    sent, info = send_admin_otp_email(clean_email, name, otp)
    return {
        "challenge_id": challenge_id,
        "sent": sent,
        "info": info,
        "masked_email": mask_email(clean_email),
        "otp_for_test": otp if not sent else None,
    }


def verify_email_otp(challenge_id: str, email: str, otp: str) -> bool:
    entry = _OTP_STORE.get(challenge_id)
    if not entry:
        return False
    if entry.get("email") != email.strip().lower():
        return False
    if datetime.now(timezone.utc) > entry["expires_at"]:
        _OTP_STORE.pop(challenge_id, None)
        return False
    entry["attempts"] += 1
    if entry["attempts"] > 5:
        _OTP_STORE.pop(challenge_id, None)
        return False
    if secrets.compare_digest(entry["otp"], otp.strip()):
        _OTP_STORE.pop(challenge_id, None)
        return True
    return False


def create_otp_challenge(user_id: int, admin_name: str, user_email: str | None = None) -> dict:
    otp = f"{secrets.randbelow(900000) + 100000}"
    challenge_id = uuid.uuid4().hex
    _OTP_STORE[challenge_id] = {
        "user_id": user_id,
        "admin_name": admin_name,
        "otp": otp,
        "expires_at": datetime.now(timezone.utc) + timedelta(minutes=5),
        "attempts": 0,
    }
    target_email = (user_email or settings.ADMIN_OTP_EMAIL or settings.SMTP_USER).strip()
    sent, info = send_admin_otp_email(target_email, admin_name, otp)
    return {
        "challenge_id": challenge_id,
        "sent": sent,
        "info": info,
        "masked_email": mask_email(target_email) if target_email else "admin-email-not-set",
        "otp_for_test": otp if not sent else None,
    }


def verify_otp_challenge(challenge_id: str, otp: str) -> int | None:
    entry = _OTP_STORE.get(challenge_id)
    if not entry:
        return None
    if datetime.now(timezone.utc) > entry["expires_at"]:
        _OTP_STORE.pop(challenge_id, None)
        return None
    entry["attempts"] += 1
    if entry["attempts"] > 5:
        _OTP_STORE.pop(challenge_id, None)
        return None
    if secrets.compare_digest(entry["otp"], otp.strip()):
        uid = entry["user_id"]
        _OTP_STORE.pop(challenge_id, None)
        return uid
    return None
