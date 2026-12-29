"""One-time sanitized Multan handover demo cases and past shifts for Render."""

import os
from datetime import datetime, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.db import connection, transaction
from django.utils import timezone

from accounts.models import Event as AuditEvent
from accounts.models import SeedReceipt
from cases.files import store
from cases.models import Case, Evidence, Item, Party, Record, Vehicle
from cases.outcomes import DecisionForm, apply
from cases.services import branded_pdf, log, officer_label
from custody.services import (
    create_package,
    dispatch_package,
    issue_seal,
    receive_dispatch,
    record_storage,
)
from organization.models import Lookup, Officer, Posting, Unit
from organization.services import serialize_changes
from shifts.models import Report, Rule, Shift
from shifts.services import PRESETS, ZONE, local_day, publish

from .multan_bootstrap import RULE_TITLE
from .review_release import render_target

BATCH = "indus-multan-demo-cases-20261229"
REQUIRED_UNITS = (
    "INDUS-HQ",
    "REG-MUX",
    "WH-MUX",
    "INDUS26-4-F",
    "INDUS26-4-G",
    "INDUS26-4-H",
)
REQUIRED_USERS = (
    "ali.si",
    "hina.mis",
    "zain.si",
    "sana.mis",
    "daniyal.si",
    "amina.mis",
    "bilal.custodian",
    "fatima.dc",
)


def _pdf_doc(case, kind, description, source, title, body, user, item=None):
    evidence = Evidence(
        case=case,
        item=item,
        kind=kind,
        description=description,
        source=source,
        captured=case.occurred + timedelta(minutes=20),
    )
    html = f"<h1>{title}</h1><p>{case.code} · {case.station.name}</p><p>{body}</p>"
    store(evidence, branded_pdf(html), "application/pdf", user)
    return evidence


def _add_roster_party(case, role, officer, details):
    post = officer.postings.filter(unit=case.station).order_by("-started").first()
    snap = (
        f"{officer.code} · {officer.designation} · {post.unit_label} · {post.get_duty_display()}"
        if post
        else f"{officer.code} · {officer.designation}"
    )
    return Party.objects.create(
        case=case,
        role=role,
        officer=officer,
        name=officer.name,
        details=details,
        snapshot=snap,
    )


def _add_sepoys(case, station_code, count):
    sepoys = Officer.objects.filter(
        postings__unit__code=station_code,
        postings__ended=None,
        postings__duty="support",
    ).order_by("code")[:count]
    for sepoy in sepoys:
        _add_roster_party(case, "Sepoy", sepoy, f"Patrol duty · {case.station.name}")


def _verify_and_log(case, officer_user, posting, reason, proof_doc=None):
    if proof_doc is not None:
        Record.objects.create(
            case=case,
            document=proof_doc,
            proof=proof_doc,
            category="Officer signed",
            person=case.officer_label,
            officer=case.officer_label,
            method=f"Station file verification · {case.station.name}",
            happened=case.submitted + timedelta(minutes=15),
            notes="Verified paper memo and inventory particulars.",
            operator=officer_user,
        )
    form = DecisionForm({"reason": reason}, case=case, action="verify")
    if not form.is_valid() or not apply(case, form, "verify", officer_user, posting):
        raise ValidationError("Unable to verify demo case.")


def _convert_detention(case, officer_user, posting, notice_doc, reason):
    form = DecisionForm(
        {"document": notice_doc.pk, "reason": reason},
        case=case,
        action="convert",
    )
    if not form.is_valid() or not apply(case, form, "convert", officer_user, posting):
        raise ValidationError("Unable to convert demo detention.")


