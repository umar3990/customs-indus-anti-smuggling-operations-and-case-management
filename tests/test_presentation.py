import pytest

from cases.demo import seed
from cases.models import Case
from organization.demo import seed as directory
from organization.models import Officer
from organization.presentation import refresh


@pytest.mark.django_db
def test_presentation_preserves_accounts_and_history(settings, django_user_model, client):
    settings.APP_ENV = "local"
    directory(local=True)
    seed(local=True)
    user = django_user_model.objects.create_user("review.field", password="test-only")
    Officer.objects.filter(code="SIM-003").update(account=user)
    Officer.objects.filter(code="SIM-005").update(name="Retained name")
    refresh(local=True)
    refresh(local=True)
    assert Officer.objects.get(code="SIM-005").name == "Retained name"
    case = Case.objects.get(serial="RG/DT/0047")
    assert case.operator_id == user.pk
    assert case.operator.get_full_name() == "Hamza Farooq"
    for login in ("hamza.farooq", "review.field"):
        client.logout()
        response = client.post("/login/", {"username": login, "password": "test-only"})
        assert response.status_code == 302
        assert int(client.session["_auth_user_id"]) == user.pk
