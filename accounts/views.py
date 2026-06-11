import json
from django.shortcuts import render, redirect
from django.contrib import messages

from config.firebase import verify_token, get_firestore_client
from .utils import log_activity
from .models import ActivityLog


def signup_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    error = None
    if request.method == "POST":
        try:
            id_token = request.POST.get("idToken", "")
            if not id_token:
                error = "Missing authentication token."
            else:
                decoded = verify_token(id_token)
                uid = decoded["uid"]
                email = decoded.get("email", "")
                display_name = decoded.get("name", email.split("@")[0])

                db = get_firestore_client()
                doc_ref = db.collection("users").document(uid)
                if doc_ref.get().exists:
                    error = "Account already exists. Please log in."
                else:
                    from firebase_admin import firestore
                    doc_ref.set({
                        "email": email,
                        "display_name": display_name,
                        "role": "user",
                        "status": "pending",
                        "created_at": firestore.SERVER_TIMESTAMP,
                        "approved_at": None,
                        "approved_by": None,
                    })
                    request.session["firebase_uid"] = uid
                    return redirect("accounts:pending")
        except Exception as e:
            error = f"Signup failed: {e}"
    return render(request, "accounts/signup.html", {"error": error})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    error = None
    if request.method == "POST":
        try:
            id_token = request.POST.get("idToken", "")
            if not id_token:
                error = "Missing authentication token."
            else:
                decoded = verify_token(id_token)
                uid = decoded["uid"]
                email = decoded.get("email", "")

                db = get_firestore_client()
                doc = db.collection("users").document(uid).get()
                if not doc.exists:
                    error = "Account not found. Please sign up first."
                else:
                    data = doc.to_dict()
                    if data.get("status") == "rejected":
                        error = "Your account has been rejected. Contact an administrator."
                    elif data.get("status") == "pending":
                        request.session["firebase_uid"] = uid
                        log_activity(uid, email, "LOGIN")
                        return redirect("accounts:pending")
                    else:
                        request.session["firebase_uid"] = uid
                        log_activity(uid, email, "LOGIN")
                        return redirect("dashboard:home")
        except Exception as e:
            error = f"Login failed: {e}"
    return render(request, "accounts/login.html", {"error": error})


def logout_view(request):
    request.session.flush()
    return redirect("accounts:login")


def pending_view(request):
    return render(request, "accounts/pending_approval.html")


def profile_view(request):
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        display_name = request.POST.get("display_name", "").strip()
        if email or display_name:
            db = get_firestore_client()
            updates = {}
            if email:
                updates["email"] = email
            if display_name:
                updates["display_name"] = display_name
            db.collection("users").document(request.user.uid).update(updates)
            messages.success(request, "Profile updated.")
        return redirect("accounts:profile")
    return render(request, "accounts/profile.html")


def password_reset_view(request):
    return render(request, "accounts/password_reset.html")


def activity_log_view(request):
    if not request.user.is_authenticated or not request.user.is_admin():
        messages.error(request, "Access denied.")
        return redirect("dashboard:home")
    logs = ActivityLog.objects.all()[:200]
    return render(request, "accounts/activity_log.html", {"logs": logs})
