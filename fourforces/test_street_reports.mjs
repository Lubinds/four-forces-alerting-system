// Run offline with node --test fourforces/test_street_reports.mjs
import assert from "node:assert/strict";
import test from "node:test";
import { closureModel, createStreetOverlay, nextExpiry, renderStreetList, reportDetails, reportModel, safeClosureLink, streetStatus, streetView, watchExpiry } from "./web/street-reports.mjs";

const NOW = Date.parse("2026-12-18T20:00:00Z");
const SOURCE = "https://mapservices.weather.noaa.gov/vector/rest/services/obs/nws_local_storm_reports/MapServer/2";
const at = (minutes) => new Date(NOW + minutes * 60000).toISOString();
const record = (id, extra = {}) => ({
  sourceId: id, sourceIds: [id], event: "Flash Flood", location: "Miami", publisher: "NOAA National Weather Service",
  observedAt: at(-60), expiresAt: at(300), remarks: `Report ${id}.`, sourceUrl: SOURCE,
  locationStatus: "located", mappedPoint: { type: "Point", coordinates: [-80.19, 25.79] }, ...extra,
});

// Just enough DOM for reportDetails: elements record their tag, class, text and attributes.
const doc = {
  createElement(tag) {
    return { tag, children: [], append(node) { this.children.push(node); } };
  },
};
const texts = (node) => node.children.map((child) => child.textContent);

test("M6.5.4 only fresh located reports with a valid point become pins, newest first", () => {
  const data = {
    reports: [
      record("old", { observedAt: at(-120) }),
      record("new", { observedAt: at(-10) }),
      record("expired", { expiresAt: at(0) }),
      record("text", { locationStatus: "text", mappedPoint: null }),
      record("bad-point", { mappedPoint: { type: "Point", coordinates: [-80.19, 95] } }),
    ],
    unassigned: [record("line", { locationStatus: "uncertain", mappedPoint: null })],
  };
  const { pins, list } = streetView(data, NOW);
  assert.deepEqual(pins.map((r) => r.sourceId), ["new", "old"]);
  assert.deepEqual(list.map((r) => r.sourceId), ["text", "bad-point", "line"]);
});

test("M6.5.4 popup shows the NWS event time, publisher, every source and alternate wording in both languages", () => {
  const merged = record("a", {
    sourceIds: ["a", "b"], observedAt: "2026-12-18T19:00:00Z",
    alternateRemarks: [{ sourceId: "b", remarks: "Earlier wording." }],
  });
  const en = reportModel(merged, "en");
  assert.equal(en.title, "Flash flood · Miami");
  assert.match(en.lines[0], /^NWS event time · Dec 18, 2026, 2:00\s?PM EST$/);
  assert.equal(en.lines[1], "Reported by · NOAA National Weather Service");
  assert.equal(en.sources, "Source records · a, b");
  assert.deepEqual(en.alternates, [{ heading: "Other wording from b", text: "Earlier wording." }]);
  assert.equal(en.reason, null);
  assert.deepEqual(en.pin, [25.79, -80.19]);
  assert.match(en.label, /^Flood report: Flash flood, Miami, Dec 18/);
  const es = reportModel(merged, "es");
  assert.equal(es.title, "Inundación repentina · Miami");
  assert.match(es.lines[0], /^Hora del evento según el NWS · /);
  assert.equal(es.sources, "Registros de origen · a, b");
});

test("M6.5.4 popup text is never markup and only the NWS layer link is kept", () => {
  const hostile = record("x", { location: "<img src=x onerror=alert(1)>", remarks: "<b>water</b>" });
  const node = reportDetails(doc, hostile, "en");
  assert.equal(node.className, "street-report-detail");
  assert.ok(texts(node).includes("<b>water</b>"));
  assert.equal(node.children[0].textContent, "Flash flood · <img src=x onerror=alert(1)>");
  assert.ok(node.children.every((child) => !("innerHTML" in child)));
  const link = node.children.find((child) => child.tag === "a");
  assert.ok(link);
  assert.equal(link.href, SOURCE);
  assert.equal(link.rel, "noopener noreferrer");
  for (const url of ["javascript:alert(1)", "https://example.com/MapServer/2", `${SOURCE}?x=1`]) {
    assert.equal(reportModel(record("y", { sourceUrl: url }), "en").link, null);
  }
});

