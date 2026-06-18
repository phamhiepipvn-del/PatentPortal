import json
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from datetime import timedelta
from django.utils import timezone
from lib.repositories import conversions


def landing_page(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    return redirect("accounts:login")


@login_required
def home_view(request):
    uid = request.user.uid
    recent = conversions.get_recent(uid)
    total = conversions.count_by_uid(uid)
    favorites = conversions.count_favorites(uid)
    last_record_count = recent[0].get("record_count", 0) if recent else 0

    thirty_days_ago = timezone.now() - timedelta(days=30)
    sorted_dates, chart_data = conversions.get_daily_counts(uid, thirty_days_ago)
    chart_labels = [d.strftime("%b %d") for d in sorted_dates]

    return render(request, "dashboard/home.html", {
        "recent": recent,
        "total_conversions": total,
        "favorite_count": favorites,
        "last_record_count": last_record_count,
        "chart_labels_json": json.dumps(chart_labels),
        "chart_data_json": json.dumps(chart_data),
    })
