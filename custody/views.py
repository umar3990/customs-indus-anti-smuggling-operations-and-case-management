from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from accounts.models import record
from cases.models import Item
from cases.services import visible as visible_cases
from config.pagination import paginate
from shifts.services import ZONE

from .forms import (
    DiscrepancyAssignForm,
    DiscrepancyResolveForm,
    DispatchForm,
    ExpiryAssignForm,
    ExpiryCompleteForm,
    PackageForm,
    ReceiptForm,
    SealActionForm,
    SealIssueForm,
    StorageForm,
)
from .labels import barcode_svg, label_pdf, qr_svg
from .models import Discrepancy, Dispatch, ExpiryInspection, Package, Seal
from .services import (
    assign_discrepancy,
    complete_expiry_inspection,
    create_package,
    dispatch_package,
    flag_expiry_inspection,
    issue_seal,
    near_expiry_packages,
    packable_items,
    receive_dispatch,
    reconcile_summary,
    record_storage,
    resolve_discrepancy,
    update_seal,
    visible_discrepancies,
    visible_packages,
)


def custody_portal(view):
    @login_required
    @never_cache
    @wraps(view)
    def guarded(request, *args, **kwargs):
        if not request.access.custody:
            raise PermissionDenied
        with timezone.override(ZONE):
            return view(request, *args, **kwargs)

    return guarded


def get_package_or_403(request, code):
    pkg = get_object_or_404(Package, code=code)
    if not visible_packages(request.access).filter(pk=pkg.pk).exists():
        record(request.user, "Custody package access denied", pkg.code, denied=True)
        raise PermissionDenied
    return pkg


@custody_portal
@require_http_methods(["GET", "POST"])
def dashboard(request, ref=None):
    selected = get_object_or_404(visible_cases(request.access), reference=ref) if ref else None
    package_rows = visible_packages(request.access)
    if selected:
        package_rows = package_rows.filter(item__case=selected)
    packages = list(package_rows)
    items = Item.objects.filter(case__in=visible_cases(request.access)).select_related("case")
    if selected:
        items = items.filter(case=selected)
    items = packable_items(items)
    form = PackageForm(request.POST or None, items=items)
    if request.method == "POST":
        if not (request.access.intake or request.access.custody_hq):
            raise PermissionDenied
        if form.is_valid():
            try:
                pkg = create_package(
                    form.cleaned_data["item"],
                    quantity=form.cleaned_data["quantity"],
                    weight=form.cleaned_data["weight"],
                    description=form.cleaned_data["description"],
                    condition=form.cleaned_data["condition"],
                    sensitivity=form.cleaned_data["sensitivity"],
                    expiry=form.cleaned_data["expiry"],
                    user=request.user,
                )
                messages.success(request, f"Package {pkg.code} created.")
                return redirect("custody-package", code=pkg.code)
            except ValidationError as exc:
                form.add_error(None, exc.message)

    pending_dispatches = (
        Dispatch.objects.select_related("package", "destination", "package__item__case")
        .filter(package__in=package_rows, receipt__isnull=True)
        .order_by("-pk")
    )
    discrepancies = visible_discrepancies(request.access).exclude(
        status=Discrepancy.Status.RESOLVED
    )
    if selected:
        discrepancies = discrepancies.filter(receipt__dispatch__package__item__case=selected)
    expiring = near_expiry_packages(packages)
    summary = reconcile_summary(packages)
    page = paginate(request, packages)
    return render(
        request,
        "custody_dashboard.html",
        {
            "title": "Custody and warehouse",
            "selected": selected,
            "case_documents": selected.files.defer("content").order_by("-pk")[:5]
            if selected
            else (),
            "case_events": selected.events.order_by("-pk")[:5] if selected else (),
            "page": page,
            "summary": summary,
            "pending_dispatches": pending_dispatches,
            "discrepancies": discrepancies,
            "expiring": expiring,
            "form": form,
            "can_package": request.access.intake or request.access.custody_hq,
        },
    )


@custody_portal
@require_safe
def lookup(request):
    code = request.GET.get("code", "").strip()
    if not code:
        messages.error(request, "Enter or scan a package ID.")
        return redirect("custody")
    pkg = Package.objects.filter(code__iexact=code).first()
    if not pkg:
        raise Http404("Package not found.")
    if not visible_packages(request.access).filter(pk=pkg.pk).exists():
        record(request.user, "Custody package lookup denied", pkg.code, denied=True)
        raise PermissionDenied
    return redirect("custody-package", code=pkg.code)


