from shutil import copytree

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client

from organization.models import Lookup, ReferencePack, Tariff, Unit, UnitRevision
from organization.references import SAMPLE, stage
from tools.reference_pack import ROOT

pytestmark = pytest.mark.django_db


@pytest.fixture
def manager(client, django_user_model):
    user = django_user_model.objects.create_superuser("manager")
    client.force_login(user)
    return user


def test_stage(manager, client, tmp_path):
    call_command("stage_references")
    call_command("stage_references")
    assert not ReferencePack.objects.exists()
    first = stage(commit=True)
    assert first["writes"] == 43
    assert stage(commit=True)["writes"] == 0
    assert not Unit.objects.exists()
    pack = ReferencePack.objects.get()
    assert pack.entries.filter(conflict=True, data__kind="MIXED").count() == 2
    mixed = pack.entries.filter(data__kind="MIXED").first()
    base = "/organization/references/"
    assert client.post(f"{base}{mixed.pk}/", {"decision": "retained"}).status_code == 404
    assert client.post(f"{base}{mixed.pk}/", {"decision": "flagged"}).status_code == 302
    folder = copytree(ROOT, tmp_path / "ref")
    file = folder / "station_mentions.csv"
    lines = file.read_text().replace("Hub Moachko", "Updated reference").splitlines()
    file.write_text("\n".join(lines[:-1]))
    result = stage(commit=True, folder=folder)
    assert result["changed"] == result["missing"] == 1
    latest = ReferencePack.objects.latest("pk")
    assert latest.previous == pack and latest.entries.get(key=mixed.key).reviewer == manager
    page = client.get(base + "?filter=changed")
    assert b"Hub Moachko" in page.content and b"Updated reference" in page.content
    file.write_text("")
    with pytest.raises(ValueError):
        stage(commit=True, folder=folder)
    assert ReferencePack.objects.count() == 2


def test_revisions(manager, client, django_user_model):
    station = Unit.objects.create(code="SIM-HQ", kind="HQ", name="Original")
    peer = Client()
    peer.force_login(django_user_model.objects.create_user("reader"))
    base = "/organization/revisions/"
    for path in ("references", "revisions", "lookups", "tariff"):
        assert peer.get(f"/organization/{path}/").status_code == 403
    peer.force_login(django_user_model.objects.create_superuser("reviewer"))

    def propose():
        assert (
            client.post(
                base, {"unit": station.pk, "after": "Renamed", "reason": "Example"}
            ).status_code
            == 302
        )
        return f"{base}{UnitRevision.objects.latest('pk').pk}/"

    url = propose()
    client.post(url, {"action": "approve"})
    station.refresh_from_db()
    assert station.name == "Original"
    peer.post(url, {"action": "approve"})
    station.refresh_from_db()
    assert station.name == "Renamed"
    peer.post(url, {"action": "undo"})
    station.refresh_from_db()
    assert station.name == "Original" and UnitRevision.objects.get().reversed_at
    url = propose()
    station.name = "Later edit"
    station.save()
    peer.post(url, {"action": "approve"})
    station.refresh_from_db()
    assert station.name == "Later edit"
    assert client.get(base).status_code == 200


def test_lookups_tariff(manager, client):
    url = "/organization/lookups/"
    for kind in ["goods", "measure", "document"]:
        assert (
            client.post(
                url, {"kind": kind, "code": "ABC", "label": "Sample", "active": "on"}
            ).status_code
            == 302
        )
    entry = Lookup.objects.first()
    client.post(f"{url}{entry.pk}/", {"label": "Updated"})
    entry.refresh_from_db()
    assert not entry.active and entry.label == "Updated" and Lookup.objects.count() == 3

    def upload(data):
        return client.post(
            "/organization/tariff/",
            {"tariff": SimpleUploadedFile("sample.csv", data.encode())},
            follow=True,
        )

    assert b"unknown source" in upload(SAMPLE + "bad,2025-26,0101.2211,Test\n").content
    assert not Tariff.objects.exists()
    assert b"0101.2100" in upload(SAMPLE).content
    upload(SAMPLE.replace("0101.2100", "01012100"))
    assert Tariff.objects.get().code == "0101.2100"
    assert b"Conflicting" in upload(SAMPLE.replace("horses", "other")).content
    assert Tariff.objects.get().description.endswith("horses")


def test_indus_directory(manager, client, django_user_model):
    stage(commit=True)
    assert stage(commit=True)["writes"] == 0
    path = "/organization/?directory="
    stations = client.get(path + "stations")
    assert stations.context["page"].paginator.count == 25
    assert stations.content.count(b"DES / MES") == 2
    assert b"SRO2129.pdf" in stations.content
    assert client.get(path + "stations&q=Guddu").context["page"].paginator.count == 1
    offices = client.get(path + "offices")
    assert offices.context["page"].paginator.count == 2
    assert b"Custom House Multan" in offices.content and b"General Branch" in offices.content
    assert not Unit.objects.exists()
    client.force_login(django_user_model.objects.create_user("unassigned"))
    assert client.get(path + "stations").status_code == 403
