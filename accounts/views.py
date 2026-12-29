from functools import wraps
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.db import IntegrityError, connection, transaction
from django.db.models import Prefetch, Value
from django.db.models.functions import Concat
from django.forms.models import model_to_dict
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_POST

from config.lists import list_controls
from config.pagination import paginate
from organization.models import Posting

from .forms import (
    AccountForm,
    AssignmentForm,
    ChangePasswordForm,
    CreateAccountForm,
    ProfileForm,
    ResetPasswordForm,
    RoleForm,
)
from .models import AccessState, Event, Role, record

User = get_user_model()


def administrator(view):
    @login_required
    @wraps(view)
    def protected(request, *args, **kwargs):
        if not request.access.technical:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return protected


def ordinary(pk, lock=False):
    users = User.objects.filter(is_superuser=False, is_staff=False)
    return get_object_or_404(users.select_for_update() if lock else users, pk=pk)


def _safe_next(request):
    target = request.POST.get("next") or request.GET.get("next") or ""
    if not target or not url_has_allowed_host_and_scheme(
        url=target,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return ""
    if urlsplit(target).path in (reverse("login"), reverse("logout"), reverse("password")):
        return ""
    return target


def editor(request, title, form, action, target=None, note="", next_url=""):
    return render(
        request,
        "account_form.html",
        {
            "title": title,
            "form": form,
            "action": action,
            "target": target,
            "note": note,
            "next": next_url,
        },
    )


@login_required
def directory(request):
    if not request.access.directory:
        raise PermissionDenied
    if request.method != "GET":
        raise PermissionDenied
    record(request.user, "Directory viewed")
    users = User.objects.filter(is_superuser=False, is_staff=False).order_by("username")
    status = request.GET.get("status", "")
    users, controls = list_controls(
        request,
        users.annotate(full=Concat("first_name", Value(" "), "last_name")),
        "Name or username",
        ("username__icontains", "full__icontains"),
        {
            "username": ("Username A–Z", "username"),
            "reverse": ("Username Z–A", "-username"),
            "name": ("Full name", "first_name", "last_name"),
            "recent": ("Newest accounts", "-date_joined"),
        },
        limit=150,
    )
    if status in ("active", "inactive"):
        users = users.filter(is_active=status == "active")
    if request.access.technical:
        users = users.select_related("accessstate", "officer").prefetch_related(
            "accessstate__roles",
            Prefetch(
                "officer__postings",
                queryset=Posting.objects.select_related("unit").filter(
                    ended=None, unit__active=True
                ),
            ),
        )
    page = paginate(request, users, 20)
    if request.access.technical:
        for account in page.object_list:
            try:
                state = account.accessstate
            except ObjectDoesNotExist:
                state = None
            try:
                officer_record = account.officer
            except ObjectDoesNotExist:
                officer_record = None
            assigned_roles = sorted(r.name for r in state.roles.all()) if state else []
            posting = officer_record.current if officer_record else None
            account.role_summary = ", ".join(assigned_roles)
            account.posting_summary = (
                f"{posting.unit.name} · {posting.get_duty_display()}"
                if posting
                else (state.office if state and state.office else "")
            )
            account.officer_meta = (
                f"{officer_record.code} · {officer_record.designation}"
                if officer_record
                else account.email
            )
            account.temp_password = bool(state and state.temporary)
    return render(
        request,
        "directory.html",
        {
            "page": page,
            "query": controls["query"],
            "controls": controls,
            "status": status,
            "presentation_setup": request.access.technical
            and settings.APP_ENV in ("local", "demo"),
        },
    )


def lock_usernames():
    # Serialize case-insensitive checks across directory creation and renaming.
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext('accounts.username'))")


