#!/usr/bin/env python3
"""One command to refresh the Roblox niche research.

    python3 tools/research/run.py            # collect everything, then score
    python3 tools/research/run.py --only games,catalog
    python3 tools/research/run.py --score-only tools/research/data/<snapshot>

Writes tools/research/data/<UTC timestamp>/raw/*.json (what Roblox returned)
and .../derived/*.csv + report.md (the scored niches).
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from niche import catalog, games, score, store  # noqa: E402
from niche.client import Client  # noqa: E402


def save(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_csv(path, rows):
    if not rows:
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="games,catalog,store", help="comma list of collectors to run")
    ap.add_argument("--score-only", metavar="SNAPSHOT_DIR", help="re-score an existing snapshot")
    ap.add_argument("--rec-seed-limit", type=int, default=None, help="ask for similar games of only the first N seeds")
    args = ap.parse_args()

    if args.score_only:
        score.run(args.score_only)
        return

    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H%MZ")
    snap = os.path.join(HERE, "data", stamp)
    raw = os.path.join(snap, "raw")
    client = Client()
    wanted = set(args.only.split(","))
    meta = {"started_utc": stamp, "collectors": sorted(wanted), "api_key_used": bool(client.api_key)}

    inp = os.path.join(snap, "input")
    os.makedirs(inp, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    if "games" in wanted:
        g = games.collect(client, os.path.join(HERE, "seeds"), args.rec_seed_limit)
        save(os.path.join(raw, "games.json"), g)
        charts_rows, game_rows = games.normalize(g, now)
        write_csv(os.path.join(inp, "charts.csv"), charts_rows)
        write_jsonl(os.path.join(inp, "games.jsonl"), game_rows)
    if "catalog" in wanted:
        c = catalog.collect(client)
        save(os.path.join(raw, "catalog.json"), c)
        write_jsonl(os.path.join(inp, "catalog.jsonl"), catalog.normalize(c, now))
    if "store" in wanted:
        s = store.collect(client)
        save(os.path.join(raw, "store.json"), s)
        write_csv(os.path.join(inp, "store.csv"), store.normalize(s, now))

    meta["finished_utc"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    meta["requests"] = len(client.calls)
    save(os.path.join(raw, "meta.json"), meta)
    save(os.path.join(raw, "request_log.json"), client.calls)
    print(f"Saved snapshot to {snap}")
    score.run(snap)


if __name__ == "__main__":
    main()
