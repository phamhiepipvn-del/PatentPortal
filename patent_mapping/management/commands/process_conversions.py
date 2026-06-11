from django.core.management.base import BaseCommand
from django.utils import timezone


class Command(BaseCommand):
    help = "Process pending conversions synchronously (useful when Q cluster is not running)"

    def add_arguments(self, parser):
        parser.add_argument("--conversion-id", type=int, help="Process a specific conversion by ID")
        parser.add_argument("--all", action="store_true", help="Process all pending conversions")

    def handle(self, *args, **options):
        from patent_mapping.models import Conversion

        if options["conversion_id"]:
            qs = Conversion.objects.filter(id=options["conversion_id"], status="PROCESSING")
        elif options["all"]:
            qs = Conversion.objects.filter(status="PROCESSING")
        else:
            self.stderr.write("Specify --conversion-id or --all")
            return

        count = 0
        for conversion in qs:
            self.stdout.write(f"Processing conversion #{conversion.id} ({conversion.file_name})...")
            try:
                from patent_mapping.tasks import enrich_conversion
                enrich_conversion(conversion.id)
                self.stdout.write(self.style.SUCCESS(f"Done #{conversion.id}"))
                count += 1
            except Exception as e:
                self.stderr.write(self.style.ERROR(f"Failed #{conversion.id}: {e}"))

        self.stdout.write(self.style.SUCCESS(f"Processed {count} conversion(s)"))