test("M6.5.4 overlay draws one marker per pin, redraws on language change and hides when off", () => {
  const added = [];
  const group = {
    layers: [], onMap: false,
    clearLayers() { this.layers = []; }, remove() { this.onMap = false; }, addTo() { this.onMap = true; },
  };
  const leaflet = {
    layerGroup: () => group,
    divIcon: (options) => ({ options }),
    marker(latLng, options) {
      const marker = { latLng, options, bindPopup() { return marker; }, addTo(g) { g.layers.push(marker); added.push(marker); return marker; } };
      return marker;
    },
  };
  const map = { hasLayer: () => group.onMap };
  const draw = createStreetOverlay(leaflet, map, () => null);
  const data = { reports: [record("a"), record("t", { locationStatus: "text", mappedPoint: null })], unassigned: [] };

  assert.equal(draw(data, { visible: true, lang: "en", now: NOW }).length, 1);
  assert.equal(group.layers.length, 1);
  assert.deepEqual(group.layers[0].latLng, [25.79, -80.19]);
  assert.equal(group.layers[0].options.keyboard, true);
  assert.match(group.layers[0].options.title, /^Flood report: Flash flood, Miami/);
  assert.equal(group.onMap, true);

  draw(data, { visible: true, lang: "en", now: NOW });
  assert.equal(added.length, 1, "unchanged data and language reuse the marker");
  draw(data, { visible: true, lang: "es", now: NOW });
  assert.equal(added.length, 2);
  assert.match(group.layers[0].options.title, /^Reporte de inundación: Inundación repentina/);

  draw(data, { visible: false, lang: "es", now: NOW });
  assert.equal(group.onMap, false);
  assert.deepEqual(draw(data, { visible: true, lang: "es", now: NOW + 301 * 60000 }), []);
  assert.equal(group.layers.length, 0, "an expired pin is removed without a refresh");
});

test("M6.5.4 next expiry is the soonest future expiresAt", () => {
  const data = { reports: [record("a", { expiresAt: at(30) }), record("b", { expiresAt: at(-1) })],
    unassigned: [record("c", { expiresAt: at(5) })] };
  assert.equal(nextExpiry(data, NOW), 5 * 60000);
  assert.equal(nextExpiry({ reports: [], unassigned: [] }, NOW), null);
});

const listDoc = {
  createElement(tag) {
    return { tag, children: [], append(...nodes) { this.children.push(...nodes); } };
  },
};

test("M6.5.5 the text list keeps unpinned fresh reports with a bilingual reason for each status", () => {
  const statuses = ["text", "uncertain", "conflict", "missing", "unavailable"];
  const data = {
    reports: [record("pin"), record("text", { locationStatus: "text", mappedPoint: null })],
    unassigned: statuses.slice(1).map((status) => record(status, { locationStatus: status, mappedPoint: null })),
  };
  const english = {
    text: "No single street junction named", uncertain: "Reported point is on the county line",
    conflict: "Named junction is outside the reported county", missing: "No map location in the report",
    unavailable: "Street lookup unavailable; shown as text",
  };
  for (const status of statuses) {
    const model = reportModel(data.reports.concat(data.unassigned).find((r) => r.sourceId === status), "en");
    assert.equal(model.reason, english[status]);
    assert.equal(model.lines[2], "Place · Miami");
    const spanish = reportModel({ ...record(status), locationStatus: status, mappedPoint: null }, "es").reason;
    assert.ok(spanish && spanish !== english[status]);
  }
  const ul = { replaceChildren(...items) { this.items = items; } };
  assert.equal(renderStreetList(listDoc, ul, data, "es", NOW), 5);
  assert.deepEqual(ul.items.map((item) => item.className.split(" ")[1]), statuses.map((s) => `street-report-${s}`));
  assert.match(ul.items[0].children[0].children[0].textContent, /^Inundación repentina · Miami$/);
});

test("M6.5.5 a located record whose pin is unusable stays in the list with a reason", () => {
  const broken = record("broken", { mappedPoint: { type: "Point", coordinates: ["x", 25] } });
  assert.equal(reportModel(broken, "en").reason, "No single street junction named");
  assert.deepEqual(streetView({ reports: [broken] }, NOW).list.map((r) => r.sourceId), ["broken"]);
});

