import pytest
from django.core.exceptions import ImproperlyConfigured

from accounts.models import AccessState, Role, SeedReceipt
from config import multan_bootstrap
from organization.models import Lookup, Officer, Posting, Unit
from shifts.models import Rule, Shift


@pytest.mark.django_db(transaction=True)
def test_multan_bootstrap_guards_and_idempotency(settings, django_user_model):
    settings.APP_ENV = "demo"
    with pytest.raises(ImproperlyConfigured):
        multan_bootstrap.apply_once()

    assert multan_bootstrap._bootstrap() is False
    assert not SeedReceipt.objects.filter(pk=multan_bootstrap.BATCH).exists()

    hq = Unit.objects.create(code="INDUS-HQ", name="Indus HQ", kind="HQ")
    Unit.objects.create(code="HQ-CTRL", name="Control Room", kind="BRANCH", parent=hq)
    region = Unit.objects.create(code="REG-MUX", name="Multan Region", kind="REGION", parent=hq)
    Unit.objects.create(code="WH-MUX", name="Multan Warehouse", kind="WAREHOUSE", parent=region)
    Unit.objects.create(code="INDUS26-4-F", name="Taunsa Barrage", kind="DES", parent=region)
    Unit.objects.create(code="INDUS26-4-G", name="Ghazi Ghat", kind="DES", parent=region)
    Unit.objects.create(code="INDUS26-4-H", name="Zahir Pir", kind="DES", parent=region)

    collector_role = Role.objects.create(name="Collector", directory_read=True)
    omar = django_user_model.objects.create_user(
        username="omar.collector",
        password="kept-password",
        first_name="Omar",
        last_name="Shafique",
    )
    omar_state = AccessState.objects.create(user=omar, office="", temporary=False)
    omar_state.roles.add(collector_role)
    omar_officer = Officer.objects.create(
        code="DEMO-0001", name="Omar Shafique", designation="Collector", account=omar
    )
    Posting.objects.create(officer=omar_officer, unit=hq, duty="office", unit_label=str(hq))

    assert multan_bootstrap._bootstrap() is True
    assert SeedReceipt.objects.filter(pk=multan_bootstrap.BATCH).exists()
    assert django_user_model.objects.count() == 14
    assert Officer.objects.count() == 14
    assert Posting.objects.count() == 14
    assert not django_user_model.objects.filter(username="usman.collector").exists()
    assert Role.objects.filter(name="HQ · Control Room Officer").exists()
    assert Role.objects.filter(name="Operations / Shift Manager (HQ)").exists()
    assert Lookup.objects.filter(kind="goods", code="PETROLEUM").exists()
    assert Rule.objects.count() == 1
    assert Shift.objects.count() == 63

    omar.refresh_from_db()
    omar_state.refresh_from_db()
    assert omar.check_password("kept-password")
    assert omar_state.office == "Indus HQ · Multan"
    assert omar_state.roles.filter(name="Collector").exists()
    dc = django_user_model.objects.get(username="fatima.dc")
    assert dc.officer.current.duty == "dc" and dc.officer.current.unit.code == "REG-MUX"
    assert dc.accessstate.roles.filter(name="Regional Deputy Collector").exists()

    assert multan_bootstrap._bootstrap() is False
    assert django_user_model.objects.count() == 14
    assert Shift.objects.count() == 63
