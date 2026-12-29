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


def collector(django_user_model):
    from accounts.models import AccessState

    user = django_user_model.objects.create_user("review.collector")
    role = Role.objects.create(name="Oversight", network_read=True, case_read=True, shift_read=True)
    AccessState.objects.get_or_create(user=user)[0].roles.add(role)
    client = Client()
    client.force_login(user)
    return client, role


def test_command_values_and_scope(group, django_user_model):
    from cases.models import Vehicle

    client, role = collector(django_user_model)
    path = "/cases/command/"
    source = group["003"]
    case = create(source, route="field")
    for value in ("1200.25", "99.75"):
        assert add(source, case, "goods/", **item(value=value)).status_code == 302
    for number, (status, value) in enumerate(
        [("Recorded only", 5000), ("Seized", 400), ("Detained", 700), ("Seized", None)]
    ):
        Vehicle.objects.create(case=case, status=status, value=value, registration=f"RG-{number}")
    Case.objects.filter(pk=case.pk).update(submitted=timezone.now())
    hidden = create(source, serial="hidden")
    Case.objects.filter(pk=hidden.pk).update(restricted=True, submitted=timezone.now())
    create(source, serial="pending")
    assert client.get(path).context["total"].count == 0
    case.station.code = "INDUS26-6-A"
    case.station.save(update_fields=["code"])
    result = client.get(path)
    assert result.status_code == 200
    data = result.context
    assert data["extra_station_count"] == 2
    assert list(data["form"].fields["station"].queryset.values_list("code", flat=True)) == [
        "INDUS26-6-A"
    ]
    total = data["total"]
    assert (
        total.count == 1 and total.goods == 1300 and total.transport == 1100 and total.total == 2400
    )
    control = client.get(path, {"view": "control", "station": case.station_id})
    corridor = control.context["corridor"]
    assert len(corridor) == len({ref["code"] for ref in corridor}) == 25
    linked = [ref for ref in corridor if ref["station"]]
    assert len(linked) == 1 and linked[0]["station"].totals.count == 1
    statement = control.context["statement"]
    assert len(statement) == 25 and case.code in str(statement)
    assert hidden.code not in str(statement)
    assert sum(site["lines"][0][1] == "No linked return in selection" for site in statement) == 24
    csv_statement = client.get(path, {"export": "statement-csv"})
    assert (
        case.code.encode() in csv_statement.content
        and hidden.code.encode() not in csv_statement.content
    )
    assert all(site["name"].encode() in csv_statement.content for site in statement)
    assert client.get(path, {"export": "statement-pdf"}).content.startswith(b"%PDF")
    assert control.status_code == 200
    (station,) = control.context["stations"]
    assert station.leading_category == "General merchandise"
    assert station.totals.count == 1 and station.totals.goods == 1300
    assert station.totals.transport == 1100 and hidden.code.encode() not in control.content
    assert total.amounts["Seized"] == 400 and total.missing == 1
    assert len(data["categories"]) == 1 and data["categories"][0][2] == 1
    assert data["stages"]["submitted"] == 1 and data["stages"]["draft"] == 1
    assert client.get(path, {"stage": "all"}).context["total"].count == 2
    assert not client.get(path, {"kind": "seizure"}).context["total"].count
    csv = client.get(path, {"export": "csv"}).content
    assert (
        csv.startswith(b"\xef\xbb\xbf")
        and b"1300.00" in csv
        and b"700.00" in csv
        and b"400.00" in csv
        and hidden.code.encode() not in csv
    )
    assert client.get(path, {"export": "pdf"}).content.startswith(b"%PDF")
    assert source.get(path).status_code == 403
    role.shift_read = False
    role.save()
    for mode in ("", "pdf", "csv"):
        assert client.get(path, {"export": mode}).status_code == 403


def test_command_duty_and_filters(group, django_user_model):
    from datetime import date

    from cases.command import period, safe

    client, _ = collector(django_user_model)
    path = "/cases/command/"
    case = create(group["003"])
    case.station.code = "INDUS26-6-A"
    case.station.save(update_fields=["code"])
    shift = Shift.objects.get(
        station=case.station, day=local_day() - timedelta(days=1), name="Night"
    )
    Case.objects.filter(pk=case.pk).update(
        occurred=shift.end - timedelta(minutes=1), submitted=timezone.now()
    )
    Report.objects.create(shift=shift, author=case.operator, version=1, zero=True)
    params = {"period": "yesterday", "shift": "Night", "station": case.station_id}
    output = client.get(path, params).context
    assert output["total"].count == output["differences"] == 1
    assert client.get(path, params | {"kind": "detention"}).context["differences"] == 0
    Case.objects.filter(pk=case.pk).update(occurred=shift.end)
    assert client.get(path, params).context["zeros"] == 1
    assert client.get(path, {"period": "today", "shift": "Morning"}).context["total"].count == 1
    assert (
        client.get(
            path, {"period": "custom", "first": "2026-01-05", "last": "2026-01-01"}
        ).status_code
        == 400
    )
    assert client.get(path, {"station": "abc"}).status_code == 400
    assert period("fy", date(2026, 6, 30))[0] == date(2025, 7, 1)
    assert period("quarter", date(2026, 8, 12))[0] == date(2026, 7, 1)
    assert safe("  =SUM(A1)").startswith("'")


