from django.urls import path
from . import views

app_name = "patent_mapping"

urlpatterns = [
    path("upload/", views.upload_view, name="upload"),
    path("preview/<int:conversion_id>/", views.preview_view, name="preview"),
    path("download/<int:conversion_id>/", views.download_view, name="download"),
    path("done/<int:conversion_id>/", views.done_view, name="done"),
    path("history/", views.history_view, name="history"),
    path("delete/<int:conversion_id>/", views.delete_conversion, name="delete"),
    path("favorite/<int:conversion_id>/", views.toggle_favorite, name="toggle_favorite"),
    path("bulk-delete/", views.bulk_delete, name="bulk_delete"),
    path("compare/", views.compare_view, name="compare"),
    path("save-search/", views.save_search, name="save_search"),
    path("delete-saved-search/<int:search_id>/", views.delete_saved_search, name="delete_saved_search"),
    path("epo-search/", views.epo_search_view, name="epo_search"),
    path("status/<int:conversion_id>/", views.conversion_status, name="conversion_status"),
]
