import json
import secrets

import pytest
from django.contrib.auth.hashers import make_password
from nacl.encoding import Base64Encoder
from nacl.public import PrivateKey, SealedBox

from accounts.models import Event, Role, SeedReceipt
from config.provision import provision
from config.seed_plan import BATCH, USERNAMES

pytestmark = pytest.mark.django_db


@pytest.fixture
def batch(settings):
    settings.APP_ENV = "demo"
    key = PrivateKey.generate()
    password = secrets.token_urlsafe(24)
    hashed = make_password(password)
    data = {"batch": BATCH, "hashes": dict.fromkeys(USERNAMES, hashed)}
    sealed = SealedBox(key.public_key).encrypt(json.dumps(data).encode(), encoder=Base64Encoder)
    return key.encode(Base64Encoder).decode(), sealed, password


def test_seed_and_restart(batch, django_user_model, client, capsys):
    key, sealed, password = batch
    users = django_user_model.objects
    provision(key, sealed)
    assert users.count() == 3 and SeedReceipt.objects.count() == 1
    assert users.get(username="admin").is_superuser
    for name, granted in [("demo.collector", True), ("demo.subinspector", False)]:
        user = users.get(username=name)
        assert not user.is_staff and not user.is_superuser
        role = user.accessstate.roles.get()
        assert role.audit_read == granted and role.directory_read == granted
        assert client.login(username=name, password=password)
        assert client.get("/").url == "/password/"
        client.logout()
    role.name = "Edited"
    role.save()
    users.filter(username="demo.collector").update(is_active=False)
    provision(key, sealed)
    assert users.count() == 3 and Role.objects.count() == 2
    assert Role.objects.filter(name="Edited").exists()
    assert not users.get(username="demo.collector").is_active
    log = capsys.readouterr().out + str(list(Event.objects.values()))
    assert all(value not in log for value in [password, key, user.password])


def test_conflicts(batch, django_user_model):
    users = django_user_model.objects
    users.create_superuser("other", is_active=False)
    users.create_user("DEMO.collector")
    Role.objects.create(name="Sub-Inspector (demo)", audit_read=True)
    before = list(users.values())
    provision(*batch[:2])
    assert list(users.values()) == before
    assert Role.objects.count() == 1


def test_invalid_input(batch, settings, django_user_model, capsys):
    key, sealed, password = batch
    for env in ("local", "production", "test"):
        settings.APP_ENV = env
        provision(key, sealed)
    settings.APP_ENV = "demo"
    for bad in ("", "invalid", PrivateKey.generate().encode(Base64Encoder).decode()):
        provision(bad, sealed)
    provision(key, sealed[:-8])
    assert not django_user_model.objects.exists()
    assert not Role.objects.exists() and not SeedReceipt.objects.exists()
    assert key not in capsys.readouterr().out


def test_named_directory_on_repeat_deploy(batch, django_user_model):
    from cases.demo import seed as intake
    from cases.models import Case
    from organization.demo import seed as directory
    from organization.presentation import refresh
    from shifts.demo import seed as calendar

    key, sealed, password = batch
    for _ in range(2):
        provision(key, sealed)
        directory()
        calendar()
        intake()
        refresh()
    users = django_user_model.objects
    assert users.count() == 3
    for login, old in (("ahsan.siddiqui", "demo.collector"), ("hamza.farooq", "demo.subinspector")):
        user = users.get(username=login)
        assert user.accessstate.previous_username == old
        assert user.check_password(password)
        assert user.accessstate.roles.count() == 1
    assert Case.objects.get(serial="RG/DT/0047").operator.username == "hamza.farooq"
