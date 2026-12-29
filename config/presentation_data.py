"""Repeatable presentation modules. Each step and its receipt commit together."""

from calendar import monthrange
from datetime import datetime, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from accounts.models import AccessState, Role, SeedReceipt, record
from cases.command import corridor_references
from cases.models import Case, Event, Item, Party, Vehicle
from organization.models import Lookup, Officer, Posting, Unit
from organization.services import serialize_changes
from shifts.models import Report, Rule, Shift
from shifts.services import PRESETS, ZONE

PREFIX = "hq-history-v1:"
FIRST = (
    "Adeel",
    "Sara",
    "Hassan",
    "Mariam",
    "Raza",
    "Nadia",
    "Bilal",
    "Zara",
    "Imran",
    "Farah",
    "Usman",
    "Ayesha",
    "Kamran",
    "Hina",
    "Fahad",
    "Sana",
    "Omar",
    "Amina",
    "Talha",
)
LAST = (
    "Ahmed",
    "Malik",
    "Farooq",
    "Qureshi",
    "Khan",
    "Siddiqui",
    "Akhtar",
    "Shah",
    "Mirza",
    "Iqbal",
    "Saeed",
    "Rashid",
    "Tariq",
    "Aziz",
    "Aslam",
    "Latif",
    "Rafiq",
    "Nawaz",
    "Arif",
    "Saleem",
    "Sadiq",
    "Yasin",
    "Nasir",
    "Abbas",
    "Hameed",
    "Khalid",
    "Rauf",
    "Hussain",
    "Zaman",
    "Javed",
    "Ali",
)
REGIONS = {"6": "Upper Indus", "4": "Central Indus", "3": "Lower Indus", "1": "Coastal Division"}


def station_key(ref):
    return f"{ref['source_id']}-{ref['table_row']}-{ref['entry']}".upper()


def office(code, name, kind, parent):
    return Unit.objects.create(
        code=code,
        name=name,
        kind=kind,
        parent=parent,
        location=f"{name} · administrative complex",
        contact=f"{code.lower()}@example.invalid",
    )


