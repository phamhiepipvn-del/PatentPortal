from django.urls import path
from . import views, views_approval, views_admin

app_name = "accounts"

urlpatterns = [
    path("signup/", views.signup_view, name="signup"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("pending/", views.pending_view, name="pending"),
    path("profile/", views.profile_view, name="profile"),
    path("password-reset/", views.password_reset_view, name="password_reset"),
    path("activity-log/", views.activity_log_view, name="activity_log"),
    path("approval/", views_approval.approval_dashboard, name="approval_dashboard"),
    path("approval/<uid>/approve/", views_approval.approve_user, name="approve_user"),
    path("approval/<uid>/reject/", views_approval.reject_user, name="reject_user"),
    path("approval/<uid>/delete/", views_approval.delete_user, name="delete_user"),
    path("admin/", views_admin.admin_dashboard, name="admin_dashboard"),
    path("admin/users/", views_admin.admin_users, name="admin_users"),
    path("admin/users/<uid>/edit/", views_admin.admin_user_edit, name="admin_user_edit"),
    path("admin/conversions/", views_admin.admin_conversions, name="admin_conversions"),
    path("admin/conversions/<conversion_id>/delete/", views_admin.admin_conversion_delete, name="admin_conversion_delete"),
    path("admin/notifications/send/", views_admin.admin_send_notification, name="admin_send_notification"),
]
