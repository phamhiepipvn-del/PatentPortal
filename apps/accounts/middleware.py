from django.shortcuts import redirect
from django.urls import reverse
from django.core.cache import cache

from lib.firebase import verify_token, get_firestore_client
from .firebase_user import FirebaseUser, AnonymousFirebaseUser


def _fetch_firebase_user(request, uid):
    role = request.session.get("user_role")
    if role:
        return FirebaseUser(
            uid=uid,
            email=request.session.get("user_email", ""),
            display_name=request.session.get("user_display_name", ""),
            role=role,
            status=request.session.get("user_status", "pending"),
        )
    cached = cache.get(f"user:{uid}")
    if cached:
        return FirebaseUser(
            uid=uid,
            email=cached.get("email", ""),
            display_name=cached.get("display_name", ""),
            role=cached.get("role", "user"),
            status=cached.get("status", "pending"),
        )
    try:
        db = get_firestore_client()
        doc = db.collection("users").document(uid).get()
        if doc.exists:
            data = doc.to_dict()
            cache.set(f"user:{uid}", data, 60)
            return FirebaseUser(
                uid=uid,
                email=data.get("email", ""),
                display_name=data.get("display_name", ""),
                role=data.get("role", "user"),
                status=data.get("status", "pending"),
            )
    except Exception:
        pass
    return None


class FirebaseAuthMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        fb_user = None

        uid = request.session.get("firebase_uid")
        if uid:
            fb_user = _fetch_firebase_user(request, uid)

        if fb_user is None:
            auth_header = request.META.get("HTTP_AUTHORIZATION", "")
            if auth_header.startswith("Bearer "):
                id_token = auth_header[7:]
                try:
                    decoded = verify_token(id_token)
                    fb_user = _fetch_firebase_user(request, decoded["uid"])
                except Exception:
                    pass

        request.user = fb_user if fb_user else AnonymousFirebaseUser()

        if request.user.is_authenticated and not request.user.is_approved():
            allowed_paths = [
                reverse("accounts:pending"),
                reverse("accounts:login"),
                reverse("accounts:signup"),
                reverse("accounts:logout"),
            ]
            if request.path not in allowed_paths:
                return redirect("accounts:pending")

        return self.get_response(request)