@custody_portal
@require_safe
def package_detail(request, code):
    pkg = get_package_or_403(request, code)
    pkg_path = reverse("custody-package", args=[pkg.code])
    return render(
        request,
        "custody_package.html",
        {
            "title": f"Package {pkg.code}",
            "package": pkg,
            "case_access": visible_cases(request.access).filter(pk=pkg.item.case_id).exists(),
            "case": pkg.item.case,
            "qr_svg": qr_svg(request.build_absolute_uri(pkg_path)),
            "barcode_svg": barcode_svg(pkg.code),
            "seals": pkg.seals.select_related("officer").prefetch_related("history"),
            "dispatches": pkg.dispatches.select_related("destination", "sender").all(),
            "movements": pkg.movements.select_related("facility", "actor").all(),
            "inspections": pkg.expiry_inspections.select_related("assignee", "assigned_by").all(),
            "seal_form": SealIssueForm(),
            "seal_action_form": SealActionForm(),
            "dispatch_form": DispatchForm(
                initial={"sent_quantity": pkg.available_to_dispatch or pkg.quantity}
            ),
            "receipt_form": ReceiptForm(),
            "storage_form": StorageForm(
                facility_id=None if request.access.custody_hq else pkg.facility_id,
                initial={
                    "facility": pkg.facility_id,
                    "bay": pkg.bay,
                    "rack": pkg.rack,
                    "quantity": pkg.received_quantity or pkg.quantity,
                },
            ),
            "expiry_form": ExpiryAssignForm(initial={"guidance": pkg.sensitivity}),
            "can_dispatch": request.access.intake or request.access.custody_hq,
            "can_receive": request.access.custodian or request.access.custody_hq,
        },
    )


