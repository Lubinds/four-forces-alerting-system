import assert from "node:assert/strict";
import { test } from "node:test";
import { zoneFamily, zoneLabel, zoneStyle } from "./web/fema-legend.mjs";

test("classifies the high-risk families and open water", () => {
  for (const zone of ["A", "AE", "AH", "AO", "A1", "A30", "A99", "AR", "AR/AE", "AR/A1-A30"]) {
    assert.equal(zoneFamily({ zone }), "a", zone);
  }
  for (const zone of ["V", "VE", "V1", "V30"]) assert.equal(zoneFamily({ zone }), "v", zone);
  assert.equal(zoneFamily({ zone: "OPEN WATER" }), "water");
});

test("moderate, minimal, undetermined, unmapped and unrecognized zones are not drawn", () => {
  for (const input of [
    { zone: "X", subtype: "0.2 PCT ANNUAL CHANCE FLOOD HAZARD" }, { zone: "X", subtype: "AREA OF MINIMAL FLOOD HAZARD" },
    { zone: "X" }, { zone: "B" }, { zone: "C" }, { zone: "D" }, { zone: "AREA NOT INCLUDED" },
    undefined, {}, { zone: null }, { zone: "A55" }, { zone: "VE2" }, { zone: "Z9" },
  ]) assert.equal(zoneFamily(input), null, JSON.stringify(input));
});

test("each shown family has its own color, pattern and bilingual label", () => {
  const sampled = [{ zone: "AE" }, { zone: "VE" }, { zone: "OPEN WATER" }];
  assert.equal(new Set(sampled.map((item) => zoneStyle(item).color)).size, sampled.length);
  assert.equal(new Set(sampled.map((item) => zoneStyle(item).fillColor)).size, sampled.length);
  for (const item of sampled) assert.notEqual(zoneLabel(item, "en"), zoneLabel(item, "es"));
  assert.match(zoneLabel({ zone: "OPEN WATER" }, "es"), /Agua abierta/);
});
