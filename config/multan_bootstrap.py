"""One-time Multan Region + HQ Multan operational seat bootstrap for Render."""

import os
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.exceptions import ImproperlyConfigured
from django.db import connection, transaction

from accounts.models import AccessState, Event, Role, SeedReceipt
from organization.models import Lookup, Officer, Posting, Unit
from organization.services import serialize_changes
from shifts.models import Rule
from shifts.services import PRESETS, local_day, publish

from .dev_secrets import shared_dev_password_hash
from .review_release import render_target

BATCH = "indus-multan-ops-20261229"
REQUIRED_UNITS = (
    "INDUS-HQ",
    "HQ-CTRL",
    "REG-MUX",
    "WH-MUX",
    "INDUS26-4-F",
    "INDUS26-4-G",
    "INDUS26-4-H",
)
STATION_CODES = ("INDUS26-4-F", "INDUS26-4-G", "INDUS26-4-H")

# Matches the exact role names configured in the portal (get_or_create preserves existing edits).
ROLE_SPECS = {
    "Collector": {
        "directory_read": True,
        "audit_read": True,
        "network_read": True,
        "case_read": True,
        "case_restricted": True,
        "shift_read": True,
        "shift_coordinate": True,
        "control_read": True,
    },
    "HQ · Control Room Officer": {
        "network_read": True,
        "control_read": True,
        "shift_read": True,
        "shift_coordinate": True,
        "case_read": True,
    },
    "Operations / Shift Manager (HQ)": {
        "audit_read": True,
        "network_read": True,
        "control_read": True,
        "shift_read": True,
        "shift_manage": True,
        "shift_coordinate": True,
    },
    "Regional Deputy Collector": {
        "directory_read": True,
    },
    "Warehouse / Dry Port Custodian": {},
    "Sub-Inspector": {},
    "MIS Officer": {
        "shift_submit": True,
    },
    "Inspector": {},
}

# Seat profiles using user-supplied names in firstname.designation username format.
SEAT_SPECS = (
    # HQ Multan (existing omar.collector is retained as the single Collector)
    (
        "ayesha.cro",
        "Ayesha",
        "Khan",
        "EMP-HQ-002",
        "Control Room Officer",
        "HQ-CTRL",
        "office",
        "HQ · Control Room Officer",
        "Indus HQ · Control Room",
    ),
    (
        "ahmed.manager",
        "Ahmed",
        "Raza",
        "EMP-HQ-003",
        "Operations / Shift Manager",
        "INDUS-HQ",
        "office",
        "Operations / Shift Manager (HQ)",
        "Indus HQ · Multan",
    ),
    # Multan Region & Warehouse
    (
        "fatima.dc",
        "Fatima",
        "Zahra",
        "EMP-MUX-DC",
        "Deputy Collector",
        "REG-MUX",
        "dc",
        "Regional Deputy Collector",
        "Multan Region",
    ),
    (
        "bilal.custodian",
        "Bilal",
        "Tariq",
        "EMP-WH-MUX",
        "Warehouse Custodian",
        "WH-MUX",
        "custody",
        "Warehouse / Dry Port Custodian",
        "Multan State Warehouse",
    ),
    # Taunsa Barrage (INDUS26-4-F)
    (
        "ali.si",
        "Ali",
        "Hassan",
        "EMP-4F-01",
        "Sub-Inspector",
        "INDUS26-4-F",
        "lead",
        "Sub-Inspector",
        "Taunsa Barrage",
    ),
    (
        "hina.mis",
        "Hina",
        "Malik",
        "EMP-4F-02",
        "MIS Officer",
        "INDUS26-4-F",
        "mis",
        "MIS Officer",
        "Taunsa Barrage",
    ),
    (
        "hamza.inspector",
        "Hamza",
        "Khalid",
        "EMP-4F-03",
        "Inspector",
        "INDUS26-4-F",
        "inspection",
        "Inspector",
        "Taunsa Barrage",
    ),
    # Ghazi Ghat (INDUS26-4-G)
    (
        "zain.si",
        "Zain-ul-Abidin",
        "",
        "EMP-4G-01",
        "Sub-Inspector",
        "INDUS26-4-G",
        "lead",
        "Sub-Inspector",
        "Ghazi Ghat",
    ),
    (
        "sana.mis",
        "Sana",
        "Javed",
        "EMP-4G-02",
        "MIS Officer",
        "INDUS26-4-G",
        "mis",
        "MIS Officer",
        "Ghazi Ghat",
    ),
    (
        "umar.inspector",
        "Umar",
        "Farooq",
        "EMP-4G-03",
        "Inspector",
        "INDUS26-4-G",
        "inspection",
        "Inspector",
        "Ghazi Ghat",
    ),
    # Zahir Pir (INDUS26-4-H)
    (
        "daniyal.si",
        "Daniyal",
        "Siddiqui",
        "EMP-4H-01",
        "Sub-Inspector",
        "INDUS26-4-H",
        "lead",
        "Sub-Inspector",
        "Zahir Pir",
    ),
    (
        "amina.mis",
        "Amina",
        "Sheikh",
        "EMP-4H-02",
        "MIS Officer",
        "INDUS26-4-H",
        "mis",
        "MIS Officer",
        "Zahir Pir",
    ),
    (
        "mahnoor.inspector",
        "Mahnoor",
        "Baloch",
        "EMP-4H-03",
        "Inspector",
        "INDUS26-4-H",
        "inspection",
        "Inspector",
        "Zahir Pir",
    ),
)

