from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import record
from config.lists import list_controls
from config.pagination import paginate

from .models import Candidate, Lookup, ReferencePack, Tariff, Unit, UnitRevision
from .references import SAMPLE, apply_revision, current_revision, import_tariff, stage
from .views import manager


class Proposal(forms.ModelForm):
    class Meta:
        model = UnitRevision
        fields = ("unit", "after", "reason")
        labels = {"after": "Proposed name", "reason": "Reason for change"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["unit"].queryset = Unit.objects.filter(active=True, code__startswith="SIM-")


class LookupForm(forms.ModelForm):
    class Meta:
        model = Lookup
        fields = ("kind", "code", "label", "active")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["kind"].disabled = True
            self.fields["code"].disabled = True


@manager
def references(request):
    summary = None
    stale = False
    try:
        commit = request.method == "POST" and request.POST.get("action") == "stage"
        summary = stage(commit=commit, actor=request.user)
        if commit:
            messages.success(request, f"Queued {summary['writes']} entries. No offices changed.")
            return redirect("references")
    except (ValueError, OSError):
        stale = True
    packs = ReferencePack.objects.order_by("-pk")
    selected = request.GET.get("pack", "")
    pack = (
        get_object_or_404(packs, pk=selected)
        if selected.isascii() and selected.isdigit() and len(selected) < 19
        else packs.first()
    )
    rows = []
    mode = request.GET.get("filter", "")
    if pack:
        entries = pack.entries.select_related("pack").order_by("-conflict", "key")
        if mode == "conflicts":
            entries = entries.filter(conflict=True)
        elif mode in ("added", "changed", "unchanged"):
            entries = entries.filter(difference=mode)
        elif mode == "pending":
            entries = entries.filter(decision="pending")
        entries, controls = list_controls(
            request,
            entries,
            "Entry name or key",
            ("key__icontains", "data__display_name__icontains", "data__label__icontains"),
            {
                "priority": ("Conflicts first", "-conflict", "key"),
                "key": ("Key A–Z", "key"),
                "reverse": ("Key Z–A", "-key"),
            },
        )
        rows = paginate(request, entries, 15)
        if pack.previous_id:
            previous = {
                item.key: item
                for item in pack.previous.entries.select_related("pack").filter(
                    key__in=[c.key for c in rows]
                )
            }
            for entry in rows:
                entry.old = previous.get(entry.key)
    return render(
        request,
        "references.html",
        dict(
            title="Reference review",
            summary=summary,
            stale=stale,
            pack=pack,
            packs=packs,
            rows=rows,
            mode=mode,
            controls=controls if pack else None,
        ),
    )


@require_POST
@manager
def decide(request, pk):
    item = get_object_or_404(
        Candidate, pk=pk, pack=ReferencePack.objects.order_by("-pk").first(), decision="pending"
    )
    decision = request.POST.get("decision")
    if decision not in ("retained", "flagged") or (item.conflict and decision == "retained"):
        raise Http404
    item.decision = decision
    item.reviewer = request.user
    item.reviewed = timezone.now()
    item.save()
    record(request.user, "Reference " + decision, f"Pack {item.pack_id} · item {pk}")
    messages.success(request, "Review recorded. No operational changes.")
    return redirect("references")


@manager
def revisions(request):
    form = Proposal(request.POST if request.method == "POST" else None)
    if form.is_valid():
        rev = form.save(commit=False)
        if rev.after == rev.unit.name:
            form.add_error("after", "Choose a different name.")
        else:
            rev.before = rev.unit.name
            rev.previous = current_revision(rev.unit)
            rev.proposed_by = request.user
            rev.save()
            record(request.user, "Unit revision proposed", f"{rev.unit.code} · revision {rev.pk}")
            return redirect("revisions")
    rows = UnitRevision.objects.select_related(
        "unit", "approved_by", "proposed_by", "reversed_by"
    ).order_by("-pk")
    rows, controls = list_controls(
        request,
        rows,
        "Unit ID or name",
        ("unit__code__icontains", "before__icontains", "after__icontains"),
        {"newest": ("Newest first", "-pk"), "oldest": ("Oldest first", "pk")},
    )
    return render(
        request,
        "revisions.html",
        dict(title="Unit revisions", controls=controls, form=form, rows=paginate(request, rows)),
    )


@require_POST
@manager
def revise(request, pk):
    revision = get_object_or_404(UnitRevision.objects.select_related("unit", "previous"), pk=pk)
    action = request.POST.get("action")
    if action not in ("approve", "undo"):
        raise Http404
    try:
        apply_revision(revision, request.user, action == "undo")
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
    else:
        messages.success(
            request, "Revision rolled back." if action == "undo" else "Revision approved."
        )
    return redirect("revisions")


@manager
def lookups(request, pk=None):
    item = get_object_or_404(Lookup, pk=pk) if pk else None
    form = LookupForm(request.POST if request.method == "POST" else None, instance=item)
    if form.is_valid():
        value = form.save()
        record(
            request.user,
            "Lookup saved",
            f"{value.kind} · {value.code}",
            changes={"fields": form.changed_data},
        )
        return redirect("lookups")
    values, controls = list_controls(
        request,
        Lookup.objects.all(),
        "Label or code",
        ("label__icontains", "code__icontains"),
        {
            "kind": ("Type and label", "kind", "label"),
            "label": ("Label A–Z", "label"),
            "code": ("Code A–Z", "code"),
        },
    )
    rows = paginate(request, values)
    return render(
        request,
        "lookups.html",
        dict(title="Lookup lists", controls=controls, rows=rows, form=form, editing=item),
    )


@manager
def tariff(request):
    if request.GET.get("sample"):
        return HttpResponse(
            SAMPLE,
            content_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="historical-pct.csv"'},
        )
    if request.method == "POST":
        if "tariff" not in request.FILES:
            messages.error(request, "Select a tariff CSV.")
        else:
            try:
                count = import_tariff(request.FILES["tariff"], request.user)
            except ValidationError as exc:
                messages.error(request, " ".join(exc.messages))
            else:
                messages.success(request, f"Imported {count} new codes.")
        return redirect("tariff")
    rows, controls = list_controls(
        request,
        Tariff.objects.all(),
        "PCT code prefix",
        ("code__startswith",),
        {
            "edition": ("Latest edition", "-edition", "code"),
            "code": ("Code ascending", "code"),
            "reverse": ("Code descending", "-code"),
        },
        limit=32,
    )
    return render(
        request,
        "tariff.html",
        dict(
            title="Tariff references",
            rows=paginate(request, rows, 30),
            q=controls["query"],
            controls=controls,
        ),
    )