def test_independent_verification_and_conversion(group):
    mis, officer = group["004"], group["003"]
    case = create(mis)
    case.submitted = timezone.now()
    case.save()
    assert add(mis, case, "decisions/?action=verify", reason="Checked").status_code == 403
    assert add(officer, case, "decisions/?action=return", reason="Clarify count").status_code == 302
    assert case.workflow_status == "Clarification requested"
    assert (
        add(officer, case, "decisions/?action=verify", reason="Checked papers").status_code == 302
    )
    assert case.workflow_status == "Verified"
    assert add(officer, case, "decisions/?action=verify", reason="Again").status_code == 403
    assert group["010"].get(url(case, "decisions/")).status_code == 404


def test_papers_correction_and_line_outcomes(group):
    mis, officer, dc = group["004"], group["003"], group["002"]
    case = create(mis)

    def decide(client, action, **values):
        return add(client, case, f"decisions/?action={action}", reason="Reviewed papers", **values)

    for _ in range(2):
        assert add(mis, case, "goods/", **item()).status_code == 302
        assert mis.post(url(case, "papers/prepare/"), {"kind": "inventory"}).status_code == 302
    assert list(
        case.files.filter(kind="draft").order_by("pk").values_list("version", flat=True)
    ) == [1, 2]
    assert mis.get(url(case, "papers/")).status_code == 200
    ids = {}
    for kind in ("proof", "notice", "owner", "memo"):
        assert add(mis, case, "files/", **upload(kind=kind)).status_code == 302
        ids[kind] = case.files.get(kind=kind).pk
    case.submitted = timezone.now()
    case.save()
    assert decide(officer, "verify").status_code == 302
    for value in ("North gate", "South gate"):
        assert (
            decide(mis, "request", field="place", after=value, document=ids["memo"]).status_code
            == 302
        )
    first, second = case.decisions.filter(action="request").order_by("pk")
    assert decide(dc, "approve", proposal=first.pk).status_code == 302
    assert decide(dc, "approve", proposal=second.pk).status_code == 200
    assert decide(dc, "reject", proposal=second.pk).status_code == 302
    case.refresh_from_db()
    assert case.place == "North gate"
    assert b"?action=request" in mis.get(url(case)).content
    assert (
        decide(
            mis,
            "request",
            field="evidence",
            after="Memo filed against the wrong entry",
            document=ids["memo"],
        ).status_code
        == 302
    )
    correction = case.decisions.get(field="evidence")
    assert decide(dc, "approve", proposal=correction.pk).status_code == 302
    assert b"Memo filed against the wrong entry" in mis.get(url(case, "files/")).content
    values = dict(
        item=case.goods.first().pk,
        document=ids["proof"],
        authority=ids["notice"],
        claimant=ids["owner"],
    )
    assert decide(officer, "release", **values).status_code == 302
    assert decide(officer, "release", **values).status_code == 200
    assert decide(officer, "convert", document=ids["notice"]).status_code == 302
    assert decide(officer, "convert", document=ids["notice"]).status_code == 403
    history = mis.get(url(case, "history/"))
    assert history.status_code == 200
    assert b"North gate" in history.content
    assert f"Returned line G{values['item']}".encode() in history.content
    assert case.workflow_status == "Converted to seizure"
    outcomes_page = mis.get(url(case, "decisions/"))
    assert outcomes_page.status_code == 200
    assert b"Stage 4 of 4" in outcomes_page.content
    assert b"1 seized" in outcomes_page.content
    assert b"1 returned" in outcomes_page.content
    assert b"Converted to seizure" in outcomes_page.content


