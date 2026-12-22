// Approximate north-aligned satellite pixels and centroids, not fire boundaries.
const TEXT = {
  en: { title: "NASA satellite thermal detections", loading: "Loading satellite detections…", ok: "detections returned", empty: "no detections returned in the past 24 hours",
    partial: "incomplete coverage", stale: "previous detections / refresh failed", unavailable: "unavailable", not_configured: "NASA FIRMS access is not configured",
    summary: "Past 24 h · Shaded approximate pixels. Open a detection to zoom to its footprint. No detections does not mean no fire.", count: "detections", unassigned: "unassigned detections (not mapped)", low: "Low", nominal: "Nominal", high: "High", confidence: "Detection confidence",
    observed: "Satellite acquisition", retrieved: "Retrieved", pixel: "Pixel scan × track", source: "Open NASA FIRMS", failed: "Refresh failed; retained detection.",
    note: "Approximate satellite pixel center, nominal resolution 375 m. County refers to the center, not the entire pixel. Thermal anomalies are not confirmed wildfires or fire boundaries. Clouds and satellite overpass gaps can hide fires. No detections does not mean no fire.",
    footprint: "Approximate satellite pixel footprint", zoom: "Zoom to pixel footprint",
    approximation: "Shading is a north-aligned approximation using the reported scan/track size. Satellite pixel orientation is unavailable; this is not a fire perimeter.",
    noFootprint: "Pixel dimensions unavailable; only the detection center is shown.",
    quality: "Confidence describes detection quality, not wildfire probability. FRP is pixel-integrated radiative power, not fire size.", day: "Day", night: "Night" },
  es: { title: "Detecciones térmicas satelitales de NASA", loading: "Cargando detecciones satelitales…", ok: "detecciones recibidas", empty: "sin detecciones recibidas en las últimas 24 horas",
    partial: "cobertura incompleta", stale: "detecciones anteriores / actualización fallida", unavailable: "no disponible", not_configured: "El acceso a NASA FIRMS no está configurado",
    summary: "Últimas 24 h · Píxeles aproximados sombreados. Abre una detección para acercarte a su huella. Sin detecciones no significa sin incendios.", count: "detecciones", unassigned: "detecciones sin condado (no mostradas)", low: "Baja", nominal: "Nominal", high: "Alta", confidence: "Confianza de detección",
    observed: "Adquisición satelital", retrieved: "Consultado", pixel: "Píxel: barrido × trayectoria", source: "Abrir NASA FIRMS", failed: "Actualización fallida; detección anterior.",
    note: "Centro aproximado de un píxel satelital, resolución nominal de 375 m. El condado corresponde al centro, no a todo el píxel. Las anomalías térmicas no son incendios confirmados ni perímetros. Las nubes y los intervalos entre pasadas pueden ocultar incendios. Sin detecciones no significa sin incendios.",
    footprint: "Huella aproximada del píxel satelital", zoom: "Acercar a la huella del píxel",
    approximation: "El sombreado aproxima un píxel alineado al norte con las dimensiones de barrido y trayectoria. La orientación satelital no está disponible; no es un perímetro de incendio.",
    noFootprint: "Dimensiones del píxel no disponibles; solo se muestra el centro de detección.",
    quality: "La confianza describe la calidad de detección, no la probabilidad de incendio. FRP es la potencia radiativa integrada del píxel, no el tamaño del incendio.", day: "Día", night: "Noche" },
};

export function currentDetections(data, now = Date.now()) {
  return (data?.detections ?? []).filter((row) => {
    const age = now - Date.parse(row.observedAt);
    return Number.isFinite(age) && age >= -300000 && age < 86400000 && Date.parse(row.expiresAt) > now &&
      Number.isFinite(row.lat) && Number.isFinite(row.lon) && row.lat >= 25.12 && row.lat <= 26.36 && row.lon >= -80.88 && row.lon <= -80.05;
  });
}

// Small local tangent-plane approximation on a mean-radius Earth. Dimensions
// remain physical km at every zoom; scan is drawn east/west, track north/south.
// FIRMS CSV has no pixel bearing, so this is deliberately not an exact footprint.
export function pixelBounds(row) {
  if (![row.lat, row.lon, row.scanKm, row.trackKm].every(Number.isFinite) ||
      row.lat < 25.12 || row.lat > 26.36 || row.lon < -80.88 || row.lon > -80.05 ||
      row.scanKm < 0.001 || row.scanKm > 10 || row.trackKm < 0.001 || row.trackKm > 10) return null;
  const degrees = 180 / Math.PI, radiusKm = 6371.0088;
  const halfLat = row.trackKm / (2 * radiusKm) * degrees;
  const halfLon = row.scanKm / (2 * radiusKm * Math.cos(row.lat / degrees)) * degrees;
  return [[row.lat - halfLat, row.lon - halfLon], [row.lat + halfLat, row.lon + halfLon]];
}

export function firmsStatus(data, lang) {
  const t = TEXT[lang] ?? TEXT.en;
  if (!data) return t.loading;
  const counties = ["miami-dade", "broward"].map((county) => {
    const body = data.counties[county], count = currentDetections(body).length;
    let status = body?.status ?? "unavailable";
    if (!count && status === "ok") status = "empty";
    if (!count && status === "stale") status = "unavailable";
    const unassigned = currentDetections({ detections: body?.unassigned }).length;
    return `${county === "broward" ? "Broward" : "Miami-Dade"}: ${t[status] ?? t.unavailable} · ${count} ${t.count}${unassigned ? ` · ${unassigned} ${t.unassigned}` : ""}`;
  });
  return [t.title, ...counties, t.summary].join(" · ");
}