@sensitive_post_parameters()
@administrator
@require_http_methods(["GET", "POST"])
@transaction.atomic
def create(request):
    if request.method == "POST":
        lock_usernames()
    form = CreateAccountForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        try:
            with transaction.atomic():
                user = form.save()
                AccessState.objects.create(user=user, temporary=True)
                record(request.user, "Account created", f"Account {user.pk}")
        except IntegrityError:
            if not User.objects.filter(username=form.cleaned_data["username"]).exists():
                raise
            form.add_error("username", "This username is already in use.")
        else:
            messages.success(request, "Account created. Share the temporary password privately.")
            return redirect("detail", pk=user.pk)
    return editor(
        request,
        "Create account",
        form,
        "Create account",
        note="The officer must replace the temporary password on first sign-in.",
    )


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def profile(request, pk=None):
    if pk is not None and not request.access.technical:
        raise PermissionDenied
    posting = request.method == "POST"
    user = ordinary(pk, posting) if pk is not None else request.user
    if pk and not posting:
        record(request.user, "Account viewed", f"Account {pk}")
    form_class = AccountForm if pk else ProfileForm
    data = request.POST.copy() if posting else None
    original = user.username
    if pk and posting:
        lock_usernames()
        data.setdefault("username", original)
    form = form_class(data, instance=user)
    if form.is_valid():
        user.save(update_fields=form_class.Meta.fields)
        changes = {"fields": form.changed_data}
        if user.username != original:
            changes["username"] = {"from": original, "to": user.username}
        record(
            request.user,
            "Account edited" if pk else "Profile edited",
            f"Account {user.pk}",
            changes=changes,
        )
        messages.success(request, "Changes saved.")
        return redirect(request.path)
    user.username = original
    return editor(
        request,
        "Account details" if pk else "My profile",
        form,
        "Save changes",
        target=user if pk else None,
        note="If you change the username, tell the officer which name to use at sign-in."
        if pk
        else "",
    )


@administrator
@require_POST
@transaction.atomic
def status(request, pk, active):
    user = ordinary(pk, True)
    if user.is_active != active:
        state, _ = AccessState.objects.get_or_create(user=user)
        state.generation += 1
        state.save(update_fields=["generation"])
        user.is_active = active
        user.save(update_fields=["is_active"])
        record(
            request.user, "Account activated" if active else "Account deactivated", f"Account {pk}"
        )
        messages.success(request, "Account activated." if active else "Account deactivated.")
    return redirect("detail", pk=pk)


@sensitive_post_parameters()
@administrator
@require_http_methods(["GET", "POST"])
@transaction.atomic
def reset(request, pk):
    user = ordinary(pk, request.method == "POST")
    form = ResetPasswordForm(user, request.POST if request.method == "POST" else None)
    if form.is_valid():
        form.save()
        state, _ = AccessState.objects.get_or_create(user=user)
        record(request.user, "Password reset", f"Account {pk}")
        state.temporary = True
        state.generation += 1
        state.save()
        messages.success(request, "Password reset. Share the temporary password privately.")
        return redirect("detail", pk=pk)
    return editor(
        request,
        "Reset password",
        form,
        "Reset password",
        user,
        "This ends existing sessions. The officer must choose a new password at sign-in.",
    )


@sensitive_post_parameters()
@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def password(request):
    posting = request.method == "POST"
    next_url = _safe_next(request)
    user = request.user
    if posting:
        locked = User.objects.select_for_update().get(pk=user.pk)
        if locked.password != user.password or not locked.is_active:
            raise PermissionDenied
        user = locked
    form = ChangePasswordForm(user, request.POST if posting else None)
    if form.is_valid():
        form.save()
        AccessState.objects.filter(user=user).update(temporary=False)
        update_session_auth_hash(request, user)
        record(user, "Password changed", f"Account {user.pk}")
        messages.success(request, "Password changed. Other sessions have ended.")
        return redirect(next_url or "profile")
    note = (
        "Enter your temporary password as the old password. Choose a new password to continue."
        if request.temporary_password
        else "Changing your password signs you out on other devices."
    )
    return editor(request, "Change password", form, "Change password", note=note, next_url=next_url)


