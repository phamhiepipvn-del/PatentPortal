import json
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.functions import TruncDate
from datetime import timedelta
from django.utils import timezone
from patent_mapping.models import Conversion
from notifications.models import Notification


def landing_page(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    return render(request, "dashboard/landing.html")


@login_required
def home_view(request):
    qs = Conversion.objects.filter(uid=request.user.uid)
    recent = qs[:5]
    total = qs.count()
    favorites = qs.filter(is_favorite=True).count()
    unread = Notification.objects.filter(uid=request.user.uid, read=False).count()
    last_record_count = recent[0].record_count if recent else 0

    thirty_days_ago = timezone.now() - timedelta(days=30)
    daily_counts = (
        qs.filter(created_at__gte=thirty_days_ago)
        .annotate(date=TruncDate("created_at"))
        .values("date")
        .annotate(count=Count("id"))
        .order_by("date")
    )
    chart_labels = [d["date"].strftime("%b %d") for d in daily_counts]
    chart_data = [d["count"] for d in daily_counts]

    return render(request, "dashboard/home.html", {
        "recent": recent,
        "total_conversions": total,
        "favorite_count": favorites,
        "unread_count": unread,
        "last_record_count": last_record_count,
        "chart_labels_json": json.dumps(chart_labels),
        "chart_data_json": json.dumps(chart_data),
    })
