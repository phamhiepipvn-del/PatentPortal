from django.db.models import QuerySet
from django.db.utils import OperationalError, ProgrammingError


def active_features(request):
    try:
        from .models import Feature
        features = {f.codename: f.is_active for f in Feature.objects.all()}
    except (OperationalError, ProgrammingError, ImportError):
        features = {}
    return {"active_features": features}
