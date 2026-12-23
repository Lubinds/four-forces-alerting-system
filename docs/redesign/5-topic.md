# Redesign step 5: Topic view, states and desktop layout

This step builds the **Topic** view from the [approved structure](2-structure.md) and applies D5 (no Get brief).

## What changed

- **The answer comes before the map.** The search steps and the result now sit right after the controls, above the map. Before, they were below it.
- **Topic bar.** Above a board, the bar names the place and the element ("Doral · Water"). Under it is one row of topic chips that scrolls sideways, starting with "All Water". A chip narrows the board already loaded, with no new search. Choosing one topic shows its full section (findings, what we don't know, sources, check directly) without the grid of summary cards above it.
- **Get brief is gone (D5).** It shows only in the demo (`?demo=1`). The ways to search are now:
  - **Search sources** on each line of the area summary
  - the topic chips
  - the element tiles in Layers
  - shared links with `run=brief` or `run=board`, which still work
- **States.**
  - Loading: grey lines hold the answer's place, so nothing jumps when the answer arrives. They are hidden from screen readers, and the steps above stay announced.
  - Done: a one-topic brief folds its steps into **How we searched** / **Cómo buscamos**, which reopens on a tap.
  - No match and failed searches: these already said "status unknown" in words and kept that.
- **Desktop (≥ 1024 px): two columns.** The answer is on the left (at most 560 px wide). The map is on the right and stays in view while you scroll. Only the legend and lists under the map scroll inside that column; the map itself does not.
  - A test caught why that matters. When the whole column scrolled, pressing on a partly hidden map made the browser scroll it into view between mouse-down and mouse-up, so a click on a flood outline never opened its popup.

## Measured (offline fakes)

| Task | Step 0 (360 / 1280) | Step 5 (360 / 1280) |
|---|---|---|
| All four elements for Doral | 9 / 7 taps | **1 / 1** (step 4) |
| "What about flooding?" | 6 / 4 taps | **3 / 3**: Doral, Water Search sources, the flooding chip |
| Flooding answer on the first screen | no | **yes**: top at 466 / 390 px |
| "Where do I check live?" | 5 / 3 taps, link off the phone's first screen | **4 / 4**, first source link at 776 of 812 / 659 of 850 px |
| Text below 4.5:1, sideways scroll (24 screens) | some / none | **0 / 0** |

- **The one-tap brief is gone.** Get brief gave a single topic in 2 taps on desktop, but that topic was whatever the dropdown held (road closures by default). The new path takes one more tap and asks which element.
- **Screenshots** for 360 px Spanish dark and 1280 px English light, after a search, and the tap paths are in [step5/](step5/).

## Tests

- New: [test_topic_view.py](../../fourforces/test_topic_view.py), 6 tests:
  - the Topic bar and chips narrow the board with no new Tavily or Claude call
  - steps fold into How we searched
  - the placeholder shows while a search runs and is replaced
  - no-match and failed searches say "status unknown"
  - desktop has two columns, the map stays in view, the page doesn't scroll sideways, and pressing on the map never moves it
- Changed:
  - The baseline capture, contrast check and tap counts go through the area list and Search sources once Get brief is hidden. Run against the step 0 page, the same code still clicks Get brief.
  - The Get brief tests in the map files now start their searches from links or Search sources.
  - The 16:9 map check applies below 1024 px only.
  - The flood-popup test clicks a point that is really on the outline.

## Not done here

- Wording review (step 6) and accessibility pass (step 7). The topic chips still use the old topic names, such as "Boil water".
- The user guide still describes Get brief; that is step 8.
