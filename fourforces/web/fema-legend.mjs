// Colors come from CSS tokens. Each family also has its own printed pattern.
const zones = {
  a: { en: "A family · Special flood hazard", es: "Familia A · Peligro especial de inundación", marks: "M-2 2L2 -2 M0 8L8 0 M6 10L10 6" },
  v: { en: "V family · Coastal high hazard", es: "Familia V · Peligro costero alto", marks: "M-2 2L2 -2 M0 8L8 0 M6 10L10 6 M-2 6L2 10 M0 0L8 8 M6 -2L10 2" },
  water: { en: "Open water · No zone classification", es: "Agua abierta · Sin clasificación de zona", marks: "M0 4 Q2 1 4 4 T8 4" },
};

// The map shows only these families; any other zone (X, B, C, D, unmapped, unrecognized) returns null and is not drawn.
export function zoneFamily({ zone, subtype } = {}) {
  const code = typeof zone === "string" ? zone.trim().toUpperCase() : "";
  const detail = typeof subtype === "string" ? subtype.trim().toUpperCase() : "";
  if (code === "OPEN WATER" || detail === "OPEN WATER") return "water";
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

const ink = (family) => `var(--fema-${family})`;
const fill = (prefix, family) => `url(#fema-${prefix}-${family})`;

export function addZonePatterns(target, prefix, families = Object.keys(zones)) {
  const defs = svg("defs");
  for (const family of families) {
    const pattern = svg("pattern", {
      id: `fema-${prefix}-${family}`, width: 8, height: 8, patternUnits: "userSpaceOnUse",
    });
    pattern.append(svg("rect", {width: 8, height: 8, fill: ink(family), "fill-opacity": .2}),
      svg("path", { d: zones[family].marks, stroke: ink(family), "stroke-width": 1.3, fill: "none" }));
    defs.append(pattern);
  }
  target.prepend(defs);
}

export function zoneStyle(properties) {
  const family = zoneFamily(properties);
  return { className: `fema-zone fema-zone-${family}`, color: ink(family), fillColor: fill("map", family),
    weight: 1.75, fillOpacity: .57 };
}

const copy = {
  en: {
    title: "Flood map legend", risk: "FEMA mapped flood hazard",
    notes: "The FEMA layer shows mapped hazard. Active notices come from the National Weather Service.",
    active: "NWS active notices", flood: "Flood and flash flood", coastal: "Coastal flooding and storm surge",
    overview: "County view · largest high-risk areas", overviewA: "A zones · Special flood hazard",
    overviewV: "V zones · Coastal high hazard", detail: "Zoomed in · exact zones",
  },
  es: {
    title: "Leyenda del mapa de inundaciones", risk: "Peligro de inundación cartografiado por FEMA",
    notes: "La capa de FEMA muestra el peligro cartografiado. Los avisos vigentes provienen del Servicio Meteorológico Nacional.",
    active: "Avisos vigentes del NWS", flood: "Inundación y crecida repentina", coastal: "Inundación costera y marejada ciclónica",
    overview: "Vista del condado · mayores zonas de alto riesgo", overviewA: "Zonas A · Peligro especial de inundación",
    overviewV: "Zonas V · Peligro costero alto", detail: "Al acercar · zonas exactas",
  },
};

function item(symbol, label) {
  const li = document.createElement("li");
  li.append(symbol, label);
  return li;
}

export function renderZoneLegend(legend, language) {
  const t = copy[language];
  legend.querySelector("summary").textContent = t.title;
  legend.querySelector("[data-legend=note]").textContent = t.notes;
  legend.querySelector("[data-legend=risk]").textContent = `${t.detail} · ${t.risk}`;
  legend.querySelector("[data-legend=overview]").textContent = t.overview;
  legend.querySelector("[data-legend=overview-zones]").replaceChildren(...["a", "v"].map((family) => {
    const swatch = document.createElement("span");
    swatch.className = `legend-swatch overview-swatch overview-${family}`;
    swatch.setAttribute("aria-hidden", "true");
    return item(swatch, family === "a" ? t.overviewA : t.overviewV);
  }));
  const entries = Object.entries(zones).map(([family, labels]) => {
    const swatch = svg("svg", { viewBox: "0 0 28 18", "aria-hidden": "true", class: "legend-swatch" });
    addZonePatterns(swatch, "legend", [family]);
    swatch.append(svg("rect", {x: 1, y: 1, width: 26, height: 16, stroke: ink(family), fill: fill("legend", family)}));
    return item(swatch, labels[language]);
  });
  legend.querySelector("[data-legend=zones]").replaceChildren(...entries);
  legend.querySelector("[data-legend=active]").textContent = t.active;
  legend.querySelector("[data-legend=warnings]").replaceChildren(...["flood", "coastal"].map((kind) => {
    const swatch = svg("svg", { viewBox: "0 0 28 18", "aria-hidden": "true", class: "legend-swatch" });
    swatch.append(svg("path", {d: "M1 9H27", stroke: `var(--warning-${kind})`, "stroke-width": 3,
      "stroke-dasharray": kind === "coastal" ? "8 6" : "none"}));
    return item(swatch, t[kind]);
  }));
}
