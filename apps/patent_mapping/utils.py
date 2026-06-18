import sys
from pathlib import Path
from django.conf import settings

PATENT_DIR = Path(settings.PATENT_FAMILY_MAPPING_DIR)
if PATENT_DIR.exists() and str(PATENT_DIR) not in sys.path:
    sys.path.insert(0, str(PATENT_DIR))

try:
    from patent_family_mapping.excel_converter import read_excel_to_records as _original_read
    from patent_family_mapping.epo_patent_service import EpoPatentService
    from patent_family_mapping.epo_auth_service import EpoAuthService
    from patent_family_mapping.family_mapper import enrich_with_family_data as _enrich

    IMPORT_OK = True
except ImportError:
    _original_read = None
    EpoPatentService = None
    EpoAuthService = None
    _enrich = None
    IMPORT_OK = False


def read_excel_to_records(filepath, sheet_index=2):
    if _original_read is None:
        raise ImportError(
            "PatentFamilyMapping package not found. "
            f"Set PATENT_FAMILY_MAPPING_DIR in .env to point to the PatentFamilyMapping directory. "
            f"Current value: {PATENT_DIR}"
        )
    return _original_read(filepath, sheet_index)


def get_epo_service():
    if EpoAuthService is None or EpoPatentService is None:
        raise ImportError("PatentFamilyMapping package not found.")
    auth = EpoAuthService(
        client_id=settings.EPO_CLIENT_ID or None,
        client_secret=settings.EPO_CLIENT_SECRET or None,
    )
    return EpoPatentService(auth_service=auth)


def enrich_with_family_data(records, epo_service=None, pct_field="SO_PCT", type_field="LOAI_DON", ut_field="UT", delay=0.5):
    """Enrich patent records with EPO family data."""
    if _enrich is None:
        raise ImportError("PatentFamilyMapping package not found.")
    if epo_service is None:
        epo_service = get_epo_service()
    return _enrich(records, epo_service, pct_field=pct_field, type_field=type_field, ut_field=ut_field, delay=delay)
