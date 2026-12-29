from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Exists, F, OuterRef, Q, Sum
from django.utils import timezone

from accounts.models import record
from cases.files import checked, store
from cases.models import CaseAction, Evidence, Item
from cases.services import log as case_log
from organization.models import FACILITIES

from .models import (
    Discrepancy,
    Dispatch,
    ExpiryInspection,
    Package,
    Receipt,
    Seal,
    SealEvent,
    StorageMovement,
)

EXPIRY_WARNING_DAYS = 30

STORAGE_GUIDANCE = {
    "FOOD": "Store in dry, ventilated shelving; inspect packaging integrity and expiry dates.",
    "MEDICINE": "Store in cool, dry, restricted shelving; monitor batch numbers and expiry dates.",
    "CIGARETTES": "Keep dry and sealed in locked cage storage; record brand-wise carton counts.",
    "PETROLEUM": "Store in ventilated flammable-goods area away from ignition; check dip/seals.",
    "BETEL_NUT": "Keep elevated in dry, pest-free zone; inspect sacks for moisture or spoilage.",
    "LIQUOR": "Store in locked high-security bay with intact seals; log bottle-by-bottle counts.",
    "NARCOTICS": "Store in double-locked vault with dual witness access and tamper-evident seals.",
    "TYRES": "Stack flat on dry pallets away from direct heat and fuel sources.",
    "ELECTRONICS": "Store in climate-protected, dry shelving away from moisture and impact.",
    "TEXTILES": "Keep elevated on dry racks with moisture barrier.",
    "GENERAL": "Store by bay and rack with intact seal verification.",
}


def storage_guidance_for(item):
    code = getattr(item.category, "code", "")
    return STORAGE_GUIDANCE.get(code, STORAGE_GUIDANCE["GENERAL"])


def visible_packages(access):
    rows = Package.objects.select_related(
        "item",
        "item__case",
        "item__case__station",
        "item__category",
        "facility",
    )
    if not access.case_clearance:
        rows = rows.filter(item__case__restricted=False)
    if access.custody_hq:
        return rows
    if access.custodian:
        unit_id = access.posting.unit_id
        return rows.filter(
            Q(facility_id=unit_id) | Q(dispatches__destination_id=unit_id)
        ).distinct()
    if access.intake:
        return rows.filter(item__case__station_id=access.posting.unit_id)
    if access.posting and access.posting.duty == "dc":
        unit_id = access.posting.unit_id
        return rows.filter(
            Q(item__case__region_id=unit_id) | Q(facility__parent_id=unit_id)
        ).distinct()
    return rows.none()


def visible_discrepancies(access):
    packages = visible_packages(access)
    return Discrepancy.objects.select_related(
        "receipt",
        "receipt__dispatch",
        "receipt__dispatch__package",
        "receipt__dispatch__destination",
        "assignee",
        "resolved_by",
    ).filter(receipt__dispatch__package__in=packages)


def reconcile_summary(packages):
    totals = {}
    for pkg in packages:
        unit = pkg.unit_label
        row = totals.setdefault(
            unit,
            {
                "unit": unit,
                "packaged": Decimal("0"),
                "in_transit": Decimal("0"),
                "available": Decimal("0"),
                "disputed": Decimal("0"),
            },
        )
        row["packaged"] += pkg.quantity
        row["in_transit"] += pkg.in_transit_quantity
        row["available"] += pkg.received_quantity
        row["disputed"] += pkg.disputed_quantity
    return list(totals.values())


def packable_items(items):
    decisions = CaseAction.objects.filter(case_id=OuterRef("case_id"))
    return (
        items.filter(case__submitted__isnull=False)
        .filter(Q(case__kind="seizure") | Exists(decisions.filter(action="convert")))
        .exclude(Exists(decisions.filter(action="release", item_id=OuterRef("pk"))))
        .annotate(packed=Sum("custody_packages__quantity", default=0))
        .filter(packed__lt=F("quantity"))
    )


@transaction.atomic
def create_package(
    item,
    *,
    quantity,
    weight=None,
    description="",
    condition="",
    sensitivity="",
    expiry=None,
    user,
):
    locked_item = Item.objects.select_for_update().select_related("case").get(pk=item.pk)
    case = locked_item.case
    if not packable_items(Item.objects.filter(pk=item.pk)).exists():
        raise ValidationError(
            "Select an unpackaged line from a submitted seizure or recorded conversion."
        )
    already_packaged = sum(p.quantity for p in locked_item.custody_packages.all())
    if already_packaged + quantity > locked_item.quantity:
        raise ValidationError("Package quantity exceeds the remaining unpackaged item quantity.")
    package = Package.objects.create(
        item=locked_item,
        quantity=quantity,
        unit_label=locked_item.unit_label,
        weight=weight,
        description=description or locked_item.description,
        condition=condition or locked_item.condition,
        sensitivity=sensitivity or storage_guidance_for(locked_item),
        expiry=expiry if expiry is not None else locked_item.expiry,
        created_by=user,
    )
    case_log(case, user, f"Created custody package {package.code}")
    return package


