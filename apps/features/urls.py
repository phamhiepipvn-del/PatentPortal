from django.urls import path
from . import views

app_name = "features"

urlpatterns = [
    path("", views.feature_dashboard, name="dashboard"),
    path("create/", views.create_feature, name="create"),
    path("<str:feature_id>/toggle/", views.toggle_feature_view, name="toggle"),
    path("<str:feature_id>/delete/", views.delete_feature, name="delete"),
]
