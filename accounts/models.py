from django.db import models


class ActivityLog(models.Model):
    uid = models.CharField(max_length=128, db_index=True)
    email = models.EmailField(blank=True)
    action = models.CharField(max_length=50)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.email} — {self.action}"
