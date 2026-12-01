"""Bounded public-source downloads with immutable bytes and explicit failure records."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

from macroswing.market.history import canonical, digest


def acquire_sources(sources: dict[str, str], output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    index_path = output / "sources.json"
    old = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {}

    def fetch(item):
        name, url = item
        if Path(name).name != name or not url.startswith("https://"):
            raise ValueError("local filename and HTTPS URL required")
        if name in old and old[name]["status"] == "ACQUIRED":
            if digest((output / old[name]["file"]).read_bytes()) != old[name]["sha256"]:
                raise ValueError("cached source checksum mismatch")
            return name, old[name]
        retrieved = datetime.now(timezone.utc).isoformat()
        try:
            response = requests.get(
                url, timeout=25, headers={"User-Agent": "MacroSwing-Educational-Research/0.1"}
            )
            response.raise_for_status()
            content = response.content
            if not content:
                raise ValueError("empty source")
            checksum = digest(content)
            filename = f"{checksum}{Path(name).suffix}"
            path = output / filename
            if not path.exists():
                path.write_bytes(content)
            return name, {
                "status": "ACQUIRED",
                "url": url,
                "final_url": response.url,
                "publisher_host": urlparse(response.url).hostname,
                "retrieved_at": retrieved,
                "sha256": checksum,
                "file": filename,
                "bytes": len(content),
                "content_type": response.headers.get("Content-Type", "unknown"),
                "source_kind": "genuine_public_download",
            }
        except (requests.RequestException, ValueError) as exc:
            return name, {
                "status": "UNAVAILABLE",
                "url": url,
                "retrieved_at": retrieved,
                "reason": str(exc)[:350],
            }

    with ThreadPoolExecutor(max_workers=4) as pool:
        result = {**old, **dict(pool.map(fetch, sources.items()))}
    index_path.write_bytes(canonical(result))
    return result


def source_bytes(root: Path, entry: dict) -> bytes:
    if entry["status"] != "ACQUIRED" or Path(entry["file"]).name != entry["file"]:
        raise ValueError("source unavailable or unsafe path")
    content = (root / entry["file"]).read_bytes()
    if digest(content) != entry["sha256"]:
        raise ValueError("source bytes changed")
    return content
