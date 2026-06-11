from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from .models import Feature


@staff_member_required
def feature_dashboard(request):
    features = Feature.objects.all()
    return render(request, "features/dashboard.html", {"features": features})


@staff_member_required
def toggle_feature(request, feature_id):
    feature = get_object_or_404(Feature, id=feature_id)
    feature.is_active = not feature.is_active
    feature.save()
    messages.success(request, f"{feature.name} is now {'active' if feature.is_active else 'inactive'}.")
    return redirect("features:dashboard")
