from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import Client
from django.utils import timezone

from cases.models import Case
from config.presentation_data import advance, review_file
from organization.models import Posting, Unit
from shifts.models import Report, Shift

pytestmark = pytest.mark.django_db


def test_population_steps_and_access(settings):
    settings.APP_ENV = "local"
    admin = get_user_model().objects.create_superuser("presentation-admin")
    ordinary = get_user_model().objects.create_user("presentation-officer")
    client = Client()
    client.force_login(ordinary)
    assert client.post("/accounts/presentation/").status_code == 403
    client.force_login(admin)
    assert client.get("/accounts/presentation/").status_code == 200
    assert client.post("/accounts/presentation/").json() == {"completed": 1, "total": 51}
    assert advance(admin) == (2, 51)
    station = Unit.objects.get(code="INDUS26-6-A")
    assert Posting.objects.filter(unit=station, duty="mis").count() == 3
    assert Posting.objects.filter(unit=station, officer__designation="Sub-Inspector").count() == 3
    assert Posting.objects.filter(unit=station, duty="support").count() == 6
    shifts = Shift.objects.filter(station=station)
    assert shifts.count() >= 3 * 180
    assert all(
        end - start == timedelta(hours=8) for start, end in shifts.values_list("start", "end")
    )
    cases = Case.objects.filter(station=station)
    assert cases.exists()
    assert Report.objects.filter(shift__station=station, cases=1).count() <= cases.count()
    review_file(admin, None, 0, {"source_id": "indus26", "table_row": "6", "entry": "a"})
    assert cases.filter(decisions__action="verify", files__kind="owner").exists()
    assert advance(admin) == (3, 51)
    assert Shift.objects.filter(station=station).count() == shifts.count()
    settings.APP_ENV = "production"
    assert client.post("/accounts/presentation/").status_code == 403
    with pytest.raises(PermissionDenied):
        advance(admin)


def test_moachko_detention_case_seeded(settings):
    from config.presentation_data import moachko_detention_case
    from organization.models import Lookup, Officer

    settings.APP_ENV = "local"
    admin = get_user_model().objects.create_superuser("moachko-admin")
    assert advance(admin) == (1, 51)
    region = Unit.objects.get(code="P-REG-1")
    station = Unit.objects.create(code="INDUS26-1-A", name="Hub Moachko", kind="DES", parent=region)
    mis_user = get_user_model().objects.create_user("moachko.mis")
    inspector_user = get_user_model().objects.create_user("moachko.si")
    officer = Officer.objects.create(
        code="P-MCK-1", name="Mushtaq", designation="Sub-Inspector", account=inspector_user
    )
    petrol, _ = Lookup.objects.get_or_create(
        kind="goods", code="PETROLEUM", defaults={"label": "Petroleum & POL"}
    )
    litres, _ = Lookup.objects.get_or_create(
        kind="measure", code="L", defaults={"label": "litres"}
    )
    moachko_detention_case(
        station=station,
        region=region,
        operator=mis_user,
        officer=officer,
        petrol_cat=petrol,
        unit_litres=litres,
        now=timezone.now(),
    )
    case = Case.objects.get(station=station, serial="MCK/DT/0007")
    assert case.subject == "Detention of Oil Tanker TTA-007 Carrying Iranian Petrol"
    assert case.reported_at is not None
    assert "Lakpass auction documents" in case.findings
    assert "no physical harm" in case.statement
    vehicle = case.vehicles.get(registration="TTA-007")
    good = case.goods.get()
    assert vehicle.value == Decimal("8000000.00")
    assert vehicle.chassis == "AK1JRKA-89892"
    assert good.quantity == Decimal("13500")
    assert good.unit_rate == Decimal("305.00")
    assert good.value == Decimal("4120000.00")
    assert good.provisional_measurement is True
    assert case.parties.filter(
        role="Driver", name="Mehmood Baloch", father_name="Muhammad Ali", cnic="42301-9930194-7"
    ).exists()
    assert case.parties.filter(
        role="Conductor", name="Ali Asghar", father_name="Junaid", cnic="42301-2149090-7"
    ).exists()
    assert case.parties.filter(role="Seizing officer", name="SI Mushtaq").exists()
    assert case.parties.filter(role="Assisting staff", name="MIS Muhammad Fayaz").exists()
    assert case.parties.filter(role="Sepoy", name="Karim Dinno").exists()
