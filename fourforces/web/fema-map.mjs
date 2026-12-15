const messages = {
  en: {
    off: "Effective FEMA maps show flood risk.", loading: "Loading FEMA zones…",
    zoom_in: "Zoom in to load flood-zone boundaries.", ok: "Effective FEMA flood zones for the selected county.",
    empty: "FEMA returned no zones in this view. Coverage may be missing.",
    partial: "Only some FEMA zones are shown. Zoom in for a smaller view.",
    unavailable: "FEMA zones are unavailable. Move the map or switch the layer off and on to retry.",
    zone: "FEMA zone", unknown: "Unknown", source: "FEMA Map Service Center",
  },
  es: {
    off: "Los mapas vigentes de FEMA muestran el riesgo de inundación.", loading: "Cargando zonas de FEMA…",
    zoom_in: "Acerca el mapa para cargar los límites de las zonas.", ok: "Zonas de inundación vigentes de FEMA para el condado seleccionado.",
    empty: "FEMA no devolvió zonas en esta vista. Puede faltar cobertura.",
    partial: "Solo se muestran algunas zonas de FEMA. Acerca el mapa para ver una zona más pequeña.",
    unavailable: "Las zonas de FEMA no están disponibles. Mueve el mapa o reactiva la capa para reintentar.",
    zone: "Zona FEMA", unknown: "Desconocida", source: "Centro de Mapas de FEMA",
  },
};

export function femaMap(leaflet, map, controls) {
  map.createPane("fema");
  const group = leaflet.geoJSON(null, {
    pane: "fema", className: "fema-zone", color: "#70419e", weight: 2, fillOpacity: 0.16,
    onEachFeature: (feature, path) => path.bindPopup(() => {
      const t = messages[controls.language()];
      const detail = document.createElement("div");
      const name = document.createElement("strong");
      name.textContent = `${t.zone} ${feature.properties.zone || t.unknown}`;
      const subtype = document.createElement("p");
      subtype.textContent = feature.properties.subtype || "";
      const link = document.createElement("a");
      link.href = "https://msc.fema.gov/portal/home";
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = t.source;
      detail.append(name, subtype, link);
      return detail;
    }, { autoPan: false }),
  }).addTo(map);
  let timer, request, key, status = "off";

  function show(next) {
    status = next;
    controls.status.textContent = messages[controls.language()][status];
  }

  function clear() {
    clearTimeout(timer);
    request?.abort();
    request = null;
    key = null;
    group.clearLayers();
  }

  async function load(query, controller) {
    try {
      const response = await fetch(`/api/flood-zones?${query}`, { signal: controller.signal });
      const data = await response.json();
      if (controller.signal.aborted) return;
      if (!response.ok) { show("unavailable"); return; }
      group.addData(data.features);
      show(data.status);
    } catch {
      if (!controller.signal.aborted) { group.clearLayers(); show("unavailable"); }
    }
  }

  function update() {
    controls.panel.hidden = !controls.inWater();
    show(status); // Refresh the localized status even when the viewport is unchanged.
    if (controls.panel.hidden || !controls.checkbox.checked) {
      clear();
      show("off");
      return;
    }
    const bounds = map.getBounds();
    const bbox = [bounds.getWest(), bounds.getSouth(), bounds.getEast(), bounds.getNorth()].map(n => n.toFixed(5));
    if (bounds.getEast() - bounds.getWest() > .44 || bounds.getNorth() - bounds.getSouth() > .44) {
      clear();
      show("zoom_in");
      return;
    }
    const query = new URLSearchParams({ county: controls.county(), bbox: bbox.join(",") }).toString();
    if (query === key) return;
    clear();
    key = query;
    show("loading");
    const controller = new AbortController();
    request = controller;
    timer = setTimeout(() => load(query, controller), 250);
  }

  controls.checkbox.addEventListener("change", update);
  map.on("moveend", update);
  update();
  return { update, clear };
}
