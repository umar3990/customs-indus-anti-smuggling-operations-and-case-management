import os
from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.db.migrations.recorder import MigrationRecorder
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import Event, Role
from cases.models import Case, Evidence
from organization.models import Officer, Unit

pytestmark = pytest.mark.django_db(transaction=True)


def test_presentation_round_trip(client, django_user_model, settings):
    settings.APP_ENV = "demo"
    url = reverse("presentation-snapshot")
    admin = django_user_model.objects.create_superuser("presenter")
    other = django_user_model.objects.create_user("reader")
    reader = Client()
    reader.force_login(other)
    role = Role.objects.create(name="Presentation reader", case_read=True)
    other.accessstate.roles.add(role)
    assert reader.post(url, {"action": "download"}).status_code == 403
    client.force_login(admin)
    assert url.encode() in client.get("/").content
    assert url.encode() in client.get("/admin/").content
    assert url.encode() in client.get(reverse("presentation-setup")).content
    assert b"<dialog" not in Client().get(reverse("login")).content
    case = Case.objects.create(
        station=Unit.objects.create(code="TEST", name="Test station"),
        officer=Officer.objects.create(code="TEST", name="Example"),
        operator=admin,
        occurred=timezone.now(),
        place="Saved stage",
    )
    content = os.urandom(600000)
    evidence = Evidence.objects.create(
        case=case, kind="memo", uploader=admin, size=len(content), content=content
    )
    response = client.post(url, {"action": "download"})
    data = b"".join(response.streaming_content)
    assert "attachment" in response["Content-Disposition"]
    assert content[:100] not in data

    def send(action, blob=data, **fields):
        return client.post(
            url,
            {"action": action, "snapshot": SimpleUploadedFile("demo.snapshot", blob), **fields},
            HTTP_ACCEPT="application/json",
        )

    for _ in range(2):
        Case.objects.filter(pk=case.pk).update(place="Practice")
        other.accessstate.roles.clear()
        Evidence.objects.filter(pk=evidence.pk).delete()
        practice_role = Role.objects.create(name="Practice only")
        assert send("review", data[:-4]).status_code == 400
        assert send("review", data[:-1] + bytes([data[-1] ^ 1])).status_code == 400
        assert send("restore", token="invalid").status_code == 400
        with override_settings(APP_ENV="local"):
            assert send("review").status_code == 400
        migration = MigrationRecorder.Migration.objects.create(app="test", name="changed_schema")
        assert send("review").status_code == 400
        migration.delete()
        assert Role.objects.filter(pk=practice_role.pk).exists()
        reviewed = send("review").json()
        assert reviewed["cases"] == 1
        with patch("config.snapshots.record", side_effect=IntegrityError("Simulated late failure")):
            assert send("restore", token=reviewed["token"]).status_code == 400
        assert Case.objects.get(pk=case.pk).place == "Practice"
        assert Role.objects.filter(pk=practice_role.pk).exists()
        assert send("restore", token=reviewed["token"]).status_code == 302
        assert client.get(url).status_code == reader.get("/").status_code == 302
        client.force_login(admin)
        case.refresh_from_db()
        assert case.place == "Saved stage"
        assert bytes(Evidence.objects.get(pk=evidence.pk).content) == content
        assert other.accessstate.roles.filter(pk=role.pk).exists()
        assert not Role.objects.filter(name="Practice only").exists()
        assert Event.objects.filter(
            actor="presenter", action="Restored presentation snapshot"
        ).exists()
    settings.APP_ENV = "production"
    assert client.get(url).status_code == 403
    assert url.encode() not in client.get("/").content
