// NOAA station points share the Coastal flooding & storm surge topic.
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
  box.append(note, link);
  return box;
}

export function noaaStatus(data, lang) {
  const t = TEXT[lang] ?? TEXT.en;
  if (!data) return t.loading;
  const labels = LABELS[lang] ?? LABELS.en;
  return [t.title, ...["miami-dade", "broward"].map((county) => {
    const station = data.stations.find((item) => item.county === county);
    return `${county === "broward" ? "Broward" : "Miami-Dade"}: ${labels[station ? observationState(station) : "unavailable"]}`;
  })].join(" · ");
}

export function createNoaaOverlay(L, map, popup) {
  const group = L.layerGroup();
  const icon = L.divIcon({ className: "noaa-water-pin", html: '<span aria-hidden="true">≈</span>',
    iconSize: [24, 24], iconAnchor: [12, 12], popupAnchor: [0, -10] });
  let drawn = "";
  return (data, { visible, lang }) => {
    if (!visible || !data) { group.remove(); return; }
    const key = JSON.stringify([lang, data, data.stations.map((station) => observationState(station))]);
    if (key !== drawn) {
      group.clearLayers();
      for (const station of data.stations) {
        L.marker([station.lat, station.lon], { icon, title: `NOAA · ${station.name}`, alt: `NOAA · ${station.name}`, keyboard: true })
          .bindPopup(() => popup(station), { autoPan: false }).addTo(group);
      }
      drawn = key;
    }
    if (!map.hasLayer(group)) group.addTo(map);
  };
}
