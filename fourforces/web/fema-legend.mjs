import { WARNING_STYLES } from "./water-layer.mjs";

// The map shows FEMA high-risk zones only, in one set of blues at every zoom level:
// light blue for the A family and dark blue for the coastal V family.
export const ZONE_COLORS = {
  a: { fill: "#6baed6", line: "#3182bd", opacity: .45 },
  v: { fill: "#2171b5", line: "#08519c", opacity: .55 },
};
const zones = {
  a: { en: "A family · Special flood hazard", es: "Familia A · Peligro especial de inundación" },
  v: { en: "V family · Coastal high hazard", es: "Familia V · Peligro costero alto" },
};

// Any other zone (X, B, C, D, open water, unmapped, unrecognized) returns null and is not drawn.
export function zoneFamily({ zone, subtype } = {}) {
  if (typeof subtype === "string" && subtype.trim().toUpperCase() === "OPEN WATER") return null;
  const code = typeof zone === "string" ? zone.trim().toUpperCase() : "";
  if (/^V(?:E|[1-9]|[12]\d|30)?$/.test(code)) return "v";
  if (/^A(?:E|H|O|99|[1-9]|[12]\d|30)?$/.test(code) ||
      /^AR(?:\/A(?:E|H|O|[1-9]|[12]\d|30|1-A30)?)?$/.test(code.replace(/\s/g, ""))) return "a";
  return null;
}

export function zoneLabel(properties, language) {
  return zones[zoneFamily(properties)][language];
}

const svgNS = "http://www.w3.org/2000/svg";

function svg(tag, attrs = {}) {
  const node = document.createElementNS(svgNS, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  return node;
}

// Exact zones (zoomed in) keep a thin outline so neighboring zones stay distinct and clickable.
export function zoneStyle(properties) {
  const family = zoneFamily(properties);
  const { fill, line, opacity } = ZONE_COLORS[family];
  return { className: `fema-zone fema-zone-${family}`, color: line, weight: 1, fillColor: fill, fillOpacity: opacity };
}

export const LEGEND_TEXT = {
  en: {
    title: "Flood map legend", risk: "FEMA high-risk flood zones",
    notes: "The county view merges the largest high-risk areas; zoom in for the exact zones. Active alerts come from the National Weather Service.",
    active: "Active NWS alerts", flood: "Rain & flash floods", coastal: "Coastal flooding & storm surge", rip: "Rip current",
  },
  es: {
    title: "Leyenda del mapa de inundaciones", risk: "Zonas de alto riesgo de inundación de FEMA",
    notes: "La vista del condado agrupa las mayores zonas de alto riesgo; acerca el mapa para ver las zonas exactas. Las alertas vigentes provienen del Servicio Meteorológico Nacional.",
    active: "Alertas vigentes del NWS", flood: "Lluvias e inundaciones repentinas", coastal: "Inundación costera y marejada ciclónica", rip: "Corrientes de resaca",
  },
};

function item(symbol, label) {
  const li = document.createElement("li");
  li.append(symbol, label);
  return li;
}

export function renderZoneLegend(legend, language) {
  const t = LEGEND_TEXT[language];
  legend.querySelector("summary").textContent = t.title;
  legend.querySelector("[data-legend=note]").textContent = t.notes;
  legend.querySelector("[data-legend=risk]").textContent = t.risk;
  const entries = Object.entries(zones).map(([family, labels]) => {
    const swatch = document.createElement("span");
    swatch.className = `legend-swatch zone-swatch zone-${family}`;
    swatch.setAttribute("aria-hidden", "true");
    return item(swatch, labels[language]);
  });
  legend.querySelector("[data-legend=zones]").replaceChildren(...entries);
  legend.querySelector("[data-legend=active]").textContent = t.active;
  // Water's three alert layers, drawn with the map's own line styles.
  legend.querySelector("[data-legend=warnings]").replaceChildren(...["flood", "coastal", "rip"].map((kind) => {
    const swatch = svg("svg", { viewBox: "0 0 28 18", "aria-hidden": "true", class: "legend-swatch" });
    swatch.append(svg("path", {d: "M1 9H27", stroke: WARNING_STYLES[kind].color, "stroke-width": 3,
      "stroke-dasharray": WARNING_STYLES[kind].dash ?? "none"}));
    return item(swatch, t[kind]);
  }));
}
