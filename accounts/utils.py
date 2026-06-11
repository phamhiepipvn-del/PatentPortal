from .models import ActivityLog


def log_activity(uid, email, action, details=""):
    ActivityLog.objects.create(uid=uid, email=email, action=action, details=details)
