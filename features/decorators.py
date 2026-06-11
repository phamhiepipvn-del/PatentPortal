from django.shortcuts import render
from django.contrib.auth.decorators import user_passes_test
from .models import Feature


def feature_required(codename):
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            try:
                feature = Feature.objects.get(codename=codename)
                if not feature.is_active:
                    return render(request, "features/disabled.html", {"feature": feature}, status=403)
            except Feature.DoesNotExist:
                return render(request, "features/disabled.html", {"feature": None}, status=403)
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
