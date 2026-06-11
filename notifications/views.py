from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.urls import reverse
from .models import Notification


@login_required
def notification_list(request):
    qs = Notification.objects.filter(uid=request.user.uid)

    ntype = request.GET.get("type", "")
    if ntype in dict(Notification.Type.choices):
        qs = qs.filter(type=ntype)

    read_status = request.GET.get("read", "")
    if read_status == "unread":
        qs = qs.filter(read=False)
    elif read_status == "read":
        qs = qs.filter(read=True)

    sort = request.GET.get("sort", "-created_at")
    qs = qs.order_by(sort)

    paginate_by = 20
    page = int(request.GET.get("page", 1))
    total = qs.count()
    pages = max(1, (total + paginate_by - 1) // paginate_by)
    page = max(1, min(page, pages))
    offset = (page - 1) * paginate_by
    notifications = qs[offset:offset + paginate_by]

    return render(request, "notifications/list.html", {
        "notifications": notifications,
        "page": page,
        "pages": pages,
        "current_type": ntype,
        "current_read": read_status,
        "types": Notification.Type.choices,
    })


@login_required
def mark_read(request, notification_id):
    notification = get_object_or_404(Notification, id=notification_id, uid=request.user.uid)
    notification.read = True
    notification.save()
    return JsonResponse({"ok": True})


@login_required
def mark_all_read(request):
    Notification.objects.filter(uid=request.user.uid, read=False).update(read=True)
    return redirect("notifications:list")


@login_required
def unread_badge(request):
    count = Notification.objects.filter(uid=request.user.uid, read=False).count()
    if count:
        return HttpResponse(f'<span id="unread-badge" class="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full h-5 w-5 flex items-center justify-center" hx-get="{reverse("notifications:unread_badge")}" hx-trigger="every 30s" hx-swap="outerHTML">{count}</span>')
    return HttpResponse(f'<span id="unread-badge" class="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full h-5 w-5 flex items-center justify-center" hx-get="{reverse("notifications:unread_badge")}" hx-trigger="every 30s" hx-swap="outerHTML"></span>')
