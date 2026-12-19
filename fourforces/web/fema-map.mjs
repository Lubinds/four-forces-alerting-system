import { addZonePatterns, renderZoneLegend, zoneFamily, zoneLabel, zoneStyle } from "./fema-legend.mjs";

const messages = {
  en: {
    off: "Effective FEMA maps show flood risk.", loading: "Loading FEMA zones…",
    zoom_in: "Zoom in to load flood-zone boundaries.", ok: "Effective FEMA flood zones for Miami-Dade and Broward.",
    empty: "FEMA returned no zones in this view. Coverage may be missing.",
    partial: "FEMA coverage is incomplete in this view. Zoom in to check a smaller area.",
    unavailable: "FEMA zones are unavailable. Move the map or switch the layer off and on to retry.",
    zone: "FEMA zone", unknown: "Unknown", source: "FEMA Map Service Center",
    panel: "FIRM panel at the selected point", effective: "Panel effective date",
    panelLoading: "Checking the panel date…", panelEmpty: "FEMA returned no panel at this point.",
    panelUnavailable: "The FEMA panel lookup is unavailable.", panelPartial: "FEMA returned a partial list of panels.",
    overview: "Blue shows the largest high-risk FEMA flood areas: light blue A zones, dark blue coastal V zones. This is mapped risk, not current flooding. Zoom in for exact zones and panel dates.",
    overview_loading: "Preparing the high-risk flood zone overview…",
    overview_stale: "High-risk FEMA flood zones (A and V) from an older copy, because the update failed. Zoom in for exact zones.",
    overview_partial: "The high-risk overview is missing part of the map. Zoom in for exact zones.",
    overview_unavailable: "The high-risk overview is unavailable. Zoom in to load exact zones.",
  },
  es: {
    off: "Los mapas vigentes de FEMA muestran el riesgo de inundación.", loading: "Cargando zonas de FEMA…",
    zoom_in: "Acerca el mapa para cargar los límites de las zonas.", ok: "Zonas de inundación vigentes de FEMA para Miami-Dade y Broward.",
    empty: "FEMA no devolvió zonas en esta vista. Puede faltar cobertura.",
    partial: "La cobertura de FEMA está incompleta. Acerca el mapa para consultar una zona más pequeña.",
    unavailable: "Las zonas de FEMA no están disponibles. Mueve el mapa o reactiva la capa para reintentar.",
    zone: "Zona FEMA", unknown: "Desconocida", source: "Centro de Mapas de FEMA",
    panel: "Panel FIRM en el punto seleccionado", effective: "Fecha de vigencia del panel",
    panelLoading: "Consultando la fecha del panel…", panelEmpty: "FEMA no devolvió un panel en este punto.",
    panelUnavailable: "La consulta del panel de FEMA no está disponible.", panelPartial: "FEMA devolvió una lista parcial de paneles.",
    overview: "El azul muestra las mayores zonas de alto riesgo de inundación de FEMA: azul claro para las zonas A y azul oscuro para las zonas costeras V. Es riesgo cartografiado, no inundación actual. Acerca el mapa para ver las zonas exactas y las fechas de los paneles.",
    overview_loading: "Preparando la vista general de zonas de alto riesgo…",
    overview_stale: "Zonas de alto riesgo de FEMA (A y V) de una copia anterior, porque la actualización falló. Acerca el mapa para ver las zonas exactas.",
    overview_partial: "A la vista general de alto riesgo le falta parte del mapa. Acerca el mapa para ver las zonas exactas.",
    overview_unavailable: "La vista general de alto riesgo no está disponible. Acerca el mapa para cargar las zonas exactas.",
  },
};

async function showFirmPanels(output, point, county, language, signal) {
  const t = messages[language];
  const query = new URLSearchParams({
    county, point: `${point.lng.toFixed(7)},${point.lat.toFixed(7)}`,
  });
  try {
    const response = await fetch(`/api/flood-panels?${query}`, { signal });
    if (!response.ok) throw new Error("FEMA panel request failed");
    const result = await response.json();
    if (signal.aborted) return;
    output.replaceChildren();
    if (result.status === "partial") output.textContent = t.panelPartial;
    else if (!result.panels.length) output.textContent = t.panelEmpty;
    for (const panel of result.panels) {
      const row = document.createElement("p");
      const date = document.createElement("time");
      date.dateTime = panel.effectiveDate || "";
      date.textContent = panel.effectiveDate
        ? new Date(`${panel.effectiveDate}T00:00:00Z`).toLocaleDateString(language === "es" ? "es-US" : "en-US", {
          year: "numeric", month: "short", day: "numeric", timeZone: "UTC",
        })
        : t.unknown;
      row.append(`${t.panel} · ${panel.id}`, document.createElement("br"), `${t.effective} · `, date);
      output.append(row);
    }
  } catch {
    if (!signal.aborted) output.textContent = t.panelUnavailable;
  }
}

