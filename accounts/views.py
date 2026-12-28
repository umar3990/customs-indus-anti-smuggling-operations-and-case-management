from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, connection, transaction
from django.db.models import Value
from django.db.models.functions import Concat
from django.forms.models import model_to_dict
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_POST

from config.lists import list_controls
from config.pagination import paginate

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


def editor(request, title, form, action, target=None, note=""):
    return render(
        request,
        "account_form.html",
        {
            "title": title,
            "form": form,
            "action": action,
            "target": target,
            "note": note,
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
    return render(
        request,
        "directory.html",
        {
            "page": paginate(request, users, 20),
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
        return redirect("profile")
    note = (
        "Enter your temporary password as the old password. Choose a new password to continue."
        if request.temporary_password
        else "Changing your password signs you out on other devices."
    )
    return editor(request, "Change password", form, "Change password", note=note)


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
    return render(
        request,
        "roles.html",
        {
            "title": "Roles and permissions",
            "roles": paginate(request, roles),
            "controls": controls,
            "form": form,
            "editing": role,
        },
    )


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
