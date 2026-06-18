from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, redirect


def handler404(request, exception):
    return render(request, "errors/404.html", status=404)


def handler403(request, exception):
    return render(request, "errors/403.html", status=403)


def handler500(request):
    return render(request, "errors/500.html", status=500)


urlpatterns = [
    path("accounts/", include("apps.accounts.urls")),
    path("patent-mapping/", include("apps.patent_mapping.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("features/", include("apps.features.urls")),
    path("admin/", lambda req: redirect("accounts:admin_dashboard")),
    path("", include("apps.dashboard.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
