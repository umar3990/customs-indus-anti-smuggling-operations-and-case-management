"""Shared server-side pagination for portal lists."""

from django.core.paginator import Paginator


def paginate(request, records, default=25, *, key="page", **fixed):
    params = request.GET.copy()
    for name, value in fixed.items():
        params[name] = str(value)
    size_key = "size" if key == "page" else f"{key}_size"
    sizes = sorted({10, default, 25, 50, 100})
    size = next((n for n in sizes if str(n) == params.get(size_key)), default)
    paginator = Paginator(records, size)
    number = params.get(key, "")
    page = paginator.get_page(
        number if number.isdecimal() and len(number) <= 10 and int(number) else 1
    )
    params.pop(key, None)
    params.pop(size_key, None)
    page.size_key = size_key
    page.sizes = sizes
    page.fields = [(k, v) for k, values in params.lists() for v in values]
    if size != default:
        params[size_key] = str(size)

    def link(n):
        params[key] = str(n)
        return "?" + params.urlencode()

    page.previous_url = link(page.number - 1) if page.has_previous() else ""
    page.next_url = link(page.number + 1) if page.has_next() else ""
    page.links = [
        (n, link(n) if isinstance(n, int) else "")
        for n in paginator.get_elided_page_range(page.number, on_each_side=1, on_ends=1)
    ]
    return page
