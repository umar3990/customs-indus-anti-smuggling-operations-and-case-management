from datetime import date
from functools import wraps
from hashlib import sha256

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import CharField, Count, OuterRef, Prefetch, Q, Subquery, Value
from django.db.models.functions import Cast, Concat, LPad
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from accounts.models import record
from config.lists import list_controls
from config.pagination import paginate
from organization.services import serialize_changes
from shifts.services import ZONE, local_day

from .files import TYPES, store
from .forms import Goods, Intake, Participant, Service, Transport, Upload
from .models import Case, CaseAction, Evidence, Item, Party, Record, Vehicle
from .services import (
    PAPERS,
    case_progress,
    local,
    log,
    officer_label,
    outstanding,
    packet,
    stage_snapshot,
    visible,
)

TABS = {
    "overview": "Overview",
    "people": "People",
    "vehicles": "Transport",
    "goods": "Inventory",
    "files": "Evidence",
    "records": "Service and consent",
    "papers": "Papers",
    "history": "History",
}
FORMS = {
    "people": (Party, Participant),
    "goods": (Item, Goods),
    "vehicles": (Vehicle, Transport),
    "files": (Evidence, Upload),
    "records": (Record, Service),
}


def portal(view):
    @login_required
    @never_cache
    @wraps(view)
    def guarded(request, *args, **kwargs):
        if not request.access.cases:
            raise PermissionDenied
        with timezone.override(ZONE):
            try:
                return view(request, *args, **kwargs)
            except Http404:
                record(request.user, "Case resource unavailable", denied=True)
                raise

    return guarded


def authorized(request, ref, lock=False):
    rows = visible(request.access)
    if lock:
        rows = rows.select_for_update(of=("self",))
    case = rows.filter(reference=ref).first()
    if not case:
        raise Http404
    return case


@portal
@require_safe
def register(request):
    rows = visible(request.access)
    status = request.GET.get("status", "")
    decisions = CaseAction.objects.filter(action__in=["verify", "acknowledge", "return", "convert"])
    if status in ("draft", "submitted"):
        rows = rows.filter(submitted__isnull=status == "draft")
    elif status in ("clarification", "verified", "acknowledged", "converted"):
        latest_qs = decisions.filter(case=OuterRef("pk")).order_by("-pk").values("action")[:1]
        outcome_map = {
            "clarification": "return",
            "verified": "verify",
            "acknowledged": "acknowledge",
            "converted": "convert",
        }
        rows = rows.filter(submitted__isnull=False).annotate(latest_outcome=Subquery(latest_qs))
        rows = rows.filter(latest_outcome=outcome_map[status])
    kind = request.GET.get("kind", "")
    if kind in Case.Kind.values:
        rows = rows.filter(kind=kind)
    rows = rows.prefetch_related(Prefetch("decisions", queryset=decisions.order_by("-pk")))
    rows, controls = list_controls(
        request,
        rows.annotate(number=Concat(Value("CI-"), LPad(Cast("pk", CharField()), 7, Value("0")))),
        "Station, serial, place or case number",
        ("station_label__icontains", "serial__icontains", "place__icontains", "number__icontains"),
        {
            "recent": ("Latest entry", "-entered"),
            "event": ("Latest event", "-occurred"),
            "station": ("Station", "station_label"),
        },
    )
    page = paginate(request, rows)
    for row in page.object_list:
        row.stage = stage_snapshot(row)
    record(request.user, "Case register viewed")
    return render(
        request,
        "case_list.html",
        dict(
            title="Case register",
            page=page,
            controls=controls,
            status=status,
            kind=kind,
            kinds=Case.Kind.choices,
        ),
    )


@portal
@require_http_methods(["GET", "POST"])
@transaction.atomic
def create(request):
    access = request.access
    if not access.intake:
        raise PermissionDenied
    post = request.method == "POST"
    if post:
        serialize_changes()
    unit = access.posting.unit
    form = Intake(
        request.POST if post else None,
        access=access,
        initial={
            "occurred": timezone.localtime(),
            "route": "paper" if access.posting.duty == "mis" else "field",
        },
    )
    if form.is_valid():
        case = form.save(commit=False)
        case.station = unit
        case.region = unit.region
        case.station_label = str(unit)
        case.operator = request.user
        case.officer_label = officer_label(case.officer)
        case.save()
        log(case, request.user, "Draft opened")
        if form.cleaned_data["acknowledge_duplicate"]:
            log(case, request.user, "Serial exception confirmed")
        return redirect("case-detail", ref=case.reference)
    return render(request, "case_create.html", dict(title="Start a case", form=form, station=unit))


