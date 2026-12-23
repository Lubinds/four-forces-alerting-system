# Front-end baseline (redesign step 0)

Today's interface, captured on December 23, 2026 before any redesign work, from commit `9fb98e4`.
Everything ran offline with the browser tests' fakes (sample case A1, a tropical storm warning).

To capture again, after the redesign, into another folder:

```bash
FF_BASELINE_DIR=docs/redesign/after uv run --locked --group browser pytest -q fourforces/test_ui_baseline.py
```

## Files

- `{width}-{lang}-{scheme}-open.png`: the page as first opened, with no area chosen.
- `{width}-{lang}-{scheme}-brief.png`: after tapping Doral, then **Get brief**.
- `{width}-{lang}-{scheme}.json`: measurements for both screens.
- `taps-360.json`, `taps-1280.json`: the taps for each top task, step by step.

There are 24 screenshots: 3 widths (360, 768, 1280 px) × EN/ES × light/dark × 2 screens.

## Taps for the top tasks (starting from a fresh page, in Doral)

| Task | 1280 px | 360 px | Path at 360 px |
|---|---|---|---|
| Any brief for my area | 2 | **4** | Zoom in, zoom in, Doral dot, Get brief (gives road closures, the default topic) |
| "Is anything happening near me?" (all four elements) | 7 | **9** | Zoom ×2, Doral dot, Layers, More, then Air, Water, Fire and Land one at a time |
| "What about flooding?" | 4 | **6** | Zoom ×2, Doral dot, Layers, More, Flooding chip |
| "Where do I check live?" (first source link) | 3 | **5** | The brief path, then the link, which starts below the fold (y ≈ 1,400 px on an 812–850 px screen) |

Target for the redesign: **≤ 2 taps** to an answer for your area, at every width.

## Measurements (the same at 360, 768 and 1280 px)

| Measure | First open | After a brief |
|---|---|---|
| Sideways scroll | None | None |
| Page height | 886 px (360) · 1,024 (768) · 1,119 (1280) | 1,993–2,013 (360) · 1,756–1,776 (768) · 1,875 (1280) |
| Tap targets under 44 px | 73 of 75 | 12 of 57–71 |
| Tap targets under 24 px (WCAG AA minimum) | 69 | 6–7 |
| Lowest text contrast, light | 4.13 (Get brief, white on blue) | 4.13 (the "i" status dot) |
| Lowest text contrast, dark | 2.46 (map +/− and the map credits) | 2.46 (same) |
| Text below 4.5:1, light / dark | 1 / 5 | 2 / 6 |

## What the numbers point at

1. **The map is the only way to choose your area, and its dots are 12 px.** At 360 px, Doral sits under Virginia Gardens and can't be tapped until you zoom in twice. Of the 75 tap targets on first open, 69 are smaller than 24 px, nearly all of them area dots.
2. **No single "near me" answer.** Seeing all four elements takes one board per element: 7 taps on desktop, 9 on a phone. **Get brief** gives one topic, road closures, without asking which.
3. **The answer is far down on a phone.** After a brief the page is about 2,000 px tall at 360 px. The flood legend and the search steps come before the findings, and the first source link starts at about y = 1,400.
4. **Contrast:**
   - In dark mode the map's +/− buttons and the Leaflet/OpenStreetMap credits measure 2.46:1.
   - **Get brief** measures 4.13:1 in light mode and 3.43:1 in dark mode.
   - The "i" status dot measures 4.13:1.
   All of these are below AA's 4.5:1 for normal text.
5. **Small targets that aren't map dots:**
   - Español/English: 30 px tall
   - Map zoom: 30 px
   - Show whole county: 30 px
   - The legend title: 23 px
   - Source chips (S1): 20 px
   - The "View on Google Maps" link: 15 px
   - The "Check directly" links: 18 px

Notes on how this was measured:
- Contrast is measured against each text's first opaque background, so text drawn over map tiles is left out; the tiles don't load offline.
- Targets count every visible button, link, form field, summary and map dot.
