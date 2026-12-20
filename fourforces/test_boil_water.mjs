import assert from "node:assert/strict";
import test from "node:test";

import { boilPlaces, boilStatus, mergeBoilPlaces } from "./web/boil-water.mjs";

const place = (id, findings) => ({ id, name: id, lat: 25.8, lon: -80.3, findings });

test("boil-water places come from a board or a single boil-water brief only", () => {
  assert.deepEqual(boilPlaces({ briefs: { boil_water: { places: [place("doral", ["a"])] } } }).map((p) => p.id), ["doral"]);
  assert.deepEqual(boilPlaces({ topic: "boil_water", places: [] }), []);
  assert.equal(boilPlaces({ topic: "heat", places: [place("x", [])] }), null);
  assert.equal(boilPlaces({ briefs: { heat: {} } }), null);
});

test("merging county answers keeps each place once with every finding", () => {
  const merged = mergeBoilPlaces([
    { topic: "boil_water", places: [place("doral", ["a"])] },
    { topic: "boil_water", places: [place("doral", ["a", "b"]), place("medley", ["c"])] },
  ]);
  assert.deepEqual(merged.map((p) => [p.id, p.findings]), [["doral", ["a", "b"]], ["medley", ["c"]]]);
  assert.equal(mergeBoilPlaces([{ topic: "heat" }]), null);
  assert.equal(boilStatus(null, "en"), "Places appear after the Water results load.");
  assert.equal(boilStatus([], "es"), "Ningún hallazgo de agua hervida nombra una ciudad o vecindario.");
  assert.equal(boilStatus(merged, "en"), "2 places named in findings · approximate");
});
