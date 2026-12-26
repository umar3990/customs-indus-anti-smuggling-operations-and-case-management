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


class ReferencePack(models.Model):
    fingerprint = models.CharField(unique=True, max_length=64)
    schema = models.PositiveIntegerField()
    received = models.DateTimeField(auto_now_add=True)
    sources = models.JSONField()
    previous = models.ForeignKey("self", on_delete=models.PROTECT, null=True)
    missing = models.JSONField(default=list)

    def __str__(self):
        return f"Pack {self.pk} · {self.fingerprint[:10]}"


class Candidate(models.Model):
    pack = models.ForeignKey(ReferencePack, related_name="entries", on_delete=models.PROTECT)
    key = models.CharField(max_length=120)
    data = models.JSONField()
    difference = models.CharField(max_length=20)
    conflict = models.BooleanField(default=False)
    decision = models.CharField(max_length=24, default="pending")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)
    reviewed = models.DateTimeField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["pack", "key"], name="unique_pack_entry")]

    def __str__(self):
        return self.label

    @property
    def label(self):
        return self.data.get("display_name") or self.data["label"]

    @property
    def source(self):
        return self.pack.sources[self.data["source_id"]]


class UnitRevision(models.Model):
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="revisions")
    before = models.CharField(max_length=120)
    after = models.CharField(max_length=120)
    reason = models.CharField(max_length=240)
    proposed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    proposed = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+"
    )
    approved = models.DateTimeField(null=True)
    reversed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+"
    )
    reversed_at = models.DateTimeField(null=True)
    previous = models.ForeignKey("self", on_delete=models.PROTECT, null=True)

    def __str__(self):
        return f"{self.unit.code} · {self.after}"


class Lookup(models.Model):
    class Kind(models.TextChoices):
        GOODS = "goods", "Goods category"
        UNIT = "measure", "Measurement unit"
        DOCUMENT = "document", "Document type"

    kind = models.CharField(max_length=16, choices=Kind.choices)
    code = models.CharField(max_length=32, validators=[identifier])
    label = models.CharField(max_length=120)
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["kind", "code"], name="lookup_code_per_list")
        ]
        ordering = ["kind", "label"]

    def __str__(self):
        return self.label


class Tariff(models.Model):
    source = models.CharField(max_length=40)
    edition = models.CharField(max_length=32)
    code = models.CharField(max_length=9)
    description = models.CharField(max_length=240)
    imported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    imported = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["edition", "code"], name="tariff_edition_code")
        ]

    def __str__(self):
        return f"{self.code} · {self.description}"
