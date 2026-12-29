from django.core.management.base import BaseCommand
from django.db import transaction

from organization.models import Unit

SANDBOX_STATIONS = ("SIM-DES1", "SIM-MES1", "SIM-DES2")


class Command(BaseCommand):
    help = (
        "List or safely deactivate the three placeholder SIM-* stations "
        "(SIM-DES1, SIM-MES1, SIM-DES2) without deleting historical cases or shifts."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Mark active placeholder SIM-* stations inactive (dry-run by default).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        rows = list(Unit.objects.filter(code__in=SANDBOX_STATIONS).order_by("code"))
        if not rows:
            self.stdout.write("No placeholder SIM-* stations found.")
            return
        active = [unit for unit in rows if unit.active]
        for unit in rows:
            status = "active" if unit.active else "already inactive"
            self.stdout.write(f"{unit.code} · {unit.name} ({status})")
        if not active:
            self.stdout.write("Nothing to update.")
            return
        if not options["apply"]:
            self.stdout.write("Dry run only. Re-run with --apply to deactivate these stations.")
            return
        updated = Unit.objects.filter(pk__in=[unit.pk for unit in active]).update(active=False)
        self.stdout.write(f"Deactivated {updated} placeholder station(s). History preserved.")