def staff(unit, identifier, number, title, duty, permissions=()):
    from config.dev_secrets import apply_shared_dev_password

    first, last = FIRST[number % len(FIRST)], LAST[(number // len(FIRST)) % len(LAST)]
    user = get_user_model().objects.create_user(
        username=f"indus.{identifier.lower()}", first_name=first, last_name=last
    )
    has_shared = apply_shared_dev_password(user)
    state = AccessState.objects.create(user=user, temporary=not has_shared)
    if permissions:
        role, _ = Role.objects.get_or_create(
            name=f"Presentation · {title}", defaults=dict.fromkeys(permissions, True)
        )
        state.roles.add(role)
    person = Officer.objects.create(
        code=f"P-{identifier}", name=f"{first} {last}", designation=title, account=user
    )
    Posting.objects.create(unit=unit, officer=person, duty=duty, unit_label=str(unit))
    return person


def six_months_before(day):
    month = (day.month + 5) % 12 + 1
    year = day.year - (day.month <= 6)
    return day.replace(year=year, month=month, day=min(day.day, monthrange(year, month)[1]))


def structure(actor, anchor):
    hq = Unit.objects.filter(code="SIM-HQ").first() or office(
        "P-HQ", "Indus headquarters", "HQ", None
    )
    oversight = ("network_read", "case_read", "shift_read")
    if not Officer.objects.filter(
        postings__unit=hq, designation="Collector", account__isnull=False
    ).exists():
        staff(hq, "HQ-C", 590, "Collector", "office", oversight)
    for i, title in enumerate(("Additional Collector", "Deputy Collector", "Assistant Collector")):
        staff(hq, f"HQ-{i}", 591 + i, title, "office", oversight)
    for i, (key, name) in enumerate(REGIONS.items()):
        region = office("P-REG-" + key, name, "REGION", hq)
        staff(region, f"REG-{key}", 595 + i, "Deputy Collector", "dc")
    for i, (code, name, title, kind, duty) in enumerate(
        (
            ("CTRL", "Headquarters Control Room", "Control Room Officer", "BRANCH", "office"),
            ("ASO", "Anti-Smuggling Organization", "Case Officer", "BRANCH", "office"),
            ("INP", "Investigation and Prosecution", "Investigation Officer", "BRANCH", "office"),
            ("AUC", "Auction Branch", "Auction Officer", "BRANCH", "office"),
            ("WH", "State Warehouse", "Warehouse Custodian", "WAREHOUSE", "custody"),
            ("PORT", "Inland Dry Port", "Custodian", "PORT", "custody"),
        )
    ):
        branch = office("P-" + code, name, kind, hq)
        staff(branch, code, 600 + i, title, duty, ("control_read",) if code == "CTRL" else ())
    Rule.objects.create(
        title="Indus presentation roster",
        source="Presentation scheduling assumption",
        effective=six_months_before(anchor),
        grace=30,
        escalate=60,
        exceptions="Continuous PKT schedule",
        responsible="Station shift in-charge",
        recipient="Regional Deputy Collector",
        author=actor,
    )


def station_history(actor, anchor, index, ref):
    region = Unit.objects.get(code="P-REG-" + ref["table_row"])
    code = station_key(ref)
    if Unit.objects.filter(code=code).exists():
        raise ValidationError(
            f"{code} is already in use. Review the existing unit before provisioning."
        )
    station = office(code, ref["display_name"], "MES" if ref["kind"] == "MES" else "DES", region)
    band = index % 3 + 1

    def team(prefix, count, title, duty, offset):
        return [
            staff(
                station,
                f"{index + 1:02d}-{prefix}{j + 1}",
                index * 23 + offset + j,
                title,
                "lead" if prefix == "SI" and j == 0 else duty,
            )
            for j in range(count)
        ]

    mis = team("MIS", 3, "MIS Officer", "mis", 0)
    inspectors = team("SI", 3 * band, "Sub-Inspector", "inspection", 3)
    guards = team("SP", 6, "Sepoy", "support", 12)
    rule = Rule.objects.get(
        title="Indus presentation roster", source="Presentation scheduling assumption"
    )
    catalogue = [
        (
            Lookup.objects.get_or_create(kind="goods", code=code, defaults={"label": label})[0],
            description,
        )
        for code, label, description in (
            ("TEXTILES", "Textiles", "Woven cotton fabric rolls"),
            ("ELECTRONICS", "Electronics", "Electrical control modules"),
            ("FOOD", "Food", "Packaged tea cartons"),
            ("GENERAL", "General merchandise", "Industrial bearing assemblies"),
            ("PETROLEUM", "Petroleum & POL", "Iranian Petrol (bulk POL)"),
        )
    ]
    petrol_cat = catalogue[-1][0]
    unit, _ = Lookup.objects.get_or_create(kind="measure", code="PCS", defaults={"label": "pieces"})
    unit_litres, _ = Lookup.objects.get_or_create(
        kind="measure", code="L", defaults={"label": "litres"}
    )
    first = six_months_before(anchor)
    shifts = []
    reports = []
    cases = []
    participants = []
    items = []
    vehicles = []
    events = []
    now = timezone.now()
    for day_index in range((anchor - first).days + 1):
        day = first + timedelta(days=day_index)
        for slot, (name, (start, _)) in enumerate(PRESETS.items()):
            begin = datetime.combine(day, start, ZONE)
            end = begin + timedelta(hours=8)
            finished = end <= now
            seq = day_index * 3 + slot
            active = finished and (seq + index) % (12 - band * 2) == 0
            inspector = inspectors[slot * band + day_index % band]
            operator = mis[slot].account
            filed = end + timedelta(minutes=8) if end + timedelta(minutes=8) <= now else None
            shift = Shift(
                station=station,
                region=region,
                label=str(station),
                name=name,
                day=day,
                start=begin,
                end=end,
                publisher=actor,
                rule=rule,
                due=end + timedelta(minutes=30),
                escalation=end + timedelta(hours=1),
                assignee=inspector.account,
                filed=filed,
                zero=not active if filed else None,
            )
            shifts.append(shift)
            seizure = active and (day_index + index) % 3 == 0
            goods, description = catalogue[(day_index + slot + index) % len(catalogue)]
            if filed:
                reports.append(
                    Report(
                        shift=shift,
                        version=1,
                        author=operator,
                        officers=", ".join(
                            p.name for p in (mis[slot], inspector, *guards[slot * 2 : slot * 2 + 2])
                        ),
                        zero=not active,
                        cases=int(active),
                        seizures=int(seizure),
                        detentions=int(active and not seizure),
                        goods=description if active else "",
                        pending="File review" if active else "None",
                        handover="Register and inventory reconciled at shift change.",
                    )
                )
            if not active:
                continue
            when = begin + timedelta(hours=2)
            case = Case(
                station=station,
                region=region,
                station_label=str(station),
                kind="seizure" if seizure else "detention",
                route="field",
                serial=f"ST{index + 1:02d}/{day:%y%m%d}/{slot + 1}",
                occurred=when,
                operator=operator,
                officer=inspector,
                officer_label=inspector.name,
                preparer=inspector.name,
                place=station.location,
                authority="Station examination record",
                grounds="Consignment documentation referred for verification.",
                submitted=when + timedelta(minutes=30),
            )
            cases.append(case)
            participants.append(
                Party(
                    case=case,
                    role="Possessor",
                    name=f"{FIRST[(seq + index) % len(FIRST)]} {LAST[seq % len(LAST)]}",
                    details="Consignment representative",
                )
            )
            for witness in guards[slot * 2 : slot * 2 + 2]:
                participants.append(
                    Party(
                        case=case,
                        role="Witness",
                        officer=witness,
                        name=witness.name,
                        snapshot=witness.designation,
                    )
                )
            qty = 12 + (seq + index) % 70
            items.append(
                Item(
                    case=case,
                    category=goods,
                    category_label=goods.label,
                    unit=unit,
                    unit_label=unit.label,
                    description=description,
                    quantity=qty,
                    packages=qty,
                    packing="Numbered packages",
                    quality="Commercial grade",
                    condition="Intact",
                    value=qty * (4500 + index * 110),
                )
            )
            if (day_index + slot) % 4 == 0:
                vehicles.append(
                    Vehicle(
                        case=case,
                        registration=f"TR-{index + 1:02d}-{seq:03d}",
                        make="Light goods carrier",
                        status="Seized" if seizure else "Detained",
                        location=station.location,
                        condition="Recorded on arrival",
                        basis="Separate conveyance entry",
                        value=650000 + index * 50000,
                    )
                )
            events.append(
                Event(
                    case=case,
                    actor=operator,
                    at=case.submitted,
                    action="Submitted for officer verification",
                )
            )
    Shift.objects.bulk_create(shifts, batch_size=300)
    Report.objects.bulk_create(reports, batch_size=300)
    for report in reports:
        report.created = report.shift.filed
    Report.objects.bulk_update(reports, ["created"], batch_size=300)
    Case.objects.bulk_create(cases)
    for case in cases:
        case.entered = case.submitted - timedelta(minutes=15)
    Case.objects.bulk_update(cases, ["entered"])
    Party.objects.bulk_create(participants)
    Item.objects.bulk_create(items)
    Vehicle.objects.bulk_create(vehicles)
    Event.objects.bulk_create(events)
    if code == "INDUS26-1-A":
        moachko_detention_case(
            station=station,
            region=region,
            operator=mis[0].account,
            officer=inspectors[0],
            petrol_cat=petrol_cat,
            unit_litres=unit_litres,
            now=now,
        )


def moachko_detention_case(*, station, region, operator, officer, petrol_cat, unit_litres, now):
    occurred = min(datetime(2026, 12, 28, 9, 35, tzinfo=ZONE), now - timedelta(hours=1))
    submitted = min(datetime(2026, 12, 28, 18, 0, tzinfo=ZONE), now)
    if submitted <= occurred:
        submitted = occurred + timedelta(minutes=30)
    interception = (
        "On 28 December 2026 at 9:35 AM, the Customs staff were on routine patrolling duty. "
        "A Hino oil tanker was observed going through a katcha route, apparently to avoid the "
        "check post. On suspicion, the staff acted promptly, intercepted the tanker and took it "
        "into custody. It was brought, along with the persons on board, to Moachko Check Post."
    )
    findings = (
        "The persons concerned produced Lakpass auction documents, which were being misused, as "
        "the same number plate was to be used on a different vehicle. The engine number on the "
        "vehicle did not match the handwritten number on the documents. Further inquiry "
        "established that Iranian petrol was being smuggled by misusing these auction documents."
    )
    statement = (
        "He admitted operating two different vehicles on the same number plate, TTA-007, with "
        "different body frames and other particulars. On an earlier trip, he passed through "
        "katcha route with goods, and unloaded that vehicle on the 26th. This time, he fixed "
        "the same number plate on his other vehicle with the intention of smuggling. He bypassed "
        "the check post through a katcha route, which he stated they often did. He stated that "
        "the staff had caused him no physical harm."
    )
    case = Case.objects.create(
        station=station,
        region=region,
        station_label=str(station),
        kind="detention",
        route="paper",
        serial="MCK/DT/0007",
        subject="Detention of Oil Tanker TTA-007 Carrying Iranian Petrol",
        occurred=occurred,
        reported_at=submitted,
        operator=operator,
        officer=officer,
        officer_label=f"{officer.code} · {officer.name} · {officer.designation}",
        preparer="SI Mushtaq · Moachko Customs Check Post",
        place="DES Mochko · Moachko Customs Check Post",
        authority="Detention Report · Moachko Customs Check Post (28 Dec 2026 · 06:00 PM)",
        grounds=interception,
        findings=findings,
        statement=statement,
        submitted=submitted,
    )
    case.entered = submitted - timedelta(minutes=15)
    case.save(update_fields=["entered"])

    driver = Party.objects.create(
        case=case,
        role="Driver",
        name="Mehmood Baloch",
        father_name="Muhammad Ali",
        cnic="42301-9930194-7",
        details="Admitted operating two different vehicles on plate TTA-007",
    )
    Party.objects.create(
        case=case,
        role="Carrier",
        name="Ali Asghar",
        father_name="Junaid",
        cnic="42301-2149090-7",
        details="Conductor · Apprehended with oil tanker TTA-007",
    )
    for role, officer_name, detail in (
        ("Seizing officer", "SI Mushtaq", "Sub-Inspector · Moachko Check Post"),
        ("Seizing officer", "SI Abdul Haq", "Sub-Inspector · Moachko Check Post"),
        ("Seizing officer", "SI Mashail Khan", "Sub-Inspector · Moachko Check Post"),
        ("Seizing officer", "MIS Muhammad Fayaz", "MIS Officer · Assisting seizing party"),
        ("Seizing officer", "MIS Saqibullah", "MIS Officer · Assisting seizing party"),
    ):
        Party.objects.create(case=case, role=role, name=officer_name, details=detail)
    for sepoy_name in (
        "Muhammad Waqas",
        "Abdul Jabbar",
        "Sami Ullah",
        "Asif Ali",
        "Karim Dinno",
    ):
        Party.objects.create(
            case=case,
            role="Sepoy",
            name=sepoy_name,
            details="Seizing patrol party · Moachko Customs Check Post",
        )
    tanker = Vehicle.objects.create(
        case=case,
        registration="TTA-007",
        make="HTV, Oil Tanker · Hino (Model 2008)",
        chassis="AK1JRKA-89892",
        engine="Mismatch against handwritten Lakpass auction document",
        owner="Lakpass auction document claimant (under inquiry)",
        driver=driver,
        carrier="Driver Mehmood Baloch · Conductor Ali Asghar",
        condition="Intercepted on katcha route; different body frame from prior trip",
        location="Moachko Customs Check Post",
        status="Detained",
        basis="Detention Report 28 Dec 2026 · Misused Lakpass auction documents & plate TTA-007",
        value=Decimal("8000000.00"),
    )
    Item.objects.create(
        case=case,
        vehicle=tanker,
        category=petrol_cat,
        category_label=petrol_cat.label,
        unit=unit_litres,
        unit_label=unit_litres.label,
        description="Iranian Petrol (approx. quantity pending dip measurement)",
        marks="Oil Tanker TTA-007",
        quantity=Decimal("13500"),
        packages=1,
        packing="Oil tanker bulk compartments",
        quality="Iranian origin (suspected smuggled POL)",
        condition="Bulk liquid in tanker; exact quantity and value after dip measurement",
        unit_rate=Decimal("305.00"),
        value=Decimal("4120000.00"),
        provisional_measurement=True,
        attributes="Note: The exact quantity and value will be determined after dip measurement.",
    )
    Event.objects.create(
        case=case,
        actor=operator,
        at=submitted,
        action="Submitted for officer verification",
    )


def review_file(actor, anchor, index, ref):
    from cases.files import store
    from cases.models import Evidence, Record
    from cases.outcomes import DecisionForm, apply
    from cases.services import branded_pdf, packet

    case = (
        Case.objects.select_for_update()
        .filter(station__code=station_key(ref), kind="detention")
        .order_by("-occurred")
        .first()
    )
    if not case:
        raise ValidationError("The presentation station requires a detention file.")
    user = case.officer.account
    packet(case, "memo", case.operator)
    file = Evidence(
        case=case,
        kind="owner",
        description="Consignment particulars",
        source="Consignment representative",
    )
    store(
        file,
        branded_pdf(
            f"<h1>Consignment particulars</h1><p>Presentation copy · {case.code}</p><p>Inventory and transport papers submitted for examination.</p>"
        ),
        "application/pdf",
        case.operator,
    )
    Record.objects.create(
        case=case,
        document=file,
        category="Evidence reviewed",
        person=case.officer_label,
        officer=case.officer_label,
        method="Station file review",
        happened=timezone.now(),
        notes="Compared the submitted particulars with the inventory.",
        operator=user,
    )
    form = DecisionForm(
        {"reason": "Compared the inventory and consignment particulars."},
        case=case,
        action="verify",
    )
    posting = Posting.objects.get(unit=case.station, officer=case.officer, ended__isnull=True)
    if not form.is_valid() or not apply(case, form, "verify", user, posting):
        raise ValidationError("Unable to prepare the station review file.")


def steps():
    yield "structure", structure, ()
    for index, ref in enumerate(corridor_references()):
        yield station_key(ref), station_history, (index, ref)
    for index, ref in enumerate(corridor_references()):
        yield "file-" + station_key(ref), review_file, (index, ref)


@transaction.atomic
def advance(actor):
    if settings.APP_ENV not in ("local", "demo") or not actor.is_active or not actor.is_superuser:
        raise PermissionDenied
    serialize_changes()
    receipts = {r.batch: r for r in SeedReceipt.objects.filter(batch__startswith=PREFIX)}
    plan = list(steps())
    for n, (key, fn, args) in enumerate(plan):
        if PREFIX + key in receipts:
            continue
        receipt = receipts.get(PREFIX + "structure")
        anchor = timezone.localdate(receipt.applied_at if receipt else timezone.now(), ZONE)
        fn(actor, anchor, *args)
        SeedReceipt.objects.create(batch=PREFIX + key)
        record(actor, "Presentation dataset populated", key)
        return n + 1, len(plan)
    return len(plan), len(plan)
