"""Explicit, bounded acquisition; ordinary research replay never calls this script."""

import json
import re
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from macroswing.data_sources.context import acquire_sources

SOURCES = {
    "tcmb_cpi.html": "https://www.tcmb.gov.tr/wps/wcm/connect/tr/tcmb%2Btr/main%2Bmenu/istatistikler/enflasyon%2Bverileri",
    "tcmb_policy.html": "https://www.tcmb.gov.tr/wps/wcm/connect/EN/TCMB%2BEN/Main%2BMenu/Core%2BFunctions/Monetary%2BPolicy/Central%2BBank%2BInterest%2BRates/1%2BWeek%2BRepo",
    "fred_usdtry.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXTUUS&cosd=2014-01-01&coed=2026-11-23",
    "fred_usdeur.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXUSEU&cosd=2014-01-01&coed=2026-11-23",
    "fred_fed_upper.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFEDTARU&cosd=2014-01-01&coed=2026-11-23",
    "fred_fed_lower.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFEDTARL&cosd=2014-01-01&coed=2026-11-23",
    "thy_archive.html": "https://investor.turkishairlines.com/en/financial-and-operational/financial-results?seeAll=true",
    "thy_calendar.html": "https://investor.turkishairlines.com/en/announcements/calendar?month=&seeAll=true&year=",
    "thy_2025q1.pdf": "https://investor.turkishairlines.com/documents/financial-results/31_03_2025-usd-ifrs.pdf",
    "thy_2024q4.pdf": "https://investor.turkishairlines.com/documents/finansal-raporlar/31_12_2024-usd-ifrs.pdf",
    "thy_2024q2.pdf": "https://investor.turkishairlines.com/documents/finansal-raporlar/30_06_2024-usd_ifrs-rapor.pdf",
}

if __name__ == "__main__":
    root = Path("data/raw/context_20261130")
    index = json.loads((root / "sources.json").read_text())
    html = (root / index["thy_archive.html"]["file"]).read_bytes()
    for link in BeautifulSoup(html, "html.parser").find_all("a", href=True):
        match = re.search(r"(202[3-6]).*?(3|6|9|12) Months.*USD", link.get_text(" ", strip=True))
        if match:
            year, months = map(int, match.groups())
            SOURCES[f"thy_{year}q{months // 3}.pdf"] = urljoin(
                SOURCES["thy_archive.html"], link["href"]
            )
    SOURCES.update(
        {
            "ecb_fx.zip": "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip",
            "ecb_method.html": "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html",
            "fintables_access.html": "https://fintables.com/sirketler/THYAO/finansal-tablolar",
            "fed_20240918.html": "https://www.federalreserve.gov/newsevents/pressreleases/monetary20240918a.htm",
            "fed_20241107.html": "https://www.federalreserve.gov/newsevents/pressreleases/monetary20241107a.htm",
            "fed_20241218.html": "https://www.federalreserve.gov/newsevents/pressreleases/monetary20241218a.htm",
        }
    )
    records = acquire_sources(SOURCES, Path("data/raw/context_20261130"))
    for name, record in records.items():
        print(name, record["status"], record.get("bytes", record.get("reason")))
