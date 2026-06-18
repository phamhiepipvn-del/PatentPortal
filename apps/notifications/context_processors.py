from lib.repositories import notifications


def unread_notifications(request):
    if not request.user.is_authenticated:
        return {"unread_count": 0}
    return {"unread_count": notifications.count_unread(request.user.uid)}
