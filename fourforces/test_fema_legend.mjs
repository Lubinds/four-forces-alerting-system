import assert from "node:assert/strict";
import { test } from "node:test";
import { ZONE_COLORS, zoneFamily, zoneLabel, zoneStyle } from "./web/fema-legend.mjs";

test("classifies the high-risk A and V families", () => {
  for (const zone of ["A", "AE", "AH", "AO", "A1", "A30", "A99", "AR", "AR/AE", "AR/A1-A30"]) {
    assert.equal(zoneFamily({ zone }), "a", zone);
  }
  for (const zone of ["V", "VE", "V1", "V30"]) assert.equal(zoneFamily({ zone }), "v", zone);
});

test("moderate, minimal, undetermined, open water, unmapped and unrecognized zones are not drawn", () => {
  for (const input of [
    { zone: "X", subtype: "0.2 PCT ANNUAL CHANCE FLOOD HAZARD" }, { zone: "X", subtype: "AREA OF MINIMAL FLOOD HAZARD" },
    { zone: "AE", subtype: "OPEN WATER" }, { zone: "X" }, { zone: "B" }, { zone: "C" }, { zone: "D" }, { zone: "OPEN WATER" }, { zone: "AREA NOT INCLUDED" },
    undefined, {}, { zone: null }, { zone: "A55" }, { zone: "VE2" }, { zone: "Z9" },
  ]) assert.equal(zoneFamily(input), null, JSON.stringify(input));
});

test("A and V use the overview blues with bilingual labels", () => {
  assert.deepEqual(Object.keys(ZONE_COLORS), ["a", "v"]);
  for (const [zone, family] of [["AE", "a"], ["VE", "v"]]) {
    const style = zoneStyle({ zone });
    assert.equal(style.fillColor, ZONE_COLORS[family].fill);
    assert.equal(style.color, ZONE_COLORS[family].line);
    assert.notEqual(zoneLabel({ zone }, "en"), zoneLabel({ zone }, "es"));
  }
  assert.notEqual(zoneStyle({ zone: "AE" }).fillColor, zoneStyle({ zone: "VE" }).fillColor);
  assert.match(zoneLabel({ zone: "VE" }, "es"), /Familia V/);
});
