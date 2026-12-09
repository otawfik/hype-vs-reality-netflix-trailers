"""Pull every upload from official Netflix YouTube channels (YouTube Data API v3).

Raw stays raw: every API response is saved as JSON, then flattened to one CSV row
per video. Missing values are left empty, never 0. Nothing is filtered.

Usage (run from the project root, inside .venv):
    python scripts/pull_youtube.py test-key          # 1 unit: checks the key on @Netflix
    python scripts/pull_youtube.py resolve           # resolves candidate channels, prints table
    python scripts/pull_youtube.py approve all       # or: approve UCxxx UCyyy ...
    python scripts/pull_youtube.py estimate          # quota estimate for approved channels
    python scripts/pull_youtube.py dry-run           # 1 channel, 2 playlist pages + stats
    python scripts/pull_youtube.py pull [--yes]      # full pull; asks if estimate > 5,000
    python scripts/pull_youtube.py pull --new-snapshot   # start a fresh dated snapshot

The API key is read from .env and sent in a request header, so it never appears
in URLs, logs or saved files.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
YT_DIR = ROOT / "data" / "raw" / "youtube"
PAGES_DIR = YT_DIR / "pages"
STATE_FILE = PAGES_DIR / "current_run.json"
QUOTA_LOG = YT_DIR / "quota_log.json"
CANDIDATES_FILE = YT_DIR / "channel_candidates_resolved.csv"
API = "https://www.googleapis.com/youtube/v3"
PT = ZoneInfo("America/Los_Angeles")
QUOTA_ASK_THRESHOLD = 5000
SEARCH_CALL_CAP = 15
SEARCH_TOP_N = 3

# Candidate channels. Handles come from the team (never guessed). A handle of None
# means "search.list by name, show the top 3 hits, team picks the official one"
# (one search call per name, max 15 in total). A given handle that fails to resolve
# is reported, not searched.
CANDIDATES: list[tuple[str, str | None]] = [
    ("Netflix", "@Netflix"),
    ("Netflix K-Content", None),
    ("Netflix Anime", None),
    ("Netflix India", "@netflixindiaofficial"),
    ("Netflix Latinoamérica", None),
    ("Netflix Brasil", None),
    ("Netflix España", None),
    ("Netflix Japan", None),
    ("Netflix France", None),
    ("Netflix Deutschland", None),
    ("Netflix Philippines", None),
]

VIDEO_COLUMNS = [
    "video_id", "channel_id", "channel_title", "title", "description", "published_at",
    "tags", "category_id", "default_language", "default_audio_language", "duration",
    "definition", "caption", "view_count", "like_count", "comment_count", "pulled_at",
    # Extra fields kept so no scalar field from the response is dropped:
    "favorite_count", "live_broadcast_content", "licensed_content", "dimension",
    "projection", "region_restriction_allowed", "region_restriction_blocked",
]

CHANNEL_COLUMNS = [
    "channel_id", "title", "custom_url", "description", "published_at", "country",
    "default_language", "uploads_playlist_id", "subscriber_count",
    "hidden_subscriber_count", "video_count", "view_count", "candidate_name",
    "requested_handle", "resolved_via", "pulled_at",
]


class QuotaExceeded(Exception):
    pass


class BudgetExceeded(QuotaExceeded):
    """Our own cap (--max-units-today) would be crossed by the next call."""


# --------------------------------------------------------------------------- quota

def pt_today() -> str:
    return datetime.now(PT).strftime("%Y-%m-%d")


class Quota:
    """Counts units used and keeps a per-Pacific-day ledger across runs."""

    budget: int | None = None  # max units for the Pacific day, set by --max-units-today

    def __init__(self) -> None:
        self.run_units = 0
        self.search_calls = 0
        self.ledger = json.loads(QUOTA_LOG.read_text()) if QUOTA_LOG.exists() else {}

    def add(self, units: int, kind: str) -> None:
        self.run_units += units
        if kind == "search":
            self.search_calls += 1
        day = self.ledger.setdefault(pt_today(), {"units": 0, "search_calls": 0})
        day["units"] += units
        if kind == "search":
            day["search_calls"] += 1
        QUOTA_LOG.parent.mkdir(parents=True, exist_ok=True)
        QUOTA_LOG.write_text(json.dumps(self.ledger, indent=2))

    def today(self) -> int:
        return self.ledger.get(pt_today(), {}).get("units", 0)

    def report(self) -> str:
        return f"quota: {self.run_units} units this run, {self.today()} today (PT)"


# --------------------------------------------------------------------------- http

def get_key() -> str:
    load_dotenv(ROOT / ".env")
    key = os.getenv("YOUTUBE_API_KEY", "").strip()
    if not key:
        sys.exit("YOUTUBE_API_KEY is empty in .env. See README 'YouTube API key' steps.")
    return key


def api_get(session: requests.Session, endpoint: str, params: dict, quota: Quota,
            cost: int = 1, kind: str = "read") -> dict:
    url = f"{API}/{endpoint}"
    for attempt in range(1, 6):
        if Quota.budget is not None and quota.today() + cost > Quota.budget:
            raise BudgetExceeded(f"next call would exceed the {Quota.budget}-unit daily cap "
                                 f"({quota.today()} used today)")
        resp = session.get(url, params=params, timeout=60)
        quota.add(cost, kind)  # failed calls still cost quota
        if resp.status_code == 200:
            return resp.json()
        reason = ""
        try:
            errs = resp.json().get("error", {}).get("errors", [])
            reason = errs[0].get("reason", "") if errs else ""
        except ValueError:
            pass
        if reason in ("quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded") and resp.status_code == 403:
            if reason == "rateLimitExceeded" and attempt < 5:
                time.sleep(2 ** attempt + random.random())
                continue
            raise QuotaExceeded(reason)
        if resp.status_code == 429 or resp.status_code >= 500:
            if attempt < 5:
                wait = 2 ** attempt + random.random()
                print(f"  {endpoint}: HTTP {resp.status_code}, retry {attempt}/5 in {wait:.1f}s")
                time.sleep(wait)
                continue
        # Never include the request URL/headers in errors (header carries the key).
        raise RuntimeError(f"{endpoint} failed: HTTP {resp.status_code} {reason}".strip())
    raise RuntimeError(f"{endpoint} failed after 5 tries")


def make_session() -> requests.Session:
    s = requests.Session()
    s.headers["X-Goog-Api-Key"] = get_key()
    return s


# --------------------------------------------------------------------------- helpers

def s(v) -> str:
    """Stringify a value; None/missing becomes empty (never 0)."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def channel_row(item: dict, candidate: str, handle: str, via: str, pulled_at: str) -> dict:
    sn, st, cd = item.get("snippet", {}), item.get("statistics", {}), item.get("contentDetails", {})
    return {
        "channel_id": s(item.get("id")),
        "title": s(sn.get("title")),
        "custom_url": s(sn.get("customUrl")),
        "description": s(sn.get("description")),
        "published_at": s(sn.get("publishedAt")),
        "country": s(sn.get("country")),
        "default_language": s(sn.get("defaultLanguage")),
        "uploads_playlist_id": s(cd.get("relatedPlaylists", {}).get("uploads")),
        "subscriber_count": s(st.get("subscriberCount")),
        "hidden_subscriber_count": s(st.get("hiddenSubscriberCount")),
        "video_count": s(st.get("videoCount")),
        "view_count": s(st.get("viewCount")),
        "candidate_name": candidate,
        "requested_handle": s(handle),
        "resolved_via": via,
        "pulled_at": pulled_at,
    }