@transaction.atomic
def issue_seal(package, *, number, officer=None, user, notes=""):
    locked = Package.objects.select_for_update().select_related("item__case").get(pk=package.pk)
    clean = number.strip()
    if not clean:
        raise ValidationError("Enter a seal number.")
    if Seal.objects.filter(number=clean).exists():
        raise ValidationError(f"Seal {clean} is already registered.")
    seal = Seal.objects.create(
        number=clean,
        package=locked,
        officer=officer,
        status=Seal.Status.ACTIVE,
        issued_by=user,
    )
    SealEvent.objects.create(seal=seal, action=SealEvent.Action.ISSUED, actor=user, notes=notes)
    case_log(locked.item.case, user, f"Issued seal {seal.number} to {locked.code}")
    return seal


@transaction.atomic
def update_seal(seal, *, action, user, notes="", replacement_number="", officer=None):
    locked = Seal.objects.select_for_update().select_related("package__item__case").get(pk=seal.pk)
    if action == SealEvent.Action.INSPECTED:
        SealEvent.objects.create(
            seal=locked, action=SealEvent.Action.INSPECTED, actor=user, notes=notes
        )
        case_log(locked.package.item.case, user, f"Inspected seal {locked.number}")
        return locked
    if locked.status != Seal.Status.ACTIVE:
        raise ValidationError("Only active seals can be removed or replaced.")
    if action == SealEvent.Action.REMOVED:
        locked.status = Seal.Status.REMOVED
        locked.save(update_fields=["status"])
        SealEvent.objects.create(
            seal=locked, action=SealEvent.Action.REMOVED, actor=user, notes=notes
        )
        case_log(locked.package.item.case, user, f"Removed seal {locked.number}")
        return locked
    if action == SealEvent.Action.REPLACED:
        clean = replacement_number.strip()
        if not clean:
            raise ValidationError("Provide a replacement seal number.")
        if Seal.objects.filter(number=clean).exists():
            raise ValidationError(f"Seal {clean} is already registered.")
        new_seal = Seal.objects.create(
            number=clean,
            package=locked.package,
            officer=officer or locked.officer,
            status=Seal.Status.ACTIVE,
            issued_by=user,
        )
        SealEvent.objects.create(
            seal=new_seal,
            action=SealEvent.Action.ISSUED,
            actor=user,
            notes=f"Replacement for {locked.number}",
        )
        locked.status = Seal.Status.REPLACED
        locked.save(update_fields=["status"])
        SealEvent.objects.create(
            seal=locked,
            action=SealEvent.Action.REPLACED,
            actor=user,
            notes=notes,
            replacement=new_seal,
        )
        case_log(
            locked.package.item.case,
            user,
            f"Replaced seal {locked.number} with {new_seal.number}",
        )
        return new_seal
    raise ValidationError("Unsupported seal action.")


@transaction.atomic
def dispatch_package(
    package,
    *,
    destination,
    sent_quantity,
    measurements,
    condition,
    sender_acknowledgement,
    user,
):
    locked = Package.objects.select_for_update().select_related("item__case").get(pk=package.pk)
    if not destination.active or destination.kind not in FACILITIES:
        raise ValidationError("Select an active warehouse or dry port destination.")
    if sent_quantity <= 0 or sent_quantity > locked.available_to_dispatch:
        raise ValidationError("Dispatch quantity exceeds available unpackaged/undispatched stock.")
    active_seals = ", ".join(
        locked.seals.filter(status=Seal.Status.ACTIVE).values_list("number", flat=True)
    )
    dispatch = Dispatch.objects.create(
        package=locked,
        destination=destination,
        sent_quantity=sent_quantity,
        measurements=measurements,
        condition=condition,
        seal_numbers=active_seals,
        sender_acknowledgement=sender_acknowledgement,
        sender=user,
    )
    case_log(
        locked.item.case,
        user,
        f"Dispatched {sent_quantity} of {locked.code} to {destination.code}",
    )
    return dispatch


@transaction.atomic
def receive_dispatch(
    dispatch,
    *,
    received_quantity,
    condition,
    receiver_acknowledgement,
    user,
    upload=None,
):
    locked = (
        Dispatch.objects.select_for_update()
        .select_related("package", "package__item__case", "destination")
        .get(pk=dispatch.pk)
    )
    if hasattr(locked, "receipt"):
        raise ValidationError("This dispatch has already been received.")
    if received_quantity < 0:
        raise ValidationError("Received quantity cannot be negative.")
    evidence = None
    if upload is not None:
        data, mime = checked(upload)
        evidence = Evidence(
            case=locked.package.item.case,
            item=locked.package.item,
            kind=Evidence.Kind.OTHER,
            description=f"Warehouse receipt condition · {locked.package.code}",
            source=f"Custody receipt at {locked.destination.name}",
        )
        store(evidence, data, mime, user)
    receipt = Receipt.objects.create(
        dispatch=locked,
        received_quantity=received_quantity,
        condition=condition,
        receiver_acknowledgement=receiver_acknowledgement,
        evidence=evidence,
        receiver=user,
    )
    locked.package.facility = locked.destination
    locked.package.save(update_fields=["facility"])
    if received_quantity != locked.sent_quantity:
        difference = abs(locked.sent_quantity - received_quantity)
        Discrepancy.objects.create(
            receipt=receipt,
            sent_quantity=locked.sent_quantity,
            received_quantity=received_quantity,
            difference=difference,
        )
        record(
            user,
            "Custody discrepancy opened",
            f"{locked.package.code} ({locked.sent_quantity} vs {received_quantity})",
        )
    case_log(
        locked.package.item.case,
        user,
        f"Received {received_quantity} of {locked.package.code} at {locked.destination.code}",
    )
    return receipt


