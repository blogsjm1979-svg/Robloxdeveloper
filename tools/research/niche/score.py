"""Score Roblox niches from one snapshot's normalized input files.

Input folder (<snapshot>/input/):
  charts.csv     rows read from www.roblox.com/charts (sort, device, rank, universe_id, rating_pct, ...)
  games.jsonl    one game per line from Games API v1 /v1/games
  catalog.jsonl  Marketplace best sellers (Catalog API v2, SortType=Sales, PastWeek, paid only)
  store.csv      Creator Store paid plugins and models as listed

Output folder (<snapshot>/derived/): CSV tables + report.md.

Every score is a weighted average of percentile ranks (0 = lowest niche on that
measure, 1 = highest) among niches with enough data. Weights are listed in
WEIGHTS below and printed in the report, and each table also shows the rank
under equal weights so you can see how much the weights matter.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import statistics
from collections import Counter, defaultdict

# ---- formulas -------------------------------------------------------------

WEIGHTS = {
    "games": {
        "money": 0.30,       # presence on Top Earning, weighted by rank
        "new_money": 0.30,   # same, counting only games created in the last 365 days
        "momentum": 0.15,    # games on Top Trending or Up-and-Coming
        "demand": 0.10,      # players online now, summed
        "openness": 0.15,    # 1 - share of players held by the niche's biggest game
    },
    "avatar": {
        "new_share": 0.40,       # best sellers created in the last 90 days
        "creator_spread": 0.30,  # distinct creators among the best sellers
        "price": 0.30,           # median price in Robux
    },
    "plugins": {
        "votes": 0.35,        # votes on the first 30 paid plugins (lower bound)
        "low_supply": 0.25,   # fewer paid plugins in the subcategory
        "price": 0.20,        # median price in USD
        "openness": 0.20,     # 1 - share of those votes held by the single top plugin
    },
}

GAME_MIN_GAMES = 3       # a game niche needs at least this many chart games
NEW_GAME_DAYS = 365
NEW_ITEM_DAYS = 90


def pct_ranks(values: list[float]) -> list[float]:
    """Percentile rank in [0, 1]; ties share the average rank."""
    n = len(values)
    if n == 1:
        return [1.0]
    order = sorted(range(n), key=lambda i: values[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg = (i + j) / 2
        for k in range(i, j + 1):
            ranks[order[k]] = avg / (n - 1)
        i = j + 1
    return ranks


def weighted_score(rows: list[dict], weights: dict[str, float], key="score"):
    """Add key (0-100), f'{key}_equal' (equal weights) and rank columns to rows."""
    if not rows:
        return rows
    pr = {m: pct_ranks([float(r[m]) for r in rows]) for m in weights}
    total = sum(weights.values())
    for i, r in enumerate(rows):
        r[key] = round(100 * sum(weights[m] * pr[m][i] for m in weights) / total, 1)
        r[f"{key}_equal_weights"] = round(100 * sum(pr[m][i] for m in weights) / len(weights), 1)
        for m in weights:
            r[f"pct_{m}"] = round(pr[m][i], 2)
    rows.sort(key=lambda r: -r[key])
    for n, r in enumerate(rows, 1):
        r["rank"] = n
    by_eq = sorted(rows, key=lambda r: -r[f"{key}_equal_weights"])
    for n, r in enumerate(by_eq, 1):
        r["rank_equal_weights"] = n
    return rows


def te_weight(rank: int, n: int) -> float:
    """Top Earning rank weight: 1.0 for #1, falling linearly to 1/n for #n."""
    return (n + 1 - rank) / n


# ---- label parsing (browser-captured pages) --------------------------------

def parse_count(label: str) -> float | None:
    """'3K votes' -> 3000, '100+ votes' -> 100, '1.2M' -> 1200000 (lower bounds)."""
    if not label:
        return None
    m = re.search(r"([\d.,]+)\s*([KkMm]?)\+?", label)
    if not m:
        return None
    num = float(m.group(1).replace(",", ""))
    mult = {"k": 1e3, "m": 1e6}.get(m.group(2).lower(), 1)
    return num * mult


