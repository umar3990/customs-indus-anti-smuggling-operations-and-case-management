from datetime import timedelta
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.utils import timezone
from PIL import Image

from accounts.models import Role
from cases.demo import seed
from cases.models import Case, Evidence, Record
from organization.demo import seed as directory
from organization.models import Lookup, Officer
from shifts.demo import seed as calendar
from shifts.models import Report, Shift
from shifts.services import ZONE, local_day

pytestmark = pytest.mark.django_db


@pytest.fixture
def group(settings, django_user_model):
    settings.APP_ENV = "local"
    directory(local=True)
    calendar(local=True)
    seed(local=True)
    seed(local=True)
    result = {}
    for number in ("002", "003", "004", "005", "010"):
        officer = Officer.objects.get(code="SIM-" + number)
        officer.account = django_user_model.objects.create_user("agent" + number)
        officer.save()
        client = Client()
        client.force_login(officer.account)
        result[number] = client
    return result


def fields(code="003", **kw):
    values = dict(
        officer=Officer.objects.get(code="SIM-" + code).pk,
        preparer="Fictional preparer",
        place="Test gate",
        authority="Example 1",
        grounds="Training scenario",
        route="paper",
        kind="detention",
        serial="0001",
        occurred=(timezone.now() - timedelta(hours=1)).astimezone(ZONE).strftime("%Y-%m-%dT%H:%M"),
    )
    return values | kw


def create(client, **kw):
    response = client.post("/cases/new/", fields(**kw))
    assert response.status_code == 302, response.context["form"].errors
    return Case.objects.latest("pk")


def url(case, tab=""):
    return f"/cases/{case.reference}/" + tab


def add(client, case, tab, **kw):
    case.refresh_from_db()
    result = client.post(url(case, tab), dict(revision=case.revision, **kw))
    return result


def item(**kw):
    return (
        dict(
            category=Lookup.objects.get(kind="goods", code="GENERAL").pk,
            description="Cotton sample",
            quantity="1.25",
            unit=Lookup.objects.get(code="KG").pk,
            packages=2,
            quality="A",
            condition="Sealed",
            weight="1.2",
        )
        | kw
    )


def upload(color="red", **kw):
    stream = BytesIO()
    Image.new("RGB", (8, 8), color).save(stream, "PNG")
    return (
        dict(
            kind="memo",
            description="Sample copy",
            source="Test source",
            attachment=SimpleUploadedFile(
                "record.png", stream.getvalue(), content_type="image/png"
            ),
        )
        | kw
    )


def test_scope_and_duplicates(group, django_user_model):
    mis = group["004"]
    first = create(mis)
    assert b"Repeated station serial" in mis.post("/cases/new/", fields()).content
    other = create(group["010"], code="010")
    assert first.reference != other.reference
    assert group["002"].get(url(other)).status_code == 404
    assert mis.get(url(other)).status_code == 404
    assert mis.get("/cases/", {"q": first.code}).context["page"].paginator.count == 1
    assert not mis.get("/cases/", {"q": other.code}).context["page"].paginator.count
    assert mis.post("/cases/new/", fields(route="field", serial="")).status_code == 200
    supervisor = django_user_model.objects.create_superuser("manager")
    session = Client()
    session.force_login(supervisor)
    assert session.get("/cases/").status_code == 403
    clearance = Role.objects.create(name="Special", case_restricted=True)
    first.operator.accessstate.roles.add(clearance)
    secret = create(mis, serial="0002", restricted="on")
    assert group["003"].get(url(secret)).status_code == 404
    assert group["003"].get("/cases/").context["page"].paginator.count == 1


def test_mis_paper_evidence(group):
    mis = group["004"]
    case = create(mis)
    assert case.officer.account != case.operator and case.occurred < case.entered
    assert add(mis, case, "people/", role="Owner", name="Example").status_code == 302
    assert add(mis, case, "goods/", **item(quantity="0")).status_code == 200
    assert add(mis, case, "goods/", **item()).status_code == 302
    assert add(mis, case, "", action="submit").status_code == 200
    assert (
        add(
            mis, case, "files/", **upload(attachment=SimpleUploadedFile("fake.pdf", b"bad"))
        ).status_code
        == 200
    )
    assert add(mis, case, "files/", **upload()).status_code == 302
    assert add(mis, case, "", action="submit").status_code == 302
    assert add(mis, case, "goods/", **item()).status_code == 403
    original = case.files.get()
    link = url(case, f"files/{original.pk}/")
    assert group["010"].get(link).status_code == 404
    assert mis.get(link).content == bytes(original.content)
    assert case.events.filter(action__contains="downloaded").exists()
    assert add(mis, case, "files/", **upload("blue", previous=original.pk)).status_code == 302
    assert case.files.get(version=2).previous == original
    assert mis.get(link).content == bytes(original.content)
    Evidence.objects.filter(pk=original.pk).update(content=b"damaged")
    assert mis.get(link).status_code == 409


