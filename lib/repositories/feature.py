from django.core.cache import cache
from django.http import Http404
from firebase_admin import firestore
from .base import BaseRepository


FEATURES_SEED = [
    {
        "codename": "patent_mapping",
        "name": "Patent Family Mapping",
        "description": "Upload Excel files, convert to JSON, and search EPO patent data.",
        "is_active": True,
    },
]


class FeatureRepository(BaseRepository):
    collection_name = "features"
    cache_ttl = 300

    def list_all(self):
        return self.stream_cached(order_by=("codename", firestore.Query.ASCENDING))

    def get_by_codename(self, codename):
        doc = self.first(filters=[("codename", "==", codename)])
        if not doc:
            raise Http404
        return doc

    def toggle(self, feature_id):
        doc = self.get(feature_id)
        new_active = not doc.get("is_active", False)
        self.update(feature_id, {"is_active": new_active})
        cache.delete(self._cache_key("active_map"))
        return {**doc, "is_active": new_active}

    def get_active_map(self):
        key = self._cache_key("active_map")
        result = cache.get(key)
        if result is None:
            features = self.list_all()
            result = {f["codename"]: f.get("is_active", False) for f in features}
            cache.set(key, result, self.cache_ttl)
        return result

    def seed(self):
        for data in FEATURES_SEED:
            existing = self.first(filters=[("codename", "==", data["codename"])])
            if existing:
                self.update(existing["id"], data)
            else:
                data_copy = {**data, "created_at": firestore.SERVER_TIMESTAMP}
                self._ref().document().set(data_copy)
