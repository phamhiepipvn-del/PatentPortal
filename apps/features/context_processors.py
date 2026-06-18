from lib.repositories import features


def active_features(request):
    if not request.user.is_authenticated:
        return {"active_features": {}}
    try:
        return {"active_features": features.get_active_map()}
    except Exception:
        return {"active_features": {}}
