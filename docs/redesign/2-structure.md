# Redesign step 2: structure and wireframes

Builds on [step 1](1-users-and-tasks.md). Wireframes: [2-wireframes.html](2-wireframes.html), with renders in [wireframes/](wireframes/).
**Approved on December 23, 2026: all three views and decisions D1–D5, as drawn.**

## Three views instead of one long page

| View | URL | What it answers | Reached by |
|---|---|---|---|
| **Start** | `/` (no area) | "Is anything official active in my counties?" Then "Where are you?" | Opening the app |
| **Your area** | `/?area=doral` | Task 1: one line per element for this area | Choosing an area (1 tap), or opening the app when an area is remembered (0 taps) |
| **Topic** | `/?area=doral&force=water&board_topic=rain_flooding` | Task 2: findings, scope, time, unknowns. Task 3: the official link. | Tapping an element line or a topic chip (1 tap) |

Today's URLs (`force`, `board_topic`, `run=brief`, `demo=1`) keep working and open the matching view. The A13 legacy-link tests must still pass.

## Decisions for you to approve

**D1 · The area summary opens from free official feeds, and paid searches stay one tap away.** *(Recommended.)*
- Today one brief costs 1 Tavily and 1 Claude call. If the summary ran all four boards for each new area, it would cost 12 of each.
- The free feeds the app already serves cover all four elements:

  | Element | Free feeds |
  |---|---|
  | Air | NWS storm and smoke alerts |
  | Water | NWS flood, coastal and rip alerts, plus NOAA and USGS high water |
  | Fire | NWS heat and fire alerts, plus NASA FIRMS |
  | Land | Street-flood reports. Road closures and power outage have no approved automatic feed, so their lines are the official links (FL511, FPL) plus the paid search. |

- Each line says "Official feeds: nothing active" (or what is active). A "Search agencies and news" button on each line runs that element's board, which is the paid search.
- It uses the existing board cache, so M4.14's cost test still applies.
- *Alternative:* load all four boards automatically. That gives richer lines on the first screen, but costs 12 paid calls per new area for each 10-minute cache window.

**D2 · Choose your area from a list, not only the map.**
- A search field with the 35 Miami-Dade areas and 31 Broward municipalities, grouped by county. Typing "dor" shows Doral. Targets are 48 px.
- The map stays one tap away ("Show map"). Its dots get a 44 px tap area, and the area you chose draws on top.

**D3 · Remember the last area on this device** (`localStorage`, the area id only). The next visit opens straight to **Your area**. "Change" sits in the bar at the top.

**D4 · No "use my location" in this redesign.** *(Recommended.)*
- It needs a browser permission prompt, and it fails indoors or with location off.
- The 66 places fit in a short searchable list, and D3 makes later visits 0 taps.
- It can be added later without changing this structure.

**D5 · Get brief goes away.** Its job is done by tapping a topic. A topic line runs that element's board and shows only that topic: the same paid call as today's Layers chip, and never a hidden default topic.

## Reading order inside Topic (tasks 2 and 3)

1. A status line in words with a symbol, never color alone:

   | Symbol | Meaning | Color |
   |---|---|---|
   | ● | Reported | blue |
   | ◐ | Nothing found, not proof of safety | yellow |
   | ✕ | Search failed | red |
   | ○ | Not checked yet | gray |

2. Each finding:
   - a headline
   - a **scope** tag: "Here", "County-wide" or "Nearby"
   - a **time**: "Until Fri 8 p.m." or "Reported today 9:10"
   - the source name, then the **Open official notice** button (44 px)
3. **What we don't know**, always shown, even when it's empty: "Nothing missing".
4. **Check live**: the topic's lookup links (FL511, NWS, county pages) as full-width rows.
5. Folded by default:
   - **How we searched** (today's Tavily → Claude steps and source chips)
   - **Flood map legend** (open whenever the map is open)
   - provider usage

## Layout

- **Phone (< 768 px):** one column. The area bar stays at the top, below the header. The map is a fold-out block under the summary, 240 px tall when open.
- **Tablet (768–1023 px):** one column, 680 px wide, with the map open by default.
- **Desktop (≥ 1024 px):** content column 520 px on the left, with the map filling the right side and staying in view. Layers stays on the map, as today.

## What doesn't change

- Every search, cache, feed and evidence rule (R1–R7).
- Layers' behavior from M4.13–M4.15.
- The two languages.
- "Summary of public sources. Not an official alert" on every view.
- Power outage text-only.
- No paid sources.
