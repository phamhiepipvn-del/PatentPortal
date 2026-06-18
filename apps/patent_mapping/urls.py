from django.urls import path
from . import views

app_name = "patent_mapping"

urlpatterns = [
    path("upload/", views.upload_view, name="upload"),
    path("preview/<str:conversion_id>/", views.preview_view, name="preview"),
    path("download/<str:conversion_id>/", views.download_view, name="download"),
    path("done/<str:conversion_id>/", views.done_view, name="done"),
    path("history/", views.history_view, name="history"),
    path("delete/<str:conversion_id>/", views.delete_conversion, name="delete"),
    path("favorite/<str:conversion_id>/", views.toggle_favorite, name="toggle_favorite"),
    path("bulk-delete/", views.bulk_delete, name="bulk_delete"),
    path("compare/", views.compare_view, name="compare"),
    path("save-search/", views.save_search, name="save_search"),
    path("delete-saved-search/<str:search_id>/", views.delete_saved_search, name="delete_saved_search"),
    path("epo-search/", views.epo_search_view, name="epo_search"),
    path("status/<str:conversion_id>/", views.conversion_status, name="conversion_status"),
]
