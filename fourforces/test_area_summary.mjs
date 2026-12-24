import assert from "node:assert/strict";
import test from "node:test";

import {
  AREA_KEY, elementLines, filterPlaces, officialAlerts, placeList, readRemembered, remember,
} from "./web/area-summary.mjs";

const NOW = Date.parse("2026-12-23T15:00:00Z");
const later = (hours) => new Date(NOW + hours * 3600000).toISOString();
const notice = (layer, event, hours = 5) => ({ id: `${layer}-${event}`, layer, event, endsAt: later(hours), expiresAt: later(hours),
  url: "https://api.weather.gov/alerts/x" });
const config = { counties: {
  "miami-dade": { name: "Miami-Dade County", areas: [{ id: "hialeah", name: "Hialeah" }, { id: "doral", name: "Doral" }] },
  broward: { name: "Broward County", areas: [{ id: "dania_beach", name: "Dania Beach" }, { id: "fort_lauderdale", name: "Fort Lauderdale" }] },
} };

test("each element line comes from its own NWS layers, most serious alert first", () => {
  const warnings = { status: "ok", notices: [
    notice("flood", "Flood Advisory", 2), notice("flood", "Flood Warning", 9), notice("storms", "Tropical Storm Watch"),
  ] };
  const lines = elementLines({ warnings, streets: { status: "ok", reports: [] }, countyName: "Miami-Dade County", lang: "en", now: NOW });
  assert.deepEqual(lines.map((line) => [line.force, line.state]),
    [["air", "reported"], ["water", "reported"], ["fire", "none"], ["land", "unchecked"]]);
  assert.match(lines[1].text, /^Flood Warning · until .* · \+1 more$/);
  assert.match(lines[2].detail, /not proof of safety/);
  assert.match(lines[3].text, /no automatic feed/);
});

test("expired notices do not count, and a failed or missing feed reads as failed, never as nothing", () => {
  const expired = { status: "ok", notices: [notice("heat", "Heat Advisory", -1)] };
  assert.equal(elementLines({ warnings: expired, streets: null, countyName: "X", lang: "en", now: NOW })[2].state, "none");
  const failed = elementLines({ warnings: { status: "unavailable", notices: [] }, streets: null, countyName: "X", lang: "es", now: NOW });
  assert.deepEqual(failed.map((line) => line.state), ["failed", "failed", "failed", "failed"]);
  assert.match(failed[0].text, /estado desconocido/);
});

test("a stale NWS answer still shows its alerts and says they may have changed", () => {
  const lines = elementLines({ warnings: { status: "stale", notices: [notice("smoke", "Air Quality Alert")] },
    streets: { status: "ok", reports: [{}, {}] }, countyName: "Broward County", lang: "en", now: NOW });
  assert.equal(lines[0].state, "reported");
  assert.match(lines[0].detail, /may have changed/);
  assert.equal(lines[3].state, "reported");
  assert.match(lines[3].text, /^2 NWS street-flood report\(s\) in Broward County$/);
});

test("the start view lists each county's top alert or says none is active", () => {
  const rows = officialAlerts({ "miami-dade": { status: "ok", notices: [notice("storms", "Tropical Storm Warning")] },
    broward: { status: "ok", notices: [] } }, { "miami-dade": "Miami-Dade", broward: "Broward" }, "en", NOW);
  assert.deepEqual(rows.map((row) => row.state), ["reported", "none"]);
  assert.match(rows[0].text, /^Tropical Storm Warning · Miami-Dade · until /);
  assert.equal(rows[1].text, "Broward: none active");
  assert.equal(officialAlerts({ broward: null }, { broward: "Broward" }, "es", NOW)[0].state, "failed");
});

test("places are listed by county and alphabetically, and search ignores case and accents", () => {
  const places = placeList(config);
  assert.deepEqual(places.map((place) => place.id), ["doral", "hialeah", "dania_beach", "fort_lauderdale"]);
  assert.deepEqual(filterPlaces(places, "DOR").map((place) => place.id), ["doral"]);
  assert.deepEqual(filterPlaces(places, "d").map((place) => place.id), ["doral", "dania_beach", "fort_lauderdale"]);
  assert.deepEqual(filterPlaces([{ name: "Medley" }, { name: "Coral Gables" }], "médley").map((p) => p.name), ["Medley"]);
  assert.equal(filterPlaces(places, "  ").length, 4);
  assert.equal(places[0].countyName, "Miami-Dade");  // Short names read the same in both languages.
});

test("only a known county:area pair is remembered, and storage errors are ignored", () => {
  const store = new Map();
  const storage = { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v), removeItem: (k) => store.delete(k) };
  remember(storage, "broward", "fort_lauderdale");
  assert.equal(store.get(AREA_KEY), "broward:fort_lauderdale");
  assert.deepEqual(readRemembered(storage, config), { county: "broward", id: "fort_lauderdale" });
  store.set(AREA_KEY, "broward:doral");
  assert.equal(readRemembered(storage, config), null);
  remember(storage, "broward", "");
  assert.equal(store.has(AREA_KEY), false);
  const broken = { getItem() { throw new Error("blocked"); }, setItem() { throw new Error("blocked"); } };
  assert.equal(readRemembered(broken, config), null);
  remember(broken, "broward", "x");
});

test("each feed fills its own lines; a feed still loading never reads as clear or failed", () => {
  const ok = { status: "ok", notices: [notice("smoke", "Air Quality Alert")] };
  const states = (feeds, lang = "en") => elementLines({ ...feeds, countyName: "X", lang, now: NOW }).map((line) => line.state);
  assert.deepEqual(states({}), ["loading", "loading", "loading", "loading"]);
  assert.deepEqual(states({ warnings: ok }), ["reported", "none", "none", "loading"]);
  assert.deepEqual(states({ streets: { status: "ok", reports: [] } }), ["loading", "loading", "loading", "unchecked"]);
  assert.deepEqual(states({ warnings: null, streets: null }), ["failed", "failed", "failed", "failed"]);
});
