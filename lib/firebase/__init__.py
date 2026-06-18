import os
import firebase_admin
from firebase_admin import auth, credentials, firestore, storage
from django.conf import settings
from django.core.cache import cache


_initialized = False
_TOKEN_CACHE_TTL = 600


def _ensure_initialized():
    global _initialized
    if _initialized:
        return
    path = settings.FIREBASE_SERVICE_ACCOUNT_PATH
    if not path or not os.path.isfile(path):
        raise RuntimeError(
            f"Firebase service account not found at: {path}. "
            "Set FIREBASE_SERVICE_ACCOUNT_PATH in .env"
        )
    cred = credentials.Certificate(path)
    firebase_admin.initialize_app(cred)
    _initialized = True


def verify_token(id_token: str) -> dict:
    cache_key = f"verify_token:{id_token}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    _ensure_initialized()
    decoded = auth.verify_id_token(id_token)
    cache.set(cache_key, decoded, _TOKEN_CACHE_TTL)
    return decoded


def get_user_record(uid: str) -> dict:
    _ensure_initialized()
    user = auth.get_user(uid)
    return {
        "uid": user.uid,
        "email": user.email or "",
        "display_name": user.display_name or user.email or "User",
    }


def create_auth_user(email: str, password: str, display_name: str = ""):
    _ensure_initialized()
    user = auth.create_user(
        email=email,
        password=password,
        display_name=display_name or email.split("@")[0],
    )
    return user


def delete_auth_user(uid: str):
    _ensure_initialized()
    auth.delete_user(uid)


def get_firestore_client():
    _ensure_initialized()
    return firestore.client()


def get_storage_bucket():
    _ensure_initialized()
    return storage.bucket()