def test_direct_seizure_and_documents(group):
    agent = group["003"]
    case = create(agent, route="field", kind="seizure", serial="")
    assert case.operator == case.officer.account
    for tab in ("", "people/", "vehicles/", "goods/", "files/", "records/", "papers/", "history/"):
        assert agent.get(url(case, tab)).status_code == 200
    assert add(agent, case, "people/", role="Driver", name="Driver A").status_code == 302
    vehicle = dict(
        registration="TEST1",
        make="Van",
        owner="Owner A",
        driver=case.parties.get().pk,
        condition="Good",
        location="Bay",
        status="Recorded only",
    )
    assert add(agent, case, "vehicles/", **vehicle).status_code == 302
    van = case.vehicles.get()
    assert add(agent, case, "goods/", **item(vehicle=van.pk)).status_code == 302
    assert (
        add(
            agent,
            case,
            f"vehicles/?edit={van.pk}",
            **(vehicle | dict(status="Seized", basis="Order 1")),
        ).status_code
        == 302
    )
    van.refresh_from_db()
    assert van.status == "Seized" and case.goods.get().condition == "Sealed"
    assert add(agent, case, "", action="submit").status_code == 302
    assert Case.objects.count() == 1 and not Case.objects.filter(kind="detention").exists()
    for kind in ("memo", "grounds", "inventory", "receipt", "index", "memo"):
        doc = agent.post(url(case, "papers/prepare/"), {"kind": kind}, follow=True)
        assert doc.content.startswith(b"%PDF")
    assert case.files.filter(kind="draft", version=2).count() == 1 and not Record.objects.exists()
    assert add(agent, case, "files/", **upload()).status_code == 302
    memo = case.files.get(kind="memo")
    record = dict(
        document=memo.pk,
        person="Owner",
        officer="SI",
        method="In person",
        notes="Observed",
        happened=timezone.localtime(timezone=ZONE).strftime("%Y-%m-%dT%H:%M"),
    )
    assert add(agent, case, "records/", category="Consent given", **record).status_code == 200
    assert add(agent, case, "records/", category="Receipt refused", **record).status_code == 302
    assert (
        add(agent, case, "records/", category="Delivered", proof=memo.pk, **record).status_code
        == 302
    )
    assert add(agent, case, "records/", category="Evidence reviewed", **record).status_code == 302
    assert not case.records.filter(category="Consent given").exists()


def test_overnight(group):
    agent = group["003"]
    day = local_day() - timedelta(days=1)
    shift = Shift.objects.get(day=day, name="Night", station__code="SIM-DES1")
    case = create(
        agent,
        occurred=(shift.start + timedelta(hours=2)).astimezone(ZONE).strftime("%Y-%m-%dT%H:%M"),
    )
    assert add(agent, case, "files/", **upload()).status_code == 302
    assert add(agent, case, "goods/", **item()).status_code == 302
    assert add(agent, case, "people/", role="Witness", officer=case.officer_id).status_code == 302
    person = case.parties.get()
    case.officer.name = "Changed"
    case.officer.save()
    person.refresh_from_db()
    assert "Changed" not in person.name
    assert add(agent, case, "", action="submit").status_code == 302
    Case.objects.filter(pk=case.pk).update(entered=shift.end + timedelta(minutes=10))
    Report.objects.create(
        shift=shift, author=case.operator, version=1, cases=1, detentions=1, seizures=0
    )
    boundary = create(agent, serial="0003")
    Case.objects.filter(pk=boundary.pk).update(occurred=shift.end, submitted=shift.end)
    create(agent, serial="0004", occurred=shift.start.astimezone(ZONE).strftime("%Y-%m-%dT%H:%M"))
    response = agent.get("/cases/reconcile/", {"day": day})
    target = next(row for row in response.context["page"] if row.pk == shift.pk)
    assert target.match and target.intake["total"] == target.intake["late"] == 1


def test_personal_search_and_item_files(group):
    field = group["003"]
    case = create(field, personal_search="on", route="field", serial="")
    assert add(field, case, "goods/", **item()).status_code == 302
    line = case.goods.get()
    assert add(field, case, "files/", **upload(kind="photo", item=line.pk)).status_code == 302
    photo = case.files.get()
    assert (
        add(
            field, case, "files/", **upload("blue", kind="photo", item=line.pk, previous=photo.pk)
        ).status_code
        == 302
    )
    assert photo.successor.item_id == line.pk
    assert add(field, case, "files/", **upload(kind="owner", item=line.pk)).status_code == 302
    assert add(field, case, "people/", role="Witness", name="Example one").status_code == 302
    assert add(field, case, "", action="submit").status_code == 200
    assert add(field, case, "people/", role="Witness", name="Example two").status_code == 302
    assert add(field, case, "", action="submit").status_code == 200
    assert add(field, case, "files/", **upload(kind="list")).status_code == 302
    assert add(field, case, "", action="submit").status_code == 302
    second = create(field, serial="004")
    assert add(field, second, "files/", **upload(kind="owner", item=line.pk)).status_code == 200
    assert not second.files.exists()


def test_pdfs_and_access_history(group):
    from weasyprint import HTML

    from accounts.models import Event

    field = group["003"]
    case = create(field)
    pdf = HTML(string="<p>Fictional signed scan</p>").write_pdf()
    form = upload(attachment=SimpleUploadedFile("signed.pdf", pdf, content_type="application/pdf"))
    assert add(field, case, "files/", **form).status_code == 302
    file = case.files.get()
    path = url(case, f"files/{file.pk}/")
    assert field.get(path).content == pdf
    assert group["010"].get(path).status_code == 404
    assert Event.objects.filter(denied=True, action="Case resource unavailable").exists()
    assert field.post(url(case, "papers/prepare/"), {"kind": "grounds"}).status_code == 302
    assert case.files.count() == 1
