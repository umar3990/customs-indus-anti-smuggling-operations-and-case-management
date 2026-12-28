import pytest
from django.contrib.auth import get_user_model
from django.test import Client

from accounts.models import AccessState, Role
from config.dev_secrets import apply_shared_dev_password, shared_dev_password_hash
from organization.models import Officer, Posting, Unit

pytestmark = pytest.mark.django_db


def test_shared_dev_password_only_in_local_or_demo(settings, monkeypatch):
    from pathlib import Path

    key_file = Path(settings.BASE_DIR) / ".local" / "render-secrets" / "APP_MASTER_KEY.txt"
    if not key_file.exists():
        pytest.skip("Local APP_MASTER_KEY.txt not present.")
    monkeypatch.setenv("APP_MASTER_KEY", key_file.read_text(encoding="utf-8").strip())
    settings.APP_ENV = "demo"
    hashed = shared_dev_password_hash()
    assert hashed and hashed.startswith("pbkdf2_sha256$")
    user = get_user_model().objects.create_user("demo-check-user")
    assert apply_shared_dev_password(user) is True
    assert user.check_password("Shared@12345678") is True

    settings.APP_ENV = "production"
    assert shared_dev_password_hash() is None


def test_roles_dashboard_lists_users_branches_and_duties(settings):
    settings.APP_ENV = "local"
    User = get_user_model()
    admin = User.objects.create_superuser("role-admin")
    wh = Unit.objects.create(code="WH-TEST", name="Test Warehouse", kind="WAREHOUSE")
    custodian = User.objects.create_user("custodian.test", first_name="Nadia", last_name="Akhtar")
    state = AccessState.objects.create(user=custodian)
    role = Role.objects.create(name="Custodian", network_read=True)
    state.roles.add(role)
    officer = Officer.objects.create(
        code="T-001", name="Nadia Akhtar", designation="Custodian", account=custodian
    )
    Posting.objects.create(unit=wh, officer=officer, duty="custody", unit_label="Test Warehouse")

    client = Client()
    client.force_login(custodian)
    assert client.get("/roles/").status_code == 403

    client.force_login(admin)
    res = client.get("/roles/")
    assert res.status_code == 200
    body = res.content.decode()
    assert "Presentation walkthrough by role" in body
    assert "custodian.test" in body
    assert "Test Warehouse (WH-TEST" in body
    assert "Warehouse Custodian" in body
    assert "Receive dispatched packages on /custody/" in body
