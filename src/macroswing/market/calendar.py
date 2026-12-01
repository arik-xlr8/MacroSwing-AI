"""Parse the preserved official holiday table; half days remain sessions."""

import re
from datetime import date
from pathlib import Path

from bs4 import BeautifulSoup

MONTHS = {
    name: i
    for i, name in enumerate(
        "January February March April May June July August September October November December".split(),
        1,
    )
}


def closed_dates(path: Path) -> set[date]:
    soup = BeautifulSoup(path.read_bytes(), "html.parser")
    result = set()
    years = set()
    for row in soup.select("table tr"):
        cells = [c.get_text(" ", strip=True) for c in row.find_all("td")]
        if len(cells) < 3 or cells[2] != "Closed":
            continue
        match = re.search(r"\b(20\d{2})\b", cells[0])
        if not match:
            raise ValueError(f"unrecognized holiday year: {cells[0]}")
        year = int(match[1])
        years.add(year)
        parts = re.findall(r"(\d+(?:\s*-\s*\d+)*)\s+([A-Za-z]+)", cells[0])
        for days, month in parts:
            if month in MONTHS:
                result.update(date(year, MONTHS[month], int(d.strip())) for d in days.split("-"))
    if not set(range(2015, 2027)) <= years:
        raise ValueError("official calendar does not cover the study window")
    # Borsa Istanbul disclosure: all Feb 8 trades cancelled; closed through Feb 14.
    # https://www.kap.org.tr/en/Bildirim/1111497 (published 2023-02-08).
    result.update(date(2023, 2, d) for d in range(8, 15))
    return result
