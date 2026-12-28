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


def intake_checks(case):
    files = set(case.files.values_list("kind", flat=True))
    goods_count = case.goods.count()
    parties_count = case.parties.count()
    checks = [
        {
            "label": "Operation details",
            "detail": case.get_route_display(),
            "done": True,
            "tab": "overview",
            "tab_label": "Overview",
            "missing_message": None,
        },
        {
            "label": "Inventory lines",
            "detail": (
                f"{goods_count} line{'s' if goods_count != 1 else ''} recorded"
                if goods_count
                else "Add at least one item"
            ),
            "done": goods_count > 0,
            "tab": "goods",
            "tab_label": "Inventory",
            "missing_message": "Enter at least one inventory line.",
        },
        {
            "label": "Involved parties",
            "detail": (
                f"{parties_count} participant{'s' if parties_count != 1 else ''} recorded"
                if parties_count
                else "Owner, possessor or witness"
            ),
            "done": parties_count > 0,
            "tab": "people",
            "tab_label": "People",
            "missing_message": "Record the involved parties or describe an unidentified person.",
        },
    ]
    if case.route == "paper":
        checks.insert(
            1,
            {
                "label": "Signed paper memo",
                "detail": "Signed memo attached" if "memo" in files else "Attach photo or PDF",
                "done": "memo" in files,
                "tab": "files",
                "tab_label": "Evidence",
                "missing_message": "Attach the signed paper memo as a photo or PDF.",
            },
        )
    if case.personal_search:
        witnesses = {p.officer_id or p.name.casefold() for p in case.parties.filter(role="Witness")}
        checks.append(
            {
                "label": "Search witnesses (§158)",
                "detail": (
                    f"{len(witnesses)} distinct recorded"
                    if len(witnesses) >= 2
                    else f"{len(witnesses)} of 2 distinct witnesses"
                ),
                "done": len(witnesses) >= 2,
                "tab": "people",
                "tab_label": "People",
                "missing_message": "Record two distinct search witnesses.",
            }
        )
        checks.append(
            {
                "label": "Signed search inventory",
                "detail": "Signed list attached" if "list" in files else "Attach signed inventory",
                "done": "list" in files,
                "tab": "files",
                "tab_label": "Evidence",
                "missing_message": "Attach the inventory signed by search witnesses.",
            }
        )
    return checks


def outstanding(case):
    return [item["missing_message"] for item in intake_checks(case) if not item["done"]]


def stage_snapshot(case):
    if not case.submitted:
        return {"label": "Draft", "step": 1, "tone": "", "steps": (1, 2, 3, 4)}
    actions = [
        a.action for a in case.decisions.all() if a.action in ("verify", "return", "convert")
    ]
    latest = actions[0] if actions else None
    mapping = {
        "convert": ("Converted to seizure", 4, "ok"),
        "verify": ("Verified", 3, "ok"),
        "return": ("Clarification requested", 2, "warn"),
    }
    label, step, tone = mapping.get(latest, ("Awaiting officer verification", 2, ""))
    return {"label": label, "step": step, "tone": tone, "steps": (1, 2, 3, 4)}


