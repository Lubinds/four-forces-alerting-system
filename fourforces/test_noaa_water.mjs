import assert from "node:assert/strict";
import test from "node:test";
import { observationState, noaaStatus } from "./web/noaa-water.mjs";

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
