// NOAA station points are an opt-in Water sub-item, separate from searched topics.
const TEXT = {
  en: { title: "NOAA coastal water levels", loading: "Loading NOAA observations…",
    note: "Measurement at this coastal station; not street flood depth.", source: "Open NOAA station", unavailable: "Observation unavailable" },
  es: { title: "Niveles de agua costeros de NOAA", loading: "Cargando observaciones de NOAA…",
    note: "Medición en esta estación costera; no es profundidad de inundación en calles.", source: "Abrir estación de NOAA", unavailable: "Observación no disponible" },
};

const LABELS = {
  en: { ok: "recent observation", stale: "outdated / refresh failed", empty: "no recent observation", unavailable: "unavailable",
    observed: "Observed level", time: "Observed", retrieved: "Retrieved", preliminary: "Preliminary", verified: "Verified",
    flags: "NOAA quality flags", flagged: "NOAA quality indicators are set; review the source.", failed: "The last refresh failed.", datum: "MLLW: Mean Lower Low Water; a station reference level." },
  es: { ok: "observación reciente", stale: "desactualizada / actualización fallida", empty: "sin observación reciente", unavailable: "no disponible",
    observed: "Nivel observado", time: "Observado", retrieved: "Consultado", preliminary: "Preliminar", verified: "Verificado",
    flags: "Indicadores de calidad de NOAA", flagged: "NOAA incluye indicadores de calidad; consulte la fuente.", failed: "La última actualización falló.", datum: "MLLW: bajamar media inferior; referencia de la estación." },
};

const TIDES = {
  en: { title: "Upcoming tide predictions", high: "High tide", low: "Low tide", loading: "Loading tide predictions…",
    ok: "Astronomical tide predictions", stale: "Predictions outdated / refresh failed", empty: "No upcoming tides returned",
    unavailable: "Tide predictions unavailable", through: "Coverage through", retrieved: "Predictions retrieved",
    note: "Predicted tides are not observations. Weather and storm surge can change actual water levels.", link: "NOAA tide predictions" },
  es: { title: "Próximas mareas previstas", high: "Pleamar", low: "Bajamar", loading: "Cargando predicciones de mareas…",
    ok: "Predicciones de mareas astronómicas", stale: "Predicciones desactualizadas / actualización fallida", empty: "Sin próximas mareas en la respuesta",
    unavailable: "Predicciones de mareas no disponibles", through: "Cobertura hasta", retrieved: "Predicciones consultadas",
    note: "Las mareas previstas no son observaciones. El tiempo y la marejada pueden cambiar el nivel real del agua.", link: "Predicciones de mareas de NOAA" },
};

export function predictionView(data, now = Date.now(), stationId) {
  if (data === undefined) return { status: "loading", events: [] };
  const bad = { status: "unavailable", events: [] };
  if (!data || !["ok", "stale", "empty"].includes(data.status) || data.units !== "m" || data.datum !== "MLLW" ||
      (stationId && data.stationId !== stationId) || !Array.isArray(data.events)) return bad;
  const retrieved = Date.parse(data.retrievedAt), through = Date.parse(data.validThrough), start = Date.parse(data.startsAt);
  const age = now - retrieved;
  if (![retrieved, through, start].every(Number.isFinite) || age < -300000 || age > 6 * 3600000 || through <= now || start > now || through <= start) return bad;
  if (data.events.some((event) => !Number.isFinite(event.value) || !["high", "low"].includes(event.type) ||
      !Number.isFinite(Date.parse(event.at)) || Date.parse(event.at) < start || Date.parse(event.at) > through)) return bad;
  const events = data.events.filter((event) => Date.parse(event.at) > now).sort((a, b) => Date.parse(a.at) - Date.parse(b.at));
  return { status: data.status === "stale" || data.refreshFailed || age > 3600000 ? "stale" : events.length ? "ok" : "empty", events };
}

function tideDetails(doc, station, lang) {
  const t = TIDES[lang] ?? TIDES.en;
  const data = station.predictions;
  const view = predictionView(data, Date.now(), station.id);
  const section = doc.createElement("section");
  section.className = "noaa-tides";
  const title = doc.createElement("h4");
  title.textContent = t.title;
  const status = doc.createElement("p");
  status.textContent = t[view.status];
  section.append(title, status);
  if (["ok", "stale", "empty"].includes(view.status)) {
    const list = doc.createElement("ul");
    for (const event of view.events) {
      const item = doc.createElement("li");
      item.append(`${t[event.type]} · ${event.value.toFixed(3)} m · MLLW · `, tideTime(doc, event.at, lang));
      list.append(item);
    }
    if (!view.events.length && view.status === "stale") {
      const empty = doc.createElement("li");
      empty.textContent = t.empty;
      list.append(empty);
    }
    section.append(list);
    for (const [label, value] of [[t.through, data.validThrough], [t.retrieved, data.retrievedAt]]) {
      const line = doc.createElement("p");
      line.append(`${label}: `, tideTime(doc, value, lang));
      section.append(line);
    }
  }
  const note = doc.createElement("p");
  note.textContent = t.note;
  const link = doc.createElement("a");
  link.href = `https://tidesandcurrents.noaa.gov/noaatidepredictions.html?id=${station.id}`;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.textContent = t.link;
  section.append(note, link);
  return section;
}

