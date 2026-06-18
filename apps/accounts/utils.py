from lib.repositories.base import BaseRepository

_activity_logs = BaseRepository()
_activity_logs.collection_name = "activity_logs"


def log_activity(uid, email, action, details=""):
    _activity_logs.create({"uid": uid, "email": email, "action": action, "details": details})
