import re
from decimal import Decimal

from django import forms
from django.core.validators import DecimalValidator
from django.utils import timezone

from organization.models import Lookup, Officer

from .files import checked
from .models import Case, Evidence, Item, Party, Record, Vehicle
from .services import visible


class Moment(forms.DateTimeInput):
    input_type = "datetime-local"

    def __init__(self):
        super().__init__(format="%Y-%m-%dT%H:%M")


def past(value):
    if value and value > timezone.now():
        raise forms.ValidationError("Record the actual time, not a future event.")
    return value


class Intake(forms.ModelForm):
    acknowledge_duplicate = forms.BooleanField(
        required=False, label="I checked the repeated serial against the register"
    )

    class Meta:
        model = Case
        fields = (
            "kind",
            "route",
            "serial",
            "subject",
            "occurred",
            "reported_at",
            "officer",
            "preparer",
            "place",
            "authority",
            "grounds",
            "findings",
            "statement",
            "personal_search",
            "restricted",
        )
        widgets = {
            "occurred": Moment(),
            "reported_at": Moment(),
            "grounds": forms.Textarea(attrs={"rows": 4}),
            "findings": forms.Textarea(attrs={"rows": 4}),
            "statement": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, access, **kwargs):
        super().__init__(*args, **kwargs)
        self.access = access
        self.unit = access.posting.unit
        self.fields["officer"].queryset = Officer.objects.filter(
            postings__unit=self.unit,
            postings__ended__isnull=True,
            postings__duty__in=["lead", "inspection"],
        ).distinct()
        if access.posting.duty == "mis":
            self.fields["route"].choices = [("paper", "Signed paper")]
        else:
            if not self.instance.pk:
                self.initial["officer"] = access.posting.officer_id
            self.fields["officer"].disabled = True
        if not access.case_clearance:
            self.fields.pop("restricted")
        if self.instance.pk:
            self.fields["officer"].queryset = Officer.objects.filter(pk=self.instance.officer_id)
            for key in ("kind", "route", "officer"):
                self.fields[key].disabled = True

    def clean_occurred(self):
        return past(self.cleaned_data["occurred"])

    def clean_reported_at(self):
        return past(self.cleaned_data.get("reported_at"))

    def clean(self):
        data = super().clean()
        serial = data.get("serial", "").upper()
        data["serial"] = serial
        if data.get("route") == "paper" and not serial:
            self.add_error("serial", "Enter the printed memo serial, including leading zeros.")
        if data.get("route") == "field" and (
            self.access.posting.duty == "mis" or data.get("officer") != self.access.posting.officer
        ):
            self.add_error(
                "officer", "Direct entry must identify the signed-in operational officer."
            )
        if (
            serial
            and visible(self.access)
            .filter(station=self.unit, serial__iexact=serial)
            .exclude(pk=self.instance.pk)
            .exists()
            and not data.get("acknowledge_duplicate")
        ):
            self.add_error(
                "acknowledge_duplicate",
                "Repeated station serial. Check the source and confirm only if this is a separate case.",
            )
        return data