def test_case_progress_stages_and_register_filters(group):
    from cases.services import case_progress

    mis, officer = group["004"], group["003"]
    case = create(mis)
    assert add(mis, case, "files/", **upload(kind="memo")).status_code == 302

    draft_progress = case_progress(case)
    assert draft_progress["meter_percent"] == 50
    assert draft_progress["stages"][0]["state"] == "current"
    assert b"Add inventory line" in mis.get(url(case, "goods/")).content
    assert b"Step 1/4" in mis.get("/cases/", {"status": "draft"}).content

    assert add(mis, case, "people/", role="Owner", name="Owner A").status_code == 302
    assert add(mis, case, "goods/", **item()).status_code == 302
    case.refresh_from_db()
    ready_progress = case_progress(case)
    assert ready_progress["ready_to_submit"] is True
    assert ready_progress["meter_percent"] == 100

    assert add(mis, case, "", action="submit").status_code == 302
    assert b"Awaiting officer verification" in mis.get("/cases/", {"status": "submitted"}).content

    assert add(officer, case, "decisions/?action=return", reason="Clarify").status_code == 302
    assert b"Clarification requested" in mis.get("/cases/", {"status": "clarification"}).content
    assert b"Stage 2 of 4" in mis.get(url(case)).content

    assert add(officer, case, "decisions/?action=verify", reason="Verified").status_code == 302
    assert b"Verified" in mis.get("/cases/", {"status": "verified"}).content
    page = mis.get(url(case)).content
    assert b"Stage 3 of 4" in page
    assert b"Record seizure or return" in page
    assert b"Ready for packaging" not in page


@pytest.mark.parametrize("route", ["field", "paper"])
def test_entering_officer_acknowledges_locked_case(group, route):
    mis, officer = group["004"], group["003"]
    case = create(officer, code="004", route=route)
    assert case.officer.code == "SIM-003"
    assert add(officer, case, "goods/", **item()).status_code == 302
    assert add(officer, case, "people/", role="Owner", name="Owner A").status_code == 302
    if route == "paper":
        assert add(officer, case, "files/", **upload(kind="memo")).status_code == 302
    assert add(officer, case, "", action="submit").status_code == 302
    endpoint = "decisions/?action=acknowledge"
    assert add(mis, case, endpoint, reason="Checked").status_code == 403
    assert add(officer, case, "decisions/?action=verify", reason="Checked").status_code == 403
    assert add(officer, case, endpoint, reason="I confirm this intake").status_code == 302
    assert add(officer, case, endpoint, reason="Repeat").status_code == 403
    assert case.workflow_status == "Acknowledged by entering officer"
    assert b"Acknowledged by entering officer" in officer.get(url(case)).content
    assert case in officer.get("/cases/", {"status": "acknowledged"}).context["page"]
    assert add(officer, case, "files/", **upload(kind="notice")).status_code == 302
    assert (
        add(
            officer,
            case,
            "decisions/?action=convert",
            reason="Reviewed notice",
            document=case.files.get(kind="notice").pk,
        ).status_code
        == 302
    )
    assert case.workflow_status == "Converted to seizure"


def test_pkr_and_millions_form_conversion(group):
    from decimal import Decimal

    from cases.services import case_progress

    mis = group["004"]
    case = create(mis)
    assert add(mis, case, "people/", role="Driver", name="Mehmood Baloch").status_code == 302
    driver = case.parties.get(role="Driver")
    tanker_resp = add(
        mis,
        case,
        "vehicles/",
        registration="TTA-007",
        make="HTV, Oil Tanker · Hino (Model 2008)",
        chassis="AK1JRKA-89892",
        owner="Claimant",
        driver=driver.pk,
        condition="Intact",
        location="Moachko Check Post",
        status="Detained",
        basis="Detention Report · Misused auction documents",
        value_scale="million",
        value="8.00",
    )
    assert tanker_resp.status_code == 302
    tanker = case.vehicles.get(registration="TTA-007")
    assert tanker.value == Decimal("8000000.00")

    petrol_resp = add(
        mis,
        case,
        "goods/",
        **item(
            description="Iranian Petrol",
            quantity="13500",
            unit=Lookup.objects.get(code="L").pk,
            packages=1,
            vehicle=tanker.pk,
            value_scale="million",
            value="4.12",
        ),
    )
    assert petrol_resp.status_code == 302
    petrol = case.goods.get(description="Iranian Petrol")
    assert petrol.value == Decimal("4120000.00")

    bad = add(mis, case, "goods/", **item(value_scale="pkr", value="120.555"))
    assert bad.status_code == 200 and b"no more than 2 decimal places" in bad.content

    frac = add(
        mis,
        case,
        "goods/",
        **item(
            description="Dip-adjusted sample",
            quantity="13500",
            unit=Lookup.objects.get(code="L").pk,
            value_scale="million",
            value="4.1175",
        ),
    )
    assert frac.status_code == 302
    assert case.goods.get(description="Dip-adjusted sample").value == Decimal("4117500.00")

    summary = case_progress(case)["totals"]
    assert summary["goods"] == Decimal("8237500.00")
    assert summary["vehicles"] == Decimal("8000000.00")
    assert summary["combined"] == Decimal("16237500.00")
    overview = mis.get(url(case)).content
    assert b"Rs. 16.24 million" in overview


