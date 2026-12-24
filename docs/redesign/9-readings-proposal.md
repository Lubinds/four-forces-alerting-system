# Tide and satellite readings in "Your area"

**Status: all five decisions approved and built on December 24, 2026 (M4.30).** Proposed December 23.

The Water and Fire lines used NWS alerts only. They now add a reading when an official source says it is high, and never use a reading to say that a place is safe.

## Approved decisions

| # | Question | Decision |
|---|---|---|
| 1 | What counts as high water? | The **NWS flood stage of that tide gauge**: minor, moderate or major. We set no number of our own. |
| 2 | How near must a tide gauge be? | **8 km** from the place's center: 26 of 66 places. |
| 3 | What about USGS canal and river gauges? | **Leave them on the map only.** We found no official flood stage for them. |
| 4 | Which satellite detections count? | **Nominal or high confidence, within 5 km, in the past 24 hours**, worded as heat, not fire. |
| 5 | How old can a tide reading be? | **90 minutes.** After that, the line says there is no recent reading. |

## Water: tide gauges

The [NWS water service](https://water.noaa.gov/about/api) (free, no key) publishes flood stages and a current category for 10 tide gauges in the two counties. All 10 use the same stages, in feet above the average daily highest tide (MHHW):

| Action | Minor flooding | Moderate | Major |
|---|---|---|---|
| 1.0 | 1.3 | 1.7 | 2.5 |

NOAA's own station records give the same minor stage for Virginia Key and South Port Everglades, the two stations already on our map. On December 23 at about 11:35 PM all 10 gauges read "no flooding", 30 to 55 minutes old.

| Reading | Water line (English) | Spanish | State |
|---|---|---|---|
| Minor or above | Tide at minor flood stage · Haulover, 4 km | Marea en nivel de inundación menor · Haulover, a 4 km | Reported |
| Action stage | Tide close to flood stage · Haulover, 4 km | Marea cerca del nivel de inundación · Haulover, a 4 km | Reported |
| Below | No active NWS alerts · tide below flood stage at Haulover, 4 km | Sin alertas vigentes del NWS · marea por debajo del nivel de inundación en Haulover, a 4 km | Nothing active, "not proof of safety" |
| Old or missing | No active NWS alerts · no recent tide reading | Sin alertas vigentes del NWS · sin lectura reciente de marea | Nothing active |
| No gauge within 8 km | Unchanged | Unchanged | Unchanged |

**Why 8 km.** A tide gauge describes the coast, not rain flooding inland.

| Limit | Places covered | Effect |
|---|---|---|
| 5 km | 15 | Leaves out Miami, Miami Beach and Aventura |
| **8 km** | **26** | Adds those, and reaches inland as far as Lauderdale Lakes (7.5 km) |
| 10 km | 35 | Adds inland places such as Plantation and Lauderhill |

Doral (22 km), Kendall (17 km), Hialeah (16 km) and Homestead (43 km) get no tide reading at any of these limits.

**Checked against 30 days of NWS data (November 24 to December 24, 2026).** Most gauges publish once an hour, so a reading is typically 20 to 50 minutes old. The 90-minute limit hides one 0.6% of the time or less (5% at Middle River). Each gauge reached action stage on 3 to 9 days and minor flood stage on 2 to 7 days.

**Why not USGS.** A gauge height is measured from that gauge's own zero, so it cannot be compared between gauges or called high without a flood stage. The one USGS gauge the NWS service lists here (Tamiami Canal near Coral Gables) has its category marked "not defined".

## Fire: satellite detections

The app already collects NASA FIRMS detections. They mark hot spots about 375 m wide, which may be a controlled burn or an industrial site.

- **Shown:** "Satellite heat detection 3 km away, 2:10 PM · not a confirmed fire" / "Detección satelital de calor a 3 km, 2:10 p.m. · no es un incendio confirmado". State: Reported.
- **No detection, no key, or a failed check:** the line does not mention satellites. Clouds and the time between passes hide fires, so "none detected" would sound safer than it is.
- **Low confidence:** map only.

**The 24 hours and 5 km are our judgment, not a NASA rule.** NASA's FAQ refused automated access, so we could not check its advice on confidence levels. Before release we counted how often the rule fires on past days, to drop sites that trigger it constantly.

**Result (August 27 to December 24, 2026):** 124 of the 151 detections in the two-county search area came from one spot in north Broward, on 70 different days, all within 0.68 km of it. Without a filter, Coconut Creek, Deerfield Beach and Pompano Beach would have read "Reported" on more than half of all days.

**What it is:** almost certainly the landfill gas flares at Monarch Hill Landfill (2700 Wiles Road). The [operator's fact sheet](https://www.wmsolutions.com/pdf/factsheet/MonarchHill.pdf) says the site burns its gas in an enclosed flare system, and aerial photos show three tall round stacks at 26.2803, -80.1539, about 90 m from the average detection. We have not confirmed the stacks with the operator or its air permit. The site's two power plants are 0.9 and 1.5 km away, too far to match.

**Filter:** the Fire line ignores detections within 0.75 km of the flares (`STEADY_HEAT` in `web/area-readings.mjs`). They stay on the map. **The trade-off:** a real fire inside that circle, which includes part of the landfill, would not raise the Fire line. An NWS alert still would.

**Everywhere else** the rule would have fired on 3 days in those 120: November 6 (Doral, Medley, Hialeah Gardens), November 9 (Fort Lauderdale, Wilton Manors, Lazy Lake) and November 22 (Dania Beach). Recount before the spring dry season.

## Rules that protect residents

1. A reading can raise a line to Reported. It can never lower one: an active NWS alert always comes first.
2. If the NWS alert check fails, a normal tide does not hide it. The line still says the status is unknown.
3. The word "normal" is never used, and every reading names its gauge, distance and time.
4. A slow or failed reading never delays the alerts (same as M4.27).

## Known data problems

- NWS places the Virginia Key gauge about 4.5 km east of NOAA's own position. We use NOAA's, which the map already uses.
- NWS lists the Deerfield Beach gauge under Brevard County. We use our own fixed list of gauges.
- Distance is measured from each place's center, so an edge of a large city such as Miami can be much farther from the gauge.

## Where it lives

- Server: `tide_gauges.py`, `tide_gauge_feed.py`, `GET /api/tide-gauges`.
- Browser: `web/area-readings.mjs` (distance, age and filters), `web/area-summary.mjs` (wording).
- Tests: `test_tide_gauges.py`, `test_area_readings.mjs`, `test_landing.py`.
