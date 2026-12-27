import csv
import hashlib
import io
import json
import re
from collections import Counter

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from accounts.models import Event, record
from tools.reference_pack import ROOT, build

from .models import Candidate, ReferencePack, Tariff
from .services import serialize_changes

SAMPLE = "source_id,edition,code,description\npct25,2025-26,0101.2100,Pure-bred breeding horses\n"
EDITIONS = {"pct25": "2025-26"}


@transaction.atomic
def stage(*, commit=False, folder=ROOT, actor=None):
    if commit:
        serialize_changes()
    data = build(folder)
    fingerprint = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    previous = ReferencePack.objects.order_by("-pk").first()
    if ReferencePack.objects.filter(fingerprint=fingerprint).exists():
        return {"repeat": 1, "writes": 0}
    sources = {s["source_id"]: s for s in data["sources"]}
    old = {c.key: c for c in previous.entries.all()} if previous else {}
    entries = []
    counts = Counter()
    for row in data["catalog"] + data["station_mentions"]:
        key = row["key"]
        prior = old.pop(key, None)
        source = row["source_id"]
        if len(key) > 120:
            raise ValueError("Reference key too long.")
        diff = (
            "added"
            if not prior
            else "unchanged"
            if prior.data == row and previous.sources.get(source) == sources[source]
            else "changed"
        )
        conflict = (
            row.get("kind") == "MIXED"
            or row.get("review_note", "No additional note") != "No additional note"
        )
        counts[diff] += 1
        counts["conflicts"] += int(conflict)
        candidate = Candidate(key=key, data=row, difference=diff, conflict=conflict)
        if diff == "unchanged":
            candidate.decision = prior.decision
            candidate.reviewed = prior.reviewed
            candidate.reviewer_id = prior.reviewer_id
        entries.append(candidate)
    counts["missing"] = len(old)
    counts["writes"] = 0
    if commit:
        pack = ReferencePack.objects.create(
            fingerprint=fingerprint,
            schema=data["schema_version"],
            sources=sources,
            previous=previous,
            missing=sorted(old),
        )
        for item in entries:
            item.pack = pack
        Candidate.objects.bulk_create(entries)
        counts["writes"] = len(entries)
        if actor:
            record(actor, "Reference pack staged", str(pack))
        else:
            Event.objects.create(
                actor="Reference import", action="Reference pack staged", target=str(pack)
            )
    return dict(counts)


def current_revision(unit):
    return (
        unit.revisions.filter(approved__isnull=False, reversed_at=None)
        .order_by("-approved", "-pk")
        .first()
    )


def apply_revision(revision, actor, rollback):
    unit = revision.unit
    head = current_revision(unit)
    if not unit.active or not unit.code.startswith("SIM-") or revision.reversed_at:
        raise ValidationError("Select an eligible active office.")
    if rollback:
        if head != revision or unit.name != revision.after:
            raise ValidationError("Only the current unchanged revision can be rolled back.")
        revision.reversed_by = actor
        revision.reversed_at = timezone.now()
        unit.name = revision.before
    else:
        if revision.proposed_by_id == actor.pk:
            raise ValidationError("Another authorized reviewer must approve your proposal.")
        if revision.approved or unit.name != revision.before or head != revision.previous:
            raise ValidationError("The unit has changed. Review the latest version first.")
        revision.approved_by = actor
        revision.approved = timezone.now()
        unit.name = revision.after
    unit.save(update_fields=["name"])
    revision.save()
    record(
        actor,
        "Unit revision rolled back" if rollback else "Unit revision approved",
        f"{unit.code} · revision {revision.pk}",
    )


def import_tariff(upload, actor):
    if upload.size > 262144:
        raise ValidationError("Choose a file under 256 KB.")
    try:
        reader = csv.reader(io.StringIO(upload.read().decode("utf-8-sig"), newline=""), strict=True)
        if next(reader, None) != ["source_id", "edition", "code", "description"]:
            raise ValidationError("Use the headings from the CSV template.")
        rows = list(reader)
    except (UnicodeError, csv.Error) as exc:
        raise ValidationError("Unreadable UTF-8 CSV.") from exc
    if not 1 <= len(rows) <= 1000:
        raise ValidationError("Choose 1–1000 rows.")
    seen = {}
    for i, row in enumerate(rows, 2):
        if len(row) != 4 or any("\x00" in value for value in row):
            raise ValidationError(f"Row {i}: invalid columns.")
        source, edition, code, description = (value.strip() for value in row)
        if EDITIONS.get(source) != edition:
            raise ValidationError(f"Row {i}: unknown source or edition.")
        if not re.fullmatch(r"[0-9]{4}\.?[0-9]{4}", code) or not 1 <= len(description) <= 240:
            raise ValidationError(f"Row {i}: enter an eight-digit PCT code and description.")
        code = code[:4] + "." + code[-4:]
        if (edition, code) in seen:
            raise ValidationError(f"Row {i}: duplicate code.")
        seen[edition, code] = Tariff(
            source=source, edition=edition, code=code, description=description, imported_by=actor
        )
    for existing in Tariff.objects.filter(code__in=[k[1] for k in seen]):
        item = seen.pop((existing.edition, existing.code), None)
        if item and (item.description != existing.description or item.source != existing.source):
            raise ValidationError(
                f"Conflicting record for {existing.code}. Existing edition retained."
            )
    if seen:
        Tariff.objects.bulk_create(seen.values())
        record(actor, "Tariff references imported", f"{len(seen)} entries")
    return len(seen)
