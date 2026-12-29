import pytest
from django.core.exceptions import ImproperlyConfigured

from accounts.models import Role, SeedReceipt
from config import multan_support
from organization.models import Officer, Posting, Unit


@pytest.mark.django_db(transaction=True)
def test_multan_support_guards_and_idempotency(settings, django_user_model):
    settings.APP_ENV = "demo"
    with pytest.raises(ImproperlyConfigured):
        multan_support.apply_once()

    assert multan_support._bootstrap() is False
    assert not SeedReceipt.objects.filter(pk=multan_support.BATCH).exists()

    hq = Unit.objects.create(code="INDUS-HQ", name="Indus HQ", kind="HQ")
    Unit.objects.create(
        code="AC-MUX", name="Additional Collector, Multan", kind="OFFICE", parent=hq
    )
    region = Unit.objects.create(code="REG-MUX", name="Multan Region", kind="REGION", parent=hq)
    Unit.objects.create(code="INDUS26-4-F", name="Taunsa Barrage", kind="DES", parent=region)
    Unit.objects.create(code="INDUS26-4-G", name="Ghazi Ghat", kind="DES", parent=region)
    Unit.objects.create(code="INDUS26-4-H", name="Zahir Pir", kind="DES", parent=region)

    assert multan_support._bootstrap() is True
    assert SeedReceipt.objects.filter(pk=multan_support.BATCH).exists()
    assert django_user_model.objects.filter(username="usman.ac").exists()
    assert Role.objects.filter(name="Additional Collector").exists()
    assert Officer.objects.count() == 19
    assert Posting.objects.count() == 19
    assert Posting.objects.filter(unit__code="AC-MUX", duty="office", ended=None).count() == 1
    for code in ("INDUS26-4-F", "INDUS26-4-G", "INDUS26-4-H"):
        assert Posting.objects.filter(unit__code=code, duty="support", ended=None).count() == 6
    assert Officer.objects.filter(designation="Sepoy", account=None).count() == 18

    assert multan_support._bootstrap() is False
    assert Officer.objects.count() == 19
