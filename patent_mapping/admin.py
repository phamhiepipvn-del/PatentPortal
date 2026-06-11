from django.contrib import admin
from .models import Conversion, PatentSearch


@admin.register(Conversion)
class ConversionAdmin(admin.ModelAdmin):
    list_display = ("file_name", "uid", "record_count", "created_at")
    list_filter = ("status",)


@admin.register(PatentSearch)
class PatentSearchAdmin(admin.ModelAdmin):
    list_display = ("query", "uid", "created_at")
