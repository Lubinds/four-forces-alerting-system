// USGS surface-water gauges: observations in their own units and station reference.
const TEXT = {
  en: { loading: "Loading USGS measurements…", ok: "recent readings", partial: "incomplete coverage", stale: "outdated / refresh failed",
    empty: "no recent supported readings", unavailable: "unavailable", stations: "stations", title: "USGS water levels & flow",
    "00065": "Gage height", "00060": "Discharge", local_gage_zero: "Relative to this station's gage zero",
    discharge: "Flow volume per second", provisional: "Provisional", approved: "Approved", unknown: "Quality status unrecognized",
    observed: "Observed", retrieved: "Retrieved", qualifiers: "USGS qualifiers", series: "Time series", location: "Series location",
    source: "Open USGS station", note: "Point measurements, not street flood depth or road closure status. Gage height is not height above the ground.",
    failed: "The last refresh failed; previous readings may have changed.", quota: "USGS request limit reached; retry scheduled.",
    limited: "Some data or station metadata could not be included." },
  es: { loading: "Cargando mediciones de USGS…", ok: "lecturas recientes", partial: "cobertura incompleta", stale: "desactualizado / actualización fallida",
    empty: "sin lecturas recientes compatibles", unavailable: "no disponible", stations: "estaciones", title: "USGS: niveles de agua y caudal",
    "00065": "Altura del medidor", "00060": "Caudal", local_gage_zero: "Respecto al cero de esta estación",
    discharge: "Volumen de flujo por segundo", provisional: "Provisional", approved: "Aprobado", unknown: "Estado de calidad no reconocido",
    observed: "Observado", retrieved: "Consultado", qualifiers: "Indicadores de USGS", series: "Serie temporal", location: "Ubicación de la serie",
    source: "Abrir estación de USGS", note: "Mediciones puntuales, no profundidad de inundación en calles ni estado de cierres. La altura del medidor no es altura sobre el suelo.",
    failed: "La última actualización falló; las lecturas anteriores pueden haber cambiado.", quota: "Se alcanzó el límite de solicitudes de USGS; hay un reintento programado.",
    limited: "Algunos datos o metadatos de estaciones no se pudieron incluir." },
};

export function usgsReadingState(reading, now = Date.now()) {
  const expected = { "00065": ["ft", "local_gage_zero"], "00060": ["ft^3/s", "discharge"] }[reading.parameterCode];
  const age = now - Date.parse(reading.observedAt);
  if (!expected || reading.units !== expected[0] || reading.reference !== expected[1] || !Number.isFinite(reading.value) ||
      !Number.isFinite(age) || age < -300000 || age > 24 * 3600000) return "unavailable";
  return reading.status === "stale" || age > 2 * 3600000 ? "stale" : "ok";
}

function stationState(station) {
  const states = station.readings.map((reading) => usgsReadingState(reading));
  return states.includes("ok") ? "ok" : states.includes("stale") ? "stale" : "unavailable";
}

export function usgsStatus(data, lang) {
  const t = TEXT[lang] ?? TEXT.en;
  if (!data) return t.loading;
  return [t.title, ...["miami-dade", "broward"].map((county) => {
    const body = data.counties[county];
    let status = body?.status ?? "unavailable";
    const stations = body?.stations ?? [];
    if (status === "ok" && stations.length) {
      const states = stations.map(stationState);
      if (states.every((state) => state === "unavailable")) status = "unavailable";
      else if (states.every((state) => state === "stale")) status = "stale";
      else if (states.some((state) => state !== "ok")) status = "partial";
    }
    return `${county === "broward" ? "Broward" : "Miami-Dade"}: ${t[status] ?? t.unavailable} · ${stations.length} ${t.stations}${body?.rateLimited ? ` · ${t.quota}` : ""}`;
  })].join(" · ");
}

function timeNode(doc, value, lang) {
  const node = doc.createElement("time");
  node.dateTime = value;
  node.textContent = `${new Intl.DateTimeFormat(lang, { dateStyle: "medium", timeStyle: "short", timeZone: "America/New_York" }).format(new Date(value))} · America/New_York`;
  return node;
}

