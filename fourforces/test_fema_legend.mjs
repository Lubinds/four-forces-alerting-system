import assert from "node:assert/strict";
import { test } from "node:test";
import { zoneFamily, zoneLabel, zoneStyle } from "./web/fema-legend.mjs";

test("classifies FEMA codes and preserves the distinction between Zone X subtypes", () => {
  for (const zone of ["A", "AE", "AH", "AO", "A1", "A30", "A99", "AR", "AR/AE", "AR/A1-A30"]) {
    assert.equal(zoneFamily({ zone }), "a", zone);
  }
  for (const zone of ["V", "VE", "V1", "V30"]) assert.equal(zoneFamily({ zone }), "v", zone);
  assert.equal(zoneFamily({ zone: "X", subtype: "0.2 PCT ANNUAL CHANCE FLOOD HAZARD" }), "moderate");
  assert.equal(zoneFamily({ zone: "X", subtype: "AREA OF MINIMAL FLOOD HAZARD" }), "minimal");
  assert.equal(zoneFamily({ zone: "X", subtype: "AREA WITH REDUCED FLOOD RISK DUE TO LEVEE" }), "x");
  assert.equal(zoneFamily({ zone: "X" }), "x");
  assert.equal(zoneFamily({ zone: "B" }), "moderate");
  assert.equal(zoneFamily({ zone: "C" }), "minimal");
});

test("unknown and unmapped states have different labels and patterns", () => {
  const sampled = [
    { zone: "AE" }, { zone: "VE" }, { zone: "B" }, { zone: "C" }, { zone: "X" }, { zone: "D" },
    { zone: "AREA NOT INCLUDED" }, { zone: "OPEN WATER" }, { zone: "XQ", subtype: "unknown" },
  ];
  for (const input of [undefined, {}, { zone: null }, { zone: "A55" }, { zone: "VE2" }]) {
    assert.equal(zoneFamily(input), "unknown");
  }
  const colors = sampled.map((item) => zoneStyle(item).color);
  const patterns = sampled.map((item) => zoneStyle(item).fillColor);
  assert.equal(new Set(colors).size, sampled.length);
  assert.equal(new Set(patterns).size, sampled.length);
  for (const item of sampled) assert.notEqual(zoneLabel(item, "en"), zoneLabel(item, "es"));
  assert.match(zoneLabel({ zone: "AREA NOT INCLUDED" }, "es"), /Sin cartografiar/);
  assert.match(zoneLabel({ zone: "Z9" }, "en"), /unknown/i);
});
