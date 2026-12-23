# Creator Store capture — 2026-12-23 (UTC ~17:55–18:25), logged out, cloud browser (time zone Etc/UTC)

File: `store-2026-12-23.csv` (360 rows). Values copied as the page showed them; nothing estimated.

## Controls found
- **Plugins** (`/store/category/plugins`): the bare page is a landing page (one carousel per subcategory, not a ranked list).
  Subcategory chips: Building, Scripting, AI Tools, Animation, Workflow, Avatar, Lighting & Atmosphere (`/visuals`), User Interface.
  - Only one filter control on plugin pages: **"Price: Any"** dropdown = range slider $0–$250 with min/max boxes + checkbox "Limit to Free Only".
    Typing 1 in the min box set the URL to `?minPrice=1` and the chip to "$1 - $250". I used `?minPrice=1` as the "Paid" filter (lowest paid plugin price seen was $4.99).
  - **No sort control on plugin pages** (no Relevance/Top/Trending/Ratings). Rows record sort = "default (no sort control shown)". Trending list not possible → not captured.
  - Filter panel (sliders icon) also has: "Include unverified creators" checkbox — **unchecked by default**, warning "Assets from unverified sources add more risk of violative behavior"; All Creators / Roblox radio; "Search by Creator". All captures used the default (unverified creators NOT included). That means every listed creator passed the store's default verified-creator filter; cards show **no per-item verified badge**, so `creator_verified` is left blank.
- **Models** (`/store/models` = Store Home, and categories `/store/category/3d`, `/visual-effects`, `/gameplay`, `/2d`): have **Sort** dropdown with only two options: **Relevance** (default) and **Rating**; price chip ($1–$50 range for models), and a "Contains" dropdown. Model cards can show a "Has Scripts" tag (not recorded in CSV).
- Result count shown as "Showing N results". **It appears capped at 1000** (all-plugins paid, all-models paid, 3D, VFX, Gameplay all show exactly 1000, while the 8 plugin subcategories sum to 1,987). Treat "1000" as "≥1000".
- Item pages show: Type, **Created**, **Updated**, rating % + votes, "N review(s)" (or "(Not enough ratings)"), Buy price. **No install / "taken" / sales count is shown anywhere.**

## Counts (paid, minPrice=1)
| list | label |
|---|---|
| Plugins – all | Showing 1000 results (cap) |
| Building | 633 |
| Scripting | 321 |
| AI Tools | 59 |
| Animation | 116 |
| Workflow | 471 |
| Avatar | 58 |
| Lighting & Atmosphere | 115 |
| User Interface | 214 |
| Models – Store home | 1000 (cap) |
| 3D Assets | 1000 (cap) |
| Visual Effects | 1000 (cap) |
| Gameplay | 1000 (cap) |
| 2D Assets | **0** ("No results found" — nothing paid in 2D) |

Captured: first 30 for each plugin list (9 lists), first 30 for models home, first 20 for 3D / VFX / Gameplay.
Model sub-subcategories (e.g., inside 3D Assets) were not opened.

## Item pages opened (19) — Created / Updated / reviews
Filled into `created_label`/`updated_label` for every CSV row with that asset id (35 rows).
| asset | name | created | updated | reviews |
|---|---|---|---|---|
| 4725618216 | Moon Animator 2 | Feb 23, 2020 | Dec 9, 2026 | 1973 review(s) |
| 86116556258301 | Eclipse Animator | Oct 14, 2026 | Dec 21, 2026 | (not read) |
| 4486409103 | RigEdit Plus | Dec 4, 2019 | Mar 28, 2026 | 29 |
| 414923656 | Mesh Optimization Tools | May 15, 2016 | Oct 31, 2026 | 11 |
| 174577307 | Tool Grip Editor | Aug 26, 2014 | Jul 7, 2025 | 139 |
| 1032987767 | [FIXED] Model Stretch / Widen V2 | Sep 7, 2017 | Jun 8, 2024 | 28 |
| 71857885588865 | Studio Color | May 3, 2026 | May 3, 2026 | – |
| 13315329339 | Czech Signs | May 1, 2023 | Jun 18, 2025 | – |
| 17419331276 | VFX Scripter Pro | May 7, 2024 | Dec 28, 2025 | – |
| 12071643707 | BlockLua | Jan 6, 2023 | Dec 9, 2026 | – |
| 701506235 | DataStore Editor | Mar 19, 2017 | Mar 16, 2026 | 0 |
| 119401384282335 | Remote Guard Pro | May 23, 2026 | Dec 21, 2026 | – |
| 87726960534932 | AI Game builder | Sep 27, 2026 | Sep 27, 2026 | 0, (Not enough ratings) |
| 82614047532507 | AI Scripter Plus+ | Jul 25, 2026 | Sep 22, 2026 | 0, (Not enough ratings) |
| 100570578089069 | Gemini AI Assistant | Sep 24, 2026 | Sep 24, 2026 | 0, (Not enough ratings) |
| 15684425679 | Play in Studio | Dec 19, 2023 | Sep 3, 2025 | 30 |
| 17161018400 | UGC Makers Toolbox | Apr 15, 2024 | Aug 7, 2026 | 0 |
| 213664111 | Celestial Body Dragger | Feb 8, 2015 | Jul 10, 2025 | 0 |
| 12241164223 | GUI Copilot | Jan 22, 2023 | Mar 18, 2026 | 0 |
Stopped after 19 pages (top 1–5 of Building/Scripting, top 3 of AI Tools/Animation, top 1 of Workflow/Avatar/Lighting/UI) to keep the run short; the "top 10 per subcategory" pass is incomplete.

## Odd / notable
- Review counts and vote counts don't track each other (DataStore Editor 400+ votes, 0 reviews; Moon Animator 30K votes, 1973 reviews) — "votes" and "reviews" are separate systems.
- Many paid items show **no rating at all** on cards (blank rating_label) — e.g., all first 30 AI Tools items.
- Eclipse Animator: created Oct 14, 2026 and already "(10K votes)" 99% — fastest-rising item seen.
- Several ranked plugins are not tools at all (e.g., "Hello Kitty Laser Gun", "Leafy Green Gun Plugin" in User Interface; "[ Content Deleted ]" at Workflow #19).
- Model lists: Store home order ≈ 3D Assets order; Gameplay top 7 are one creator's "Simulator UI" kit pieces at $2.99.
- Browser note: at the start another session in this project was driving the same browser window (navigating to games.roblox.com API URLs); I waited ~4 min until it finished, then got a separate window. No sign-in, buy, Get, or accept was clicked; no bot check appeared.
