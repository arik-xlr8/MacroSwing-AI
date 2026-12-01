"""Preserve public reference documents without modifying an existing run."""

import argparse
from datetime import datetime, timezone
from pathlib import Path

import requests

from macroswing.market.history import canonical, digest

REFERENCES = {
    "holidays.html": "https://www.borsaistanbul.com/en/official-holidays",
    "membership_review.html": "https://www.borsaistanbul.com/en/announcement/15598/bist-stock-indices-periodic-review",
    "tralt_code_change.pdf": "https://www.borsaistanbul.com/files/duyuru-41008-TR.pdf",
    "earthquake_closure.html": "https://www.kap.org.tr/en/Bildirim/1111497",
}


def acquire_references(output: Path):
    output.mkdir(parents=True, exist_ok=False)
    records = []
    for filename, url in REFERENCES.items():
        record = {"url": url, "file": filename}
        try:
            response = requests.get(url, timeout=20)
            record["http_status"] = response.status_code
            response.raise_for_status()
            (output / filename).write_bytes(response.content)
            record.update(
                sha256=digest(response.content),
                retrieved_at=datetime.now(timezone.utc).isoformat(),
                status="acquired",
            )
        except requests.RequestException as exc:
            record.update(status="unavailable", error_type=type(exc).__name__)
        records.append(record)
        print(f"{filename}: {record['status']}", flush=True)
    (output / "manifest.json").write_bytes(canonical(records))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    acquire_references(parser.parse_args().output)
