from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    SetPasswordForm,
    UserCreationForm,
    UsernameField,
)

from .models import AccessState, Role

User = get_user_model()


class PortalLoginForm(AuthenticationForm):
    def clean(self):
        username = self.cleaned_data.get("username")
        if username:
            alias = (
                AccessState.objects.filter(previous_username=username)
                .values_list("user__username", flat=True)
                .first()
            )
            if alias and not User.objects.filter(username=username).exists():
                self.cleaned_data["username"] = alias
        return super().clean()


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")


class AccountForm(ProfileForm):
    class Meta(ProfileForm.Meta):
        fields = ("username", *ProfileForm.Meta.fields)
        field_classes = {"username": UsernameField}

    def clean_username(self):
        username = self.cleaned_data["username"]
        if username == self.instance.username:
            return username
        if User.objects.exclude(pk=self.instance.pk).filter(username__iexact=username).exists():
            raise forms.ValidationError("This username is already in use.")
        if AccessState.objects.filter(previous_username__iexact=username).exists():
            raise forms.ValidationError("That username is already reserved.")
        return username


class CreateAccountForm(AccountForm, UserCreationForm):
    Meta = AccountForm.Meta

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].label = "Temporary password"
        self.fields["password2"].label = "Confirm temporary password"


class ChangePasswordForm(PasswordChangeForm):
    def clean_new_password1(self):
        password = self.cleaned_data["new_password1"]
        if password == self.cleaned_data.get("old_password"):
            raise forms.ValidationError("Choose a different password.")
        return password


class ResetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password1"].label = "Temporary password"
        self.fields["new_password2"].label = "Confirm temporary password"


class RoleForm(forms.ModelForm):
    class Meta:
        model = Role
        fields = (
            "name",
            "directory_read",
            "audit_read",
            "network_read",
            "network_manage",
            "case_read",
            "control_read",
            "case_restricted",
            "shift_read",
            "shift_coordinate",
            "shift_manage",
            "shift_submit",
        )


class AssignmentForm(forms.ModelForm):
    class Meta:
        model = AccessState
        fields = ("office", "roles")
        widgets = {"roles": forms.CheckboxSelectMultiple}
