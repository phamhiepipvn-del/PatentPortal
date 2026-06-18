from django.conf import settings


def firebase_user(request):
    return {
        "user": request.user,
        "firebase_api_key": settings.FIREBASE_WEB_API_KEY,
        "firebase_project_id": settings.FIREBASE_PROJECT_ID,
    }
