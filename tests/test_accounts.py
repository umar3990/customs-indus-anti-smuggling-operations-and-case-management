import pytest
from django.contrib.auth import SESSION_KEY
from django.test import Client
from django.utils import timezone

from accounts.models import AccessState

pytestmark = pytest.mark.django_db
TEMP = "Fictional-Warehouse-284"
NEW = "Vx7-tL9pQ2"


@pytest.fixture
def admin(django_user_model):
    user = django_user_model.objects.create_superuser("manager", password=NEW)
    client = Client()
    client.force_login(user)
    return client


@pytest.fixture
def officer(django_user_model):
    return django_user_model.objects.create_user("review.officer", password=TEMP)


def test_directory_access_and_profile(admin, client, officer, django_user_model):
    url = f"/accounts/{officer.pk}/"
    for path in ["/accounts/", "/accounts/new/", url, url + "reset/", url + "deactivate/"]:
        assert client.post(path, {}).status_code == 302
    assert client.get("/register/").status_code == 404
    assert admin.get("/admin/auth/user/").status_code == 404
    client.force_login(officer)
    for path in ["/accounts/", "/accounts/new/", url, url + "reset/", url + "deactivate/"]:
        assert client.post(path, {}).status_code == 403
    fields = {
        "username": "manager",
        "is_superuser": "on",
        "is_staff": "on",
        "first_name": "Officer",
        "email": "user@example.org",
        "id": admin.session[SESSION_KEY],
    }
    assert client.post("/profile/", fields).url == "/profile/"
    officer.refresh_from_db()
    assert (
        officer.username == "review.officer" and not officer.is_staff and not officer.is_superuser
    )
    assert officer.first_name == "Officer" and officer.email == "user@example.org"
    assert b"user@example.org" in client.get("/profile/").content
    assert not django_user_model.objects.get(username="manager").first_name
    assert admin.post(url, {"last_name": "Indus"}).url == url
    officer.refresh_from_db()
    assert officer.last_name == "Indus"


def test_issue_change_and_reset(admin, client, django_user_model):
    data = {"username": "test.entry", "password1": TEMP, "password2": TEMP, "is_staff": "on"}
    url = admin.post("/accounts/new/", data).url
    user = django_user_model.objects.get(username=data["username"])
    assert not user.is_staff and user.accessstate.temporary
    assert admin.post("/accounts/new/", data).context["form"].errors["username"]
    assert client.login(username=user.username, password=TEMP)
    for path in ["/", "/profile/", "/admin/", "/accounts/"]:
        assert client.get(path).url.startswith("/password/")
    assert b"temporary password" in client.get("/password/").content

    def change(old, new):
        return client.post(
            "/password/", {"old_password": old, "new_password1": new, "new_password2": new}
        )

    for old, new in [("wrong", NEW), (TEMP, "aB7!xy92Q"), (TEMP, TEMP)]:
        assert change(old, new).context["form"].errors
        assert client.get("/").url == "/password/"
    other = Client()
    other.force_login(user)
    assert change(TEMP, NEW).url == "/profile/"
    assert client.get("/").status_code == 200
    assert other.get("/").status_code == 302
    reset = url + "reset/"
    assert NEW.encode() not in admin.get(reset).content
    assert admin.post(reset, {"new_password1": TEMP, "new_password2": TEMP}).url == url
    assert client.get("/").status_code == 302
    assert not client.login(username=user.username, password=NEW)
    assert client.login(username=user.username, password=TEMP)
    assert client.get("/").url == "/password/"


def test_reactivation_never_restores_existing_sessions(admin, officer, client):
    second = Client()
    for device in (client, second):
        device.force_login(officer)
        assert device.get("/").status_code == 200
    state = AccessState.objects.get(user=officer)
    url = f"/accounts/{officer.pk}/"
    assert admin.get(url + "deactivate/").status_code == 405
    assert admin.post(f"/accounts/{admin.session[SESSION_KEY]}/deactivate/").status_code == 404
    assert admin.post(url + "delete/").status_code == 404
    assert admin.post(url + "deactivate/").url == url
    assert client.get("/").status_code == 302
    assert not client.login(username=officer.username, password=TEMP)
    assert admin.post(url + "activate/").url == url
    assert second.get("/").status_code == 302
    assert SESSION_KEY not in second.session
    assert client.login(username=officer.username, password=TEMP)
    assert client.get("/").status_code == 200
    state.refresh_from_db()
    assert state.user_id == officer.pk and state.generation == 2


def test_sliding_idle_timeout(client, officer, settings, monkeypatch):
    settings.IDLE_SECONDS = 60
    client.force_login(officer)
    start = timezone.now()
    for seconds in (40, 80, 140):
        now = start + timezone.timedelta(seconds=seconds)
        monkeypatch.setattr(timezone, "now", lambda current=now: current)
        response = client.get("/")
        if seconds < 140:
            assert response.status_code == 200
    assert response.url == "/login/?expired=1"
    assert SESSION_KEY not in client.session
    assert b"session ended" in client.get(response.url).content


def test_search(admin, officer, django_user_model):
    inactive = django_user_model.objects.create_user(
        "review.second", first_name="North", last_name="Gate", is_active=False
    )

    def results(q, status):
        response = admin.get("/accounts/", {"q": q, "status": status})
        return list(response.context["page"])

    assert results("review", "active") == [officer]
    assert results("north ga", "inactive") == [inactive]
    assert results("second", "active") == []
    assert results("manager", "") == []