def test_structured_detention_form_fields(group):
    from decimal import Decimal

    mis = group["004"]
    reported = (timezone.now() - timedelta(minutes=20)).astimezone(ZONE).strftime("%Y-%m-%dT%H:%M")
    future = (timezone.now() + timedelta(hours=2)).astimezone(ZONE).strftime("%Y-%m-%dT%H:%M")
    bad_intake = mis.post("/cases/new/", fields(reported_at=future, serial="MCK-BAD"))
    assert bad_intake.status_code == 200 and b"not a future event" in bad_intake.content

    case = create(
        mis,
        serial="MCK-001",
        subject="Detention of Oil Tanker TTA-007",
        reported_at=reported,
        findings="Engine number mismatch on auction papers.",
        statement="Admitted using the same plate on two vehicles.",
    )
    assert case.subject == "Detention of Oil Tanker TTA-007"
    assert case.findings == "Engine number mismatch on auction papers."
    assert case.statement == "Admitted using the same plate on two vehicles."

    bad_cnic = add(mis, case, "people/", role="Driver", name="Mehmood Baloch", cnic="12345")
    assert bad_cnic.status_code == 200 and b"13-digit CNIC" in bad_cnic.content

    driver_resp = add(
        mis,
        case,
        "people/",
        role="Driver",
        name="Mehmood Baloch",
        father_name="Muhammad Ali",
        cnic="4230199301947",
    )
    assert driver_resp.status_code == 302
    driver = case.parties.get(role="Driver")
    assert driver.father_name == "Muhammad Ali"
    assert driver.cnic == "42301-9930194-7"

    for role, name in (
        ("Carrier", "Ali Asghar"),
        ("Seizing officer", "SI Mushtaq"),
        ("Seizing officer", "MIS Saqibullah"),
        ("Sepoy", "Karim Dinno"),
    ):
        assert add(mis, case, "people/", role=role, name=name).status_code == 302

    auto_resp = add(
        mis,
        case,
        "goods/",
        **item(
            description="Iranian Petrol",
            quantity="13500",
            unit=Lookup.objects.get(code="L").pk,
            unit_rate="305",
            provisional_measurement="on",
        ),
    )
    assert auto_resp.status_code == 302
    petrol = case.goods.get(description="Iranian Petrol")
    assert petrol.unit_rate == Decimal("305.00")
    assert petrol.value == Decimal("4117500.00")
    assert petrol.provisional_measurement is True

    overview = mis.get(url(case)).content
    assert b"Detention of Oil Tanker TTA-007" in overview
    assert b"Engine number mismatch" in overview
    assert b"Admitted using the same plate" in overview
    people_page = mis.get(url(case, "people/")).content
    assert b"S/o Muhammad Ali" in people_page and b"42301-9930194-7" in people_page
    goods_page = mis.get(url(case, "goods/")).content
    assert b"Subject to final measurement" in goods_page and b"PKR 305.00 / litres" in goods_page


def test_deactivate_sandbox_stations_command(group):
    from django.core.management import call_command

    from organization.models import Unit

    codes = ("SIM-DES1", "SIM-MES1", "SIM-DES2")
    active = Unit.objects.filter(code__in=codes, active=True)
    assert active.count() == 3
    call_command("deactivate_sandbox_stations")
    assert active.count() == 3
    call_command("deactivate_sandbox_stations", "--apply")
    assert not active.exists()
    assert Unit.objects.filter(code__in=codes).count() == 3


def test_custom_stations_default_to_reporting_layer(group, django_user_model):
    client, _ = collector(django_user_model)
    source = group["003"]
    case = create(source, route="field")
    Case.objects.filter(pk=case.pk).update(submitted=timezone.now())
    case.station.code = "DES-MCK"
    case.station.name = "Moachko Check Post"
    case.station.save(update_fields=["code", "name"])

    default = client.get("/cases/command/")
    assert default.status_code == 200
    assert default.context["reporting_layer"] is True
    assert default.context["total"].count == 1
    assert "Moachko Check Post" in [row["name"] for row in default.context["statement"]]

    corridor = client.get("/cases/command/", {"map_layer": "corridor"})
    assert corridor.status_code == 200
    assert corridor.context["reporting_layer"] is False
    assert len(corridor.context["corridor"]) == 25
    assert corridor.context["total"].count == 0
