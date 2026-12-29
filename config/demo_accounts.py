"""Provision the first demo administrator after migrations, before the web server starts."""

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
    if not admin:
        return

    from accounts.models import AccessState

    users = get_user_model().objects
    pair = "DEMO_OFFICER_PASSWORD" in os.environ
    with transaction.atomic():
        if pair and users.exists():
            print("Demo setup skipped because users already exist.")
            return
        if (
            users.filter(is_superuser=True).exists()
            or users.filter(username__iexact="admin").exists()
        ):
            print("Demo setup skipped. Administrator or reserved username already exists.")
            return
        if len(admin.strip()) < 16 or (pair and (admin == officer or len(officer.strip()) < 16)):
            print("Demo setup skipped. Use distinct passwords of at least 16 characters.")
            return
        try:
            validate_password(admin, users.model(username="admin"))
            if pair:
                validate_password(officer, users.model(username="demo.officer"))
        except ValidationError:
            print("Demo setup skipped. Django rejected a password.")
            return
        manager = users.create_superuser(username="admin", password=admin)
        if pair:
            users.create_user(username="demo.officer", password=officer)
        else:
            AccessState.objects.create(user=manager, temporary=True)
    if pair:
        print("Demo accounts created. Remove both setup passwords from the environment.")
    else:
        print("Demo administrator created. Remove the setup password and change it on first login.")


if __name__ == "__main__":
    secret = os.getenv("APP_MASTER_KEY")
    if (
        os.getenv("APP_ENV") == "demo"
        or secret
        or os.getenv("DEMO_ADMIN_PASSWORD")
        or os.getenv("DEMO_OFFICER_PASSWORD")
    ):
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
        django.setup()
        from config.review_release import release, render_target

        if render_target():
            release(secret)
            from config.clean_reset import apply_once

            apply_once()
            from config.multan_bootstrap import apply_once as apply_multan

            apply_multan()
            from config.indus_lookups import apply_once as apply_lookups

            apply_lookups()
            from config.multan_support import apply_once as apply_support

            apply_support()
            from config.multan_handover_demo import apply_once as apply_demo_cases

            apply_demo_cases()
        else:
            initialize()
        if secret:
            from config.provision import provision

            provision(secret)
            from organization.demo import seed

            seed()
            from shifts.demo import seed as seed_shifts

            seed_shifts()
            from cases.demo import seed as seed_cases

            seed_cases()
            from organization.presentation import refresh

            refresh()
        if settings.APP_ENV == "demo":
            from organization.references import stage

            try:
                stage(commit=True)
            except (OSError, ValueError):
                print("Reference pack unavailable. Existing references retained.")
