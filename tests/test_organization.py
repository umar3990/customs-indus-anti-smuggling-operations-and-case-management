import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from accounts.models import Event, SeedReceipt
from organization.demo import seed
from organization.models import Officer, Posting, Unit
from organization.services import assign

pytestmark = pytest.mark.django_db


@pytest.fixture
def directory(settings, django_user_model, client):
    settings.APP_ENV = "local"
    seed(local=True)
    admin = django_user_model.objects.create_superuser("test.manager")
    client.force_login(admin)
    return admin


def unit(code):
    return Unit.objects.get(code="SIM-" + code)


def officer(code):
    return Officer.objects.get(code="SIM-" + code)


def test_structure(directory, client):
    assert client.get("/").context["totals"] == dict(offices=5, stations=3, facilities=2, people=10)
    url = "/organization/units/"
    region = unit("NORTH")
    assert client.get("/organization/").status_code == 200
    edit = f"{url}{region.pk}/edit/"
    assert b"descendants" in client.post(edit, {"name": "Test", "parent": unit("SUB").pk}).content
    assert region.parent == unit("HQ")
    assert client.post(f"{url}{region.pk}/deactivate/", follow=True).context["item"].active
    for kind in ["DES", "MES", "WAREHOUSE", "PORT", "BRANCH", "OFFICE"]:
        response = client.post(
            url + "new/",
            {"name": "Fourth", "code": "NEW-" + kind, "parent": region.pk, "kind": kind},
        )
        assert response.status_code == 302
        station = Unit.objects.get(code="NEW-" + kind)
        assert (
            client.post(
                response.url + "edit/",
                {
                    "name": "Updated",
                    "parent": region.pk,
                    "location": "Fictional",
                    "contact": "Desk",
                },
            ).status_code
            == 302
        )
        assert b"Updated" in client.get(response.url).content
        client.post(response.url + "deactivate/")
        station.refresh_from_db()
        assert not station.active
        with pytest.raises(ValidationError):
            assign(officer("004"), station, "member", directory)
    assert officer("004").current.unit == unit("DES1")


def test_people_and_facilities(directory, client, django_user_model):
    account = django_user_model.objects.create_user("member")
    fields = {"code": "X1", "name": "Member", "designation": "Custodian", "account": account.pk}
    response = client.post("/organization/people/new/", fields)
    assert response.status_code == 302
    person = Officer.objects.get(code="X1")
    assert person.account == account
    assert (
        client.post(
            response.url + "post/", {"unit": unit("PORT1").pk, "duty": "custody"}
        ).status_code
        == 302
    )
    assert person.current.duty == "custody"
    client.post(f"/organization/units/{unit('PORT1').pk}/deactivate/")
    assert person.current is None and person.postings.count() == 1
    client.post(response.url + "edit/", {"name": "Changed", "designation": "Inspector"})
    person.refresh_from_db()
    assert person.name == "Changed" and not person.account
    client.post(response.url + "deactivate/")
    person.refresh_from_db()
    assert not person.active and person.postings.count() == 1


def test_csv(directory, client):
    url = "/organization/people/import/"

    def upload(code):
        data = f"employee_id,name,designation,office_code\nB-1,Sample,Inspector,SIM-DES1\nB-2,Two,Sepoy,{code}\n"
        return client.post(url, {"roster": SimpleUploadedFile("team.csv", data.encode())})

    assert b"Unknown or inactive" in upload("BAD").content
    assert not Officer.objects.filter(code="B-1").exists()
    for _ in range(2):
        token = upload("SIM-MES1").context["token"]
        assert token
        assert client.post(url, {"confirm": token}).url == "/organization/people/"
    assert Officer.objects.filter(code__startswith="B-").count() == 2
    assert Posting.objects.filter(officer__code__startswith="B-").count() == 2
    assert b"Existing record differs" in upload("SIM-DES2").content


def test_transfer_scope(directory, client, django_user_model):
    user = django_user_model.objects.create_user("field")
    person = officer("004")
    person.account = user
    person.save()
    field = Client()
    field.force_login(user)
    old, new = unit("DES1"), unit("DES2")
    assert field.get("/").context["totals"] == dict(offices=0, stations=1, facilities=0, people=5)
    page = field.get("/organization/?kind=stations&status=active").context["page"]
    assert list(page) == [old]

    def view(u):
        return field.get(f"/organization/units/{u.pk}/").status_code

    assert view(old) == 200 and view(new) == 404
    assert field.post("/organization/people/new/").status_code == 403
    with pytest.raises(ValidationError):
        assign(person, old, "lead", directory)
    assert person.current.duty == "mis"
    client.post(f"/organization/people/{person.pk}/post/", {"unit": new.pk, "duty": "mis"})
    assert view(old) == 404 and view(new) == 200
    assert b"Valley Road" in field.get("/").content
    assert b"River Gate" not in field.get(f"/organization/people/{person.pk}/").content
    assert b"River Gate" in client.get(f"/organization/people/{person.pk}/").content
    assert Event.objects.filter(action="Posting assigned", actor_id=directory.pk).exists()
    assign(person, unit("NORTH"), "dc", directory)
    assert view(old) == 200 and view(new) == 404
    client.post(f"/organization/people/{person.pk}/deactivate/")
    assert view(old) == 403 and person.current is None


def test_seeds(settings, django_user_model):
    settings.APP_ENV = "production"
    seed(local=True)
    assert not Unit.objects.exists()
    settings.APP_ENV = "demo"
    seed()
    assert not Unit.objects.exists()
    users = django_user_model.objects
    user = users.create_user("demo.subinspector")
    users.create_user("demo.collector")
    SeedReceipt.objects.create(batch="i05a-01")
    Event.objects.create(
        actor="Demo provisioning",
        action="Demo setup applied",
        target="i05a-01",
        changes={"accounts": [user.pk]},
    )
    seed()
    Unit.objects.filter(code="SIM-DES1").update(name="Edited")
    seed()
    assert unit("DES1").name == "Edited" and Unit.objects.count() == 10
    assert officer("003").account == user and not officer("001").account


def test_end_and_replace_lead(directory, client):
    lead = officer("003")
    url = f"/organization/people/{lead.pk}/end/{lead.current.pk}/"
    assert client.get(url).status_code == 405
    assert client.post(url).status_code == 302
    assert lead.current is None and lead.active
    assert client.post(url).status_code == 404
    assign(officer("004"), unit("DES1"), "lead", directory)
    assert officer("004").current.duty == "lead"
