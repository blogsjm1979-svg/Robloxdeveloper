"""Collect Creator Store (plugins and models) search results.

Endpoints (create.roblox.com/docs/cloud/reference/features/creator-store):
- GET  https://apis.roblox.com/toolbox-service/v2/home/configuration  (category tree)
- POST https://apis.roblox.com/toolbox-service/v2/assets:search      (search; body params)
  Auth: cookie, API key (scope creator-store-product:read) or OAuth 2.0.
  Set ROBLOX_API_KEY to send an API key; without one the script tries
  without and records the status it got.

The Creator Store shows prices, votes and dates, not sales.
"""

from __future__ import annotations

CONFIG = "https://apis.roblox.com/toolbox-service/v2/home/configuration"
SEARCH = "https://apis.roblox.com/toolbox-service/v2/assets:search"

TYPES = ("Plugin", "Model")


def _search(client, body):
    status, payload = client.post(SEARCH, body, use_key=True)
    if status in (404, 405):
        # Some gateways expose the same search as GET with query parameters.
        params = {k: str(v).lower() if isinstance(v, bool) else v for k, v in body.items()}
        status, payload = client.get(SEARCH, params, use_key=True)
    return status, payload


def category_paths(config) -> list[tuple[str, str]]:
    """Walk the home configuration tree and return (displayName, categoryPath) pairs."""
    out = []

    def walk(node, trail):
        if not isinstance(node, dict):
            return
        name = node.get("displayName") or ""
        path = node.get("categoryPath") or ""
        here = trail + [name] if name else trail
        if path:
            out.append((" > ".join(here), path))
        for child in node.get("children") or []:
            walk(child, here)

    if isinstance(config, dict):
        roots = config.get("children") or config.get("nodes") or [config]
        for r in roots:
            walk(r, [])
    elif isinstance(config, list):
        for r in config:
            walk(r, [])
    # de-duplicate, keep order
    seen, uniq = set(), []
    for name, path in out:
        if path not in seen:
            seen.add(path)
            uniq.append((name, path))
    return uniq


def collect(client) -> dict:
    status, config = client.get(CONFIG, {"locale": "en-us"}, use_key=True)
    result = {"config_status": status, "config": config, "searches": [], "errors": []}
    if status != 200:
        result["errors"].append({"endpoint": "home/configuration", "status": status, "body": config})
    paths = category_paths(config) if status == 200 else []
    client.log(f"Creator Store: config status {status}, {len(paths)} category paths")

    jobs = []
    for t in TYPES:
        for sort in ("Top", "Trending"):
            jobs.append({"label": f"{t} / all", "body": {"searchCategoryType": t, "sortCategory": sort}})
            jobs.append(
                {"label": f"{t} / all", "body": {"searchCategoryType": t, "sortCategory": sort, "minPriceCents": 1}}
            )
    for name, path in paths:
        for paid in (False, True):
            body = {"categoryPath": path, "sortCategory": "Top"}
            if paid:
                body["minPriceCents"] = 1
            jobs.append({"label": name, "category_path": path, "body": body})

    for job in jobs:
        body = dict(job["body"], maxPageSize=100, searchView="Full")
        status, payload = _search(client, body)
        entry = {"label": job["label"], "category_path": job.get("category_path"), "request": body, "status": status}
        if status == 200 and isinstance(payload, dict):
            entry["totalResults"] = payload.get("totalResults")
            entry["assets"] = payload.get("creatorStoreAssets") or []
        else:
            entry["body"] = payload
            result["errors"].append(entry)
        result["searches"].append(entry)
        client.log(f"  store {job['label']} {body.get('sortCategory')} paid={'minPriceCents' in body}: status {status}")
        if status in (401, 403) and not client.api_key:
            client.log("  Creator Store search needs an API key here; set ROBLOX_API_KEY to collect it.")
            break
    return result


def _money(m):
    if not isinstance(m, dict):
        return None
    q = m.get("quantity") or {}
    try:
        return int(q.get("significand", 0)) * 10 ** int(q.get("exponent", 0))
    except (TypeError, ValueError):
        return None


def normalize(raw: dict, read_utc: str) -> list[dict]:
    """Rows in the same columns as the browser-read store.csv."""
    rows = []
    for s in raw["searches"]:
        req = s["request"]
        if not s.get("assets") or not s.get("category_path") or "minPriceCents" not in req:
            continue
        ptype = "plugin" if "plugin" in s["category_path"].lower() else "model"
        sub = s["label"].split(" > ")[-1]
        for rank, a in enumerate(s["assets"][:30], 1):
            v = a.get("voting") or {}
            asset = a.get("asset") or {}
            price = _money((a.get("creatorStoreProduct") or {}).get("purchasePrice"))
            votes = v.get("voteCount")
            rows.append(
                {
                    "captured_at_utc": read_utc,
                    "product_type": ptype,
                    "subcategory": sub,
                    "price_filter": "paid_min_1_cent",
                    "sort": req.get("sortCategory"),
                    "rank": rank,
                    "name": asset.get("name"),
                    "asset_id": asset.get("id"),
                    "creator": (a.get("creator") or {}).get("name"),
                    "creator_verified": (a.get("creator") or {}).get("verified"),
                    "price_label": f"${price:.2f}" if price is not None else "",
                    "rating_label": f"{v.get('upVotePercent')}% ({votes} votes)" if votes else "",
                    "result_count_label": f"Showing {s.get('totalResults')} results",
                    "created_label": asset.get("createTime", ""),
                    "updated_label": asset.get("updateTime", ""),
                    "page_url": "",
                }
            )
    return rows
