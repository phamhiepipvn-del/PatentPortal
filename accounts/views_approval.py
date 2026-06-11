from django.shortcuts import render, redirect
from django.contrib import messages
from django.urls import reverse
from firebase_admin import firestore

from config.firebase import get_firestore_client
from .utils import log_activity


def approval_dashboard(request):
    if not request.user.is_authenticated or not request.user.is_admin():
        messages.error(request, "Access denied.")
        return redirect("dashboard:home")

    db = get_firestore_client()
    pending_docs = db.collection("users").where("status", "==", "pending").stream()
    users = []
    for doc in pending_docs:
        data = doc.to_dict()
        users.append({
            "uid": doc.id,
            "email": data.get("email", ""),
            "display_name": data.get("display_name", ""),
            "created_at": data.get("created_at"),
        })

    return render(request, "accounts/approval.html", {"pending_users": users})


def approve_user(request, uid):
    if not request.user.is_authenticated or not request.user.is_admin():
        messages.error(request, "Access denied.")
        return redirect("dashboard:home")

    db = get_firestore_client()
    doc_ref = db.collection("users").document(uid)
    doc = doc_ref.get()
    if doc.exists and doc.to_dict().get("status") == "pending":
        doc_ref.update({
            "status": "approved",
            "approved_at": firestore.SERVER_TIMESTAMP,
            "approved_by": request.user.uid,
        })
        log_activity(request.user.uid, request.user.email, "APPROVE_USER", uid)
        messages.success(request, f"User {uid} approved.")
    return redirect("accounts:approval_dashboard")


def reject_user(request, uid):
    if not request.user.is_authenticated or not request.user.is_admin():
        messages.error(request, "Access denied.")
        return redirect("dashboard:home")

    db = get_firestore_client()
    doc_ref = db.collection("users").document(uid)
    doc = doc_ref.get()
    if doc.exists and doc.to_dict().get("status") == "pending":
        doc_ref.update({
            "status": "rejected",
        })
        log_activity(request.user.uid, request.user.email, "REJECT_USER", uid)
        messages.success(request, f"User {uid} rejected.")
    return redirect("accounts:approval_dashboard")