def section(case, tab):
    return redirect("case-tab", ref=case.reference, tab=tab)


@portal
@require_http_methods(["GET", "POST"])
@transaction.atomic
def detail(request, ref, tab="overview"):
    if tab not in TABS:
        raise Http404
    post = request.method == "POST"
    if post and tab == "overview":
        serialize_changes()
    case = authorized(request, ref, post)
    own = local(case, request.access)
    editable = own and not case.submitted and case.operator_id == request.user.pk
    appendable = own and (editable or bool(case.submitted))
    submit = post and request.POST.get("action") == "submit"
    if post and not (editable or (appendable and tab in ("files", "records"))):
        raise PermissionDenied
    if post and request.POST.get("revision") != str(case.revision):
        messages.error(request, "This record changed. Reopen the latest version before saving.")
        return section(case, tab)
    form = None
    current = None
    missing = outstanding(case) if not case.submitted else []
    if submit:
        if tab != "overview" or not editable:
            raise PermissionDenied
        if not missing:
            case.submitted = timezone.now()
            case.revision += 1
            case.save(update_fields=["submitted", "revision"])
            log(case, request.user, "Submitted for officer verification")
            messages.success(
                request, "Submitted for officer verification. Intake fields are locked."
            )
            return redirect("case-detail", ref=ref)
        messages.error(request, "Complete the listed intake checks first.")
    elif tab == "overview" and editable:
        form = Intake(request.POST if post else None, instance=case, access=request.access)
    elif tab in FORMS and (editable or (appendable and tab in ("files", "records"))):
        model, form_class = FORMS[tab]
        edit = request.GET.get("edit")
        if edit and tab in ("files", "records"):
            raise PermissionDenied
        if edit:
            if not edit.isdecimal() or len(edit) > 18:
                raise Http404
            current = get_object_or_404(model, case=case, pk=edit)
        instance = current or model(case=case)
        form = form_class(
            request.POST if post else None,
            request.FILES if post else None,
            instance=instance,
            case=case,
        )
        if tab == "records" and request.access.posting.duty == "mis":
            form.fields["category"].choices = [
                (k, v) for k, v in form.fields["category"].choices if k != "Evidence reviewed"
            ]
    elif post:
        raise PermissionDenied
    if post and form and form.is_valid():
        obj = form.save(commit=False)
        if tab == "files":
            data, mime = form.cleaned_data["attachment"]
            store(obj, data, mime, request.user)
        else:
            if tab == "records":
                obj.operator = request.user
                if obj.category == "Evidence reviewed" and request.access.posting.duty == "mis":
                    raise PermissionDenied
            obj.save()
        log(
            case,
            request.user,
            f"{TABS[tab]} {'updated' if current or tab == 'overview' else 'added'} · {obj.pk}",
        )
        case.revision += 1
        case.save(update_fields=["revision"])
        messages.success(request, "Record saved.")
        return section(case, tab)
    if not post:
        log(case, request.user, TABS[tab] + " viewed")
    entries = {
        "people": case.parties.all(),
        "vehicles": case.vehicles.select_related("driver"),
        "goods": case.goods.select_related("vehicle"),
        "files": case.files.select_related("uploader")
        .defer("content")
        .annotate(
            correction_note=Subquery(
                case.decisions.filter(
                    field="evidence", document_id=OuterRef("pk"), decision__action="approve"
                )
                .order_by("-pk")
                .values("after")[:1]
            )
        ),
        "records": case.records.select_related("operator", "party"),
        "papers": case.files.filter(kind="draft").defer("content"),
        "history": case.events.select_related("actor", "outcome", "outcome__proposal"),
    }
    papers = {
        key: label for key, label in PAPERS.items() if key != "grounds" or case.kind == "seizure"
    }
    return render(
        request,
        "case_detail.html",
        dict(
            title=case.code,
            case=case,
            tabs=TABS,
            tab=tab,
            form=form,
            editing=current,
            editable=editable,
            appendable=appendable,
            own=own,
            can_request_correction=bool(own and case.submitted),
            missing=missing,
            papers=papers,
            progress=case_progress(case, custody_access=request.access.custody),
            page=paginate(request, entries[tab].order_by("-pk")) if tab in entries else None,
        ),
    )


