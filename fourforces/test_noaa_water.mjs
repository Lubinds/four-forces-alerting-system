import assert from "node:assert/strict";
import test from "node:test";
import { observationState, noaaStatus, predictionView } from "./web/noaa-water.mjs";

const now = Date.now();
const station = (county, age = 0, status = "ok") => ({ county, status, observation: {
  value: 0.286, units: "m", datum: "MLLW", observedAt: new Date(now - age).toISOString(),
} });

test("NOAA measurement ages even without a backend refresh, and never implies street depth", () => {
  const row = station("miami-dade");
  assert.equal(observationState(row, now), "ok");
  assert.equal(observationState(row, now + 31 * 60000), "stale");
  assert.equal(observationState(row, now + 121 * 60000), "unavailable");
  assert.equal(observationState(station("broward", 0, "stale"), now), "stale");
});

test("NOAA rejects future, non-finite and mismatched reference values in the display", () => {
  const row = station("miami-dade", -6 * 60000);
  assert.equal(observationState(row, now), "unavailable");
  for (const change of [{ value: NaN }, { units: "ft" }, { datum: "NAVD" }, { observedAt: "bad" }]) {
    assert.equal(observationState({ ...row, observation: { ...station("miami-dade").observation, ...change } }, now), "unavailable");
  }
});

test("NOAA distinguishes missing coverage per county in both languages", () => {
  const data = { stations: [station("miami-dade")] };
  assert.match(noaaStatus(data, "en"), /Miami-Dade: recent observation.*Broward: unavailable/);
  assert.match(noaaStatus(data, "es"), /Miami-Dade: observación reciente.*Broward: no disponible/);
  assert.equal(observationState({ status: "empty" }), "empty");
  assert.equal(observationState({ status: "unavailable" }), "unavailable");
});

const tides = () => ({ stationId: "8723214", status: "ok", units: "m", datum: "MLLW",
  retrievedAt: new Date(now).toISOString(), startsAt: new Date(now).toISOString(), validThrough: new Date(now + 86400000).toISOString(),
  events: [{ at: new Date(now + 3600000).toISOString(), value: 0.626, type: "high" },
    { at: new Date(now + 7 * 3600000).toISOString(), value: -0.043, type: "low" }],
});

test("tide predictions expire by event time and retain their own freshness", () => {
  assert.equal(predictionView(undefined, now).status, "loading");
  assert.equal(predictionView(null, now).status, "unavailable");
  assert.equal(predictionView(tides(), now).events.length, 2);
  assert.equal(predictionView(tides(), now + 2 * 3600000).events.length, 1);
  assert.equal(predictionView(tides(), now + 2 * 3600000).status, "stale");
  assert.equal(predictionView(tides(), now + 7 * 3600000).status, "unavailable");
  assert.equal(predictionView({ ...tides(), events: [] }, now).status, "empty");
});

test("tide display rejects incompatible references, malformed events and mismatched stations", () => {
  for (const change of [{ units: "ft" }, { datum: "NAVD" }, { retrievedAt: "bad" },
    { validThrough: new Date(now - 1).toISOString() }, { events: [{ at: "bad", value: 1, type: "high" }] }]) {
    assert.equal(predictionView({ ...tides(), ...change }, now).status, "unavailable");
  }
  assert.equal(predictionView(tides(), now, "8722956").status, "unavailable");
  assert.equal(predictionView({ ...tides(), refreshFailed: true }, now).status, "stale");
});
