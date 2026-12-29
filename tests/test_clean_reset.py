import pytest
from django.core.exceptions import ImproperlyConfigured
from django.utils import timezone

from accounts.models import AccessState, Event, Role, SeedReceipt
from cases.models import Case
from config import clean_reset
from organization.models import Candidate, Lookup, Officer, Posting, ReferencePack, Unit
from shifts.models import Rule, Shift


@pytest.mark.django_db(transaction=True)
def test_clean_reset_keeps_baseline_and_prevents_replay(settings, django_user_model):
    settings.APP_ENV = "demo"
    with pytest.raises(ImproperlyConfigured):
        clean_reset.apply_once()

    users = django_user_model.objects
    admin = users.create_superuser("saad.mahmood", password="test-password-123")
    other = users.create_user("hamza.farooq", password="test-password-123")
    AccessState.objects.create(user=admin)
    other_state = AccessState.objects.create(user=other)
    role_admin = Role.objects.create(name="Collector", network_read=True, case_read=True)
    role_si = Role.objects.create(name="Sub-Inspector", shift_submit=True)
    other_state.roles.add(role_si)

    SeedReceipt.objects.create(batch="indus-review-20261227")
    SeedReceipt.objects.create(batch="i05a-01")
    lookup = Lookup.objects.create(kind="goods", code="PETROLEUM", label="Petroleum & POL")
    pack = ReferencePack.objects.create(fingerprint="abc123", schema=1, sources={})
    candidate = Candidate.objects.create(
        pack=pack,
        key="k1",
        data={"source_id": "s1", "label": "Sample"},
        difference="added",
        decision="approved",
        reviewer=other,
        reviewed=timezone.now(),
    )
    station = Unit.objects.create(code="INDUS-DES1", name="Moachko", kind="DES")
    officer = Officer.objects.create(
        code="OFF-1", name="Mushtaq", designation="Sub-Inspector", account=other
    )
    Posting.objects.create(officer=officer, unit=station, duty="lead", unit_label="Moachko")
    now = timezone.now()
    rule = Rule.objects.create(
        title="Old rule",
        source="Draft",
        effective=now.date(),
        exceptions="None",
        responsible="Lead",
        recipient="DC",
    )
    Shift.objects.create(
        station=station,
        label="Moachko",
        name="Morning",
        day=now.date(),
        start=now,
        end=now + timezone.timedelta(hours=8),
        rule=rule,
    )
    Case.objects.create(
        station=station,
        station_label="Moachko",
        kind="detention",
        route="field",
        occurred=now,
        operator=other,
        officer=officer,
        officer_label="Mushtaq",
        preparer="Mushtaq",
        place="Moachko",
        authority="Customs Act",
        grounds="Routine check",
    )
    Event.objects.create(actor="hamza.farooq", action="Sign in")

    assert clean_reset._reset() is True
    assert list(users.values_list("username", flat=True)) == ["saad.mahmood"]
    assert set(Role.objects.values_list("pk", flat=True)) == {role_admin.pk, role_si.pk}
    assert list(Lookup.objects.values_list("pk", flat=True)) == [lookup.pk]
    assert SeedReceipt.objects.filter(batch="indus-review-20261227").exists()
    assert SeedReceipt.objects.filter(batch="i05a-01").exists()
    assert SeedReceipt.objects.filter(batch=clean_reset.BATCH).exists()
    candidate.refresh_from_db()
    assert candidate.decision == "pending"
    assert candidate.reviewer_id is None
    assert candidate.reviewed is None
    assert Unit.objects.count() == 0
    assert Officer.objects.count() == 0
    assert Posting.objects.count() == 0
    assert Rule.objects.count() == 0
    assert Shift.objects.count() == 0
    assert Case.objects.count() == 0
    assert Event.objects.count() == 0

    users.create_user("after.reset", password="test-password-123")
    assert clean_reset._reset() is False
    assert users.filter(username="after.reset").exists()


@pytest.mark.django_db(transaction=True)
def test_clean_reset_skips_when_admin_missing(django_user_model):
    django_user_model.objects.create_user("ordinary", password="test-password-123")
    assert clean_reset._reset() is False
    assert django_user_model.objects.filter(username="ordinary").exists()
    assert not SeedReceipt.objects.filter(batch=clean_reset.BATCH).exists()
