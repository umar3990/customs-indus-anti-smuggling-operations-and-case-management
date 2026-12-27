from django import forms

from organization.models import STATIONS, Unit

from .models import Report, Rule
from .services import participants


class Date(forms.DateInput):
    input_type = "date"


class Clock(forms.TimeInput):
    input_type = "time"


class Calendar(forms.Form):
    name = forms.CharField(max_length=60, label="Shift name")
    first = forms.DateField(widget=Date, label="First start date")
    last = forms.DateField(widget=Date, label="Last start date (inclusive)")
    start = forms.TimeField(widget=Clock, label="Starts at")
    end = forms.TimeField(widget=Clock, label="Ends at")
    stations = forms.ModelMultipleChoiceField(
        queryset=Unit.objects.filter(active=True, kind__in=STATIONS),
        widget=forms.CheckboxSelectMultiple,
    )
    rule = forms.ModelChoiceField(queryset=Rule.objects.order_by("-pk"), label="Guidance version")

    def clean(self):
        data = super().clean()
        if data.get("last") and data["last"].year > 9998:
            self.add_error("last", "Choose a valid operational year.")
        return data


class RuleForm(forms.ModelForm):
    class Meta:
        model = Rule
        fields = [
            "title",
            "source",
            "effective",
            "grace",
            "escalate",
            "exceptions",
            "responsible",
            "recipient",
            "instructions",
            "documents",
            "warning",
        ]
        widgets = {"effective": Date(), "instructions": forms.Textarea(attrs={"rows": 4})}

    def clean(self):
        data = super().clean()
        grace, escalate = data.get("grace"), data.get("escalate")
        if (grace is None) != (escalate is None) or (
            grace is not None and not 0 <= grace < escalate <= 44640
        ):
            self.add_error(
                "escalate",
                "Leave both times blank or set escalation after the target within 31 days.",
            )
        return data


class Filing(forms.ModelForm):
    base = forms.IntegerField(min_value=0, widget=forms.HiddenInput)

    class Meta:
        model = Report
        fields = [
            "officers",
            "cases",
            "detentions",
            "seizures",
            "goods",
            "zero",
            "pending",
            "handover",
            "reason",
        ]

    def __init__(self, *args, correction=False, **kwargs):
        super().__init__(*args, **kwargs)
        if correction:
            self.fields["reason"].required = True
        else:
            self.fields.pop("reason")

    def clean(self):
        data = super().clean()
        activity = any(data.get(k) for k in ("cases", "detentions", "seizures", "goods"))
        if activity == data.get("zero"):
            self.add_error(
                "zero", "Enter activity or confirm zero activity with no counts or goods."
            )
        return data


class Assignment(forms.Form):
    assignee = forms.ModelChoiceField(queryset=None, label="Follow-up officer")

    def __init__(self, shift, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assignee"].queryset = participants(shift)