export function firmsDetails(doc, row, lang, onZoom) {
  const t = TEXT[lang] ?? TEXT.en, box = doc.createElement("div");
  box.className = "firms-fire-detail";
  const paragraph = (value) => { const p = doc.createElement("p"); p.textContent = value; box.append(p); return p; };
  const heading = doc.createElement("strong"); heading.textContent = t.title; box.append(heading);
  paragraph(`${row.county === "broward" ? "Broward" : "Miami-Dade"} · ${row.satellite} · VIIRS · ${row.version}`);
  if (row.stale) paragraph(t.failed);
  for (const [label, value] of [[t.observed, row.observedAt], [t.retrieved, row.retrievedAt]]) {
    if (!Number.isFinite(Date.parse(value))) continue;
    const time = doc.createElement("time"); time.dateTime = value;
    time.textContent = `${new Intl.DateTimeFormat(lang, { dateStyle: "medium", timeStyle: "short", timeZone: "America/New_York" }).format(new Date(value))} · America/New_York`;
    paragraph(`${label}: `).append(time);
  }
  paragraph(`${t.confidence}: ${t[row.confidence] ?? row.confidence}`);
  paragraph(`FRP: ${row.frpMw} MW · ${row.daynight === "D" ? t.day : t.night}`);
  if (pixelBounds(row)) {
    paragraph(`${t.pixel}: ${row.scanKm} × ${row.trackKm} km`);
    paragraph(t.approximation);
    if (onZoom) {
      const button = doc.createElement("button");
      button.type = "button"; button.className = "firms-pixel-zoom";
      button.textContent = t.zoom; button.addEventListener("click", onZoom); box.append(button);
    }
  } else paragraph(t.noFootprint);
  paragraph(t.quality); paragraph(t.note);
  const link = doc.createElement("a"); link.href = "https://firms.modaps.eosdis.nasa.gov/map/#d:24hrs;@-80.4,25.8,9z";
  link.textContent = t.source; link.target = "_blank"; link.rel = "noopener noreferrer"; box.append(link);
  return box;
}

export function createFirmsOverlay(L, map, popup, onOpen = () => {}) {
  const group = L.layerGroup(), markers = new Map(), footprints = new Map(), current = new Map();
  const icon = L.divIcon({ className: "firms-fire-pin", html: '<span aria-hidden="true">◆</span>', iconSize: [24, 24], iconAnchor: [12, 12], popupAnchor: [0, -10] });
  const popupOptions = () => ({ autoPan: true, autoPanPadding: [10, 10],
    maxWidth: Math.max(120, Math.min(300, map.getSize().x - 70)), maxHeight: Math.max(80, Math.min(320, map.getSize().y - 65)) });
  const details = (id) => {
    const row = current.get(id), bounds = pixelBounds(row);
    return popup(row, bounds ? () => {
      map.closePopup();
      map.fitBounds(bounds, { padding: [24, 24], maxZoom: 16, animate: false });
      markers.get(id)?.getElement()?.focus({ preventScroll: true });
    } : undefined);
  };
  let drawn = "";
  return (data, { visible, lang }) => {
    if (!visible || !data) { group.remove(); return; }
    const detections = currentDetections(data), key = JSON.stringify([lang, detections]);
    if (key !== drawn) {
      const ids = new Set(detections.map((row) => row.id));
      for (const [id, marker] of markers) if (!ids.has(id)) {
        group.removeLayer(marker); markers.delete(id); current.delete(id);
        if (footprints.has(id)) { group.removeLayer(footprints.get(id)); footprints.delete(id); }
      }
      for (const row of detections) {
        current.set(row.id, row);
        const bounds = pixelBounds(row);
        if (!bounds && footprints.has(row.id)) { group.removeLayer(footprints.get(row.id)); footprints.delete(row.id); }
        if (bounds) {
          const style = { className: "firms-pixel-footprint", color: "#a63c16", fillColor: "#ef7d32", weight: 2,
            opacity: 1, fillOpacity: row.stale ? 0.18 : 0.35, dashArray: row.stale ? "4 3" : null };
          if (!footprints.has(row.id)) footprints.set(row.id, L.rectangle(bounds, style)
            .bindPopup(() => details(row.id), popupOptions()).on("popupopen", onOpen).addTo(group));
          else {
            const footprint = footprints.get(row.id);
            footprint.setBounds(bounds).setStyle(style);
            if (footprint.isPopupOpen()) footprint.setPopupContent(details(row.id));
          }
        }
        if (!markers.has(row.id)) markers.set(row.id, L.marker([row.lat, row.lon], {
          icon, title: `NASA FIRMS · ${row.county} · ${row.satellite}`, alt: `NASA FIRMS · ${row.county} · ${row.satellite}`, keyboard: true,
        }).bindPopup(() => details(row.id), popupOptions()).on("popupopen", onOpen).addTo(group));
        else if (markers.get(row.id).isPopupOpen()) markers.get(row.id).setPopupContent(details(row.id));
      }
      drawn = key;
    }
    if (!map.hasLayer(group)) group.addTo(map);
    for (const [id, footprint] of footprints) {
      const row = current.get(id);
      footprint.getElement()?.setAttribute("aria-label", `${(TEXT[lang] ?? TEXT.en).footprint} · ${row.county} · ${row.satellite}`);
    }
  };
}
