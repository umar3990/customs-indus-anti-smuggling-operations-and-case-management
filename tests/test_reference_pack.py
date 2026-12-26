from collections import Counter
from shutil import copytree

import pytest

from tools.reference_pack import ROOT, build


def test_public_snapshot():
    pack = build()
    assert pack == build()
    assert pack["purpose"] == "review_only"
    mentions = [m for m in pack["station_mentions"] if m["source_id"] == "indus26"]
    assert Counter(m["table_row"] for m in mentions) == {"1": 3, "3": 9, "4": 8, "6": 5}
    assert sum(m["kind"] == "MIXED" for m in mentions) == 2


@pytest.mark.parametrize("change", ["duplicate", "missing_source", "untrusted_url"])
def test_invalid_snapshot(tmp_path, change):
    folder = copytree(ROOT, tmp_path / "reference")
    path = folder / ("sources.csv" if change == "untrusted_url" else "catalog.csv")
    data = path.read_text()
    if change == "duplicate":
        data += data.splitlines()[1] + "\n"
    elif change == "missing_source":
        data = data.replace(",indus26,", ",unknown,")
    else:
        data = data.replace("https://download1.fbr.gov.pk", "https://example.org")
    path.write_text(data)
    with pytest.raises(ValueError):
        build(folder)
