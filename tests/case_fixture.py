"""Load only on a disposable local browser database after the fictional directory."""

import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction

from accounts.models import AccessState, Role
from cases.demo import seed
from organization.models import Officer
from organization.presentation import prepare_file, refresh
from shifts.demo import seed as seed_shifts


@transaction.atomic
def setup():
    if settings.APP_ENV != "local":
        raise RuntimeError("Use a disposable local browser database.")
    seed(local=True)
    user = get_user_model().objects.create_user(
        "trial.field", password=os.environ["CASE_TEST_PASSWORD"]
    )
    officer = Officer.objects.get(code="SIM-003", account=None)
    officer.account = user
    officer.save(update_fields=["account"])
    refresh(local=True)
    seed_shifts(local=True)
    officer.refresh_from_db()
    prepare_file(officer)
    collector = get_user_model().objects.create_user(
        "trial.collector", password=os.environ["CASE_TEST_PASSWORD"]
    )
    role = Role.objects.create(
        name="Collector oversight", network_read=True, case_read=True, shift_read=True
    )
    AccessState.objects.get_or_create(user=collector)[0].roles.add(role)


setup()