test("M6.5.5 aged reports leave the list and the map while it stays open", () => {
  let clock = NOW;
  const pending = [];
  const timers = {
    setTimeout(fn, ms) { pending.push({ fn, at: clock + ms }); return pending.length; },
    clearTimeout(id) { if (pending[id - 1]) pending[id - 1].cancelled = true; },
  };
  const data = {
    reports: [record("soon", { locationStatus: "text", mappedPoint: null, expiresAt: at(10) })],
    unassigned: [record("later", { locationStatus: "missing", mappedPoint: null, expiresAt: at(40) })],
  };
  const ul = { replaceChildren(...items) { this.items = items; } };
  const redraw = () => renderStreetList(listDoc, ul, data, "en", clock);
  redraw();
  const cancel = watchExpiry(data, redraw, { now: () => clock, timers });
  assert.equal(ul.items.length, 2);

  const run = () => { const next = pending.find((t) => !t.cancelled && !t.done); clock = next.at; next.done = true; next.fn(); };
  run();
  assert.equal(ul.items.length, 1, "the first report left at its expiry");
  assert.ok(clock >= Date.parse(at(10)));
  run();
  assert.equal(ul.items.length, 0);
  assert.equal(pending.filter((t) => !t.done).length, 0, "nothing left to wait for");

  const again = watchExpiry({ reports: [record("x", { expiresAt: at(500) })] }, redraw, { now: () => clock, timers });
  again();
  assert.equal(pending.at(-1).cancelled, true);
  cancel();
});

const RETRIEVED = "2026-12-18T19:55:00Z";
const feed = (data, extra = {}) => ({ visible: true, status: "ok", failed: false,
  data: data && { status: "ok", locationStatus: "ok", retrievedAt: RETRIEVED, agedCount: 0, futureCount: 0, reports: [], unassigned: [], ...data }, ...extra });
const COVERAGE = "NWS reports are preliminary and sparse: most flooded streets are never reported. Check official road closures separately.";

test("M6.5.6 off, loading and unavailable are distinct and never read as no flooding", () => {
  assert.deepEqual(streetStatus({ visible: false }, "en", "Broward County", NOW), { state: "off", summary: "Off", notes: [] });
  assert.equal(streetStatus(feed(null, { status: "loading" }), "en", "Broward County", NOW).state, "loading");
  const down = streetStatus(feed(null, { status: "unavailable" }), "en", "Broward County", NOW);
  assert.equal(down.state, "unavailable");
  assert.equal(down.summary, "Reports unavailable · No successful update yet");
  assert.match(down.notes[0], /Flooding may be occurring without any report shown here/);
  assert.equal(down.notes.at(-1), COVERAGE);
});

test("M6.5.6 empty and available show the last NWS update and the coverage limit", () => {
  const empty = streetStatus(feed({}), "en", "Broward County", NOW);
  assert.equal(empty.state, "empty");
  assert.match(empty.summary, /^No recent NWS reports for Broward County\. This does not mean there is no flooding\. · Last NWS update Dec 18, 2026, 2:55\s?PM EST$/);
  assert.deepEqual(empty.notes, [COVERAGE]);
  const some = streetStatus(feed({ reports: [record("a"), record("t", { locationStatus: "text", mappedPoint: null })], agedCount: 3, futureCount: 1 }), "en", "Miami-Dade County", NOW);
  assert.equal(some.state, "available");
  assert.match(some.summary, /^1 on the map · 1 in the list · Last NWS update /);
  assert.deepEqual(some.notes, ["3 older reports have left the map.", "1 report with an unusable time is left out.", COVERAGE]);
});

test("M6.5.6 stale, partial and lookup-down states explain what is missing in both languages", () => {
  const stale = streetStatus(feed({ reports: [record("a")] }, { failed: true }), "en", "Broward County", NOW);
  assert.equal(stale.state, "stale");
  assert.match(stale.summary, /^Out of date · 1 on the map · 0 in the list · Last NWS update /);
  assert.match(stale.notes[0], /latest refresh failed/);
  assert.equal(streetStatus(feed({ status: "stale" }), "en", "Broward County", NOW).state, "stale");

  const partial = streetStatus(feed({ locationStatus: "partial", reports: [record("a")] }), "en", "Broward County", NOW);
  assert.equal(partial.state, "partial");
  assert.equal(partial.notes[0], "Some street lookups failed; those reports are listed as text instead of pinned.");
  const lookup = streetStatus(feed({ locationStatus: "unavailable", unassigned: [record("u", { locationStatus: "unavailable", mappedPoint: null })] }), "es", "Condado de Broward", NOW);
  assert.equal(lookup.state, "partial");
  assert.equal(lookup.notes[0], "La búsqueda de calles no está disponible; todos los reportes aparecen como texto.");
  assert.match(lookup.summary, /^0 en el mapa · 1 en la lista · Última actualización del NWS /);
  const emptyEs = streetStatus(feed({}), "es", "Condado de Broward", NOW);
  assert.match(emptyEs.summary, /Esto no significa que no haya inundación/);
});

