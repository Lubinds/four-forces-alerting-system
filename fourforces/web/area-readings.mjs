// Tide and satellite readings near a place, for the Water and Fire lines (docs/redesign/9-readings-proposal.md).
// A reading can only add a concern. It never says a place is safe, and never stands in for a failed alert check.

export const TIDE_KM = 8;
export const TIDE_MS = 90 * 60000;
export const HEAT_KM = 5;
const LEVELS = ["no_flooding", "action", "minor", "moderate", "major"];

// Steady heat sources, not wildfires: the landfill gas flares at Monarch Hill, north Broward. From August 27 to
// December 24, 2026 they were detected on 70 days, always within 0.68 km. They stay on the map.
export const STEADY_HEAT = [{ lat: 26.2803, lon: -80.1539, km: 0.75 }];

export function distanceKm(a, b) {
  const rad = Math.PI / 180;
  const h = Math.sin((b.lat - a.lat) * rad / 2) ** 2
    + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin((b.lon - a.lon) * rad / 2) ** 2;
  return 2 * 6371.0088 * Math.asin(Math.sqrt(h));
}

/**
 * tides: the /api/tide-gauges answer, null if it could not be read, undefined while it loads.
 * Returns null when there is nothing to say, {level: "unknown"} when no gauge in range has a recent reading,
 * or {level, name, km, observedAt}: the highest level in range, then the nearest gauge.
 */
export function nearbyTide(place, tides, now = Date.now()) {
  if (!place || !tides) return null;
  const near = tides.gauges.map((gauge) => ({ ...gauge, km: distanceKm(place, gauge) })).filter((gauge) => gauge.km <= TIDE_KM);
  if (!near.length) return null;
  const recent = near.filter(({ reading }) => reading && LEVELS.includes(reading.category)
    && now - Date.parse(reading.observedAt) <= TIDE_MS);
  if (!recent.length) return { level: "unknown" };
  recent.sort((a, b) => LEVELS.indexOf(b.reading.category) - LEVELS.indexOf(a.reading.category) || a.km - b.km);
  const [{ name, km, reading }] = recent;
  return { level: reading.category, name, km, observedAt: reading.observedAt };
}

/** The nearest nominal or high confidence detection of the past 24 hours, or null. */
export function nearbyHeat(place, detections, now = Date.now()) {
  if (!place || !detections) return null;
  const near = detections
    .filter((row) => ["nominal", "high"].includes(row.confidence) && Date.parse(row.expiresAt) > now
      && !STEADY_HEAT.some((site) => distanceKm(site, row) <= site.km))
    .map((row) => ({ km: distanceKm(place, row), observedAt: row.observedAt }))
    .filter((row) => row.km <= HEAT_KM)
    .sort((a, b) => a.km - b.km);
  return near[0] ?? null;
}
