"""Write data/DATA_INVENTORY.md describing every raw file. Reads only; changes nothing.

Every file is streamed with Python's csv module and every value is kept as text
(equivalent to pandas dtype=str, keep_default_na=False), so "NA" (Namibia) and
"N/A" (Netflix season_title) are real values, not missing ones.

Usage: python scripts/inventory.py
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "DATA_INVENTORY.md"
csv.field_size_limit(sys.maxsize)

# source label, glob, delimiter, quoting, date column, distinct columns
SPECS = [
    ("YouTube", "youtube/youtube_videos_*.csv", ",", csv.QUOTE_MINIMAL, "published_at", ["channel_id", "video_id"]),
    ("YouTube", "youtube/youtube_channels_*.csv", ",", csv.QUOTE_MINIMAL, None, ["channel_id"]),
    ("YouTube", "youtube/missing_videos_*.csv", ",", csv.QUOTE_MINIMAL, None, ["video_id"]),
    ("Netflix Top 10", "netflix/all-weeks-global.tsv", "\t", csv.QUOTE_MINIMAL, "week", ["category"]),
    ("Netflix Top 10", "netflix/all-weeks-countries.tsv", "\t", csv.QUOTE_MINIMAL, "week",
     ["country_iso2", "country_name", "category"]),
    ("IMDb", "imdb/*.tsv.gz", "\t", csv.QUOTE_NONE, None, []),
    ("UN M49", "un/un_m49_*.csv", ",", csv.QUOTE_MINIMAL, None, ["ISO-alpha2 Code"]),
]
# Files that count toward the "Data size" block (the tables we load). Missing-video
# logs are bookkeeping and are listed but not counted.
DATA_SIZE_EXCLUDE = ("missing_videos_",)


class Counter:
    def __init__(self, f, delim, quoting, date_col, distinct_cols, imdb: bool):
        reader = csv.reader(f, delimiter=delim, quoting=quoting,
                            **({"quotechar": None} if quoting == csv.QUOTE_NONE else {}))
        self.columns = next(reader)
        n = len(self.columns)
        self.empty = [0] * n
        self.nulls = [0] * n  # IMDb "\N"
        self.rows = 0
        self.bad_width = 0
        di = self.columns.index(date_col) if date_col in self.columns else None
        dist = {c: self.columns.index(c) for c in distinct_cols if c in self.columns}
        self.distinct = {c: set() for c in dist}
        self.dmin = self.dmax = None
        self.trailer = 0
        ti = self.columns.index("title") if "title" in self.columns and "video_id" in self.columns else None
        # Netflix Top 10 extras: rows per category, TV seasons, first week with views
        ci = self.columns.index("category") if "category" in self.columns else None
        si = self.columns.index("season_title") if "season_title" in self.columns else None
        vi = self.columns.index("weekly_views") if "weekly_views" in self.columns else None
        self.per_category: dict[str, int] = {}
        self.tv_seasons: set[str] = set()
        self.first_views_week = None
        # YouTube video file extras: per-channel videos and "trailer" titles, title -> channels
        yt = ti is not None and "channel_id" in self.columns
        chi = self.columns.index("channel_id") if yt else None
        cti = self.columns.index("channel_title") if yt and "channel_title" in self.columns else None
        self.yt_per_channel: dict[str, list] = {}  # channel_id -> [title, videos, trailer titles]
        self.title_channels: dict[str, set] = {}
        self.title_rows: dict[str, int] = {}
        for row in reader:
            if yt and len(row) == n:
                ch = self.yt_per_channel.setdefault(row[chi], [row[cti] if cti is not None else "", 0, 0])
                ch[1] += 1
                ch[2] += "trailer" in row[ti].lower()
                self.title_channels.setdefault(row[ti], set()).add(row[chi])
                self.title_rows[row[ti]] = self.title_rows.get(row[ti], 0) + 1
            if ci is not None and ci < len(row):
                cat = row[ci]
                self.per_category[cat] = self.per_category.get(cat, 0) + 1
                if si is not None and cat.startswith("TV") and si < len(row):
                    self.tv_seasons.add(row[si])
            if vi is not None and di is not None and len(row) > max(vi, di) and row[vi] != "":
                if self.first_views_week is None or row[di] < self.first_views_week:
                    self.first_views_week = row[di]
            self.rows += 1
            if len(row) != n:
                self.bad_width += 1
            for i in range(min(n, len(row))):
                v = row[i]
                if v == "":
                    self.empty[i] += 1
                elif imdb and v == "\\N":
                    self.nulls[i] += 1
            if di is not None and di < len(row) and row[di]:
                d = row[di]
                self.dmin = d if self.dmin is None or d < self.dmin else self.dmin
                self.dmax = d if self.dmax is None or d > self.dmax else self.dmax
            for c, i in dist.items():
                if i < len(row):
                    self.distinct[c].add(row[i])
            if ti is not None and "trailer" in row[ti].lower():
                self.trailer += 1


def gz_size(path: Path) -> int:
    total = 0
    with gzip.open(path, "rb") as f:
        while chunk := f.read(1 << 24):
            total += len(chunk)
    return total


def mb(n: int) -> str:
    return f"{n / 1e6:,.1f} MB" if n >= 1e5 else f"{n / 1e3:,.1f} KB"


def main() -> None:
    lines = ["# Data inventory", "",
             f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `scripts/inventory.py`. "
             "Describes raw files exactly as received; nothing was filtered or cleaned.", "",
             "Empty = the field is an empty string. IMDb files also show `\\N` (IMDb's null marker) "
             "separately. Text values such as `NA` (Namibia) and `N/A` (Netflix `season_title`) "
             "are real values and are not counted as empty.", ""]
    totals: dict[str, dict] = {}
    seen = set()
    for source, pattern, delim, quoting, date_col, distinct in SPECS:
        for path in sorted(RAW.glob(pattern)):
            if path in seen:
                continue
            seen.add(path)
            imdb = path.suffix == ".gz"
            opener = (lambda p: io.TextIOWrapper(gzip.open(p, "rb"), encoding="utf-8", newline="")) if imdb \
                else (lambda p: p.open(encoding="utf-8", newline=""))
            print(f"scanning {path.relative_to(RAW)} ...", flush=True)
            with opener(path) as f:
                c = Counter(f, delim, quoting, date_col, distinct, imdb)
            size = path.stat().st_size
            usize = gz_size(path) if imdb else None
            if not path.name.startswith(DATA_SIZE_EXCLUDE):
                t = totals.setdefault(source, {"rows": 0, "cols": 0, "files": 0, "size": 0, "usize": 0})
                t["rows"] += c.rows
                t["cols"] += len(c.columns)
                t["files"] += 1
                t["size"] += size
                t["usize"] += usize or size

            rel = path.relative_to(ROOT)
            lines += [f"## `{rel}`", "",
                      f"- **Source:** {source}",
                      f"- **Rows:** {c.rows:,} (excluding header) | **Columns:** {len(c.columns)}",
                      f"- **Size on disk:** {mb(size)}" + (f" | **Uncompressed:** {mb(usize)}" if usize else "")]
            if c.bad_width:
                lines.append(f"- **Rows with an unexpected number of fields:** {c.bad_width:,}")
            if date_col and c.dmin:
                lines.append(f"- **`{date_col}` range:** {c.dmin} to {c.dmax}")
            for col, vals in c.distinct.items():
                lines.append(f"- **Distinct `{col}`:** {len(vals):,}")
            if c.per_category:
                lines.append("- **Rows per `category`:** " + ", ".join(
                    f"{k}: {v:,}" for k, v in sorted(c.per_category.items())))
            if "weekly_views" in c.columns:
                na = " (includes `N/A`)" if "N/A" in c.tv_seasons else ""
                lines.append(f"- **Distinct TV `season_title` values:** {len(c.tv_seasons):,}{na}")
                lines.append(f"- **First week with `weekly_views` filled in:** {c.first_views_week} "
                             "(earlier weeks have hours viewed only)")
            if "video_id" in c.columns and "title" in c.columns:
                lines.append(f"- **Titles containing \"trailer\" (case-insensitive):** {c.trailer:,} "
                             "(count only; file not filtered)")
            if c.yt_per_channel:
                multi = {t: chs for t, chs in c.title_channels.items() if len(chs) > 1}
                multi_rows = sum(c.title_rows[t] for t in multi)
                lines.append(f"- **Exact-duplicate titles across channels:** {len(multi):,} distinct titles "
                             f"appear on 2+ channels, covering {multi_rows:,} rows (count only; nothing removed)")
                lines += ["", "| Channel | `channel_id` | Videos | Titles containing \"trailer\" |",
                          "|---|---|---:|---:|"]
                for cid, (title, vids, trl) in sorted(c.yt_per_channel.items(), key=lambda kv: -kv[1][1]):
                    lines.append(f"| {title} | `{cid}` | {vids:,} | {trl:,} |")
            lines += ["", "| Column | Empty" + (" | `\\N`" if imdb else "") + " |",
                      "|---|---:" + ("|---:" if imdb else "") + "|"]
            for i, col in enumerate(c.columns):
                lines.append(f"| `{col}` | {c.empty[i]:,}" + (f" | {c.nulls[i]:,}" if imdb else "") + " |")
            lines.append("")

    # Raw JSON checkpoints (not tabular)
    pages = RAW / "youtube" / "pages"
    jfiles = [p for p in pages.rglob("*.json")] if pages.exists() else []
    if jfiles:
        lines += ["## `data/raw/youtube/pages/` (raw API JSON checkpoints)", "",
                  f"- {len(jfiles):,} JSON files, {mb(sum(p.stat().st_size for p in jfiles))}. "
                  "Not tabular; kept as the untouched API responses behind the YouTube CSVs.", ""]

    lines += ["## Data size", "",
              "Rows and columns are summed across each source's data files "
              "(missing-video logs and raw JSON excluded). Size is on disk; IMDb uncompressed size in parentheses.", "",
              "```"]
    for source in ["YouTube", "Netflix Top 10", "IMDb", "UN M49"]:
        t = totals.get(source)
        if not t:
            lines.append(f"• {source}: not downloaded yet")
            continue
        size = mb(t["size"]) + (f" ({mb(t['usize'])} uncompressed)" if t["usize"] != t["size"] else "")
        lines.append(f"• {source}: {t['rows']:,} rows × {t['cols']} columns | {t['files']} file{'s' if t['files'] != 1 else ''} | {size}")
    lines += ["```", ""]
    OUT.write_text("\n".join(lines))
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
