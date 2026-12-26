from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q

from .models import LEAVES, Officer, Posting, Unit


class UnitForm(forms.ModelForm):
    class Meta:
        model = Unit
        fields = ("code", "name", "kind", "parent", "location", "contact")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["parent"].queryset = (
            Unit.objects.filter(active=True).exclude(kind__in=LEAVES).exclude(pk=self.instance.pk)
        )
        if self.instance.pk:
            self.fields["code"].disabled = True
            self.fields["kind"].disabled = True


class OfficerForm(forms.ModelForm):
    class Meta:
        model = Officer
        fields = ("code", "name", "designation", "account")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["account"].queryset = (
            get_user_model()
            .objects.filter(
                Q(officer=None, is_active=True) | Q(pk=self.instance.account_id),
                is_staff=False,
                is_superuser=False,
            )
            .order_by("username")
        )
        if self.instance.pk:
            self.fields["code"].disabled = True


class PostingForm(forms.Form):
    unit = forms.ModelChoiceField(queryset=Unit.objects.filter(active=True))
    duty = forms.ChoiceField(choices=Posting.Duty.choices)


class UploadForm(forms.Form):
    roster = forms.FileField(
        label="UTF-8 CSV file", widget=forms.FileInput(attrs={"accept": ".csv"})
    )
