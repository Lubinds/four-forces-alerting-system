# Redesign step 8: before and after

The front-end redesign (steps 0–8) is complete. This page compares the page from [step 0](baseline/README.md) with the page after step 7. Both were captured the same way: offline fakes, 3 widths × EN/ES × light/dark × 2 screens.

- Before: [baseline/](baseline/)
- After: [after/](after/)

To capture again:

```bash
FF_BASELINE_DIR=docs/redesign/after uv run --locked --group browser pytest -q fourforces/test_ui_baseline.py fourforces/test_ui_contrast.py
```

## What a resident does now

1. **Open the page.** It shows active NWS alerts for both counties and asks **Where are you?**
2. **Pick a place** from the list or search for it (66 places, 48 px rows), or tap a map dot. One line each for Air, Water, Fire and Land comes from free official feeds, with no paid search. The place is remembered on this device.
3. **Search sources** on a line searches that element. The **Topic bar** ("Doral · Water") and its chips narrow the answer with no new search.

The structure is in [2-structure.md](2-structure.md); the decisions approved there were D1–D5.

## Taps for the top tasks (from a fresh page, Doral)

| Task | Before, 360 / 1280 px | After, 360 / 1280 px |
|---|---|---|
| "Is anything happening near me?" (all four elements) | 9 / 7, one paid board at a time | **1 / 1**, free feeds, summary ends at 765 of 812 / 641 of 850 px |
| Return visit | not remembered | **0** |
| "What about flooding?" | 6 / 4 | **3 / 3**, answer top at 466 / 390 px |
| "Where do I check live?" (first source link) | 5 / 3, link at y ≈ 1,400 on a phone | **4 / 4**, link at 803 of 812 / 686 of 850 px, on the first screen |
| Any one-topic brief | 4 / 2 (road closures, whatever the dropdown held) | removed (D5); 3 taps to the topic you choose |

The capture still records the old element-by-element path for "all four elements" (9 / 7 taps) so the two runs stay comparable. The summary answers that task in 1 tap.

## Measurements

| Measure | Before | After |
|---|---|---|
| Text below 4.5:1, across 24 screens | light 1–2, dark 5–6 per screen (lowest 2.46) | **0** (lowest 5.27) |
| Sideways scroll | none | none, also at 320 px |
| Tap targets on first open | 75, 69 under 24 px | 141. The 69 under 24 px are map dots; each place also has a 48 px list row |
| Tap targets under 24 px after a search | 6–7 | 4–9 (map dots, plus one long inline source title at 1280 px) |
| Paid calls to see your area | 1 Tavily + 1 Claude for one topic | **0** |
| Desktop layout | one column, map above the answer | answer left (≤ 560 px), map stays in view on the right |
| Keyboard after a search | focus stayed on the button | focus moves to the answer heading, with a short spoken status |

Page height after a search is not comparable. Before, it was one topic (about 2,000 px on a phone). After, it is a whole Water board with every topic (about 7,600 px), opened one section at a time through the chips.

## Step by step

| Step | Doc | Estimate | Actual |
|---|---|---|---|
| 0 Baseline | [baseline/README.md](baseline/README.md) | 15 min | 4 min 40 s |
| 1 Users and tasks | [1-users-and-tasks.md](1-users-and-tasks.md) | 15 min | 30 s |
| 2 Structure and wireframes | [2-structure.md](2-structure.md) | 30 min | 2 min 15 s |
| 3 Visual system | [3-visual-system.md](3-visual-system.md) | 25 min | 5 min 46 s |
| 4 Area landing | [4-landing.md](4-landing.md) | 40 min | 22 min 50 s |
| 5 Topic view and desktop | [5-topic.md](5-topic.md) | 35 min | 26 min 9 s |
| 6 Wording EN/ES | [6-wording.md](6-wording.md) | 20 min | 13 min 21 s |
| 7 Accessibility | [7-accessibility.md](7-accessibility.md) | 25 min | 8 min 4 s |
| 8 Tests, screenshots, docs | this page | 30 min | 7 min 14 s |

## Tests added

- `test_area_summary.mjs`, `test_wording.mjs`: area summary logic and EN/ES string parity.
- `test_landing.py`, `test_topic_view.py`, `test_accessibility.py`, `test_wording.py`: landing, Topic view, states, desktop layout, keyboard and screen-reader status, word list.
- `test_ui_baseline.py`, `test_ui_contrast.py`: screenshots, tap counts and contrast on all 24 screens.

**CI fix in this step:** the NOAA and USGS map tests counted searches while the chip's board was still running. Since step 5, `#result` shows placeholder lines during a search, so "result visible" no longer meant "done". They now wait for the search to finish first. The Topic view placeholder test clicks directly instead of waiting for a result it holds back on purpose.

## Not done

- **A real screen-reader pass** (VoiceOver or TalkBack on a phone).
- **Map dots stay 12 px.** The place list is the large-target alternative.
- **Fire and Water lines:** done in M4.30. Nearby tide gauges and satellite detections can raise them, under [approved rules](9-readings-proposal.md).
- **Topic chip names** are unchanged (for example "Boil water").
