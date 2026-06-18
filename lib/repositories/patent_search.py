from firebase_admin import firestore
from .base import BaseRepository


class PatentSearchRepository(BaseRepository):
    collection_name = "patent_searches"

    def list_by_uid(self, uid, limit=10):
        return self.stream(
            filters=[("uid", "==", uid)],
            order_by=("created_at", firestore.Query.DESCENDING),
            limit=limit,
        )
