from django.conf import settings
from django.db import models
from django.utils import timezone

USER = settings.AUTH_USER_MODEL


class Rule(models.Model):
    trigger = models.CharField(max_length=64, default="Shift end", editable=False)
    basis = models.CharField(
        max_length=100, default="Elapsed minutes, all days · PKT", editable=False
    )
    completion = models.CharField(max_length=64, default="Report filed", editable=False)
    title = models.CharField(max_length=100)
    source = models.CharField("Source or instruction reference", max_length=220)
    effective = models.DateField("Effective from")
    grace = models.PositiveIntegerField(
        "Demonstration target after shift end (minutes)", null=True, blank=True
    )
    escalate = models.PositiveIntegerField(
        "Escalate after shift end (minutes)", null=True, blank=True
    )
    exceptions = models.CharField("Exceptions and pauses", max_length=240)
    responsible = models.CharField("Responsible role", max_length=100)
    recipient = models.CharField("Escalation role", max_length=100)
    instructions = models.TextField("Checklist (one step per line)", blank=True, max_length=1600)
    documents = models.CharField("Required documents", blank=True, max_length=240)
    warning = models.CharField("Warning", blank=True, max_length=240)
    author = models.ForeignKey(USER, on_delete=models.PROTECT, null=True)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"v{self.pk} · {self.title} · {self.effective}"


class Shift(models.Model):
    station = models.ForeignKey("organization.Unit", on_delete=models.PROTECT)
    region = models.ForeignKey(
        "organization.Unit", on_delete=models.PROTECT, related_name="+", null=True
    )
    label = models.CharField(max_length=170)
    name = models.CharField(max_length=60)
    day = models.DateField()
    start = models.DateTimeField()
    end = models.DateTimeField()
    rule = models.ForeignKey(Rule, on_delete=models.PROTECT)
    publisher = models.ForeignKey(USER, on_delete=models.PROTECT, null=True)
    published = models.DateTimeField(auto_now_add=True)
    due = models.DateTimeField(null=True)
    escalation = models.DateTimeField(null=True)
    filed = models.DateTimeField(null=True)
    zero = models.BooleanField(null=True)
    assignee = models.ForeignKey(USER, on_delete=models.PROTECT, null=True, related_name="+")
    acknowledged = models.DateTimeField(null=True)
    resolved = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["station", "start"], name="unique_station_shift"),
            models.CheckConstraint(
                condition=models.Q(end__gt=models.F("start")), name="positive_shift_span"
            ),
        ]
        indexes = [models.Index(fields=["day", "station"])]

    def __str__(self):
        return f"{self.label} · {self.day} · {self.name}"

    @property
    def late(self):
        return self.filed and self.due and self.filed > self.due

    @property
    def checklist(self):
        return self.rule.instructions.splitlines()

    @property
    def overdue(self):
        return not self.filed and self.due and timezone.now() >= self.due


class Report(models.Model):
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT, related_name="reports")
    version = models.PositiveIntegerField()
    author = models.ForeignKey(USER, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    officers = models.CharField("Officers on duty (fictional names or IDs)", max_length=400)
    zero = models.BooleanField("I confirm zero enforcement activity", default=False)
    cases = models.PositiveIntegerField("Cases registered", default=0)
    detentions = models.PositiveIntegerField(default=0)
    seizures = models.PositiveIntegerField(default=0)
    goods = models.CharField("Goods and activity summary", max_length=500, blank=True)
    pending = models.CharField("Pending actions", max_length=400)
    handover = models.CharField("Handover details", max_length=400)
    reason = models.CharField("Reason for correction", max_length=300, blank=True)
    reviewer = models.ForeignKey(USER, on_delete=models.PROTECT, null=True, related_name="+")
    reviewed = models.DateTimeField(null=True)
    decision = models.CharField(max_length=16, default="Submitted")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["shift", "version"], name="unique_report_version"),
            models.UniqueConstraint(
                fields=["shift"],
                condition=models.Q(decision="Pending"),
                name="one_pending_correction",
            ),
        ]

    def __str__(self):
        return f"Shift {self.shift_id} · v{self.version}"


class FollowUp(models.Model):
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT, related_name="events")
    actor = models.ForeignKey(USER, on_delete=models.PROTECT)
    action = models.CharField(max_length=100)
    at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Shift {self.shift_id} · {self.action}"
