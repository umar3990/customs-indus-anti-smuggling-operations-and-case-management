"""Fictional operating structure. Never activate station names from the reference pack."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction

from accounts.models import Event, SeedReceipt

from .models import Officer, Posting, Unit
from .services import serialize_changes

BATCH = "i06-i11-01"
UNITS = [
    ("HQ", "Indus demonstration HQ", "HQ", None),
    ("GENERAL", "General Branch", "BRANCH", "HQ"),
    ("NORTH", "North region", "REGION", "HQ"),
    ("SOUTH", "South region", "REGION", "HQ"),
    ("SUB", "River sub-office", "OFFICE", "NORTH"),
    ("DES1", "River Gate", "DES", "SUB"),
    ("MES1", "Canal Crossing", "MES", "NORTH"),
    ("DES2", "Valley Road", "DES", "SOUTH"),
    ("WH1", "North state warehouse", "WAREHOUSE", "NORTH"),
    ("PORT1", "Valley dry port", "PORT", "SOUTH"),
]
PEOPLE = [
    ("001", "Collector", "HQ", "office", "demo.collector"),
    ("002", "Deputy Collector", "NORTH", "dc", None),
    ("003", "Sub-Inspector", "DES1", "lead", "demo.subinspector"),
    ("004", "MIS Officer", "DES1", "mis", None),
    ("005", "Inspector", "DES1", "inspection", None),
    ("006", "Sepoy", "DES1", "support", None),
    ("007", "Sepoy", "DES1", "support", None),
    ("008", "Custodian", "WH1", "custody", None),
    ("009", "MIS Officer", "MES1", "lead", None),
    ("010", "Sub-Inspector", "DES2", "lead", None),
]


@transaction.atomic
def seed(*, local=False):
    if not (
        (local and settings.APP_ENV == "local")
        or (settings.APP_ENV == "demo" and SeedReceipt.objects.filter(batch="i05a-01").exists())
    ):
        return
    serialize_changes()
    if SeedReceipt.objects.filter(batch=BATCH).exists():
        return
    if (
        Unit.objects.filter(code__in=["SIM-" + r[0] for r in UNITS]).exists()
        or Officer.objects.filter(code__in=["SIM-" + r[0] for r in PEOPLE]).exists()
    ):
        print("Fictional directory skipped due to conflicting IDs.")
        return
    source = Event.objects.filter(
        action="Demo setup applied", target="i05a-01", actor="Demo provisioning"
    ).first()
    ids = source.changes.get("accounts", []) if source else []
    units = {}
    for code, name, kind, parent in UNITS:
        units[code] = Unit.objects.create(
            code="SIM-" + code, name=name, kind=kind, parent=units.get(parent)
        )
    for code, title, unit, duty, username in PEOPLE:
        account = None
        if username:
            account = (
                get_user_model()
                .objects.filter(
                    pk__in=ids,
                    username=username,
                    officer=None,
                    is_active=True,
                    is_staff=False,
                    is_superuser=False,
                )
                .first()
            )
        person = Officer.objects.create(
            code="SIM-" + code, name=f"Fictional officer {code}", designation=title, account=account
        )
        Posting.objects.create(
            unit=units[unit], officer=person, duty=duty, unit_label=str(units[unit])
        )
    SeedReceipt.objects.create(batch=BATCH)
    Event.objects.create(
        actor="Demo provisioning", action="Fictional directory created", target=BATCH
    )