def test_admin_rename(admin, client, officer, django_user_model):
    from accounts.models import Event

    other = django_user_model.objects.create_user("inactive", is_active=False)
    AccessState.objects.create(user=other, previous_username="reserved")
    url = f"/accounts/{officer.pk}/"
    assert "username" in admin.get(url).context["form"].fields
    for name in ("MANAGER", "Inactive", "Reserved", "", "invalid name"):
        assert admin.post(url, {"username": name}).context["form"].errors["username"]
    officer.refresh_from_db()
    assert officer.username == "review.officer"
    assert admin.post(url, {"username": "new.officer"}).url == url
    officer.refresh_from_db()
    assert officer.username == "new.officer"
    event = Event.objects.get(action="Account edited", target=f"Account {officer.pk}")
    assert event.changes["username"] == {"from": "review.officer", "to": "new.officer"}
    assert not client.login(username="review.officer", password=TEMP)
    assert client.login(username="new.officer", password=TEMP)
    assert "username" not in client.get("/profile/").context["form"].fields
    assert client.post(url, {"username": "another"}).status_code == 403


def test_directory_shows_roles_and_posting_for_admin(admin, client, officer, django_user_model):
    from accounts.models import Role
    from organization.models import Officer, Posting, Unit

    mis_role = Role.objects.create(name="MIS Officer", directory_read=True)
    state, _ = AccessState.objects.get_or_create(user=officer)
    state.roles.add(mis_role)
    state.temporary = True
    state.save(update_fields=["temporary"])

    hq = Unit.objects.create(code="HQ", name="Headquarters", kind=Unit.Kind.HQ)
    station = Unit.objects.create(code="DES-01", name="Quetta DES", kind=Unit.Kind.DES, parent=hq)
    person = Officer.objects.create(
        code="EMP-01", name="Review Officer", designation="Inspector", account=officer
    )
    Posting.objects.create(
        officer=person, unit=station, duty=Posting.Duty.MIS, unit_label=station.name
    )

    unassigned = django_user_model.objects.create_user("new.clerk", password=TEMP)

    content = admin.get("/accounts/").content.decode()
    assert "Roles and posting" in content
    assert "MIS Officer" in content
    assert "Quetta DES · MIS" in content
    assert "Temporary password" in content
    assert "No role assigned" in content
    assert unassigned.username in content

    client.force_login(officer)
    officer_content = client.get("/accounts/").content.decode()
    assert "Roles and posting" not in officer_content
    assert "Quetta DES · MIS" not in officer_content
    assert "EMP-01" not in officer_content


def test_activity_does_not_extend_one_day_session(client, officer, monkeypatch):
    client.force_login(officer)
    deadline = client.session.get_expiry_date()
    start = timezone.now()
    assert abs((deadline - start).total_seconds() - 86400) < 2
    monkeypatch.setattr(timezone, "now", lambda: deadline - timezone.timedelta(minutes=1))
    assert client.get("/").status_code == 200
    assert client.session.get_expiry_date() == deadline
    monkeypatch.setattr(timezone, "now", lambda: deadline + timezone.timedelta(seconds=1))
    assert client.get("/").status_code == 302
    assert SESSION_KEY not in client.session


def test_delete_role_guards_and_audit(admin, client, officer):
    from accounts.models import Event, Role

    role = Role.objects.create(name="Temporary Reviewer", audit_read=True)
    url = f"/roles/{role.pk}/delete/"
    assert admin.get(url).status_code == 405
    client.force_login(officer)
    assert client.post(url).status_code == 403

    state, _ = AccessState.objects.get_or_create(user=officer)
    state.roles.add(role)
    assert "Clear this role" in admin.get(f"/roles/{role.pk}/").content.decode()
    assert admin.post(url).status_code == 302
    assert Role.objects.filter(pk=role.pk).exists()

    state.roles.remove(role)
    assert "Delete role" in admin.get(f"/roles/{role.pk}/").content.decode()
    assert admin.post(url, follow=True).status_code == 200
    assert not Role.objects.filter(pk=role.pk).exists()
    assert Event.objects.filter(action="Role deleted", target=f"Role {role.pk}").exists()


def test_next_redirect_preserved_for_qr_and_expired_session(client, officer, settings, monkeypatch):
    state, _ = AccessState.objects.get_or_create(user=officer)
    state.temporary = True
    state.save(update_fields=["temporary"])

    scanned = "/custody/packages/PK-000001/?scan=1"
    login_redirect = client.get(scanned)
    assert login_redirect.status_code == 302
    assert login_redirect.url == "/login/?next=/custody/packages/PK-000001/%3Fscan%3D1"

    signed_in = client.post(
        "/login/", {"username": officer.username, "password": TEMP, "next": scanned}
    )
    assert signed_in.url == scanned

    pw_redirect = client.get(scanned)
    assert pw_redirect.url == "/password/?next=%2Fcustody%2Fpackages%2FPK-000001%2F%3Fscan%3D1"

    assert f'value="{scanned}"' in client.get(pw_redirect.url).content.decode()
    changed = client.post(
        "/password/",
        {
            "old_password": TEMP,
            "new_password1": NEW,
            "new_password2": NEW,
            "next": scanned,
        },
    )
    assert changed.url == scanned

    state.temporary = True
    state.save(update_fields=["temporary"])
    unsafe = client.post(
        "/password/",
        {
            "old_password": NEW,
            "new_password1": TEMP,
            "new_password2": TEMP,
            "next": "https://evil.example/steal",
        },
    )
    assert unsafe.url == "/profile/"

    settings.IDLE_SECONDS = 60
    start = timezone.now()
    later = start + timezone.timedelta(seconds=120)
    monkeypatch.setattr(timezone, "now", lambda: start)
    assert client.get("/").status_code == 200
    monkeypatch.setattr(timezone, "now", lambda: later)
    expired = client.get(scanned)
    assert expired.url == "/login/?expired=1&next=%2Fcustody%2Fpackages%2FPK-000001%2F%3Fscan%3D1"
