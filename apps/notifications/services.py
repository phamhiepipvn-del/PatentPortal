import logging
from django.conf import settings
from django.urls import reverse
from lib.repositories import users
from lib.repositories import notifications as notif_repo

logger = logging.getLogger(__name__)


_FROM_NAME = "PatentPortal"

def _send_email(to_email, subject, html_content):
    api_key = settings.RESEND_API_KEY
    from_email = f"{_FROM_NAME} <{settings.RESEND_FROM_EMAIL}>"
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


_EMAIL = """\
<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background-color:#f0f2f5;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif">
<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" style="background-color:#f0f2f5;padding:40px 16px">
<tr><td align="center">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%%;background-color:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 12px rgba(0,0,0,0.06)">

  <!-- Header -->
  <tr><td style="background:linear-gradient(135deg,#4f46e5,#6366f1);padding:36px 40px 28px;text-align:center">
    <div style="font-size:28px;font-weight:800;color:#ffffff;letter-spacing:-0.5px">PatentPortal</div>
    <div style="font-size:14px;color:rgba(255,255,255,0.8);margin-top:4px;font-weight:400">Patent Family Portal</div>
  </td></tr>

  <!-- Body -->
  <tr><td style="padding:40px 40px 32px;text-align:left">
    %s
  </td></tr>

  <!-- Divider -->
  <tr><td style="padding:0 40px"><div style="height:1px;background-color:#e5e7eb"></div></td></tr>

  <!-- Footer -->
  <tr><td style="padding:24px 40px 36px;text-align:center">
    <div style="margin-bottom:12px">
      <a href="%s" style="color:#6366f1;font-size:13px;text-decoration:none;margin:0 10px">Dashboard</a>
      <span style="color:#d1d5db">|</span>
      <a href="%s" style="color:#6366f1;font-size:13px;text-decoration:none;margin:0 10px">History</a>
      <span style="color:#d1d5db">|</span>
      <a href="%s" style="color:#6366f1;font-size:13px;text-decoration:none;margin:0 10px">Support</a>
    </div>
    <div style="font-size:12px;color:#9ca3af;line-height:1.5">
      &copy; 2026 PatentPortal &mdash; Patent Family Portal<br>
      This is an automated message, please do not reply.
    </div>
  </td></tr>

</table>
</td></tr>
</table>
</body>
</html>"""

_BTN = 'display:inline-block;padding:13px 32px;background:linear-gradient(135deg,#4f46e5,#6366f1);color:#ffffff;text-decoration:none;border-radius:8px;font-size:14px;font-weight:600;box-shadow:0 2px 6px rgba(79,70,229,0.3)'


def _wrap(body, base_url):
    return _EMAIL % (body, f"{base_url}/dashboard/", f"{base_url}/patent-mapping/history/", f"{base_url}/accounts/login/")


def notify_admin_new_signup(user_uid, user_email, user_display_name):
    base_url = settings.BASE_URL or "http://localhost:8000"
    subject = f"New signup pending approval: {user_display_name}"
    approval_url = f"{base_url}{reverse('accounts:approval_dashboard')}"
    html = _wrap(f"""
    <div style="text-align:center;margin-bottom:24px">
      <div style="width:56px;height:56px;background:#eef2ff;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:28px;line-height:1">&#128100;</div>
    </div>
    <h2 style="margin:0 0 4px;font-size:22px;color:#111827;font-weight:700">New User Signup</h2>
    <p style="margin:0 0 28px;font-size:14px;color:#6b7280;line-height:1.6">A new user has registered and is awaiting your approval.</p>
    <table role="presentation" width="100%%" cellpadding="0" cellspacing="0" style="margin:0 0 28px;background:#f9fafb;border-radius:10px">
      <tr><td style="padding:16px 20px;border-bottom:1px solid #e5e7eb">
        <table width="100%%" cellpadding="0" cellspacing="0">
          <tr><td style="font-size:12px;color:#9ca3af;text-transform:uppercase;letter-spacing:0.5px;padding-bottom:4px">Name</td></tr>
          <tr><td style="font-size:15px;color:#111827;font-weight:600">{user_display_name}</td></tr>
        </table>
      </td></tr>
      <tr><td style="padding:16px 20px">
        <table width="100%%" cellpadding="0" cellspacing="0">
          <tr><td style="font-size:12px;color:#9ca3af;text-transform:uppercase;letter-spacing:0.5px;padding-bottom:4px">Email</td></tr>
          <tr><td style="font-size:15px;color:#111827">{user_email or 'N/A'}</td></tr>
        </table>
      </td></tr>
    </table>
    <p style="text-align:center;margin:0"><a href="{approval_url}" style="{_BTN}">Review in Dashboard</a></p>
    """, base_url)
    for admin_uid, admin_email in _get_admin_uids_and_emails():
        _create_in_app_notification(admin_uid, "INFO", "New signup pending", f"{user_display_name} ({user_email}) signed up and needs approval.")
        if admin_email:
            _send_email(admin_email, subject, html)


