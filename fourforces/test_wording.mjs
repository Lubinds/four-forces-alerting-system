// Redesign step 6: every visible string exists in English and Spanish, with the same placeholders,
// and uses the shared word list (docs/redesign/6-wording.md).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { SUMMARY_TEXT } from "./web/area-summary.mjs";
import { LEGEND_TEXT } from "./web/fema-legend.mjs";

// app.js runs only in the browser, so read its UI table as source and evaluate just that literal.
const source = readFileSync(new URL("./web/app.js", import.meta.url), "utf8");
const literal = source.slice(source.indexOf("const UI = {") + "const UI = ".length, source.indexOf("\n};\n", source.indexOf("const UI = {")) + 2);
const UI = new Function(`return (${literal});`)();

const TABLES = { UI, SUMMARY_TEXT, LEGEND_TEXT };
const placeholders = (text) => [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
// Proper names and symbols read the same in both languages.
const SAME = new Set(["Doral", "NWS", "FEMA", "{time}", "Miami-Dade"]);

for (const [name, table] of Object.entries(TABLES)) {
  test(`${name}: English and Spanish have the same keys and placeholders`, () => {
    assert.deepEqual(Object.keys(table.es).sort(), Object.keys(table.en).sort());
    for (const key of Object.keys(table.en)) {
      assert.deepEqual(placeholders(table.es[key]), placeholders(table.en[key]), `${name}.${key}`);
      assert.ok(table.es[key].trim(), `${name}.es.${key} is empty`);
    }
  });

  test(`${name}: Spanish is translated`, () => {
    for (const key of Object.keys(table.en)) {
      const en = table.en[key], es = table.es[key];
      if (SAME.has(en) || en.length < 4) continue;
      assert.notEqual(es, en, `${name}.es.${key} is still English`);
    }
  });

  test(`${name}: uses the word list`, () => {
    for (const [key, text] of Object.entries(table.en)) {
      // Residents choose a place and search sources; "board" and "marker" were builder words.
      assert.doesNotMatch(text, /\bboard\b|\bmarker\b/i, `${name}.en.${key}`);
      // National Weather Service products are "alerts", never "notices".
      assert.doesNotMatch(text, /NWS (active )?notices?|active notices?/i, `${name}.en.${key}`);
    }
    for (const [key, text] of Object.entries(table.es)) {
      assert.doesNotMatch(text, /tablero/i, `${name}.es.${key}`);
      assert.doesNotMatch(text, /avisos? (vigentes )?del NWS|avisos vigentes/i, `${name}.es.${key}`);
    }
  });
}
