"""Download the UN M49 country/region table (English) as received.

The page's CSV/Excel buttons are client-side exports of an HTML table, so the
table is read directly. Cells are kept as raw text (M49 codes keep leading zeros,
Namibia's "NA" stays "NA").

Usage: python scripts/download_un_m49.py
"""
from __future__ import annotations

import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests
from lxml import html

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "un"
URL = "https://unstats.un.org/unsd/methodology/m49/overview/"
KEY_COL = "ISO-alpha2 Code"

MANUAL = f"""
The UN page could not be read. Manual steps:
  1. Open {URL} in a browser.
  2. Under the English tab, click "CSV" (or "Excel") above the table.
  3. Save it as data/raw/un/un_m49_YYYYMMDD.csv (today's date).
"""


def cell_text(el) -> str:
    return " ".join(el.text_content().split())


def main() -> None:
    try:
        r = requests.get(URL, timeout=120)
        r.raise_for_status()
    except requests.RequestException as e:
        print(f"Request failed: {type(e).__name__} {getattr(e.response, 'status_code', '')}")
        print(MANUAL)
        sys.exit(1)

    doc = html.fromstring(r.content)
    for table in doc.xpath("//table"):
        header = [cell_text(c) for c in table.xpath(".//thead/tr[1]/th | .//thead/tr[1]/td")]
        if KEY_COL in header:
            break
    else:
        print(f"No table with a '{KEY_COL}' column found.")
        print(MANUAL)
        sys.exit(1)

    rows = []
    for tr in table.xpath(".//tbody/tr"):
        cells = [cell_text(td) for td in tr.xpath("./td")]
        rows.append(cells)

    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"un_m49_{datetime.now(timezone.utc):%Y%m%d}.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

    widths = {len(r) for r in rows}
    print(f"Saved {out.relative_to(ROOT)}: {len(rows)} rows x {len(header)} columns "
          f"(row widths seen: {sorted(widths)})")
    print(f"Columns: {header}")
    if len(header) != 15 or not 240 <= len(rows) <= 260:
        print("NOTE: expected about 249 rows x 15 columns; check the output.")


if __name__ == "__main__":
    main()
