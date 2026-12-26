"""Compile reviewed public CSV extracts into a deterministic, non-operational review pack."""

import csv
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1] / "reference"


def rows(folder: Path, name: str, columns: str) -> list[dict[str, str]]:
    with (folder / f"{name}.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != columns.split():
            raise ValueError(f"Unexpected columns in {name}")
        result = list(reader)
    if not result or any(
        None in row or not all(v and v.strip() for v in row.values()) for row in result
    ):
        raise ValueError(f"Empty or malformed data in {name}")
    return result


def build(folder: Path = ROOT) -> dict:
    sources = rows(folder, "sources", "source_id title locator url")
    items = rows(folder, "catalog", "key category label source_id scope")
    stations = rows(
        folder, "station_mentions", "source_id table_row entry kind display_name review_note"
    )
    ids = {source["source_id"] for source in sources}
    if len(ids) != len(sources):
        raise ValueError("Duplicate source identifier")
    for source in sources:
        url = urlsplit(source["url"])
        if url.scheme != "https" or url.netloc not in {"www.fbr.gov.pk", "download1.fbr.gov.pk"}:
            raise ValueError("Unexpected publication host")
    for station in stations:
        if station["kind"] not in {"DES", "MES", "MIXED"}:
            raise ValueError("Unknown station reference type")
        station["key"] = "-".join(station[k] for k in ("source_id", "table_row", "entry"))
    records = items + stations
    if len({item["key"] for item in records}) != len(records):
        raise ValueError("Duplicate record key")
    if any(item["source_id"] not in ids for item in records):
        raise ValueError("Unknown source reference")
    return {
        "schema_version": 1,
        "purpose": "review_only",
        "sources": sources,
        "catalog": items,
        "station_mentions": stations,
    }


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=False, indent=2))
