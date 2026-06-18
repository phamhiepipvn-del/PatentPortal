from django.shortcuts import render
from lib.repositories import features


def feature_required(codename):
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            try:
                feature = features.get_by_codename(codename)
                if not feature.get("is_active"):
                    return render(request, "features/disabled.html", {"feature": feature}, status=403)
            except Exception:
                return render(request, "features/disabled.html", {"feature": None}, status=403)
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
