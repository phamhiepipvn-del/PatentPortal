from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.urls import reverse
from lib.repositories import notifications

NOTIFICATION_TYPES = [
    ("APPROVAL", "Approval"),
    ("CONVERSION", "Conversion"),
    ("ERROR", "Error"),
    ("INFO", "Info"),
]


@login_required
def notification_list(request):
    ntype = request.GET.get("type", "")
    read_status = request.GET.get("read", "")

    read_param = None
    if read_status == "unread":
        read_param = False
    elif read_status == "read":
        read_param = True

    sort = request.GET.get("sort", "-created_at")

    all_notifications = notifications.list(
        uid=request.user.uid,
        ntype=ntype if ntype in dict(NOTIFICATION_TYPES) else None,
        read=read_param,
        sort=sort,
    )

    paginate_by = 20
    page = int(request.GET.get("page", 1))
    total = len(all_notifications)
    pages = max(1, (total + paginate_by - 1) // paginate_by)
    page = max(1, min(page, pages))
    offset = (page - 1) * paginate_by
    paged = all_notifications[offset:offset + paginate_by]

    return render(request, "notifications/list.html", {
        "notifications": paged,
        "page": page,
        "pages": pages,
        "current_type": ntype,
        "current_read": read_status,
        "types": NOTIFICATION_TYPES,
    })


@login_required
def mark_read(request, notification_id):
    notification = notifications.get(notification_id, owner_field="uid", owner_uid=request.user.uid)
    notifications.mark_read(notification_id)
    return JsonResponse({"ok": True})


@login_required
def mark_all_read_view(request):
    notifications.mark_all_read(request.user.uid)
    return redirect("notifications:list")


@login_required
def unread_badge(request):
    count = notifications.count_unread(request.user.uid)
    badge_html = (
        f'<span id="unread-badge" class="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full h-5 w-5 flex items-center justify-center" '
        f'hx-get="{reverse("notifications:unread_badge")}" hx-trigger="every 60s" hx-swap="outerHTML">'
        f'{count if count else ""}</span>'
    )
    return HttpResponse(badge_html)
