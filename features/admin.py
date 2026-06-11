from django.contrib import admin
from .models import Feature


@admin.register(Feature)
class FeatureAdmin(admin.ModelAdmin):
    list_display = ("codename", "name", "is_active", "installed_at")
    list_filter = ("is_active",)
