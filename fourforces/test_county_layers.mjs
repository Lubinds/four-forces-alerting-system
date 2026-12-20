import { test } from "node:test";
import assert from "node:assert/strict";
import { combineWarnings, combineStreetReports } from "./web/county-layers.mjs";

const warning = (id, status = "ok") => ({
  status, notices: [{ id }], layers: {
    flood: { updatedAt: "2026-12-19T12:00:00Z", features: [{ id }] },
    coastal: { updatedAt: "2026-12-19T12:00:00Z", features: [] },
  },
});

test("warning snapshots retain both counties and deduplicate shared alerts", () => {
  const both = combineWarnings({ "miami-dade": warning("same"), broward: warning("same") });
  assert.equal(both.status, "ok");
  assert.equal(both.notices.length, 1);
  assert.equal(both.layers.flood.features.length, 1);
  const partial = combineWarnings({ "miami-dade": warning("miami"), broward: null });
  assert.equal(partial.status, "partial");
  assert.equal(partial.layers.flood.features[0].id, "miami");
  const stale = combineWarnings({ "miami-dade": warning("old", "stale"), broward: warning("new") });
  assert.equal(stale.status, "partial");
  assert.deepEqual(stale.layers.flood.features.map((x) => x.id), ["new"]);
});

test("warning snapshots keep the Air and Fire layers", () => {
  const fire = { status: "ok", notices: [{ id: "heat" }], layers: {
    heat: { updatedAt: "2026-12-19T12:00:00Z", features: [{ id: "heat" }] },
    wildfire: { updatedAt: "2026-12-19T12:00:00Z", features: [] },
  } };
  const both = combineWarnings({ "miami-dade": fire, broward: fire });
  assert.deepEqual(Object.keys(both.layers), ["storms", "smoke", "flood", "coastal", "rip", "heat", "wildfire"]);
  assert.equal(both.layers.storms.features.length, 0);
  assert.equal(both.layers.heat.features.length, 1);
  assert.equal(both.layers.wildfire.features.length, 0);
});

test("street records prefer assigned reports over repeated unassigned records", () => {
  const shared = { sourceIds: [7], locationStatus: "located" };
  const first = { status: "ok", locationStatus: "ok", reports: [], unassigned: [shared],
    retrievedAt: "2026-12-19T12:00:00Z", refreshAfterMs: 60000 };
  const second = { ...first, reports: [shared, { sourceIds: [8] }], unassigned: [] };
  const result = combineStreetReports({ "miami-dade": first, broward: second });
  assert.equal(result.reports.length, 2);
  assert.equal(result.reports[0].county, "broward");
  assert.equal(result.unassigned.length, 0);
  assert.equal(combineStreetReports({ "miami-dade": first, broward: null }).locationStatus, "partial");
});
