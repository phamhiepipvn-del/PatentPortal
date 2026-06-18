from django.core.management.base import BaseCommand
from lib.repositories import features


class Command(BaseCommand):
    help = "Seed initial features into Firestore"

    def handle(self, *args, **options):
        features.seed()
        self.stdout.write(self.style.SUCCESS("Features seeded."))
