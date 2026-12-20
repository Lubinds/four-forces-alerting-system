import assert from "node:assert/strict";
import test from "node:test";
import { usgsReadingState, usgsStatus } from "./web/usgs-water.mjs";

const now = Date.now();
const reading = (age = 0) => ({ parameterCode: "00065", units: "ft", reference: "local_gage_zero",
  value: 2.64, observedAt: new Date(now - age).toISOString(), status: "ok" });

test("USGS observation age never depends on a fresh retrieval timestamp", () => {
  assert.equal(usgsReadingState(reading(), now), "ok");
  assert.equal(usgsReadingState(reading(3 * 3600000), now), "stale");
  assert.equal(usgsReadingState(reading(25 * 3600000), now), "unavailable");
  assert.equal(usgsReadingState(reading(-6 * 60000), now), "unavailable");
  assert.equal(usgsReadingState({ ...reading(), status: "stale" }, now), "stale");
});

test("USGS does not mix gage reference with NOAA datum or flow units", () => {
  for (const change of [{ value: NaN }, { value: null }, { units: "m" }, { reference: "MLLW" }, { observedAt: "bad" }]) {
    assert.equal(usgsReadingState({ ...reading(), ...change }, now), "unavailable");
  }
  assert.equal(usgsReadingState({ ...reading(), parameterCode: "00060", value: -15.2, units: "ft^3/s", reference: "discharge" }, now), "ok");
});

test("USGS reports unavailable county coverage and quota states in both languages", () => {
  const data = { counties: { "miami-dade": { status: "ok", stations: [{ readings: [reading()] }] },
    broward: { status: "unavailable", stations: [], rateLimited: true } } };
  assert.match(usgsStatus(data, "en"), /Miami-Dade: recent readings.*Broward: unavailable.*request limit/);
  assert.match(usgsStatus(data, "es"), /Miami-Dade: lecturas recientes.*Broward: no disponible.*límite/);
  data.counties["miami-dade"].stations[0].readings[0] = reading(3 * 3600000);
  assert.match(usgsStatus(data, "en"), /Miami-Dade: outdated/);
});
