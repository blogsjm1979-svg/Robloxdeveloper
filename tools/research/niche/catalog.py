"""Collect avatar-item (Marketplace) best-seller lists from the documented Catalog API.

Endpoint (create.roblox.com/docs/cloud/reference/domains/catalog):
- GET https://catalog.roblox.com/v2/search/items/details
  SortType: Relevance=0, Favorited=1, Sales=2, ...
  SortAggregation: Past12Hours=0, PastDay=1, Past3Days=2, PastWeek=3, PastMonth=4, AllTime=5
  CategoryFilter: CommunityCreations=3 (items not made by Roblox)

The API returns items in best-seller order but no sales counts. Ranks are
Roblox's own ordering; nothing here is a sales figure.
"""

from __future__ import annotations

CATALOG = "https://catalog.roblox.com/v2/search/items/details"

# AssetType values from create.roblox.com/docs/reference/engine/enums/AssetType
ASSET_TYPES = {
    "Hat": 8,
    "HairAccessory": 41,
    "FaceAccessory": 42,
    "NeckAccessory": 43,
    "ShoulderAccessory": 44,
    "FrontAccessory": 45,
    "BackAccessory": 46,
    "WaistAccessory": 47,
    "TShirtAccessory": 64,
    "ShirtAccessory": 65,
    "PantsAccessory": 66,
    "JacketAccessory": 67,
    "SweaterAccessory": 68,
    "ShortsAccessory": 69,
    "DressSkirtAccessory": 72,
    "LeftShoeAccessory": 70,
    "EmoteAnimation": 61,
    "DynamicHead": 79,
    "Shirt (classic)": 11,
    "Pants (classic)": 12,
    "TShirt (classic)": 2,
}

LIMIT = 30  # first 30 best sellers per type, as in the Dec 23, 2026 snapshot
PAGES_PER_LIST = 1


def fetch_list(client, asset_type_id: int, aggregation: int):
    items, cursor, errors = [], None, []
    for _ in range(PAGES_PER_LIST):
        params = {
            "AssetTypeIds": asset_type_id,
            "SortType": 2,
            "SortAggregation": aggregation,
            "limit": LIMIT,
            "SalesTypeFilter": 1,
            "MinPrice": 1,  # paid items only (free items also rank on Sales)
        }
        if cursor:
            params["cursor"] = cursor
        status, payload = client.get(CATALOG, params)
        if status != 200 or not payload:
            errors.append({"status": status, "params": params, "body": payload})
            break
        items.extend(payload.get("data", []))
        cursor = payload.get("nextPageCursor")
        if not cursor:
            break
    return items, errors


def collect(client) -> dict:
    lists, errors = [], []
    for name, type_id in ASSET_TYPES.items():
        items, errs = fetch_list(client, type_id, 3)  # 3 = PastWeek
        errors.extend(errs)
        lists.append({"asset_type": name, "asset_type_id": type_id, "aggregation": "PastWeek", "items": items})
        client.log(f"  catalog {name} PastWeek: {len(items)} items")
    return {"lists": lists, "errors": errors}


def normalize(raw: dict, read_utc: str) -> list[dict]:
    """Rows in the same shape score.py reads (catalog.jsonl)."""
    rows = []
    for lst in raw["lists"]:
        for rank, it in enumerate(lst["items"], 1):
            rows.append(
                {
                    "rank": rank,
                    "asset_type_name": lst["asset_type"],
                    "taxonomy": [t.get("taxonomyName") for t in it.get("taxonomy") or []],
                    "read_utc": read_utc,
                    **{k: v for k, v in it.items() if k not in ("description", "taxonomy", "bundledItems")},
                }
            )
    return rows
