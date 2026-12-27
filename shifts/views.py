from datetime import date, timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Q
from django.forms import model_to_dict
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_safe

from accounts.models import record
from config.lists import list_controls
from config.pagination import paginate
from organization.models import Unit

from .forms import Assignment, Calendar, Filing, RuleForm
from .models import Report, Rule
from .services import (
    PRESETS,
    ZONE,
    classified,
    follow,
    local_day,
    publish,
    reporter,
    review,
    scope,
    submit,
    supervisor,
)


def portal(view):
    @login_required
    @wraps(view)
    def guarded(request, *args, **kwargs):
        if not request.access.shifts:
            raise PermissionDenied
        with timezone.override(ZONE):
            return view(request, *args, **kwargs)

    return guarded


def period(params, alerts):
    today = local_day()
    if alerts and not (params.get("first") or params.get("last")):
        return None, None
    first = date.fromisoformat(params.get("first") or str(today))
    last = date.fromisoformat(params.get("last") or str(first))
    if first > last:
        raise ValueError
    return first, last


@portal
@require_safe
def dashboard(request, alerts=False):
    now = timezone.now()
    params = request.GET
    visible = scope(request.access)
    rows = classified(visible, now).annotate(
        waiting=Exists(Report.objects.filter(shift_id=OuterRef("pk"), decision="Pending"))
    )
    try:
        first, last = period(params, alerts)
    except ValueError:
        messages.error(request, "Choose a valid start date and an end date on or after it.")
        first = last = local_day()
        rows = rows.none()
    if first:
        rows = rows.filter(day__range=(first, last))
    for key in ("station", "region"):
        value = params.get(key)
        if value:
            rows = (
                rows.filter(**{key + "_id": int(value)})
                if value.isdecimal() and len(value) < 19
                else rows.none()
            )
    if params.get("shift"):
        rows = rows.filter(name=params["shift"])
    if alerts:
        rows = rows.filter(end__lte=now).filter(Q(filed=None) | Q(assignee__isnull=False))
    rows, controls = list_controls(
        request,
        rows,
        "Station or shift",
        ("label__icontains", "name__icontains"),
        {
            "date": ("Latest start", "-start", "label"),
            "station": ("Station ID", "label", "-start"),
            "oldest": ("Earliest start", "start", "label"),
        },
    )
    counts = rows.aggregate(
        expected=Count("pk"),
        submitted=Count("filed"),
        zeros=Count("pk", filter=Q(zero=True)),
        activity=Count("pk", filter=Q(zero=False)),
        overdue=Count("pk", filter=Q(state="Overdue")),
        outstanding=Count("pk", filter=Q(state="Outstanding")),
        scheduled=Count("pk", filter=Q(state="Scheduled")),
        running=Count("pk", filter=Q(state="In progress")),
        pending=Count("pk", filter=Q(waiting=True)),
        escalated=Count("pk", filter=Q(filed=None, escalation__lte=now)),
    )
    filters = {
        "Overdue": Q(state="Overdue"),
        "Outstanding": Q(state="Outstanding"),
        "Escalated": Q(filed=None, escalation__lte=now),
    }
    if alerts:
        filters.update(
            {
                "Open": Q(resolved=None),
                "Assigned to me": Q(assignee=request.user, resolved=None),
                "Resolved": Q(resolved__isnull=False),
            }
        )
    else:
        filters.update(
            {
                key: Q(state=key)
                for key in ("Scheduled", "In progress", "Activity", "Confirmed zero")
            }
        )
        filters["Pending correction"] = Q(waiting=True)
    status = params.get("status", "Open" if alerts else "")
    if status in filters:
        rows = rows.filter(filters[status])
    record(request.user, "Shift alerts viewed" if alerts else "Shift coverage viewed")
    return render(
        request,
        "shift_list.html",
        dict(
            title="Alert queue" if alerts else "Shift coverage",
            alerts=alerts,
            yesterday=local_day() - timedelta(days=1),
            first=first,
            last=last,
            counts=counts,
            controls=controls,
            filters=filters,
            status=status,
            now=now,
            page=paginate(request, rows),
            stations=Unit.objects.filter(pk__in=visible.values("station_id")),
            regions=Unit.objects.filter(pk__in=visible.values("region_id")),
            names=visible.order_by("name").values_list("name", flat=True).distinct(),
        ),
    )


