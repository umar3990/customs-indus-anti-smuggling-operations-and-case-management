"""Add synthetic intake choices once after provisioning the demo directory."""

from django.conf import settings
from django.db import transaction

from accounts.models import Event, Role, SeedReceipt
from organization.demo import BATCH as DIRECTORY
from organization.models import Lookup


@transaction.atomic
def seed(*, local=False):
    if not (settings.APP_ENV == "demo" or local and settings.APP_ENV == "local"):
        return
    if (
        not SeedReceipt.objects.filter(pk=DIRECTORY).exists()
        or not SeedReceipt.objects.get_or_create(batch="i21-i30-01")[1]
    ):
        return
    for kind, values in {
        "goods": {
            "GENERAL": "General merchandise",
            "FOOD": "Food",
            "MEDICINE": "Medicine",
            "ELECTRONICS": "Electronics",
            "TEXTILES": "Textiles",
            "PETROLEUM": "Petroleum & POL",
            "OTHER": "Other",
        },
        "measure": {"KG": "kg", "L": "litres", "PCS": "pieces", "BOX": "boxes", "M": "metres"},
    }.items():
        for code, label in values.items():
            Lookup.objects.get_or_create(kind=kind, code=code, defaults={"label": label})
    source = Event.objects.filter(
        actor="Demo provisioning", action="Demo setup applied", target="i05a-01"
    ).first()
    if source:
        Role.objects.filter(
            name="Collector (demo)",
            accessstate__user__username="demo.collector",
            accessstate__user_id__in=source.changes.get("accounts", []),
        ).update(case_read=True)
    Event.objects.create(
        actor="Demo provisioning", action="Intake choices initialized", target="i21-i30-01"
    )
