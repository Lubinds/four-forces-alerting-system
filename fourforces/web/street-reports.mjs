// Street flood reports for the selected county (M6.5). The server sends only
// current reports; each carries expiresAt, so the map drops it on time even
// when no refresh arrives. Remarks and places are NWS text: always set them
// with textContent, never as HTML.
import { miamiTime } from "./water-layer.mjs";

const SOURCE = /^https:\/\/mapservices\.weather\.noaa\.gov\/vector\/rest\/services\/obs\/nws_local_storm_reports\/MapServer\/\d+$/;

const labels = {
  en: {
    events: { "Flood": "Flood", "Flash Flood": "Flash flood", "Coastal Flood": "Coastal flood" },
    report: "Flood report", eventTime: "NWS event time", reportedBy: "Reported by", place: "Place",
    sources: "Source records", earlier: "Other wording from", leaves: "Leaves the map", link: "Open the NWS report layer",
    pin: "Location derived from the street junction named in the report",
    reasons: {
      text: "No single street junction named",
      uncertain: "Reported point is on the county line",
      conflict: "Named junction is outside the reported county",
      missing: "No map location in the report",
      unavailable: "Street lookup unavailable; shown as text",
    },
  },
  es: {
    events: { "Flood": "Inundación", "Flash Flood": "Inundación repentina", "Coastal Flood": "Inundación costera" },
    report: "Reporte de inundación", eventTime: "Hora del evento según el NWS", reportedBy: "Reportado por", place: "Lugar",
    sources: "Registros de origen", earlier: "Otra redacción de", leaves: "Sale del mapa", link: "Abrir la capa de reportes del NWS",
    pin: "Ubicación derivada del cruce de calles nombrado en el reporte",
    reasons: {
      text: "No nombra un solo cruce de calles",
      uncertain: "El punto reportado está en el límite del condado",
      conflict: "El cruce nombrado está fuera del condado reportado",
      missing: "El reporte no tiene ubicación en el mapa",
      unavailable: "Búsqueda de calles no disponible; se muestra como texto",
    },
  },
};

// Official closure links: https on these agency hosts only (R7).
const CLOSURE_HOSTS = ["www.fl511.com", "fl511.com", "www.miamidade.gov", "www.broward.org"];
const closureLabels = {
  en: {
    loading: "Checking official closures…",
    unknown: "Closure status unknown. A flood report does not show whether the road is closed; check the official sources.",
    unavailable: "Official closure check unavailable; check the official sources.",
    stale: "Official closure data is out of date.",
    closed: "{agency} reports {road} closed", partial: "{agency} reports {lanes} on {road} closed",
    lanes: "{closed} of {total} lanes", someLanes: "{closed} lanes",
    directions: { both: "in both directions", NB: "northbound", SB: "southbound", EB: "eastbound", WB: "westbound" },
    from: "from", until: "until", open: "until further notice", notice: "Official notice",
    separate: "This official notice is separate from the NWS report above; each is shown as published.",
  },
  es: {
    loading: "Consultando cierres oficiales…",
    unknown: "Estado de cierre desconocido. Un reporte de inundación no indica si la vía está cerrada; consulte las fuentes oficiales.",
    unavailable: "La consulta oficial de cierres no está disponible; consulte las fuentes oficiales.",
    stale: "Los datos oficiales de cierres están desactualizados.",
    closed: "{agency} informa {road} cerrada", partial: "{agency} informa {lanes} cerrados en {road}",
    lanes: "{closed} de {total} carriles", someLanes: "{closed} carriles",
    directions: { both: "en ambos sentidos", NB: "en sentido norte", SB: "en sentido sur", EB: "en sentido este", WB: "en sentido oeste" },
    from: "desde", until: "hasta", open: "hasta nuevo aviso", notice: "Aviso oficial",
    separate: "Este aviso oficial es independiente del reporte del NWS; cada uno se muestra tal como se publicó.",
  },
};

export function safeClosureLink(url) {
  try {
    const parsed = new URL(url);
    return parsed.protocol === "https:" && CLOSURE_HOSTS.includes(parsed.hostname) && !parsed.username ? parsed.href : null;
  } catch {
    return null;
  }
}