@custody_portal
@require_safe
def package_label(request, code):
    pkg = get_package_or_403(request, code)
    data = label_pdf(
        pkg, request.user, request.build_absolute_uri(reverse("custody-package", args=[code]))
    )
    response = HttpResponse(data, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="{pkg.code}-label.pdf"'
    return response


@custody_portal
@require_POST
def seal_issue(request, code):
    pkg = get_package_or_403(request, code)
    if not (request.access.intake or request.access.custodian or request.access.custody_hq):
        raise PermissionDenied
    form = SealIssueForm(request.POST)
    if form.is_valid():
        try:
            seal = issue_seal(
                pkg,
                number=form.cleaned_data["number"],
                officer=form.cleaned_data["officer"],
                notes=form.cleaned_data["notes"],
                user=request.user,
            )
            messages.success(request, f"Seal {seal.number} issued.")
        except ValidationError as exc:
            messages.error(request, exc.message)
    else:
        messages.error(request, "Provide a valid seal number.")
    return redirect("custody-package", code=pkg.code)


@custody_portal
@require_POST
def seal_action(request, pk):
    seal = get_object_or_404(Seal.objects.select_related("package"), pk=pk)
    pkg = get_package_or_403(request, seal.package.code)
    if not (request.access.intake or request.access.custodian or request.access.custody_hq):
        raise PermissionDenied
    form = SealActionForm(request.POST)
    if form.is_valid():
        try:
            update_seal(
                seal,
                action=form.cleaned_data["action"],
                replacement_number=form.cleaned_data["replacement_number"],
                notes=form.cleaned_data["notes"],
                user=request.user,
            )
            messages.success(request, f"Seal {seal.number} updated.")
        except ValidationError as exc:
            messages.error(request, exc.message)
    else:
        messages.error(request, "Invalid seal update.")
    return redirect("custody-package", code=pkg.code)


@custody_portal
@require_POST
def dispatch_create(request, code):
    pkg = get_package_or_403(request, code)
    if not (request.access.intake or request.access.custody_hq):
        raise PermissionDenied
    form = DispatchForm(request.POST)
    if form.is_valid():
        try:
            dispatch = dispatch_package(
                pkg,
                destination=form.cleaned_data["destination"],
                sent_quantity=form.cleaned_data["sent_quantity"],
                measurements=form.cleaned_data["measurements"],
                condition=form.cleaned_data["condition"],
                sender_acknowledgement=form.cleaned_data["sender_acknowledgement"],
                user=request.user,
            )
            messages.success(request, f"Dispatched {dispatch.sent_quantity} of {pkg.code}.")
        except ValidationError as exc:
            messages.error(request, exc.message)
    else:
        messages.error(request, "Complete all required dispatch fields.")
    return redirect("custody-package", code=pkg.code)


@custody_portal
@require_POST
def dispatch_receive(request, pk):
    dispatch = get_object_or_404(Dispatch.objects.select_related("package"), pk=pk)
    pkg = get_package_or_403(request, dispatch.package.code)
    if not (request.access.custodian or request.access.custody_hq):
        raise PermissionDenied
    if not request.access.custody_hq and dispatch.destination_id != request.access.posting.unit_id:
        raise PermissionDenied
    form = ReceiptForm(request.POST, request.FILES)
    if form.is_valid():
        try:
            receipt = receive_dispatch(
                dispatch,
                received_quantity=form.cleaned_data["received_quantity"],
                condition=form.cleaned_data["condition"],
                receiver_acknowledgement=form.cleaned_data["receiver_acknowledgement"],
                upload=form.cleaned_data["evidence"],
                user=request.user,
            )
            if hasattr(receipt, "discrepancy"):
                messages.warning(
                    request,
                    f"Receipt recorded with discrepancy ({dispatch.sent_quantity} sent vs {receipt.received_quantity} received).",
                )
            else:
                messages.success(request, f"Receipt recorded for {pkg.code}.")
        except ValidationError as exc:
            messages.error(request, exc.message)
    else:
        messages.error(request, "Complete all required receipt fields.")
    return redirect("custody-package", code=pkg.code)


@custody_portal
@require_http_methods(["GET", "POST"])
def discrepancy_detail(request, pk):
    discrepancy = get_object_or_404(
        Discrepancy.objects.select_related(
            "receipt",
            "receipt__dispatch",
            "receipt__dispatch__package",
            "receipt__dispatch__destination",
            "receipt__receiver",
            "receipt__dispatch__sender",
        ),
        pk=pk,
    )
    if not visible_discrepancies(request.access).filter(pk=discrepancy.pk).exists():
        record(request.user, "Discrepancy access denied", str(discrepancy), denied=True)
        raise PermissionDenied
    assign_form = DiscrepancyAssignForm()
    resolve_form = DiscrepancyResolveForm()
    if request.method == "POST":
        if not request.access.custody_hq:
            raise PermissionDenied
        if request.POST.get("intent") == "assign":
            assign_form = DiscrepancyAssignForm(request.POST)
            if assign_form.is_valid():
                try:
                    assign_discrepancy(
                        discrepancy,
                        assignee=assign_form.cleaned_data["assignee"],
                        user=request.user,
                    )
                    messages.success(request, "Discrepancy follow-up assigned.")
                    return redirect("custody-discrepancy", pk=discrepancy.pk)
                except ValidationError as exc:
                    messages.error(request, exc.message)
        else:
            resolve_form = DiscrepancyResolveForm(request.POST, request.FILES)
            if resolve_form.is_valid():
                try:
                    resolve_discrepancy(
                        discrepancy,
                        resolution=resolve_form.cleaned_data["resolution"],
                        reinspection_notes=resolve_form.cleaned_data["reinspection_notes"],
                        upload=resolve_form.cleaned_data["evidence"],
                        user=request.user,
                    )
                    messages.success(request, "Discrepancy resolved.")
                    return redirect("custody-discrepancy", pk=discrepancy.pk)
                except ValidationError as exc:
                    messages.error(request, exc.message)
    return render(
        request,
        "custody_discrepancy.html",
        {
            "title": f"Discrepancy {discrepancy.receipt.dispatch.package.code}",
            "discrepancy": discrepancy,
            "package": discrepancy.receipt.dispatch.package,
            "assign_form": assign_form,
            "resolve_form": resolve_form,
            "can_resolve": request.access.custody_hq,
        },
    )


@custody_portal
@require_POST
def storage_record(request, code):
    pkg = get_package_or_403(request, code)
    if not (request.access.custodian or request.access.custody_hq):
        raise PermissionDenied
    if not request.access.custody_hq and pkg.facility_id != request.access.posting.unit_id:
        raise PermissionDenied
    form = StorageForm(
        request.POST, facility_id=None if request.access.custody_hq else pkg.facility_id
    )
    if form.is_valid():
        try:
            record_storage(
                pkg,
                facility=form.cleaned_data["facility"],
                bay=form.cleaned_data["bay"],
                rack=form.cleaned_data["rack"],
                quantity=form.cleaned_data["quantity"],
                notes=form.cleaned_data["notes"],
                user=request.user,
            )
            messages.success(request, f"Storage updated for {pkg.code}.")
        except ValidationError as exc:
            messages.error(request, exc.message)
    else:
        messages.error(request, "Complete all required storage fields.")
    return redirect("custody-package", code=pkg.code)


@custody_portal
@require_POST
def expiry_assign(request, code):
    pkg = get_package_or_403(request, code)
    if not (request.access.custodian or request.access.custody_hq):
        raise PermissionDenied
    form = ExpiryAssignForm(request.POST)
    if form.is_valid():
        flag_expiry_inspection(
            pkg,
            assignee=form.cleaned_data["assignee"],
            guidance=form.cleaned_data["guidance"],
            notes=form.cleaned_data["notes"],
            user=request.user,
        )
        messages.success(request, f"Expiry inspection assigned for {pkg.code}.")
    else:
        messages.error(request, "Invalid expiry inspection details.")
    return redirect("custody-package", code=pkg.code)


@custody_portal
@require_POST
def expiry_complete(request, pk):
    inspection = get_object_or_404(ExpiryInspection.objects.select_related("package"), pk=pk)
    pkg = get_package_or_403(request, inspection.package.code)
    if not (request.access.custodian or request.access.custody_hq):
        raise PermissionDenied
    form = ExpiryCompleteForm(request.POST)
    if form.is_valid():
        try:
            complete_expiry_inspection(
                inspection, notes=form.cleaned_data["notes"], user=request.user
            )
            messages.success(request, "Expiry inspection recorded.")
        except ValidationError as exc:
            messages.error(request, exc.message)
    else:
        messages.error(request, "Record inspection notes.")
    return redirect("custody-package", code=pkg.code)
