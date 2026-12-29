"""Collector intake reporting. Each visible event belongs to at most one duty shift."""

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from functools import lru_cache

from django import forms
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Prefetch
from django.http import HttpResponse
from django.shortcuts import render
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from accounts.models import record
from config.pagination import paginate
from organization.models import STATIONS, Lookup, Unit
from shifts.models import Report, Shift
from shifts.services import ZONE, local_day
from tools.reference_pack import ROOT
from tools.reference_pack import rows as reference_rows

from .models import Case
from .services import branded_pdf, visible

PERIODS = {
    "recent": "Last 7 days",
    "today": "Today",
    "yesterday": "Yesterday",
    "week": "This week",
    "month": "This month",
    "quarter": "This quarter",
    "year": "Calendar year",
    "fy": "Financial year (Jul–Jun)",
    "custom": "Custom dates",
}
STAGES = {"submitted": "Submitted cases", "draft": "Draft", "all": "All intake stages"}
DAY = timedelta(days=1)


def period(key, today):
    start = {
        "recent": today - 6 * DAY,
        "today": today,
        "yesterday": today - DAY,
        "week": today - timedelta(days=today.weekday()),
        "month": today.replace(day=1),
        "quarter": date(today.year, 1 + 3 * ((today.month - 1) // 3), 1),
        "year": date(today.year, 1, 1),
        "fy": date(today.year - int(today.month < 7), 7, 1),
    }[key]
    return start, start if key == "yesterday" else today


class Filters(forms.Form):
    period = forms.ChoiceField(choices=PERIODS)
    first = forms.DateField(
        label="Custom start", required=False, widget=forms.DateInput(attrs={"type": "date"})
    )
    last = forms.DateField(
        label="Custom end", required=False, widget=forms.DateInput(attrs={"type": "date"})
    )
    region = forms.ModelChoiceField(
        Unit.objects.filter(kind="REGION"), required=False, empty_label="All regions"
    )
    station = forms.ModelChoiceField(
        Unit.objects.filter(kind__in=STATIONS), required=False, empty_label="All stations"
    )
    shift = forms.ChoiceField(required=False)
    kind = forms.ChoiceField(
        label="Operation", choices=[("", "All operations"), *Case.Kind.choices], required=False
    )
    stage = forms.ChoiceField(choices=STAGES)
    category = forms.ModelChoiceField(
        Lookup.objects.filter(kind="goods").order_by("label"),
        required=False,
        empty_label="All goods",
    )

    def __init__(self, params, station_codes=None):
        data = params.copy()
        data.setdefault("period", "recent")
        data.setdefault("stage", "submitted")
        super().__init__(data)
        stations = Unit.objects.filter(kind__in=STATIONS)
        if station_codes is not None:
            stations = stations.filter(code__in=station_codes)
        self.fields["station"].queryset = stations
        self.fields["shift"].choices = [("", "All shifts")] + [
            (s, s) for s in Shift.objects.order_by("name").values_list("name", flat=True).distinct()
        ]

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        if data["period"] == "custom":
            start, end = data["first"], data["last"]
            if (
                not start
                or not end
                or not 0 <= (end - start).days <= 365
                or start.year < 1900
                or end.year > 9998
            ):
                raise forms.ValidationError(
                    "Choose a start and end date covering up to 366 days, from 1900 through 9998."
                )
        else:
            data["first"], data["last"] = period(data["period"], local_day())
        return data


@dataclass
class Totals:
    counts: Counter = field(default_factory=Counter)
    amounts: Counter = field(default_factory=Counter)
    missing: int = 0
    late: int = 0

    def add(self, other):
        self.counts.update(other.counts)
        self.amounts.update(other.amounts)
        self.missing += other.missing
        self.late += other.late

    @property
    def count(self):
        return self.counts["detention"] + self.counts["seizure"]

    @property
    def goods(self):
        return self.amounts["detention"] + self.amounts["seizure"]

    @property
    def transport(self):
        return self.amounts["Detained"] + self.amounts["Seized"]

    @property
    def total(self):
        return self.goods + self.transport


@dataclass
class Duty:
    station: Unit
    day: date
    shift: Shift | None
    lines: list = field(default_factory=list)
    totals: Totals = field(default_factory=Totals)
    state: str = ""
    report: Report | None = None

    def compare(self, now, filtered):
        if not self.shift:
            return "Unscheduled"
        if not self.report:
            if now < self.shift.start:
                return "Scheduled"
            if now < self.shift.end:
                return "In progress"
            return "Overdue" if self.shift.due and now >= self.shift.due else "Missing"
        if filtered:
            return "Filed · filtered"
        if any(not c.submitted for c in self.lines):
            return "Draft included · no comparison"
        r = self.report
        t = self.totals
        if (r.cases, r.detentions, r.seizures) != (
            t.count,
            t.counts["detention"],
            t.counts["seizure"],
        ):
            return "Review difference"
        return "Confirmed zero" if r.zero else "Matched"


def cost(case, category, shift):
    items = [g for g in case.goods.all() if not category or g.category_id == category.pk]
    if category and not items:
        return None
    totals = Totals()
    totals.counts[case.kind] += 1
    totals.counts["submitted" if case.submitted else "draft"] += 1
    totals.late = int(bool(shift and case.entered >= shift.end))
    totals.missing = int(not items)
    for item in items:
        totals.missing += int(item.value is None)
        totals.amounts[case.kind] += item.value or Decimal(0)
    vehicles = list(case.vehicles.all())
    for vehicle in vehicles:
        if vehicle.status in ("Detained", "Seized"):
            totals.missing += int(vehicle.value is None)
            totals.amounts[vehicle.status] += vehicle.value or Decimal(0)
            totals.counts[vehicle.status] += 1
    case.totals = totals
    case.items_selected = items
    case.transport_selected = vehicles
    return totals


def summary(access, f, station_codes=None):
    first, last = f["first"], f["last"]
    start = datetime.combine(first, time.min, ZONE)
    stop = datetime.combine(last + DAY, time.min, ZONE)
    units = Unit.objects.filter(kind__in=STATIONS).select_related(
        "parent", "parent__parent", "parent__parent__parent"
    )
    if station_codes is not None:
        units = units.filter(code__in=station_codes)
    if f["station"]:
        units = units.filter(pk=f["station"].pk)
    stations = {u.pk: u for u in units}
    shifts = (
        Shift.objects.filter(station_id__in=stations, day__range=(first - DAY, last))
        .order_by("start", "pk")
        .prefetch_related(
            Prefetch(
                "reports",
                Report.objects.filter(decision__in=["Submitted", "Approved"])
                .order_by("-version")
                .only("shift_id", "cases", "detentions", "seizures", "zero"),
                to_attr="accepted",
            )
        )
    )
    times = defaultdict(list)
    duties = {}
    now = timezone.now()
    scoped = {
        u.pk: u
        for u in stations.values()
        if u.active and (not f["region"] or u.region == f["region"])
    }
    for shift in shifts:
        times[shift.station_id, shift.day].append(shift)
        if (
            shift.day < first
            or (f["shift"] and shift.name != f["shift"])
            or (f["region"] and shift.region_id != f["region"].pk)
        ):
            continue
        station = stations[shift.station_id]
        scoped[station.pk] = station
        duties[shift.pk] = Duty(station, shift.day, shift, report=next(iter(shift.accepted), None))
    cases = (
        visible(access)
        .filter(station_id__in=stations, occurred__gte=start, occurred__lt=stop + DAY)
        .prefetch_related("goods", "vehicles")
        .order_by("occurred", "pk")
    )
    if f["kind"]:
        cases = cases.filter(kind=f["kind"])
    if f["region"]:
        cases = cases.filter(region=f["region"])
    categories = Counter()
    station_categories = defaultdict(Counter)
    category_names = {}
    stages = Counter()
    case_day = timezone.localdate
    for case in cases:
        day = case_day(case.occurred, ZONE)
        shift = next(
            (
                s
                for d in (day - DAY, day)
                for s in times.get((case.station_id, d), [])
                if s.start <= case.occurred < s.end
            ),
            None,
        )
        if shift and (
            f["shift"] and shift.name != f["shift"] or shift.pk not in duties and shift.day < first
        ):
            continue
        if not shift and (f["shift"] or day > last):
            continue
        duty = duties.get(shift.pk) if shift else None
        if duty is None:
            station = stations[case.station_id]
            scoped[station.pk] = station
            duty = duties.setdefault((station.pk, day), Duty(station, day, None))
        if case.submitted:
            stages["submitted"] += 1
        else:
            stages["draft"] += 1
        include = (
            f["stage"] == "all"
            or f["stage"] == "submitted"
            and bool(case.submitted)
            or f["stage"] == "draft"
            and not case.submitted
        )
        if include:
            line = cost(case, f["category"], shift)
            if line:
                duty.totals.add(line)
                duty.lines.append(case)
                station_categories[case.station_id].update(
                    {i.category_label for i in case.items_selected}
                )
                if case.submitted:
                    names = {i.category_id: i.category_label for i in case.items_selected}
                    category_names.update(names)
                    categories.update(names.keys())
    filtered = bool(f["category"] or f["kind"] or f["stage"] != "submitted")
    rows = sorted(
        duties.values(),
        key=lambda d: (
            d.station.name,
            -d.day.toordinal(),
            d.shift.start if d.shift else stop + DAY,
        ),
    )
    total = Totals()
    states = Counter()
    for station in scoped.values():
        station.totals = Totals()
        station.states = Counter()
        station.shifts = Counter()
    for duty in rows:
        duty.state = duty.compare(now, filtered)
        states[duty.state] += 1
        station = duty.station
        station.states[duty.state] += 1
        station.shifts[duty.shift.name if duty.shift else "Unscheduled"] += duty.totals.count
        station.totals.add(duty.totals)
        total.add(duty.totals)
    names = sorted({n for s in scoped.values() for n in s.shifts})
    for station in scoped.values():
        station.leading_category = next(
            iter(station_categories[station.pk].most_common(1)), (None, 0)
        )[0]
        station.confirmed_zero = station.states["Confirmed zero"]
        station.cells = [(n, station.shifts.get(n)) for n in names]
        station.gaps = station.states["Overdue"] + station.states["Missing"]
        station.differences = station.states["Review difference"]
    return dict(
        rows=rows,
        stages=stages,
        stage_max=max(1, sum(stages.values())),
        stations=sorted(scoped.values(), key=lambda u: (-u.totals.count, u.name)),
        names=names,
        total=total,
        filtered=filtered,
        missing=states["Overdue"] + states["Missing"],
        differences=states["Review difference"],
        zeros=states["Confirmed zero"],
        unscheduled=states["Unscheduled"],
        categories=[(k, category_names[k], n) for k, n in categories.most_common()],
        generated=now,
        f=f,
        stage=STAGES[f["stage"]],
        kind=dict(Case.Kind.choices).get(f["kind"], "All operations"),
    )


def safe(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def spreadsheet(data):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="indus-station-report.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(
        [
            "Internal training report",
            data["caption"],
            data["generated"].astimezone(ZONE).isoformat(),
        ]
    )
    writer.writerow(
        [
            "Station",
            "Duty date",
            "Shift",
            "Return",
            "Case",
            "Stage",
            "Operation",
            "Detained goods PKR",
            "Seized goods PKR",
            "Detained vehicles PKR",
            "Seized vehicles PKR",
            "Missing estimates",
            "Late entries",
            "Goods",
            "Transport",
        ]
    )
    for row in data["rows"]:
        for case in row.lines or [None]:
            t = case.totals if case else Totals()
            fields = [
                row.station.name,
                row.day,
                row.shift.name if row.shift else "Unscheduled",
                row.state,
                case.code if case else "",
                ("Submitted" if case.submitted else "Draft") if case else "",
                case.get_kind_display() if case else "",
                *(t.amounts[k] for k in ("detention", "seizure", "Detained", "Seized")),
                t.missing,
                t.late,
                ", ".join(i.description for i in case.items_selected) if case else "",
                ", ".join(v.registration for v in case.transport_selected) if case else "",
            ]
            writer.writerow([safe(v) for v in fields])
    return response


@lru_cache(maxsize=1)
def corridor_references():
    entries = reference_rows(
        ROOT, "station_mentions", "source_id table_row entry kind display_name review_note"
    )
    # Public-register groups arranged along an illustrative north-to-south corridor.
    groups = {"6": 0, "4": 1, "3": 2, "1": 3}
    return sorted(
        (row for row in entries if row["source_id"] == "indus26"),
        key=lambda row: (groups.get(row["table_row"], 4), row["entry"]),
    )


STATEMENT_COLUMNS = (
    "Serial",
    "Occurrence (PKT)",
    "Information / routine check",
    "Modus operandi",
    "Goods and quantity",
    "Estimated goods value (PKR)",
    "Loading place / destination",
    "Route travelled",
    "Arrest particulars",
    "Vehicle · section 2(s)",
    "Vehicle · section 157(2)",
    "Shift in-charge",
)


def station_statement(corridor, duties):
    sections = []
    for ref in corridor:
        lines = []
        serial = 0
        for duty in duties[ref["code"]]:
            label = f"{duty.day} · {duty.shift.name if duty.shift else 'Unscheduled'}"
            for case in duty.lines:
                serial += 1
                goods = "; ".join(
                    f"{item.description} · {item.quantity} {item.unit_label}"
                    for item in case.items_selected
                )
                values = [i.value for i in case.items_selected if i.value is not None]
                cells = [
                    serial,
                    case.occurred.astimezone(ZONE).strftime("%d %b %Y %H:%M"),
                    "—",
                    "—",
                    goods or "Inventory pending",
                    str(sum(values)) if values else "—",
                    "—",
                    "—",
                    "—",
                    "—",
                    "—",
                    "—",
                ]
                lines.append((label, f"{duty.state} · {case.code}", cells))
            if not duty.lines:
                lines.append((label, duty.state, ["—"] * len(STATEMENT_COLUMNS)))
        if not lines:
            state = (
                "No matching duty or case" if ref["station"] else "No linked return in selection"
            )
            lines.append(("—", state, ["—"] * len(STATEMENT_COLUMNS)))
        sections.append({"name": ref["display_name"], "lines": lines})
    return sections


@login_required
@never_cache
@require_safe
@timezone.override(ZONE)
def dashboard(request):
    control = request.GET.get("view") == "control"
    if control and not (request.access.control_view or request.access.command_view):
        raise PermissionDenied
    if not control and not request.access.command_view:
        raise PermissionDenied
    references = {
        f"{ref['source_id']}-{ref['table_row']}-{ref['entry']}".upper(): ref
        for ref in corridor_references()
    }
    active_stations = Unit.objects.filter(kind__in=STATIONS, active=True)
    has_indus_ref = active_stations.filter(code__in=references).exists()
    extra_station_count = active_stations.exclude(code__in=references).count()
    has_custom_stations = (
        active_stations.exclude(code__in=references).exclude(code__startswith="SIM-").exists()
    )
    requested_layer = request.GET.get("map_layer")
    if requested_layer == "reporting":
        reporting = True
    elif requested_layer == "corridor":
        reporting = False
    else:
        reporting = has_custom_stations and not has_indus_ref
    form = Filters(request.GET, station_codes=None if reporting else references.keys())
    context = {
        "form": form,
        "title": "Control Room" if control else "Collector dashboard",
        "view": "control" if control else "collector",
        "extra_station_count": extra_station_count,
        "reporting_layer": reporting,
        "requested_layer": requested_layer or "",
        "active_station_count": active_stations.count(),
        "has_indus_ref": has_indus_ref,
    }
    if not form.is_valid():
        return render(request, "command.html", context, status=400)
    f = form.cleaned_data
    data = summary(request.access, f, None if reporting else references.keys())
    view = request.GET.get("view", "collector")
    if view == "control" and not (request.access.control_view or request.access.command_view):
        raise PermissionDenied
    control = view == "control"
    data["view"] = "control" if control else "collector"
    data["control_count"] = data["missing"] + data["differences"] + data["stages"].get("draft", 0)
    data["caption"] = " · ".join(
        map(
            str,
            [
                f["first"],
                f["last"],
                f["region"] or "All regions",
                f["station"] or "All stations",
                f["shift"] or "All shifts",
                data["kind"],
                data["stage"],
                f["category"] or "All goods",
            ],
        )
    )
    data["reporting_layer"] = reporting
    data["requested_layer"] = requested_layer or ""
    data["active_station_count"] = active_stations.count()
    data["extra_station_count"] = extra_station_count
    data["has_indus_ref"] = has_indus_ref
    scoped_units = {station.code: station for station in data["stations"]}
    duties = defaultdict(list)
    for duty in data["rows"]:
        duties[duty.station.code].append(duty)
    data["corridor"] = []
    for key, ref in references.items():
        data["corridor"].append(dict(ref, code=key, station=scoped_units.get(key)))
    data["statement_columns"] = STATEMENT_COLUMNS
    statement_rows = (
        [
            {"code": site.code, "display_name": site.name, "station": site}
            for site in data["stations"]
        ]
        if reporting
        else data["corridor"]
    )
    data["statement"] = station_statement(statement_rows, duties)
    export = request.GET.get("export")
    if export == "statement-csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="indus-shift-statement.csv"'
        response.write("\ufeff")
        writer = csv.writer(response)
        writer.writerow(["Indus headquarters shift statement", safe(data["caption"])])
        writer.writerow(["Station", "Duty date / shift", "Return status", *STATEMENT_COLUMNS])
        for station in data["statement"]:
            for duty, state, cells in station["lines"]:
                writer.writerow([safe(v) for v in [station["name"], duty, state, *cells]])
        record(request.user, "Headquarters statement exported", "CSV")
        return response
    if export == "statement-pdf":
        if sum(len(site["lines"]) for site in data["statement"]) > 1000:
            form.add_error(None, "Select a shorter period for PDF, or download the statement CSV.")
            return render(request, "command.html", context, status=400)
        html = render_to_string("shift_statement_paper.html", data)
        record(request.user, "Headquarters statement exported", "PDF")
        return HttpResponse(
            branded_pdf(html),
            content_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="indus-shift-statement.pdf"'},
        )
    if export == "csv":
        record(request.user, "Station report exported", "CSV")
        return spreadsheet(data)
    if export == "pdf":
        if len(data["rows"]) + data["total"].count > 1000:
            form.add_error(
                None,
                "For a PDF choose a shorter period or one station. CSV includes the full period.",
            )
            return render(request, "command.html", context, status=400)
        html = render_to_string("command_paper.html", data | {"user": request.user})
        response = HttpResponse(branded_pdf(html), content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="indus-station-report.pdf"'
        record(request.user, "Station report exported", "PDF")
        return response
    record(request.user, "Control Room viewed" if control else "Collector dashboard viewed")
    groups = {
        "activity": ("With cases", lambda row: row.totals.count),
        "missing": ("Missing or overdue", lambda row: row.state in ("Missing", "Overdue")),
        "difference": ("Review differences", lambda row: row.state == "Review difference"),
        "zero": ("Confirmed zero", lambda row: row.state == "Confirmed zero"),
        "unscheduled": ("Unscheduled", lambda row: not row.shift),
    }
    rows = data["rows"]
    focus = request.GET.get("focus")
    context["focus_label"] = "All shifts"
    if focus in groups:
        context["focus_label"], matches = groups[focus]
        rows = [row for row in rows if matches(row)]
    page = paginate(request, rows, 25)
    return render(request, "command.html", context | data | {"page": page})
