"""Display-only formatting. Domain validation and rounding belong in services."""

from datetime import datetime
from decimal import Decimal

from django import template
from django.utils import timezone
from django.utils.formats import date_format

register = template.Library()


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
