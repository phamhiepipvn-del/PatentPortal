from django.urls import path
from . import views

app_name = "notifications"

urlpatterns = [
    path("", views.notification_list, name="list"),
    path("mark-all-read/", views.mark_all_read_view, name="mark_all_read"),
    path("<str:notification_id>/read/", views.mark_read, name="mark_read"),
    path("unread-badge/", views.unread_badge, name="unread_badge"),
]