@administrator
@require_http_methods(["GET", "POST"])
@transaction.atomic
def roles(request, pk=None):
    posting = request.method == "POST"
    source = Role.objects.select_for_update() if posting else Role.objects.all()
    role = get_object_or_404(source, pk=pk) if pk is not None else None
    before = model_to_dict(role, fields=RoleForm.Meta.fields) if role else {}
    form = RoleForm(request.POST if posting else None, instance=role)
    if form.is_valid():
        saved = form.save()
        record(
            request.user,
            "Role updated" if role else "Role created",
            f"Role {saved.pk}",
            changes={"before": before, "after": model_to_dict(saved, fields=RoleForm.Meta.fields)},
        )
        messages.success(request, "Role saved.")
        return redirect("roles")
    roles, controls = list_controls(
        request,
        Role.objects.all(),
        "Role name",
        ("name__icontains",),
        {"name": ("Name A–Z", "name"), "reverse": ("Name Z–A", "-name")},
    )
    from accounts.access import Access
    from organization.models import Posting

    active_postings = {
        p.officer.account_id: p
        for p in Posting.objects.filter(ended=None, officer__account__isnull=False).select_related(
            "unit", "officer"
        )
    }
    roster_q = request.GET.get("roster_q", "").strip().lower()
    profiles = {}
    roster_rows = []
    for account in (
        get_user_model()
        .objects.filter(is_active=True)
        .select_related("accessstate")
        .prefetch_related("accessstate__roles")
        .order_by("username")
    ):
        posting_obj = active_postings.get(account.pk)
        state = getattr(account, "accessstate", None)
        acc = Access(
            technical=account.is_superuser,
            office=state.office if state else "",
            roles=tuple(state.roles.all()) if state else (),
            posting=posting_obj,
        )
        if acc.technical:
            profile_key = "Technical Administrator"
            flow_steps = (
                "Manage accounts and roles (/accounts/, /roles/)",
                "Maintain organization tree and personnel (/organization/, /roster/)",
                "Populate 6-month presentation data (/accounts/presentation/)",
                "Review audit activity log (/activity/)",
            )
        elif acc.command_view:
            profile_key = "Collector / HQ Oversight"
            flow_steps = (
                "Open Collector dashboard (/cases/command/) for station totals & shift statements",
                "Compare goods vs. vehicle estimates and export PDF/CSV",
                "Switch to Control Room (?view=control) for overdue alerts & custody discrepancies",
            )
        elif acc.control_view:
            profile_key = "Control Room Officer"
            flow_steps = (
                "Monitor Control Room (/cases/command/?view=control) and corridor map",
                "Track overdue shift alerts (/shifts/) and open custody discrepancies (/custody/)",
            )
        elif acc.posting and acc.posting.duty == "dc":
            profile_key = "Regional Deputy Collector"
            flow_steps = (
                "Approve or reject station correction requests on submitted cases (/cases/)",
                "Monitor regional shifts (/shifts/) and custody discrepancies (/custody/)",
            )
        elif acc.custodian:
            profile_key = "Warehouse Custodian"
            flow_steps = (
                "Receive dispatched packages on /custody/ (record count differences, e.g. 23 of 24)",
                "Assign bay/rack storage locations and log movements",
                "Record near-expiry inspections (never authorizes sale)",
            )
        elif acc.intake and acc.posting.duty == "mis":
            profile_key = "Station MIS Officer"
            flow_steps = (
                "Open the station case register (/cases/) and enter signed paper memos (/cases/new/)",
                "Upload evidence and submit the entry for the named officer to verify",
                "File shift returns (/shifts/) and package eligible seized inventory (/custody/)",
            )
        elif acc.intake and acc.shift_reporter:
            profile_key = "Station Lead"
            flow_steps = (
                "File shift returns or confirmed zero (/shifts/)",
                "Register detention/direct seizure (/cases/new/), upload evidence & print papers",
                "Verify/convert case, then package, seal & dispatch to warehouse (/custody/)",
            )
        elif acc.intake:
            profile_key = "Station Inspector"
            flow_steps = (
                "Register or verify field cases (/cases/) and upload evidence",
                "Create custody packages, print QR/barcode labels, and issue seals (/custody/)",
            )
        elif acc.custody:
            profile_key = "Custody Oversight"
            flow_steps = ("Inspect packages, seals, and discrepancy reviews (/custody/)",)
        else:
            profile_key = "Supporting Officer"
            flow_steps = ("Profile and password management only (/profile/)",)

        branch_label = (
            f"{posting_obj.unit.name} ({posting_obj.unit.code} · {posting_obj.get_duty_display()})"
            if posting_obj
            else ("All branches (technical)" if account.is_superuser else "Unassigned")
        )
        role_names = (
            [r.name for r in account.accessstate.roles.all()]
            if hasattr(account, "accessstate")
            else []
        )
        entry = profiles.setdefault(
            profile_key,
            {
                "title": profile_key,
                "count": 0,
                "samples": [],
                "branches": set(),
                "steps": flow_steps,
            },
        )
        entry["count"] += 1
        if not account.username.startswith("indus.") and account.username not in entry["samples"]:
            entry["samples"].insert(0, account.username)
        elif len(entry["samples"]) < 3:
            entry["samples"].append(account.username)
        entry["samples"] = entry["samples"][:4]
        if len(entry["branches"]) < 4:
            entry["branches"].add(
                posting_obj.unit.name
                if posting_obj
                else ("All branches" if account.is_superuser else "Unassigned")
            )

        row = {
            "username": account.username,
            "name": posting_obj.officer.name if posting_obj else (account.get_full_name() or "—"),
            "designation": posting_obj.officer.designation
            if posting_obj
            else ("Technical administrator" if account.is_superuser else "—"),
            "branch": branch_label,
            "profile": profile_key,
            "roles": ", ".join(role_names) if role_names else "None",
        }
        if not roster_q or any(
            roster_q in val.lower()
            for val in (row["username"], row["name"], row["branch"], row["profile"], row["roles"])
        ):
            roster_rows.append(row)

    profile_cards = [
        {
            "title": p["title"],
            "count": p["count"],
            "samples": ", ".join(p["samples"]),
            "branches": ", ".join(sorted(p["branches"]))
            + (" …" if p["count"] > 4 and len(p["branches"]) >= 4 else ""),
            "steps": p["steps"],
        }
        for p in profiles.values()
    ]
    return render(
        request,
        "roles.html",
        {
            "title": "Roles and permissions",
            "roles": paginate(request, roles),
            "profile_cards": profile_cards,
            "roster": paginate(request, roster_rows, key="roster_page"),
            "roster_count": len(roster_rows),
            "roster_q": request.GET.get("roster_q", "").strip(),
            "shared_dev_env": settings.APP_ENV in ("local", "demo"),
            "controls": controls,
            "form": form,
            "editing": role,
            "editing_assigned": role.accessstate_set.count() if role else 0,
        },
    )


