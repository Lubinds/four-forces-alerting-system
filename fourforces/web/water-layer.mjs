// One county overlay. The switch is a user preference, independent of both
// data availability and the search status on each area's marker.
export class WaterLayer {
  visible = false;
  status = "unavailable";
  updatedAt = null;
  features = [];

  startLoading() {
    this.status = "loading";
    this.features = [];
  }

  // Only a successful check, including an empty one, advances the timestamp.
  receive(result) {
    const { features, updatedAt } = result ?? {};
    if (!Array.isArray(features) || typeof updatedAt !== "string" || !Number.isFinite(Date.parse(updatedAt))) {
      this.fail();
      return;
    }
    this.features = features;
    this.status = features.length ? "available" : "empty";
    this.updatedAt = updatedAt;
  }

  fail(updatedAt = this.updatedAt) {
    this.updatedAt = updatedAt;
    this.status = updatedAt ? "stale" : "unavailable";
    this.features = [];
  }

  noCoverage() {
    this.status = "uncovered";
    this.features = [];
    this.updatedAt = null;
  }
}

// Each switch owns a separate GeoJSON group. Reuse paths on language,
// visibility and element changes. Never fit the map to a layer's bounds.
// One line style per alert layer, shared by the map and the FEMA legend.
export const WARNING_STYLES = {
  storms: { color: "#7c3aed", dash: null }, smoke: { color: "#6b7280", dash: "2 6" },
  flood: { color: "#244ec7", dash: null }, coastal: { color: "#04756f", dash: "8 6" }, rip: { color: "#0e7490", dash: "1 6" },
  heat: { color: "#c2410c", dash: null }, wildfire: { color: "#b91c1c", dash: "4 4" },
};

export function createWaterOverlay(leaflet, map, id, popup) {
  const group = leaflet.geoJSON(null, {
    pane: "water", className: `water-${id}`,
    weight: 3, fillOpacity: 0.16,
    color: WARNING_STYLES[id]?.color ?? WARNING_STYLES.flood.color,
    dashArray: WARNING_STYLES[id]?.dash ?? null,
    filter: (feature) => ["Polygon", "MultiPolygon"].includes(feature.geometry?.type),
    onEachFeature: (feature, path) => path.bindPopup(() => popup(feature.properties), { autoPan: false }),
  });
  let drawn = null;
  return (layer, inWater) => {
    if (drawn !== layer.features) {
      group.clearLayers();
      drawn = null;
    }
    if (!inWater || !layer.visible || layer.status !== "available") {
      group.remove();
      return;
    }
    try {
      if (!drawn) {
        group.addData(layer.features);
        drawn = layer.features;
      }
      if (!map.hasLayer(group)) group.addTo(map);
    } catch {
      // A broken boundary must not stop the other overlay or the area picker.
      group.remove();
      group.clearLayers();
      drawn = null;
      layer.fail();
    }
  };
}

const labels = {
  en: {
    off: "Off", loading: "Loading…", available: "Available", empty: "No active alerts",
    stale: "Out of date", unavailable: "Unavailable", uncovered: "No coverage here",
    updated: "Updated", never: "No updates yet",
  },
  es: {
    off: "Desactivada", loading: "Cargando…", available: "Disponible", empty: "Sin avisos vigentes",
    stale: "Datos desactualizados", unavailable: "No disponible", uncovered: "Sin cobertura en esta zona",
    updated: "Actualización", never: "Sin actualizaciones",
  },
};

export function layerDescription(layer, lang) {
  const t = labels[lang];
  if (!layer.visible) return t.off;  // Off reads the same on every Layers row.
  const status = t[layer.status];
  if (!layer.updatedAt) return `${status} · ${t.never}`;
  return `${status} · ${t.updated} ${miamiTime(layer.updatedAt, lang)}`;
}

export function miamiTime(timestamp, lang) {
  return new Date(timestamp).toLocaleString(lang === "es" ? "es-US" : "en-US", {
    timeZone: "America/New_York", month: "short", day: "numeric", year: "numeric",
    hour: "numeric", minute: "2-digit", timeZoneName: "short",
  });
}
