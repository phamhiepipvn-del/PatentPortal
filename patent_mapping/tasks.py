from django_q.tasks import async_task


def enrich_conversion(conversion_id):
    """Background task: enrich a conversion's records with EPO family data."""
    from patent_mapping.models import Conversion
    from patent_mapping.utils import get_epo_service, enrich_with_family_data
    from notifications.services import notify_conversion_complete

    try:
        conversion = Conversion.objects.get(id=conversion_id)
        records = conversion.output_json
        epo_service = get_epo_service()
        enriched = enrich_with_family_data(records, epo_service=epo_service, delay=0.5)
        conversion.output_json = enriched
        conversion.record_count = len(enriched)
        conversion.status = "COMPLETED"
        conversion.save()
        notify_conversion_complete(conversion.uid, conversion)
    except Exception as exc:
        try:
            conv = Conversion.objects.get(id=conversion_id)
            conv.status = "FAILED"
            conv.save()
        except Conversion.DoesNotExist:
            pass


def run_enrichment(conversion_id):
    async_task("patent_mapping.tasks.enrich_conversion", conversion_id)
