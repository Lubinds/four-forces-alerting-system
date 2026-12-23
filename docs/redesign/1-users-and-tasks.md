# Redesign step 1: users and top tasks

Sources: the resident question in [RESEARCH_PRD.md](../../RESEARCH_PRD.md), the rules in [RESEARCH_SDD.md](../../RESEARCH_SDD.md), and the [baseline](baseline/README.md) measured on December 23, 2026.

## Who opens it

**The main user is a resident on a phone, in a hurry, during or just after bad weather.**
- They live in or commute through one area of Miami-Dade or Broward. Doral is the running example.
- They often read Spanish first. The page opens in Spanish unless the link says `lang=en`.
- They use one hand, may have a weak signal, and may have little battery.
- They want to know whether to act, then where to confirm. They don't want to learn the app.
- They come back to the same area again and again.

**Second, a commuter or a helper at a desk.** This could be a family member, a community volunteer or a reporter. They check a place that isn't their own, compare elements and open the sources. They read more, but they still start with "what is going on there?"

What we must never imply (rules R6 and "What a blank map means"):
- FourForces summarizes public sources. It is not an alert.
- A blank map or "nothing found" never means safe.
- "Unknown" and "search failed" stay visible and look different from "nothing reported".

## The three top tasks

| # | The resident asks | A good answer contains | Taps today (360 px / 1280 px) | Target |
|---|---|---|---|---|
| 1 | **"Is anything happening near me?"** | One line per element (Air, Water, Fire, Land): reported, nothing found, unknown or failed, each with the time it was checked. The most serious item comes first. | 9 / 7 for all four elements. 4 / 2 for one topic, chosen for you. | **≤ 2 taps** the first time (choose area, then see it). **0 taps** on a return visit, with the area remembered. |
| 2 | **"What about X?"** (flooding, smoke, road closures…) | That topic for my area: what was reported, its scope ("county-wide" versus "here"), when it applies ("today", "until Fri 8 p.m."), and what is unknown. | 6 / 4 | **1 tap** from task 1's screen: tap the element or topic line. |
| 3 | **"Where do I check live?"** | The official source named first (NWS, the county, FL511), then the link, without scrolling past the search steps or the legend. | 5 / 3. The first link starts at y ≈ 1,400 px on a phone. | **1 tap** from task 2's screen, with the link visible without scrolling at 360 × 812. |

## How we'll know each task works

| Task | Measure | Today | Target |
|---|---|---|---|
| All | Taps from a fresh page (`taps-*.json`) | see above | numbers above |
| 1 | Can you choose your area without the map? | No. The map dots are 12 px, and Doral is covered at 360 px. | Yes: a list or search of areas, with targets ≥ 44 px. The map stays for people who want it. |
| 1 | Status of all four elements on one screen at 360 × 812 | No | Yes, above the fold |
| 2 | Page height before the first finding at 360 px | About 1,300 px (legend and search steps come first) | ≤ 812 px: the first finding is on the first screen |
| 3 | Source link top at 360 × 812 | y ≈ 1,400 | ≤ 812 |
| All | Text contrast below 4.5:1 (light / dark) | 2 / 6 | 0 / 0 |
| All | Tap targets under 24 px, map dots aside | 6–7 | 0 |

## What this means for the wireframes (step 2)

1. **Area first, without the map.** An area picker that stays at the top, with a short searchable list of the 35 Miami-Dade areas and 31 Broward municipalities. It remembers the last area on this device and keeps no other data.
   - **Open question:** "use my location" would need the browser's permission and nothing stored. Decide in step 2 whether it's worth it.
2. **Summary before detail.** The landing view is the four-element summary for the chosen area. Briefs, the board and the map are one tap down. **Get brief** with a hidden default topic goes away.
3. **Detail in reading order:** finding → scope and time → what we don't know → official link. The search steps and the flood legend fold away after use.
4. **The map supports the answer instead of being the way in.** It shows the chosen area and its layers, and Layers keeps its current behavior.
5. **Cost stays the same.** The summary must reuse the existing board searches and the cache. M4.14's guard ([test_layer_cost.py](../../fourforces/test_layer_cost.py)) must still pass. That means no extra Tavily or Claude calls per element after the first visit, and no paid sources.
6. **Outside this redesign:**
   - Power outage stays text-only.
   - No push alerts or route advice (PRD scope).
   - No immigration topics; that is a separate item.
