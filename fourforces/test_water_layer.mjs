// Run offline with node --test fourforces/test_water_layer.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { WaterLayer, layerDescription } from "./web/water-layer.mjs";

const sample = JSON.parse(readFileSync(new URL("./fakes/water_layers.json", import.meta.url), "utf8"));

test("each layer keeps its own visibility, data and time", () => {
  const flood = new WaterLayer(), coastal = new WaterLayer();
  assert.equal(flood.visible, false);
  assert.equal(flood.updatedAt, null);
  assert.equal(flood.status, "unavailable");
  flood.visible = true;
  flood.startLoading();
  assert.equal(flood.status, "loading");
  assert.equal(coastal.visible, false);
  assert.equal(coastal.status, "unavailable");
  flood.receive(sample.flood);
  coastal.receive(sample.coastal);
  assert.equal(flood.visible, true);
  assert.equal(flood.status, "available");
  assert.equal(flood.updatedAt, sample.flood.updatedAt);
  assert.equal(coastal.updatedAt, sample.coastal.updatedAt);
  assert.notEqual(flood.features[0].id, coastal.features[0].id);
  for (const layer of [flood, coastal]) {
    const feature = layer.features[0];
    assert.equal(feature.properties.sample, true);
    const ring = feature.geometry.coordinates[0];
    assert.deepEqual(ring.at(-1), ring[0]);
  }
});

test("failed refresh keeps the last success time and clears outdated shapes", () => {
  const layer = new WaterLayer();
  layer.receive(sample.flood);
  layer.startLoading();
  assert.equal(layer.updatedAt, sample.flood.updatedAt);
  layer.fail();
  assert.equal(layer.status, "stale");
  assert.equal(layer.updatedAt, sample.flood.updatedAt);
  assert.deepEqual(layer.features, []);
  layer.receive({ features: [], updatedAt: sample.coastal.updatedAt });
  assert.equal(layer.status, "empty");
  assert.equal(layer.updatedAt, sample.coastal.updatedAt);
  layer.noCoverage();
  assert.equal(layer.status, "uncovered");
  assert.equal(layer.updatedAt, null);
});

test("invalid results never imply a successful empty check", () => {
  const layer = new WaterLayer();
  for (const result of [null, {}, { features: [], updatedAt: "bad date" }, { ...sample.flood, features: null }]) {
    layer.receive(result);
    assert.equal(layer.status, "unavailable");
    assert.equal(layer.updatedAt, null);
  }
});

test("switch descriptions distinguish load states in English and Spanish", () => {
  const layer = new WaterLayer();
  function expectLabels(en, es) {
    for (const [lang, label] of [["en", en], ["es", es]]) {
      const description = layerDescription(layer, lang);
      assert.equal(description.split(" · ")[0], label);
      if (layer.updatedAt) {
        // 15:00 UTC in January is 10:00 in Miami, regardless of browser location.
        assert.match(description, /2000.*10:00/);
      } else {
        assert.ok(description.endsWith(lang === "en" ? "No updates yet" : "Sin actualizaciones"));
      }
    }
  }
  assert.equal(layerDescription(layer, "en"), "Off");  // Off is the whole status, like every other row.
  assert.equal(layerDescription(layer, "es"), "Desactivada");
  layer.visible = true;
  expectLabels("Unavailable", "No disponible");
  layer.startLoading();
  expectLabels("Loading…", "Cargando…");
  layer.receive(sample.flood);
  expectLabels("Available", "Disponible");
  layer.fail();
  expectLabels("Out of date", "Datos desactualizados");
  layer.receive({ ...sample.flood, features: [] });
  expectLabels("No active alerts", "Sin avisos vigentes");
  layer.noCoverage();
  expectLabels("No coverage here", "Sin cobertura en esta zona");
});
