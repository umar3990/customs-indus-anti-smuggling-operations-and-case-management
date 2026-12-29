import secrets

import pytest

from config.demo_accounts import initialize

pytestmark = pytest.mark.django_db


@pytest.fixture
def credentials(settings, monkeypatch):
    settings.APP_ENV = "demo"
    admin, officer = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", admin)
    monkeypatch.setenv("DEMO_OFFICER_PASSWORD", officer)
    return admin, officer


def test_logins_and_restart(credentials, client, django_user_model, monkeypatch, capsys):
    admin, officer = credentials
    initialize()
    assert client.login(username="admin", password=admin)
    assert client.get("/admin/").status_code == 200
    client.logout()
    assert client.login(username="demo.officer", password=officer)
    assert client.get("/").status_code == 200
    assert client.get("/admin/").status_code == 302
    users = django_user_model.objects
    assert users.filter(username="admin", is_superuser=True, is_staff=True).exists()
    assert users.filter(username="demo.officer", is_staff=False, is_superuser=False).exists()
    users.filter(username="admin").update(is_active=False)
    before = list(users.order_by("pk").values())
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", secrets.token_urlsafe(24))
    initialize()
    assert list(users.order_by("pk").values()) == before
    output = capsys.readouterr().out
    assert admin not in output and officer not in output


@pytest.mark.parametrize("environment", ["local", "production", "test"])
def test_demo_only(credentials, settings, environment, django_user_model):
    settings.APP_ENV = environment
    initialize()
    assert not django_user_model.objects.exists()


@pytest.mark.parametrize("value", ["", "short", "12345678901234567890", "same"])
def test_invalid_pair(credentials, monkeypatch, value, django_user_model):
    monkeypatch.setenv("DEMO_OFFICER_PASSWORD", credentials[0] if value == "same" else value)
    initialize()
    assert not django_user_model.objects.exists()


def test_no_passwords(credentials, monkeypatch, django_user_model):
    monkeypatch.delenv("DEMO_ADMIN_PASSWORD")
    monkeypatch.delenv("DEMO_OFFICER_PASSWORD")
    initialize()
    assert not django_user_model.objects.exists()


def test_existing_user(credentials, django_user_model):
    django_user_model.objects.create_user("admin")
    initialize()
    assert django_user_model.objects.count() == 1
    assert not django_user_model.objects.get().is_superuser


@pytest.mark.parametrize("populated", [True, False])
def test_single_secret_setup(credentials, client, django_user_model, monkeypatch, populated):
    monkeypatch.delenv("DEMO_OFFICER_PASSWORD")
    users = django_user_model.objects
    if populated:
        users.create_user("officer", first_name="Original")
    initialize()
    assert users.count() == 1 + int(populated)
    assert client.login(username="admin", password=credentials[0])
    assert client.get("/accounts/").url == "/password/?next=%2Faccounts%2F"
    replacement = secrets.token_urlsafe(24)
    assert (
        client.post(
            "/password/",
            {
                "old_password": credentials[0],
                "new_password1": replacement,
                "new_password2": replacement,
            },
        ).url
        == "/profile/"
    )
    assert client.get("/accounts/").status_code == 200
    before = list(users.order_by("pk").values())
    initialize()
    assert list(users.order_by("pk").values()) == before
    assert not client.login(username="admin", password=credentials[0])
    assert client.login(username="admin", password=replacement)
    if populated:
        assert users.get(username="officer").first_name == "Original"


@pytest.mark.parametrize("conflict", ["Admin", "existing-superuser", "disabled-superuser"])
def test_never_promote_or_replace(credentials, django_user_model, monkeypatch, conflict):
    monkeypatch.delenv("DEMO_OFFICER_PASSWORD")
    users = django_user_model.objects
    users.create_user(
        conflict, is_superuser=conflict != "Admin", is_active=conflict != "disabled-superuser"
    )
    before = list(users.values())
    initialize()
    assert list(users.values()) == before
