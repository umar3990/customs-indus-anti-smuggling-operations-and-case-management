"""Display-only formatting. Domain validation and rounding belong in services."""

from datetime import datetime
from decimal import Decimal

from django import template
from django.utils import timezone
from django.utils.formats import date_format

register = template.Library()


@register.simple_tag(takes_context=True)
def presentation_snapshots_allowed(context):
    from .snapshots import enabled

    return context["request"].user.is_superuser and enabled()


@register.filter
def portal_date(value):
    if isinstance(value, datetime):
        value = timezone.localtime(value)
    return date_format(value, "d M Y") if value else "—"


@register.filter
def portal_time(value):
    return date_format(timezone.localtime(value), "d M Y H:i:s T") if value else "—"


@register.filter
def quantity(value: Decimal | int | None, unit: str = "") -> str:
    if value is None:
        return "—"
    number = f"{Decimal(value):,f}"
    if "." in number:
        number = number.rstrip("0").rstrip(".")
    return number + (f" {unit}" if unit else "")


@register.filter
def pkr(value: Decimal | int | None) -> str:
    if value is None:
        return "—"
    amount = Decimal(value)
    places = max(2, -amount.as_tuple().exponent)
    return f"PKR {amount:,.{places}f}"


@register.filter
def pkr_million(value: Decimal | int | None) -> str:
    if value is None:
        return ""
    amount = Decimal(value)
    if abs(amount) < Decimal("1000000"):
        return ""
    millions = amount / Decimal("1000000")
    return f"Rs. {millions:,.2f} million"


@register.filter
def pkr_dual(value: Decimal | int | None) -> str:
    base = pkr(value)
    million = pkr_million(value)
    return f"{base} ({million})" if million else base


@register.filter
def person_name(user):
    if not user:
        return ""
    return user.get_full_name() or user.get_username()


@register.filter
def procedure_text(value):
    return {
        "Illustrative shift procedure · I15–I20": "Station reporting · Internal scheduling guidance",
        "No pauses in this example": "Continuous elapsed time",
        "Use fictional details only. Confirm zero only after checking the register.": "Confirm zero activity only after checking the station register.",
    }.get(value, value)