const LINKS = [
  { agency: "Florida Department of Transportation", name: "FL511 traffic and closures", url: "https://www.fl511.com/" },
  { agency: "Broward County", name: "Roadway updates", url: "https://www.broward.org/Closures" },
];
const match = (extra = {}) => ({ match: "closed", direction: "both", lanesClosed: 3, lanesTotal: 3,
  notice: { id: "n1", agency: "Test DOT", road: "Biscayne Blvd", sourceUrl: "https://example.test/n1",
    startsAt: "2026-12-18T19:00:00Z", endsAt: "2026-12-18T22:00:00Z" }, ...extra });

test("M6.6.5 without an official match the line says closure status is unknown and links the sources", () => {
  const model = closureModel(record("a"), { status: "links-only", links: LINKS, statusByReport: {} }, "en");
  assert.deepEqual(model.lines, ["Closure status unknown. A flood report does not show whether the road is closed; check the official sources."]);
  assert.deepEqual(model.links.map((l) => l.href), ["https://www.fl511.com/", "https://www.broward.org/Closures"]);
  assert.equal(model.links[0].text, "FL511 traffic and closures · Florida Department of Transportation");
  const es = closureModel(record("a"), { status: "links-only", links: LINKS }, "es");
  assert.match(es.lines[0], /^Estado de cierre desconocido/);
  assert.deepEqual(closureModel(record("a"), null, "en").lines, ["Checking official closures…"]);
  assert.deepEqual(closureModel(record("a"), { status: "unavailable", links: [] }, "en").lines, ["Official closure check unavailable; check the official sources."]);
  assert.match(closureModel(record("a"), { status: "unavailable", links: LINKS }, "es").lines[0], /no está disponible/);
});

test("M6.6.5 a matched closure is attributed, keeps direction, lanes and period, and stays separate from the report", () => {
  const closures = { status: "ok", links: LINKS, statusByReport: { a: { status: "closed", matches: [
    match(), match({ match: "partial", direction: "SB", lanesClosed: 2, notice: { ...match().notice, id: "n2", agency: "City", endsAt: null } }),
  ] } } };
  const model = closureModel(record("a"), closures, "en");
  assert.match(model.notices[0].text, /^Test DOT reports Biscayne Blvd closed in both directions, from Dec 18, 2026, 2:00\s?PM EST until Dec 18, 2026, 5:00\s?PM EST\.$/);
  assert.match(model.notices[1].text, /^City reports 2 of 3 lanes on Biscayne Blvd closed southbound, from .* until further notice\.$/);
  assert.equal(model.notices[0].href, null, "a notice link off the agency allowlist is not shown");
  assert.deepEqual(model.lines, ["This official notice is separate from the NWS report above; each is shown as published."]);
  const es = closureModel(record("a"), closures, "es");
  assert.match(es.notices[1].text, /^City informa 2 de 3 carriles cerrados en Biscayne Blvd en sentido sur, desde .* hasta nuevo aviso\.$/);
  const stale = closureModel(record("a"), { ...closures, status: "stale" }, "en");
  assert.ok(stale.lines.includes("Official closure data is out of date."));
});

test("M6.6.5 closure links are https on agency hosts only, and every line is text", () => {
  for (const url of ["https://www.fl511.com/", "https://www.miamidade.gov/global/transportation/road-closures.page", "https://www.broward.org/Closures"]) {
    assert.equal(safeClosureLink(url), url);
  }
  for (const url of ["http://www.fl511.com/", "javascript:alert(1)", "https://fl511.com.evil.test/", "https://user@www.broward.org/", "not a url"]) {
    assert.equal(safeClosureLink(url), null);
  }
  const node = reportDetails(doc, record("a", { remarks: "Road closed by police." }), "en",
    { status: "links-only", links: [...LINKS, { agency: "<b>x</b>", name: "bad", url: "javascript:alert(1)" }] });
  const anchors = node.children.filter((child) => child.tag === "a");
  assert.deepEqual(anchors.map((a) => a.href), [SOURCE, "https://www.fl511.com/", "https://www.broward.org/Closures"]);
  assert.ok(texts(node).includes("Road closed by police."), "the report's own words stay, attributed to NWS");
  assert.ok(texts(node).some((line) => line?.startsWith("Closure status unknown")));
});
