"""Initialize an empty demo after migrations, before the web server starts."""

import os

import django
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction


def initialize():
    if settings.APP_ENV != "demo":
        return
    admin = os.getenv("DEMO_ADMIN_PASSWORD", "")
    officer = os.getenv("DEMO_OFFICER_PASSWORD", "")
    if not admin and not officer:
        return

    users = get_user_model().objects
    with transaction.atomic():
        if users.exists():
            print("Demo setup skipped because users already exist.")
            return
        if admin == officer or min(len(admin.strip()), len(officer.strip())) < 16:
            print("Demo setup skipped. Supply two distinct passwords of at least 16 characters.")
            return
        try:
            validate_password(admin, users.model(username="admin"))
            validate_password(officer, users.model(username="demo.officer"))
        except ValidationError:
            print("Demo setup skipped. Django rejected a password.")
            return
        users.create_superuser(username="admin", password=admin)
        users.create_user(username="demo.officer", password=officer)
    print("Demo accounts created. Remove both setup passwords from the environment.")


if __name__ == "__main__":
    if os.getenv("DEMO_ADMIN_PASSWORD") or os.getenv("DEMO_OFFICER_PASSWORD"):
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
        django.setup()
        initialize()
