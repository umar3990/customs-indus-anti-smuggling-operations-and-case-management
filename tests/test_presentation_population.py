from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import Client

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