def _seed_past_shifts(stations, rule, day, now, staff_by_station):
    past_start = day - timedelta(days=3)
    yesterday = day - timedelta(days=1)
    if rule.effective > past_start:
        rule.effective = past_start
        rule.save(update_fields=["effective"])

    for d_offset in range(3):
        shift_day = past_start + timedelta(days=d_offset)
        for slot_name, (start_t, end_t) in PRESETS.items():
            begin = datetime.combine(shift_day, start_t, ZONE)
            for station in stations:
                if not Shift.objects.filter(station=station, start=begin).exists():
                    publish(None, [station], shift_day, shift_day, slot_name, start_t, end_t, rule)

    case_summary = {
        ("INDUS26-4-F", day - timedelta(days=3), "Night"): (1, 1, 0, "POL tanker detention"),
        ("INDUS26-4-G", day - timedelta(days=2), "Evening"): (1, 0, 1, "Shampoo & carton seizure"),
        ("INDUS26-4-H", day - timedelta(days=2), "Morning"): (1, 1, 0, "Motors & auto parts"),
        ("INDUS26-4-F", yesterday, "Morning"): (1, 1, 0, "Katcha-route POL tanker"),
        ("INDUS26-4-G", yesterday, "Morning"): (1, 0, 1, "Dry tomatoes & poppy seeds"),
        ("INDUS26-4-H", day - timedelta(days=3), "Evening"): (1, 0, 1, "Restricted seizure"),
    }

    past_shifts = Shift.objects.filter(
        station__in=stations, day__range=(past_start, yesterday)
    ).select_related("station")
    for shift in past_shifts:
        lead_user, mis_user = staff_by_station[shift.station.code]
        if shift.station.code == "INDUS26-4-G" and shift.day == yesterday and shift.name == "Night":
            shift.assignee = lead_user
            shift.save(update_fields=["assignee"])
            continue
        if shift.end > now:
            continue
        metrics = case_summary.get((shift.station.code, shift.day, shift.name))
        filed_at = shift.end + timedelta(minutes=12)
        roster_line = f"{lead_user.officer.name}, {mis_user.officer.name}, 6 Sepoys on duty"
        if metrics:
            total_c, det_c, seiz_c, note = metrics
            Report.objects.create(
                shift=shift,
                version=1,
                author=mis_user,
                officers=roster_line,
                zero=False,
                cases=total_c,
                detentions=det_c,
                seizures=seiz_c,
                goods=note,
                pending="Case documentation and custody follow-up",
                handover="Charges handed over to incoming shift in-charge",
            )
            shift.filed = filed_at
            shift.zero = False
        else:
            Report.objects.create(
                shift=shift,
                version=1,
                author=mis_user,
                officers=roster_line,
                zero=True,
                cases=0,
                detentions=0,
                seizures=0,
                goods="",
                pending="None",
                handover="Routine patrol; all clear",
            )
            shift.filed = filed_at
            shift.zero = True
        shift.save(update_fields=["filed", "zero"])

    corr_shift = Shift.objects.filter(
        station__code="INDUS26-4-F", day=day - timedelta(days=2), name="Morning"
    ).first()
    if corr_shift and not corr_shift.reports.filter(decision="Pending").exists():
        lead_user, mis_user = staff_by_station["INDUS26-4-F"]
        Report.objects.create(
            shift=corr_shift,
            version=2,
            author=mis_user,
            officers=f"{lead_user.officer.name}, {mis_user.officer.name}, 6 Sepoys on duty",
            zero=True,
            cases=0,
            detentions=0,
            seizures=0,
            goods="",
            pending="Updated patrolling log reference",
            handover="Routine patrol; added checkpoint log entry",
            reason="Include updated patrol register serial in shift handover note",
            decision="Pending",
        )


def apply_once():
    db = connection.settings_dict
    allowed = (
        render_target()
        and db["NAME"] == "customs_indus_demo_db"
        and os.getenv("RENDER_EXTERNAL_HOSTNAME") == "customs-indus-demo.onrender.com"
    )
    if not allowed:
        raise ImproperlyConfigured("Multan handover demo database target mismatch.")
    if SeedReceipt.objects.filter(pk=BATCH).exists():
        return False
    return _seed()