def case_progress(case, custody_access=False):
    from custody.models import Package

    checks = intake_checks(case)
    done_checks = sum(1 for item in checks if item["done"])
    total_checks = len(checks)
    ready_to_submit = done_checks == total_checks

    goods_count = case.goods.count()
    parties_count = case.parties.count()
    vehicles_count = case.vehicles.count()
    files_count = case.files.exclude(kind="draft").count()
    records_count = case.records.count()
    custody_count = Package.objects.filter(item__case=case).count()

    actions = list(case.decisions.order_by("pk").values("action", "item_id"))
    verified = any(row["action"] == "verify" for row in actions)
    converted = any(row["action"] == "convert" for row in actions)
    latest_outcome = next(
        (
            row["action"]
            for row in reversed(actions)
            if row["action"] in ("verify", "return", "convert")
        ),
        None,
    )
    returned = latest_outcome == "return"
    released_ids = {
        row["item_id"] for row in actions if row["action"] == "release" and row["item_id"]
    }
    open_goods = max(0, goods_count - len(released_ids))

    if case.submitted:
        stage1 = {
            "step": 1,
            "key": "draft",
            "title": "Draft intake",
            "state": "done",
            "tone": "ok",
            "note": "Submitted & locked",
            "tab": "overview",
            "target": "tab",
        }
    else:
        stage1 = {
            "step": 1,
            "key": "draft",
            "title": "Draft intake",
            "state": "current",
            "tone": "ok" if ready_to_submit else "info",
            "note": (
                "Ready to submit"
                if ready_to_submit
                else f"{done_checks} of {total_checks} checks ready"
            ),
            "tab": "overview",
            "target": "tab",
        }

    if verified or converted:
        stage2 = {
            "step": 2,
            "key": "review",
            "title": "Officer review",
            "state": "done",
            "tone": "ok",
            "note": "Verified",
            "target": "outcomes",
        }
    elif case.submitted:
        stage2 = {
            "step": 2,
            "key": "review",
            "title": "Officer review",
            "state": "current",
            "tone": "warn" if returned else "info",
            "note": "Clarification requested" if returned else "Awaiting verification",
            "target": "outcomes",
        }
    else:
        stage2 = {
            "step": 2,
            "key": "review",
            "title": "Officer review",
            "state": "pending",
            "tone": "pending",
            "note": "After submission",
            "target": None,
        }

    if converted:
        stage3 = {
            "step": 3,
            "key": "decision",
            "title": "Decision & service",
            "state": "done",
            "tone": "ok",
            "note": "Converted to seizure",
            "target": "outcomes",
        }
    elif verified and case.kind == "detention" and goods_count > 0 and open_goods == 0:
        stage3 = {
            "step": 3,
            "key": "decision",
            "title": "Decision & service",
            "state": "done",
            "tone": "ok",
            "note": "Goods returned",
            "target": "outcomes",
        }
    elif verified and case.kind == "seizure" and (records_count > 0 or custody_count > 0):
        stage3 = {
            "step": 3,
            "key": "decision",
            "title": "Decision & service",
            "state": "done",
            "tone": "ok",
            "note": (
                f"{records_count} service record{'s' if records_count != 1 else ''}"
                if records_count
                else "Seizure verified"
            ),
            "tab": "records",
            "target": "tab",
        }
    elif verified:
        stage3 = {
            "step": 3,
            "key": "decision",
            "title": "Decision & service",
            "state": "current",
            "tone": "info",
            "note": (
                f"{open_goods} line{'s' if open_goods != 1 else ''} open"
                if case.kind == "detention"
                else "Record §171 service"
            ),
            "target": "outcomes" if case.kind == "detention" else "tab",
            "tab": "records",
        }
    else:
        stage3 = {
            "step": 3,
            "key": "decision",
            "title": "Decision & service",
            "state": "pending",
            "tone": "pending",
            "note": "After verification",
            "target": None,
        }

    custody_eligible = bool(case.submitted and (case.kind == "seizure" or verified or converted))
    if custody_count > 0:
        stage4 = {
            "step": 4,
            "key": "custody",
            "title": "Custody",
            "state": "done",
            "tone": "ok",
            "note": f"{custody_count} package{'s' if custody_count != 1 else ''}",
            "target": "custody" if custody_access else "tab",
            "tab": "goods",
        }
    elif (
        case.kind == "detention"
        and verified
        and goods_count > 0
        and open_goods == 0
        and not converted
    ):
        stage4 = {
            "step": 4,
            "key": "custody",
            "title": "Custody",
            "state": "done",
            "tone": "ok",
            "note": "Returned to claimant",
            "target": "outcomes",
        }
    elif custody_eligible:
        stage4 = {
            "step": 4,
            "key": "custody",
            "title": "Custody",
            "state": "current" if stage3["state"] == "done" else "pending",
            "tone": "info" if stage3["state"] == "done" else "pending",
            "note": "Ready for packaging",
            "target": "custody" if custody_access else "tab",
            "tab": "goods",
        }
    else:
        stage4 = {
            "step": 4,
            "key": "custody",
            "title": "Custody",
            "state": "pending",
            "tone": "pending",
            "note": "Seizure or verified",
            "target": None,
        }

    stages = [stage1, stage2, stage3, stage4]
    if not case.submitted:
        meter_percent = int(round(done_checks * 100 / total_checks)) if total_checks else 0
        meter_label = (
            f"Stage 1 of 4 · Intake readiness ({done_checks} of {total_checks} checks ready)"
        )
    else:
        done_stages = sum(1 for item in stages if item["state"] == "done")
        current_stage = next(
            (item["step"] for item in stages if item["state"] == "current"),
            4,
        )
        meter_percent = int(round(done_stages * 100 / len(stages)))
        meter_label = f"Stage {current_stage} of 4 · {case.workflow_status}"

    status_label = case.workflow_status
    if status_label in ("Verified", "Converted to seizure"):
        status_tone = "ok"
    elif status_label == "Clarification requested":
        status_tone = "warn"
    else:
        status_tone = ""

    return {
        "stages": stages,
        "checks": checks,
        "done_checks": done_checks,
        "total_checks": total_checks,
        "ready_to_submit": ready_to_submit,
        "meter_percent": meter_percent,
        "meter_label": meter_label,
        "returned": returned,
        "status_tone": status_tone,
        "counts": {
            "parties": parties_count,
            "vehicles": vehicles_count,
            "goods": goods_count,
            "files": files_count,
            "records": records_count,
            "custody": custody_count,
        },
    }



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
