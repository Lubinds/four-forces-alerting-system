export const COUNTIES = ["miami-dade", "broward"];

export async function countyRequests(path, valid) {
  const entries = await Promise.all(COUNTIES.map(async (county) => {
    try {
      const response = await fetch(`/api/${path}?county=${county}`);
      const data = await response.json();
      return [county, response.ok && valid(data) ? data : null];
    } catch {
      return [county, null];
    }
  }));
  return Object.fromEntries(entries);
}

export function combineWarnings(results) {
  const values = Object.values(results);
  const available = values.filter((data) => data && data.status === "ok");
  const notices = new Map();
  for (const data of values.filter(Boolean)) {
    for (const notice of data.notices) notices.set(notice.id, notice);
  }
  const layers = {};
  for (const id of ["storms", "smoke", "flood", "coastal", "rip", "heat", "wildfire"]) {
    const features = new Map();
    for (const data of available) {
      for (const feature of data.layers[id]?.features ?? []) features.set(feature.id, feature);
    }
    const dates = available.map((data) => data.layers[id]?.updatedAt).filter(Boolean).sort();
    layers[id] = { features: [...features.values()], updatedAt: dates[0] ?? null };
  }
  return {
    status: available.length === values.length ? "ok" : available.length ? "partial" :
      values.some((data) => data?.status === "stale") ? "stale" : "unavailable",
    notices: [...notices.values()], layers,
  };
}

export function combineStreetReports(results) {
  const entries = Object.entries(results).filter(([, data]) => data);
  if (!entries.length) return null;
  const first = entries[0][1];
  const reports = [], unassigned = [];
  const seen = new Set();
  for (const [field, target] of [["reports", reports], ["unassigned", unassigned]]) {
    for (const [county, data] of entries) {
      for (const record of data[field]) {
        const key = (record.sourceIds ?? [record.sourceId]).slice().sort().join("+");
        if (seen.has(key)) continue;
        seen.add(key);
        target.push({ ...record, county: field === "reports" ? county : null });
      }
    }
  }
  const retrieved = entries.map(([, data]) => data.retrievedAt).filter(Boolean).sort();
  return { ...first, reports, unassigned, retrievedAt: retrieved[0] ?? null,
    status: entries.some(([, data]) => data.status === "stale") ? "stale" : "ok",
    locationStatus: entries.length < Object.keys(results).length ||
      entries.some(([, data]) => data.locationStatus !== "ok") ? "partial" : "ok",
    refreshAfterMs: Math.min(...entries.map(([, data]) => data.refreshAfterMs || 60000)),
    agedCount: Math.max(...entries.map(([, data]) => data.agedCount || 0)),
    futureCount: Math.max(...entries.map(([, data]) => data.futureCount || 0)),
  };
}
