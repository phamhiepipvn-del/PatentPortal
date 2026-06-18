import logging
from functools import wraps
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.cache import cache
from firebase_admin import firestore

from lib.firebase import get_firestore_client
from .utils import log_activity
from apps.notifications.services import _send_email
from lib.repositories.base import BaseRepository

logger = logging.getLogger(__name__)


def admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        if not request.user.is_admin():
            messages.error(request, "Access denied.")
            return redirect("dashboard:home")
        return view_func(request, *args, **kwargs)
    return wrapper


@admin_required
def admin_dashboard(request):
    db = get_firestore_client()

    stats_doc = db.collection("_admin").document("_stats").get()
    if stats_doc.exists:
        stats = stats_doc.to_dict()
        user_stats = stats.get("users", {})
        conv_stats = stats.get("conversions", {})
    else:
        user_stats = {"total": 0, "pending": 0, "approved": 0, "rejected": 0}
        conv_stats = {"total": 0, "recent_30d": 0}

    repo = BaseRepository()
    repo.collection_name = "activity_logs"
    recent_activity = repo.stream(order_by=("created_at", firestore.Query.DESCENDING), limit=10)

    return render(request, "accounts/admin/dashboard.html", {
        "user_stats": user_stats,
        "total_conversions": conv_stats.get("total", 0),
        "recent_conversions": conv_stats.get("recent_30d", 0),
        "recent_activity": recent_activity,
    })


@admin_required
def admin_users(request):
    db = get_firestore_client()
    page_size = 25
    search = request.GET.get("search", "").lower()
    status_filter = request.GET.get("status", "")
    role_filter = request.GET.get("role", "")
    cursor_id = request.GET.get("cursor", "")

    ref = db.collection("users")
    if status_filter:
        ref = ref.where("status", "==", status_filter)
    if role_filter:
        ref = ref.where("role", "==", role_filter)
    ref = ref.order_by("status")

    if cursor_id:
        cursor_doc = db.collection("users").document(cursor_id).get()
        if cursor_doc.exists:
            ref = ref.start_after(cursor_doc)

    fetch_limit = page_size * 3 if search else page_size + 1
    ref = ref.limit(fetch_limit)
    docs = list(ref.stream())

    all_users = []
    for doc in docs:
        data = doc.to_dict()
        email = data.get("email", "")
        display_name = data.get("display_name", "")
        if search and search not in email.lower() and search not in display_name.lower():
            continue
        all_users.append({
            "uid": doc.id,
            "email": email,
            "display_name": display_name,
            "status": data.get("status", ""),
            "role": data.get("role", "user"),
            "created_at": data.get("created_at"),
        })

    page = all_users[:page_size]
    has_next = len(all_users) > page_size
    next_cursor = page[-1]["uid"] if page and has_next else ""

    return render(request, "accounts/admin/users.html", {
        "users": page,
        "search": search,
        "status_filter": status_filter,
        "role_filter": role_filter,
        "next_cursor": next_cursor,
        "cursor": cursor_id,
    })


@admin_required
def admin_user_edit(request, uid):
    db = get_firestore_client()
    doc_ref = db.collection("users").document(uid)
    doc = doc_ref.get()
    if not doc.exists:
        messages.error(request, "User not found.")
        return redirect("accounts:admin_users")

    user_data = doc.to_dict()

    if request.method == "POST":
        display_name = request.POST.get("display_name", "").strip()
        email = request.POST.get("email", "").strip()
        role = request.POST.get("role", "user")
        status = request.POST.get("status", "pending")

        updates = {}
        if display_name and display_name != user_data.get("display_name"):
            updates["display_name"] = display_name
        if email and email != user_data.get("email"):
            updates["email"] = email
        if role in ("user", "admin") and role != user_data.get("role"):
            updates["role"] = role
        if status in ("pending", "approved", "rejected") and status != user_data.get("status"):
            updates["status"] = status
            if status == "approved":
                updates["approved_at"] = firestore.SERVER_TIMESTAMP
                updates["approved_by"] = request.user.uid

        if updates:
            doc_ref.update(updates)
            cache.delete(f"user:{uid}")
            log_activity(request.user.uid, request.user.email, "ADMIN_EDIT_USER", f"Updated {uid}: {', '.join(updates.keys())}")
            messages.success(request, f"User {user_data.get('email', uid)} updated.")
        else:
            messages.info(request, "No changes detected.")
        return redirect("accounts:admin_users")

    return render(request, "accounts/admin/user_edit.html", {"user": user_data, "uid": uid})


