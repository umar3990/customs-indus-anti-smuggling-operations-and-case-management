import pytest
from django.core.exceptions import ImproperlyConfigured

from accounts.models import SeedReceipt
from config import indus_lookups
from organization.models import Lookup


@pytest.mark.django_db(transaction=True)
def test_indus_lookups_guards_and_idempotency(settings):
    settings.APP_ENV = "demo"
    with pytest.raises(ImproperlyConfigured):
        indus_lookups.apply_once()

    Lookup.objects.create(kind="goods", code="GENERAL", label="General merchandise", active=True)
    Lookup.objects.create(kind="goods", code="PETROLEUM", label="Petroleum & POL", active=True)
    Lookup.objects.create(kind="measure", code="BOX", label="boxes", active=True)

    assert indus_lookups._sync() is True
    assert SeedReceipt.objects.filter(pk=indus_lookups.BATCH).exists()
    assert Lookup.objects.filter(kind="goods", active=True).count() == 11
    assert Lookup.objects.filter(kind="measure", active=True).count() == 8
    assert Lookup.objects.filter(kind="document", active=True).count() == 7
    assert Lookup.objects.get(kind="goods", code="GENERAL").active is False
    assert Lookup.objects.get(kind="goods", code="PETROLEUM").label == "POL (Diesel / Petrol)"
    assert Lookup.objects.get(kind="measure", code="BOX").label == "cartons / boxes"
    assert Lookup.objects.filter(kind="goods", code="CIGARETTES", active=True).exists()
    assert Lookup.objects.filter(kind="document", code="RELEASE_ORDER", active=True).exists()

    assert indus_lookups._sync() is False
