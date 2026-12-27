from pathlib import Path

from django.contrib.staticfiles import finders
from django.core.exceptions import ValidationError
from django.template.loader import render_to_string
from weasyprint import HTML
from weasyprint.urls import URLFetcherResponse

from accounts.models import record

from .files import store
from .models import Case, Event, Evidence

PAPERS = {
    "memo": "Operation memo",
    "inventory": "Inventory and witness list",
    "grounds": "Written grounds of seizure",
    "receipt": "Service and acknowledgement sheet",
    "index": "Evidence index",
}


def visible(access):
    rows = Case.objects.select_related("station", "operator")
    if not access.case_clearance:
        rows = rows.filter(restricted=False)
    if access.case_reader:
        return rows
    if access.intake:
        return rows.filter(station_id=access.posting.unit_id)
    if access.posting and access.posting.duty == "dc":
        return rows.filter(region_id=access.posting.unit_id)
    return rows.none()


def local(case, access):
    return access.intake and access.posting.unit_id == case.station_id


def officer_label(officer):
    return f"{officer.code} · {officer.name} · {officer.designation}"


def log(case, user, action):
    event = Event.objects.create(case=case, actor=user, action=action)
    record(
        user,
        "Restricted file activity" if case.restricted else action,
        "" if case.restricted else "Case " + case.code,
    )
    return event


def outstanding(case):
    missing = []
    files = case.files.values_list("kind", flat=True)
    if case.route == "paper" and "memo" not in files:
        missing.append("Attach the signed paper memo as a photo or PDF.")
    if not case.goods.exists():
        missing.append("Enter at least one inventory line.")
    if not case.parties.exists():
        missing.append("Record the involved parties or describe an unidentified person.")
    if case.personal_search:
        people = {p.officer_id or p.name.casefold() for p in case.parties.filter(role="Witness")}
        if len(people) < 2:
            missing.append("Record two distinct search witnesses.")
        if "list" not in files:
            missing.append("Attach the inventory signed by search witnesses.")
    return missing


def packet(case, kind, user):
    if kind not in PAPERS or (kind == "grounds" and case.kind != "seizure"):
        raise ValidationError("Choose a paper applicable to this operation.")
    previous = (
        case.files.filter(kind="draft", description=PAPERS[kind]).order_by("-version").first()
    )
    file = Evidence(
        case=case,
        kind="draft",
        description=PAPERS[kind],
        source="Intake workspace",
        previous=previous,
        version=previous.version + 1 if previous else 1,
    )
    html = render_to_string(
        "case_paper.html",
        dict(
            case=case,
            kind=kind,
            file=file,
            user=user,
            files=case.files.exclude(kind="draft").defer("content").order_by("pk"),
        ),
    )
    data = branded_pdf(html)
    store(file, data, "application/pdf", user)
    log(case, user, f"Prepared {kind} E{file.pk} v{file.version}")
    return file


def branded_pdf(html):
    images = {
        f"indus:{name}": Path(finders.find(name + ".png")).read_bytes()
        for name in ("customs", "fbr")
    }

    def local_emblem(url):
        return URLFetcherResponse(url, images[url], {"Content-Type": "image/png"})

    return HTML(string=html, url_fetcher=local_emblem).write_pdf(dpi=220)