@admin_required
def admin_conversions(request):
    uid_filter = request.GET.get("uid", "")
    status_filter = request.GET.get("status", "")
    cursor_id = request.GET.get("cursor", "")
    page_size = 25
    db = get_firestore_client()

    ref = db.collection("conversions")
    if uid_filter:
        ref = ref.where("uid", "==", uid_filter)
    if status_filter:
        ref = ref.where("status", "==", status_filter)
    ref = ref.order_by("created_at", direction=firestore.Query.DESCENDING)

    if cursor_id:
        cursor_doc = db.collection("conversions").document(cursor_id).get()
        if cursor_doc.exists:
            ref = ref.start_after(cursor_doc)

    ref = ref.limit(page_size + 1)
    docs = list(ref.stream())
    has_next = len(docs) > page_size
    page_docs = docs[:page_size]

    all_convos = []
    for doc in page_docs:
        data = doc.to_dict()
        all_convos.append({
            "id": doc.id,
            "uid": data.get("uid", ""),
            "file_name": data.get("file_name", ""),
            "record_count": data.get("record_count", 0),
            "status": data.get("status", ""),
            "created_at": data.get("created_at"),
        })

    next_cursor = page_docs[-1].id if page_docs and has_next else ""

    users_list = [{"uid": doc.id, "email": doc.to_dict().get("email", "")} for doc in db.collection("users").stream()]

    return render(request, "accounts/admin/conversions.html", {
        "conversions": all_convos,
        "users": users_list,
        "uid_filter": uid_filter,
        "status_filter": status_filter,
        "next_cursor": next_cursor,
        "cursor": cursor_id,
    })


@admin_required
def admin_conversion_delete(request, conversion_id):
    db = get_firestore_client()
    doc_ref = db.collection("conversions").document(conversion_id)
    doc = doc_ref.get()
    if doc.exists:
        doc_ref.delete()
        messages.success(request, f"Conversion {conversion_id} deleted.")
    else:
        messages.error(request, "Conversion not found.")
    return redirect("accounts:admin_conversions")


@admin_required
def admin_send_notification(request):
    db = get_firestore_client()
    all_users = [{"uid": doc.id, **doc.to_dict()} for doc in db.collection("users").stream()]

    if request.method == "POST":
        target_uid = request.POST.get("user_uid", "")
        title = request.POST.get("title", "").strip()
        message = request.POST.get("message", "").strip()
        send_email = request.POST.get("send_email") == "on"

        if not target_uid or not title:
            messages.error(request, "User and title are required.")
        else:
            user_data = next((u for u in all_users if u["uid"] == target_uid), None)
            if user_data:
                repo = BaseRepository()
                repo.collection_name = "notifications"
                repo.create({
                    "uid": target_uid,
                    "type": "INFO",
                    "title": title,
                    "message": message,
                    "read": False,
                })
                if send_email and user_data.get("email"):
                    _send_email(user_data["email"], title, message)
                log_activity(request.user.uid, request.user.email, "ADMIN_NOTIFY", f"Notified {user_data.get('email', target_uid)}: {title}")
                messages.success(request, f"Notification sent to {user_data.get('display_name', target_uid)}.")
            else:
                messages.error(request, "User not found.")
        return redirect("accounts:admin_send_notification")

    return render(request, "accounts/admin/send_notification.html", {"users": all_users})
