import threading
from lib.repositories import conversions


def enrich_conversion(conversion_id):
    """Background task: enrich a conversion's records with EPO family data."""
    from apps.patent_mapping.utils import get_epo_service, enrich_with_family_data
    from apps.notifications.services import notify_conversion_complete

    try:
        conversion = conversions.get(conversion_id)
        records = conversion.get("output_json") or []
        epo_service = get_epo_service()
        enriched = enrich_with_family_data(records, epo_service=epo_service, delay=0.5)
        conversions.update(conversion_id, {
            "output_json": enriched,
            "record_count": len(enriched),
            "status": "COMPLETED",
        })
        conversion["output_json"] = enriched
        conversion["record_count"] = len(enriched)
        conversion["status"] = "COMPLETED"
        notify_conversion_complete(conversion.get("uid"), conversion)
    except Exception:
        try:
            conversions.update(conversion_id, {"status": "FAILED"})
        except Exception:
            pass


def run_enrichment(conversion_id):
    thread = threading.Thread(target=enrich_conversion, args=(conversion_id,), daemon=True)
    thread.start()
