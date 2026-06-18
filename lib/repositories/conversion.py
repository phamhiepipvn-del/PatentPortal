from firebase_admin import firestore
from .base import BaseRepository


class ConversionRepository(BaseRepository):
    collection_name = "conversions"
    max_list = 500

    def list(self, uid, sort="-created_at", search=None, favorites_only=None,
             date_from=None, date_to=None, exclude_status=None):
        if not search and not favorites_only and not date_from and not date_to and not exclude_status:
            return self.stream(
                filters=[("uid", "==", uid)],
                order_by=("created_at", firestore.Query.DESCENDING),
                limit=self.max_list,
            )

        filters = [("uid", "==", uid)]
        if favorites_only:
            filters.append(("is_favorite", "==", True))
        if date_from:
            filters.append(("created_at", ">=", date_from))
        if date_to:
            filters.append(("created_at", "<=", date_to))

        records = self.stream(filters=filters)
        if exclude_status:
            records = [r for r in records if r.get("status") != exclude_status]
        if search:
            records = [r for r in records if search.lower() in (r.get("file_name") or "").lower()]
        return self._sort(records, sort)

    def _sort(self, records, sort_key):
        reverse = False
        field = sort_key
        if field.startswith("-"):
            reverse = True
            field = field[1:]
        if field == "file_name":
            records.sort(key=lambda r: (r.get("file_name") or "").lower(), reverse=reverse)
        elif field == "record_count":
            records.sort(key=lambda r: r.get("record_count", 0) or 0, reverse=reverse)
        elif field == "created_at":
            records.sort(key=lambda r: r.get("created_at") or "", reverse=reverse)
        else:
            records.sort(key=lambda r: r.get("created_at") or "", reverse=True)
        return records

    def paginate(self, records, page, page_size=20):
        total = len(records)
        pages = max(1, (total + page_size - 1) // page_size)
        page = max(1, min(page, pages))
        offset = (page - 1) * page_size
        return records[offset:offset + page_size], page, pages, total

    def get_recent(self, uid, limit=5):
        return self.stream(
            filters=[("uid", "==", uid)],
            order_by=("created_at", firestore.Query.DESCENDING),
            limit=limit,
        )

    def count_by_uid(self, uid):
        return self.count(filters=[("uid", "==", uid)])

    def count_favorites(self, uid):
        return self.count(filters=[("uid", "==", uid), ("is_favorite", "==", True)])

    def find_by_status(self, status):
        return self.stream(filters=[("status", "==", status)])

    def get_daily_counts(self, uid, since):
        records = self.stream(
            filters=[("uid", "==", uid)],
            order_by=("created_at", firestore.Query.DESCENDING),
            limit=365,
        )
        from collections import Counter
        counter = Counter()
        for r in records:
            created = r.get("created_at")
            if created and created >= since:
                counter[created.date()] += 1
        sorted_dates = sorted(counter.keys())
        return sorted_dates, [counter[d] for d in sorted_dates]
