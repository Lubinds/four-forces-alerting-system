# Redesign step 4: area-first landing

This step builds the **Start** and **Your area** views from the [approved structure](2-structure.md) (D1–D3), on top of the existing page. **Topic** and the desktop two-column layout come in step 5, and D5 (removing Get brief) goes with it.

## What a resident sees

- **Start** (no area chosen):
  - Active NWS alerts for both counties, with no taps.
  - "Where are you?": a search field and a scrolling list of the 66 places, grouped by county. Matching ignores case and accents.
- **Your area** (one tap on a place, or 0 taps on a return visit):
  - A sticky area bar with **Change**.
  - One line per element, with a symbol, the state read out to screen readers, one sentence, and the source and time.
  - Since M4.27, each feed fills its own lines: slow street reports (Land) no longer hold back the storm alerts (Air, Water, Fire).
  - A **Search sources** button on each line runs that element's board. This is the same paid search as the element tile in Layers.
- **The map, Layers and Get brief stay below, unchanged.** Choosing a map dot also opens Your area.

## Where each line comes from (free feeds only)

| Element | Feed | States |
|---|---|---|
| Air | NWS storm and smoke alerts (`/api/flood-warnings`) | reported · nothing active (not proof of safety) · check failed |
| Water | NWS flood, coastal and rip alerts | the same |
| Fire | NWS heat and fire-weather alerts | the same |
| Land | NWS street-flood reports (`/api/storm-reports`) | reported · not checked (closures and power have no automatic feed) · check failed |

The most serious alert comes first: warning, then watch, then advisory, then statement. "+N more" counts the rest. A stale NWS answer still shows its alerts and says they may have changed. A failed feed never reads as "nothing".

## Changes from the wireframe

- **The button label is "Search sources" / "Buscar fuentes",** placed beside the element name. It was "Search agencies and news" on its own row, but in Spanish that pushed Land 50 px past the first phone screen.
  - The full wording stays as the button's accessible name: "Search agencies and news: Water".
  - The state word ("Reported", "Nothing active"…) is read to screen readers. The visible sentence already says it in words.
- **Readings came later (M4.30).** At this step Water and Fire used NWS alerts only. Tide gauges and satellite detections now raise those lines under [approved rules](9-readings-proposal.md); USGS gauges stay on the map only.

## Measured (offline fakes, 360 × 812 and 1280 × 850)

| Measure | Step 0 | Now |
|---|---|---|
| Taps to all four elements for Doral, 360 px | 9 | **1** |
| Taps to all four elements for Doral, 1280 px | 7 | **1** |
| Taps on a return visit | n/a | **0** |
| Bottom of the summary, 360 px (Spanish, two active alerts) | not on one screen | 765 px (first screen ends at 812) |
| Paid calls to see the summary | 1 Tavily + 1 Claude for one topic | **0** |
| Text below 4.5:1 / sideways scroll | 0 / none (after step 3) | 0 / none |

## Tests

- [test_area_summary.mjs](../../fourforces/test_area_summary.mjs) (6 tests) covers:
  - which layers feed each element
  - the order of concern
  - expired, failed and stale feeds
  - the Start alerts
  - place search
  - memory: only known county:area pairs, and storage errors are ignored
- [test_landing.py](../../fourforces/test_landing.py) (5 tests) checks:
  - one tap shows all four lines on the first 360 px screen, in words, with no Tavily or Claude call
  - the area is remembered, a shared link wins over the memory, and Change forgets it
  - "no place matches"
  - the search button runs only that element's board
  - a failed NWS feed reads as failed
- **Existing tests:**
  - The map test fixture waits for the summary's one feed read before counting requests.
  - The street test counts the summary's single Broward read.
  - The preview-row check measures all its buttons in one frame, because the page may still be smooth-scrolling.
- **One UI fix the tests caught:** on phones the sticky area bar sat above the open Layers panel and blocked its Close button. An open panel now stacks above it.
