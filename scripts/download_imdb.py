"""Download IMDb Non-Commercial Datasets (kept gzipped, as received).

IMDb data is licensed for personal and non-commercial use only:
https://developer.imdb.com/non-commercial-datasets/

Usage:
    python scripts/download_imdb.py              # basics, ratings, episode
    python scripts/download_imdb.py --akas-size  # only report size of title.akas (no download)
    python scripts/download_imdb.py --akas       # also download title.akas (large; ask team first)
"""
from __future__ import annotations

import argparse
import gzip
import zlib
from pathlib import Path

import requests
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "imdb"
BASE = "https://datasets.imdbws.com/"
CORE = ["title.basics.tsv.gz", "title.ratings.tsv.gz", "title.episode.tsv.gz"]
AKAS = "title.akas.tsv.gz"


def download(name: str) -> Path:
    path = OUT / name
    tmp = path.with_suffix(path.suffix + ".part")
    with requests.get(BASE + name, stream=True, timeout=120) as r:
        r.raise_for_status()
        total = int(r.headers.get("Content-Length", 0)) or None
        with tmp.open("wb") as f, tqdm(total=total, unit="B", unit_scale=True, desc=name) as bar:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
                bar.update(len(chunk))
    tmp.replace(path)
    return path


def check(path: Path) -> None:
    """Read the whole gzip stream (verifies CRC) and print the header row."""
    uncompressed = 0
    try:
        with gzip.open(path, "rb") as f:
            header = f.readline()
            uncompressed += len(header)
            while chunk := f.read(1 << 24):
                uncompressed += len(chunk)
    except (OSError, EOFError, zlib.error) as e:
        print(f"{path.name}: GZIP INTEGRITY FAILED ({e})")
        return
    cols = header.decode("utf-8").rstrip("\n").split("\t")
    print(f"{path.name}: gzip OK | {path.stat().st_size / 1e6:.1f} MB compressed, "
          f"{uncompressed / 1e6:.1f} MB uncompressed | {len(cols)} columns: {cols}")


def akas_size() -> None:
    r = requests.head(BASE + AKAS, timeout=60, allow_redirects=True)
    size = int(r.headers.get("Content-Length", 0))
    print(f"{AKAS}: {size / 1e6:.0f} MB compressed (roughly 3x larger once uncompressed)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--akas", action="store_true", help="also download title.akas.tsv.gz")
    ap.add_argument("--akas-size", action="store_true", help="only report title.akas size")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.akas_size:
        akas_size()
        return
    names = CORE + ([AKAS] if args.akas else [])
    for name in names:
        download(name)
    for name in names:
        check(OUT / name)
    if not args.akas:
        akas_size()
        print("title.akas not downloaded. Rerun with --akas once the team agrees.")


if __name__ == "__main__":
    main()
