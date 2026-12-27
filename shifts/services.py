from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Case, CharField, Q, Value, When
from django.utils import timezone

from accounts.models import record
from organization.models import STATIONS, Unit
from organization.services import serialize_changes

from .models import FollowUp, Shift

ZONE = ZoneInfo("Asia/Karachi")
PRESETS = {
    "Morning": (time(6), time(14)),
    "Evening": (time(14), time(22)),
    "Night": (time(22), time(6)),
}


def local_day():
    return timezone.localdate(timezone=ZONE)


def scope(access):
    rows = Shift.objects.select_related("station", "region", "rule", "assignee")
    if access.shift_hq:
        return rows
    if access.posting and access.posting.duty == "dc":
        return rows.filter(region_id=access.posting.unit_id)
    if access.shift_reporter:
        return rows.filter(station_id=access.posting.unit_id)
    return rows.none()


def supervisor(access, shift):
    return access.shift_manager or bool(
        access.posting and access.posting.duty == "dc" and shift.region_id == access.posting.unit_id
    )


def reporter(access, shift):
    return access.technical or (
        access.shift_reporter and access.posting.unit_id == shift.station_id
    )


def windows(first, last, start, end):
    for n in range((last - first).days + 1):
        day = first + timedelta(days=n)
        yield (
            day,
            datetime.combine(day, start, ZONE),
            datetime.combine(day + timedelta(days=int(end < start)), end, ZONE),
        )


@transaction.atomic
def publish(actor, stations, first, last, name, start, end, rule):
    serialize_changes()
    ids = [unit.pk for unit in stations]
    units = list(Unit.objects.filter(pk__in=ids, active=True, kind__in=STATIONS))
    if (
        not units
        or len(units) != len(ids)
        or first < rule.effective
        or not 0 <= (last - first).days < 31
        or start == end
    ):
        raise ValidationError("Check active stations, dates, duration and rule effective date.")
    periods = list(windows(first, last, start, end))
    conflicts = Shift.objects.filter(
        station__in=units, start__lt=periods[-1][2], end__gt=periods[0][1]
    )
    for old in conflicts.only("start", "end"):
        if any(old.start < right and old.end > left for _, left, right in periods):
            raise ValidationError(
                "A selected station already has an overlapping shift. No shifts were added."
            )
    shifts = []
    for unit in units:
        region = unit.region
        for day, left, right in periods:
            shifts.append(
                Shift(
                    station=unit,
                    label=str(unit),
                    region=region,
                    day=day,
                    name=name,
                    start=left,
                    end=right,
                    publisher=actor,
                    rule=rule,
                    due=right + timedelta(minutes=rule.grace) if rule.grace is not None else None,
                    escalation=right + timedelta(minutes=rule.escalate)
                    if rule.escalate is not None
                    else None,
                )
            )
    Shift.objects.bulk_create(shifts)
    record(
        actor,
        "Shift calendar published",
        f"{name} · {first} to {last} · {len(shifts)} shifts · v{rule.pk}",
    )
    return len(shifts)


def classified(rows, now):
    return rows.annotate(
        state=Case(
            When(zero=True, then=Value("Confirmed zero")),
            When(filed__isnull=False, then=Value("Activity")),
            When(start__gt=now, then=Value("Scheduled")),
            When(end__gt=now, then=Value("In progress")),
            When(due__lte=now, then=Value("Overdue")),
            default=Value("Outstanding"),
            output_field=CharField(),
        )
    )


def participants(shift):
    active = Q(
        officer__active=True, officer__postings__ended=None, officer__postings__unit__active=True
    )
    local = Q(officer__postings__unit_id=shift.station_id) & (
        Q(officer__postings__duty__in=["lead", "mis"]) | Q(accessstate__roles__shift_submit=True)
    )
    dc = Q(officer__postings__unit_id=shift.region_id, officer__postings__duty="dc")
    return (
        get_user_model()
        .objects.filter(is_active=True)
        .filter(
            Q(is_superuser=True)
            | Q(accessstate__roles__shift_manage=True)
            | Q(accessstate__roles__shift_coordinate=True)
            | (active & (local | dc))
        )
        .distinct()
        .order_by("username")
    )


def log(shift, user, action):
    FollowUp.objects.create(shift=shift, actor=user, action=action)
    record(user, action, f"Shift {shift.pk} · {shift.station.code}")


def submit(shift, user, form, now):
    latest = shift.reports.order_by("-version").first()
    if now < shift.end:
        raise ValidationError("Wait until the shift ends.")
    if (latest and latest.decision == "Pending") or form.cleaned_data["base"] != (
        latest.version if latest else 0
    ):
        raise ValidationError(
            "Another report or correction exists. Refresh and review the history."
        )
    report = form.save(commit=False)
    report.shift = shift
    report.author = user
    report.version = form.cleaned_data["base"] + 1
    if latest:
        if not report.reason:
            raise ValidationError("Explain why the report needs correction.")
        report.decision = "Pending"
    else:
        shift.filed = now
        shift.zero = report.zero
        shift.save(update_fields=["filed", "zero"])
    report.save()
    log(shift, user, f"Report v{report.version} · {report.decision}")


def review(shift, user, pk, approve, now):
    proposal = shift.reports.filter(decision="Pending").first()
    if not proposal or str(proposal.pk) != pk or user.pk == proposal.author_id:
        raise ValidationError("A different supervisor must review the current proposal.")
    proposal.reviewer = user
    proposal.reviewed = now
    proposal.decision = "Approved" if approve else "Rejected"
    proposal.save(update_fields=["decision", "reviewer", "reviewed"])
    if approve:
        shift.zero = proposal.zero
        shift.save(update_fields=["zero"])
    log(shift, user, f"Correction v{proposal.version} · {proposal.decision}")


def follow(shift, user, action, now, assignee=None):
    if shift.resolved or now < shift.end:
        raise ValidationError("There is no open follow-up.")
    if (
        action == "assign"
        and assignee
        and (not shift.filed or shift.assignee_id)
        and assignee.pk != shift.assignee_id
    ):
        shift.assignee = assignee
        shift.acknowledged = None
        message = f"Assigned to account {assignee.pk}"
    elif action == "acknowledge" and user.pk == shift.assignee_id and not shift.acknowledged:
        shift.acknowledged = now
        message = "Alert acknowledged"
    elif action == "resolve" and shift.filed and shift.acknowledged:
        shift.resolved = now
        message = "Alert resolved"
    else:
        raise ValidationError(
            "Check the assignment, acknowledgement and filed report before continuing."
        )
    shift.save(update_fields=["assignee", "acknowledged", "resolved"])
    log(shift, user, message)