def parse_rating(label: str):
    """'93% (30K votes)' -> (93, 30000). Missing parts are None."""
    if not label:
        return None, None
    pct = re.search(r"(\d+)%", label)
    votes = re.search(r"\(([^)]*)\)", label)
    return (int(pct.group(1)) if pct else None, parse_count(votes.group(1)) if votes else None)


def parse_usd(label: str) -> float | None:
    m = re.search(r"\$([\d.]+)", label or "")
    return float(m.group(1)) if m else None


def parse_date(s: str) -> dt.datetime | None:
    if not s:
        return None
    s = s.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ", "%b %d, %Y"):
        try:
            return dt.datetime.strptime(s, fmt).replace(tzinfo=dt.timezone.utc)
        except ValueError:
            pass
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def median(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


# ---- loading ---------------------------------------------------------------

def load(inp: str):
    with open(os.path.join(inp, "charts.csv"), newline="", encoding="utf-8") as f:
        charts = list(csv.DictReader(f))
    games = {}
    with open(os.path.join(inp, "games.jsonl"), encoding="utf-8") as f:
        for line in f:
            g = json.loads(line)
            games[str(g["id"])] = g
    catalog = []
    p = os.path.join(inp, "catalog.jsonl")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            catalog = [json.loads(line) for line in f]
    store = []
    p = os.path.join(inp, "store.csv")
    if os.path.exists(p):
        with open(p, newline="", encoding="utf-8") as f:
            store = list(csv.DictReader(f))
    return charts, games, catalog, store


def snapshot_time(charts) -> dt.datetime:
    times = [parse_date(r["captured_at_utc"]) for r in charts if r.get("captured_at_utc")]
    times = [t for t in times if t]
    return max(times) if times else dt.datetime.now(dt.timezone.utc)


# ---- game niches -----------------------------------------------------------

def game_niches(charts, games, now, level=2):
    te = [r for r in charts if r["sort_slug"] == "top-earning" and r["device"] == "computer"]
    n_te = len(te)
    te_rank = {r["universe_id"]: int(r["rank"]) for r in te}
    te_phone = {
        r["universe_id"]: int(r["rank"])
        for r in charts
        if r["sort_slug"] == "top-earning" and r["device"] != "computer"
    }
    momentum_ids = {
        r["universe_id"] for r in charts if r["sort_slug"] in ("top-trending", "up-and-coming")
    }
    rating = defaultdict(list)
    for r in charts:
        if r.get("rating_pct"):
            rating[r["universe_id"]].append(float(r["rating_pct"]))

    groups = defaultdict(list)
    for uid, g in games.items():
        l1 = g.get("genre_l1") or "(none)"
        l2 = g.get("genre_l2") or "(no subgenre set)"
        key = (l1, l2) if level == 2 else (l1, "")
        groups[key].append(uid)

    rows, evidence = [], {}
    for (l1, l2), uids in groups.items():
        playing = [games[u].get("playing") or 0 for u in uids]
        total_playing = sum(playing)
        money = new_money = 0.0
        te_in = new_te = 0
        for u in uids:
            if u in te_rank:
                w = te_weight(te_rank[u], n_te)
                money += w
                te_in += 1
                created = parse_date(games[u].get("created", ""))
                if created and (now - created).days <= NEW_GAME_DAYS:
                    new_money += w
                    new_te += 1
        ages = [
            (now - parse_date(games[u]["created"])).days / 365
            for u in uids
            if parse_date(games[u].get("created", ""))
        ]
        fav_rate = [
            1000 * games[u]["favoritedCount"] / games[u]["visits"]
            for u in uids
            if games[u].get("visits")
        ]
        new_games = [
            u
            for u in uids
            if (parse_date(games[u].get("created", "")) or dt.datetime.min.replace(tzinfo=dt.timezone.utc))
            >= now - dt.timedelta(days=NEW_GAME_DAYS)
        ]
        new_te_playing = [
            games[u].get("playing") or 0
            for u in uids
            if u in te_rank
            and (parse_date(games[u].get("created", "")) or dt.datetime.min.replace(tzinfo=dt.timezone.utc))
            >= now - dt.timedelta(days=NEW_GAME_DAYS)
        ]
        row = {
            "genre_l1": l1,
            "genre_l2": l2,
            "n_games": len(uids),
            "n_top_earning": te_in,
            "best_top_earning_rank": min((te_rank[u] for u in uids if u in te_rank), default=""),
            "money": round(money, 3),
            "n_new_top_earning": new_te,
            "new_money": round(new_money, 3),
            "new_money_share": round(new_money / money, 2) if money else 0,
            "median_players_new_top_earners": median(new_te_playing) if new_te_playing else "",
            "n_top_earning_phone_top88": sum(1 for u in uids if u in te_phone),
            "n_new_games": len(new_games),
            "momentum": sum(1 for u in uids if u in momentum_ids),
            "demand": total_playing,
            "top1_share": round(max(playing) / total_playing, 2) if total_playing else 1,
            "openness": round(1 - (max(playing) / total_playing), 3) if total_playing else 0,
            "median_age_years": round(median(ages), 1) if ages else "",
            "median_favorites_per_1k_visits": round(median(fav_rate), 2) if fav_rate else "",
            "median_rating_pct": median([median(rating[u]) for u in uids if rating[u]]) or "",
            "share_r15": round(
                sum(1 for u in uids if games[u].get("universeAvatarType") == "MorphToR15") / len(uids), 2
            ),
            "median_max_players": median([games[u].get("maxPlayers") for u in uids]),
        }
        n = len(uids)
        row["confidence"] = "high" if n >= 8 and te_in >= 4 else "medium" if n >= 4 and te_in >= 2 else "low"
        rows.append(row)
        top = sorted(uids, key=lambda u: (te_rank.get(u, 10**6), -(games[u].get("playing") or 0)))[:6]
        evidence[(l1, l2)] = [
            {
                "name": games[u]["name"].strip(),
                "universe_id": u,
                "top_earning_rank": te_rank.get(u, ""),
                "playing": games[u].get("playing"),
                "visits": games[u].get("visits"),
                "created": (games[u].get("created") or "")[:10],
                "creator": games[u].get("creator_name"),
            }
            for u in top
        ]
    eligible = [r for r in rows if r["n_games"] >= GAME_MIN_GAMES and r["n_top_earning"] >= 1]
    weighted_score(eligible, WEIGHTS["games"])
    rest = [r for r in rows if r not in eligible]
    return eligible, rest, evidence


def game_title_themes(charts, games, now, days=90):
    """Words in the names of Top Earning games created in the last `days` days,
    compared with older Top Earning games. Shows which formats are new right now."""
    te = {r["universe_id"] for r in charts if r["sort_slug"] == "top-earning" and r["device"] == "computer"}
    new, old = Counter(), Counter()
    n_new = n_old = 0
    for u in te:
        g = games.get(u)
        if not g:
            continue
        toks = {w for w in re.findall(r"[a-z]+", g["name"].lower()) if len(w) > 2 and w not in GAME_STOP}
        c = parse_date(g.get("created", ""))
        if c and (now - c).days <= days:
            new.update(toks)
            n_new += 1
        else:
            old.update(toks)
            n_old += 1
    rows = [
        {
            "word": w,
            "new_top_earners_with_word": n,
            "share_of_new_top_earners": round(n / n_new, 3) if n_new else 0,
            "older_top_earners_with_word": old[w],
            "share_of_older_top_earners": round(old[w] / n_old, 3) if n_old else 0,
        }
        for w, n in new.most_common(60)
        if n >= 3
    ]
    return rows, n_new, n_old


GAME_STOP = set("the and for with upd update new xmas christmas winter event beta early access".split())


def top_earning_age_bands(charts, games, now, bands=((1, 10), (11, 50), (51, 100), (101, 200), (201, 10**6))):
    """Median players online and count of new games per band of Top Earning ranks."""
    te = [r for r in charts if r["sort_slug"] == "top-earning" and r["device"] == "computer"]
    rows = []
    for lo, hi in bands:
        sel = [r for r in te if lo <= int(r["rank"]) <= hi and r["universe_id"] in games]
        if not sel:
            continue
        g = [games[r["universe_id"]] for r in sel]
        new = sum(
            1 for x in g if (c := parse_date(x.get("created", ""))) and (now - c).days <= NEW_GAME_DAYS
        )
        rows.append(
            {
                "ranks": f"{lo}-{max(int(r['rank']) for r in sel)}",
                "games": len(sel),
                "median_players_online": median([x.get("playing") for x in g]),
                "created_last_365_days": new,
            }
        )
    return rows


# ---- avatar items ----------------------------------------------------------

STOP = set(
    "the a an and of for with in on to by my your new de la le el y ugc item hat hair "
    "accessory 2 1 3 x s".split()
)


def avatar_niches(catalog, now):
    by_type = defaultdict(list)
    for it in catalog:
        by_type[it["asset_type_name"]].append(it)
    rows = []
    for t, items in by_type.items():
        if not items:
            continue
        created = [parse_date(i.get("itemCreatedUtc", "")) for i in items]
        new = sum(1 for c in created if c and (now - c).days <= NEW_ITEM_DAYS)
        creators = Counter(i.get("creatorName") for i in items)
        prices = [i.get("price") or i.get("lowestPrice") for i in items]
        rows.append(
            {
                "asset_type": t,
                "n_items": len(items),
                "median_price_robux": median(prices),
                "p25_price": sorted(p for p in prices if p)[len(items) // 4] if prices else "",
                "new_share": round(new / len(items), 2),
                "n_new": new,
                "creator_spread": len(creators),
                "top_creator_items": creators.most_common(1)[0][1],
                "top_creator": creators.most_common(1)[0][0],
                "price": median(prices),
                "median_favorites": median([i.get("favoriteCount") for i in items]),
                "share_limited": round(
                    sum(1 for i in items if i.get("itemRestrictions")) / len(items), 2
                ),
                "share_verified_creator": round(
                    sum(1 for i in items if i.get("creatorHasVerifiedBadge")) / len(items), 2
                ),
            }
        )
    weighted_score(rows, WEIGHTS["avatar"])
    words, new_words = Counter(), Counter()
    for it in catalog:
        toks = {w for w in re.findall(r"[a-z]+", (it.get("name") or "").lower()) if w not in STOP and len(w) > 2}
        words.update(toks)
        c = parse_date(it.get("itemCreatedUtc", ""))
        if c and (now - c).days <= NEW_ITEM_DAYS:
            new_words.update(toks)
    themes = [
        {"word": w, "best_sellers_with_word": n, "of_them_created_last_90_days": new_words[w]}
        for w, n in words.most_common(40)
        if n >= 5
    ]
    return rows, themes


# ---- plugins and models ----------------------------------------------------

def store_niches(store):
    groups = defaultdict(list)
    for r in store:
        if r["product_type"] == "plugin" and not r["subcategory"].startswith("("):
            groups[r["subcategory"]].append(r)
    rows = []
    for sub, items in groups.items():
        votes, pcts = [], []
        for i in items:
            p, v = parse_rating(i.get("rating_label", ""))
            if v is not None:
                votes.append(v)
            if p is not None:
                pcts.append(p)
        supply = parse_count(items[0].get("result_count_label", "")) or 0
        creators = Counter(i["creator"] for i in items)
        rows.append(
            {
                "subcategory": sub,
                "paid_plugins_listed": int(supply),
                "low_supply": -supply,
                "items_read": len(items),
                "items_with_ratings": len(votes),
                "votes": sum(votes),
                "top_item_votes": max(votes) if votes else 0,
                "median_rating_pct": median(pcts),
                "price": median([parse_usd(i["price_label"]) for i in items]),
                "top_creator": creators.most_common(1)[0][0],
                "top_creator_items": creators.most_common(1)[0][1],
                "top_item_vote_share": round(max(votes) / sum(votes), 2) if votes and sum(votes) else "",
                "openness": round(1 - max(votes) / sum(votes), 3) if votes and sum(votes) else 0,
            }
        )
    weighted_score(rows, WEIGHTS["plugins"])
    for r in rows:
        r["median_price_usd"] = r["price"]
    return rows


# ---- output ----------------------------------------------------------------

def write_csv(path, rows):
    if not rows:
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def run(snap: str):
    inp = os.path.join(snap, "input")
    out = os.path.join(snap, "derived")
    os.makedirs(out, exist_ok=True)
    charts, games, catalog, store = load(inp)
    now = snapshot_time(charts)

    g2, g2_rest, evidence = game_niches(charts, games, now, level=2)
    g1, _, _ = game_niches(charts, games, now, level=1)
    av, themes = avatar_niches(catalog, now)
    gthemes, n_new_te, n_old_te = game_title_themes(charts, games, now)
    write_csv(os.path.join(out, "top_earning_age_bands.csv"), top_earning_age_bands(charts, games, now))
    write_csv(os.path.join(out, "game_title_themes_new_top_earners.csv"), gthemes)
    pl = store_niches(store)

    write_csv(os.path.join(out, "game_subgenres_ranked.csv"), g2)
    write_csv(os.path.join(out, "game_subgenres_not_ranked.csv"), g2_rest)
    write_csv(os.path.join(out, "game_genres_ranked.csv"), g1)
    write_csv(os.path.join(out, "avatar_item_types_ranked.csv"), av)
    write_csv(os.path.join(out, "avatar_name_themes.csv"), themes)
    write_csv(os.path.join(out, "plugin_subcategories_ranked.csv"), pl)
    ev_rows = [dict(genre_l1=k[0], genre_l2=k[1], **e) for k, lst in evidence.items() for e in lst]
    write_csv(os.path.join(out, "game_subgenre_evidence.csv"), ev_rows)

    lines = [f"# Roblox niche scores, snapshot {now:%Y-%m-%d %H:%M} UTC", ""]
    lines.append("Weights: " + json.dumps(WEIGHTS))
    lines.append("")
    lines.append("## Game subgenres (top 15)")
    lines.append("rank | equal-wt rank | genre | subgenre | score | games | Top Earning | new Top Earning | trending | players now | biggest game share | confidence")
    for r in g2[:15]:
        lines.append(
            f"{r['rank']} | {r['rank_equal_weights']} | {r['genre_l1']} | {r['genre_l2']} | {r['score']} | {r['n_games']} | "
            f"{r['n_top_earning']} | {r['n_new_top_earning']} | {r['momentum']} | {r['demand']} | {r['top1_share']} | {r['confidence']}"
        )
    lines += ["", "## Avatar item types"]
    for r in av:
        lines.append(
            f"{r['rank']} | {r['asset_type']} | score {r['score']} | median {r['median_price_robux']} R$ | "
            f"new {r['n_new']}/{r['n_items']} | creators {r['creator_spread']}"
        )
    lines += ["", "## Plugin subcategories"]
    for r in pl:
        lines.append(
            f"{r['rank']} | {r['subcategory']} | score {r['score']} | paid listed {r['paid_plugins_listed']} | "
            f"votes {int(r['votes'])} | median ${r['median_price_usd']}"
        )
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
