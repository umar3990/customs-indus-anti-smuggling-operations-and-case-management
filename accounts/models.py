from django.conf import settings
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.db import models
from django.dispatch import receiver
from django.utils import timezone


class AccessState(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    previous_username = models.CharField(max_length=150, unique=True, null=True, editable=False)  # noqa: DJ001
    generation = models.PositiveBigIntegerField(default=0)
    temporary = models.BooleanField(default=False)
    office = models.CharField("Office label", max_length=100, blank=True)
    roles = models.ManyToManyField("Role", blank=True)

    def __str__(self):
        return str(self.user)


@receiver(user_logged_in)
def start_session(sender, request, user, **kwargs):
    state, _ = AccessState.objects.get_or_create(user=user)
    record(user, "Sign in")
    request.session["generation"] = state.generation
    now = timezone.now()
    request.session["last_activity"] = now.timestamp()
    request.session.set_expiry(now + timezone.timedelta(seconds=settings.SESSION_COOKIE_AGE))


class Role(models.Model):
    name = models.CharField(max_length=80, unique=True)
    directory_read = models.BooleanField("View officer directory", default=False)
    audit_read = models.BooleanField("View activity log", default=False)
    network_read = models.BooleanField("View all offices and personnel", default=False)
    control_read = models.BooleanField("View the Control Room dashboard", default=False)
    shift_coordinate = models.BooleanField(
        "Monitor all shifts and coordinate alerts", default=False
    )
    case_read = models.BooleanField("Read case files across all stations", default=False)
    case_restricted = models.BooleanField(
        "Include restricted cases within existing case scope", default=False
    )
    shift_read = models.BooleanField("Monitor all station shifts", default=False)
    shift_manage = models.BooleanField(
        "Publish shifts and guidance, review corrections and coordinate alerts across HQ",
        default=False,
    )
    shift_submit = models.BooleanField("Submit reports for the posted station", default=False)
    network_manage = models.BooleanField(
        "Manage all offices, personnel and postings", default=False
    )

    def __str__(self):
        return self.name


class Event(models.Model):
    happened = models.DateTimeField(auto_now_add=True)
    actor_id = models.PositiveBigIntegerField(null=True)
    actor = models.CharField(max_length=150)
    action = models.CharField(max_length=80)
    target = models.CharField(max_length=100, blank=True)
    denied = models.BooleanField(default=False)
    changes = models.JSONField(default=dict)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"{self.actor} · {self.action}"


def record(user, action, target="", *, denied=False, changes=None):
    known = user is not None and user.is_authenticated
    Event.objects.create(
        actor_id=user.pk if known else None,
        actor=user.get_username() if known else "Unauthenticated",
        action=action,
        target=target,
        denied=denied,
        changes=changes or {},
    )


@receiver(user_logged_out)
def signed_out(sender, user, **kwargs):
    if user is not None:
        record(user, "Sign out")


@receiver(user_login_failed)
def rejected_login(sender, **kwargs):
    record(None, "Sign in", denied=True)


class SeedReceipt(models.Model):
    batch = models.CharField(max_length=80, primary_key=True)
    applied_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.batch
