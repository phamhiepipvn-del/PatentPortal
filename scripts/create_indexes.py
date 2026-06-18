import webbrowser
import django
import os
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
os.chdir(Path(__file__).resolve().parent.parent)
django.setup()

from lib.repositories.base import BaseRepository
from lib.repositories import conversions, notifications, patent_searches, saved_searches
from firebase_admin import firestore

urls = []
uid = "test123"

queries = [
    ("conversions — uid+created_at DESC", lambda: conversions.stream(filters=[("uid","==",uid)], order_by=("created_at",firestore.Query.DESCENDING), limit=1)),
    ("notifications — uid+created_at DESC", lambda: notifications.list(uid, limit=1)),
    ("patent_searches — uid+created_at DESC", lambda: patent_searches.list_by_uid(uid, limit=1)),
    ("saved_searches — uid+created_at DESC", lambda: saved_searches.list_by_uid(uid, limit=1)),
]

for name, fn in queries:
    try:
        fn()
    except Exception as e:
        msg = str(e)
        for line in msg.splitlines():
            if "create_composite=" in line or "indexes?" in line:
                start = line.find("http")
                end = line.find(" ", start) if " " in line[start:] else len(line)
                url = line[start:end] if end > start else line[start:]
                urls.append((name, url))
                break

print(f"Found {len(urls)} indexes to create.\n")
for name, url in urls:
    print(f"Opening: {name}")
    webbrowser.open(url)

print("\nDone! For each browser tab that opens:")
print("  Click 'CREATE INDEX' → wait for build (1-5 min)")
if not urls:
    print("(No indexes needed — all queries work already)")
