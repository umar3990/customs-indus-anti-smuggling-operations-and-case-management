from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.utils import timezone

from accounts.models import record

from .models import Officer, Posting, Unit


def visible_units(access):
    if access.all_units:
        return Unit.objects.all()
    post = access.posting
    if not post:
        return Unit.objects.none()
    ids = {post.unit_id}
    if post.duty == Posting.Duty.DC and post.unit.kind == Unit.Kind.REGION:
        frontier = ids.copy()
        while frontier:
            frontier = (
                set(
                    Unit.objects.filter(parent_id__in=frontier, active=True).values_list(
                        "pk", flat=True
                    )
                )
                - ids
            )
            ids.update(frontier)
    return Unit.objects.filter(pk__in=ids, active=True)


def visible_people(access):
    if access.all_units:
        return Officer.objects.all()
    return Officer.objects.filter(
        active=True, postings__unit__in=visible_units(access), postings__ended=None
    )


def serialize_changes():
    # Serialize rare directory writes, including competing tree moves and roster imports.
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(106011)")


@transaction.atomic
def assign(person, unit, duty, actor):
    serialize_changes()
    person = Officer.objects.get(pk=person.pk)
    unit = Unit.objects.get(pk=unit.pk)
    current = person.postings.filter(ended=None).first()
    if current and (current.unit_id, current.duty) == (unit.pk, duty):
        return current
    posting = Posting(officer=person, unit=unit, duty=duty, assigned_by=actor, unit_label=str(unit))
    if current:
        current.ended = timezone.now()
        current.save(update_fields=["ended"])
    posting.full_clean()
    posting.save()
    record(actor, "Posting assigned", f"Officer {person.code} · {unit.code} · {duty}")
    return posting


@transaction.atomic
def change_status(item, active, actor):
    if isinstance(item, Unit):
        if not active and item.children.filter(active=True).exists():
            raise ValidationError("Move or deactivate active child units first.")
        if active:
            item.full_clean()
    if not active:
        item.postings.filter(ended=None).update(ended=timezone.now())
    item.active = active
    item.save(update_fields=["active"])
    record(
        actor,
        f"{item._meta.verbose_name.title()} {'activated' if active else 'deactivated'}",
        item.code,
    )
