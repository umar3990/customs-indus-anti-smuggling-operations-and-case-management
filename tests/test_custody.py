from datetime import timedelta
from decimal import Decimal
from io import BytesIO

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.utils import timezone
from PIL import Image

from accounts.models import AccessState, Role
from cases.models import Case, Item
from custody.models import Discrepancy, ExpiryInspection, Seal, SealEvent
from custody.services import (
    create_package,
    dispatch_package,
    issue_seal,
    near_expiry_packages,
    receive_dispatch,
    reconcile_summary,
    update_seal,
)
from organization.models import Lookup, Officer, Posting, Unit

pytestmark = pytest.mark.django_db


def png_upload(name="condition.png"):
    buf = BytesIO()
    Image.new("RGB", (4, 4), color=(10, 80, 40)).save(buf, format="PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


@pytest.fixture
def custody_setup():
    User = get_user_model()
    hq = Unit.objects.create(code="HQ", name="Headquarters", kind="HQ")
    reg = Unit.objects.create(code="REG", name="North Region", kind="REGION", parent=hq)
    station_a = Unit.objects.create(code="ST-A", name="Station Alpha", kind="MES", parent=reg)
    station_b = Unit.objects.create(code="ST-B", name="Station Beta", kind="DES", parent=reg)
    wh = Unit.objects.create(code="WH-1", name="State Warehouse", kind="WAREHOUSE", parent=reg)

    station_user = User.objects.create_user("station-a")
    AccessState.objects.create(user=station_user)
    off_a = Officer.objects.create(
        code="O-A", name="Officer Alpha", designation="Sub-Inspector", account=station_user
    )
    Posting.objects.create(unit=station_a, officer=off_a, duty="lead", unit_label="Station Alpha")

    other_user = User.objects.create_user("station-b")
    AccessState.objects.create(user=other_user)
    off_b = Officer.objects.create(
        code="O-B", name="Officer Beta", designation="Sub-Inspector", account=other_user
    )
    Posting.objects.create(unit=station_b, officer=off_b, duty="lead", unit_label="Station Beta")

    custodian = User.objects.create_user("custodian")
    AccessState.objects.create(user=custodian)
    off_c = Officer.objects.create(
        code="O-C", name="Custodian One", designation="Custodian", account=custodian
    )
    Posting.objects.create(unit=wh, officer=off_c, duty="custody", unit_label="State Warehouse")

    hq_user = User.objects.create_user("hq-coord")
    hq_state = AccessState.objects.create(user=hq_user)
    hq_role = Role.objects.create(
        name="HQ Custody", shift_coordinate=True, case_read=True, network_read=True
    )
    hq_state.roles.add(hq_role)

    goods = Lookup.objects.create(kind="goods", code="FOOD", label="Food")
    unit = Lookup.objects.create(kind="measure", code="CTN", label="cartons")
    case = Case.objects.create(
        station=station_a,
        region=reg,
        station_label="Station Alpha",
        kind="seizure",
        route="field",
        occurred=timezone.now(),
        operator=station_user,
        officer=off_a,
        officer_label="O-A · Officer Alpha",
        preparer="Officer Alpha",
        place="River Gate",
        authority="Section 168",
        grounds="Seized consignment",
        submitted=timezone.now(),
    )
    item = Item.objects.create(
        case=case,
        category=goods,
        category_label="Food",
        description="Packaged tea cartons",
        quantity=Decimal("24"),
        unit=unit,
        unit_label="cartons",
        quality="Commercial",
        condition="Intact",
        expiry=timezone.localdate() + timedelta(days=10),
    )
    return {
        "station_user": station_user,
        "other_user": other_user,
        "custodian": custodian,
        "hq_user": hq_user,
        "officer": off_a,
        "warehouse": wh,
        "case": case,
        "item": item,
    }


def test_i38_labels_and_lookup_scope(custody_setup):
    pkg = create_package(
        custody_setup["item"],
        quantity=Decimal("24"),
        user=custody_setup["station_user"],
    )
    client = Client()
    client.force_login(custody_setup["station_user"])
    res = client.get(f"/custody/lookup/?code={pkg.code}")
    assert res.status_code == 302 and res.url == f"/custody/packages/{pkg.code}/"
    detail = client.get(res.url)
    assert detail.status_code == 200
    assert b"<svg" in detail.content and pkg.code.encode() in detail.content
    pdf = client.get(f"/custody/packages/{pkg.code}/label/")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-")

    client.force_login(custody_setup["other_user"])
    assert client.get(f"/custody/lookup/?code={pkg.code}").status_code == 403
    assert client.get(f"/custody/packages/{pkg.code}/").status_code == 403


def test_i39_seal_register_and_conflicts(custody_setup):
    pkg = create_package(
        custody_setup["item"],
        quantity=Decimal("24"),
        user=custody_setup["station_user"],
    )
    seal = issue_seal(
        pkg,
        number="SL-1001",
        officer=custody_setup["officer"],
        user=custody_setup["station_user"],
    )
    with pytest.raises(ValidationError):
        issue_seal(pkg, number="SL-1001", user=custody_setup["station_user"])
    update_seal(
        seal,
        action=SealEvent.Action.INSPECTED,
        notes="Intact at gate",
        user=custody_setup["station_user"],
    )
    new_seal = update_seal(
        seal,
        action=SealEvent.Action.REPLACED,
        replacement_number="SL-1002",
        notes="Replaced after sampling",
        user=custody_setup["station_user"],
    )
    seal.refresh_from_db()
    assert seal.status == Seal.Status.REPLACED
    assert new_seal.status == Seal.Status.ACTIVE
    assert seal.history.count() == 3


def test_i40_to_i44_custody_flow_and_24_vs_23_discrepancy(custody_setup):
    pkg = create_package(
        custody_setup["item"],
        quantity=Decimal("24"),
        user=custody_setup["station_user"],
    )
    issue_seal(pkg, number="SL-2001", user=custody_setup["station_user"])
    dispatch = dispatch_package(
        pkg,
        destination=custody_setup["warehouse"],
        sent_quantity=Decimal("24"),
        measurements="24 cartons · 480 kg",
        condition="Dry and sealed",
        sender_acknowledgement="Dispatched by Officer Alpha",
        user=custody_setup["station_user"],
    )
    with pytest.raises(ValidationError):
        dispatch_package(
            pkg,
            destination=custody_setup["warehouse"],
            sent_quantity=Decimal("1"),
            measurements="1 carton",
            condition="Intact",
            sender_acknowledgement="Duplicate attempt",
            user=custody_setup["station_user"],
        )

    receipt = receive_dispatch(
        dispatch,
        received_quantity=Decimal("23"),
        condition="1 carton short on count",
        receiver_acknowledgement="Counted 23 on arrival",
        upload=png_upload(),
        user=custody_setup["custodian"],
    )
    dispatch.refresh_from_db()
    assert dispatch.sent_quantity == Decimal("24")
    assert pkg.received_quantity == Decimal("23")
    assert pkg.disputed_quantity == Decimal("1")

    from cases.services import warehouse_deposit

    assert warehouse_deposit(custody_setup["case"], set()) == (
        "current",
        "Warehouse receipt discrepancy under review",
    )
    disc = receipt.discrepancy
    assert disc.status == Discrepancy.Status.OPEN
    assert disc.difference == Decimal("1")

    client = Client()
    client.force_login(custody_setup["custodian"])
    assert (
        client.post(
            f"/custody/discrepancies/{disc.pk}/",
            {"intent": "resolve", "resolution": "Unauthorized"},
        ).status_code
        == 403
    )

    client.force_login(custody_setup["hq_user"])
    assert (
        client.post(
            f"/custody/discrepancies/{disc.pk}/",
            {"intent": "assign", "assignee": custody_setup["hq_user"].pk},
        ).status_code
        == 302
    )
    assert (
        client.post(
            f"/custody/discrepancies/{disc.pk}/",
            {
                "intent": "resolve",
                "reinspection_notes": "Confirmed 1 carton missing in transit",
                "resolution": "Recorded shortage against transit file",
                "evidence": png_upload("reinspect.png"),
            },
        ).status_code
        == 302
    )
    disc.refresh_from_db()
    assert disc.status == Discrepancy.Status.RESOLVED
    assert disc.receipt.dispatch.sent_quantity == Decimal("24")
    assert disc.receipt.received_quantity == Decimal("23")

    client.force_login(custody_setup["custodian"])
    assert (
        client.post(
            f"/custody/packages/{pkg.code}/storage/",
            {
                "facility": custody_setup["warehouse"].pk,
                "bay": "Bay A",
                "rack": "Rack 3",
                "quantity": "23",
                "notes": "Placed on dry pallet",
            },
        ).status_code
        == 302
    )
    pkg.refresh_from_db()
    assert pkg.bay == "Bay A" and pkg.rack == "Rack 3"
    summary = reconcile_summary([pkg])
    assert summary[0]["available"] == Decimal("23")

    assert pkg in near_expiry_packages([pkg])
    assert (
        client.post(
            f"/custody/packages/{pkg.code}/expiry/",
            {"guidance": "Inspect tea packaging", "notes": "Due in 10 days"},
        ).status_code
        == 302
    )
    ins = ExpiryInspection.objects.get(package=pkg)
    assert (
        client.post(
            f"/custody/expiry/{ins.pk}/complete/",
            {"notes": "Packaging intact; no sale permitted"},
        ).status_code
        == 302
    )
    ins.refresh_from_db()
    assert ins.status == ExpiryInspection.Status.COMPLETED


def test_case_packaging_isolates_inventory_and_remaining_stock(custody_setup):
    case, item = custody_setup["case"], custody_setup["item"]
    client = Client()
    client.force_login(custody_setup["station_user"])
    path = f"/custody/case/{case.reference}/"
    other = Case.objects.get(pk=case.pk)
    other.pk = None
    from uuid import uuid4

    other.reference = uuid4()
    other.save()
    second = Item.objects.get(pk=item.pk)
    second.pk = None
    second.case = other
    second.save()
    assert list(client.get(path).context["form"].fields["item"].queryset) == [item]
    assert "item" in client.post(path, {"item": second.pk, "quantity": 1}).context["form"].errors
    assert client.post(path, {"item": item.pk, "quantity": item.quantity}).status_code == 302
    assert not client.get(path).context["form"].fields["item"].queryset.exists()
    client.force_login(custody_setup["other_user"])
    assert client.get(path).status_code == 404


@pytest.mark.parametrize("quantity,complete", [(12, False), (24, True)])
def test_deposit_requires_receipt_for_full_inventory(custody_setup, quantity, complete):
    from cases.services import case_progress

    case = custody_setup["case"]
    user = custody_setup["station_user"]
    pkg = create_package(custody_setup["item"], quantity=Decimal(quantity), user=user)
    assert case_progress(case)["stages"][-1]["state"] == "current"
    issue_seal(pkg, number="SL-D1", officer=custody_setup["officer"], user=user)
    dispatch = dispatch_package(
        pkg,
        destination=custody_setup["warehouse"],
        sent_quantity=Decimal(quantity),
        measurements="Carton count",
        condition="Sealed",
        sender_acknowledgement="Checked",
        user=user,
    )
    assert "Awaiting warehouse receipt" in case_progress(case)["stages"][-1]["note"]
    receive_dispatch(
        dispatch,
        received_quantity=Decimal(quantity),
        condition="Sealed",
        receiver_acknowledgement="Count verified",
        user=custody_setup["custodian"],
    )
    assert case_progress(case)["stages"][-1]["state"] == ("done" if complete else "current")
