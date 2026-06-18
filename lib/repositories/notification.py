from django.core.cache import cache
from firebase_admin import firestore
from lib.firebase import get_firestore_client
from .base import BaseRepository


class NotificationRepository(BaseRepository):
    collection_name = "notifications"

    def list(self, uid, ntype=None, read=None, sort="-created_at", limit=None, offset=None):
        filters = [("uid", "==", uid)]
        if ntype:
            filters.append(("type", "==", ntype))
        if read is not None:
            filters.append(("read", "==", read))

        if sort in ("created_at", "-created_at"):
            direction = firestore.Query.DESCENDING if sort.startswith("-") else firestore.Query.ASCENDING
            return self.stream(filters=filters, order_by=("created_at", direction), limit=limit, offset=offset)

        records = self.stream(filters=filters)
        reverse = sort.startswith("-")
        field = sort.lstrip("-")
        records.sort(key=lambda r: r.get(field) or "", reverse=reverse)
        if offset:
            records = records[offset:]
        if limit:
            records = records[:limit]
        return records

    def count_unread(self, uid):
        key = f"notif:unread:{uid}"
        val = cache.get(key)
        if val is None:
            val = self.count(filters=[("uid", "==", uid), ("read", "==", False)])
            cache.set(key, val, 30)
        return val

    def mark_read(self, notification_id):
        self.update(notification_id, {"read": True})

    def mark_all_read(self, uid):
        docs = self._ref().where("uid", "==", uid).where("read", "==", False).stream()
        db = get_firestore_client()
        batch = db.batch()
        count = 0
        for doc in docs:
            batch.update(doc.reference, {"read": True})
            count += 1
            if count % 500 == 0:
                batch.commit()
                batch = db.batch()
        if count % 500 != 0:
            batch.commit()
