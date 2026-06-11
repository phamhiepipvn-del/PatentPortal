from django.db import models


class Conversion(models.Model):
    uid = models.CharField(max_length=128, db_index=True)
    user_email = models.EmailField(blank=True)
    file_name = models.CharField(max_length=255)
    file_path = models.CharField(max_length=500)
    sheet_index = models.IntegerField(default=2, help_text="1-based sheet number")
    record_count = models.IntegerField(default=0)
    output_json = models.JSONField(default=list)
    status = models.CharField(max_length=20, default="COMPLETED")
    is_favorite = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.file_name} ({self.record_count} records)"


class SavedSearch(models.Model):
    uid = models.CharField(max_length=128, db_index=True)
    name = models.CharField(max_length=255)
    query = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.query})"


class PatentSearch(models.Model):
    uid = models.CharField(max_length=128, db_index=True)
    query = models.CharField(max_length=500)
    result = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Search '{self.query}' by {self.uid}"
