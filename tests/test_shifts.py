from datetime import timedelta
from unittest.mock import patch

import pytest
from django.test import Client

from accounts.models import Role
from organization.demo import seed as directory
from organization.models import Officer, Unit
from shifts.demo import seed
from shifts.models import Report, Rule, Shift
from shifts.services import ZONE, local_day

pytestmark = pytest.mark.django_db


@pytest.fixture
def team(settings, django_user_model, client):
    settings.APP_ENV = "local"
    settings.IDLE_SECONDS = 172800
    directory(local=True)
    seed(local=True)
    seed(local=True)
    assert Shift.objects.count() == 63
    manager = django_user_model.objects.create_superuser("chief")
    client.force_login(manager)
    group = {}
    for code in ("002", "004", "005", "009", "010"):
        officer = Officer.objects.get(code="SIM-" + code)
        user = django_user_model.objects.create_user("member" + code)
        officer.account = user
        officer.save()
        session = Client()
        session.force_login(user)
        group[code] = session
    return group


def night(station="DES1"):
    return Shift.objects.get(
        day=local_day() - timedelta(days=1), station__code="SIM-" + station, name="Night"
    )


def path(item):
    return f"/shifts/{item.pk}/"


def filing(**changes):
    return dict(
        dict(
            action="file",
            base=0,
            officers="Team A",
            cases=1,
            detentions=1,
            seizures=0,
            goods="Sample",
            pending="None",
            handover="Team B",
        ),
        **changes,
    )


def test_cutoff_and_calendar(team, client):
    item = night()
    assert item.end.astimezone(ZONE).hour == 6 and item.end - item.start == timedelta(hours=8)
    url = f"/shifts/?first={item.day}&shift=Night"
    with patch("django.utils.timezone.now", return_value=item.end - timedelta(seconds=1)):
        assert client.get(url).context["counts"]["running"] == 3
        assert client.post(path(item), filing()).status_code == 200
        assert not Report.objects.exists()
    for minute, key in (
        (0, "outstanding"),
        (29, "outstanding"),
        (30, "overdue"),
        (60, "escalated"),
    ):
        with patch("django.utils.timezone.now", return_value=item.end + timedelta(minutes=minute)):
            assert client.get(url).context["counts"][key] == 3
    day = local_day() + timedelta(days=8)
    values = dict(
        name="Duty",
        first=day,
        last=day,
        start="22:00",
        end="06:00",
        stations=[item.station_id],
        rule=item.rule_id,
    )
    assert client.post("/shifts/calendar/", values).status_code == 302
    assert b"overlapping" in client.post("/shifts/calendar/", values).content
    assert (
        client.post("/shifts/calendar/", dict(values, last=day - timedelta(days=1))).status_code
        == 200
    )
    assert (
        client.post(
            "/shifts/calendar/", dict(values, stations=[Unit.objects.get(code="SIM-HQ").pk])
        ).status_code
        == 200
    )
    assert Shift.objects.filter(day=day).count() == 1


def test_coverage_corrections_and_scope(team, client):
    item = night()
    field = team["004"]
    url = f"/shifts/?first={item.day}&shift=Night"
    with patch("django.utils.timezone.now", return_value=item.end + timedelta(hours=2)):
        assert field.get(path(night("DES2"))).status_code == 404
        assert field.get("/shifts/calendar/").status_code == 403
        assert team["002"].get(url).context["counts"]["expected"] == 2
        assert team["005"].get(url).status_code == 403
        assert field.post(path(item), filing(zero="on")).status_code == 200
        assert field.post(path(item), filing()).status_code == 302
        assert field.post(path(item), filing()).status_code == 200
        assert Report.objects.count() == 1
        zero = filing(zero="on", cases=0, detentions=0, goods="")
        assert team["009"].post(path(night("MES1")), zero).status_code == 302
        counts = client.get(url).context["counts"]
        assert (counts["expected"], counts["submitted"], counts["zeros"], counts["overdue"]) == (
            3,
            2,
            1,
            1,
        )
        assert team["010"].post(path(night("DES2")), filing()).status_code == 302
        assert client.get(url).context["counts"]["submitted"] == 3
        assert client.get(url + f"&region={item.region_id}").context["counts"]["expected"] == 2
        assert client.get(url + f"&station={item.station_id}").context["counts"]["expected"] == 1
        assert client.get("/shifts/?first=2000-01-01").context["counts"]["expected"] == 0
        assert (
            client.post(path(item), dict(zero, base=1, reason="Register checked")).status_code
            == 302
        )
        correction = item.reports.get(version=2)
        review = dict(action="approve", proposal=correction.pk)
        assert client.post(path(item), review).status_code == 200
        assert field.post(path(item), review).status_code == 403
        assert team["002"].post(path(item), review).status_code == 302
        item.refresh_from_db()
        assert item.zero and item.late and item.reports.get(version=1).cases == 1
        assert client.get(url).context["counts"]["zeros"] == 2