function bindZonePopup(feature, path, controls) {
  const props = feature.properties;
  const panels = document.createElement("div");
  panels.className = "fema-panel-dates";
  panels.setAttribute("role", "status");
  path.bindPopup(() => {
    const t = messages[controls.language()];
    const detail = document.createElement("div");
    const name = document.createElement("strong");
    name.textContent = `${t.zone} ${props.zone || t.unknown}`;
    const subtype = document.createElement("p");
    subtype.textContent = props.subtype || "";
    const category = document.createElement("p");
    category.className = "fema-zone-category";
    category.textContent = zoneLabel(props, controls.language());
    const link = document.createElement("a");
    link.href = "https://msc.fema.gov/portal/home";
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = t.source;
    detail.append(name, category);
    if (subtype.textContent) detail.append(subtype);
    detail.append(panels, link);
    return detail;
  }, { className: "fema-detail" });

  let request;
  path.on("popupopen", ({popup}) => {
    request?.abort();
    request = new AbortController();
    const language = controls.language();
    panels.textContent = messages[language].panelLoading;
    const { signal } = request;
    void showFirmPanels(panels, popup.getLatLng(), props.county, language, signal).then(() => {
      if (!signal.aborted) popup.update();
    });
  });
  path.on("popupclose", () => request?.abort());

  if (!Array.isArray(props.point)) return;
  path.on("add", () => {
    const target = path.getElement();
    if (!target) return;
    target.setAttribute("tabindex", "0");
    target.setAttribute("role", "button");
    target.setAttribute("aria-label", `${messages[controls.language()].zone} ${props.zone || ""}`);
    target.addEventListener("keydown", (event) => {
      if (!["Enter", " "].includes(event.key)) return;
      event.preventDefault();
      event.stopPropagation();
      const [lon, lat] = props.point;
      path.openPopup([lat, lon]);
    });
  });
}

