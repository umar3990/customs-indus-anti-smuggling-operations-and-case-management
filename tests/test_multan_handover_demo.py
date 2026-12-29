from datetime import timedelta

import pytest
from django.core.exceptions import ImproperlyConfigured

from accounts.models import AccessState, Role, SeedReceipt
from cases.models import Case, CaseAction
from config import indus_lookups, multan_bootstrap, multan_handover_demo, multan_support
from custody.models import Discrepancy, Package
from custody.services import near_expiry_packages
from organization.models import Officer, Posting, Unit
from shifts.models import Report, Shift
from shifts.services import local_day


@pytest.mark.django_db(transaction=True)
def test_multan_handover_demo_full_chain_and_idempotency(settings, django_user_model):
    settings.APP_ENV = "demo"
    with pytest.raises(ImproperlyConfigured):
        multan_handover_demo.apply_once()

    assert multan_handover_demo._seed() is False
    assert not SeedReceipt.objects.filter(pk=multan_handover_demo.BATCH).exists()

    hq = Unit.objects.create(code="INDUS-HQ", name="Indus HQ", kind="HQ")
    Unit.objects.create(code="HQ-CTRL", name="Control Room", kind="BRANCH", parent=hq)
    Unit.objects.create(
        code="AC-MUX", name="Additional Collector, Multan", kind="OFFICE", parent=hq
    )
    region = Unit.objects.create(code="REG-MUX", name="Multan Region", kind="REGION", parent=hq)
    Unit.objects.create(code="WH-MUX", name="Multan Warehouse", kind="WAREHOUSE", parent=region)
    Unit.objects.create(code="INDUS26-4-F", name="Taunsa Barrage", kind="DES", parent=region)
    Unit.objects.create(code="INDUS26-4-G", name="Ghazi Ghat", kind="DES", parent=region)
    Unit.objects.create(code="INDUS26-4-H", name="Zahir Pir", kind="DES", parent=region)

    collector_role = Role.objects.create(
        name="Collector",
        directory_read=True,
        audit_read=True,
        network_read=True,
        case_read=True,
        case_restricted=True,
        shift_read=True,
        shift_coordinate=True,
        control_read=True,
    )
    omar = django_user_model.objects.create_user(username="omar.collector", password="kept")
    omar_state = AccessState.objects.create(user=omar, office="Indus HQ · Multan")
    omar_state.roles.add(collector_role)
    omar_officer = Officer.objects.create(
        code="DEMO-0001", name="Omar Shafique", designation="Collector", account=omar
    )
    Posting.objects.create(officer=omar_officer, unit=hq, duty="office", unit_label=str(hq))

    assert multan_bootstrap._bootstrap() is True
    assert indus_lookups._sync() is True
    assert multan_support._bootstrap() is True
    assert multan_handover_demo._seed() is True
    assert SeedReceipt.objects.filter(pk=multan_handover_demo.BATCH).exists()

    assert Case.objects.count() == 6
    assert Case.objects.filter(restricted=True).count() == 1
    assert Package.objects.count() == 5
    assert Discrepancy.objects.filter(status=Discrepancy.Status.OPEN).count() == 1
    assert CaseAction.objects.filter(action="request", decision=None).count() == 1
    assert len(near_expiry_packages(Package.objects.all(), today=local_day(), days=20)) == 1
    assert Package.objects.filter(bay="Bay POL-1", rack="Tank T-01").exists()
    assert Package.objects.filter(bay="Bay AGR-2", rack="Rack B-04").exists()

    today = local_day()
    assert Shift.objects.filter(day__lt=today).count() == 27
    assert Shift.objects.filter(day__gte=today).count() == 63
    assert Report.objects.filter(decision="Pending").count() == 1
    assert Shift.objects.filter(
        station__code="INDUS26-4-G",
        day=today - timedelta(days=1),
        name="Night",
        filed=None,
        assignee__username="zain.si",
    ).exists()

    assert multan_handover_demo._seed() is False
    assert Case.objects.count() == 6