def video_row(item: dict, pulled_at: str) -> dict:
    sn, st, cd = item.get("snippet", {}), item.get("statistics", {}), item.get("contentDetails", {})
    rr = cd.get("regionRestriction", {})
    return {
        "video_id": s(item.get("id")),
        "channel_id": s(sn.get("channelId")),
        "channel_title": s(sn.get("channelTitle")),
        "title": s(sn.get("title")),
        "description": s(sn.get("description")),
        "published_at": s(sn.get("publishedAt")),
        "tags": "|".join(sn.get("tags", [])) if sn.get("tags") else "",
        "category_id": s(sn.get("categoryId")),
        "default_language": s(sn.get("defaultLanguage")),
        "default_audio_language": s(sn.get("defaultAudioLanguage")),
        "duration": s(cd.get("duration")),
        "definition": s(cd.get("definition")),
        "caption": s(cd.get("caption")),
        "view_count": s(st.get("viewCount")),
        "like_count": s(st.get("likeCount")),
        "comment_count": s(st.get("commentCount")),
        "pulled_at": pulled_at,
        "favorite_count": s(st.get("favoriteCount")),
        "live_broadcast_content": s(sn.get("liveBroadcastContent")),
        "licensed_content": s(cd.get("licensedContent")),
        "dimension": s(cd.get("dimension")),
        "projection": s(cd.get("projection")),
        "region_restriction_allowed": "|".join(rr.get("allowed", [])),
        "region_restriction_blocked": "|".join(rr.get("blocked", [])),
    }


