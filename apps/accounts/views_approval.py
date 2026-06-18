import logging
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.cache import cache
from firebase_admin import firestore

from lib.firebase import get_firestore_client, delete_auth_user
from .utils import log_activity
from apps.notifications.services import notify_user_approved, notify_user_rejected

logger = logging.getLogger(__name__)


def approval_dashboard(request):
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    if not request.user.is_admin():
        messages.error(request, "Access denied.")
        return redirect("dashboard:home")

    db = get_firestore_client()

    page_size = 50
    cursor_id = request.GET.get("cursor", "")
    filter_status = request.GET.get("status", "")

    ref = db.collection("users").order_by("status")
    if filter_status:
        ref = ref.where("status", "==", filter_status)

    if cursor_id:
        cursor_doc = db.collection("users").document(cursor_id).get()
        if cursor_doc.exists:
            ref = ref.start_after(cursor_doc)

    ref = ref.limit(page_size + 1)
    docs = list(ref.stream())
    has_next = len(docs) > page_size
    page_docs = docs[:page_size]

    users = []
    for doc in page_docs:
        data = doc.to_dict()
        users.append({
            "uid": doc.id,
            "email": data.get("email", ""),
            "display_name": data.get("display_name", ""),
            "status": data.get("status", ""),
            "created_at": data.get("created_at"),
        })

    next_cursor = page_docs[-1].id if page_docs and has_next else ""

    return render(request, "accounts/approval.html", {
        "users": users,
        "filter_status": filter_status,
        "next_cursor": next_cursor,
        "cursor": cursor_id,
    })


def approve_user(request, uid):
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    if not request.user.is_admin():
        messages.error(request, "Access denied.")
        return redirect("dashboard:home")

    db = get_firestore_client()
    doc_ref = db.collection("users").document(uid)
    doc = doc_ref.get()
    if doc.exists and doc.to_dict().get("status") == "pending":
        data = doc.to_dict()
        doc_ref.update({
            "status": "approved",
            "approved_at": firestore.SERVER_TIMESTAMP,
            "approved_by": request.user.uid,
        })
        cache.delete(f"user:{uid}")
        log_activity(request.user.uid, request.user.email, "APPROVE_USER", uid)
        notify_user_approved(uid, data.get("email", ""), data.get("display_name", ""))
        messages.success(request, f"User {uid} approved.")
    return redirect("accounts:approval_dashboard")


def reject_user(request, uid):
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    if not request.user.is_admin():
        messages.error(request, "Access denied.")
        return redirect("dashboard:home")

    db = get_firestore_client()
    doc_ref = db.collection("users").document(uid)
    doc = doc_ref.get()
    if doc.exists and doc.to_dict().get("status") == "pending":
        data = doc.to_dict()
        doc_ref.update({
            "status": "rejected",
        })
        cache.delete(f"user:{uid}")
        log_activity(request.user.uid, request.user.email, "REJECT_USER", uid)
        notify_user_rejected(uid, data.get("email", ""), data.get("display_name", ""))
        messages.success(request, f"User {uid} rejected.")
    return redirect("accounts:approval_dashboard")


def delete_user(request, uid):
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    if not request.user.is_admin():
        messages.error(request, "Access denied.")
        return redirect("dashboard:home")

    db = get_firestore_client()
    doc_ref = db.collection("users").document(uid)
    doc = doc_ref.get()
    if doc.exists:
        doc_ref.delete()
        cache.delete(f"user:{uid}")
    try:
        delete_auth_user(uid)
    except Exception as e:
        logger.warning("Could not delete Firebase Auth user %s: %s", uid, e)

    log_activity(request.user.uid, request.user.email, "DELETE_USER", uid)
    messages.success(request, f"User {uid} deleted.")
    return redirect("accounts:approval_dashboard")
