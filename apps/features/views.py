from functools import wraps
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import Http404
from lib.repositories import features


def admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        if not request.user.is_admin():
            messages.error(request, "Access denied. Admin privileges required.")
            return redirect("dashboard:home")
        return view_func(request, *args, **kwargs)
    return wrapper


@admin_required
def feature_dashboard(request):
    return render(request, "features/dashboard.html", {"features": features.list_all()})


@admin_required
def toggle_feature_view(request, feature_id):
    feature = features.toggle(feature_id)
    messages.success(request, f"{feature['name']} is now {'active' if feature['is_active'] else 'inactive'}.")
    return redirect("features:dashboard")


@admin_required
def create_feature(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        codename = request.POST.get("codename", "").strip()
        description = request.POST.get("description", "").strip()
        is_active = request.POST.get("is_active") == "on"
        if not name or not codename:
            messages.error(request, "Name and codename are required.")
        else:
            existing = features.first(filters=[("codename", "==", codename)])
            if existing:
                messages.error(request, f"Feature with codename '{codename}' already exists.")
            else:
                features.create({
                    "name": name,
                    "codename": codename,
                    "description": description,
                    "is_active": is_active,
                })
                messages.success(request, f"Feature '{name}' created.")
        return redirect("features:dashboard")
    return redirect("features:dashboard")


@admin_required
def delete_feature(request, feature_id):
    try:
        feature = features.get(feature_id)
        features.delete(feature_id)
        messages.success(request, f"Feature '{feature.get('name', feature_id)}' deleted.")
    except Http404:
        messages.error(request, "Feature not found.")
    return redirect("features:dashboard")
