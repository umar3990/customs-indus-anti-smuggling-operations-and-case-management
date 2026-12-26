import pytest
from django.db import DatabaseError, transaction
from django.test import Client

from accounts.models import Event, Role

pytestmark = pytest.mark.django_db


def test_grants_and_workspace(django_user_model):
    users = django_user_model.objects
    manager = users.create_superuser("manager")
    reader = users.create_user("reader")
    peer = users.create_user("peer")
    admin, client, other = Client(), Client(), Client()
    for session, user in [(admin, manager), (client, reader), (other, peer)]:
        session.force_login(user)
    assert (
        admin.post("/roles/", {"name": "Directory reader", "directory_read": "on"}).url == "/roles/"
    )
    role = Role.objects.get()
    assignment = f"/accounts/{reader.pk}/access/"
    assert admin.get(assignment).status_code == 200
    assert (
        admin.post(assignment, {"roles": [role.pk], "office": "North station"}).status_code == 302
    )
    home = client.get("/").content
    assert all(s in home for s in (b"Directory reader", b"North station", b"Officer directory"))
    assert b"Officer directory" not in other.get("/").content
    assert other.get("/accounts/").status_code == 403
    page = client.get("/accounts/")
    assert page.status_code == 200 and b"Create account" not in page.content
    for path in [
        "/roles/",
        assignment,
        f"/accounts/{peer.pk}/reset/",
        f"/accounts/{peer.pk}/deactivate/",
    ]:
        assert client.post(path).status_code == 403
    assert client.get("/activity/").status_code == 403
    assert (
        admin.post(f"/roles/{role.pk}/", {"name": "Audit reviewer", "audit_read": "on"}).status_code
        == 302
    )
    assert client.get("/accounts/").status_code == 403
    assert client.get("/activity/").status_code == 200
    assert client.post("/activity/").status_code == 405
    assert admin.post(assignment, {"office": "North station"}).status_code == 302
    assert client.get("/activity/").status_code == 403
    assert b"Activity log" not in client.get("/").content
    assert Event.objects.filter(action="Access assigned", actor_id=manager.pk).count() == 2


def test_history(client, django_user_model):
    user = django_user_model.objects.create_user("tester")
    marker = "never-record-this"
    client.post("/login/", {"username": "invalid", "password": marker})
    client.force_login(user)
    assert client.post("/profile/", {"first_name": marker}).status_code == 302
    assert client.post("/roles/", {"name": marker}).status_code == 403
    denied = Event.objects.get(action="POST roles")
    assert denied.denied and denied.actor_id == user.pk and denied.happened
    assert Event.objects.filter(action="Sign in", denied=True, actor_id=None).exists()
    assert Event.objects.get(action="Profile edited").changes == {"fields": ["first_name"]}
    assert marker not in str(list(Event.objects.values()))
    for write in [
        lambda: Event.objects.update(actor="changed"),
        lambda: Event.objects.all().delete(),
    ]:
        with pytest.raises(DatabaseError, match="append-only"), transaction.atomic():
            write()
    assert Event.objects.filter(pk=denied.pk).exists()