export function usgsDetails(doc, station, lang) {
  const t = TEXT[lang] ?? TEXT.en;
  const box = doc.createElement("div");
  box.className = "usgs-water-detail";
  const title = doc.createElement("strong");
  title.textContent = station.name;
  box.append(title);
  const paragraph = (value) => {
    const p = doc.createElement("p");
    p.textContent = value;
    box.append(p);
    return p;
  };
  paragraph(`${station.id} · ${station.county === "broward" ? "Broward" : "Miami-Dade"}`);
  if (station.refreshFailed) paragraph(t.failed);
  if (station.coverageLimited) paragraph(t.limited);
  if (!station.readings.length) paragraph(t.unavailable);
  for (const reading of station.readings) {
    const heading = doc.createElement("h4");
    heading.textContent = `${t[reading.parameterCode] ?? reading.parameterCode}${reading.sublocation ? ` · ${reading.sublocation}` : ""}`;
    box.append(heading);
    const status = usgsReadingState(reading);
    const line = paragraph(["ok", "stale"].includes(status) ? `${reading.value.toFixed(2)} ${reading.units === "ft^3/s" ? "ft³/s" : "ft"} · ${t[status]}` : t.unavailable);
    line.className = "usgs-reading-value";
    paragraph(t[reading.reference] ?? "");
    paragraph(`${t[reading.quality] ?? t.unknown}${reading.quality === "unknown" ? ` (${reading.approvalStatus})` : ""}`);
    if (reading.qualifiers.length) paragraph(`${t.qualifiers}: ${reading.qualifiers.join(", ")}`);
    if (Number.isFinite(Date.parse(reading.observedAt))) paragraph("").append(`${t.observed}: `, timeNode(doc, reading.observedAt, lang));
    if (reading.description) paragraph(reading.description);
    paragraph(`${t.series}: ${reading.seriesId}`);
  }
  if (station.retrievedAt && Number.isFinite(Date.parse(station.retrievedAt))) paragraph("").append(`${t.retrieved}: `, timeNode(doc, station.retrievedAt, lang));
  paragraph(t.note);
  const link = doc.createElement("a");
  link.href = `https://waterdata.usgs.gov/monitoring-location/${encodeURIComponent(station.id)}/`;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.textContent = t.source;
  box.append(link);
  return box;
}

export function createUsgsOverlay(L, map, popup) {
  const group = L.layerGroup(), markers = new Map(), current = new Map();
  const icon = L.divIcon({ className: "usgs-water-pin", html: '<span aria-hidden="true">G</span>',
    iconSize: [24, 24], iconAnchor: [12, 12], popupAnchor: [0, -10] });
  let drawn = "";
  return (data, { visible, lang }) => {
    if (!visible || !data) { group.remove(); return; }
    const key = JSON.stringify([lang, data, data.stations.map((station) => station.readings.map((reading) => usgsReadingState(reading)))]);
    if (key !== drawn) {
      const ids = new Set(data.stations.map((station) => station.id));
      for (const [id, marker] of markers) {
        if (!ids.has(id)) { group.removeLayer(marker); markers.delete(id); current.delete(id); }
      }
      for (const station of data.stations) {
        current.set(station.id, station);
        if (!markers.has(station.id)) {
          markers.set(station.id, L.marker([station.lat, station.lon], { icon, title: `USGS · ${station.name}`, alt: `USGS · ${station.name}`, keyboard: true })
            .bindPopup(() => popup(current.get(station.id)), { autoPan: true, autoPanPadding: [10, 10],
              maxWidth: Math.max(120, Math.min(300, map.getSize().x - 70)),
              maxHeight: Math.max(80, Math.min(320, map.getSize().y - 65)) }).addTo(group));
        } else {
          markers.get(station.id).setLatLng([station.lat, station.lon]);
          if (markers.get(station.id).isPopupOpen()) markers.get(station.id).setPopupContent(popup(station));
        }
      }
      drawn = key;
    }
    if (!map.hasLayer(group)) group.addTo(map);
  };
}
