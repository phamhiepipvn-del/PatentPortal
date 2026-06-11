from django.core.management.base import BaseCommand
from config.firebase import create_auth_user, get_firestore_client
from firebase_admin import firestore


class Command(BaseCommand):
    help = "Create an admin user in Firebase Auth + Firestore"

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument("--password", default=None)
        parser.add_argument("--display-name", default="")

    def handle(self, *args, **options):
        email = options["email"]
        password = options["password"]
        display_name = options["display_name"] or email.split("@")[0]

        if not password:
            self.stdout.write(self.style.WARNING("Password not provided. Using default: 'Admin123!'"))
            password = "Admin123!"

        user = create_auth_user(email=email, password=password, display_name=display_name)
        uid = user.uid

        db = get_firestore_client()
        doc_ref = db.collection("users").document(uid)
        if doc_ref.get().exists:
            self.stdout.write(self.style.WARNING(f"User '{email}' already exists in Firestore. Updating role to admin."))
            doc_ref.update({"role": "admin", "status": "approved"})
        else:
            doc_ref.set({
                "email": email,
                "display_name": display_name,
                "role": "admin",
                "status": "approved",
                "created_at": firestore.SERVER_TIMESTAMP,
                "approved_at": firestore.SERVER_TIMESTAMP,
                "approved_by": None,
            })

        self.stdout.write(self.style.SUCCESS(f"Admin user '{email}' (uid={uid}) created in Firebase."))
