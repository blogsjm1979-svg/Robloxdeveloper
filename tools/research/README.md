# Roblox niche research

A repeatable way to rank Roblox niches from Roblox's own public data instead of guesses.
It covers three ways to earn: your own game, avatar items (UGC) and Creator Store plugins.

## One command

```sh
python3 tools/research/run.py
```

Python 3.9+ only, no packages to install. It:

1. reads the chart seeds in `seeds/charts-*.csv` (newest file),
2. calls Roblox's documented APIs (listed below) for game details, similar games,
   Marketplace best sellers and Creator Store search,
3. saves everything Roblox returned under `data/<UTC time>/raw/`, normalized copies under
   `.../input/`, and the scored niches under `.../derived/` (CSV tables and `report.md`).

Other forms:

```sh
python3 tools/research/run.py --only games,catalog       # skip a collector
python3 tools/research/run.py --score-only tools/research/data/2026-12-23-browser   # re-score saved data
python3 -m unittest discover -s tools/research/tests     # formula tests
```

Creator Store search accepts an Open Cloud API key with the `creator-store-product:read`
scope. Set `ROBLOX_API_KEY` in your shell if the store collector reports 401 or 403.
Creating that key is done by the account owner on Creator Hub.

**Status of the live collector:** the code has not yet been run against Roblox, because the
machine it was written on can't reach Roblox's API hosts. The Dec 23, 2026 snapshot in
`data/2026-12-23-browser/` was read from the same endpoints and pages through a web browser
and saved in the same `input/` format, so `--score-only` reproduces every number in it.
On the first live run, check `raw/meta.json` and the `errors` lists in `raw/*.json`.

## Data sources (all public, all Roblox's own)

| What | Where | What it gives | What it can't give |
|---|---|---|---|
| Charts | www.roblox.com/charts (page; its feed isn't a documented API, so it's read by hand into `seeds/`) | Rank on Top Earning, Top Trending, Up-and-Coming, Top Playing Now; like % | How Roblox computes the ranks; revenue |
| Games API v1 | `GET games.roblox.com/v1/games`, `/v1/games/recommendations/game/{id}` ([docs](https://create.roblox.com/docs/cloud/reference/domains/games)) | Players online now, visits, favorites, created and updated dates, genre and subgenre, server size, avatar type | Revenue, retention, pass prices of other people's games |
| Catalog API v2 | `GET catalog.roblox.com/v2/search/items/details` with `SortType=2` (Sales), `SortAggregation=3` (past week), `MinPrice=1` ([docs](https://create.roblox.com/docs/cloud/reference/domains/catalog)) | Best-seller order per item type, price, favorites, creator, created date, limited status | Sales counts |
| Creator Store | create.roblox.com/store (page) and `POST apis.roblox.com/toolbox-service/v2/assets:search` ([docs](https://create.roblox.com/docs/cloud/reference/features/creator-store)) | Paid listings per subcategory, price, votes, like %, created/updated dates | Sales or install counts |

Rules followed: only endpoints documented on create.roblox.com; a fixed, honest User-Agent
(Roblox's Creator Terms ask API clients not to hide who they are); at least 1 second between
calls to a host (2 for the catalog); back off on HTTP 429. Roblox's legacy APIs "can incorporate
breaking changes without notice", so a collector may need fixing when Roblox changes them.

## Scoring (see `niche/score.py`)

Each score is a weighted average of percentile ranks among niches with enough data
(0 = lowest on that measure, 1 = highest), scaled to 0-100. Each table also shows the rank
with equal weights, so you can see how much the weights matter.

**Game subgenres** (Roblox's own `genre_l1` / `genre_l2`), at least 3 chart games and 1 on Top Earning:

| Measure | Formula | Weight |
|---|---|---|
| money | sum over the niche's games on Top Earning (computer, US) of (N + 1 - rank) / N | 0.30 |
| new_money | same, only games created in the last 365 days | 0.30 |
| momentum | number of the niche's games on Top Trending or Up-and-Coming | 0.15 |
| demand | players online now, summed | 0.10 |
| openness | 1 - (players in the biggest game / players in the niche) | 0.15 |

**Avatar item types:** new_share (best sellers created in the last 90 days, 0.40),
creator_spread (distinct creators among the first 30 best sellers, 0.30), median price (0.30).

**Plugin subcategories:** votes on the first 30 paid plugins (lower bound from labels like
"100+ votes", 0.35), low supply (fewer paid plugins listed, 0.25), median price (0.20),
openness (1 - share of those votes held by the single top plugin, 0.20).

## Known limits

- Roblox publishes no revenue per game, item or plugin. Ranks are Roblox's ordering, not money.
- The game sample is games that are on the charts, so failed games are invisible
  (survivorship bias). "New games on Top Earning" shows that newcomers can earn in a niche,
  not how often they do.
- One snapshot is one day (Dec 23, 2026 includes holiday items and events). Rerun weekly and
  compare to see trends.
- The Creator Store page shows at most "1000 results", so 1000 means "1000 or more".

## Refreshing the chart seeds

The Charts feed has no documented API, so seeds are read from the page:

1. Open `https://www.roblox.com/charts/<sort>?age=all&country=us&device=computer` for
   `top-earning`, `top-trending`, `up-and-coming` and `top-playing-now`, and scroll to the end.
2. Each tile links to `/games/<placeId>/...&universeId=<universeId>&position=<n>`.
3. Save the rows as `seeds/charts-<YYYY-MM-DD>.csv` with the header used by
   `seeds/charts-2026-12-23.csv`. The newest file is used automatically.