def write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def latest(pattern: str) -> Path | None:
    files = sorted(YT_DIR.glob(pattern))
    return files[-1] if files else None


# --------------------------------------------------------------------------- commands

def cmd_test_key(_args) -> None:
    quota, session = Quota(), make_session()
    data = api_get(session, "channels", {"part": "snippet,statistics", "forHandle": "@Netflix"}, quota)
    items = data.get("items", [])
    if not items:
        sys.exit("Key works but @Netflix did not resolve.")
    it = items[0]
    print(f"OK: {it['snippet']['title']} | videoCount={it['statistics'].get('videoCount', '')}")
    print(quota.report())


def cmd_resolve(_args) -> None:
    quota, session = Quota(), make_session()
    pulled_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    raw_dir = PAGES_DIR / "channels"
    raw_dir.mkdir(parents=True, exist_ok=True)
    rows, unresolved = [], []
    for name, handle in CANDIDATES:
        if handle:
            data = api_get(session, "channels", {"part": "snippet,contentDetails,statistics",
                                                 "forHandle": handle}, quota)
            (raw_dir / f"handle_{handle.lstrip('@')}.json").write_text(json.dumps(data, indent=1))
            if data.get("items"):
                rows.append(channel_row(data["items"][0], name, handle, "forHandle", pulled_at))
            else:
                unresolved.append((name, handle, "handle did not resolve"))
            continue
        if quota.search_calls >= SEARCH_CALL_CAP:
            unresolved.append((name, handle, f"search cap of {SEARCH_CALL_CAP} reached"))
            continue
        data = api_get(session, "search", {"part": "snippet", "type": "channel", "q": name,
                                           "maxResults": SEARCH_TOP_N}, quota, cost=100, kind="search")
        slug = "".join(c if c.isalnum() else "_" for c in name)
        (raw_dir / f"search_{slug}.json").write_text(json.dumps(data, indent=1))
        ids = [i["id"]["channelId"] for i in data.get("items", [])][:SEARCH_TOP_N]
        if not ids:
            unresolved.append((name, handle, "no search results"))
            continue
        # Fetch handle, subscriber and video counts for the top hits (1 unit).
        det = api_get(session, "channels", {"part": "snippet,contentDetails,statistics",
                                            "id": ",".join(ids)}, quota)
        (raw_dir / f"search_{slug}_channels.json").write_text(json.dumps(det, indent=1))
        by_id = {it["id"]: it for it in det.get("items", [])}
        for rank, cid in enumerate(ids, 1):
            if cid in by_id:
                rows.append(channel_row(by_id[cid], name, "", f"search #{rank}", pulled_at))
    write_csv(CANDIDATES_FILE, CHANNEL_COLUMNS, rows)
    print(f"\n{'candidate':24} {'via':10} {'title':30} {'handle':26} {'channel_id':26} {'subs':>12} {'videos':>7}")
    for r in rows:
        print(f"{r['candidate_name'][:24]:24} {r['resolved_via']:10} {r['title'][:30]:30} "
              f"{r['custom_url'][:26]:26} {r['channel_id']:26} {r['subscriber_count']:>12} {r['video_count']:>7}")
    for name, handle, why in unresolved:
        print(f"UNRESOLVED: {name} ({handle or 'no handle'}): {why}")
    print(f"\nSaved candidates to {CANDIDATES_FILE.relative_to(ROOT)}. {quota.report()}")
    print("Confirm which are official, then run: python scripts/pull_youtube.py approve <channel_id ...>|all")


def cmd_approve(args) -> None:
    rows = read_csv(CANDIDATES_FILE)
    # A channel can appear under several search names; keep one row per channel ID
    # so no channel is pulled twice.
    first: dict[str, dict] = {}
    for r in rows:
        first.setdefault(r["channel_id"], r)
    if args.ids == ["all"]:
        rows = list(first.values())
    else:
        missing = [i for i in args.ids if i not in first]
        if missing:
            sys.exit(f"Not in candidates file: {', '.join(missing)}")
        rows = [first[i] for i in dict.fromkeys(args.ids)]
    out = YT_DIR / f"youtube_channels_{datetime.now(timezone.utc):%Y%m%d}.csv"
    write_csv(out, CHANNEL_COLUMNS, rows)
    print(f"Approved {len(rows)} channels -> {out.relative_to(ROOT)}")


