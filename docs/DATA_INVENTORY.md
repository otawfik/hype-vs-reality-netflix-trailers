# Data inventory

Generated 2026-11-05 21:15 UTC by `scripts/inventory.py`. Describes raw files exactly as received; nothing was filtered or cleaned.

Empty = the field is an empty string. IMDb files also show `\N` (IMDb's null marker) separately. Text values such as `NA` (Namibia) and `N/A` (Netflix `season_title`) are real values and are not counted as empty.

## `data/raw/youtube/youtube_videos_20261105.csv`

- **Source:** YouTube
- **Rows:** 101,833 (excluding header) | **Columns:** 24
- **Size on disk:** 150.5 MB
- **`published_at` range:** 2012-08-13T20:24:37Z to 2026-11-05T21:00:06Z
- **Distinct `channel_id`:** 15
- **Distinct `video_id`:** 101,833
- **Titles containing "trailer" (case-insensitive):** 11,710 (count only; file not filtered)
- **Exact-duplicate titles across channels:** 1,892 distinct titles appear on 2+ channels, covering 4,262 rows (count only; nothing removed)

| Channel | `channel_id` | Videos | Titles containing "trailer" |
|---|---|---:|---:|
| Netflix Japan | `UCv2ejD5B1xOYtGB2cf80B8g` | 9,759 | 2 |
| Netflix | `UCWOA1ZGywLbqmigxE4Qlvuw` | 9,548 | 3,848 |
| Netflix Brasil | `UCc1l5mTmAv2GC_PXrBpqyKQ` | 8,439 | 2,013 |
| Netflix Thailand | `UCMw2QZuFUZxfFAFZ0hOLrZg` | 8,239 | 1 |
| Netflix Latinoamérica | `UC5ZiUaIJ2b5dYBYGf5iEUrA` | 7,618 | 26 |
| Netflix India | `UCZSNzBgFub_WWil6TOTYwAg` | 7,519 | 1,128 |
| Netflix Indonesia | `UC5E0wgsW3JyQEP-DLkGwI2Q` | 7,482 | 934 |
| Netflix France | `UCroNr00O68n25IqSNapMK8w` | 7,211 | 6 |
| Netflix Korea 넷플릭스 코리아 | `UCiEEF51uRAeZeCo8CJFhGWw` | 7,060 | 0 |
| Netflix Philippines | `UCEnaoRpbxiSbAhBkuvODGpw` | 6,447 | 1,507 |
| Netflix España | `UCT2UUebPuLke_BShrDh_YEA` | 6,210 | 19 |
| Netflix K-Content | `UCpiCK8c6PBktcxq7Az_t4RQ` | 4,919 | 338 |
| Netflix Deutschland, Österreich und Schweiz | `UCZqgRlLcvO3Fnx_npQJygcQ` | 4,384 | 1,354 |
| Netflix Family | `UCpInjhuJ1WUekcFeXPPyGGg` | 3,689 | 232 |
| Netflix Anime | `UCBSs9x2KzSLhyyA9IKyt4YA` | 3,309 | 302 |

| Column | Empty |
|---|---:|
| `video_id` | 0 |
| `channel_id` | 0 |
| `channel_title` | 0 |
| `title` | 0 |
| `description` | 635 |
| `published_at` | 0 |
| `tags` | 7,709 |
| `category_id` | 0 |
| `default_language` | 1 |
| `default_audio_language` | 3,833 |
| `duration` | 0 |
| `definition` | 0 |
| `caption` | 0 |
| `view_count` | 2 |
| `like_count` | 14 |
| `comment_count` | 216 |
| `pulled_at` | 0 |
| `favorite_count` | 0 |
| `live_broadcast_content` | 0 |
| `licensed_content` | 0 |
| `dimension` | 0 |
| `projection` | 0 |
| `region_restriction_allowed` | 100,247 |
| `region_restriction_blocked` | 90,230 |

## `data/raw/youtube/youtube_channels_20261105.csv`

- **Source:** YouTube
- **Rows:** 15 (excluding header) | **Columns:** 16
- **Size on disk:** 8.6 KB
- **Distinct `channel_id`:** 15

| Column | Empty |
|---|---:|
| `channel_id` | 0 |
| `title` | 0 |
| `custom_url` | 0 |
| `description` | 0 |
| `published_at` | 0 |
| `country` | 1 |
| `default_language` | 13 |
| `uploads_playlist_id` | 0 |
| `subscriber_count` | 0 |
| `hidden_subscriber_count` | 0 |
| `video_count` | 0 |
| `view_count` | 0 |
| `candidate_name` | 0 |
| `requested_handle` | 13 |
| `resolved_via` | 0 |
| `pulled_at` | 0 |

## `data/raw/youtube/missing_videos_20261105.csv`

- **Source:** YouTube
- **Rows:** 0 (excluding header) | **Columns:** 4
- **Size on disk:** 0.0 KB
- **Distinct `video_id`:** 0

| Column | Empty |
|---|---:|
| `video_id` | 0 |
| `channel_id` | 0 |
| `playlist_item_title` | 0 |
| `reason` | 0 |

## `data/raw/netflix/all-weeks-global.tsv`

- **Source:** Netflix Top 10
- **Rows:** 11,160 (excluding header) | **Columns:** 9
- **Size on disk:** 0.9 MB
- **`week` range:** 2021-07-04 to 2026-11-01
- **Distinct `category`:** 4
- **Rows per `category`:** Films (English): 2,790, Films (Non-English): 2,790, TV (English): 2,790, TV (Non-English): 2,790
- **Distinct TV `season_title` values:** 1,713 (includes `N/A`)
- **First week with `weekly_views` filled in:** 2023-06-18 (earlier weeks have hours viewed only)

| Column | Empty |
|---|---:|
| `week` | 0 |
| `category` | 0 |
| `weekly_rank` | 0 |
| `show_title` | 0 |
| `season_title` | 0 |
| `weekly_hours_viewed` | 0 |
| `runtime` | 4,080 |
| `weekly_views` | 4,080 |
| `cumulative_weeks_in_top_10` | 0 |

## `data/raw/netflix/all-weeks-countries.tsv`

- **Source:** Netflix Top 10
- **Rows:** 519,640 (excluding header) | **Columns:** 8
- **Size on disk:** 33.0 MB
- **`week` range:** 2021-07-04 to 2026-11-01
- **Distinct `country_iso2`:** 94
- **Distinct `country_name`:** 94
- **Distinct `category`:** 2
- **Rows per `category`:** Films: 259,820, TV: 259,820

| Column | Empty |
|---|---:|
| `country_name` | 0 |
| `country_iso2` | 0 |
| `week` | 0 |
| `category` | 0 |
| `weekly_rank` | 0 |
| `show_title` | 0 |
| `season_title` | 0 |
| `cumulative_weeks_in_top_10` | 0 |

## `data/raw/imdb/title.akas.tsv.gz`

- **Source:** IMDb
- **Rows:** 60,221,021 (excluding header) | **Columns:** 8
- **Size on disk:** 521.5 MB | **Uncompressed:** 3,053.6 MB

| Column | Empty | `\N` |
|---|---:|---:|
| `titleId` | 0 | 0 |
| `ordering` | 0 | 0 |
| `title` | 0 | 0 |
| `region` | 0 | 12,974,950 |
| `language` | 0 | 19,615,928 |
| `types` | 0 | 40,269,461 |
| `attributes` | 0 | 59,904,092 |
| `isOriginalTitle` | 0 | 0 |

## `data/raw/imdb/title.basics.tsv.gz`

- **Source:** IMDb
- **Rows:** 12,933,095 (excluding header) | **Columns:** 9
- **Size on disk:** 229.8 MB | **Uncompressed:** 1,123.5 MB

| Column | Empty | `\N` |
|---|---:|---:|
| `tconst` | 0 | 0 |
| `titleType` | 0 | 0 |
| `primaryTitle` | 0 | 0 |
| `originalTitle` | 0 | 0 |
| `isAdult` | 0 | 0 |
| `startYear` | 0 | 1,486,909 |
| `endYear` | 0 | 12,769,020 |
| `runtimeMinutes` | 0 | 8,053,163 |
| `genres` | 0 | 546,897 |

## `data/raw/imdb/title.episode.tsv.gz`

- **Source:** IMDb
- **Rows:** 10,009,475 (excluding header) | **Columns:** 4
- **Size on disk:** 55.3 MB | **Uncompressed:** 263.2 MB

| Column | Empty | `\N` |
|---|---:|---:|
| `tconst` | 0 | 0 |
| `parentTconst` | 0 | 0 |
| `seasonNumber` | 0 | 2,111,142 |
| `episodeNumber` | 0 | 2,111,142 |

## `data/raw/imdb/title.ratings.tsv.gz`

- **Source:** IMDb
- **Rows:** 1,729,000 (excluding header) | **Columns:** 3
- **Size on disk:** 8.7 MB | **Uncompressed:** 30.2 MB

| Column | Empty | `\N` |
|---|---:|---:|
| `tconst` | 0 | 0 |
| `averageRating` | 0 | 0 |
| `numVotes` | 0 | 0 |

## `data/raw/un/un_m49_20261105.csv`

- **Source:** UN M49
- **Rows:** 248 (excluding header) | **Columns:** 15
- **Size on disk:** 20.4 KB
- **Distinct `ISO-alpha2 Code`:** 248

| Column | Empty |
|---|---:|
| `Global Code` | 0 |
| `Global Name` | 0 |
| `Region Code` | 1 |
| `Region Name` | 1 |
| `Sub-region Code` | 1 |
| `Sub-region Name` | 1 |
| `Intermediate Region Code` | 143 |
| `Intermediate Region Name` | 143 |
| `Country or Area` | 0 |
| `M49 Code` | 0 |
| `ISO-alpha2 Code` | 0 |
| `ISO-alpha3 Code` | 0 |
| `Least Developed Countries (LDC)` | 204 |
| `Land Locked Developing Countries (LLDC)` | 216 |
| `Small Island Developing States (SIDS)` | 195 |

## `data/raw/youtube/pages/` (raw API JSON checkpoints)

- 4,113 JSON files, 739.9 MB. Not tabular; kept as the untouched API responses behind the YouTube CSVs.

## Data size

Rows and columns are summed across each source's data files (missing-video logs and raw JSON excluded). Size is on disk; IMDb uncompressed size in parentheses.

```
• YouTube: 101,848 rows × 40 columns | 2 files | 150.5 MB
• Netflix Top 10: 530,800 rows × 17 columns | 2 files | 34.0 MB
• IMDb: 84,892,591 rows × 24 columns | 4 files | 815.4 MB (4,470.6 MB uncompressed)
• UN M49: 248 rows × 15 columns | 1 file | 20.4 KB
```