function tideTime(doc, value, lang) {
  const time = doc.createElement("time");
  time.dateTime = value;
  time.dataset.source = "prediction";
  time.textContent = `${new Intl.DateTimeFormat(lang, { dateStyle: "medium", timeStyle: "short", timeZone: "America/New_York" }).format(new Date(value))} · America/New_York`;
  return time;
}

export function observationState(station, now = Date.now()) {
  const observation = station.observation;
  if (!observation) return station.status === "empty" ? "empty" : "unavailable";
  const age = now - Date.parse(observation.observedAt);
  if (!Number.isFinite(age) || age < -300000 || age > 2 * 3600000 || !Number.isFinite(observation.value) ||
      observation.units !== "m" || observation.datum !== "MLLW") return "unavailable";
  return station.status === "stale" || age > 30 * 60000 ? "stale" : "ok";
}

export function noaaDetails(doc, station, lang) {
  const t = TEXT[lang] ?? TEXT.en;
  const box = doc.createElement("div");
  box.className = "noaa-water-detail";
  const title = doc.createElement("strong");
  title.textContent = `${station.name} · NOAA ${station.id}`;
  const county = doc.createElement("p");
  county.textContent = station.county === "broward" ? "Broward" : "Miami-Dade";
  const note = doc.createElement("p");
  note.textContent = t.note;
  const link = doc.createElement("a");
  link.href = `https://tidesandcurrents.noaa.gov/waterlevels.html?id=${station.id}`;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.textContent = t.source;
  box.append(title, county);
  const labels = LABELS[lang] ?? LABELS.en;
  const status = observationState(station);
  const statusLine = doc.createElement("p");
  statusLine.textContent = labels[status];
  box.append(statusLine);
  const observation = station.observation;
  if (observation && ["ok", "stale"].includes(status)) {
    const reading = doc.createElement("p");
    reading.textContent = `${labels.observed}: ${observation.value.toFixed(3)} m · MLLW`;
    const quality = doc.createElement("p");
    quality.textContent = `${labels[observation.quality] ?? observation.quality} · ${labels.flags}: ${(observation.flags ?? []).join(",")}`;
    box.append(reading, quality);
    if (observation.qualityFlagged) {
      const flagged = doc.createElement("p");
      flagged.textContent = labels.flagged;
      box.append(flagged);
    }
    for (const [label, value] of [[labels.time, observation.observedAt], [labels.retrieved, station.retrievedAt]]) {
      if (!value || !Number.isFinite(Date.parse(value))) continue;
      const line = doc.createElement("p");
      const time = doc.createElement("time");
      time.dataset.source = "observation";
      time.dateTime = value;
      time.textContent = new Intl.DateTimeFormat(lang, { dateStyle: "medium", timeStyle: "short", timeZone: "America/New_York" }).format(new Date(value));
      line.append(`${label}: `, time, " · America/New_York");
      box.append(line);
    }
    const datum = doc.createElement("p");
    datum.textContent = labels.datum;
    box.append(datum);
  }
  if (station.refreshFailed) {
    const failed = doc.createElement("p");
    failed.textContent = labels.failed;
    box.append(failed);
  }
  box.append(note, link, tideDetails(doc, station, lang));
  return box;
}

export function noaaStatus(data, lang) {
  const t = TEXT[lang] ?? TEXT.en;
  if (!data) return t.loading;
  const labels = LABELS[lang] ?? LABELS.en;
  return [t.title, ...["miami-dade", "broward"].map((county) => {
    const station = data.stations.find((item) => item.county === county);
    const tideState = station ? predictionView(station.predictions, Date.now(), station.id).status : "unavailable";
    return `${county === "broward" ? "Broward" : "Miami-Dade"}: ${labels[station ? observationState(station) : "unavailable"]} / ${TIDES[lang]?.[tideState] ?? TIDES.en[tideState]}`;
  })].join(" · ");
}

export function createNoaaOverlay(L, map, popup) {
  const group = L.layerGroup();
  const icon = L.divIcon({ className: "noaa-water-pin", html: '<span aria-hidden="true">≈</span>',
    iconSize: [24, 24], iconAnchor: [12, 12], popupAnchor: [0, -10] });
  const markers = new Map(), current = new Map();
  let drawn = "";
  return (data, { visible, lang }) => {
    if (!visible || !data) { group.remove(); return; }
    const key = JSON.stringify([lang, data, data.stations.map((station) => [observationState(station), predictionView(station.predictions)])]);
    if (key !== drawn) {
      const ids = new Set(data.stations.map((station) => station.id));
      for (const [id, marker] of markers) {
        if (!ids.has(id)) { group.removeLayer(marker); markers.delete(id); current.delete(id); }
      }
      for (const station of data.stations) {
        current.set(station.id, station);
        if (!markers.has(station.id)) {
          markers.set(station.id, L.marker([station.lat, station.lon], { icon, title: `NOAA · ${station.name}`, alt: `NOAA · ${station.name}`, keyboard: true })
            .bindPopup(() => popup(current.get(station.id)), { autoPan: true, autoPanPadding: [10, 10],
              maxWidth: Math.max(120, Math.min(300, map.getSize().x - 70)),
              maxHeight: Math.max(80, Math.min(320, map.getSize().y - 65)) }).addTo(group));
        } else if (markers.get(station.id).isPopupOpen()) {
          markers.get(station.id).setPopupContent(popup(station));
        }
      }
      drawn = key;
    }
    if (!map.hasLayer(group)) group.addTo(map);
  };
}
