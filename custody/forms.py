from django import forms
from django.contrib.auth import get_user_model

from cases.models import Item
from organization.models import FACILITIES, Officer, Unit


class InventoryChoice(forms.ModelChoiceField):
    def label_from_instance(self, item):
        return f"{item.case.code} · {item} · {item.quantity - item.packed:g} {item.unit_label} remaining"


class PackageForm(forms.Form):
    item = InventoryChoice(queryset=Item.objects.none())
    quantity = forms.DecimalField(max_digits=18, decimal_places=4, min_value=0.0001)
    weight = forms.DecimalField(
        max_digits=18, decimal_places=4, min_value=0.0001, required=False, label="Weight (kg)"
    )
    description = forms.CharField(max_length=240, required=False)
    condition = forms.CharField(max_length=180, required=False)
    sensitivity = forms.CharField(
        max_length=200, required=False, label="Storage and handling guidance"
    )
    expiry = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))

    def __init__(self, *args, items=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["item"].queryset = items if items is not None else Item.objects.none()


class SealIssueForm(forms.Form):
    number = forms.CharField(max_length=60, label="Seal number")
    officer = forms.ModelChoiceField(
        queryset=Officer.objects.filter(active=True).order_by("name"), required=False
    )
    notes = forms.CharField(max_length=300, required=False)


class SealActionForm(forms.Form):
    action = forms.ChoiceField(
        choices=[("inspected", "Inspect"), ("removed", "Remove"), ("replaced", "Replace")]
    )
    replacement_number = forms.CharField(max_length=60, required=False, label="Replacement seal")
    notes = forms.CharField(max_length=300, required=False)


class DispatchForm(forms.Form):
    destination = forms.ModelChoiceField(
        queryset=Unit.objects.filter(active=True, kind__in=FACILITIES).order_by("name")
    )
    sent_quantity = forms.DecimalField(max_digits=18, decimal_places=4, min_value=0.0001)
    measurements = forms.CharField(max_length=240)
    condition = forms.CharField(max_length=240)
    sender_acknowledgement = forms.CharField(max_length=240)


class ReceiptForm(forms.Form):
    received_quantity = forms.DecimalField(max_digits=18, decimal_places=4, min_value=0)
    condition = forms.CharField(max_length=240)
    receiver_acknowledgement = forms.CharField(max_length=240)
    evidence = forms.FileField(required=False, label="Condition evidence (optional)")


class DiscrepancyAssignForm(forms.Form):
    assignee = forms.ModelChoiceField(
        queryset=get_user_model().objects.filter(is_active=True).order_by("username")
    )


class DiscrepancyResolveForm(forms.Form):
    reinspection_notes = forms.CharField(max_length=400, required=False)
    resolution = forms.CharField(max_length=400, widget=forms.Textarea(attrs={"rows": 3}))
    evidence = forms.FileField(required=False, label="Reinspection evidence (optional)")


class StorageForm(forms.Form):
    facility = forms.ModelChoiceField(
        queryset=Unit.objects.filter(active=True, kind__in=FACILITIES).order_by("name")
    )
    bay = forms.CharField(max_length=60)
    rack = forms.CharField(max_length=60)
    quantity = forms.DecimalField(max_digits=18, decimal_places=4, min_value=0.0001)
    notes = forms.CharField(max_length=240, required=False)

    def __init__(self, *args, facility_id=None, **kwargs):
        super().__init__(*args, **kwargs)
        if facility_id is not None:
            self.fields["facility"].queryset = self.fields["facility"].queryset.filter(
                pk=facility_id
            )


class ExpiryAssignForm(forms.Form):
    assignee = forms.ModelChoiceField(
        queryset=get_user_model().objects.filter(is_active=True).order_by("username"),
        required=False,
    )
    guidance = forms.CharField(max_length=300, required=False)
    notes = forms.CharField(max_length=400, required=False)


class ExpiryCompleteForm(forms.Form):
    notes = forms.CharField(max_length=400, widget=forms.Textarea(attrs={"rows": 2}))
