"""Load only on a disposable local browser database after the fictional directory."""

import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction

from cases.demo import seed
from organization.models import Officer
from organization.presentation import refresh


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


setup()
