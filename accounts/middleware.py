from django.shortcuts import redirect
from django.urls import reverse

from config.firebase import verify_token, get_firestore_client
from .firebase_user import FirebaseUser, AnonymousFirebaseUser


def _fetch_firebase_user(uid):
    try:
        db = get_firestore_client()
        doc = db.collection("users").document(uid).get()
        if doc.exists:
            data = doc.to_dict()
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
        # Admin paths: let Django auth handle (staff users)
        if request.path.startswith("/admin/"):
            return self.get_response(request)

        fb_user = None

        # 1. Try session-based auth (established after Firebase login)
        uid = request.session.get("firebase_uid")
        if uid:
            fb_user = _fetch_firebase_user(uid)

        # 2. Try Authorization header (for API/token-based requests)
        if fb_user is None:
            auth_header = request.META.get("HTTP_AUTHORIZATION", "")
            if auth_header.startswith("Bearer "):
                id_token = auth_header[7:]
                try:
                    decoded = verify_token(id_token)
                    fb_user = _fetch_firebase_user(decoded["uid"])
                except Exception:
                    pass

        request.user = fb_user if fb_user else AnonymousFirebaseUser()

        # Pending approval check
        if request.user.is_authenticated and not request.user.is_approved():
            allowed_paths = [
                reverse("accounts:pending"),
                reverse("accounts:logout"),
                reverse("admin:index"),
            ]
            if request.path not in allowed_paths and not request.path.startswith("/admin/"):
                return redirect("accounts:pending")

        return self.get_response(request)
