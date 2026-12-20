// Beach water quality pins: Florida Healthy Beaches sampling sites from /api/beach-sites.
// The source has no test results, so a pin shows where testing happens and links to
// the site's own results page. It never says whether the water is safe.

const TEXT = {
  en: {
    loading: "Loading sampling sites…",
    unavailable: "Sampling sites are unavailable right now.",
    sites: "{n} sampling sites · open a pin for its latest results",
    partial: "{n} sampling sites · one county is unavailable",
    site: "Florida Department of Health sampling site",
    results: "Latest results on floridahealth.gov",
    note: "No results on the map: this pin shows where water is tested.",
  },
  es: {
    loading: "Cargando puntos de muestreo…",
    unavailable: "Los puntos de muestreo no están disponibles ahora.",
    sites: "{n} puntos de muestreo · abra un marcador para ver sus resultados",
    partial: "{n} puntos de muestreo · un condado no está disponible",
    site: "Punto de muestreo del Departamento de Salud de Florida",
    results: "Últimos resultados en floridahealth.gov",
    note: "El mapa no muestra resultados: este marcador indica dónde se analiza el agua.",
  },
};

export const RESULTS_ORIGIN = "https://www.floridahealth.gov";

// Merges the per-county answers. Returns null when no county answered.
export function combineBeachSites(results) {
  const values = Object.values(results);
  const answered = values.filter(Boolean);
  if (!answered.length) return null;
  return {
    status: answered.length === values.length ? "ok" : "partial",
    sites: answered.flatMap((data) => data.sites.filter((site) => site.url.startsWith(`${RESULTS_ORIGIN}/`))),
  };
}

export function beachStatus(feed, lang) {
  const text = TEXT[lang] ?? TEXT.en;
  if (feed.status === "loading") return text.loading;
  if (!feed.data) return feed.status === "unavailable" ? text.unavailable : "";
  const count = String(feed.data.sites.length);
  return (feed.data.status === "partial" ? text.partial : text.sites).replace("{n}", count);
}

export function beachDetails(doc, site, lang) {
  const text = TEXT[lang] ?? TEXT.en;
  const box = doc.createElement("div");
  box.className = "beach-site-detail";
  const name = doc.createElement("strong");
  name.textContent = site.name;
  const kind = doc.createElement("p");
  kind.className = "street-report-meta";
  kind.textContent = text.site;
  const note = doc.createElement("p");
  note.textContent = text.note;
  const link = doc.createElement("a");
  link.href = site.url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.textContent = text.results;
  const linkLine = doc.createElement("p");
  linkLine.append(link);
  box.append(name, kind, note, linkLine);
  return box;
}

export function createBeachOverlay(leaflet, map, popup) {
  const group = leaflet.layerGroup();
  const icon = leaflet.divIcon({
    className: "beach-site-pin", html: '<span aria-hidden="true"></span>',
    iconSize: [18, 18], iconAnchor: [9, 9], popupAnchor: [0, -8],
  });
  let drawn = null;
  return (data, { visible, lang }) => {
    if (!visible || !data) {
      group.remove();
      return [];
    }
    const key = `${lang}|${data.sites.map((site) => site.id).join(",")}`;
    if (key !== drawn) {
      group.clearLayers();
      for (const site of data.sites) {
        leaflet.marker([site.lat, site.lon], { icon, title: site.name, alt: site.name, keyboard: true, riseOnHover: true })
          .bindPopup(() => popup(site), { autoPan: false })
          .addTo(group);
      }
      drawn = key;
    }
    if (!map.hasLayer(group)) group.addTo(map);
    return data.sites;
  };
}