@transaction.atomic
def assign_discrepancy(discrepancy, *, assignee, user):
    locked = (
        Discrepancy.objects.select_for_update()
        .select_related("receipt__dispatch__package__item__case")
        .get(pk=discrepancy.pk)
    )
    if locked.status == Discrepancy.Status.RESOLVED:
        raise ValidationError("Resolved discrepancies cannot be reassigned.")
    locked.assignee = assignee
    locked.status = Discrepancy.Status.ASSIGNED
    locked.save(update_fields=["assignee", "status"])
    record(user, "Custody discrepancy assigned", str(locked))
    return locked


@transaction.atomic
def resolve_discrepancy(discrepancy, *, resolution, reinspection_notes="", user, upload=None):
    locked = (
        Discrepancy.objects.select_for_update()
        .select_related("receipt__dispatch__package__item__case")
        .get(pk=discrepancy.pk)
    )
    if locked.status == Discrepancy.Status.RESOLVED:
        raise ValidationError("This discrepancy is already resolved.")
    if not resolution.strip():
        raise ValidationError("Record a resolution explanation.")
    pkg = locked.receipt.dispatch.package
    if upload is not None:
        data, mime = checked(upload)
        evidence = Evidence(
            case=pkg.item.case,
            item=pkg.item,
            kind=Evidence.Kind.OTHER,
            description=f"Discrepancy reinspection · {pkg.code}",
            source="HQ discrepancy review",
        )
        store(evidence, data, mime, user)
        locked.reinspection_evidence = evidence
    locked.reinspection_notes = reinspection_notes
    locked.resolution = resolution.strip()
    locked.status = Discrepancy.Status.RESOLVED
    locked.resolved_by = user
    locked.resolved_at = timezone.now()
    locked.save()
    case_log(pkg.item.case, user, f"Resolved custody discrepancy {locked}")
    record(user, "Custody discrepancy resolved", str(locked))
    return locked


@transaction.atomic
def record_storage(package, *, facility, bay, rack, quantity, notes="", user):
    locked = Package.objects.select_for_update().select_related("item__case").get(pk=package.pk)
    if not facility.active or facility.kind not in FACILITIES:
        raise ValidationError("Select an active warehouse or dry port.")
    if quantity <= 0 or quantity > locked.received_quantity:
        raise ValidationError("Stored quantity cannot exceed received stock.")
    movement = StorageMovement.objects.create(
        package=locked,
        facility=facility,
        bay=bay.strip(),
        rack=rack.strip(),
        quantity=quantity,
        notes=notes,
        actor=user,
    )
    locked.facility = facility
    locked.bay = bay.strip()
    locked.rack = rack.strip()
    locked.save(update_fields=["facility", "bay", "rack"])
    case_log(locked.item.case, user, f"Stored {locked.code} in {bay}/{rack}")
    return movement


def near_expiry_packages(packages, *, today=None, days=EXPIRY_WARNING_DAYS):
    today = today or timezone.localdate()
    cutoff = today + timedelta(days=days)
    return [pkg for pkg in packages if pkg.expiry and pkg.expiry <= cutoff]


@transaction.atomic
def flag_expiry_inspection(package, *, assignee=None, guidance="", notes="", user):
    locked = Package.objects.select_for_update().select_related("item__case").get(pk=package.pk)
    inspection = ExpiryInspection.objects.create(
        package=locked,
        assignee=assignee,
        guidance=guidance or locked.sensitivity or storage_guidance_for(locked.item),
        notes=notes,
        assigned_by=user,
    )
    case_log(locked.item.case, user, f"Assigned expiry inspection for {locked.code}")
    return inspection


@transaction.atomic
def complete_expiry_inspection(inspection, *, notes, user):
    locked = (
        ExpiryInspection.objects.select_for_update()
        .select_related("package__item__case")
        .get(pk=inspection.pk)
    )
    if locked.status == ExpiryInspection.Status.COMPLETED:
        raise ValidationError("This expiry inspection is already recorded.")
    locked.status = ExpiryInspection.Status.COMPLETED
    locked.notes = notes.strip()
    locked.completed_at = timezone.now()
    locked.save(update_fields=["status", "notes", "completed_at"])
    case_log(
        locked.package.item.case, user, f"Recorded expiry inspection for {locked.package.code}"
    )
    return locked
