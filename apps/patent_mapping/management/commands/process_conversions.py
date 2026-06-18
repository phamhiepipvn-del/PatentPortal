from django.core.management.base import BaseCommand
from lib.repositories import conversions
from apps.patent_mapping.tasks import enrich_conversion


class Command(BaseCommand):
    help = "Process pending conversions synchronously"

    def add_arguments(self, parser):
        parser.add_argument("--conversion-id", type=str, help="Process a specific conversion by ID")
        parser.add_argument("--all", action="store_true", help="Process all pending conversions")

    def handle(self, *args, **options):
        if options["conversion_id"]:
            conversion = conversions.get(options["conversion_id"])
            if conversion.get("status") == "PROCESSING":
                items = [conversion]
            else:
                self.stderr.write(f"Conversion {options['conversion_id']} is not PROCESSING")
                return
        elif options["all"]:
            items = conversions.find_by_status("PROCESSING")
        else:
            self.stderr.write("Specify --conversion-id or --all")
            return

        count = 0
        for c in items:
            self.stdout.write(f"Processing conversion #{c['id']} ({c.get('file_name')})...")
            try:
                enrich_conversion(c["id"])
                self.stdout.write(self.style.SUCCESS(f"Done #{c['id']}"))
                count += 1
            except Exception as e:
                self.stderr.write(self.style.ERROR(f"Failed #{c['id']}: {e}"))

        self.stdout.write(self.style.SUCCESS(f"Processed {count} conversion(s)"))
