"""Load every raw file into BigQuery as its own table, every column STRING.

Type conversion is the team's cleaning step, so nothing is cast here.

Usage:
    python scripts/load_bigquery.py          # checks auth, shows what would load + total size
    python scripts/load_bigquery.py --yes    # actually creates the dataset and loads
"""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import os
import re
import shutil
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INVENTORY = ROOT / "data" / "DATA_INVENTORY.md"
csv.field_size_limit(sys.maxsize)

AUTH_HELP = """
gcloud is missing or not authenticated. Run these yourself, then rerun this script:
    gcloud auth login
    gcloud auth application-default login
    gcloud config set project ba777-team-7
(Install gcloud first if needed: https://cloud.google.com/sdk/docs/install)
"""

# table -> (glob, kind). Globs with dates pick the newest snapshot.
TABLES = {
    "yt_videos": ("youtube/youtube_videos_*.csv", "csv"),
    "yt_channels": ("youtube/youtube_channels_*.csv", "csv"),
    "top10_global": ("netflix/all-weeks-global.tsv", "netflix_tsv"),
    "top10_countries": ("netflix/all-weeks-countries.tsv", "netflix_tsv"),
    "imdb_title_basics": ("imdb/title.basics.tsv.gz", "imdb"),
    "imdb_title_ratings": ("imdb/title.ratings.tsv.gz", "imdb"),
    "imdb_title_episode": ("imdb/title.episode.tsv.gz", "imdb"),
    "imdb_title_akas": ("imdb/title.akas.tsv.gz", "imdb"),
    "un_m49": ("un/un_m49_*.csv", "csv"),
}


def resolve_files() -> dict[str, Path]:
    found = {}
    for table, (pattern, _) in TABLES.items():
        files = sorted(RAW.glob(pattern))
        if files:
            found[table] = files[-1]
    return found


def header(path: Path, kind: str) -> list[str]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as f:
        line = f.readline()
    delim = "," if kind == "csv" else "\t"
    return next(csv.reader(io.StringIO(line), delimiter=delim,
                           quoting=csv.QUOTE_NONE if kind == "imdb" else csv.QUOTE_MINIMAL))


def bq_column_name(col: str) -> str:
    """BigQuery column names allow letters, digits and underscores, so e.g. 'ISO-alpha2 Code'
    becomes 'ISO_alpha2_Code'. Only the header label changes; values are untouched."""
    name = re.sub(r"[^0-9A-Za-z_]", "_", col)
    name = re.sub(r"_+", "_", name).strip("_")
    return name if not name[0].isdigit() else f"c_{name}"


def inventory_rows() -> dict[str, int]:
    rows, current = {}, None
    if not INVENTORY.exists():
        return rows
    for line in INVENTORY.read_text().splitlines():
        m = re.match(r"## `(data/raw/[^`]+)`", line)
        if m:
            current = m.group(1)
        m = re.match(r"- \*\*Rows:\*\* ([\d,]+)", line)
        if m and current:
            rows[current] = int(m.group(1).replace(",", ""))
    return rows


def check_auth() -> None:
    if not shutil.which("gcloud"):
        print("gcloud is not installed.")
        print(AUTH_HELP)
        sys.exit(1)
    try:
        import google.auth
        google.auth.default()
    except Exception as e:  # noqa: BLE001
        print(f"No application-default credentials ({type(e).__name__}).")
        print(AUTH_HELP)
        sys.exit(1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yes", action="store_true", help="confirm the load")
    args = ap.parse_args()
    load_dotenv(ROOT / ".env")
    project = os.getenv("GCP_PROJECT_ID") or "ba777-team-7"
    dataset = os.getenv("BQ_DATASET") or "netflix_travel"

    files = resolve_files()
    total = 0
    print(f"{'table':22} {'file':48} {'size':>10}")
    for table in TABLES:
        p = files.get(table)
        if p is None:
            print(f"{table:22} {'(no file yet: skipped)':48}")
            continue
        total += p.stat().st_size
        print(f"{table:22} {str(p.relative_to(ROOT)):48} {p.stat().st_size / 1e6:>8.1f}MB")
    print(f"Total upload size: {total / 1e6:,.1f} MB (IMDb uploaded gzipped)")

    check_auth()
    if not args.yes:
        print("\nDry check only. Rerun with --yes to create the dataset and load.")
        return

    from google.cloud import bigquery
    client = bigquery.Client(project=project)
    ds = bigquery.Dataset(f"{project}.{dataset}")
    ds.location = "US"
    client.create_dataset(ds, exists_ok=True)

    for table, path in files.items():
        kind = TABLES[table][1]
        cols = header(path, kind)
        cfg = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.CSV,
            skip_leading_rows=1,
            schema=[bigquery.SchemaField(bq_column_name(c), "STRING") for c in cols],
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
            field_delimiter="," if kind == "csv" else "\t",
            allow_quoted_newlines=(kind == "csv"),  # YouTube descriptions contain newlines
            encoding="UTF-8",
        )
        if kind == "imdb":
            cfg.quote_character = ""   # IMDb titles contain bare " characters
            cfg.null_marker = "\\N"
        else:
            cfg.quote_character = '"'  # Netflix TSVs use "" escaping for some titles
        with path.open("rb") as f:  # .gz is detected and decompressed by BigQuery
            job = client.load_table_from_file(f, f"{project}.{dataset}.{table}", job_config=cfg)
        job.result()
        print(f"loaded {table}")

    inv = inventory_rows()
    print(f"\n{'table':22} {'inventory rows':>15} {'bigquery rows':>15}  match")
    for table, path in files.items():
        bq_rows = client.get_table(f"{project}.{dataset}.{table}").num_rows
        inv_rows = inv.get(str(path.relative_to(ROOT)))
        ok = "yes" if inv_rows == bq_rows else "NO"
        print(f"{table:22} {inv_rows if inv_rows is not None else 'n/a':>15} {bq_rows:>15}  {ok}")


if __name__ == "__main__":
    main()