GOODS_DEFAULTS = {
    "GENERAL": "General merchandise",
    "FOOD": "Food",
    "MEDICINE": "Medicine",
    "ELECTRONICS": "Electronics",
    "TEXTILES": "Textiles",
    "PETROLEUM": "Petroleum & POL",
    "OTHER": "Other",
}
MEASURE_DEFAULTS = {"KG": "kg", "L": "litres", "PCS": "pieces", "BOX": "boxes", "M": "metres"}

RULE_TITLE = "Indus 8-hour shift return guidance (DES / MES)"
RULE_SOURCE = (
    "Collectorate of Customs Enforcement, Indus — operational draft (pending official notification)"
)
RULE_CHECKLIST = "\n".join(
    (
        "List all officers, MIS staff, and sepoys on duty by name or staff ID",
        "Confirm either zero enforcement activity or exact detention and seizure counts",
        "Summarize seized/detained goods with provisional dip or weight remarks if pending",
        "Verify each case entered has memo serial, vehicles, and persons logged",
        "Record pending inquiries, dip measurements, lab tests, or warehouse transfers",
        "Complete outgoing-to-incoming shift handover notes before filing",
        "Attach signed correction reason if amending a previously submitted return",
    )
)


def _initial_password_hash():
    raw = os.getenv("MULTAN_INITIAL_PASSWORD", "").strip()
    if raw:
        return make_password(raw), "env_password"
    dev_hash = shared_dev_password_hash()
    if dev_hash:
        return dev_hash, "shared_dev"
    return None, "admin_reset_required"


def apply_once():
    db = connection.settings_dict
    allowed = (
        render_target()
        and db["NAME"] == "customs_indus_demo_db"
        and os.getenv("RENDER_EXTERNAL_HOSTNAME") == "customs-indus-demo.onrender.com"
    )
    if not allowed:
        raise ImproperlyConfigured("Multan bootstrap database target mismatch.")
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
        print(f"Multan bootstrap skipped. Missing active units: {', '.join(missing)}.")
        return False

    for code, label in GOODS_DEFAULTS.items():
        Lookup.objects.get_or_create(kind="goods", code=code, defaults={"label": label})
    for code, label in MEASURE_DEFAULTS.items():
        Lookup.objects.get_or_create(kind="measure", code=code, defaults={"label": label})

    roles = {}
    for name, flags in ROLE_SPECS.items():
        role, _ = Role.objects.get_or_create(name=name, defaults=flags)
        roles[name] = role

    users_model = get_user_model()
    password_hash, password_mode = _initial_password_hash()
    created_users = 0
    created_officers = 0
    created_postings = 0

    existing_collector = users_model.objects.filter(username__iexact="omar.collector").first()
    if existing_collector is not None:
        state, _ = AccessState.objects.get_or_create(
            user=existing_collector,
            defaults={"temporary": False, "office": "Indus HQ · Multan"},
        )
        if not state.office:
            state.office = "Indus HQ · Multan"
            state.save(update_fields=["office"])

    for (
        username,
        first_name,
        last_name,
        emp_code,
        designation,
        unit_code,
        duty,
        role_name,
        office_label,
    ) in SEAT_SPECS:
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
        if role_name:
            state.roles.add(roles[role_name])

        officer = Officer.objects.filter(code=emp_code).first()
        if officer is None and not Officer.objects.filter(account=user).exists():
            officer = Officer.objects.create(
                code=emp_code,
                name=f"{first_name} {last_name}".strip(),
                designation=designation,
                account=user,
                active=True,
            )
            created_officers += 1
        if officer is not None and not Posting.objects.filter(officer=officer, ended=None).exists():
            unit = units[unit_code]
            if (
                duty == "lead"
                and Posting.objects.filter(unit=unit, ended=None, duty="lead").exists()
            ):
                continue
            Posting.objects.create(
                officer=officer,
                unit=unit,
                duty=duty,
                unit_label=str(unit),
            )
            created_postings += 1

    day = local_day()
    rule = Rule.objects.filter(title=RULE_TITLE).order_by("-pk").first()
    if rule is None:
        rule = Rule.objects.create(
            title=RULE_TITLE,
            source=RULE_SOURCE,
            effective=day,
            grace=30,
            escalate=90,
            exceptions=(
                "Continuous PKT schedule across all days; no automatic pause. "
                "Note active interception, dip measurement, or court delays in handover."
            ),
            responsible="Station shift in-charge (Lead Sub-Inspector)",
            recipient="Regional Deputy Collector (cc: Control Room)",
            instructions=RULE_CHECKLIST,
            documents="Shift return log, duty roster, detention memo/inventory, handover note",
            warning=(
                "Internal draft target. Confirm zero activity explicitly when no case occurred; "
                "mark estimated quantities as subject to final dip or weighing."
            ),
        )

    stations = [units[code] for code in STATION_CODES]
    for name, (start, end) in PRESETS.items():
        publish(None, stations, day, day + timedelta(days=6), name, start, end, rule)

    SeedReceipt.objects.create(batch=BATCH)
    Event.objects.create(
        actor="System setup",
        action="Multan Region operational bootstrap applied",
        target=BATCH,
        changes={
            "users": created_users,
            "officers": created_officers,
            "postings": created_postings,
            "password_mode": password_mode,
        },
    )
    print(
        f"Multan bootstrap applied ({BATCH}): users={created_users}, "
        f"officers={created_officers}, postings={created_postings}, "
        f"shifts_days=7, password_mode={password_mode}."
    )
    return True
