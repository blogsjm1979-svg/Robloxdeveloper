# Roblox Charts capture — notes (2026-12-23)

Source: www.roblox.com/charts, read logged out in a cloud browser, 17:30–18:05 UTC. Every value comes from tile link URLs and labels on the page (placeId, universeId, position, isAd, appliedFilters, rating %, playing count). Nothing is estimated.

CSV: `charts-2026-12-23.csv` (1,045 rows). rank = tile position + 1.

## Rows captured

| sort | device | country | rows | complete? |
|---|---|---|---|---|
| Top Earning | computer | us | 469 | yes (page loaded 469 tiles) |
| Top Earning | high_end_phone | us | 88 | **partial**: ranks 1–88 only; the page had ≥194 tiles loaded |
| Top Trending | computer | us | 98 | yes |
| Top Trending | high_end_phone | us | 98 | yes |
| Up-and-Coming | computer | us | 97 | yes |
| Up-and-Coming | high_end_phone | us | 97 | yes |
| Top Playing Now | all | all | 98 | yes (chart is device/location-agnostic) |

## Sections on /charts?device=computer&country=us (26)

Position 10 was missing from the landing page. 'device+country' sections link to `/charts/<slug>?age=all&country=us&device=computer`. 'all' sections link with no query and say 'Results for all devices and locations'.

| pos | title | See All path | gameSetTargetId | scope |
|---|---|---|---|---|
| 1 | Top Trending | /charts/top-trending | 691 | device+country |
| 2 | Up-and-Coming | /charts/up-and-coming | 692 | device+country |
| 3 | Top Playing Now | /charts/top-playing-now | 671 | all devices/locations |
| 4 | Fun with Friends | /charts/fun-with-friends | 222 | device+country |
| 5 | Top Revisited | /charts/top-revisited | 237 | device+country |
| 6 | Top Earning | /charts/top-earning | 241 | device+country |
| 7 | Top Paid Access | /charts/top-paid-access | 669 | all devices/locations |
| 8 | Top Rated | /charts/top-rated | 670 | all devices/locations |
| 9 | Most Popular | /charts/most-popular | 223 | device+country |
| 11 | Trending Music Experiences | /charts/trending-music-experiences | 668 | all devices/locations |
| 12 | Trending in RPG | /charts/trending-in-rpg | 682 | device+country |
| 13 | Trending in Sports & Racing | /charts/trending-in-sports-and-racing | 688 | device+country |
| 14 | Trending in Shooter | /charts/trending-in-shooter | 684 | device+country |
| 15 | Trending in Action | /charts/trending-in-action | 676 | device+country |
| 16 | Trending in Adventure | /charts/trending-in-adventure | 677 | device+country |
| 17 | Trending in Entertainment | /charts/trending-in-entertainment | 678 | device+country |
| 18 | Trending in Obby & Platformer | /charts/trending-in-obby-and-platformer | 679 | device+country |
| 19 | Trending in Party & Casual | /charts/trending-in-party-and-casual | 680 | device+country |
| 20 | Trending in Puzzle | /charts/trending-in-puzzle | 681 | device+country |
| 21 | Trending in Roleplay & Avatar Sim | /charts/trending-in-roleplay-and-avatar-sim | 683 | device+country |
| 22 | Trending in Shopping | /charts/trending-in-shopping | 685 | device+country |
| 23 | Trending in Simulation | /charts/trending-in-simulation | 686 | device+country |
| 24 | Trending in Strategy | /charts/trending-in-strategy | 689 | device+country |
| 25 | Trending in Survival | /charts/trending-in-survival | 690 | device+country |
| 26 | More When You Subscribe | /charts/more-when-you-subscribe | 219 | all devices/locations |
| 27 | Learn & Explore | /charts/learning-and-explore | 218 | all devices/locations |

## Filters seen
- Landing page device dropdown: All Devices, Entry-level Phone, Standard Phone, Entry-level Tablet, Standard Tablet, Computer (marked 'My device'), Console, VR. Choosing **Standard Phone** and pressing Apply set the URL to `device=high_end_phone`. That is the phone value used here. A country dropdown was present but not opened.
- `device=phone` in a See All URL is **not honored**: tile appliedFilters still said device=computer, and the order matched computer exactly. No rows were recorded for it.
- See All pages show **no filter controls** (no device, country, genre or age dropdown). Their URLs carry only the query values above. **No genre filter exists**, so step 4 (Top Earning per genre) was not applicable. The 14 'Trending in <genre>' sections are the genre views the site offers (not captured).

## Page details
- Landing carousels: 98 tiles each (numberOfLoadedTiles=98). See All pages use infinite scroll.
- Top Trending H1 'Trending Games on Roblox'. Collapsed FAQ items (not opened): 'Are Trending Roblox games free to play?', 'How are these games selected?', 'Can I play Roblox games with friends?'.
- Top Playing Now H1 'Most Popular Games on Roblox'. Ordered by live playing count. Tile URLs carry no appliedFilters.
- Tooltips were not read.
- **isAd=true tiles: 0** across every page read, so none were skipped.

## Caveats
- Up-and-Coming computer rank 97 (Evolution Simulator): its link was cut off in the snapshot. placeId 100467515579848 and universeId 10779706510 were filled in from the same game's tile elsewhere on the charts. Rating and playing count (75%, 2.2K) were read from the screenshot.
- 'playing_label' is the rounded on-tile count (e.g. 261K) at capture time, not an exact number.
- Phone Top Earning order differs from computer (e.g. Adopt Me #2, Brookhaven #13; Berry Avenue and LifeTogether appear). The phone list is only the top 88.
- Not captured, because each full list costs a lot of context to read: Fun with Friends, Top Revisited, Top Paid Access, Top Rated, Most Popular, Trending Music Experiences, the 14 Trending-in-genre lists, More When You Subscribe, Learn & Explore.
- Shell access to roblox.com / apis.roblox.com is blocked by the proxy (HTTP 403), so everything was read through browser snapshots. A rerun needs the browser, or an environment where the public games/explore APIs are reachable.
