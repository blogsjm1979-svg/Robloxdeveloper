"""Collect experience (game) data from Roblox's documented Games API v1.

Endpoints (documented at create.roblox.com/docs/cloud/reference/domains/games):
- GET https://games.roblox.com/v1/games?universeIds=...            (up to 50 ids)
- GET https://games.roblox.com/v1/games/recommendations/game/{id}  (similar games)

Seeds come from the Charts page (www.roblox.com/charts), saved as CSV in
seeds/. Roblox's Charts feed (explore-api) is not documented, so it is read
in a browser and saved by hand rather than called from code.
"""

from __future__ import annotations

import csv
import glob
import os

GAMES = "https://games.roblox.com/v1/games"
RECS = "https://games.roblox.com/v1/games/recommendations/game/{}"


def load_seeds(seed_dir: str) -> list[dict]:
    """Return every chart row from the newest seeds/charts-*.csv file."""
    files = sorted(glob.glob(os.path.join(seed_dir, "charts-*.csv")))
    if not files:
        raise SystemExit(f"No charts-*.csv seed file in {seed_dir}")
    with open(files[-1], newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["_seed_file"] = os.path.basename(files[-1])
    return rows


def fetch_details(client, universe_ids: list[int]) -> tuple[list[dict], list[dict]]:
    details, errors = [], []
    ids = sorted(set(universe_ids))
    for i in range(0, len(ids), 50):
        chunk = ids[i : i + 50]
        status, payload = client.get(GAMES, {"universeIds": ",".join(map(str, chunk))})
        if status == 200 and payload and "data" in payload:
            details.extend(payload["data"])
        else:
            errors.append({"endpoint": "v1/games", "status": status, "ids": chunk, "body": payload})
        client.log(f"  games details {min(i + 50, len(ids))}/{len(ids)} (status {status})")
    return details, errors


def fetch_recommendations(client, universe_ids: list[int], max_rows: int = 30):
    recs, errors = {}, []
    for n, uid in enumerate(universe_ids, 1):
        status, payload = client.get(RECS.format(uid), {"MaxRows": max_rows})
        if status == 200 and payload is not None:
            recs[str(uid)] = payload.get("games", [])
        else:
            errors.append({"endpoint": "recommendations", "status": status, "id": uid, "body": payload})
        if n % 25 == 0 or n == len(universe_ids):
            client.log(f"  recommendations {n}/{len(universe_ids)} (last status {status})")
    return recs, errors


def collect(client, seed_dir: str, rec_seed_limit: int | None = None) -> dict:
    seeds = load_seeds(seed_dir)
    seed_ids = sorted({int(r["universe_id"]) for r in seeds if r.get("universe_id")})
    client.log(f"Games: {len(seed_ids)} unique chart games from {seeds[0]['_seed_file']}")
    rec_ids = seed_ids if rec_seed_limit is None else seed_ids[:rec_seed_limit]
    recs, rec_errors = fetch_recommendations(client, rec_ids)
    neighbour_ids = set()
    for games in recs.values():
        for g in games:
            uid = g.get("universeId")
            if uid:
                neighbour_ids.add(int(uid))
    all_ids = sorted(set(seed_ids) | neighbour_ids)
    client.log(f"Games: {len(neighbour_ids - set(seed_ids))} extra similar games found; fetching details")
    details, det_errors = fetch_details(client, all_ids)
    return {
        "seed_file": seeds[0]["_seed_file"],
        "chart_rows": seeds,
        "recommendations": recs,
        "details": details,
        "errors": rec_errors + det_errors,
    }


KEEP = (
    "id rootPlaceId name playing visits favoritedCount maxPlayers created updated "
    "genre genre_l1 genre_l2 universeAvatarType price"
).split()


def normalize(raw: dict, read_utc: str):
    """Return (charts rows, games rows) in the shape score.py reads."""
    games = []
    for g in raw["details"]:
        row = {k: g.get(k) for k in KEEP}
        c = g.get("creator") or {}
        row.update(creator_name=c.get("name"), creator_type=c.get("type"), creator_verified=c.get("hasVerifiedBadge"))
        row["read_utc"] = read_utc
        games.append(row)
    charts = [{k: v for k, v in r.items() if not k.startswith("_")} for r in raw["chart_rows"]]
    return charts, games