@administrator
@require_POST
@transaction.atomic
def delete_role(request, pk):
    role = get_object_or_404(Role.objects.select_for_update(), pk=pk)
    assigned = role.accessstate_set.count()
    if assigned:
        suffix = "" if assigned == 1 else "s"
        messages.error(
            request,
            f'Cannot delete "{role.name}" while assigned to {assigned} account{suffix}.',
        )
        return redirect("role", pk=pk)
    before = model_to_dict(role, fields=RoleForm.Meta.fields)
    name = role.name
    role.delete()
    record(request.user, "Role deleted", f"Role {pk}", changes={"before": before})
    messages.success(request, f'Role "{name}" deleted.')
    return redirect("roles")


@administrator
@require_http_methods(["GET", "POST"])
@transaction.atomic
def assignment(request, pk):
    posting = request.method == "POST"
    user = ordinary(pk, posting)
    state = AccessState.objects.filter(user=user).first() or AccessState(user=user)

    def snapshot():
        return {
            "office": state.office,
            "roles": list(state.roles.order_by("pk").values_list("pk", flat=True))
            if state.pk
            else [],
        }

    before = snapshot()
    form = AssignmentForm(request.POST if posting else None, instance=state)
    if form.is_valid():
        form.save()
        record(
            request.user,
            "Access assigned",
            f"Account {pk}",
            changes={"before": before, "after": snapshot()},
        )
        messages.success(request, "Access saved. Changes apply on the next request.")
        return redirect("detail", pk=pk)
    return render(request, "roles.html", {"title": "Assign access", "target": user, "form": form})


@login_required
@require_http_methods(["GET"])
def activity(request):
    if not request.access.audit:
        raise PermissionDenied
    # Freeze the first page boundary since viewing the log also creates an event.
    boundary = request.GET.get("through", "")
    if boundary.isascii() and boundary.isdecimal() and len(boundary) <= 18:
        through = int(boundary)
    else:
        through = Event.objects.values_list("pk", flat=True).first() or 0
    events, controls = list_controls(
        request,
        Event.objects.filter(pk__lte=through),
        "Action or username",
        ("action__icontains", "actor__icontains"),
        {"newest": ("Newest first", "-pk"), "oldest": ("Oldest first", "pk")},
    )
    page = paginate(request, events, 30, through=through)
    record(request.user, "Activity log viewed")
    return render(
        request,
        "activity.html",
        {"title": "Activity log", "controls": controls, "page": page, "through": through},
    )


@administrator
@require_http_methods(["GET", "POST"])
def presentation_setup(request):
    from django.core.exceptions import ValidationError
    from django.http import JsonResponse

    from accounts.models import SeedReceipt
    from config.presentation_data import PREFIX, advance, steps

    if settings.APP_ENV not in ("local", "demo"):
        raise PermissionDenied
    if request.method == "POST":
        try:
            completed, total = advance(request.user)
        except ValidationError as exc:
            return JsonResponse({"error": " ".join(exc.messages)}, status=409)
        except IntegrityError:
            return JsonResponse(
                {
                    "error": "A reserved presentation identifier is already in use. The current step was rolled back."
                },
                status=409,
            )
        return JsonResponse({"completed": completed, "total": total})
    plan = [PREFIX + key for key, _, _ in steps()]
    return render(
        request,
        "presentation_setup.html",
        dict(
            title="Presentation data",
            total=len(plan),
            completed=SeedReceipt.objects.filter(batch__in=plan).count(),
        ),
    )
