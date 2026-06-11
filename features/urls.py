from django.urls import path
from . import views

app_name = "features"

urlpatterns = [
    path("", views.feature_dashboard, name="dashboard"),
    path("<int:feature_id>/toggle/", views.toggle_feature, name="toggle"),
]
