from django import forms
from django.core.exceptions import PermissionDenied

from .models import CaseAction
from .services import local, log

FIELDS = {
    "serial": "Paper serial",
    "place": "Place of interception",
    "preparer": "Memo prepared by",
}
LABELS = {
    "verify": "Verify submission",
    "acknowledge": "Acknowledge my entry",
    "return": "Return for clarification",
    "request": "Request a correction",
    "approve": "Approve correction",
    "reject": "Reject correction",
    "release": "Record return of goods",
    "convert": "Record conversion to seizure",
}


def options(case, access, user):
    if not case.submitted:
        return []
    posting = access.posting
    own = local(case, access)
    officer = (
        own and posting.duty in ("inspection", "lead") and posting.officer_id == case.officer_id
    )
    verified = case.decisions.filter(action__in=("verify", "acknowledge")).exists()
    choices = []
    if own:
        choices.append("request")
    if officer and not verified:
        choices += ["acknowledge"] if user.pk == case.operator_id else ["verify", "return"]
    if posting and posting.duty == "dc" and posting.unit_id == case.region_id:
        choices += ["approve", "reject"]
    if (
        officer
        and verified
        and case.kind == "detention"
        and not case.decisions.filter(action="convert").exists()
    ):
        choices += ["release", "convert"]
    return choices


class DecisionForm(forms.Form):
    reason = forms.CharField(max_length=480, label="Reason, authority reference and outcome")

    def __init__(self, *args, case, action, **kwargs):
        super().__init__(*args, **kwargs)
        files = case.files.exclude(kind="draft").defer("content")
        if action == "request":
            self.fields["field"] = forms.ChoiceField(
                label="Field and current value",
                choices=[
                    (key, f"{label} · {getattr(case, key) or 'Blank'}")
                    for key, label in FIELDS.items()
                ]
                + [("evidence", "Incorrect attachment · record a correction note")],
            )
            self.fields["after"] = forms.CharField(
                label="Proposed value or attachment correction note", max_length=220
            )
        if action in ("approve", "reject"):
            self.fields["proposal"] = forms.ModelChoiceField(
                case.decisions.filter(action="request", decision=None)
            )
        if action in ("release", "request", "convert"):
            kinds = {"release": ["proof"], "convert": ["notice"]}
            self.fields["document"] = forms.ModelChoiceField(
                files.filter(kind__in=kinds[action]) if action in kinds else files,
                label={
                    "release": "Signed handover receipt",
                    "convert": "Recorded notice",
                    "request": "Supporting document (for an attachment correction, select the incorrect file)",
                }[action],
            )
        if action == "release":
            self.fields["authority"] = forms.ModelChoiceField(
                files.filter(kind__in=["other", "notice"]), label="Return authorization"
            )
            self.fields["claimant"] = forms.ModelChoiceField(
                files.filter(kind="owner"), label="Reviewed claimant document"
            )
            self.fields["item"] = forms.ModelChoiceField(
                open_lines(case), label="Inventory line returned in full"
            )


def open_lines(case):
    return case.goods.exclude(pk__in=case.decisions.filter(action="release").values("item_id"))


def apply(case, form, action, user, posting):
    data = form.cleaned_data.copy()
    if action == "request" and data["field"] == "evidence":
        data["before"] = str(data["document"])
    elif action == "request":
        field = data["field"]
        data["before"] = getattr(case, field)
        if (
            data["before"] == data["after"]
            or len(data["after"]) > case._meta.get_field(field).max_length
        ):
            form.add_error("after", "Enter a different value within the field length.")
            return False
    if action in ("approve", "reject"):
        proposal = data["proposal"]
        if proposal.actor_id == user.pk:
            raise PermissionDenied
        if action == "approve" and proposal.field != "evidence":
            if getattr(case, proposal.field) != proposal.before:
                form.add_error("proposal", "The value changed. Request a fresh correction.")
                return False
            setattr(case, proposal.field, proposal.after)
            case.save(update_fields=[proposal.field])
    if action == "convert" and not open_lines(case).exists():
        form.add_error(None, "No detained inventory remains.")
        return False
    entry = CaseAction.objects.create(case=case, actor=user, action=action, **data)
    case.revision += 1
    case.save(update_fields=["revision"])
    detail = f"{LABELS[action]} · decision #{entry.pk}"
    if action in ("verify", "acknowledge"):
        detail += f" · posting #{posting.pk} · revision {case.revision - 1}"
    entry.event = log(case, user, detail)
    entry.save(update_fields=["event"])
    return True
