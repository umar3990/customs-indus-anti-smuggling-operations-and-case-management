"""Apply presentation controls after the caller has scoped the queryset."""

from django.db.models import Q


def list_controls(request, rows, label, fields, orders, *, limit=100):
    query = request.GET.get("q", "").strip()[:limit]
    if query:
        condition = Q()
        for lookup in fields:
            condition |= Q(**{lookup: query})
        rows = rows.filter(condition)
    selected = request.GET.get("sort")
    if selected not in orders:
        selected = next(iter(orders))
    caption, *ordering = orders[selected]
    controls = {
        "label": label,
        "limit": limit,
        "query": query,
        "sort": selected,
        "caption": caption,
        "options": [(key, value[0]) for key, value in orders.items()],
    }
    return rows.order_by(*ordering, "pk"), controls
