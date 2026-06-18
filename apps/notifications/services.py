import logging
from django.conf import settings
from django.urls import reverse
from lib.repositories import users
from lib.repositories import notifications as notif_repo

logger = logging.getLogger(__name__)


def _send_email(to_email, subject, html_content):
    api_key = settings.RESEND_API_KEY
    from_email = settings.RESEND_FROM_EMAIL
    if not api_key:
        logger.warning("RESEND_API_KEY not set — email not sent to %s", to_email)
        return False
    try:
        import resend
        resend.api_key = api_key
        params = {
            "from": from_email,
            "to": [to_email],
            "subject": subject,
            "html": html_content,
        }
        resend.Emails.send(params)
        logger.info("Email sent to %s: %s", to_email, subject)
        return True
    except Exception as e:
        logger.error("Failed to send email to %s: %s", to_email, e)
        return False


def _create_in_app_notification(uid, ntype, title, message):
    notif_repo.create({"uid": uid, "type": ntype, "title": title, "message": message, "read": False})


def _get_admin_uids_and_emails():
    return users.get_admin_uids_and_emails()


_BASE_EMAIL = """\
<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="margin:0;padding:0;background-color:#f3f4f6;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif">
<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" style="background-color:#f3f4f6;padding:32px 16px">
<tr><td align="center">
<table role="presentation" width="560" cellpadding="0" cellspacing="0" style="max-width:560px;width:100%%">
<tr><td style="padding:0 0 24px;text-align:center">
<span style="font-size:22px;font-weight:700;color:#4f46e5">PatentPortal</span>
</td></tr>
<tr><td style="background-color:#ffffff;border-radius:12px;padding:40px 32px;text-align:left">
%s
</td></tr>
<tr><td style="padding:24px 0 0;text-align:center;font-size:12px;color:#9ca3af">
&copy; PatentPortal &mdash; Patent Family Portal
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>"""

_BTN = 'display:inline-block;padding:12px 28px;background-color:#4f46e5;color:#ffffff;text-decoration:none;border-radius:8px;font-size:14px;font-weight:600'


def _wrap(content):
    return _BASE_EMAIL % content


def notify_admin_new_signup(user_uid, user_email, user_display_name):
    subject = f"New signup pending approval: {user_display_name}"
    approval_url = f"{settings.BASE_URL or 'http://localhost:8000'}{reverse('accounts:approval_dashboard')}"
    html = _wrap(f"""
    <h2 style="margin:0 0 8px;font-size:20px;color:#111827">New User Signup</h2>
    <p style="margin:0 0 20px;font-size:14px;color:#6b7280;line-height:1.6">A new user has registered and needs your approval:</p>
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 24px">
    <tr><td style="padding:12px 0;border-bottom:1px solid #e5e7eb"><span style="font-size:13px;color:#6b7280">Name</span></td><td style="padding:12px 0;border-bottom:1px solid #e5e7eb;font-size:14px;color:#111827;font-weight:600">{user_display_name}</td></tr>
    <tr><td style="padding:12px 0;border-bottom:1px solid #e5e7eb"><span style="font-size:13px;color:#6b7280">Email</span></td><td style="padding:12px 0;border-bottom:1px solid #e5e7eb;font-size:14px;color:#111827">{user_email or 'N/A'}</td></tr>
    </table>
    <p style="text-align:center;margin:0"><a href="{approval_url}" style="{_BTN}">Review in Dashboard</a></p>
    """)
    for admin_uid, admin_email in _get_admin_uids_and_emails():
        _create_in_app_notification(admin_uid, "INFO", "New signup pending", f"{user_display_name} ({user_email}) signed up and needs approval.")
        if admin_email:
            _send_email(admin_email, subject, html)


def notify_user_approved(uid, email, display_name):
    subject = "Your Patent Portal account has been approved"
    login_url = f"{settings.BASE_URL or 'http://localhost:8000'}{reverse('accounts:login')}"
    html = _wrap(f"""
    <h2 style="margin:0 0 8px;font-size:20px;color:#111827">Welcome to PatentPortal</h2>
    <p style="margin:0 0 8px;font-size:14px;color:#6b7280;line-height:1.6">Hello {display_name},</p>
    <p style="margin:0 0 24px;font-size:14px;color:#6b7280;line-height:1.6">Your account has been approved by an administrator. You can now log in and start using the Patent Family Portal.</p>
    <p style="text-align:center;margin:0 0 24px"><a href="{login_url}" style="{_BTN}">Log In to Your Account</a></p>
    <hr style="border:none;border-top:1px solid #e5e7eb;margin:24px 0">
    <p style="margin:0;font-size:12px;color:#9ca3af">If the button above does not work, copy this link:<br><a href="{login_url}" style="color:#4f46e5;text-decoration:underline">{login_url}</a></p>
    """)
    _create_in_app_notification(uid, "APPROVAL", "Account approved", "Your account has been approved. You can now access the portal.")
    if email:
        _send_email(email, subject, html)


def notify_user_rejected(uid, email, display_name):
    subject = "Your Patent Portal account has been rejected"
    login_url = f"{settings.BASE_URL or 'http://localhost:8000'}{reverse('accounts:login')}"
    html = _wrap(f"""
    <h2 style="margin:0 0 8px;font-size:20px;color:#111827">Account Registration Update</h2>
    <p style="margin:0 0 8px;font-size:14px;color:#6b7280;line-height:1.6">Hello {display_name},</p>
    <p style="margin:0 0 8px;font-size:14px;color:#6b7280;line-height:1.6">Your Patent Portal account registration has been reviewed and was not approved at this time.</p>
    <p style="margin:0 0 24px;font-size:14px;color:#6b7280;line-height:1.6">If you believe this was a mistake, please contact an administrator. You may also <a href="{login_url}" style="color:#4f46e5;text-decoration:underline">try signing up again</a>.</p>
    """)
    _create_in_app_notification(uid, "APPROVAL", "Account rejected", "Your account has been rejected by an administrator.")
    if email:
        _send_email(email, subject, html)


def notify_conversion_complete(uid, conversion):
    subject = "Patent conversion complete"
    history_url = f"{settings.BASE_URL or 'http://localhost:8000'}{reverse('patent_mapping:history')}"
    html = _wrap(f"""
    <h2 style="margin:0 0 8px;font-size:20px;color:#111827">Conversion Complete</h2>
    <p style="margin:0 0 16px;font-size:14px;color:#6b7280;line-height:1.6">Your file has been processed successfully.</p>
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 24px">
    <tr><td style="padding:12px 0;border-bottom:1px solid #e5e7eb"><span style="font-size:13px;color:#6b7280">File</span></td><td style="padding:12px 0;border-bottom:1px solid #e5e7eb;font-size:14px;color:#111827;font-weight:600">{conversion.get('file_name')}</td></tr>
    <tr><td style="padding:12px 0;border-bottom:1px solid #e5e7eb"><span style="font-size:13px;color:#6b7280">Records</span></td><td style="padding:12px 0;border-bottom:1px solid #e5e7eb;font-size:14px;color:#111827">{conversion.get('record_count')}</td></tr>
    </table>
    <p style="text-align:center;margin:0"><a href="{history_url}" style="{_BTN}">View in History</a></p>
    """)
    _create_in_app_notification(uid, "CONVERSION", "Conversion complete", f"{conversion.get('file_name')} converted — {conversion.get('record_count')} records.")
    if conversion.get("user_email"):
        _send_email(conversion["user_email"], subject, html)
