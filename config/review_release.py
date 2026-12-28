"""One authorized replacement of the two Indus development datasets."""

import json
import os
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import identify_hasher
from django.core.exceptions import ImproperlyConfigured
from django.db import connection, transaction
from django.utils import timezone
from nacl.encoding import Base64Encoder
from nacl.public import PrivateKey, SealedBox

from accounts.models import AccessState, Event, Role, SeedReceipt
from cases.demo import seed as choices
from organization.demo import seed as directory
from organization.models import Officer
from organization.presentation import prepare_file, refresh
from organization.references import stage
from organization.services import serialize_changes
from shifts.demo import seed as calendar
from shifts.services import ZONE

BATCH = "indus-review-20261227"
PROFILES = {
    "saad.mahmood": (None, "Technical administrator"),
    "ahsan.siddiqui": ("001", "Collector"),
    "mariam.saeed": ("002", "Deputy Collector"),
    "hamza.farooq": ("003", "Sub-Inspector"),
    "areeba.khalid": ("004", "MIS Officer"),
    "usman.tariq": ("005", "Inspector"),
    "nadia.akhtar": ("008", "Custodian"),
    "naveed.iqbal": ("009", "MIS Officer"),
    "salman.asif": ("010", "Sub-Inspector"),
}


def render_target():
    return (
        settings.APP_ENV == "demo" and os.getenv("RENDER_SERVICE_ID") == "srv-dcnqs8kipgvc73de30ag"
    )


def credentials(secret):
    sealed = Path(__file__).with_name(BATCH + ".sealed").read_bytes().strip()
    key = PrivateKey(secret.strip().encode(), encoder=Base64Encoder)
    data = json.loads(SealedBox(key).decrypt(sealed, encoder=Base64Encoder))
    hashes = data["hashes"]
    if data["batch"] != BATCH or hashes.keys() != PROFILES.keys():
        raise ImproperlyConfigured("Unexpected review credential batch.")
    for value in hashes.values():
        if identify_hasher(value).algorithm != "pbkdf2_sha256" or len(value) > 128:
            raise ImproperlyConfigured("Invalid review credential.")
    return hashes


def release(secret, *, local=False):
    db = connection.settings_dict
    if local:
        allowed = (
            settings.APP_ENV == "local"
            and db["HOST"] == "127.0.0.1"
            and str(db["PORT"]) == "55433"
            and db["NAME"] == "i01"
            and not os.getenv("RENDER_SERVICE_ID")
        )
    else:
        allowed = (
            render_target()
            and db["NAME"] == "customs_indus_demo_db"
            and os.getenv("RENDER_EXTERNAL_HOSTNAME") == "customs-indus-demo.onrender.com"
        )
    if not allowed:
        raise ImproperlyConfigured("Review database target mismatch.")
    if SeedReceipt.objects.filter(pk=BATCH).exists():
        return
    if not secret:
        raise ImproperlyConfigured("The review release requires APP_MASTER_KEY.")
    _replace(credentials(secret))


@transaction.atomic
def _replace(hashes):
    serialize_changes()
    if SeedReceipt.objects.filter(pk=BATCH).exists():
        return
    tables = [
        connection.ops.quote_name(model._meta.db_table)
        for model in apps.get_models(include_auto_created=True)
        if model._meta.app_label
        in {"accounts", "organization", "shifts", "cases", "custody", "sessions", "admin", "auth"}
        and model._meta.label_lower != "auth.permission"
        and model._meta.managed
    ]
    with connection.cursor() as cursor:
        cursor.execute("SET LOCAL lock_timeout = '10s'")
        cursor.execute("TRUNCATE " + ", ".join(tables) + " RESTART IDENTITY")
    SeedReceipt.objects.create(batch=BATCH)
    SeedReceipt.objects.create(batch="i05a-01")
    directory(local=True)
    choices(local=True)
    refresh(local=True)
    calendar(local=True)
    stage(commit=True)
    users = {}
    for login, (number, title) in PROFILES.items():
        officer = Officer.objects.get(code="SIM-" + number) if number else None
        name = officer.name if officer else "Saad Mahmood"
        first, last = name.rsplit(" ", 1)
        user = get_user_model().objects.create(
            username=login,
            first_name=first,
            last_name=last,
            password=hashes[login],
            is_staff=not officer,
            is_superuser=not officer,
        )
        users[number] = user
        state = AccessState.objects.create(user=user, temporary=True)
        if officer:
            officer.account = user
            officer.save(update_fields=["account"])
            role, _ = Role.objects.get_or_create(
                name=title,
                defaults={
                    permission: True
                    for permission in (
                        "network_read",
                        "audit_read",
                        "directory_read",
                        "case_read",
                        "shift_read",
                    )
                    if number == "001"
                },
            )
            state.roles.add(role)
    from organization.review_records import populate

    with timezone.override(ZONE):
        prepare_file(Officer.objects.get(code="SIM-003"))
        populate(users)
    Event.objects.create(
        actor="System administration", action="Review directory initialized", target=BATCH
    )
