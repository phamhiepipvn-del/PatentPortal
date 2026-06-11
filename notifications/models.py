from django.db import models


class Notification(models.Model):
    class Type(models.TextChoices):
        APPROVAL = "APPROVAL", "Approval"
        CONVERSION = "CONVERSION", "Conversion"
        ERROR = "ERROR", "Error"
        INFO = "INFO", "Info"

    uid = models.CharField(max_length=128, db_index=True)
    actor_uid = models.CharField(max_length=128, blank=True)
    type = models.CharField(max_length=20, choices=Type.choices)
    title = models.CharField(max_length=255)
    message = models.TextField()
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.type}] {self.title} for {self.uid}"
