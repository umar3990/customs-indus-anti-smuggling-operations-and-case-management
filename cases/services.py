from decimal import Decimal
from pathlib import Path

from django.contrib.staticfiles import finders
from django.core.exceptions import ValidationError
from django.db.models import Sum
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


OUTCOMES = ("acknowledge", "verify", "return", "convert")


def intake_checks(case):
    files = set(case.files.values_list("kind", flat=True))
    goods_count = case.goods.count()
    parties_count = case.parties.count()
    goods_plural = "s" if goods_count != 1 else ""
    parties_plural = "s" if parties_count != 1 else ""
    goods_detail = "Add at least one item"
    if goods_count:
        goods_detail = f"{goods_count} line{goods_plural} recorded"
    parties_detail = (
        f"{parties_count} participant{parties_plural} recorded"
        if parties_count
        else "Owner, possessor or witness"
    )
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
            "detail": goods_detail,
            "done": goods_count > 0,
            "tab": "goods",
            "tab_label": "Inventory",
            "missing_message": "Enter at least one inventory line.",
        },
        {
            "label": "Involved parties",
            "detail": parties_detail,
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
        witness_detail = (
            f"{len(witnesses)} distinct recorded"
            if len(witnesses) >= 2
            else f"{len(witnesses)} of 2 distinct witnesses"
        )
        checks.append(
            {
                "label": "Search witnesses (§158)",
                "detail": witness_detail,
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
    actions = [a.action for a in case.decisions.all() if a.action in OUTCOMES]
    latest = actions[0] if actions else None
    mapping = {
        "convert": ("Converted to seizure", 4, "ok"),
        "acknowledge": ("Acknowledged by entering officer", 3, "ok"),
        "verify": ("Verified", 3, "ok"),
        "return": ("Clarification requested", 2, "warn"),
    }
    label, step, tone = mapping.get(latest, ("Awaiting officer verification", 2, ""))
    return {"label": label, "step": step, "tone": tone, "steps": (1, 2, 3, 4)}


def warehouse_deposit(case, released_ids):
    from custody.models import Dispatch

    dispatches = Dispatch.objects.filter(package__item__case=case).exclude(
        package__item_id__in=released_ids
    )
    if not dispatches.exists():
        return "current", "Pack goods and dispatch to warehouse"
    if dispatches.filter(receipt__discrepancy__status__in=("open", "assigned")).exists():
        return "current", "Warehouse receipt discrepancy under review"
    if dispatches.filter(receipt__isnull=True).exists():
        return "current", "Dispatched · Awaiting warehouse receipt"
    receipts = dict(
        dispatches.values("package__item_id")
        .annotate(received=Sum("receipt__received_quantity"))
        .values_list("package__item_id", "received")
    )
    remaining = case.goods.exclude(pk__in=released_ids).values_list("pk", "quantity")
    if receipts and all(receipts.get(pk) == quantity for pk, quantity in remaining):
        return "done", "Full quantity received for every seized inventory line"
    return "current", "Quantity received differs from seized inventory"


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
    goods_values = list(case.goods.values_list("value", flat=True))
    vehicle_rows = list(case.vehicles.values_list("status", "value"))
    goods_total = sum((v for v in goods_values if v is not None), Decimal("0"))
    vehicles_total = sum(
        (v for status, v in vehicle_rows if status != "Recorded only" and v is not None),
        Decimal("0"),
    )
    valuation_gaps = sum(1 for v in goods_values if v is None) + sum(
        1 for status, v in vehicle_rows if status != "Recorded only" and v is None
    )

    actions = list(case.decisions.order_by("pk").values("action", "item_id"))
    acknowledged = any(row["action"] == "acknowledge" for row in actions)
    verified = acknowledged or any(row["action"] == "verify" for row in actions)
    converted = any(row["action"] == "convert" for row in actions)
    outcomes = [r["action"] for r in actions if r["action"] in OUTCOMES]
    returned = bool(outcomes and outcomes[-1] == "return")
    released_ids = {r["item_id"] for r in actions if r["action"] == "release" and r["item_id"]}
    open_goods = max(0, goods_count - len(released_ids))
    all_returned = case.kind == "detention" and verified and goods_count > 0 and open_goods == 0

    detention = case.kind == "detention"
    registration = "Detention" if detention else "Seizure registration"
    if case.submitted:
        stage1 = {
            "step": 1,
            "key": "draft",
            "title": registration,
            "state": "done",
            "tone": "ok",
            "note": "Submitted & locked",
            "tab": "overview",
            "target": "tab",
        }
    else:
        draft_note = f"{done_checks} of {total_checks} ready"
        if ready_to_submit:
            draft_note = "Ready to submit"
        stage1 = {
            "step": 1,
            "key": "draft",
            "title": registration,
            "state": "current",
            "tone": "ok" if ready_to_submit else "info",
            "note": draft_note,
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
            "note": "Acknowledged by entering officer" if acknowledged else "Verified",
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

    stage3 = {
        "step": 3,
        "key": "decision",
        "title": "Seizure or return" if detention else "Direct seizure",
        "state": "pending",
        "tone": "pending",
        "note": "After officer verification",
        "target": None,
    }
    if verified or converted:
        if converted:
            note = f"Converted to seizure · {open_goods} seized · {len(released_ids)} returned"
        elif all_returned:
            note = "All inventory lines returned"
        elif detention:
            note = f"{open_goods} pending · Record seizure or return"
        else:
            note = "Direct seizure recorded · Review service records"
        pending = detention and not (converted or all_returned)
        stage3.update(
            state="current" if pending else "done",
            tone="info" if pending else "ok",
            note=note,
            target="outcomes" if detention else "tab",
            tab="records",
        )

    custody_eligible = converted or (verified and not detention)
    if custody_count and not all_returned:
        state, note = warehouse_deposit(case, released_ids)
        stage4 = {
            "step": 4,
            "key": "custody",
            "title": "Dispatch and warehouse receipt",
            "state": state,
            "tone": "ok" if state == "done" else "info",
            "note": note,
            "target": "custody" if custody_access else "tab",
            "tab": "goods",
        }
    elif all_returned and not converted:
        stage4 = {
            "step": 4,
            "key": "custody",
            "title": "Dispatch and warehouse receipt",
            "state": "done",
            "tone": "ok",
            "note": "Goods returned to claimant · No warehouse receipt required",
            "target": "outcomes",
        }
    elif custody_eligible:
        stage4 = {
            "step": 4,
            "key": "custody",
            "title": "Dispatch and warehouse receipt",
            "state": "current" if stage3["state"] == "done" else "pending",
            "tone": "info" if stage3["state"] == "done" else "pending",
            "note": "Pack goods and dispatch to warehouse",
            "target": "custody" if custody_access else "tab",
            "tab": "goods",
        }
    else:
        stage4 = {
            "step": 4,
            "key": "custody",
            "title": "Dispatch and warehouse receipt",
            "state": "pending",
            "tone": "pending",
            "note": "Awaiting seizure decision" if detention else "Awaiting verification",
            "target": None,
        }

    stages = [stage1, stage2, stage3, stage4]
    if not case.submitted:
        meter_percent = int(round(done_checks * 100 / total_checks)) if total_checks else 0
        meter_label = f"Stage 1 of 4 · {registration} readiness ({done_checks} of {total_checks} checks ready)"
    else:
        done_stages = sum(1 for item in stages if item["state"] == "done")
        current_stage = next((item["step"] for item in stages if item["state"] == "current"), 4)
        meter_percent = int(round(done_stages * 100 / len(stages)))
        meter_label = f"Stage {current_stage} of 4 · {stages[current_stage - 1]['title']}"

    status_label = case.workflow_status
    if status_label in ("Acknowledged by entering officer", "Verified", "Converted to seizure"):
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
        "totals": {
            "goods": goods_total,
            "vehicles": vehicles_total,
            "combined": goods_total + vehicles_total,
            "has_value": bool(goods_total or vehicles_total),
            "gaps": valuation_gaps,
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
