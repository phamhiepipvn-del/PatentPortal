from django.core.cache import cache
from django.http import Http404
from lib.firebase import get_firestore_client
from firebase_admin import firestore
from google.cloud.firestore_v1.base_query import FieldFilter


def _doc_to_dict(doc):
    data = doc.to_dict()
    if data:
        data["id"] = doc.id
    return data


class BaseRepository:
    collection_name = None
    cache_ttl = 0

    def _ref(self):
        return get_firestore_client().collection(self.collection_name)

    def _cache_key(self, prefix, **params):
        items = sorted(params.items())
        return f"repo:{self.collection_name}:{prefix}:{hash(tuple(items))}"

    def get(self, doc_id, owner_field=None, owner_uid=None):
        doc = self._ref().document(doc_id).get()
        if not doc.exists:
            raise Http404
        data = _doc_to_dict(doc)
        if owner_field and owner_uid and data.get(owner_field) != owner_uid:
            raise Http404
        return data

    def create(self, data):
        data["created_at"] = firestore.SERVER_TIMESTAMP
        doc_ref = self._ref().document()
        doc_ref.set(data)
        data["id"] = doc_ref.id
        return data

    def update(self, doc_id, data):
        data.pop("id", None)
        data.pop("created_at", None)
        self._ref().document(doc_id).update(data)

    def delete(self, doc_id):
        self._ref().document(doc_id).delete()

    def batch_delete(self, doc_ids):
        db = get_firestore_client()
        batch = db.batch()
        for doc_id in doc_ids:
            batch.delete(self._ref().document(doc_id))
        batch.commit()

    def _apply_filters(self, ref, filters):
        if filters:
            for filt in filters:
                if len(filt) == 3:
                    key, op, value = filt
                else:
                    key, value = filt
                    op = "=="
                ref = ref.where(filter=FieldFilter(key, op, value))
        return ref

    def stream(self, filters=None, order_by=None, limit=None, offset=None):
        ref = self._apply_filters(self._ref(), filters)
        if order_by:
            field, direction = order_by
            ref = ref.order_by(field, direction=direction)
        if limit:
            ref = ref.limit(limit)
        if offset:
            ref = ref.offset(offset)
        return [_doc_to_dict(d) for d in ref.stream()]

    def count(self, filters=None):
        ref = self._apply_filters(self._ref(), filters)
        result = ref.count().get()
        return int(result[0][0].value)

    def first(self, filters=None):
        docs = list(self._apply_filters(self._ref(), filters).limit(1).stream())
        return _doc_to_dict(docs[0]) if docs else None

    def get_cached(self, doc_id, owner_field=None, owner_uid=None):
        if not self.cache_ttl:
            return self.get(doc_id, owner_field, owner_uid)
        key = self._cache_key("get", doc_id=doc_id)
        data = cache.get(key)
        if data is None:
            data = self.get(doc_id, owner_field, owner_uid)
            cache.set(key, data, self.cache_ttl)
        return data

    def count_cached(self, **filters_dict):
        if not self.cache_ttl:
            return self.count(filters=list(filters_dict.items()))
        key = self._cache_key("count", **filters_dict)
        val = cache.get(key)
        if val is None:
            val = self.count(filters=list(filters_dict.items()))
            cache.set(key, val, self.cache_ttl)
        return val

    def stream_cached(self, **kwargs):
        if not self.cache_ttl:
            return self.stream(**kwargs)
        key = self._cache_key("stream", **kwargs)
        data = cache.get(key)
        if data is None:
            data = self.stream(**kwargs)
            cache.set(key, data, self.cache_ttl)
        return data
