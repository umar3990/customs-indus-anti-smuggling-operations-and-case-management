"""One-time fictional calendar, using only the previously provisioned directory."""

from datetime import timedelta

from django.conf import settings
from django.db import transaction

from accounts.models import Event, Role, SeedReceipt
from organization.demo import BATCH as DIRECTORY
from organization.models import STATIONS, Unit

from .models import Rule
from .services import PRESETS, local_day, publish

BATCH = "i15-i20-01"


@transaction.atomic
def seed(*, local=False):
    if not ((local and settings.APP_ENV == "local") or settings.APP_ENV == "demo"):
        return
    if not SeedReceipt.objects.filter(pk=DIRECTORY).exists():
        return
    if not SeedReceipt.objects.get_or_create(batch=BATCH)[1]:
        return
    day = local_day()
    rule = Rule.objects.create(
        title="Station handover",
        source="Illustrative shift procedure · I15–I20",
        effective=day - timedelta(days=1),
        grace=30,
        escalate=60,
        exceptions="No pauses in this example",
        responsible="Station lead or MIS officer",
        recipient="Regional DC and HQ",
        instructions="Check the duty roster.\nReconcile counts with the station register.\nRecord outstanding tasks and handover.",
        documents="Duty roster and station register",
        warning="Use fictional details only. Confirm zero only after checking the register.",
    )
    source = Event.objects.filter(
        action="Demo setup applied", target="i05a-01", actor="Demo provisioning"
    ).first()
    if source:
        Role.objects.filter(
            name="Collector (demo)",
            accessstate__user__username="demo.collector",
            accessstate__user_id__in=source.changes.get("accounts", []),
        ).update(shift_read=True)
    stations = list(
        Unit.objects.filter(
            code__in=["SIM-DES1", "SIM-MES1", "SIM-DES2"], active=True, kind__in=STATIONS
        ).exclude(shift__isnull=False)
    )
    if stations:
        for name, (start, end) in PRESETS.items():
            publish(
                None,
                stations,
                day - timedelta(days=1),
                day + timedelta(days=5),
                name,
                start,
                end,
                rule,
            )
