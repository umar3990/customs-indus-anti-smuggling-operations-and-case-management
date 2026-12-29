import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

USER = settings.AUTH_USER_MODEL
KEEP = models.PROTECT
REFERENCE = "CI-2026-06-R1"


class Case(models.Model):
    class Kind(models.TextChoices):
        DETENTION = "detention", "Detention"
        SEIZURE = "seizure", "Direct seizure"

    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    station = models.ForeignKey("organization.Unit", on_delete=KEEP)
    region = models.ForeignKey("organization.Unit", on_delete=KEEP, null=True, related_name="+")
    station_label = models.CharField(max_length=170)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    route = models.CharField(
        max_length=8, choices=[("paper", "Signed paper"), ("field", "Direct field entry")]
    )
    serial = models.CharField("Paper serial", max_length=80, blank=True)
    occurred = models.DateTimeField("Event date and time (PKT)")
    entered = models.DateTimeField(auto_now_add=True)
    operator = models.ForeignKey(USER, on_delete=KEEP)
    officer = models.ForeignKey("organization.Officer", on_delete=KEEP)
    officer_label = models.CharField(max_length=300)
    preparer = models.CharField("Memo prepared by", max_length=160)
    place = models.CharField("Place of interception", max_length=220)
    authority = models.CharField("Authority and provision reference", max_length=240)
    subject = models.CharField("Subject", max_length=240, blank=True)
    reported_at = models.DateTimeField("Report date and time (PKT)", null=True, blank=True)
    grounds = models.TextField("Interception and grounds", max_length=2000)
    findings = models.TextField("Inquiry and findings", max_length=2000, blank=True)
    statement = models.TextField("Driver or possessor statement", max_length=2000, blank=True)
    personal_search = models.BooleanField("Section 158 personal search involved", default=False)
    restricted = models.BooleanField("Restrict access to cleared accounts", default=False)
    submitted = models.DateTimeField(null=True)
    guidance = models.CharField(max_length=48, default=REFERENCE)
    revision = models.PositiveIntegerField(default=1)

    class Meta:
        indexes = [
            models.Index(fields=["station", "occurred"]),
            models.Index(fields=["station", "serial"]),
        ]

    def __str__(self):
        return self.code

    @property
    def workflow_status(self):
        if not self.submitted:
            return "Draft"
        last = (
            self.decisions.filter(action__in=["verify", "acknowledge", "return", "convert"])
            .order_by("-pk")
            .values_list("action", flat=True)
            .first()
        )
        return {
            "verify": "Verified",
            "acknowledge": "Acknowledged by entering officer",
            "return": "Clarification requested",
            "convert": "Converted to seizure",
        }.get(last, "Awaiting officer verification")

    @property
    def code(self):
        return f"CI-{self.pk:07d}"


class Party(models.Model):
    case = models.ForeignKey(Case, on_delete=KEEP, related_name="parties")
    role = models.CharField(
        max_length=32,
        choices=[
            (k, k)
            for k in (
                "Owner",
                "Possessor",
                "Claimant",
                "Beneficiary",
                "Witness",
                "Supporting officer",
                "Driver",
                "Conductor",
                "Transport staff",
                "Carrier",
                "Agent",
                "Seizing officer",
                "Assisting staff",
                "Sepoy",
            )
        ],
    )
    officer = models.ForeignKey("organization.Officer", on_delete=KEEP, null=True, blank=True)
    name = models.CharField("Name or description", max_length=240, blank=True)
    father_name = models.CharField("Father's name", max_length=160, blank=True)
    cnic = models.CharField("CNIC", max_length=15, blank=True)
    details = models.CharField("Contact, address or interest", max_length=300, blank=True)
    snapshot = models.CharField(max_length=500, blank=True)

    def __str__(self):
        return f"{self.role} · {self.name}"


class Vehicle(models.Model):
    case = models.ForeignKey(Case, on_delete=KEEP, related_name="vehicles")
    registration = models.CharField(max_length=60)
    make = models.CharField("Vehicle type, make and model", max_length=140)
    value = models.DecimalField(
        "Estimated vehicle value (PKR)",
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
    )
    engine = models.CharField("Engine number", max_length=90, blank=True)
    chassis = models.CharField("Chassis number", max_length=90, blank=True)
    owner = models.CharField(max_length=120)
    driver = models.ForeignKey(Party, on_delete=KEEP, null=True, blank=True)
    carrier = models.CharField("Carrier and transport staff", max_length=200, blank=True)
    condition = models.CharField(max_length=240)
    location = models.CharField("Storage or current location", max_length=180)
    status = models.CharField(
        max_length=40, choices=[(x, x) for x in ("Recorded only", "Detained", "Seized")]
    )
    basis = models.CharField("Vehicle grounds or decision reference", max_length=240, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["case", "registration"], name="case_vehicle_registration"
            )
        ]

    def __str__(self):
        return self.registration


