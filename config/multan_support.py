"""One-time Multan Additional Collector (AC-MUX) and station Sepoys bootstrap for Render."""

import os

from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured
from django.db import connection, transaction

from accounts.models import AccessState, Event, Role, SeedReceipt
from organization.models import Officer, Posting, Unit
from organization.services import serialize_changes

from .multan_bootstrap import _initial_password_hash
from .review_release import render_target

BATCH = "indus-multan-support-20261229"
REQUIRED_UNITS = ("AC-MUX", "INDUS26-4-F", "INDUS26-4-G", "INDUS26-4-H")

AC_SPEC = (
    "usman.ac",
    "Muhammad",
    "Usman",
    "EMP-AC-MUX",
    "Additional Collector",
    "AC-MUX",
    "Additional Collector",
    "Additional Collector, Multan",
)

AC_ROLE_DEFAULTS = {
    "network_read": True,
    "case_read": True,
    "case_restricted": True,
    "control_read": True,
    "shift_coordinate": True,
}

# Fictional roster — 6 Sepoys per Multan station (no portal login required).
SEPOY_SPECS = (
    # Taunsa Barrage (INDUS26-4-F)
    ("SEP-4F-01", "Imran Qureshi", "INDUS26-4-F"),
    ("SEP-4F-02", "Kashif Mehmood", "INDUS26-4-F"),
    ("SEP-4F-03", "Nadeem Abbas", "INDUS26-4-F"),
    ("SEP-4F-04", "Rashid Latif", "INDUS26-4-F"),
    ("SEP-4F-05", "Tariq Jamil", "INDUS26-4-F"),
    ("SEP-4F-06", "Waqas Akram", "INDUS26-4-F"),
    # Ghazi Ghat (INDUS26-4-G)
    ("SEP-4G-01", "Adnan Haider", "INDUS26-4-G"),
    ("SEP-4G-02", "Faisal Nawaz", "INDUS26-4-G"),
    ("SEP-4G-03", "Junaid Ashraf", "INDUS26-4-G"),
    ("SEP-4G-04", "Kamran Bhatti", "INDUS26-4-G"),
    ("SEP-4G-05", "Sajid Hussain", "INDUS26-4-G"),
    ("SEP-4G-06", "Zubair Alam", "INDUS26-4-G"),
    # Zahir Pir (INDUS26-4-H)
    ("SEP-4H-01", "Arslan Ghani", "INDUS26-4-H"),
    ("SEP-4H-02", "Farhan Saleem", "INDUS26-4-H"),
    ("SEP-4H-03", "Irshad Ahmed", "INDUS26-4-H"),
    ("SEP-4H-04", "Naveed Anjum", "INDUS26-4-H"),
    ("SEP-4H-05", "Salman Gillani", "INDUS26-4-H"),
    ("SEP-4H-06", "Yasir Arafat", "INDUS26-4-H"),
)


def apply_once():
    db = connection.settings_dict
    allowed = (
        render_target()
        and db["NAME"] == "customs_indus_demo_db"
        and os.getenv("RENDER_EXTERNAL_HOSTNAME") == "customs-indus-demo.onrender.com"
    )
    if not allowed:
        raise ImproperlyConfigured("Multan support bootstrap database target mismatch.")
    if SeedReceipt.objects.filter(pk=BATCH).exists():
        return False
    return _bootstrap()


@transaction.atomic
def _bootstrap():
    serialize_changes()
    if SeedReceipt.objects.filter(pk=BATCH).exists():
        return False

    units = {u.code: u for u in Unit.objects.filter(code__in=REQUIRED_UNITS, active=True)}
    missing = [code for code in REQUIRED_UNITS if code not in units]
    if missing:
        print(f"Multan support bootstrap skipped. Missing active units: {', '.join(missing)}.")
        return False

    role, _ = Role.objects.get_or_create(name=AC_SPEC[6], defaults=AC_ROLE_DEFAULTS)
    users_model = get_user_model()
    password_hash, password_mode = _initial_password_hash()

    created_users = 0
    created_officers = 0
    created_postings = 0

    (
        username,
        first_name,
        last_name,
        emp_code,
        designation,
        unit_code,
        _role_name,
        office_label,
    ) = AC_SPEC
    user = users_model.objects.filter(username__iexact=username).first()
    if user is None:
        user = users_model.objects.create(
            username=username,
            first_name=first_name,
            last_name=last_name,
            is_active=True,
            is_staff=False,
            is_superuser=False,
        )
        if password_hash:
            user.password = password_hash
        else:
            user.set_unusable_password()
        user.save(update_fields=["password"])
        created_users += 1
    state, _ = AccessState.objects.get_or_create(
        user=user, defaults={"temporary": True, "office": office_label}
    )
    if not state.office and office_label:
        state.office = office_label
        state.save(update_fields=["office"])
    state.roles.add(role)

    ac_officer = Officer.objects.filter(code=emp_code).first()
    if ac_officer is None and not Officer.objects.filter(account=user).exists():
        ac_officer = Officer.objects.create(
            code=emp_code,
            name=f"{first_name} {last_name}".strip(),
            designation=designation,
            account=user,
            active=True,
        )
        created_officers += 1
    if (
        ac_officer is not None
        and not Posting.objects.filter(officer=ac_officer, ended=None).exists()
    ):
        unit = units[unit_code]
        Posting.objects.create(
            officer=ac_officer,
            unit=unit,
            duty="office",
            unit_label=str(unit),
        )
        created_postings += 1

    for code, name, station_code in SEPOY_SPECS:
        officer = Officer.objects.filter(code=code).first()
        if officer is None:
            officer = Officer.objects.create(
                code=code,
                name=name,
                designation="Sepoy",
                account=None,
                active=True,
            )
            created_officers += 1
        if not Posting.objects.filter(officer=officer, ended=None).exists():
            unit = units[station_code]
            Posting.objects.create(
                officer=officer,
                unit=unit,
                duty="support",
                unit_label=str(unit),
            )
            created_postings += 1

    SeedReceipt.objects.create(batch=BATCH)
    Event.objects.create(
        actor="System setup",
        action="Multan Additional Collector and Sepoys added",
        target=BATCH,
        changes={
            "users": created_users,
            "officers": created_officers,
            "postings": created_postings,
            "password_mode": password_mode,
        },
    )
    print(
        f"Multan support applied ({BATCH}): users={created_users}, "
        f"officers={created_officers}, postings={created_postings}, "
        f"password_mode={password_mode}."
    )
    return True
