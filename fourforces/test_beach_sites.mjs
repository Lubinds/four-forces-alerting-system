import assert from "node:assert/strict";
import test from "node:test";

import { beachStatus, combineBeachSites } from "./web/beach-sites.mjs";

const site = (id, url = `https://www.floridahealth.gov/beach-detail/?id=${id}`) => ({ id, name: id, lat: 26, lon: -80.1, url });

test("beach sites merge both counties and keep only Department of Health links", () => {
  const both = combineBeachSites({
    "miami-dade": { status: "ok", sites: [site("a"), site("x", "https://example.com/x")] },
    broward: { status: "stale", sites: [site("b")] },
  });
  assert.deepEqual(both.sites.map((s) => s.id), ["a", "b"]);
  assert.equal(both.status, "ok");
  assert.equal(beachStatus({ status: "ok", data: both }, "en"), "2 sampling sites · open a pin for its latest results");
});

test("one missing county is partial, none is unavailable", () => {
  const one = combineBeachSites({ "miami-dade": { status: "ok", sites: [site("a")] }, broward: null });
  assert.equal(one.status, "partial");
  assert.match(beachStatus({ status: "ok", data: one }, "es"), /^1 puntos de muestreo · un condado/);
  assert.equal(combineBeachSites({ "miami-dade": null, broward: null }), null);
  assert.equal(beachStatus({ status: "unavailable", data: null }, "en"), "Sampling sites are unavailable right now.");
});
