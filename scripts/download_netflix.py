"""Download Netflix Top 10 weekly TSVs (global and by country) as received.

Usage: python scripts/download_netflix.py
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "netflix"
BASE = "https://www.netflix.com/tudum/top10/data/"
FILES = {
    "all-weeks-global.tsv": ["week", "category", "weekly_rank", "show_title", "season_title",
                             "weekly_hours_viewed", "runtime", "weekly_views",
                             "cumulative_weeks_in_top_10"],
    "all-weeks-countries.tsv": ["country_name", "country_iso2", "week", "category", "weekly_rank",
                                "show_title", "season_title", "cumulative_weeks_in_top_10"],
}

MANUAL = """
Netflix refused the download. Please do this by hand:
  1. Open https://www.netflix.com/tudum/top10 in a browser.
  2. Scroll to the bottom and download the global and country lists as TSV.
  3. Save them in data/raw/netflix/ as all-weeks-global.tsv and all-weeks-countries.tsv.
  4. Rerun this script; it will check the headers of the files already present.
"""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    log = [f"download_date_utc: {datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}"]
    blocked = False
    for name, expected in FILES.items():
        path = OUT / name
        try:
            r = requests.get(BASE + name, timeout=120)
        except requests.RequestException as e:
            print(f"{name}: request failed ({type(e).__name__})")
            blocked = True
            continue
        if r.status_code != 200:
            print(f"{name}: HTTP {r.status_code}")
            blocked = True
            continue
        path.write_bytes(r.content)  # saved exactly as received
        log.append(f"{name}: {len(r.content)} bytes ({len(r.content) / 1e6:.2f} MB) from {BASE + name}")

    for name, expected in FILES.items():
        path = OUT / name
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as f:
            header = f.readline().rstrip("\r\n").split("\t")
        status = "matches expected" if header == expected else "DIFFERS from expected"
        print(f"{name}: {len(header)} columns, {status}")
        print(f"  found:    {header}")
        if header != expected:
            print(f"  expected: {expected}")
        log.append(f"{name} header ({len(header)} cols, {status}): {header}")

    (OUT / "download_log.txt").write_text("\n".join(log) + "\n")
    if blocked:
        print(MANUAL)
        sys.exit(1)


if __name__ == "__main__":
    main()
