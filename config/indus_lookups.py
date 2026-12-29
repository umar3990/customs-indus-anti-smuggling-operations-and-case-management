"""One-time curated Indus lookup lists update for Render."""

import os

from django.core.exceptions import ImproperlyConfigured
from django.db import connection, transaction

from accounts.models import Event, SeedReceipt
from organization.models import Lookup
from organization.services import serialize_changes

from .review_release import render_target

BATCH = "indus-lookups-20261229"

GOODS_ACTIVE = (
    ("CIGARETTES", "Cigarettes & tobacco"),
    ("PETROLEUM", "POL (Diesel / Petrol)"),
    ("BETEL_NUT", "Betel nut (Chhalia) & gutka"),
    ("LIQUOR", "Liquor"),
    ("TYRES", "Tyres & auto parts"),
    ("NARCOTICS", "Narcotics & contraband"),
    ("FOOD", "Food & edibles"),
    ("MEDICINE", "Medicine"),
    ("ELECTRONICS", "Electronics & mobiles"),
    ("TEXTILES", "Cloth & textiles"),
    ("OTHER", "Other"),
)
GOODS_INACTIVE = ("GENERAL",)

MEASURE_ACTIVE = (
    ("KG", "kg"),
    ("L", "litres"),
    ("PCS", "pieces"),
    ("BOX", "cartons / boxes"),
    ("M", "metres"),
    ("BAG", "bags"),
    ("BTL", "bottles"),
    ("DRUM", "drums / jerrycans"),
)

DOCUMENT_ACTIVE = (
    ("MEMO", "Detention / seizure memo"),
    ("INVENTORY", "Search inventory list"),
    ("NOTICE", "Written grounds / show-cause notice"),
    ("RECEIPT", "Handover / acknowledgement receipt"),
    ("INVOICE", "Commercial invoice / import docs"),
    ("RELEASE_ORDER", "Release / return order"),
    ("LAB_REPORT", "Lab / weighment / dip report"),
)


def apply_once():
    db = connection.settings_dict
    allowed = (
        render_target()
        and db["NAME"] == "customs_indus_demo_db"
        and os.getenv("RENDER_EXTERNAL_HOSTNAME") == "customs-indus-demo.onrender.com"
    )
    if not allowed:
        raise ImproperlyConfigured("Indus lookup batch database target mismatch.")
    if SeedReceipt.objects.filter(pk=BATCH).exists():
        return False
    return _sync()


@transaction.atomic
def _sync():
    serialize_changes()
    if SeedReceipt.objects.filter(pk=BATCH).exists():
        return False

    created = 0
    updated = 0
    deactivated = 0

    for kind, rows in (
        ("goods", GOODS_ACTIVE),
        ("measure", MEASURE_ACTIVE),
        ("document", DOCUMENT_ACTIVE),
    ):
        for code, label in rows:
            item, is_new = Lookup.objects.get_or_create(
                kind=kind, code=code, defaults={"label": label, "active": True}
            )
            if is_new:
                created += 1
            elif item.label != label or not item.active:
                item.label = label
                item.active = True
                item.save(update_fields=["label", "active"])
                updated += 1

    for code in GOODS_INACTIVE:
        deactivated += Lookup.objects.filter(kind="goods", code=code, active=True).update(
            active=False
        )

    SeedReceipt.objects.create(batch=BATCH)
    Event.objects.create(
        actor="System setup",
        action="Indus lookup lists updated",
        target=BATCH,
        changes={
            "created": created,
            "updated": updated,
            "deactivated": deactivated,
        },
    )
    print(
        f"Indus lookups applied ({BATCH}): created={created}, "
        f"updated={updated}, deactivated={deactivated}."
    )
    return True
