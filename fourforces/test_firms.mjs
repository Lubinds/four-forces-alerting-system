import assert from 'node:assert/strict';
import test from 'node:test';
import { currentDetections, firmsStatus, pixelBounds } from './web/firms-fire.mjs';

const now = Date.now();
const row = { id: 'one', observedAt: new Date(now - 1200000).toISOString(), expiresAt: new Date(now + 85200000).toISOString(), lat: 25.8, lon: -80.2 };

test('acquisition age, future time and coordinates expire without a new server fetch', () => {
  assert.equal(currentDetections({ detections: [row] }, now).length, 1);
  assert.equal(currentDetections({ detections: [row] }, now + 86400000).length, 0);
  for (const change of [{ observedAt: new Date(now + 3600000).toISOString() }, { expiresAt: 'bad' }, { lat: NaN }, { lon: -81 }])
    assert.equal(currentDetections({ detections: [{ ...row, ...change }] }, now).length, 0);
});

test('status distinguishes both counties, absent source, empty source and ambiguous records', () => {
  const data = { counties: { 'miami-dade': { status: 'empty', detections: [] }, broward: { status: 'partial', detections: [row], unassigned: [row] } } };
  assert.match(firmsStatus(data, 'en'), /Miami-Dade: no detections returned/);
  assert.match(firmsStatus(data, 'en'), /Broward: incomplete coverage/);
  assert.match(firmsStatus(data, 'en'), /unassigned detections/);
  assert.match(firmsStatus(data, 'es'), /cobertura incompleta/);
  assert.match(firmsStatus({ counties: {} }, 'en'), /unavailable/);
  assert.match(firmsStatus({ counties: { broward: { status: 'not_configured' } } }, 'en'), /not configured/);
});


test('pixel bounds preserve reported physical scan/track size in both counties', () => {
  const distance = (a, b) => {
    const radians = (x) => x * Math.PI / 180;
    const dLat = radians(b[0] - a[0]), dLon = radians(b[1] - a[1]);
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(radians(a[0])) * Math.cos(radians(b[0])) * Math.sin(dLon / 2) ** 2;
    return 2 * 6371000 * Math.asin(Math.sqrt(h));
  };
  for (const lat of [25.8, 26.1]) {
    const bounds = pixelBounds({ lat, lon: -80.2, scanKm: .42, trackKm: .39 });
    assert.ok(Math.abs(distance([lat, bounds[0][1]], [lat, bounds[1][1]]) - 420) < .1);
    assert.ok(Math.abs(distance([bounds[0][0], -80.2], [bounds[1][0], -80.2]) - 390) < .1);
    assert.ok(Math.abs((bounds[0][0] + bounds[1][0]) / 2 - lat) < 1e-10);
    assert.ok(Math.abs((bounds[0][1] + bounds[1][1]) / 2 + 80.2) < 1e-10);
  }
});

test('bad or absent dimensions never invent a footprint or a nominal fallback', () => {
  const valid = { lat: 26.1, lon: -80.2, scanKm: .42, trackKm: .39 };
  for (const change of [{ scanKm: undefined }, { scanKm: NaN }, { trackKm: Infinity }, { scanKm: 0 },
    { trackKm: -1 }, { scanKm: '0.42' }, { trackKm: 11 }, { lat: 0 }, { lon: -81 }])
    assert.equal(pixelBounds({ ...valid, ...change }), null);
  // A county-line pixel remains centered on its observation rather than clipped.
  const bounds = pixelBounds({ ...valid, lat: 25.9599 });
  assert.ok(bounds[0][0] < 25.96 && bounds[1][0] > 25.96);
});
