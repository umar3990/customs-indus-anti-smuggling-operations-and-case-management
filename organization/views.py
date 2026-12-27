import secrets
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import record
from config.lists import list_controls
from config.pagination import paginate

from .forms import OfficerForm, PostingForm, UnitForm, UploadForm
from .intake import HEADER, parse, preview
from .models import FACILITIES, LEAVES, STATIONS, Officer, Posting, ReferencePack, Unit
from .services import assign, change_status, serialize_changes, visible_people, visible_units


def manager(view):
    @login_required
    @transaction.atomic
    @wraps(view)
    def protect(request, *args, **kwargs):
        if not request.access.manage_units:
            raise PermissionDenied
        if request.method == "POST":
            serialize_changes()
        return view(request, *args, **kwargs)

    return protect


def scoped(request, people):
    if not request.access.organization:
        raise PermissionDenied
    return (visible_people if people else visible_units)(request.access)


def indus_directory(request, directory):
    if not request.access.all_units:
        raise PermissionDenied
    pack = ReferencePack.objects.order_by("-pk").first()
    if not pack:
        raise Http404
    stations = directory == "stations"
    rows = pack.entries.select_related("pack")
    if stations:
        rows = rows.filter(data__source_id="indus26", data__kind__in=["DES", "MES", "MIXED"])
        field = "data__display_name"
    else:
        rows = rows.filter(data__source_id="office25", key__in=["multan", "general"])
        field = "data__label"
    rows, controls = list_controls(
        request,
        rows,
        "Station name" if stations else "Office name",
        (field + "__icontains",),
        {"source": ("Source order", "key"), "name": ("Name A–Z", field)},
    )
    record(request.user, "Indus directory viewed", target=directory)
    return render(
        request,
        "indus_directory.html",
        dict(
            title="Indus stations" if stations else "Indus offices",
            directory=directory,
            stations=stations,
            controls=controls,
            page=paginate(request, rows),
        ),
    )


@login_required
def network(request, people=False):
    rows = scoped(request, people)
    directory = request.GET.get("directory")
    if not people and directory in ("stations", "offices"):
        return indus_directory(request, directory)
    rows, controls = list_controls(
        request,
        rows,
        "Name or ID",
        ("name__icontains", "code__icontains"),
        {
            "name": ("Name A–Z", "name", "code"),
            "reverse": ("Name Z–A", "-name", "code"),
            "code": ("ID ascending", "code"),
            "descending": ("ID descending", "-code"),
        },
    )
    kind = request.GET.get("kind", "")
    status = request.GET.get("status", "")
    if status in ["active", "inactive"]:
        rows = rows.filter(active=status == "active")
    if not people:
        if kind == "stations":
            rows = rows.filter(kind__in=STATIONS)
        elif kind == "facilities":
            rows = rows.filter(kind__in=FACILITIES)
        elif kind == "offices":
            rows = rows.exclude(kind__in=LEAVES)
        if kind in Unit.Kind.values:
            rows = rows.filter(kind=kind)
        rows = rows.select_related("parent").annotate(
            team=Count("postings", filter=Q(postings__ended=None))
        )
    else:
        rows = rows.prefetch_related("postings__unit")
    record(request.user, "Roster viewed" if people else "Office directory viewed")
    return render(
        request,
        "network.html",
        dict(
            has_directory=not people
            and request.access.all_units
            and ReferencePack.objects.exists(),
            title="Personnel" if people else "Organization",
            people=people,
            page=paginate(request, rows, 25),
            q=controls["query"],
            controls=controls,
            status=status,
            kind=kind,
            kinds=Unit.Kind.choices,
        ),
    )


@login_required
def detail(request, pk, people=False):
    item = get_object_or_404(scoped(request, people), pk=pk)
    posts = item.postings.select_related("officer", "unit", "assigned_by")
    current = posts.filter(ended=None)
    history = posts.filter(ended__isnull=False) if request.access.all_units else []
    children = [] if people else visible_units(request.access).filter(parent=item)
    record(request.user, "Officer viewed" if people else "Unit viewed", item.code)
    return render(
        request,
        "unit_detail.html",
        dict(
            title=item.name,
            item=item,
            people=people,
            current=paginate(request, current.order_by("-started", "-pk"), key="assigned"),
            history=paginate(
                request,
                history.order_by("-started", "-pk") if request.access.all_units else [],
                key="history",
            ),
            children=paginate(request, children, key="units"),
            posting=PostingForm() if people and request.access.manage_units else None,
        ),
    )


