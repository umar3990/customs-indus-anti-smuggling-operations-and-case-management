"""One-time clean operational reset for the named Render development database."""

import os

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured
from django.db import connection, transaction

from accounts.models import AccessState, Event, Role, SeedReceipt
from organization.models import Candidate, Lookup, ReferencePack
from organization.services import serialize_changes

from .review_release import render_target

BATCH = "indus-clean-go-live-20261229"
ADMIN_USERNAME = "saad.mahmood"
KEEP_MODELS = {Role, SeedReceipt, AccessState, Lookup, ReferencePack, Candidate}
TRUNCATE_APPS = {"organization", "shifts", "cases", "custody", "sessions", "admin"}


def _pick_admin():
    users = get_user_model().objects
    preferred = users.filter(username=ADMIN_USERNAME, is_superuser=True, is_active=True).first()
    if preferred:
        return preferred
    active_supers = list(users.filter(is_superuser=True, is_active=True)[:2])
    if len(active_supers) == 1:
        return active_supers[0]
    return None


def apply_once():
    db = connection.settings_dict
    allowed = (
        render_target()
        and db["NAME"] == "customs_indus_demo_db"
        and os.getenv("RENDER_EXTERNAL_HOSTNAME") == "customs-indus-demo.onrender.com"
    )
    if not allowed:
        raise ImproperlyConfigured("Clean reset database target mismatch.")
    if SeedReceipt.objects.filter(pk=BATCH).exists():
        return False
    return _reset()


@transaction.atomic
def _reset():
    serialize_changes()
    if SeedReceipt.objects.filter(pk=BATCH).exists():
        return False
    keep = _pick_admin()
    if keep is None:
        print("Clean reset skipped. Expected one identifiable active superuser.")
        return False
    roles_before = Role.objects.count()
    lookups_before = Lookup.objects.count()
    receipts_before = SeedReceipt.objects.count()
    tables = [
        connection.ops.quote_name(model._meta.db_table)
        for model in apps.get_models(include_auto_created=True)
        if model._meta.managed
        and model not in KEEP_MODELS
        and (model._meta.app_label in TRUNCATE_APPS or model is Event)
    ]
    with connection.cursor() as cursor:
        cursor.execute("SET LOCAL lock_timeout = '10s'")
        cursor.execute("TRUNCATE " + ", ".join(tables) + " RESTART IDENTITY")
    Candidate.objects.update(decision="pending", reviewer=None, reviewed=None)
    AccessState.objects.exclude(user=keep).delete()
    get_user_model().objects.exclude(pk=keep.pk).delete()
    SeedReceipt.objects.create(batch=BATCH)
    if get_user_model().objects.count() != 1:
        raise RuntimeError("Clean reset user count invariant failed.")
    if Role.objects.count() != roles_before:
        raise RuntimeError("Clean reset role count invariant failed.")
    if Lookup.objects.count() != lookups_before:
        raise RuntimeError("Clean reset lookup count invariant failed.")
    if SeedReceipt.objects.count() != receipts_before + 1:
        raise RuntimeError("Clean reset receipt invariant failed.")
    print(
        f"Clean go-live reset applied ({BATCH}): kept user={keep.username}, "
        f"roles={roles_before}, lookups={lookups_before}, "
        f"candidates={Candidate.objects.count()}, receipts={SeedReceipt.objects.count()}."
    )
    return True
