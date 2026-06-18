from django.core.cache import cache
from .base import BaseRepository


class UserRepository(BaseRepository):
    collection_name = "users"

    def get_cached(self, uid, ttl=60):
        key = f"user:{uid}"
        data = cache.get(key)
        if data is None:
            data = self.get(uid)
            if data:
                data.pop("id", None)
                cache.set(key, data, ttl)
        return data

    def get_admin_uids_and_emails(self):
        key = "users:admins"
        data = cache.get(key)
        if data is None:
            docs = self._ref().where("role", "==", "admin").stream()
            data = [(doc.id, doc.to_dict().get("email", "")) for doc in docs]
            cache.set(key, data, 300)
        return data
