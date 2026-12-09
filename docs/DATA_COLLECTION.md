# Hype vs. Reality: Do YouTube Trailers Predict Netflix Show Success?

BA777 Team 7 (Boston University MSBA). We test whether YouTube trailer engagement (views, likes, comments) for Netflix **TV series** predicts how well each series performs, measured three ways from Netflix's weekly Top 10: **audience** (views in its first 4 weeks, from the global file), **staying power** (weeks in the Top 10 and peak rank) and **reach** (number of countries and regions it charts in, from the country file). This repository collects the raw data and loads it into BigQuery. Cleaning and analysis happen in SQL.

**Raw stays raw.** The scripts save data as received. Nothing is filtered, deduplicated, title-matched or fixed. The only transformation is flattening YouTube API JSON into CSV, which keeps every field and leaves missing values empty (never 0).

## Sources and licenses

| Source | What | Link | Terms |
|---|---|---|---|
| YouTube Data API v3 | Every upload from official Netflix channels, with stats | https://developers.google.com/youtube/v3 | [YouTube API Services Terms](https://developers.google.com/youtube/terms/api-services-terms-of-service) and [Developer Policies](https://developers.google.com/youtube/terms/developer-policies). Data is pulled for academic analysis. |
| Netflix Top 10 | Weekly global and by-country Top 10 (TSV) | https://www.netflix.com/tudum/top10 | Public data published by Netflix |
| IMDb Non-Commercial Datasets | `title.basics`, `title.ratings`, `title.episode`, `title.akas` (alternate/regional titles, for matching non-English shows) | https://developer.imdb.com/non-commercial-datasets/ | **Personal and non-commercial use only.** Not for redistribution. |
| UN M49 | Country to region lookup with ISO alpha-2/alpha-3 codes | https://unstats.un.org/unsd/methodology/m49/overview/ | Public data from the UN Statistics Division |

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then fill in YOUTUBE_API_KEY
```

### YouTube API key

1. Go to console.cloud.google.com and select **BA777 Team 7** (`ba777-team-7`).
2. ☰ → **APIs & Services** → **Library** → **YouTube Data API v3** → **Enable**.
3. **APIs & Services** → **Credentials** → **Create credentials** → **API key**.
4. Edit the key → **API restrictions** → **Restrict key** → **YouTube Data API v3** → **Save**.
5. Paste it into `.env` as `YOUTUBE_API_KEY=...`. Never commit `.env`.

## Running the scripts (in order)

```bash
# YouTube (quota: 10,000 units/day, resets midnight Pacific)
python scripts/pull_youtube.py test-key        # 1 unit
python scripts/pull_youtube.py resolve         # resolve candidate channels, print table
python scripts/pull_youtube.py approve all     # or: approve <channel_id> ... (team confirms they're official)
python scripts/pull_youtube.py estimate        # quota estimate
python scripts/pull_youtube.py dry-run         # 1 channel, 2 pages
python scripts/pull_youtube.py pull --max-units-today 6000   # full pull (add --yes if estimate > 5,000)

# Other sources
python scripts/download_netflix.py
python scripts/download_imdb.py --akas         # includes title.akas (~521 MB gzipped)
python scripts/download_un_m49.py

# Document and load
python scripts/inventory.py                    # writes data/DATA_INVENTORY.md
python scripts/load_bigquery.py                # dry check; add --yes to load
```

BigQuery needs `gcloud` installed and authenticated:

```bash
gcloud auth login
gcloud auth application-default login
gcloud config set project ba777-team-7
```

Tables land in `ba777-team-7.netflix_travel` (location `US`), one per raw file, every column `STRING`: `yt_videos`, `yt_channels`, `top10_global`, `top10_countries`, `imdb_title_basics`, `imdb_title_ratings`, `imdb_title_episode`, `imdb_title_akas`, `un_m49`. Column names with spaces or punctuation (UN M49) are converted to underscores, e.g. `ISO-alpha2 Code` → `ISO_alpha2_Code`.

## Layout

```
scripts/            one script per step
data/raw/youtube/   youtube_videos_YYYYMMDD.csv, youtube_channels_YYYYMMDD.csv,
                    missing_videos_YYYYMMDD.csv, quota_log.json,
                    pages/<run_id>/<channel_id>/*.json   raw API responses (checkpoints)
data/raw/netflix/   all-weeks-global.tsv, all-weeks-countries.tsv, download_log.txt
data/raw/imdb/      title.*.tsv.gz (kept gzipped)
data/raw/un/        un_m49_YYYYMMDD.csv
data/DATA_INVENTORY.md
```

`data/raw/` is gitignored. Every teammate regenerates it by running the scripts.

## Re-snapshotting YouTube

YouTube counts change daily. To take a new snapshot, run:

```bash
python scripts/pull_youtube.py pull --new-snapshot --max-units-today 9000
```

The 15-channel pull costs about 4,100 units. `--max-units-today` stops the run before the day's (Pacific) total would pass the cap; progress is kept and a rerun resumes.

This writes a new dated `youtube_videos_YYYYMMDD.csv` next to the old ones (nothing is overwritten), with raw pages under `pages/YYYYMMDD/`. If a pull stops on `quotaExceeded`, rerun `pull` (without `--new-snapshot`) after midnight Pacific and it resumes from the saved pages. Running this on a schedule (e.g. weekly) would capture launch-week numbers for new trailers. No schedule is set up.

## Reading the raw files

- **pandas:** always `dtype=str, keep_default_na=False`. `NA` is Namibia's ISO code, and Netflix uses `N/A` as a real `season_title` value.
- **Netflix TSVs** use standard double-quote escaping for a few titles (e.g. `"Ordinary Men: The ""Forgotten Holocaust"""`), so read them with normal quoting.
- **IMDb TSVs** use `\N` for missing values, and titles contain bare `"` characters, so read with no quote character (`quoting=csv.QUOTE_NONE`).
- **YouTube CSV** descriptions contain line breaks inside quoted fields.

## Known data notes

- YouTube counts are lifetime totals at pull time, so compare **views per day** within release-year groups.
- Uploaders can disable likes and comments; those values are **empty**, not 0.
- Netflix country lists have rank and weeks only, not views or hours.
- Netflix global `runtime` and `weekly_views` are empty for weeks before 2023-06-18 (Netflix only started publishing views then). The **audience** measure (views in the first 4 weeks) therefore applies only to seasons that first charted on or after 2023-06-18.
- 182 TV rows in the global file have `season_title = N/A`, mostly stand-up and specials (e.g. "Ali Wong: Single Lady"). They are kept in the raw data; flag them during cleaning rather than dropping them silently.
- Netflix lists Taiwan (`TW`), which is not in the UN M49 table.
- IMDb `genres` holds up to 3 values, comma-separated.
- Regional channels mostly don't use the English word "trailer" in titles. Spotting trailers needs local terms too, e.g. `tráiler` (Spanish/Portuguese; the accent means it doesn't match "trailer"), `bande-annonce` (French), `予告` (Japanese), `예고편` (Korean), `ตัวอย่าง` (Thai), plus `teaser`.
- The same title often appears on several channels (1,892 titles on 2+ channels in the 2026-11-05 pull). These are separate uploads with separate view counts; they are kept as-is.
- About 27,500 videos are under 1 minute (mostly Shorts), and the uploads include clips, interviews and promos, not just trailers.