class Participant(forms.ModelForm):
    class Meta:
        model = Party
        fields = ("role", "officer", "name", "father_name", "cnic", "details")
        widgets = {"cnic": forms.TextInput(attrs={"placeholder": "42301-0000000-0"})}

    def __init__(self, *args, case, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["officer"].queryset = Officer.objects.filter(
            postings__unit=case.station
        ).distinct()
        self.fields["cnic"].help_text = "Format: 13 digits (XXXXX-XXXXXXX-X)."

    def clean_cnic(self):
        raw = self.cleaned_data.get("cnic", "").strip()
        if not raw:
            return ""
        digits = re.sub(r"[-\s]", "", raw)
        if re.fullmatch(r"\d{13}", digits):
            return f"{digits[:5]}-{digits[5:12]}-{digits[12]}"
        raise forms.ValidationError("Enter a valid 13-digit CNIC (XXXXX-XXXXXXX-X).")

    def clean(self):
        data = super().clean()
        officer = data.get("officer")
        if officer:
            data["name"] = officer.name
            post = (
                officer.postings.filter(unit=self.instance.case.station)
                .order_by("-started")
                .first()
            )
            self.instance.snapshot = f"{officer.code} · {officer.designation} · {post.unit_label} · {post.get_duty_display()}"
        elif not data.get("name"):
            self.add_error("name", "Enter a person or select a roster entry.")
        else:
            self.instance.snapshot = ""
        return data


VALUE_SCALES = [("pkr", "PKR (Rs.)"), ("million", "Rs. million")]
MAX_PKR_VALUE = Decimal("9999999999999999.99")


def _configure_value_scale(form):
    form.fields["value_scale"] = forms.ChoiceField(
        label="Value entry unit",
        choices=VALUE_SCALES,
        required=False,
        initial="pkr",
        help_text="Enter exact rupees (PKR) or millions (Rs. million). Stored in PKR.",
    )
    form.fields["value_scale"].widget.attrs["data-pkr-scale"] = "1"
    field = form.fields["value"]
    field.decimal_places = 6
    field.validators = [
        DecimalValidator(field.max_digits, 6) if isinstance(v, DecimalValidator) else v
        for v in field.validators
    ]
    field.widget.attrs["step"] = "any"
    field.widget.attrs["data-pkr-value"] = "1"
    ordered = []
    for key in form.fields:
        if key == "value_scale":
            continue
        if key == "value":
            ordered.append("value_scale")
        ordered.append(key)
    form.order_fields(ordered)


def _normalize_scaled_value(form, data):
    value = data.get("value")
    if value is None:
        return
    scale = data.get("value_scale") or "pkr"
    if scale == "million":
        converted = (value * Decimal("1000000")).quantize(Decimal("0.01"))
        if converted > MAX_PKR_VALUE:
            form.add_error("value", "Estimated value exceeds the maximum allowed PKR amount.")
            return
        data["value"] = converted
        return
    if value.as_tuple().exponent < -2:
        form.add_error("value", "Ensure that there are no more than 2 decimal places in PKR.")


class Transport(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = (
            "registration",
            "make",
            "engine",
            "chassis",
            "owner",
            "driver",
            "carrier",
            "condition",
            "location",
            "status",
            "basis",
            "value",
        )

    def __init__(self, *args, case, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["driver"].queryset = case.parties.filter(role="Driver")
        _configure_value_scale(self)

    def clean(self):
        data = super().clean()
        _normalize_scaled_value(self, data)
        if data.get("status") != "Recorded only" and not data.get("basis"):
            self.add_error("basis", "Record the separate vehicle decision reference.")
        registration = data.get("registration", "").upper()
        data["registration"] = registration
        if (
            self.instance.case.vehicles.exclude(pk=self.instance.pk)
            .filter(registration=registration)
            .exists()
        ):
            self.add_error("registration", "This vehicle is already listed.")
        return data


class Goods(forms.ModelForm):
    class Meta:
        model = Item
        fields = (
            "category",
            "description",
            "marks",
            "quantity",
            "unit",
            "weight",
            "packages",
            "packing",
            "quality",
            "condition",
            "unit_rate",
            "value",
            "provisional_measurement",
            "expiry",
            "attributes",
            "vehicle",
        )
        widgets = {"expiry": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, case, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Lookup.objects.filter(kind="goods", active=True)
        self.fields["unit"].queryset = Lookup.objects.filter(kind="measure", active=True)
        self.fields["vehicle"].queryset = case.vehicles.all()
        self.fields["unit_rate"].help_text = (
            "Optional PKR rate per unit. Leave value blank to auto-calculate from quantity × rate."
        )
        self.fields[
            "attributes"
        ].help_text = "Record characteristics specific to the selected category."
        _configure_value_scale(self)

    def clean(self):
        data = super().clean()
        _normalize_scaled_value(self, data)
        if (
            data.get("value") is None
            and data.get("quantity") is not None
            and data.get("unit_rate") is not None
        ):
            calculated = (data["quantity"] * data["unit_rate"]).quantize(Decimal("0.01"))
            if calculated > MAX_PKR_VALUE:
                self.add_error("value", "Calculated value exceeds the maximum allowed PKR amount.")
            else:
                data["value"] = calculated
        if category := data.get("category"):
            self.instance.category_label = category.label
            if (
                category.code in ("MEDICINE", "FOOD")
                and not data.get("expiry")
                and not data.get("attributes")
            ):
                self.add_error("attributes", "Enter expiry or explain why it is unavailable.")
            if category.code == "ELECTRONICS" and not data.get("marks"):
                self.add_error("marks", "Record serials, identifying marks or why unavailable.")
        if unit := data.get("unit"):
            self.instance.unit_label = unit.label
        return data


class Upload(forms.ModelForm):
    attachment = forms.FileField(
        label="Original file", widget=forms.FileInput(attrs={"accept": ".pdf,.jpg,.jpeg,.png,.mp4"})
    )

    class Meta:
        model = Evidence
        fields = ("kind", "item", "description", "source", "captured", "previous")
        widgets = {"captured": Moment()}
        labels = {"previous": "Earlier version, if applicable"}

    def __init__(self, *args, case, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["item"].queryset = case.goods.all()
        self.fields["kind"].choices = [(k, v) for k, v in Evidence.Kind.choices if k != "draft"]
        self.fields["previous"].queryset = (
            case.files.filter(successor=None).exclude(kind="draft").defer("content")
        )

    def clean_captured(self):
        return past(self.cleaned_data["captured"])

    def clean_attachment(self):
        return checked(self.cleaned_data["attachment"])

    def clean(self):
        data = super().clean()
        if old := data.get("previous"):
            if old.kind != data.get("kind") or old.item_id != getattr(data.get("item"), "pk", None):
                self.add_error("previous", "Keep the original category and inventory link.")
            self.instance.version = old.version + 1
        if file := data.get("attachment"):
            mime = file[1]
            kind = data.get("kind")
            if (
                (kind == "photo" and not mime.startswith("image/"))
                or (kind == "video" and mime != "video/mp4")
                or (kind in ("memo", "list", "notice", "proof") and mime == "video/mp4")
            ):
                self.add_error("attachment", "Choose a file matching the selected evidence type.")
        return data


class Service(forms.ModelForm):
    class Meta:
        model = Record
        fields = (
            "category",
            "document",
            "proof",
            "party",
            "person",
            "officer",
            "method",
            "happened",
            "notes",
        )
        widgets = {"happened": Moment()}

    def __init__(self, *args, case, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["party"].queryset = case.parties.all()
        originals = case.files.exclude(kind="draft").defer("content")
        self.fields["document"].queryset = originals
        self.fields["proof"].queryset = originals.filter(
            kind__in=["proof", "memo", "list", "photo"]
        )

    def clean_happened(self):
        return past(self.cleaned_data["happened"])

    def clean(self):
        data = super().clean()
        if data.get("category") in (
            "Delivered",
            "Receipt acknowledged",
            "Consent given",
            "Witness signed",
            "Officer signed",
        ) and not data.get("proof"):
            self.add_error(
                "proof", "Attach the actual receipt, signature or other supporting proof first."
            )
        if data.get("happened") and data["happened"] < self.instance.case.occurred:
            self.add_error("happened", "The event predates this operation.")
        return data