@portal
@require_POST
@transaction.atomic
def prepare(request, ref):
    case = authorized(request, ref, True)
    if not local(case, request.access):
        raise PermissionDenied
    try:
        file = packet(case, request.POST.get("kind"), request.user)
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
        return section(case, "papers")
    return redirect("case-download", ref=ref, pk=file.pk)


@portal
@require_safe
def download(request, ref, pk):
    case = authorized(request, ref)
    file = case.files.filter(pk=pk).first()
    if not file:
        raise Http404
    data = bytes(file.content)
    if len(data) != file.size or sha256(data).hexdigest() != file.digest:
        log(case, request.user, f"Integrity check failed E{pk}")
        return HttpResponse("Integrity check failed. Contact the evidence custodian.", status=409)
    log(case, request.user, f"Evidence E{pk} downloaded")
    suffix = next(ext for ext, kind in TYPES.items() if kind == file.mime)
    response = HttpResponse(data, content_type=file.mime)
    response["Content-Disposition"] = (
        f'attachment; filename="{case.code}-E{pk}-v{file.version}{suffix}"'
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "sandbox; default-src 'none'"
    return response


@portal
@require_safe
def reconcile(request):
    from shifts.services import scope

    if not request.access.shifts:
        raise PermissionDenied
    try:
        day = date.fromisoformat(request.GET.get("day", str(local_day())))
    except ValueError:
        raise Http404 from None
    rows = scope(request.access).filter(day=day)
    access = request.access
    if not access.case_reader:
        rows = (
            rows.filter(region_id=access.posting.unit_id)
            if access.posting.duty == "dc"
            else rows.filter(station_id=access.posting.unit_id)
        )
    page = paginate(request, rows.order_by("start", "label"))
    for shift in page:
        cases = visible(access).filter(
            station_id=shift.station_id,
            occurred__gte=shift.start,
            occurred__lt=shift.end,
            submitted__isnull=False,
        )
        shift.intake = cases.aggregate(
            total=Count("pk"),
            detentions=Count("pk", filter=Q(kind="detention")),
            seizures=Count("pk", filter=Q(kind="seizure")),
            late=Count("pk", filter=Q(entered__gte=shift.end)),
        )
        shift.report = (
            shift.reports.filter(decision__in=["Submitted", "Approved"])
            .order_by("-version")
            .first()
        )
        shift.match = shift.report and all(
            shift.intake[k] == getattr(shift.report, f)
            for k, f in (("total", "cases"), ("seizures", "seizures"), ("detentions", "detentions"))
        )
        shift.lines = cases.order_by("occurred")
    record(request.user, "Shift reconciliation viewed", str(day))
    return render(
        request, "case_reconcile.html", dict(title="Shift reconciliation", page=page, day=day)
    )


@portal
@require_http_methods(["GET", "POST"])
@transaction.atomic
def outcomes(request, ref):
    from .outcomes import LABELS, DecisionForm, apply, options

    post = request.method == "POST"
    case = authorized(request, ref, post)
    allowed = options(case, request.access, request.user)
    action = request.GET.get("action")
    if (action or post) and action not in allowed:
        raise PermissionDenied
    form = (
        DecisionForm(request.POST if post else None, case=case, action=action) if action else None
    )
    if post and form.is_valid():
        if request.POST.get("revision") != str(case.revision):
            form.add_error(None, "The case changed. Reopen this action before saving.")
        elif apply(case, form, action, request.user, request.access.posting):
            return redirect("case-outcomes", ref=ref)
    return render(
        request,
        "case_outcomes.html",
        dict(
            case=case,
            title="Verification and decisions",
            form=form,
            label=LABELS.get(action),
            can_request_correction="request" in allowed,
            actions=[(key, LABELS[key]) for key in allowed],
            progress=case_progress(case, custody_access=request.access.custody),
            page=paginate(
                request, case.decisions.select_related("actor", "proposal").order_by("-pk")
            ),
        ),
    )
