from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q

identifier = RegexValidator(
    r"^[A-Z0-9][A-Z0-9_-]*\Z", "Use uppercase letters, digits, hyphens or underscores."
)


class Unit(models.Model):
    class Kind(models.TextChoices):
        HQ = "HQ", "Headquarters"
        REGION = "REGION", "Region"
        OFFICE = "OFFICE", "Sub-office"
        BRANCH = "BRANCH", "Branch"
        DES = "DES", "DES"
        MES = "MES", "MES"
        WAREHOUSE = "WAREHOUSE", "Warehouse"
        PORT = "PORT", "Dry port"

    code = models.CharField(max_length=32, unique=True, validators=[identifier])
    name = models.CharField(max_length=120)
    kind = models.CharField("type", max_length=16, choices=Kind.choices)
    parent = models.ForeignKey(
        "self", on_delete=models.PROTECT, related_name="children", null=True, blank=True
    )
    location = models.CharField("address or location", max_length=200, blank=True)
    contact = models.CharField("office contact", max_length=100, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name", "code"]

    def __str__(self):
        return f"{self.code} · {self.name}"

    def clean(self):
        if self.kind == self.Kind.HQ:
            if self.parent_id:
                raise ValidationError("Headquarters cannot have a parent.")
            return
        if not self.parent_id:
            raise ValidationError("Choose a parent office.")
        seen = {self.pk}
        node = self.parent
        while node:
            if node.pk in seen:
                raise ValidationError("An office cannot report to itself or its descendants.")
            if not node.active or node.kind in LEAVES:
                raise ValidationError("Choose an active parent office.")
            seen.add(node.pk)
            node = node.parent

    @property
    def region(self):
        node = self
        while node:
            if node.kind == self.Kind.REGION:
                return node
            node = node.parent
        return None


STATIONS = (Unit.Kind.DES, Unit.Kind.MES)
FACILITIES = (Unit.Kind.WAREHOUSE, Unit.Kind.PORT)
LEAVES = STATIONS + FACILITIES


class Officer(models.Model):
    code = models.CharField("employee ID", max_length=32, unique=True, validators=[identifier])
    name = models.CharField("display name", max_length=120)
    designation = models.CharField(max_length=100)
    account = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="officer",
    )
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name", "code"]

    def __str__(self):
        return f"{self.code} · {self.name}"

    @property
    def current(self):
        return next((post for post in self.postings.all() if not post.ended), None)


class Posting(models.Model):
    class Duty(models.TextChoices):
        MEMBER = "member", "Team member"
        LEAD = "lead", "Station in-charge"
        INSPECTION = "inspection", "Inspection"
        MIS = "mis", "MIS"
        SUPPORT = "support", "Supporting officer"
        DC = "dc", "Regional DC"
        CUSTODY = "custody", "Custodian"
        OFFICE = "office", "Office duty"

    officer = models.ForeignKey(Officer, on_delete=models.PROTECT, related_name="postings")
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="postings")
    duty = models.CharField(max_length=16, choices=Duty.choices)
    started = models.DateTimeField(auto_now_add=True)
    ended = models.DateTimeField(null=True, blank=True)
    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)
    unit_label = models.CharField(max_length=160)

    class Meta:
        ordering = ["-started"]
        constraints = [
            models.UniqueConstraint(
                fields=["officer"], condition=Q(ended=None), name="single_active_posting"
            ),
            models.UniqueConstraint(
                fields=["unit"], condition=Q(ended=None, duty="lead"), name="single_station_lead"
            ),
        ]

    def __str__(self):
        return f"{self.unit_label} · {self.get_duty_display()}"

    def clean(self):
        if not self.unit_id or not self.officer_id:
            return
        if not self.unit.active or not self.officer.active:
            raise ValidationError("Select an active officer and unit.")
        allowed = {
            self.Duty.LEAD: STATIONS,
            self.Duty.DC: (Unit.Kind.REGION,),
            self.Duty.CUSTODY: FACILITIES,
        }
        if self.duty in allowed and self.unit.kind not in allowed[self.duty]:
            raise ValidationError("The selected duty does not apply to this type of unit.")