// Text for a report's closure line. closures is the /api/road-closures answer,
// null while it loads, or {status: "unavailable"} when it failed. Never says a road is open.
export function closureModel(record, closures, lang) {
  const t = closureLabels[lang];
  const links = (closures?.links ?? []).map((link) => ({ text: `${link.name} · ${link.agency}`, href: safeClosureLink(link.url) }))
    .filter((link) => link.href);
  const key = (record.sourceIds ?? [record.sourceId]).join("+");
  const status = closures?.statusByReport?.[key];
  const lines = [];
  if (!closures) lines.push(t.loading);
  else if (closures.status === "unavailable") lines.push(t.unavailable);
  else if (!status || status.status === "unknown") lines.push(t.unknown);
  if (closures?.status === "stale") lines.push(t.stale);
  const notices = (status?.matches ?? []).map((match) => {
    const n = match.notice;
    const lanes = match.match === "partial"
      ? (match.lanesTotal ? t.lanes.replace("{total}", match.lanesTotal) : t.someLanes).replace("{closed}", match.lanesClosed) : null;
    const head = (match.match === "closed" ? t.closed : t.partial)
      .replace("{agency}", n.agency || t.notice).replace("{road}", n.road || "").replace("{lanes}", lanes);
    const period = `${t.from} ${miamiTime(n.startsAt, lang)} ${n.endsAt ? `${t.until} ${miamiTime(n.endsAt, lang)}` : t.open}`;
    return { text: `${head} ${t.directions[match.direction] ?? ""}, ${period}.`.replace(/\s+,/, ","), href: safeClosureLink(n.sourceUrl) };
  });
  if (notices.length) lines.push(t.separate);
  return { lines, notices, links };
}

const states = {
  en: {
    off: "Off", loading: "Loading…", unavailable: "Reports unavailable",
    count: "{pins} on the map · {list} in the list",
    empty: "No recent NWS reports for {county}. This does not mean there is no flooding.",
    stale: "Out of date", updated: "Last NWS update", never: "No successful update yet",
    unavailableDetail: "The NWS report feed could not be reached. Flooding may be occurring without any report shown here.",
    staleDetail: "The latest refresh failed; the reports shown are from the last successful update and may be incomplete.",
    partial: "Some street lookups failed; those reports are listed as text instead of pinned.",
    lookupDown: "Street lookup is unavailable; every report is listed as text.",
    coverage: "NWS reports are preliminary and sparse: most flooded streets are never reported. Check official road closures separately.",
    aged: "{n} older reports have left the map.", future: "{n} reports with an unusable time are left out.",
    agedOne: "1 older report has left the map.", futureOne: "1 report with an unusable time is left out.",
  },
  es: {
    off: "Desactivada", loading: "Cargando…", unavailable: "Reportes no disponibles",
    count: "{pins} en el mapa · {list} en la lista",
    empty: "Sin reportes recientes del NWS para {county}. Esto no significa que no haya inundación.",
    stale: "Datos desactualizados", updated: "Última actualización del NWS", never: "Sin actualizaciones exitosas",
    unavailableDetail: "No se pudo consultar el NWS. Puede haber inundaciones sin que aparezca ningún reporte aquí.",
    staleDetail: "La última consulta falló; los reportes son de la última actualización exitosa y pueden estar incompletos.",
    partial: "Algunas búsquedas de calles fallaron; esos reportes aparecen como texto en lugar de en el mapa.",
    lookupDown: "La búsqueda de calles no está disponible; todos los reportes aparecen como texto.",
    coverage: "Los reportes del NWS son preliminares y escasos: la mayoría de las calles inundadas nunca se reportan. Consulte por separado los cierres oficiales de vías.",
    aged: "{n} reportes más antiguos salieron del mapa.", future: "{n} reportes con una hora no válida se omiten.",
    agedOne: "1 reporte más antiguo salió del mapa.", futureOne: "1 reporte con una hora no válida se omite.",
  },
};