def approved_channels() -> list[dict]:
    path = latest("youtube_channels_*.csv")
    if not path:
        sys.exit("No approved channel list yet. Run 'resolve' then 'approve'.")
    return read_csv(path)


def estimate(channels: list[dict], run_dir: Path | None) -> int:
    total = 0
    print(f"{'channel':32} {'videos':>7} {'est. units':>10}")
    for c in channels:
        n = int(c["video_count"] or 0)
        units = 2 * math.ceil(n / 50) if n else 2
        if run_dir:  # subtract work already checkpointed in this run
            cdir = run_dir / c["channel_id"]
            done = len(list(cdir.glob("playlist_page_*.json"))) + len(list(cdir.glob("videos_batch_*.json")))
            units = max(units - done, 0)
        total += units
        print(f"{c['title'][:32]:32} {n:>7} {units:>10}")
    print(f"{'TOTAL':32} {'':>7} {total:>10}")
    return total


def cmd_estimate(_args) -> None:
    state = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else None
    run_dir = PAGES_DIR / state["run_id"] if state else None
    estimate(approved_channels(), run_dir)


def pull_channel(session, quota, channel: dict, run_dir: Path, max_pages: int | None) -> tuple[list[dict], list[dict]]:
    cid, uploads = channel["channel_id"], channel["uploads_playlist_id"]
    cdir = run_dir / cid
    cdir.mkdir(parents=True, exist_ok=True)

    # 3b. playlist pages (checkpointed)
    page_no, token = 1, None
    while True:
        if max_pages and page_no > max_pages:
            break
        path = cdir / f"playlist_page_{page_no:04d}.json"
        if path.exists():
            data = json.loads(path.read_text())
        else:
            params = {"part": "snippet,contentDetails", "playlistId": uploads, "maxResults": 50}
            if token:
                params["pageToken"] = token
            data = api_get(session, "playlistItems", params, quota)
            path.write_text(json.dumps(data, indent=1))
            print(f"  {cid} playlist page {page_no}  ({quota.report()})")
        token = data.get("nextPageToken")
        if not token:
            break
        page_no += 1

    playlist_items = []
    for p in sorted(cdir.glob("playlist_page_*.json")):
        if max_pages and int(p.stem.split("_")[-1]) > max_pages:
            continue
        playlist_items += json.loads(p.read_text()).get("items", [])
    ids: list[str] = []
    seen: set[str] = set()
    for it in playlist_items:
        vid = it.get("contentDetails", {}).get("videoId")
        if vid and vid not in seen:  # avoid requesting the same ID twice; not a data filter
            seen.add(vid)
            ids.append(vid)

    # 3c. video stats in batches of 50 (checkpointed)
    returned: dict[str, dict] = {}
    for b in range(math.ceil(len(ids) / 50)):
        batch = ids[b * 50:(b + 1) * 50]
        path = cdir / f"videos_batch_{b + 1:04d}.json"
        if path.exists():
            data = json.loads(path.read_text())
        else:
            data = api_get(session, "videos", {"part": "snippet,statistics,contentDetails",
                                               "id": ",".join(batch), "maxResults": 50}, quota)
            path.write_text(json.dumps(data, indent=1))
            print(f"  {cid} videos batch {b + 1}  ({quota.report()})")
        for it in data.get("items", []):
            returned[it["id"]] = it

    titles = {it.get("contentDetails", {}).get("videoId"): it.get("snippet", {}).get("title", "")
              for it in playlist_items}
    missing = [{"video_id": v, "channel_id": cid, "playlist_item_title": titles.get(v, ""),
                "reason": "not returned by videos.list (private/deleted)"}
               for v in ids if v not in returned]
    return list(returned.values()), missing


