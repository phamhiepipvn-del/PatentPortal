from django.conf import settings


class FirebaseUser:
    def __init__(self, uid, email="", display_name="", role="user", status="pending"):
        self.uid = uid
        self.email = email
        self.display_name = display_name
        self.role = role
        self.status = status

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def is_approved(self):
        return self.status == "approved"

    def is_rejected(self):
        return self.status == "rejected"

    def is_admin(self):
        return self.role == "admin"

    def __str__(self):
        return f"{self.display_name} ({self.email})"


class AnonymousFirebaseUser:
    @property
    def is_authenticated(self):
        return False

    @property
    def is_anonymous(self):
        return True

    def is_approved(self):
        return False

    def is_rejected(self):
        return False

    def is_admin(self):
        return False

    def __str__(self):
        return "Anonymous"
