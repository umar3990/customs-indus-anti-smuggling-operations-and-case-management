from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum

USER = settings.AUTH_USER_MODEL
KEEP = models.PROTECT


class Package(models.Model):
    item = models.ForeignKey("cases.Item", on_delete=KEEP, related_name="custody_packages")
    code = models.CharField(max_length=32, unique=True, blank=True)
    quantity = models.DecimalField(
        max_digits=18, decimal_places=4, validators=[MinValueValidator(Decimal("0.0001"))]
    )
    unit_label = models.CharField(max_length=120)
    weight = models.DecimalField(
        "Weight (kg)",
        max_digits=18,
        decimal_places=4,
        blank=True,
        null=True,
        validators=[MinValueValidator(Decimal("0.0001"))],
    )
    description = models.CharField(max_length=240, blank=True)
    condition = models.CharField(max_length=180)
    sensitivity = models.CharField("Storage and handling guidance", max_length=200, blank=True)
    expiry = models.DateField("Expiry date", null=True, blank=True)
    facility = models.ForeignKey(
        "organization.Unit",
        on_delete=KEEP,
        null=True,
        blank=True,
        related_name="stored_packages",
    )
    bay = models.CharField(max_length=60, blank=True)
    rack = models.CharField(max_length=60, blank=True)
    created_by = models.ForeignKey(USER, on_delete=KEEP, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return self.code or f"PK-{self.pk:06d}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.code:
            self.code = f"PK-{self.pk:06d}"
            Package.objects.filter(pk=self.pk).update(code=self.code)

    @property
    def dispatched_quantity(self):
        return self.dispatches.aggregate(total=Sum("sent_quantity"))["total"] or Decimal("0")

    @property
    def available_to_dispatch(self):
        return max(Decimal("0"), self.quantity - self.dispatched_quantity)

    @property
    def in_transit_quantity(self):
        return self.dispatches.filter(receipt__isnull=True).aggregate(total=Sum("sent_quantity"))[
            "total"
        ] or Decimal("0")

    @property
    def received_quantity(self):
        return self.dispatches.filter(receipt__isnull=False).aggregate(
            total=Sum("receipt__received_quantity")
        )["total"] or Decimal("0")

    @property
    def disputed_quantity(self):
        return Discrepancy.objects.filter(
            receipt__dispatch__package=self, status__in=["open", "assigned"]
        ).aggregate(total=Sum("difference"))["total"] or Decimal("0")


class Seal(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        REMOVED = "removed", "Removed"
        REPLACED = "replaced", "Replaced"

    number = models.CharField("Seal number", max_length=60, unique=True)
    package = models.ForeignKey(Package, on_delete=KEEP, related_name="seals")
    officer = models.ForeignKey("organization.Officer", on_delete=KEEP, null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    issued_by = models.ForeignKey(USER, on_delete=KEEP, related_name="+")
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"{self.number} ({self.get_status_display()})"


class SealEvent(models.Model):
    class Action(models.TextChoices):
        ISSUED = "issued", "Issued"
        INSPECTED = "inspected", "Inspected"
        REMOVED = "removed", "Removed"
        REPLACED = "replaced", "Replaced"

    seal = models.ForeignKey(Seal, on_delete=KEEP, related_name="history")
    action = models.CharField(max_length=16, choices=Action.choices)
    actor = models.ForeignKey(USER, on_delete=KEEP, related_name="+")
    at = models.DateTimeField(auto_now_add=True)
    notes = models.CharField(max_length=300, blank=True)
    replacement = models.ForeignKey(
        Seal, on_delete=KEEP, null=True, blank=True, related_name="replaced_from"
    )

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"{self.seal.number} · {self.get_action_display()}"


class Dispatch(models.Model):
    package = models.ForeignKey(Package, on_delete=KEEP, related_name="dispatches")
    destination = models.ForeignKey(
        "organization.Unit", on_delete=KEEP, related_name="incoming_dispatches"
    )
    sent_quantity = models.DecimalField(
        max_digits=18, decimal_places=4, validators=[MinValueValidator(Decimal("0.0001"))]
    )
    measurements = models.CharField(max_length=240)
    condition = models.CharField(max_length=240)
    seal_numbers = models.CharField(max_length=240, blank=True)
    sender_acknowledgement = models.CharField(max_length=240)
    sender = models.ForeignKey(USER, on_delete=KEEP, related_name="+")
    dispatched_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"D-{self.pk:06d} · {self.package.code} → {self.destination.code}"


class Receipt(models.Model):
    dispatch = models.OneToOneField(Dispatch, on_delete=KEEP, related_name="receipt")
    received_quantity = models.DecimalField(
        max_digits=18, decimal_places=4, validators=[MinValueValidator(Decimal("0"))]
    )
    condition = models.CharField(max_length=240)
    receiver_acknowledgement = models.CharField(max_length=240)
    evidence = models.ForeignKey(
        "cases.Evidence", on_delete=KEEP, null=True, blank=True, related_name="+"
    )
    receiver = models.ForeignKey(USER, on_delete=KEEP, related_name="+")
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"R-{self.pk:06d} · {self.dispatch.package.code}"


class Discrepancy(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        ASSIGNED = "assigned", "Follow-up assigned"
        RESOLVED = "resolved", "Resolved"

    receipt = models.OneToOneField(Receipt, on_delete=KEEP, related_name="discrepancy")
    sent_quantity = models.DecimalField(max_digits=18, decimal_places=4)
    received_quantity = models.DecimalField(max_digits=18, decimal_places=4)
    difference = models.DecimalField(max_digits=18, decimal_places=4)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    assignee = models.ForeignKey(
        USER, on_delete=KEEP, null=True, blank=True, related_name="assigned_discrepancies"
    )
    reinspection_evidence = models.ForeignKey(
        "cases.Evidence", on_delete=KEEP, null=True, blank=True, related_name="+"
    )
    reinspection_notes = models.CharField(max_length=400, blank=True)
    resolution = models.CharField(max_length=400, blank=True)
    resolved_by = models.ForeignKey(USER, on_delete=KEEP, null=True, blank=True, related_name="+")
    resolved_at = models.DateTimeField(null=True, blank=True)
    opened_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"DISC-{self.pk:06d} · {self.receipt.dispatch.package.code}"


class StorageMovement(models.Model):
    package = models.ForeignKey(Package, on_delete=KEEP, related_name="movements")
    facility = models.ForeignKey("organization.Unit", on_delete=KEEP, related_name="+")
    bay = models.CharField(max_length=60)
    rack = models.CharField(max_length=60)
    quantity = models.DecimalField(
        max_digits=18, decimal_places=4, validators=[MinValueValidator(Decimal("0.0001"))]
    )
    notes = models.CharField(max_length=240, blank=True)
    actor = models.ForeignKey(USER, on_delete=KEEP, related_name="+")
    moved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"{self.package.code} · {self.bay}/{self.rack}"


class ExpiryInspection(models.Model):
    class Status(models.TextChoices):
        ASSIGNED = "assigned", "Inspection assigned"
        COMPLETED = "completed", "Inspection recorded"

    package = models.ForeignKey(Package, on_delete=KEEP, related_name="expiry_inspections")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ASSIGNED)
    assignee = models.ForeignKey(USER, on_delete=KEEP, null=True, blank=True, related_name="+")
    guidance = models.CharField(max_length=300)
    notes = models.CharField(max_length=400, blank=True)
    assigned_by = models.ForeignKey(USER, on_delete=KEEP, related_name="+")
    assigned_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"EXP-{self.pk:06d} · {self.package.code}"
