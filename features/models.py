from django.db import models


class Feature(models.Model):
    codename = models.SlugField(unique=True, help_text="Unique identifier (e.g., patent_mapping)")
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=False)
    installed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["codename"]

    def __str__(self):
        return f"{self.name} ({'active' if self.is_active else 'inactive'})"
