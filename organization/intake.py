import csv
import io

from django.core.exceptions import ValidationError

from .models import Officer, Unit

HEADER = ["employee_id", "name", "designation", "office_code"]


def parse(upload):
    if upload.size > 65536:
        raise ValidationError("Choose a CSV under 64 KB.")
    try:
        reader = csv.reader(io.StringIO(upload.read().decode("utf-8-sig"), newline=""), strict=True)
        if next(reader, None) != HEADER:
            raise ValidationError("Use the exact column headings from the template.")
        rows = [[cell.strip() for cell in row] for row in reader if row]
    except (UnicodeError, csv.Error) as error:
        raise ValidationError("Cannot read this UTF-8 CSV.") from error
    if not 1 <= len(rows) <= 100 or any(
        len(row) != 4 or any("\x00" in v for v in row) for row in rows
    ):
        raise ValidationError("Provide 1–100 complete four-column rows.")
    return rows


def preview(rows):
    units = {u.code: u for u in Unit.objects.filter(active=True)}
    existing = {
        p.code: p
        for p in Officer.objects.filter(code__in=[r[0] for r in rows]).prefetch_related("postings")
    }
    seen = set()
    result = []
    for i, (code, name, designation, office) in enumerate(rows, 2):
        unit = units.get(office)
        person = Officer(code=code, name=name, designation=designation)
        issue = ""
        old = existing.get(code)
        if code in seen:
            issue = "Repeated employee ID in file."
        elif not unit:
            issue = "Unknown or inactive office."
        elif old:
            if (
                not old.active
                or (old.name, old.designation) != (name, designation)
                or not any(p.unit_id == unit.pk and not p.ended for p in old.postings.all())
            ):
                issue = "Existing record differs. Use the roster to edit or transfer."
        else:
            try:
                person.full_clean(validate_unique=False)
            except ValidationError as exc:
                issue = " ".join(exc.messages)
        seen.add(code)
        result.append(
            dict(line=i, person=person, office=office, unit=unit, issue=issue, skip=bool(old))
        )
    return result
