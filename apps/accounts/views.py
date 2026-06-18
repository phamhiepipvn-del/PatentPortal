from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.cache import cache

from firebase_admin import firestore
from lib.firebase import verify_token, get_firestore_client
from .utils import log_activity
from lib.repositories import users
from apps.notifications.services import notify_admin_new_signup


def _set_session_user(request, uid, data):
    request.session["firebase_uid"] = uid
    request.session["user_role"] = data.get("role", "user")
    request.session["user_status"] = data.get("status", "pending")
    request.session["user_display_name"] = data.get("display_name", "")
    request.session["user_email"] = data.get("email", "")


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
                doc = doc_ref.get()
                if doc.exists:
                    data = doc.to_dict()
                    if data.get("status") == "rejected":
                        doc_ref.set({
                            "email": email,
                            "display_name": display_name,
                            "role": "user",
                            "status": "pending",
                            "created_at": firestore.SERVER_TIMESTAMP,
                            "approved_at": None,
                            "approved_by": None,
                        })
                        notify_admin_new_signup(uid, email, display_name)
                        messages.success(request, "Account created. An administrator must approve your access before you can log in.")
                        return redirect("accounts:login")
                    else:
                        error = "Account already exists. Please log in."
                else:
                    doc_ref.set({
                        "email": email,
                        "display_name": display_name,
                        "role": "user",
                        "status": "pending",
                        "created_at": firestore.SERVER_TIMESTAMP,
                        "approved_at": None,
                        "approved_by": None,
                    })
                    notify_admin_new_signup(uid, email, display_name)
                    messages.success(request, "Account created. An administrator must approve your access before you can log in.")
                    return redirect("accounts:login")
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

                data = users.get_cached(uid)
                if data is None:
                    db = get_firestore_client()
                    doc = db.collection("users").document(uid).get()
                    if not doc.exists:
                        error = "Account not found. Please sign up first."
                    else:
                        data = doc.to_dict()
                        if data.get("status") == "rejected":
                            error = "Your account has been rejected. Contact an administrator."
                        else:
                            _set_session_user(request, uid, data)
                            log_activity(uid, email, "LOGIN")
                            if data.get("status") == "pending":
                                return redirect("accounts:pending")
                            return redirect("dashboard:home")
                else:
                    if data.get("status") == "rejected":
                        error = "Your account has been rejected. Contact an administrator."
                    else:
                        _set_session_user(request, uid, data)
                        log_activity(uid, email, "LOGIN")
                        if data.get("status") == "pending":
                            return redirect("accounts:pending")
                        return redirect("dashboard:home")
        except Exception as e:
            error = f"Login failed: {e}"
    return render(request, "accounts/login.html", {"error": error})


def logout_view(request):
    cache.delete(f"user:{request.session.pop('firebase_uid', '')}")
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
            updates = {}
            if email:
                updates["email"] = email
            if display_name:
                updates["display_name"] = display_name
            users.update(request.user.uid, updates)
            cache.delete(f"user:{request.user.uid}")
            if request.session.get("firebase_uid") == request.user.uid:
                if email:
                    request.session["user_email"] = email
                if display_name:
                    request.session["user_display_name"] = display_name
            messages.success(request, "Profile updated.")
        return redirect("accounts:profile")
    return render(request, "accounts/profile.html")


def password_reset_view(request):
    return render(request, "accounts/password_reset.html")


def activity_log_view(request):
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    if not request.user.is_admin():
        messages.error(request, "Access denied.")
        return redirect("dashboard:home")

    user_filter = request.GET.get("user", "").strip()
    action_filter = request.GET.get("action", "").strip()
    from_date = request.GET.get("from_date", "").strip()
    to_date = request.GET.get("to_date", "").strip()

    from lib.repositories.base import BaseRepository
    repo = BaseRepository()
    repo.collection_name = "activity_logs"
    logs = repo.stream(order_by=("created_at", firestore.Query.DESCENDING), limit=500)

    if user_filter:
        logs = [l for l in logs if user_filter.lower() in l.get("email", "").lower()]
    if action_filter:
        logs = [l for l in logs if l.get("action", "") == action_filter]
    if from_date:
        logs = [l for l in logs if l.get("created_at") and hasattr(l["created_at"], "strftime") and l["created_at"].strftime("%Y-%m-%d") >= from_date]
    if to_date:
        logs = [l for l in logs if l.get("created_at") and hasattr(l["created_at"], "strftime") and l["created_at"].strftime("%Y-%m-%d") <= to_date]

    logs = logs[:200]

    return render(request, "accounts/activity_log.html", {
        "logs": logs,
        "user_filter": user_filter,
        "action_filter": action_filter,
        "from_date": from_date,
        "to_date": to_date,
    })