export function femaMap(leaflet, map, controls) {
  const pane = map.createPane("fema");
  const renderer = leaflet.svg({ pane: "fema" }).addTo(map);
  addZonePatterns(pane.querySelector("svg"), "map");
  const group = leaflet.geoJSON(null, {
    pane: "fema", renderer, style: (feature) => zoneStyle(feature.properties),
    filter: (feature) => zoneFamily(feature.properties) !== null, // Only the zone types in the legend.
    onEachFeature: (feature, path) => bindZonePopup(feature, path, controls),
  }).addTo(map);
  // County-wide views draw a simplified copy of the high-risk zones; it is not clickable.
  const overview = leaflet.geoJSON(null, {
    pane: "fema", renderer, interactive: false,
    // Soft blue fills without outlines, so streets and names stay readable; NWS warnings stay as lines on top.
    style: (feature) => {
      const coastal = feature.properties.zone === "V";
      return { className: `fema-overview fema-zone-${coastal ? "v" : "a"}`, stroke: false,
        fillColor: coastal ? "#2171b5" : "#6baed6", fillOpacity: coastal ? .55 : .45 };
    },
  });
  const overviewData = new Map(); // county → answer, kept for the session.
  let overviewRequest = null, overviewRetry = null;
  const { legend } = controls;
  let timer, nextRefresh, request, key, status = "off", legendLanguage;
  let openPopup, movedWithPopup = false;

  function show(next) {
    status = next;
    controls.status.textContent = messages[controls.language()][status];
  }

  function clear() {
    clearTimeout(timer);
    clearTimeout(nextRefresh);
    request?.abort();
    request = null;
    key = null;
    group.clearLayers();
  }

  async function load(bbox, controller) {
    const results = await Promise.all(controls.counties().map(async (county) => {
      try {
        const query = new URLSearchParams({ county, bbox });
        const response = await fetch(`/api/flood-zones?${query}`, { signal: controller.signal });
        const data = await response.json();
        if (!response.ok || !Array.isArray(data.features) ||
            !["ok", "empty", "partial", "zoom_in"].includes(data.status)) return null;
        return { county, ...data };
      } catch {
        return null;
      }
    }));
    if (controller.signal.aborted) return;
    group.clearLayers();
    const available = results.filter(Boolean);
    if (!available.length) { show("unavailable"); return; }
    for (const data of available) {
      group.addData(data.features.map((feature) => ({
        ...feature, properties: { ...feature.properties, county: data.county },
      })));
    }
    const hasFeatures = available.some((data) => data.features.length);
    const incomplete = available.length < results.length || available.some((data) => data.status === "partial");
    const zoom = available.some((data) => data.status === "zoom_in");
    show(incomplete || (zoom && hasFeatures) ? "partial" : zoom ? "zoom_in" : hasFeatures ? "ok" : "empty");
    if (!zoom || hasFeatures) {
      const delay = Math.max(1000, Math.min(300000, ...available.map((data) => data.refreshAfterMs || 300000)));
      nextRefresh = setTimeout(() => update(true), delay);
    }
  }

  async function loadOverview() {
    const counties = controls.counties().filter((county) => !["ok", "stale"].includes(overviewData.get(county)?.status));
    const answers = await Promise.all(counties.map(async (county) => {
      try {
        const response = await fetch(`/api/flood-risk-overview?${new URLSearchParams({ county })}`);
        const data = await response.json();
        return [county, Array.isArray(data.features) ? data : { status: "unavailable", features: [] }];
      } catch {
        return [county, { status: "unavailable", features: [] }];
      }
    }));
    for (const [county, data] of answers) overviewData.set(county, data);
    overviewRequest = null;
    drawOverview();
    // A snapshot still building, or a failed county, is asked for again shortly.
    if (answers.some(([, data]) => !["ok", "stale"].includes(data.status))) {
      overviewRetry = setTimeout(() => { overviewRetry = null; update(); }, 5000);
    }
  }

  function drawOverview() {
    if (!overviewShown()) return;
    overview.clearLayers();
    const answers = controls.counties().map((county) => overviewData.get(county)).filter(Boolean);
    for (const data of answers) overview.addData(data.features);
    overview.addTo(map);
    const states = answers.map((data) => data.status);
    show(!states.length || states.every((s) => s === "loading") ? "overview_loading"
      : states.every((s) => s === "unavailable") ? "overview_unavailable"
      : states.some((s) => s !== "ok" && s !== "stale") ? (states.some((s) => s === "loading") ? "overview_loading" : "overview_partial")
      : states.includes("stale") ? "overview_stale" : "overview");
  }

  let wide = false;
  const overviewShown = () => controls.checkbox.checked && wide;

  function showOverview() {
    if (overviewRequest || overviewRetry) { drawOverview(); return; }
    const missing = controls.counties().some((county) => !["ok", "stale"].includes(overviewData.get(county)?.status));
    if (missing) {
      overviewRequest = loadOverview();
      if (!overviewData.size) show("overview_loading");
    }
    drawOverview();
  }

  function hideOverview() {
    overview.clearLayers();
    overview.remove();
  }

  function update(refresh = false) {
    // Known high-risk zones show under every element, not only Water.
    controls.panel.hidden = false;
    legend.hidden = !controls.checkbox.checked;
    const language = controls.language();
    if (legendLanguage !== language) {
      renderZoneLegend(legend, language);
      legendLanguage = language;
    }
    show(status); // Refresh the localized status even when the viewport is unchanged.
    group.eachLayer((path) => {
      const target = path.getElement();
      if (target?.getAttribute("role") === "button") {
        const t = messages[controls.language()];
        target.setAttribute("aria-label", `${t.zone} ${path.feature.properties.zone || t.unknown}`);
      }
    });
    if (!controls.checkbox.checked || !controls.allowed()) {
      clear();
      hideOverview();
      show("off");
      return;
    }
    const bounds = map.getBounds();
    const bbox = [bounds.getWest(), bounds.getSouth(), bounds.getEast(), bounds.getNorth()].map(n => n.toFixed(5));
    wide = bounds.getEast() - bounds.getWest() > .44 || bounds.getNorth() - bounds.getSouth() > .44;
    if (wide) {
      clear();
      showOverview();
      return;
    }
    hideOverview();
    const query = bbox.join(",");
    if (query === key && !refresh) return;
    clear();
    key = query;
    show("loading");
    const controller = new AbortController();
    request = controller;
    timer = setTimeout(() => load(query, controller), 250);
  }

  controls.checkbox.addEventListener("change", () => update());
  map.on("popupopen", ({ popup }) => {
    if (popup.options.className === "fema-detail") openPopup = popup;
  });
  map.on("popupclose", ({ popup }) => {
    if (openPopup !== popup) return;
    openPopup = null;
    // Autopan may change the viewport. Keep the open popup and its zone until the user closes it.
    if (movedWithPopup) setTimeout(update, 0);
    movedWithPopup = false;
  });
  map.on("moveend", () => {
    if (openPopup) movedWithPopup = true;
    else update();
  });
  update();
  return { update, clear };
}