def notify_user_approved(uid, email, display_name):
    base_url = settings.BASE_URL or "http://localhost:8000"
    subject = "Your Patent Portal account has been approved"
    login_url = f"{base_url}{reverse('accounts:login')}"
    html = _wrap(f"""
    <div style="text-align:center;margin-bottom:24px">
      <div style="width:56px;height:56px;background:#ecfdf5;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:28px;line-height:1">&#10003;</div>
    </div>
    <h2 style="margin:0 0 4px;font-size:22px;color:#111827;font-weight:700">Welcome, {display_name}!</h2>
    <p style="margin:0 0 8px;font-size:14px;color:#6b7280;line-height:1.6">Your account has been <strong style="color:#059669">approved</strong> by an administrator.</p>
    <p style="margin:0 0 28px;font-size:14px;color:#6b7280;line-height:1.6">You can now log in and start using the Patent Family Portal to upload and manage your patent family mappings.</p>
    <p style="text-align:center;margin:0 0 28px"><a href="{login_url}" style="{_BTN}">Log In to Your Account</a></p>
    <div style="background:#f9fafb;border-radius:10px;padding:20px;margin-bottom:28px">
      <p style="margin:0 0 8px;font-size:14px;color:#374151;font-weight:600">What you can do now:</p>
      <table role="presentation" cellpadding="0" cellspacing="0" style="font-size:13px;color:#6b7280;line-height:1.8">
        <tr><td style="padding:2px 8px 2px 0;color:#059669;font-size:16px;width:20px">&#8227;</td><td style="padding:2px 0">Upload Excel files for patent family conversion</td></tr>
        <tr><td style="padding:2px 8px 2px 0;color:#059669;font-size:16px;width:20px">&#8227;</td><td style="padding:2px 0">Search EPO patent publications</td></tr>
        <tr><td style="padding:2px 8px 2px 0;color:#059669;font-size:16px;width:20px">&#8227;</td><td style="padding:2px 0">Compare &amp; download conversion results</td></tr>
        <tr><td style="padding:2px 8px 2px 0;color:#059669;font-size:16px;width:20px">&#8227;</td><td style="padding:2px 0">Star your favorite conversions for quick access</td></tr>
      </table>
    </div>
    <hr style="border:none;border-top:1px solid #e5e7eb;margin:0 0 20px">
    <p style="margin:0;font-size:12px;color:#9ca3af">If the button above does not work, copy this link into your browser:<br><a href="{login_url}" style="color:#4f46e5;text-decoration:underline;font-size:13px">{login_url}</a></p>
    """, base_url)
    _create_in_app_notification(uid, "APPROVAL", "Account approved", "Your account has been approved. You can now access the portal.")
    if email:
        _send_email(email, subject, html)