@transaction.atomic
def _seed():
    serialize_changes()
    if SeedReceipt.objects.filter(pk=BATCH).exists():
        return False

    units = {u.code: u for u in Unit.objects.filter(code__in=REQUIRED_UNITS, active=True)}
    missing_units = [code for code in REQUIRED_UNITS if code not in units]
    if missing_units:
        print(f"Multan demo cases skipped. Missing units: {', '.join(missing_units)}.")
        return False

    users_model = get_user_model()
    users = {
        u.username: u
        for u in users_model.objects.filter(username__in=REQUIRED_USERS).select_related("officer")
    }
    missing_users = [uname for uname in REQUIRED_USERS if uname not in users]
    if missing_users:
        print(f"Multan demo cases skipped. Missing users: {', '.join(missing_users)}.")
        return False

    goods = {
        row.code: row
        for row in Lookup.objects.filter(kind="goods")
    }
    measures = {
        row.code: row
        for row in Lookup.objects.filter(kind="measure")
    }
    required_goods = ("PETROLEUM", "OTHER", "FOOD", "NARCOTICS")
    required_measures = ("L", "BOX", "PCS", "KG")
    if any(k not in goods for k in required_goods) or any(
        k not in measures for k in required_measures
    ):
        print("Multan demo cases skipped. Required lookups not ready.")
        return False

    day = local_day()
    now = timezone.now()
    rule = Rule.objects.filter(title=RULE_TITLE).order_by("-pk").first()
    if rule is None:
        print("Multan demo cases skipped. Shift rule not found.")
        return False

    postings = {
        p.officer_id: p
        for p in Posting.objects.filter(
            officer__account__in=users.values(), ended=None
        ).select_related("unit")
    }
    staff_by_station = {
        "INDUS26-4-F": (users["ali.si"], users["hina.mis"]),
        "INDUS26-4-G": (users["zain.si"], users["sana.mis"]),
        "INDUS26-4-H": (users["daniyal.si"], users["amina.mis"]),
    }

    _seed_past_shifts(
        [units["INDUS26-4-F"], units["INDUS26-4-G"], units["INDUS26-4-H"]],
        rule,
        day,
        now,
        staff_by_station,
    )

    wh_mux = units["WH-MUX"]
    reg_mux = units["REG-MUX"]
    custodian = users["bilal.custodian"]

    def make_case(
        *,
        station_code,
        kind,
        route,
        serial,
        days_ago,
        hour,
        place,
        subject,
        authority,
        grounds,
        findings,
        statement,
        personal_search=False,
        restricted=False,
    ):
        lead_u, mis_u = staff_by_station[station_code]
        operator = mis_u if route == "paper" else lead_u
        lead_officer = lead_u.officer
        station = units[station_code]
        occurred = datetime.combine(
            day - timedelta(days=days_ago),
            datetime.min.time().replace(hour=hour),
            ZONE,
        )
        submitted = occurred + timedelta(minutes=35)
        case = Case.objects.create(
            station=station,
            region=reg_mux,
            station_label=str(station),
            kind=kind,
            route=route,
            serial=serial,
            occurred=occurred,
            reported_at=occurred + timedelta(minutes=25),
            operator=operator,
            officer=lead_officer,
            officer_label=officer_label(lead_officer),
            preparer=f"{operator.officer.name} ({operator.officer.designation})",
            place=place,
            authority=authority,
            subject=subject,
            grounds=grounds,
            findings=findings,
            statement=statement,
            personal_search=personal_search,
            restricted=restricted,
            submitted=submitted,
        )
        log(case, operator, "Case registered (sanitized handover demo)")
        return case, lead_u, mis_u, postings[lead_officer.pk]

    # 1. Taunsa Barrage (4-F): POL Oil Tanker — verified, converted, sealed & stored in WH-MUX
    c1, c1_lead, c1_mis, c1_post = make_case(
        station_code="INDUS26-4-F",
        kind="detention",
        route="paper",
        serial="SYN-4F-001",
        days_ago=3,
        hour=1,
        place="Taunsa Barrage Check Post",
        subject="Detention of Oil Tanker SYN-4101 Carrying Non-OGRA Petrol",
        authority="Customs Act 1969, s.2(s), s.157(2) & s.168",
        grounds=(
            "During routine checking at Taunsa Barrage, a northbound oil tanker was stopped. "
            "On verification, the tanker did not appear on the OGRA certified tracking "
            "application and carried no valid clearance documents."
        ),
        findings=(
            "Provisional dip indicated approx. 48,000 litres petrol without valid OGRA manifest; "
            "detained cargo converted to seizure after notice expiry."
        ),
        statement="Driver stated consignment was loaded without receiving portal manifest copy.",
    )
    d1 = Party.objects.create(
        case=c1,
        role="Driver",
        name="Tariq Mahmood (Synthetic)",
        father_name="Ghulam Rasool (Synthetic)",
        cnic="36302-0000101-1",
        details="Operated synthetic tanker SYN-4101",
    )
    _add_roster_party(c1, "Seizing officer", c1_lead.officer, "Station in-charge · Taunsa Barrage")
    _add_sepoys(c1, "INDUS26-4-F", 4)
    v1 = Vehicle.objects.create(
        case=c1,
        registration="SYN-4101",
        make="UD Nissan Oil Tanker (Model 2009)",
        chassis="SYN-CH-4101",
        engine="SYN-EN-4101",
        owner="Unverified claimant (synthetic)",
        driver=d1,
        carrier="Driver Tariq Mahmood",
        condition="Operational tanker; compartments sealed pending final dip",
        location="Taunsa Barrage Impound Yard",
        status="Seized",
        basis="Memo SYN-4F-001 · Non-OGRA POL transport",
        value=Decimal("15000000.00"),
    )
    i1 = Item.objects.create(
        case=c1,
        vehicle=v1,
        category=goods["PETROLEUM"],
        category_label=goods["PETROLEUM"].label,
        unit=measures["L"],
        unit_label=measures["L"].label,
        description="High-speed petrol (non-OGRA manifest, provisional dip)",
        marks="Tanker SYN-4101",
        quantity=Decimal("48000"),
        packages=1,
        packing="4 sealed tanker compartments",
        quality="Motor spirit (POL)",
        condition="Bulk liquid; subject to final dip",
        unit_rate=Decimal("305.00"),
        value=Decimal("14640000.00"),
        provisional_measurement=True,
        attributes="Provisional dip recorded at 48,000 litres @ PKR 305/L.",
    )
    m1 = _pdf_doc(
        c1,
        "memo",
        "Signed detention memo SYN-4F-001",
        "Taunsa Barrage MIS",
        "Detention Memo SYN-4F-001",
        "Synthetic handover sample: POL tanker not registered on OGRA tracking portal.",
        c1_mis,
        item=i1,
    )
    n1 = _pdf_doc(
        c1,
        "notice",
        "Show-cause & seizure conversion notice SYN-4F-001",
        "Taunsa Barrage Lead",
        "Conversion Notice SYN-4F-001",
        "Converted to seizure under Section 168 after review.",
        c1_lead,
        item=i1,
    )
    _verify_and_log(c1, c1_lead, c1_post, "Verified memo and provisional dip log.", m1)
    _convert_detention(c1, c1_lead, c1_post, n1, "Converted to seizure for warehouse custody.")
    p1 = create_package(
        i1, quantity=Decimal("48000"), description="POL consignment (SYN-4101)", user=c1_lead
    )
    issue_seal(p1, number="SEAL-4F-001", officer=c1_lead.officer, user=c1_lead, notes="Top valves")
    disp1 = dispatch_package(
        p1,
        destination=wh_mux,
        sent_quantity=Decimal("48000"),
        measurements="48,000 litres in sealed bowser",
        condition="Intact compartment seals",
        sender_acknowledgement="Dispatched by SI Ali Hassan",
        user=c1_lead,
    )
    receive_dispatch(
        disp1,
        received_quantity=Decimal("48000"),
        condition="All 4 compartment seals intact on arrival",
        receiver_acknowledgement="Received in full at WH-MUX",
        user=custodian,
    )
    record_storage(
        p1,
        facility=wh_mux,
        bay="Bay POL-1",
        rack="Tank T-01",
        quantity=Decimal("48000"),
        notes="Flammable compound secure parking",
        user=custodian,
    )

    # 2. Ghazi Ghat (4-G): Iranian Shampoo cartons — OPEN SHORTAGE DISCREPANCY (200 vs 196)
    c2, c2_lead, c2_mis, c2_post = make_case(
        station_code="INDUS26-4-G",
        kind="seizure",
        route="paper",
        serial="SYN-4G-001",
        days_ago=2,
        hour=16,
        place="Ghazi Ghat Check Post",
        subject="Seizure of 200 Cartons Foreign-Origin Shampoo (Hino Truck SYN-4102)",
        authority="Customs Act 1969, s.2(s) & s.168",
        grounds=(
            "During routine inspection at Ghazi Ghat, truck SYN-4102 was signalled to stop. "
            "Driver failed to produce any Goods Declaration or valid import documentation "
            "for 200 cartons of foreign-origin shampoo (24 bottles × 450 ml per carton)."
        ),
        findings="No GD or purchase invoice produced; goods seized for WH-MUX deposit.",
        statement="Driver stated cargo was booked via a transport agent without import papers.",
    )
    d2 = Party.objects.create(
        case=c2,
        role="Driver",
        name="Nisar Ahmed (Synthetic)",
        father_name="Bakhsh Ali (Synthetic)",
        cnic="36302-0000102-3",
        details="Operated synthetic truck SYN-4102",
    )
    _add_roster_party(c2, "Seizing officer", c2_lead.officer, "Station in-charge · Ghazi Ghat")
    _add_sepoys(c2, "INDUS26-4-G", 6)
    v2 = Vehicle.objects.create(
        case=c2,
        registration="SYN-4102",
        make="Hino Truck (6-Wheeler)",
        chassis="SYN-CH-4102",
        owner="Pending verification (synthetic)",
        driver=d2,
        carrier="Driver Nisar Ahmed",
        condition="Intact cargo body",
        location="Ghazi Ghat Check Post",
        status="Seized",
        basis="Memo SYN-4G-001 · Smuggled consumer cartons without GD",
        value=Decimal("6500000.00"),
    )
    i2 = Item.objects.create(
        case=c2,
        vehicle=v2,
        category=goods["OTHER"],
        category_label=goods["OTHER"].label,
        unit=measures["BOX"],
        unit_label=measures["BOX"].label,
        description="Foreign-origin herbal shampoo (24 bottles × 450 ml per carton)",
        marks="200 master cartons · Batch SYN-SH-26",
        quantity=Decimal("200"),
        packages=200,
        packing="200 master cartons (4,800 bottles total)",
        quality="Foreign retail packs",
        condition="Strapped cartons",
        unit_rate=Decimal("21600.00"),
        value=Decimal("4320000.00"),
        attributes="24 × 450 ml bottles per carton @ PKR 900/bottle = PKR 4,320,000.",
    )
    m2 = _pdf_doc(
        c2,
        "memo",
        "Signed seizure memo SYN-4G-001",
        "Ghazi Ghat MIS",
        "Seizure Memo SYN-4G-001",
        "200 cartons foreign-origin shampoo seized at Ghazi Ghat without GD.",
        c2_mis,
        item=i2,
    )
    _verify_and_log(c2, c2_lead, c2_post, "Verified carton count and truck particulars.", m2)
    p2 = create_package(
        i2,
        quantity=Decimal("200"),
        description="200 cartons foreign shampoo (SYN-4102)",
        user=c2_lead,
    )
    issue_seal(p2, number="SEAL-4G-001", officer=c2_lead.officer, user=c2_lead, notes="Rear door")
    disp2 = dispatch_package(
        p2,
        destination=wh_mux,
        sent_quantity=Decimal("200"),
        measurements="200 cartons (4,800 × 450 ml bottles)",
        condition="Strapped cartons loaded at station",
        sender_acknowledgement="Dispatched by SI Zain-ul-Abidin",
        user=c2_lead,
    )
    receive_dispatch(
        disp2,
        received_quantity=Decimal("196"),
        condition="4 cartons short on warehouse unloading count; seal inspected",
        receiver_acknowledgement="Counted 196 cartons on receipt at WH-MUX (4 short)",
        user=custodian,
    )

    # 3. Zahir Pir (4-H): Submersible Motors & Auto Parts — SEALED, READY FOR LIVE QR DISPATCH DEMO
    c3, c3_lead, c3_mis, c3_post = make_case(
        station_code="INDUS26-4-H",
        kind="detention",
        route="paper",
        serial="SYN-4H-001",
        days_ago=2,
        hour=10,
        place="Zahir Pir Check Post",
        subject="Conversion & Packaging of Submersible Motors and Auto Spare Parts",
        authority="Customs Act 1969, s.2(s) & s.168",
        grounds=(
            "Routine patrol intercepted smuggled foreign submersible motors, pump housings, "
            "motorcycle shafts, and door lock parcels without import documents."
        ),
        findings="No legal purchase or GD proof submitted within period; converted to seizure.",
        statement="Carrier claimed parcel belonged to undisclosed consignee.",
    )
    Party.objects.create(
        case=c3,
        role="Carrier",
        name="Sajidullah (Synthetic)",
        cnic="36302-0000103-5",
        details="Accompanied mixed spare-parts consignment",
    )
    _add_roster_party(c3, "Seizing officer", c3_lead.officer, "Station in-charge · Zahir Pir")
    _add_sepoys(c3, "INDUS26-4-H", 4)
    i3 = Item.objects.create(
        case=c3,
        category=goods["TYRES"],
        category_label=goods["TYRES"].label,
        unit=measures["PCS"],
        unit_label=measures["PCS"].label,
        description="Submersible motors (8), pump bodies (3), truck discs (10) & CD70 shafts",
        marks="Mixed unmarked parcels & cartons",
        quantity=Decimal("24"),
        packages=12,
        packing="12 cartons and wrapped parcels",
        quality="Foreign spare parts & motors",
        condition="Dry and intact",
        value=Decimal("1350000.00"),
        attributes="8 submersible motors, 3 pump bodies, 10 disc plates, 3 shaft/lock cartons.",
    )
    m3 = _pdf_doc(
        c3,
        "memo",
        "Signed detention memo SYN-4H-001",
        "Zahir Pir MIS",
        "Detention Memo SYN-4H-001",
        "Smuggled submersible motors, pump bodies, and motorcycle spare parts.",
        c3_mis,
        item=i3,
    )
    n3 = _pdf_doc(
        c3,
        "notice",
        "Seizure conversion notice SYN-4H-001",
        "Zahir Pir Lead",
        "Seizure Conversion Notice SYN-4H-001",
        "Converted to seizure; packaged and sealed for WH-MUX dispatch.",
        c3_lead,
        item=i3,
    )
    _verify_and_log(c3, c3_lead, c3_post, "Verified spare parts inventory.", m3)
    _convert_detention(c3, c3_lead, c3_post, n3, "Converted to seizure for WH-MUX dispatch.")
    p3 = create_package(
        i3,
        quantity=Decimal("24"),
        description="Motors & auto parts — Ready for live WH-MUX dispatch & QR scan",
        user=c3_lead,
    )
    issue_seal(
        p3, number="SEAL-4H-001", officer=c3_lead.officer, user=c3_lead, notes="Ready for QR"
    )

    # 4. Taunsa Barrage (4-F): Katcha-Route POL Tanker — OPEN CORRECTION PROPOSAL FOR DC DEMO
    c4, c4_lead, c4_mis, c4_post = make_case(
        station_code="INDUS26-4-F",
        kind="detention",
        route="paper",
        serial="SYN-4F-002",
        days_ago=1,
        hour=9,
        place="Taunsa Link Katcha Track",
        subject="Detention of Oil Tanker SYN-4104 Carrying Suspected Iranian Petrol",
        authority="Customs Act 1969, s.2(s), s.157(2) & s.168",
        grounds=(
            "Patrol observed a Hino oil tanker bypassing Taunsa Barrage via katcha route. "
            "Presented auction papers showed a mismatched engine number and duplicated plate."
        ),
        findings=(
            "Engine number did not match handwritten auction document; provisional dip 13,500 L."
        ),
        statement="Driver admitted bypassing checkpoint on katcha track; no physical harm.",
    )
    d4 = Party.objects.create(
        case=c4,
        role="Driver",
        name="Faridullah (Synthetic)",
        father_name="Moula Dad (Synthetic)",
        cnic="36302-0000104-7",
        details="Operated synthetic oil tanker SYN-4104",
    )
    _add_roster_party(c4, "Seizing officer", c4_lead.officer, "Station in-charge · Taunsa Barrage")
    _add_sepoys(c4, "INDUS26-4-F", 5)
    v4 = Vehicle.objects.create(
        case=c4,
        registration="SYN-4104",
        make="Hino Oil Tanker (Model 2008)",
        chassis="SYN-CH-4104",
        engine="Mismatch vs auction paper",
        owner="Auction document claimant (under inquiry)",
        driver=d4,
        carrier="Driver Faridullah",
        condition="Intercepted on katcha bypass track",
        location="Taunsa Barrage Yard",
        status="Detained",
        basis="Memo SYN-4F-002 · Misused auction docs & duplicated plate",
        value=Decimal("8000000.00"),
    )
    i4 = Item.objects.create(
        case=c4,
        vehicle=v4,
        category=goods["PETROLEUM"],
        category_label=goods["PETROLEUM"].label,
        unit=measures["L"],
        unit_label=measures["L"].label,
        description="Iranian Petrol (approx. 13,500 L pending final dip)",
        marks="Tanker SYN-4104",
        quantity=Decimal("13500"),
        packages=1,
        packing="Oil tanker bulk compartments",
        quality="Suspected smuggled Iranian POL",
        condition="Bulk liquid pending dip measurement",
        unit_rate=Decimal("305.00"),
        value=Decimal("4120000.00"),
        provisional_measurement=True,
        attributes="Final quantity and value to be confirmed after dip test.",
    )
    m4 = _pdf_doc(
        c4,
        "memo",
        "Signed detention memo SYN-4F-002",
        "Taunsa Barrage MIS",
        "Detention Memo SYN-4F-002",
        "Katcha-route POL tanker interception; correction submitted for exact milepost.",
        c4_mis,
        item=i4,
    )
    corr_form = DecisionForm(
        {
            "field": "place",
            "after": "Taunsa Barrage Katcha Bypass (KM-4)",
            "document": m4.pk,
            "reason": "Clarify exact interception milepost from station daily diary.",
        },
        case=c4,
        action="request",
    )
    if not corr_form.is_valid() or not apply(
        c4, corr_form, "request", c4_mis, postings[c4_mis.officer.pk]
    ):
        raise ValidationError("Unable to stage demo correction proposal.")

    # 5. Ghazi Ghat (4-G): Bulk Food & Poppy Seeds — STORED IN WH-MUX WITH NEAR-EXPIRY (+12 DAYS)
    c5, c5_lead, c5_mis, c5_post = make_case(
        station_code="INDUS26-4-G",
        kind="seizure",
        route="field",
        serial="SYN-4G-002",
        days_ago=1,
        hour=7,
        place="Ghazi Ghat Bridge Check Post",
        subject="Seizure of Poppy Seeds, Dry Tomatoes & Dry Raisins (10-Wheeler SYN-4105)",
        authority="Customs Act 1969, s.2(s) & s.168",
        grounds=(
            "Intercepted 10-wheeler truck carrying 118+235 bags poppy seeds, 60 bags dry "
            "tomatoes, and dry raisins without valid transit or import clearance."
        ),
        findings=(
            "Goods weighed at station weighbridge; perishable dry tomatoes flagged for WH-MUX."
        ),
        statement="Driver claimed consignment originated upcountry without supporting receipts.",
    )
    d5 = Party.objects.create(
        case=c5,
        role="Driver",
        name="Rashid Khan (Synthetic)",
        cnic="36302-0000105-9",
        details="Driver of synthetic 10-wheeler SYN-4105",
    )
    _add_roster_party(c5, "Seizing officer", c5_lead.officer, "Station in-charge · Ghazi Ghat")
    _add_sepoys(c5, "INDUS26-4-G", 5)
    v5 = Vehicle.objects.create(
        case=c5,
        registration="SYN-4105",
        make="Hino 10-Wheeler Cargo Truck",
        chassis="SYN-CH-4105",
        owner="Pending verification (synthetic)",
        driver=d5,
        condition="Loaded open-body truck with tarpaulin",
        location="Ghazi Ghat Yard",
        status="Seized",
        basis="Memo SYN-4G-002 · Bulk smuggled agri cargo",
        value=Decimal("12000000.00"),
    )
    i5_poppy = Item.objects.create(
        case=c5,
        vehicle=v5,
        category=goods["FOOD"],
        category_label=goods["FOOD"].label,
        unit=measures["KG"],
        unit_label=measures["KG"].label,
        description="Poppy seeds with hay (118 × 45 kg + 235 × 32 kg bags)",
        marks="353 woven polypropylene bags",
        quantity=Decimal("12862"),
        packages=353,
        packing="353 woven sacks",
        quality="Bulk agricultural commodity",
        condition="Dry sacks",
        value=Decimal("14100000.00"),
        attributes="5,310 kg + 7,552 kg batches.",
    )
    i5_tomato = Item.objects.create(
        case=c5,
        vehicle=v5,
        category=goods["FOOD"],
        category_label=goods["FOOD"].label,
        unit=measures["KG"],
        unit_label=measures["KG"].label,
        description="Dry tomatoes & dry raisins (60 bags × 10 kg + 37 kg raisins)",
        marks="Perishable lot — near expiry",
        quantity=Decimal("637"),
        packages=61,
        packing="60 bags dry tomatoes + 1 sack dry raisins",
        quality="Perishable dried produce",
        condition="Requires dry ventilated storage and early inspection",
        value=Decimal("1200000.00"),
        expiry=day + timedelta(days=12),
        attributes="Shelf-life alert: marked perishable expiry within 12 days.",
    )
    m5 = _pdf_doc(
        c5,
        "memo",
        "Signed seizure memo & weighbridge slip SYN-4G-002",
        "Ghazi Ghat Field Entry",
        "Seizure Memo SYN-4G-002",
        "Agri consignment including perishable dry tomatoes with 12-day remaining shelf life.",
        c5_lead,
        item=i5_tomato,
    )
    _verify_and_log(c5, c5_lead, c5_post, "Acknowledged direct entry and weighment.", m5)
    p5 = create_package(
        i5_tomato,
        quantity=Decimal("637"),
        description="Dry tomatoes & raisins (near expiry)",
        expiry=day + timedelta(days=12),
        user=c5_lead,
    )
    issue_seal(p5, number="SEAL-4G-002", officer=c5_lead.officer, user=c5_lead, notes="Tarpaulin")
    disp5 = dispatch_package(
        p5,
        destination=wh_mux,
        sent_quantity=Decimal("637"),
        measurements="637 kg (61 packages)",
        condition="Dry ventilated bags",
        sender_acknowledgement="Dispatched by SI Zain-ul-Abidin",
        user=c5_lead,
    )
    receive_dispatch(
        disp5,
        received_quantity=Decimal("637"),
        condition="Dry bags intact; flagged for expiry inspection",
        receiver_acknowledgement="Received in full at WH-MUX",
        user=custodian,
    )
    record_storage(
        p5,
        facility=wh_mux,
        bay="Bay AGR-2",
        rack="Rack B-04",
        quantity=Decimal("637"),
        notes="Priority ventilated rack due to 12-day expiry",
        user=custodian,
    )

    # 6. Zahir Pir (4-H): RESTRICTED High-Value Narcotics + §158 Personal Search
    c6, c6_lead, c6_mis, c6_post = make_case(
        station_code="INDUS26-4-H",
        kind="seizure",
        route="paper",
        serial="SYN-4H-002",
        days_ago=3,
        hour=20,
        place="Zahir Pir Highway Check Post",
        subject="Restricted Intelligence Seizure: 175 kg Hashish/Charas in Unregistered Car",
        authority="Customs Act 1969, s.2(s), s.158 & CNSA",
        grounds=(
            "Acting on credible intelligence received via Collectorate HQ, Zahir Pir staff "
            "intercepted an unregistered compact car and recovered 175 kg of suspected charas "
            "concealed in modified panels."
        ),
        findings="175 kg weighed in presence of 2 independent witnesses under §158 inventory.",
        statement="Driver arrested and handed over for restricted narcotics prosecution.",
        personal_search=True,
        restricted=True,
    )
    d6 = Party.objects.create(
        case=c6,
        role="Driver",
        name="Wazir Gul (Synthetic)",
        cnic="36302-0000106-1",
        details="Driver apprehended in unregistered car",
    )
    Party.objects.create(
        case=c6,
        role="Witness",
        name="Akhtar Hussain (Synthetic Witness 1)",
        cnic="36302-0000201-1",
        details="Independent §158 search witness",
    )
    Party.objects.create(
        case=c6,
        role="Witness",
        name="Sadiq Ali (Synthetic Witness 2)",
        cnic="36302-0000202-3",
        details="Independent §158 search witness",
    )
    _add_roster_party(c6, "Seizing officer", c6_lead.officer, "Station in-charge · Zahir Pir")
    _add_sepoys(c6, "INDUS26-4-H", 6)
    v6 = Vehicle.objects.create(
        case=c6,
        registration="UNREG-SYN-06",
        make="Compact Car (Model 1998, Unregistered)",
        chassis="SYN-CH-4106",
        owner="Unregistered / seized",
        driver=d6,
        condition="Concealment cavities opened during inspection",
        location="Zahir Pir Strongroom Yard",
        status="Seized",
        basis="Memo SYN-4H-002 · Restricted narcotics interception",
        value=Decimal("2000000.00"),
    )
    i6 = Item.objects.create(
        case=c6,
        vehicle=v6,
        category=goods["NARCOTICS"],
        category_label=goods["NARCOTICS"].label,
        unit=measures["KG"],
        unit_label=measures["KG"].label,
        description="Compressed slabs of suspected Hashish / Charas (175 kg)",
        marks="175 packets · Restricted Vault Item",
        quantity=Decimal("175"),
        packages=175,
        packing="Wrapped 1 kg slabs in concealed panels",
        quality="Narcotics (lab sample sealed)",
        condition="Double-sealed under witness signatures",
        value=Decimal("130193000.00"),
        attributes="Restricted intelligence case; §158 personal search & dual witness inventory.",
    )
    m6 = _pdf_doc(
        c6,
        "memo",
        "Restricted seizure memo SYN-4H-002",
        "Zahir Pir MIS",
        "Restricted Seizure Memo SYN-4H-002",
        "Sensitive intelligence seizure; access restricted to cleared collectorate accounts.",
        c6_mis,
        item=i6,
    )
    l6 = _pdf_doc(
        c6,
        "list",
        "Signed §158 witness search inventory SYN-4H-002",
        "Zahir Pir Lead",
        "Signed Search Inventory SYN-4H-002",
        "Signed by 2 independent §158 search witnesses.",
        c6_lead,
        item=i6,
    )
    _verify_and_log(c6, c6_lead, c6_post, "Verified restricted seizure and §158 inventory.", l6)
    p6 = create_package(
        i6, quantity=Decimal("175"), description="Restricted narcotics vault parcel", user=c6_lead
    )
    issue_seal(p6, number="SEAL-4H-999", officer=c6_lead.officer, user=c6_lead, notes="Vault seal")
    assert m6.pk and i5_poppy.pk

    SeedReceipt.objects.create(batch=BATCH)
    AuditEvent.objects.create(
        actor="System setup",
        action="Multan handover demo cases and shift history seeded",
        target=BATCH,
        changes={"cases": 6, "packages": 5, "past_shifts": 27},
    )
    print(f"Multan handover demo applied ({BATCH}): cases=6, packages=5, past_shifts=27.")
    return True
