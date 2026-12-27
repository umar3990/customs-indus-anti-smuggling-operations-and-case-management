"""Linked synthetic records for the December Indus walkthrough only."""

from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from weasyprint import HTML

from cases.files import store
from cases.models import Case, Evidence, Item, Party, Record, Vehicle
from cases.services import log, officer_label, outstanding, packet
from shifts.forms import Filing
from shifts.models import Shift
from shifts.services import submit

from .models import Lookup, Officer, Unit, UnitRevision
from .references import SAMPLE, import_tariff


def populate(users):
    now = timezone.now()
    for code, label in (
        ("MEMO", "Detention memorandum"),
        ("INVENTORY", "Inventory of goods"),
        ("INVOICE", "Commercial invoice"),
        ("NOTICE", "Written grounds of seizure"),
        ("RECEIPT", "Acknowledgement of receipt"),
    ):
        Lookup.objects.create(kind="document", code=code, label=label)
    import_tariff(SimpleUploadedFile("pct.csv", SAMPLE.encode()), users[None])
    unit = Unit.objects.get(code="SIM-SUB")
    UnitRevision.objects.create(
        unit=unit,
        before=unit.name,
        after="Indus River Field Office",
        reason="Align the office name with the field register. Awaiting independent review.",
        proposed_by=users[None],
        previous=None,
    )
    case = Case.objects.get(serial="RG/DT/0047")
    for item in case.goods.all():
        item.weight = item.packages * 14
        item.value = item.quantity * 420
        item.attributes = "Fabric width 150 cm"
        item.save()
    for person in Officer.objects.filter(code__in=["SIM-006", "SIM-007"]).order_by("code"):
        Party.objects.create(
            case=case,
            role="Witness",
            officer=person,
            name=person.name,
            snapshot=officer_label(person),
            details="Present during the physical count",
        )
    log(case, case.operator, "Detention particulars and inventory recorded")
    sheet = HTML(
        string="""<h1>River Gate Enforcement Station</h1>
        <h2>Package count &amp; weight sheet · RG/DT/0047</h2>
        <p>Lot RG-47 · Cotton twill · Wrapped rolls</p>
        <p>Navy blue · 12 rolls · 168 kg</p><p>Charcoal grey · 8 rolls · 112 kg</p>
        <hr><p>Total · 20 rolls · 280 kg · Packaging intact</p>
        <p>For training only · No official effect</p>"""
    ).write_pdf()
    file = Evidence(
        case=case,
        kind="weight",
        description="Cotton twill · physical count and weight",
        source="River Gate weighing desk",
        captured=case.occurred + timedelta(minutes=15),
    )
    store(file, sheet, "application/pdf", users["004"])
    log(case, users["004"], "Weight sheet attached")
    Record.objects.create(
        case=case,
        document=file,
        category="Evidence reviewed",
        person="Hamza Farooq",
        officer="Hamza Farooq",
        method="Inspection lane 2 · physical count",
        happened=timezone.now(),
        notes="20 rolls counted. Invoice reconciliation remains open.",
        operator=users["003"],
    )
    log(case, users["003"], "Physical count checked against weight sheet")
    packet(case, "memo", case.operator)
    packet(case, "inventory", case.operator)
    for code in ("003", "009", "010"):
        actor = users[code]
        posted = actor.officer.current.unit
        shift = Shift.objects.filter(station=posted, end__lte=now).latest("end")
        activity = code == "003"
        if activity:
            seizure(shift, users["005"])
        form = Filing(
            dict(
                base=0,
                officers=actor.get_full_name() + (", Usman Tariq" if activity else ""),
                cases=int(activity),
                seizures=int(activity),
                detentions=0,
                zero=not activity,
                goods="36 portable radios in three cartons" if activity else "",
                pending="Officer verification pending"
                if activity
                else "No outstanding interventions",
                handover="Station register reconciled with incoming team",
            )
        )
        if not form.is_valid():
            raise ValueError(form.errors)
        submit(shift, actor, form, timezone.now())


def seizure(shift, actor):
    officer = actor.officer
    case = Case.objects.create(
        station=shift.station,
        region=shift.region,
        station_label=str(shift.station),
        kind="seizure",
        route="field",
        serial="RG/SZ/0018",
        occurred=shift.start + timedelta(hours=1),
        operator=actor,
        officer=officer,
        officer_label=officer_label(officer),
        preparer=officer.name,
        place="River Gate · Cargo examination bay",
        authority="Station register RG/18 · Officer review pending",
        grounds="Three undeclared cartons found behind the declared consignment. The carrier could not produce the corresponding import documents during examination.",
    )
    driver = Party.objects.create(
        case=case, role="Driver", name="Faisal Javed", details="Road carrier representative"
    )
    van = Vehicle.objects.create(
        case=case,
        registration="RG-6218",
        driver=driver,
        make="Enclosed delivery van",
        owner="River Freight Services",
        carrier="River Freight Services",
        condition="Cargo compartment intact",
        location="Examination bay",
        status="Recorded only",
    )
    category = Lookup.objects.get(kind="goods", code="ELECTRONICS")
    unit = Lookup.objects.get(kind="measure", code="PCS")
    Item.objects.create(
        case=case,
        vehicle=van,
        category=category,
        category_label=category.label,
        unit=unit,
        unit_label=unit.label,
        description="Portable FM receivers",
        marks="RF-18 · cartons 1–3",
        quantity=36,
        packages=3,
        weight=27,
        value=108000,
        packing="12 units per carton",
        quality="New",
        condition="Factory packaging intact",
        attributes="Battery operated",
    )
    log(case, actor, "Direct seizure and inventory recorded")
    packet(case, "grounds", actor)
    if outstanding(case):
        raise ValueError("Incomplete seizure")
    case.submitted = timezone.now()
    case.save(update_fields=["submitted"])
    log(case, actor, "Submitted for officer verification")