def notify_user_rejected(uid, email, display_name):
    base_url = settings.BASE_URL or "http://localhost:8000"
    subject = "Your Patent Portal account has been rejected"
    login_url = f"{base_url}{reverse('accounts:login')}"
    html = _wrap(f"""
    <div style="text-align:center;margin-bottom:24px">
      <div style="width:56px;height:56px;background:#fef2f2;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:28px;line-height:1">&#9888;</div>
    </div>
    <h2 style="margin:0 0 4px;font-size:22px;color:#111827;font-weight:700">Account Registration Update</h2>
    <p style="margin:0 0 8px;font-size:14px;color:#6b7280;line-height:1.6">Hello {display_name},</p>
    <p style="margin:0 0 8px;font-size:14px;color:#6b7280;line-height:1.6">After reviewing your registration, we were unable to approve your Patent Portal account at this time.</p>
    <p style="margin:0 0 28px;font-size:14px;color:#6b7280;line-height:1.6">If you believe this was a mistake, please contact an administrator. You may <a href="{login_url}" style="color:#4f46e5;text-decoration:underline">try signing up again</a> with additional information.</p>
    """, base_url)
    _create_in_app_notification(uid, "APPROVAL", "Account rejected", "Your account has been rejected by an administrator.")
    if email:
        _send_email(email, subject, html)


def notify_conversion_complete(uid, conversion):
    file_name = conversion.get("file_name", "Unknown")
    record_count = conversion.get("record_count", 0)
    user_email = conversion.get("user_email", "")
    base_url = settings.BASE_URL or "http://localhost:8000"

    _create_in_app_notification(uid, "CONVERSION", "Conversion complete", f"{file_name} converted \u2014 {record_count} records.")

    for admin_uid, _ in _get_admin_uids_and_emails():
        if admin_uid != uid:
            _create_in_app_notification(admin_uid, "CONVERSION", "New conversion", f"{file_name} by {user_email or 'Unknown'} \u2014 {record_count} records.")

    history_url = f"{base_url}{reverse('patent_mapping:history')}"
    user_html = _wrap(f"""
    <div style="text-align:center;margin-bottom:24px">
      <div style="width:56px;height:56px;background:#eef2ff;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:28px;line-height:1">&#9989;</div>
    </div>
    <h2 style="margin:0 0 4px;font-size:22px;color:#111827;font-weight:700">Conversion Complete</h2>
    <p style="margin:0 0 28px;font-size:14px;color:#6b7280;line-height:1.6">Your patent family file has been processed successfully and is ready for review.</p>
    <div style="background:#f9fafb;border-radius:10px;padding:20px 24px;margin-bottom:28px">
      <table role="presentation" width="100%%" cellpadding="0" cellspacing="0">
        <tr><td style="padding-bottom:16px">
          <table width="100%%" cellpadding="0" cellspacing="0">
            <tr><td style="font-size:12px;color:#9ca3af;text-transform:uppercase;letter-spacing:0.5px;padding-bottom:4px">File Name</td></tr>
            <tr><td style="font-size:15px;color:#111827;font-weight:600">{file_name}</td></tr>
          </table>
        </td></tr>
        <tr><td style="padding-bottom:16px;border-bottom:1px solid #e5e7eb">
          <table width="100%%" cellpadding="0" cellspacing="0">
            <tr><td style="font-size:12px;color:#9ca3af;text-transform:uppercase;letter-spacing:0.5px;padding-bottom:4px">Total Records</td></tr>
            <tr><td style="font-size:15px;color:#111827;font-weight:600">{record_count:,}</td></tr>
          </table>
        </td></tr>
        <tr><td style="padding-top:16px">
          <table width="100%%" cellpadding="0" cellspacing="0">
            <tr><td style="font-size:12px;color:#9ca3af;text-transform:uppercase;letter-spacing:0.5px;padding-bottom:4px">Status</td></tr>
            <tr><td><span style="display:inline-block;padding:3px 12px;background:#d1fae5;color:#065f46;border-radius:20px;font-size:13px;font-weight:600">Completed</span></td></tr>
          </table>
        </td></tr>
      </table>
    </div>
    <p style="text-align:center;margin:0 0 8px"><a href="{history_url}" style="{_BTN}">View in History</a></p>
    <p style="text-align:center;margin:0;font-size:12px;color:#9ca3af">Preview, download, or compare your results</p>
    """, base_url)
    if user_email:
        _send_email(user_email, "Patent conversion complete", user_html)