// The switch status and the notes under the list. feed: {visible, status, failed, data}
// with status loading | ok | unavailable; failed marks a refresh that failed while
// older data is kept. Never reports "no flooding": empty and failed states say so.
export function streetStatus(feed, lang, county, now = Date.now()) {
  const t = states[lang];
  if (!feed.visible) return { state: "off", summary: t.off, notes: [] };
  const data = feed.data;
  const updated = Date.parse(data?.retrievedAt);
  const time = Number.isFinite(updated) ? `${t.updated} ${miamiTime(data.retrievedAt, lang)}` : t.never;
  if (!data) {
    return feed.status === "loading" ? { state: "loading", summary: t.loading, notes: [] }
      : { state: "unavailable", summary: `${t.unavailable} · ${time}`, notes: [t.unavailableDetail, t.coverage] };
  }
  const { pins, list } = streetView(data, now);
  const stale = feed.failed || data.status === "stale";
  const count = pins.length + list.length;
  const notes = [];
  if (stale) notes.push(t.staleDetail);
  if (data.locationStatus === "partial") notes.push(t.partial);
  if (data.locationStatus === "unavailable") notes.push(t.lookupDown);
  for (const key of ["aged", "future"]) {
    const n = data[`${key}Count`];
    if (n > 0) notes.push(n === 1 ? t[`${key}One`] : t[key].replace("{n}", n));
  }
  notes.push(t.coverage);
  const body = count ? t.count.replace("{pins}", pins.length).replace("{list}", list.length) : t.empty.replace("{county}", county);
  const state = stale ? "stale" : data.locationStatus === "ok" || !data.locationStatus ? (count ? "available" : "empty") : "partial";
  return { state, summary: [stale ? t.stale : null, body, time].filter(Boolean).join(" · "), notes };
}

const live = (record, now) => {
  const expires = Date.parse(record?.expiresAt);
  return Number.isFinite(expires) && expires > now;
};

const pinOf = (record) => {
  const [lon, lat] = record?.mappedPoint?.coordinates ?? [];
  const valid = record?.mappedPoint?.type === "Point" && [lon, lat].every(Number.isFinite)
    && Math.abs(lon) <= 180 && Math.abs(lat) <= 90;
  return valid ? [lat, lon] : null;
};

// Splits a county response into pins and a text list, keeping only reports
// still current at `now` (milliseconds). Unassigned reports join the list.
export function streetView(data, now = Date.now()) {
  const records = [...(data?.reports ?? []), ...(data?.unassigned ?? [])].filter((record) => live(record, now));
  const byTime = (a, b) => Date.parse(b.observedAt) - Date.parse(a.observedAt);
  const pins = records.filter((r) => r.locationStatus === "located" && pinOf(r)).sort(byTime);
  const list = records.filter((r) => !pins.includes(r)).sort(byTime);
  return { pins, list };
}

// Milliseconds until the next shown report expires, or null if none will.
export function nextExpiry(data, now = Date.now()) {
  const times = [...(data?.reports ?? []), ...(data?.unassigned ?? [])]
    .map((r) => Date.parse(r?.expiresAt)).filter((t) => Number.isFinite(t) && t > now);
  return times.length ? Math.min(...times) - now : null;
}

// Plain data for one popup or list entry. Every value is text.
export function reportModel(record, lang) {
  const t = labels[lang];
  const event = t.events[record.event] ?? record.event;
  const time = miamiTime(record.observedAt, lang);
  const pin = pinOf(record);
  const reason = pin && record.locationStatus === "located" ? null
    : t.reasons[record.locationStatus] ?? t.reasons.text;
  return {
    title: `${event} · ${record.location || t.report}`,
    label: `${t.report}: ${[event, record.location, time].filter(Boolean).join(", ")}`,
    lines: [
      `${t.eventTime} · ${time}`,
      `${t.reportedBy} · ${record.publisher || "NOAA National Weather Service"}`,
      ...(pin ? [t.pin] : [`${t.place} · ${record.location || "—"}`]),
      `${t.leaves} · ${miamiTime(record.expiresAt, lang)}`,
    ],
    reason,
    remarks: record.remarks || "",
    sources: `${t.sources} · ${(record.sourceIds ?? [record.sourceId]).join(", ")}`,
    alternates: (record.alternateRemarks ?? []).map((a) => ({ heading: `${t.earlier} ${a.sourceId}`, text: a.remarks })),
    link: SOURCE.test(record.sourceUrl ?? "") ? { href: record.sourceUrl, text: t.link } : null,
    pin,
  };
}

