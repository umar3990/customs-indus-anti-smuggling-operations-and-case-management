import pytest
from django.contrib.auth.hashers import make_password
from django.core.exceptions import ImproperlyConfigured

from accounts.models import SeedReceipt
from cases.models import Case, Evidence, Record
from config import review_release as release
from organization.models import Candidate
from shifts.models import Report


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("populated", [False, True])
def test_review_release(settings, django_user_model, populated):
    settings.APP_ENV = "demo"
    users = django_user_model.objects
    if populated:
        users.create_user("previous")
    with pytest.raises(ImproperlyConfigured):
        release.release("unused")
    password = make_password("test-only")
    data = dict.fromkeys(release.PROFILES, password)
    with pytest.raises(KeyError):
        release._replace({})
    assert users.count() == int(populated)
    assert not SeedReceipt.objects.filter(pk=release.BATCH).exists()
    release._replace(data)
    assert set(users.values_list("username", flat=True)) == set(data)
    assert users.get(username="ahsan.siddiqui").accessstate.roles.get().shift_read
    assert users.get(username="saad.mahmood").is_superuser
    assert users.get(username="areeba.khalid").officer.current.duty == "mis"
    assert Case.objects.count() == 2 and Case.objects.filter(submitted=None).count() == 1
    assert Evidence.objects.count() == 4 and Record.objects.count() == 1
    assert Report.objects.count() == 3 and Candidate.objects.count() == 43
    users.create_user("after")
    release._replace(data)
    assert users.filter(username="after").exists()
