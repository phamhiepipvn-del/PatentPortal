from .models import Notification


def unread_notifications(request):
    if request.user.is_authenticated:
        return {"unread_count": Notification.objects.filter(uid=request.user.uid, read=False).count()}
    return {"unread_count": 0}