@manager
def edit(request, pk=None, people=False):
    model, form_class = (Officer, OfficerForm) if people else (Unit, UnitForm)
    item = get_object_or_404(model, pk=pk) if pk else None
    form = form_class(request.POST if request.method == "POST" else None, instance=item)
    label = "officer" if people else "unit"
    if form.is_valid():
        saved = form.save()
        record(
            request.user,
            label.capitalize() + (" updated" if pk else " created"),
            saved.code,
            changes={"fields": form.changed_data},
        )
        messages.success(request, "Record saved.")
        return redirect("person" if people else "unit", pk=saved.pk)
    return render(
        request,
        "network_form.html",
        dict(title=("Edit " if pk else "Add ") + label, form=form, people=people),
    )


@require_POST
@manager
def toggle(request, pk, action, people=False):
    if action not in ("activate", "deactivate"):
        raise Http404
    item = get_object_or_404(Officer if people else Unit, pk=pk)
    active = action == "activate"
    if item.active != active:
        try:
            change_status(item, active, request.user)
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
        else:
            messages.success(
                request, "Activated." if active else "Deactivated. Current postings have ended."
            )
    return redirect("person" if people else "unit", pk=pk)


@require_POST
@manager
def posting(request, pk):
    person = get_object_or_404(Officer, pk=pk)
    form = PostingForm(request.POST)
    if form.is_valid():
        try:
            assign(person, actor=request.user, **form.cleaned_data)
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
        else:
            messages.success(request, "Posting saved.")
    else:
        messages.error(request, "Choose an active unit and a valid duty.")
    return redirect("person", pk=pk)


@manager
def sample(request):
    return HttpResponse(
        ",".join(HEADER) + "\r\nIND-101,Raheel Ahmed,Inspector,SIM-DES1\r\n",
        content_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="roster-template.csv"'},
    )


@manager
def upload(request):
    form = UploadForm()
    results = []
    token = ""
    if request.method == "POST":
        rows = None
        pending = request.session.pop("roster_preview", None)
        committing = "confirm" in request.POST
        if committing:
            if not pending or request.POST["confirm"] != pending["token"]:
                messages.error(request, "Preview expired. Upload the file again.")
                return redirect("roster-import")
            rows = pending["rows"]
        else:
            form = UploadForm(request.POST, request.FILES)
            if form.is_valid():
                try:
                    rows = parse(form.cleaned_data["roster"])
                except ValidationError as exc:
                    form.add_error("roster", exc)
        if rows:
            results = preview(rows)
            if not any(row["issue"] for row in results):
                if committing:
                    added = 0
                    for row in results:
                        if row["skip"]:
                            continue
                        row["person"].save()
                        assign(row["person"], row["unit"], Posting.Duty.MEMBER, request.user)
                        added += 1
                    record(request.user, "Roster imported", f"{added} added")
                    messages.success(request, f"Added {added} · Unchanged {len(rows) - added}")
                    return redirect("roster")
                token = secrets.token_urlsafe(24)
                request.session["roster_preview"] = {"token": token, "rows": rows}
    return render(
        request,
        "roster_import.html",
        dict(title="Import personnel", form=form, results=results, token=token),
    )


@require_POST
@manager
def end_posting(request, pk, posting_id):
    from django.utils import timezone

    posting = get_object_or_404(
        Posting.objects.select_related("officer", "unit"),
        pk=posting_id,
        officer_id=pk,
        ended=None,
    )
    posting.ended = timezone.now()
    posting.save(update_fields=["ended"])
    record(request.user, "Posting ended", f"Officer {posting.officer.code} · {posting.unit.code}")
    messages.success(request, "Posting ended. The officer remains on the roster.")
    return redirect("person", pk=pk)