// Builds the popup or list entry with text nodes only.
export function reportDetails(doc, record, lang, closures = null) {
  const model = reportModel(record, lang);
  const container = doc.createElement("div");
  container.className = "street-report-detail";
  const add = (tag, content, className) => {
    const node = doc.createElement(tag);
    node.textContent = content;
    if (className) node.className = className;
    container.append(node);
    return node;
  };
  add("strong", model.title);
  for (const line of model.lines) add("p", line, "street-report-meta");
  if (model.reason) add("p", model.reason, "street-report-reason");
  add("p", model.remarks, "street-report-remarks");
  add("p", model.sources, "street-report-meta");
  for (const alternate of model.alternates) {
    add("p", alternate.heading, "street-report-meta");
    add("p", alternate.text, "street-report-remarks");
  }
  const link = (item) => {
    const node = add("a", item.text, "street-closure-link");
    node.href = item.href;
    node.target = "_blank";
    node.rel = "noopener noreferrer";
  };
  if (model.link) link(model.link);
  const closure = closureModel(record, closures, lang);
  for (const notice of closure.notices) {
    if (notice.href) link(notice); else add("p", notice.text, "street-closure-notice");
  }
  for (const line of closure.lines) add("p", line, "street-closure");
  closure.links.forEach(link);
  return container;
}

// One marker group per map. The icon is static markup; the report text goes
// only into the marker's title and alt (escaped by Leaflet) and the popup.
export function createStreetOverlay(leaflet, map, popup) {
  const group = leaflet.layerGroup();
  const icon = leaflet.divIcon({
    className: "street-report-pin", html: '<span aria-hidden="true"></span>',
    iconSize: [22, 22], iconAnchor: [11, 22], popupAnchor: [0, -20],
  });
  let drawn = null;
  return (data, { visible, lang, now = Date.now() }) => {
    if (!visible) {
      group.remove();
      return [];
    }
    const { pins } = streetView(data, now);
    const key = `${lang}|${pins.map((p) => p.sourceIds?.join("+")).join(",")}`;
    if (key !== drawn) {
      group.clearLayers();
      for (const record of pins) {
        const model = reportModel(record, lang);
        leaflet.marker(model.pin, { icon, title: model.label, alt: model.label, keyboard: true, riseOnHover: true })
          .bindPopup(() => popup(record), { autoPan: false })
          .addTo(group);
      }
      drawn = key;
    }
    if (!map.hasLayer(group)) group.addTo(map);
    return pins;
  };
}

// Fills a <ul> with the reports that have no pin, each with its reason.
// Returns how many entries were drawn.
export function renderStreetList(doc, list, data, lang, now = Date.now(), closures = null) {
  const entries = streetView(data, now).list.map((record) => {
    const item = doc.createElement("li");
    item.className = `street-report-item street-report-${record.locationStatus}`;
    // closures is one /api/road-closures answer, or a function giving the answer for a record.
    item.append(reportDetails(doc, record, lang, typeof closures === "function" ? closures(record) : closures));
    return item;
  });
  list.replaceChildren(...entries);
  return entries.length;
}

// Calls redraw when the next shown report expires, so pins and list entries
// leave on time between refreshes. Returns a function that cancels the wait.
export function watchExpiry(data, redraw, { now = Date.now, timers = globalThis } = {}) {
  let handle = null;
  const arm = () => {
    const wait = nextExpiry(data, now());
    if (wait === null) return;
    // Browsers cap timers near 24.8 days; reports never live that long, but stay safe.
    handle = timers.setTimeout(() => {
      redraw();
      arm();
    }, Math.min(wait + 50, 2 ** 31 - 1));
  };
  arm();
  return () => timers.clearTimeout(handle);
}
