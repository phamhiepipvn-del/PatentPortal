import logging
from django.conf import settings
from django.urls import reverse
from .models import Notification
from config.firebase import get_firestore_client

logger = logging.getLogger(__name__)


def _send_email(to_email, subject, html_content):
    if not settings.RESEND_API_KEY:
        logger.warning("RESEND_API_KEY not set — skipping email to %s", to_email)
        return False
    try:
        import resend
        resend.api_key = settings.RESEND_API_KEY
        params = {
            "from": settings.RESEND_FROM_EMAIL,
            "to": [to_email],
            "subject": subject,
            "html": html_content,
        }
        response = resend.Emails.send(params)
        logger.info("Email sent to %s: %s", to_email, response)
        return True
    except Exception as e:
        logger.error("Failed to send email to %s: %s", to_email, e)
        return False


def _create_in_app_notification(uid, ntype, title, message):
    Notification.objects.create(uid=uid, type=ntype, title=title, message=message)


def _get_admin_uids_and_emails():
    db = get_firestore_client()
    docs = db.collection("users").where("role", "==", "admin").stream()
    result = []
    for doc in docs:
        data = doc.to_dict()
        result.append((doc.id, data.get("email", "")))
    return result


def notify_admin_new_signup(user_uid, user_email, user_display_name):
    subject = f"New signup pending approval: {user_display_name}"
    approval_url = f"{settings.BASE_URL or 'http://localhost:8000'}{reverse('accounts:approval_dashboard')}"
    html = f"""
    <h2>New User Signup</h2>
    <p>A new user has registered and needs approval:</p>
    <ul>
        <li><strong>Name:</strong> {user_display_name}</li>
        <li><strong>Email:</strong> {user_email or 'N/A'}</li>
    </ul>
    <p><a href="{approval_url}">Go to Approval Dashboard</a> to approve or reject.</p>
    """
    for admin_uid, admin_email in _get_admin_uids_and_emails():
        _create_in_app_notification(admin_uid, "INFO", "New signup pending", f"{user_display_name} ({user_email}) signed up and needs approval.")
        if admin_email:
            _send_email(admin_email, subject, html)


def notify_user_approved(uid, email, display_name):
    subject = "Your Patent Portal account has been approved"
    login_url = f"{settings.BASE_URL or 'http://localhost:8000'}{reverse('accounts:login')}"
    html = f"""
    <h2>Account Approved</h2>
    <p>Hello {display_name},</p>
    <p>Your Patent Portal account has been approved by an administrator.</p>
    <p><a href="{login_url}">Click here to log in</a> and start using the portal.</p>
    """
    _create_in_app_notification(uid, "APPROVAL", "Account approved", "Your account has been approved. You can now access the portal.")
    if email:
        _send_email(email, subject, html)


def notify_user_rejected(uid, email, display_name):
    subject = "Your Patent Portal account has been rejected"
    html = f"""
    <h2>Account Rejected</h2>
    <p>Hello {display_name},</p>
    <p>Your Patent Portal account registration has been rejected by an administrator.</p>
    <p>If you believe this was a mistake, please contact an administrator.</p>
    """
    _create_in_app_notification(uid, "APPROVAL", "Account rejected", "Your account has been rejected by an administrator.")
    if email:
        _send_email(email, subject, html)


def notify_conversion_complete(uid, conversion):
    subject = "Patent conversion complete"
    history_url = f"{settings.BASE_URL or 'http://localhost:8000'}{reverse('patent_mapping:history')}"
    html = f"""
    <h2>Conversion Complete</h2>
    <p>Your file <strong>{conversion.file_name}</strong> has been converted.</p>
    <p><strong>Records:</strong> {conversion.record_count}</p>
    <p><a href="{history_url}">View in history</a></p>
    """
    _create_in_app_notification(uid, "CONVERSION", "Conversion complete", f"{conversion.file_name} converted — {conversion.record_count} records.")
    if hasattr(conversion, 'user_email') and conversion.user_email:
        _send_email(conversion.user_email, subject, html)
