from datetime import UTC, datetime
from decimal import Decimal

import pytest
from django.utils import timezone
from django.views.defaults import server_error

from config.presentation import pkr, pkr_dual, pkr_million, portal_date, portal_time, quantity
from organization.models import Unit


def test_display_formats():
    with timezone.override("Asia/Karachi"):
        moment = datetime(2026, 1, 1, 20, 30, tzinfo=UTC)
        assert portal_date(moment) == "02 Jan 2026"
        assert portal_time(moment).startswith("02 Jan 2026 01:30:00")
    assert quantity(1000, "kg") == "1,000 kg"
    assert quantity(Decimal("0.0000001230"), "g") == "0.000000123 g"
    assert pkr(Decimal("1200")) == "PKR 1,200.00"
    assert pkr(Decimal("1.005")) == "PKR 1.005"
    assert pkr_million(Decimal("999999")) == ""
    assert pkr_million(Decimal("8000000")) == "Rs. 8.00 million"
    assert pkr_dual(Decimal("1200")) == "PKR 1,200.00"
    assert pkr_dual(Decimal("4120000")) == "PKR 4,120,000.00 (Rs. 4.12 million)"
    assert quantity(None) == pkr(None) == pkr_dual(None) == portal_time(None) == "—"


@pytest.mark.django_db
def test_directory_controls(client, django_user_model):
    manager = django_user_model.objects.create_superuser("test-lead")
    client.force_login(manager)
    for i in range(12):
        Unit.objects.create(name=f"Depot {i:02}", code=f"DEP-{i:02}", kind="HQ")
    Unit.objects.create(name="Other", code="OTHER", kind="HQ")
    url = "/organization/?q=Depot&sort=reverse&size=10&status=active"
    page = client.get(url).context["page"]
    assert page[0].code == "DEP-11"
    assert page.paginator.count == 12
    assert client.get("/organization/" + page.next_url).context["page"][0].code == "DEP-01"
    fallback = client.get(url + "&sort=private_field").context["page"]
    assert fallback[0].code == "DEP-00"
    invalid = client.post("/organization/units/new/", {"name": "Keep this value"})
    assert b"Keep this value" in invalid.content and b'role="alert"' in invalid.content


@pytest.mark.django_db
def test_safe_errors(client, django_user_model, settings, rf):
    settings.DEBUG = False
    client.force_login(django_user_model.objects.create_user("unassigned"))
    for path, code, heading in [
        ("/activity/", 403, b"Access restricted"),
        ("/unknown-path/", 404, b"Page unavailable"),
    ]:
        response = client.get(path + "?private=hidden-value")
        assert response.status_code == code and heading in response.content
        assert b"hidden-value" not in response.content
    error = server_error(rf.get("/"))
    assert error.status_code == 500 and b"Something went wrong" in error.content


@pytest.mark.django_db
def test_activity_uses_historical_actor(client, django_user_model):
    from accounts.models import Event

    manager = django_user_model.objects.create_superuser("current.manager")
    client.force_login(manager)
    event = Event.objects.create(actor_id=manager.pk, actor="former.manager", action="Viewed")
    page = client.get("/activity/?q=former.manager&sort=oldest").context["page"]
    assert list(page) == [event]