def run_pull(channels: list[dict], run_id: str, pulled_at: str, max_pages: int | None,
             out_csv: Path, missing_csv: Path) -> list[dict]:
    quota, session = Quota(), make_session()
    run_dir = PAGES_DIR / run_id
    rows, missing = [], []
    try:
        for c in channels:
            print(f"Channel {c['title']} ({c['channel_id']})")
            items, miss = pull_channel(session, quota, c, run_dir, max_pages)
            rows += [video_row(it, pulled_at) for it in items]
            missing += miss
    except BudgetExceeded as e:
        print(f"\nSTOPPED (own cap): {e}. Progress is checkpointed under {run_dir.relative_to(ROOT)}.")
        print("Rerun the same command (with a higher cap, or after midnight PT) to resume.")
        print(quota.report())
        sys.exit(3)
    except QuotaExceeded as e:
        print(f"\nSTOPPED: {e}. Progress is checkpointed under {run_dir.relative_to(ROOT)}.")
        print("Quota resets at midnight Pacific Time; rerun the same command to resume.")
        print(quota.report())
        sys.exit(2)
    write_csv(out_csv, VIDEO_COLUMNS, rows)
    write_csv(missing_csv, ["video_id", "channel_id", "playlist_item_title", "reason"], missing)
    print(f"\nWrote {len(rows)} rows -> {out_csv.relative_to(ROOT)}")
    print(f"Missing videos: {len(missing)} -> {missing_csv.relative_to(ROOT)}")
    print(quota.report())
    return rows


def cmd_dry_run(_args) -> None:
    channels = approved_channels()[:1]
    now = datetime.now(timezone.utc)
    run_id = f"dryrun_{now:%Y%m%d}"
    rows = run_pull(channels, run_id, now.strftime("%Y-%m-%dT%H:%M:%SZ"), 2,
                    YT_DIR / "dryrun" / f"youtube_videos_dryrun_{now:%Y%m%d}.csv",
                    YT_DIR / "dryrun" / f"missing_videos_dryrun_{now:%Y%m%d}.csv")
    for r in rows[:5]:
        print({k: (r[k][:60] if k in ("title", "description") else r[k])
               for k in ("video_id", "title", "published_at", "duration", "view_count",
                         "like_count", "comment_count")})


def cmd_pull(args) -> None:
    channels = approved_channels()
    state = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else None
    if state is None or args.new_snapshot or state.get("complete"):
        if state and not state.get("complete") and args.new_snapshot:
            print(f"Abandoning unfinished run {state['run_id']} (its pages are kept).")
        now = datetime.now(timezone.utc)
        state = {"run_id": now.strftime("%Y%m%d"), "pulled_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "complete": False}
        PAGES_DIR.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps(state, indent=2))
    else:
        print(f"Resuming run {state['run_id']} (pulled_at {state['pulled_at']})")

    run_dir = PAGES_DIR / state["run_id"]
    total = estimate(channels, run_dir if run_dir.exists() else None)
    quota_left = 10000 - Quota().today()
    print(f"Estimated cost: {total} units. Used today (PT): {10000 - quota_left}.")
    if total > QUOTA_ASK_THRESHOLD and not args.yes:
        sys.exit(f"Estimate exceeds {QUOTA_ASK_THRESHOLD} units. Rerun with --yes once approved.")
    if total > quota_left:
        print(f"Note: estimate exceeds remaining daily quota (~{quota_left}); the run will stop "
              "and resume after midnight PT.")

    rid = state["run_id"]
    run_pull(channels, rid, state["pulled_at"], None,
             YT_DIR / f"youtube_videos_{rid}.csv", YT_DIR / f"missing_videos_{rid}.csv")
    state["complete"] = True
    STATE_FILE.write_text(json.dumps(state, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("test-key").set_defaults(fn=cmd_test_key)
    sub.add_parser("resolve").set_defaults(fn=cmd_resolve)
    p = sub.add_parser("approve")
    p.add_argument("ids", nargs="+", help="channel IDs to approve, or 'all'")
    p.set_defaults(fn=cmd_approve)
    sub.add_parser("estimate").set_defaults(fn=cmd_estimate)
    p = sub.add_parser("dry-run")
    p.add_argument("--max-units-today", type=int, help="stop before today's (PT) total passes this")
    p.set_defaults(fn=cmd_dry_run)
    p = sub.add_parser("pull")
    p.add_argument("--max-units-today", type=int, help="stop before today's (PT) total passes this")
    p.add_argument("--yes", action="store_true", help="confirm a pull estimated over 5,000 units")
    p.add_argument("--new-snapshot", action="store_true", help="start a fresh dated snapshot")
    p.set_defaults(fn=cmd_pull)
    args = ap.parse_args()
    Quota.budget = getattr(args, "max_units_today", None)
    args.fn(args)


if __name__ == "__main__":
    main()
