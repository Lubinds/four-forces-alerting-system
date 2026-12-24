import assert from "node:assert/strict";
import test from "node:test";

import { STEADY_HEAT, distanceKm, nearbyHeat, nearbyTide } from "./web/area-readings.mjs";
import { elementLines } from "./web/area-summary.mjs";

const NOW = Date.parse("2026-12-24T05:00:00Z");
const ago = (minutes) => new Date(NOW - minutes * 60000).toISOString();
const PLACE = { lat: 25.9, lon: -80.12 };
const north = (km) => ({ lat: PLACE.lat + km / 111.195, lon: PLACE.lon });
const gauge = (name, km, category = "no_flooding", minutes = 10) =>
  ({ name, ...north(km), reading: category && { category, observedAt: ago(minutes) } });
const heat = (km, extra = {}) => ({ ...north(km), confidence: "nominal", observedAt: ago(60), expiresAt: ago(-60), ...extra });
const alert = (layer, event) => ({ id: event, layer, event, endsAt: ago(-300), expiresAt: ago(-300), url: "https://api.weather.gov/alerts/x" });
const CLEAR = { status: "ok", notices: [] };

function line(force, { warnings = CLEAR, gauges, detections, lang = "en", place = PLACE } = {}) {
  const lines = elementLines({ warnings, streets: { status: "ok", reports: [] }, place, tides: gauges && { gauges }, detections,
    countyName: "X", lang, now: NOW });
  return lines.find((item) => item.force === force);
}

test("distances are in kilometers", () => {
  assert.ok(Math.abs(distanceKm(PLACE, north(4)) - 4) < 0.01);
});

test("flood stage at a nearby gauge raises Water, with the gauge, distance and time", () => {
  const minor = line("water", { gauges: [gauge("Haulover", 4, "minor")] });
  assert.equal(minor.state, "reported");
  assert.equal(minor.text, "Tide at minor flood stage · Haulover, 4 km");
  assert.match(minor.detail, /^NWS · tide 11:50\sPM · No active NWS alerts$/);
  for (const [level, words] of [["action", /close to flood stage/], ["moderate", /moderate flood/], ["major", /major flood/]]) {
    const raised = line("water", { gauges: [gauge("Haulover", 4, level)] });
    assert.equal(raised.state, "reported");
    assert.match(raised.text, words);
  }
  assert.equal(line("water", { gauges: [gauge("Haulover", 4, "action")], lang: "es" }).text,
    "Marea cerca del nivel de inundación · Haulover, a 4 km");
});

test("below flood stage never reads as safe or normal", () => {
  const low = line("water", { gauges: [gauge("Haulover", 4)] });
  assert.equal(low.state, "none");
  assert.equal(low.text, "No active NWS alerts · tide below flood stage at Haulover, 4 km");
  assert.match(low.detail, /tide 11:50\sPM · not proof of safety$/);
  assert.match(line("water", { gauges: [gauge("Haulover", 0.3)], lang: "es" }).text,
    /marea por debajo del nivel de inundación en Haulover, a menos de 1 km$/);
});

test("only gauges within 8 km and 90 minutes count; the highest one wins, then the nearest", () => {
  assert.equal(nearbyTide(PLACE, { gauges: [gauge("Far", 8.1, "major")] }, NOW), null);
  assert.equal(nearbyTide(PLACE, { gauges: [gauge("Edge", 7.9, "major", 90)] }, NOW).name, "Edge");
  assert.equal(nearbyTide(PLACE, { gauges: [gauge("Near", 1), gauge("High", 6, "minor")] }, NOW).name, "High");
  assert.equal(nearbyTide(PLACE, { gauges: [gauge("B", 3), gauge("A", 2)] }, NOW).name, "A");
  assert.equal(nearbyTide(PLACE, { gauges: [gauge("Old", 1, "no_flooding", 91), gauge("New", 5)] }, NOW).name, "New");
});

test("an old or missing reading is said, and a place without a gauge is unchanged", () => {
  for (const near of [gauge("Old", 2, "minor", 91), gauge("Missing", 2, null)]) {
    const water = line("water", { gauges: [near] });
    assert.deepEqual([water.state, water.text], ["none", "No active NWS alerts · no recent tide reading"]);
  }
  for (const gauges of [undefined, [], [gauge("Far", 20, "major")]]) assert.equal(line("water", { gauges }).text, "No active NWS alerts");
  assert.equal(line("water", { gauges: [gauge("Haulover", 1, "major")], place: null }).text, "No active NWS alerts");
});

test("an active alert keeps its place; a high tide joins it and a low one is left out", () => {
  const warnings = { status: "ok", notices: [alert("flood", "Flood Warning")] };
  const high = line("water", { warnings, gauges: [gauge("Haulover", 4, "major")] });
  assert.match(high.text, /^Flood Warning/);
  assert.match(high.detail, /Tide at major flood stage · Haulover, 4 km/);
  assert.doesNotMatch(line("water", { warnings, gauges: [gauge("Haulover", 4)] }).detail, /tide/i);
});

test("a failed alert check stays unknown under a low tide, and a high tide says both", () => {
  const low = line("water", { warnings: null, gauges: [gauge("Haulover", 4)] });
  assert.equal(low.state, "failed");
  assert.doesNotMatch(low.text + low.detail, /tide/i);
  const high = line("water", { warnings: null, gauges: [gauge("Haulover", 4, "minor")] });
  assert.equal(high.state, "reported");
  assert.match(high.detail, /status unknown/);
});

test("a nearby satellite detection raises Fire as heat, not as a fire", () => {
  const fire = line("fire", { detections: [heat(4.6), heat(3)] });
  assert.equal(fire.state, "reported");
  assert.equal(fire.text, "Satellite heat detection 3 km away");
  assert.match(fire.detail, /^NASA · .*11:00\sPM · not a confirmed fire · No active NWS alerts$/);
  assert.match(line("fire", { detections: [heat(3)], lang: "es" }).detail, /no es un incendio confirmado/);
});

test("far, old, low-confidence and steady heat sources do not raise Fire, and nothing is said about them", () => {
  const ignored = [heat(5.1), heat(1, { expiresAt: ago(0) }), heat(1, { confidence: "low" })];
  for (const detections of [ignored, [], null, undefined]) {
    assert.deepEqual([line("fire", { detections }).state, line("fire", { detections }).text], ["none", "No active NWS alerts"]);
  }
  const [site] = STEADY_HEAT;
  assert.equal(nearbyHeat(site, [heat(0, { lat: site.lat, lon: site.lon })], NOW), null);
  assert.ok(nearbyHeat(site, [heat(0, { lat: site.lat + 0.02, lon: site.lon })], NOW));  // 2.2 km from it still counts.
});

test("readings wait for the alerts: a line still loading stays loading", () => {
  const lines = elementLines({ place: PLACE, tides: { gauges: [gauge("Haulover", 1, "major")] }, detections: [heat(1)],
    countyName: "X", lang: "en", now: NOW });
  assert.deepEqual(lines.map((item) => item.state), ["loading", "loading", "loading", "loading"]);
});