class Item(models.Model):
    case = models.ForeignKey(Case, on_delete=KEEP, related_name="goods")
    vehicle = models.ForeignKey(Vehicle, on_delete=KEEP, null=True, blank=True)
    category = models.ForeignKey("organization.Lookup", on_delete=KEEP, related_name="+")
    category_label = models.CharField(max_length=120)
    description = models.CharField(max_length=300)
    marks = models.CharField("Brand, serial or identifying marks", max_length=240, blank=True)
    quantity = models.DecimalField(
        max_digits=18, decimal_places=4, validators=[MinValueValidator(Decimal("0.0001"))]
    )
    unit = models.ForeignKey("organization.Lookup", on_delete=KEEP, related_name="+")
    unit_label = models.CharField(max_length=120)
    weight = models.DecimalField(
        "Weight (kg)",
        max_digits=18,
        decimal_places=4,
        blank=True,
        null=True,
        validators=[MinValueValidator(Decimal("0.0001"))],
    )
    packages = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    packing = models.CharField("Packaging, dimensions and seals", max_length=240, blank=True)
    quality = models.CharField(max_length=160)
    condition = models.CharField(max_length=180)
    unit_rate = models.DecimalField(
        "Estimated rate per unit (PKR)",
        max_digits=18,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
    )
    value = models.DecimalField(
        "Estimated value (PKR)",
        max_digits=18,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
    )
    provisional_measurement = models.BooleanField(
        "Subject to dip, weighment or final measurement", default=False
    )
    expiry = models.DateField("Expiry date", null=True, blank=True)
    attributes = models.CharField("Category-specific details", max_length=400, blank=True)

    def __str__(self):
        return f"G{self.pk} · {self.description}"


class Evidence(models.Model):
    class Kind(models.TextChoices):
        MEMO = "memo", "Signed memo"
        LIST = "list", "Signed search inventory"
        PHOTO = "photo", "Photograph"
        VIDEO = "video", "Video"
        OWNER = "owner", "Claimant documents"
        WEIGHT = "weight", "Weight or packaging record"
        NOTICE = "notice", "Issued notice or grounds"
        PROOF = "proof", "Service or signature proof"
        OTHER = "other", "Supporting evidence"
        DRAFT = "draft", "Office copy"

    case = models.ForeignKey(Case, on_delete=KEEP, related_name="files")
    item = models.ForeignKey(Item, on_delete=KEEP, blank=True, null=True)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    description = models.CharField(max_length=240)
    source = models.CharField("Source, submitter or creator", max_length=200)
    captured = models.DateTimeField("Captured or received (PKT)", null=True, blank=True)
    previous = models.OneToOneField(
        "self", on_delete=KEEP, null=True, blank=True, related_name="successor"
    )
    version = models.PositiveIntegerField(default=1)
    uploader = models.ForeignKey(USER, on_delete=KEEP)
    uploaded = models.DateTimeField(auto_now_add=True)
    mime = models.CharField(max_length=50)
    size = models.PositiveIntegerField()
    digest = models.CharField(max_length=64)
    content = models.BinaryField()

    def __str__(self):
        return f"E{self.pk} · {self.get_kind_display()} · v{self.version}"


class Record(models.Model):
    case = models.ForeignKey(Case, on_delete=KEEP, related_name="records")
    category = models.CharField(
        "Event",
        max_length=32,
        choices=[
            (x, x)
            for x in (
                "Service attempted",
                "Delivered",
                "Receipt acknowledged",
                "Receipt refused",
                "Unavailable",
                "Consent given",
                "Consent withheld",
                "Witness signed",
                "Officer signed",
                "Evidence reviewed",
            )
        ],
    )
    document = models.ForeignKey(Evidence, on_delete=KEEP, related_name="+")
    proof = models.ForeignKey(Evidence, on_delete=KEEP, related_name="+", null=True, blank=True)
    party = models.ForeignKey(Party, on_delete=KEEP, null=True, blank=True)
    person = models.CharField("Actual recipient, signatory or reviewer", max_length=160)
    officer = models.CharField("Serving or recording officer", max_length=160)
    method = models.CharField("Method, location and reference", max_length=250)
    happened = models.DateTimeField("Event date and time (PKT)")
    notes = models.CharField("Scope, outcome, reason or review result", max_length=480)
    entered = models.DateTimeField(auto_now_add=True)
    operator = models.ForeignKey(USER, on_delete=KEEP)

    def __str__(self):
        return f"{self.category} · {self.person}"


class Event(models.Model):
    case = models.ForeignKey(Case, on_delete=KEEP, related_name="events")
    actor = models.ForeignKey(USER, on_delete=KEEP)
    action = models.CharField(max_length=100)
    at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.action


class CaseAction(models.Model):
    event = models.OneToOneField(Event, on_delete=KEEP, null=True, related_name="outcome")
    case = models.ForeignKey(Case, on_delete=KEEP, related_name="decisions")
    actor = models.ForeignKey(USER, on_delete=KEEP)
    at = models.DateTimeField(auto_now_add=True)
    action = models.CharField(max_length=20)
    reason = models.CharField(max_length=480)
    field = models.CharField(max_length=20, blank=True)
    before = models.TextField(blank=True)
    after = models.TextField(blank=True)
    document = models.ForeignKey(Evidence, on_delete=KEEP, null=True, related_name="+")
    authority = models.ForeignKey(Evidence, on_delete=KEEP, null=True, related_name="+")
    claimant = models.ForeignKey(Evidence, on_delete=KEEP, null=True, related_name="+")
    item = models.ForeignKey(Item, on_delete=KEEP, null=True)
    proposal = models.OneToOneField("self", on_delete=KEEP, null=True, related_name="decision")

    def __str__(self):
        return f"#{self.pk} {self.field}: {self.before} → {self.after}"
