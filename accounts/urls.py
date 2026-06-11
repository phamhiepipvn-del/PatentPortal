from django.urls import path
from . import views, views_approval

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
]
