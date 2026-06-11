from django.core.management.base import BaseCommand
from features.models import Feature


FEATURES = [
    {
        "codename": "patent_mapping",
        "name": "Patent Family Mapping",
        "description": "Upload Excel files, convert to JSON, and search EPO patent data.",
        "is_active": True,
    },
]


class Command(BaseCommand):
    help = "Seed initial features into the database"

    def handle(self, *args, **options):
        for data in FEATURES:
            Feature.objects.update_or_create(
                codename=data["codename"],
                defaults={
                    "name": data["name"],
                    "description": data["description"],
                    "is_active": data["is_active"],
                },
            )
            self.stdout.write(self.style.SUCCESS(f"Feature '{data['codename']}' seeded."))