@portal
def calendar(request):
    if not request.access.shift_manager:
        raise PermissionDenied
    name = request.GET.get("preset", "Morning")
    if name not in PRESETS:
        name = "Morning"
    start, end = PRESETS[name]
    day = local_day()
    form = Calendar(
        request.POST if request.method == "POST" else None,
        initial=dict(
            name=name,
            start=start,
            end=end,
            first=day,
            last=day,
            rule=Rule.objects.filter(effective__lte=day).order_by("-effective", "-pk").first(),
        ),
    )
    if form.is_valid():
        try:
            total = publish(request.user, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, f"Published {total} expected reports.")
            return redirect(
                f"/shifts/?first={form.cleaned_data['first']}&last={form.cleaned_data['last']}"
            )
    return render(
        request, "shift_calendar.html", dict(title="Shift calendar", form=form, presets=PRESETS)
    )


@portal
@transaction.atomic
def rules(request):
    if not request.access.shift_manager:
        raise PermissionDenied
    previous = Rule.objects.order_by("-pk").first()
    initial = model_to_dict(previous) if previous else {}
    from config.presentation import procedure_text

    for field in ("source", "warning", "exceptions"):
        if field in initial:
            initial[field] = procedure_text(initial[field])
    initial["effective"] = local_day()
    form = RuleForm(request.POST if request.method == "POST" else None, initial=initial)
    if form.is_valid():
        rule = form.save(commit=False)
        rule.author = request.user
        rule.save()
        record(request.user, "Shift guidance published", f"Rule v{rule.pk}")
        messages.success(request, "New version available for future schedules.")
        return redirect("shift-rules")
    return render(
        request,
        "shift_rules.html",
        dict(
            title="Rules and guidance",
            form=form,
            page=paginate(request, Rule.objects.select_related("author").order_by("-pk")),
        ),
    )


@portal
@transaction.atomic
def detail(request, pk):
    access = request.access
    post = request.method == "POST"
    rows = scope(access)
    if post:
        rows = rows.select_for_update(of=("self",))
    item = get_object_or_404(rows, pk=pk)
    now = timezone.now()
    manage = supervisor(access, item)
    coordinate = manage or access.shift_coordinator
    can_file = reporter(access, item)
    reports = item.reports.select_related("author", "reviewer").order_by("-version")
    latest = reports.first()
    current = reports.filter(decision__in=["Submitted", "Approved"]).first()
    waiting = latest if latest and latest.decision == "Pending" else None
    action = request.POST.get("action")
    initial = model_to_dict(current, fields=Filing.Meta.fields) if current else {}
    initial.update(base=latest.version if latest else 0, reason="")
    form = Filing(
        request.POST if action == "file" else None, initial=initial, correction=bool(current)
    )
    assignment = (
        Assignment(item, request.POST if action == "assign" else None) if coordinate else None
    )
    if post:
        try:
            if action == "file" and can_file:
                if not form.is_valid():
                    raise ValidationError("Check the report fields.")
                submit(item, request.user, form, now)
            elif action in ("approve", "reject") and manage:
                review(item, request.user, request.POST.get("proposal"), action == "approve", now)
            elif action == "assign" and coordinate:
                if not assignment.is_valid():
                    raise ValidationError("Select an authorized follow-up officer.")
                follow(item, request.user, action, now, assignment.cleaned_data["assignee"])
            elif (
                action == "acknowledge"
                and item.assignee_id == request.user.pk
                or action == "resolve"
                and (coordinate or item.assignee_id == request.user.pk)
            ):
                follow(item, request.user, action, now)
            else:
                raise PermissionDenied
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
            item.refresh_from_db()
        else:
            messages.success(request, "Shift record updated.")
            return redirect("shift-detail", pk=pk)
    else:
        record(request.user, "Shift details viewed", f"Shift {pk}")
    return render(
        request,
        "shift_detail.html",
        dict(
            title=item.name + " shift",
            item=item,
            now=now,
            form=form,
            assignment=assignment,
            manage=manage,
            coordinate=coordinate,
            owner=item.assignee_id == request.user.pk,
            can_file=can_file,
            waiting=waiting,
            current=current,
            reports=paginate(request, reports, key="versions"),
            events=paginate(
                request, item.events.select_related("actor").order_by("-pk"), key="events"
            ),
        ),
    )