def test_alerts(team, client):
    item = night()
    officer = Officer.objects.get(code="SIM-004").account
    field = team["004"]
    with patch("django.utils.timezone.now", return_value=item.end + timedelta(minutes=65)):
        assert client.get("/shifts/alerts/?status=Escalated").context["page"].paginator.count >= 3
        assert (
            client.post(path(item), dict(action="assign", assignee=officer.pk)).status_code == 302
        )
        assert field.post(path(item), dict(action="acknowledge")).status_code == 302
        assert field.post(path(item), dict(action="acknowledge")).status_code == 200
        assert field.post(path(item), dict(action="resolve")).status_code == 200
        assert field.post(path(item), filing()).status_code == 302
        assert field.post(path(item), dict(action="resolve")).status_code == 302
        item.refresh_from_db()
        assert item.resolved and item.acknowledged and item.events.count() == 4
        assert item in field.get("/shifts/alerts/?status=Resolved").context["page"]


def test_versions(team, client):
    item = night()
    assert b"Fictional guidance" in client.get(path(item)).content
    values = dict(
        title="Revised",
        effective=local_day(),
        source="Example",
        responsible="SI",
        recipient="DC",
        exceptions="None",
    )
    assert client.post("/shifts/rules/", dict(values, grace=70, escalate=60)).status_code == 200
    assert client.post("/shifts/rules/", values).status_code == 302
    rule = Rule.objects.latest("pk")
    day = local_day() + timedelta(days=10)
    assert (
        client.post(
            "/shifts/calendar/",
            dict(
                first=day,
                last=day,
                name="Test",
                start="09:00",
                end="12:00",
                stations=[item.station_id],
                rule=rule.pk,
            ),
        ).status_code
        == 302
    )
    new = Shift.objects.get(day=day)
    body = client.get(path(new)).content
    assert b"Deadline unverified" in body and b"Guidance missing" in body and new.due is None
    assert Shift.objects.get(pk=item.pk).rule_id != rule.pk
    assert team["004"].get("/shifts/rules/").status_code == 403


def test_role_boundaries(team, client, django_user_model):
    user = django_user_model.objects.get(username="member005")
    role = Role.objects.create(name="Read", network_read=True)
    user.accessstate.roles.add(role)
    reader = team["005"]
    assert reader.get("/shifts/").status_code == 403
    role.shift_read = True
    role.save()
    assert reader.get("/shifts/").status_code == 200
    assert reader.post(path(night()), filing()).status_code == 403
    role.shift_read = False
    role.shift_submit = True
    role.save()
    assert reader.get(path(night())).status_code == 200
    assert reader.get(path(night("DES2"))).status_code == 404


def test_control_room_reassignment(team, client, django_user_model):
    coordinator = django_user_model.objects.get(username="member005")
    coordinator.accessstate.roles.add(
        Role.objects.create(name="Control room", shift_coordinate=True)
    )
    room = team["005"]
    item = night()
    field = team["004"]
    officer = Officer.objects.get(code="SIM-004").account
    with patch("django.utils.timezone.now", return_value=item.end + timedelta(minutes=35)):
        assert room.get("/shifts/calendar/").status_code == 403
        assert room.post(path(item), filing()).status_code == 403
        assert room.post(path(item), dict(action="assign", assignee=officer.pk)).status_code == 302
        assert field.post(path(item), filing()).status_code == 302
        assert (
            room.post(path(item), dict(action="assign", assignee=coordinator.pk)).status_code == 302
        )
        assert field.post(path(item), dict(action="acknowledge")).status_code == 403
        assert room.post(path(item), dict(action="acknowledge")).status_code == 302
        assert room.post(path(item), dict(action="resolve")).status_code == 302
        assert room.post(path(item), dict(action="approve", proposal="1")).status_code == 403
