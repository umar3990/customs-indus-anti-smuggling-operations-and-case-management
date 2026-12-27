"""One-time refresh of the original synthetic directory. No historical files are rewritten."""

from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from accounts.models import AccessState, Event, Role, SeedReceipt
from cases.models import Case, Item, Party, Vehicle
from cases.services import officer_label

from .demo import BATCH as DIRECTORY
from .demo import UNITS
from .models import Lookup, Officer, Unit
from .services import serialize_changes

BATCH = "presentation-01"
NAMES = (
    "Ahsan Raza Siddiqui",
    "Mariam Saeed",
    "Hamza Farooq",
    "Areeba Khalid",
    "Usman Tariq",
    "Bilal Ahmed",
    "Shahid Ali",
    "Nadia Akhtar",
    "Naveed Iqbal",
    "Salman Asif",
)
SITES = {
    "HQ": "Indus Collectorate Headquarters",
    "GENERAL": "General Branch",
    "NORTH": "Northern Division",
    "SOUTH": "Southern Division",
    "SUB": "Indus River Sub-Office",
    "DES1": "River Gate Enforcement Station",
    "MES1": "Canal Crossing Mobile Unit",
    "DES2": "Valley Road Enforcement Station",
    "WH1": "Northern Division State Warehouse",
    "PORT1": "Valley Road Dry Port",
}
STAFF = {
    "001": ("demo.collector", "ahsan.siddiqui"),
    "003": ("demo.subinspector", "hamza.farooq"),
    "004": ("review.mis", "areeba.khalid"),
}


def identify(user, full_name, login):
    users = get_user_model().objects
    if user.first_name or user.last_name:
        return
    user.first_name, user.last_name = full_name.rsplit(" ", 1)
    if (
        login
        and not users.filter(username__iexact=login).exists()
        and not AccessState.objects.filter(previous_username__iexact=login).exists()
    ):
        state, _ = AccessState.objects.get_or_create(user=user)
        if not state.previous_username:
            state.previous_username = user.username
            state.save(update_fields=["previous_username"])
            user.username = login
    user.save(update_fields=["first_name", "last_name", "username"])


@transaction.atomic
def refresh(*, local=False):
    if not (settings.APP_ENV == "demo" or local and settings.APP_ENV == "local"):
        return
    serialize_changes()
    if (
        not SeedReceipt.objects.filter(pk=DIRECTORY).exists()
        or not SeedReceipt.objects.get_or_create(batch=BATCH)[1]
    ):
        return
    source = Event.objects.filter(
        actor="Demo provisioning", target="i05a-01", action="Demo setup applied"
    ).first()
    ids = source.changes.get("accounts", []) if source else []
    for code, old, kind, _ in UNITS:
        Unit.objects.filter(code="SIM-" + code, name=old, kind=kind).update(name=SITES[code])
    lead = None
    for i, name in enumerate(NAMES, 1):
        code = f"{i:03d}"
        person = (
            Officer.objects.select_related("account")
            .filter(code="SIM-" + code, name=f"Fictional officer {code}")
            .first()
        )
        if not person:
            continue
        person.name = name
        person.save(update_fields=["name"])
        if code not in STAFF or not person.account_id:
            continue
        user = person.account
        old, login = STAFF[code]
        if local:
            old = {"003": "review.field", "004": "review.mis"}.get(code)
        elif user.pk not in ids:
            continue
        if user.username != old or user.is_staff or user.is_superuser:
            continue
        identify(user, name, login)
        if code == "003" and user.is_active and person.active:
            lead = person
        for original, label in (
            ("Collector (demo)", "Collector"),
            ("Sub-Inspector (demo)", "Sub-Inspector"),
        ):
            if not Role.objects.filter(name__iexact=label).exists():
                Role.objects.filter(name=original, accessstate__user=user).update(name=label)
    users = get_user_model().objects.filter(is_superuser=True)
    manager = (
        users.filter(username="review.manager").first()
        if local
        else users.filter(pk__in=ids, username="admin").first()
    )
    if manager:
        identify(manager, "Saad Mahmood", None)
    if lead:
        prepare_file(lead)
    Event.objects.create(
        actor="System administration", action="Presentation directory refreshed", target=BATCH
    )


def prepare_file(lead):
    post = lead.current
    if not post or post.duty != "lead" or post.unit.code != "SIM-DES1" or not post.unit.active:
        return
    unit = post.unit
    category = Lookup.objects.filter(kind="goods", code="TEXTILES", active=True).first()
    measure = Lookup.objects.filter(kind="measure", code="M", active=True).first()
    if (
        not category
        or not measure
        or Case.objects.filter(station=unit, serial__iexact="RG/DT/0047").exists()
    ):
        return
    case = Case.objects.create(
        station=unit,
        region=unit.region,
        station_label=str(unit),
        kind="detention",
        route="field",
        serial="RG/DT/0047",
        occurred=timezone.now() - timedelta(hours=2),
        operator=lead.account,
        officer=lead,
        officer_label=officer_label(lead),
        preparer=lead.name,
        place="River Gate · Northbound inspection lane",
        authority="Station diary entry 47 · Authority pending review",
        grounds="The consignment note lists 18 rolls of fabric. The physical count recorded 20 rolls. The carrier has been asked to provide the corresponding invoice and packing list.",
    )
    driver = Party.objects.create(case=case, role="Driver", name="Rashid Mehmood")
    Party.objects.create(
        case=case, role="Claimant", name="Imran Yousuf", details="Consignee representative"
    )
    vehicle = Vehicle.objects.create(
        case=case,
        registration="RG-4726",
        make="Covered goods truck",
        owner="Indus Valley Freight",
        driver=driver,
        carrier="Indus Valley Freight",
        condition="Body intact",
        location="Inspection lane 2",
        status="Recorded only",
    )
    for shade, rolls in (("Navy blue", 12), ("Charcoal grey", 8)):
        Item.objects.create(
            case=case,
            vehicle=vehicle,
            category=category,
            category_label=category.label,
            unit=measure,
            unit_label=measure.label,
            description=shade + " cotton twill",
            quantity=rolls * 50,
            packages=rolls,
            packing="Wrapped rolls, 50 m each",
            quality="Commercial grade",
            condition="Wrapping intact",
            marks="Lot RG-47",
        )
    Event.objects.create(
        actor="System administration", action="Presentation case initialized", target=case.code
    )
