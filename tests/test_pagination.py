from urllib.parse import parse_qs

import pytest
from django.template.loader import render_to_string

from config.pagination import paginate


@pytest.mark.parametrize("count", [0, 1, 10])
def test_short_lists(rf, count):
    page = paginate(rf.get("/"), range(count))
    assert not render_to_string("pagination.html", {"page": page}).strip()


def test_pagination_state(rf):
    request = rf.get("/", {"units": 8, "units_size": 10, "history": 3, "q": "A & B"})
    page = paginate(request, range(300), key="units")
    assert list(page) == list(range(70, 80))
    assert len(page.links) <= 7
    assert parse_qs(page.next_url[1:]) == {
        "units": ["9"],
        "units_size": ["10"],
        "history": ["3"],
        "q": ["A & B"],
    }
    assert paginate(request, range(300), key="history").number == 3


def test_invalid_and_last_page(rf):
    for number in ("0", "-1", "abc", "9" * 5000):
        page = paginate(rf.get("/", {"page": number, "size": 9999}), range(56))
        assert not page.previous_url and len(page) == 25
    last = paginate(rf.get("/?page=99"), range(56))
    assert not last.next_url and list(last) == list(range(50, 56))
