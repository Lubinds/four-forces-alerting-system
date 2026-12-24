import { createFirmsOverlay, firmsDetails, firmsStatus } from "./firms-fire.mjs";
// FourForces Watch web page. Talks to fourforces/app.py:
//   GET /api/config               menus (areas, topics, labels)
//   GET /api/flood-warnings?county  county notices and warning boundaries
//   GET /api/storm-reports?county   current NWS street flood reports for the county
//   GET /api/tide-gauges            NWS tide gauges with an official flood stage (area summary)
//   GET /api/road-closures?county   official closure links, and closure status per pinned report
//   (Boil water pins come from the places named in boil-water findings, added by the server to each answer.)
//   GET /api/beach-sites?county     Florida Healthy Beaches sampling sites (no results; each links to its page)
//   GET /api/flood-zones?county&bbox  FEMA zones in view (fema-map.mjs)
// The map shows both counties: each layer asks once per county and county-layers.mjs merges the answers.
//   GET /api/brief?topic&area&lang   Server-Sent Events: step… → result | error
//   GET /api/board?area&lang&force   Server-Sent Events: topic… → result | error
// Brief and board HTML come from the server, already escaped (the same code as the static reports).
// ?demo=1 plays the 60-second video demo in this one window: Space starts, → skips ahead, Esc stops.
// ?area=…&topic=…&lang=…&run=brief|board opens a result directly.

import { countyRequests, combineWarnings, combineStreetReports } from "./county-layers.mjs";
import { WaterLayer, createWaterOverlay, layerDescription, miamiTime } from "./water-layer.mjs";
import { femaMap } from "./fema-map.mjs";
import { boilDetails, boilStatus, createBoilOverlay, mergeBoilPlaces } from "./boil-water.mjs";
import { beachDetails, beachStatus, combineBeachSites, createBeachOverlay } from "./beach-sites.mjs";
import { createNoaaOverlay, noaaDetails, noaaStatus } from "./noaa-water.mjs";
import { createUsgsOverlay, usgsDetails, usgsStatus } from "./usgs-water.mjs";
import { createStreetOverlay, renderStreetList, reportDetails, streetStatus, watchExpiry } from "./street-reports.mjs";
import { SUMMARY_TEXT, SYMBOLS, elementLines, filterPlaces, officialAlerts, placeList, readRemembered, remember, shortCounty }
  from "./area-summary.mjs";

const UI = {
  es: {
    area: "Zona", topic: "Tema", go: "Obtener resumen", board: "Los cuatro elementos",
    resetArea: "Ver todo el condado",
    femaZones: "Zonas de inundación de FEMA",
    element: "Filtrar por elemento", all: "Todos los elementos", chooseElement: "Elige un elemento en Capas para buscar sus fuentes.", filteredBoard: "Buscar fuentes", topics: "temas",
    mapLayers: "Capas", mapDetails: "Capas", moreLayers: "Más", closeLayers: "Cerrar",
    waterLayers: "Capas de inundación", flood: "Lluvias e inundaciones repentinas", coastal: "Inundación costera y marejada ciclónica",
    waterHelp: "Línea continua para alertas de inundación, discontinua para alertas costeras y punteada para corrientes de resaca y oleaje. Los círculos turquesa marcan puntos de muestreo de playas, los anillos ámbar discontinuos marcan lugares nombrados en avisos de hervir el agua (aproximado) y los marcadores de estación muestran lecturas de NOAA y USGS.",
    layerOff: "Desactivada",
    powerText: "Solo texto: no hay un mapa oficial y gratuito de cortes. La búsqueda de Tierra enlaza a FPL Power Tracker.",
    ripLayer: "Alertas de corrientes de resaca y oleaje",
    beachLayer: "Puntos de muestreo de playas",
    noaaLayer: "Estaciones costeras de NOAA", usgsLayer: "Mediciones de agua de USGS", firmsLayer: "Detecciones térmicas de NASA",
    boilLayer: "Avisos de hervir el agua (aproximado)",
    waterNotices: "Alertas vigentes del NWS", heatLayer: "Alertas de calor", wildfireLayer: "Alertas de condiciones de incendio",
    stormsLayer: "Alertas de tormenta", smokeLayer: "Alertas de humo y calidad del aire",
    airHelp: "Morado para alertas de tormenta y gris discontinuo para alertas de humo o calidad del aire.",
    fireHelp: "Naranja para alertas de calor y rojo discontinuo para alertas de condiciones de incendio. Los píxeles sombreados marcan detecciones satelitales de NASA.", waterRefresh: "Consultar alertas",
    waterLoading: "Consultando el Servicio Meteorológico Nacional…", waterOk: "Alertas vigentes para {county}.",
    streetReports: "Reportes de inundación en calles", streetTitle: "Reportes de inundación en calles del NWS",
    streetHelp: "Reportes preliminares del NWS de las últimas horas. Solo los cruces de calles verificados aparecen en el mapa; los demás se listan aquí.",
   
   
   
    waterEmpty: "Sin alertas vigentes del NWS para {county}. Eso no prueba que no haya riesgo.",
    waterPartial: "Cobertura incompleta: no se pudo actualizar uno de los condados.",
    waterStale: "Falló la actualización: las alertas anteriores pueden haber cambiado y sus contornos están ocultos.",
    waterUnavailable: "No se pudo consultar el NWS: estado desconocido.",
    waterEnds: "Fin previsto", waterExpires: "Alerta vigente hasta", waterArea: "Zona no especificada",
    waterTextOnly: "Esta alerta no tiene contorno en el mapa.", waterSource: "Abrir la alerta oficial del NWS",
    step_search: "busca en fuentes aprobadas", step_synthesis: "escribe un resumen corto con fechas y fuentes citadas",
    step_done: "Listo", topics_done: "temas listos", cached: "desde caché", county: "Todo el condado",
    hint: "Elige un lugar y pulsa «Buscar fuentes» en un elemento.", error: "No se pudo completar",
    howSearched: "Cómo buscamos", allOf: "Todo: {element}", ready: "{title}: resultados listos.",
    invalidLink: "El enlace no coincide con un condado, una zona o un filtro disponible.",
    map_hint: "También puedes elegir tu lugar en el mapa.",
    map_county_hint: "Las búsquedas cubren todo el condado.",
    bothCounties: "Miami-Dade y Broward", countySearchHint: "Las búsquedas cubren ambos condados. Elige un lugar en la lista o en el mapa.",
  },
  en: {
    area: "Area", topic: "Topic", go: "Get brief", board: "All four elements",
    resetArea: "Show whole county",
    femaZones: "FEMA flood zones",
    element: "Filter by element", all: "All elements", chooseElement: "Choose an element in Layers to search its sources.", filteredBoard: "Search sources", topics: "topics",
    mapLayers: "Layers", mapDetails: "Layers", moreLayers: "More", closeLayers: "Close",
    waterLayers: "Flood layers", flood: "Rain & flash floods", coastal: "Coastal flooding & storm surge",
    waterHelp: "Solid lines mark inland flood alerts. Dashed lines mark coastal alerts. Dotted lines mark rip current and surf alerts. Teal rings mark beach sampling sites, dashed amber rings mark places named in boil-water notices (approximate), and station markers show NOAA and USGS readings.",
    layerOff: "Off",
    powerText: "Text only: there is no free official outage map. The Land search links to FPL Power Tracker.",
    ripLayer: "Rip current and surf alerts",
    beachLayer: "Beach water sampling sites",
    noaaLayer: "NOAA coastal stations", usgsLayer: "USGS water measurements", firmsLayer: "NASA thermal detections",
    boilLayer: "Boil-water notices (approximate)",
    waterNotices: "Active NWS alerts", heatLayer: "Heat alerts", wildfireLayer: "Fire-weather alerts",
    stormsLayer: "Storm alerts", smokeLayer: "Smoke and air quality alerts",
    airHelp: "Purple marks storm alerts. Dashed gray marks smoke and air quality alerts.",
    fireHelp: "Orange marks heat alerts. Dashed red marks fire-weather alerts. Shaded pixels mark NASA satellite detections.", waterRefresh: "Check alerts",
    waterLoading: "Checking the National Weather Service…", waterOk: "Active alerts for {county}.",
    streetReports: "Street flood reports", streetTitle: "NWS street flood reports",
    streetHelp: "Preliminary NWS reports from the last few hours. Only verified street junctions appear on the map; the rest are listed here.",
   
   
   
    waterEmpty: "No active NWS alerts for {county}. That is not proof of safety.",
    waterPartial: "Incomplete coverage: one county could not be refreshed.",
    waterStale: "The refresh failed: earlier alerts may have changed and their outlines are hidden.",
    waterUnavailable: "Could not reach NWS: status unknown.",
    waterEnds: "Expected end", waterExpires: "Alert valid until", waterArea: "Area unspecified",
    waterTextOnly: "This alert has no map outline.", waterSource: "Open the official NWS alert",
    step_search: "searches approved sources", step_synthesis: "writes a short summary with dates and cited sources",
    step_done: "Ready", topics_done: "topics done", cached: "from cache", county: "Whole county",
    hint: "Choose a place, then Search sources on an element.", error: "Could not complete",
    howSearched: "How we searched", allOf: "All {element}", ready: "{title}: results ready.",
    invalidLink: "This link does not match a supported county, area or filter.",
    map_hint: "You can also pick your place on the map.",
    map_county_hint: "Searches cover the whole county.",
    bothCounties: "Miami-Dade and Broward", countySearchHint: "Searches cover both counties. Pick a place in the list or on the map.",
  },
};

const $ = (sel) => document.querySelector(sel);
// A direct-data map item, separate from topics that generate searched briefs.
const NOAA_TOPIC = { id: "noaa_water", forces: ["water"], mapOnly: true,
  labels: { en: "NOAA tides & water levels", es: "NOAA: mareas y niveles de agua" } };
const USGS_TOPIC = { id: "usgs_water", forces: ["water"], mapOnly: true,
  labels: { en: "USGS water levels & flow", es: "USGS: niveles de agua y caudal" } };
const FIRMS_TOPIC = { id: "firms_fire", forces: ["fire"], mapOnly: true,
  labels: { en: "NASA satellite detections", es: "Detecciones satelitales de NASA" } };
const MAP_TOPICS = [NOAA_TOPIC, USGS_TOPIC, FIRMS_TOPIC];
const isMapTopic = (id) => MAP_TOPICS.some((item) => item.id === id);
const params = new URLSearchParams(location.search);
const state = { lang: params.get("lang") === "en" ? "en" : "es", county: "miami-dade",
  config: null, search: null, validLink: true, linkChecked: false, busy: false, result: null, selectedTopic: null,
  boilPlaces: null, boilFailed: false };
const countyView = () => state.config.counties[state.county];

// ---------------------------------------------------------------- menus and language

function text(el, value) { el.textContent = value; }

function applyLanguage() {
  document.documentElement.lang = state.lang;
  const t = UI[state.lang];
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.dataset.i18n;
    text(el, key === "notice" ? state.config.notice[state.lang] : t[key]);
  });
  document.querySelectorAll(".langs button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === state.lang)));
  fillMenus();
  renderWaterLayers();
  renderLanding();
  MAP.fema?.update();
}

function option(value, label) {
  const o = document.createElement("option");
  o.value = value;
  o.textContent = label;
  return o;
}

function fillMenus() {
  const force = $("#force");
  const keepForce = force.options.length ? force.value : params.get("force");
  force.replaceChildren(option("", UI[state.lang].all), ...state.config.forces.map((f) => option(f, forceName(f))));
  if (state.config.forces.includes(keepForce)) force.value = keepForce;
  const choices = $("#layer-forces");
  choices.setAttribute("aria-label", UI[state.lang].element);
  choices.replaceChildren(...state.config.forces.map((value) => {
    const row = document.createElement("div");
    row.className = "force-row";
    row.dataset.force = value;
    const button = document.createElement("button");
    button.type = "button";
    const icon = document.createElement("span");
    icon.className = "force-tile-icon";
    icon.textContent = state.config.symbols[value];
    icon.setAttribute("aria-hidden", "true");
    const label = document.createElement("span");
    label.className = "force-tile-name";
    label.textContent = state.config.labels[state.lang][value];
    button.title = label.textContent;  // On a phone the tile shows only its symbol; the name stays its accessible name.
    button.append(icon, label);
    button.className = `force-tile force-tile-${value}`;
    button.setAttribute("aria-pressed", String(force.value === value));
    button.addEventListener("click", () => {
      if (value) hideFemaZones();
      state.selectedTopic = null;
      force.value = value;
      force.dispatchEvent(new Event("change"));
      void loadElementBoard();
    });
    const topics = document.createElement("div");
    topics.className = "force-topics";
    topics.setAttribute("role", "group");
    topics.setAttribute("aria-label", state.config.labels[state.lang][value]);
    const matching = state.config.topics.filter((item) => item.forces[0] === value)
      .concat(state.config.topics.filter((item) => item.forces.slice(1).includes(value)));
    for (const item of matching) {
      const topicButton = document.createElement("button");
      topicButton.type = "button";
      topicButton.className = "force-topic";
      topicButton.dataset.topic = item.id;
      topicButton.textContent = chipName(item);
      topicButton.addEventListener("click", () => {
        hideFemaZones();
        // Choose the topic before the element, so the whole element's layers never load in between.
        state.selectedTopic = item.id;
        if (force.value !== value) {
          force.value = value;
          force.dispatchEvent(new Event("change"));
        }
        $("#topic").value = item.id;
        $("#topic").dispatchEvent(new Event("change"));
        if (item.mapOnly) {
          state.search?.abort();
          state.search = null;
          Object.values(timers).forEach(clearInterval);
          setBusy(false);
        } else void loadElementBoard(); // Direct map data does not need a searched board.
      });
      topics.append(topicButton);
    }
    topics.addEventListener("scroll", () => markOverflow(topics), { passive: true });
    row.append(button, topics);
    return row;
  }));
  const preview = $("#preview-forces");
  preview.replaceChildren(...state.config.forces.map((value) => {
    const button = document.createElement("button");
    const label = state.config.labels[state.lang][value];
    button.type = "button";
    button.dataset.preview = value;
    button.textContent = state.config.symbols[value];
    button.setAttribute("aria-label", label);
    button.title = label;
    return button;
  }));
  $("#map-layers-preview").setAttribute("aria-label", UI[state.lang].mapLayers);
  $("#map-layers-more").setAttribute("aria-label", UI[state.lang].moreLayers);
  $("#map-layers-more").title = UI[state.lang].moreLayers;
  fillTopics();
}

// A chip row that does not fit keeps one line and fades at the edge with more chips.
function markOverflow(row) {
  row.classList.toggle("more-right", row.scrollLeft + row.clientWidth < row.scrollWidth - 2);
  row.classList.toggle("more-left", row.scrollLeft > 2);
}

// Chip rows are measured only while the panel shows: on render, on opening and on resize.
function fitChipRows() {
  if ($("#map-layers-panel").hidden) return;
  for (const row of document.querySelectorAll("#layer-forces .force-topics")) {
    revealChip(row);
    markOverflow(row);
  }
}
addEventListener("resize", fitChipRows);

// Scrolls a chip row sideways only, so the chosen chip is never hidden past the edge.
function revealChip(row) {
  const pressed = row.querySelectorAll('[aria-pressed="true"]');
  if (!row.clientWidth) return;
  if (pressed.length !== 1) {  // The whole element, or another element: start at the first chip.
    row.scrollLeft = 0;
    return;
  }
  const chip = pressed[0], box = row.getBoundingClientRect(), own = chip.getBoundingClientRect();
  // A chip wider than the row shows its start, so its name reads from the beginning.
  if (own.left < box.left || own.width > box.width) row.scrollLeft -= box.left - own.left;
  else if (own.right > box.right) row.scrollLeft += own.right - box.right;
}

function forceName(force) {
  return `${state.config.symbols[force]} ${state.config.labels[state.lang][force]}`;
}

function fillTopics() {
  const selected = $("#force").value, topic = $("#topic");
  updateLayerPreview();
  [...$("#layer-forces").children].forEach((row) => {
    row.querySelector(".force-tile").setAttribute("aria-pressed", String(row.dataset.force === selected));
  });
  const keepTopic = topic.options.length ? topic.value : params.get("topic") || "road_closures";
  const forces = selected ? [selected] : state.config.forces;
  topic.replaceChildren(...forces.map((force) => {
    const group = document.createElement("optgroup");
    group.label = forceName(force);
    // Primary topics first. When filtering, include topics shared with another element.
    const topics = state.config.topics.filter((x) => x.forces[0] === force);
    if (selected) topics.push(...state.config.topics.filter((x) => x.forces.slice(1).includes(force)));
    topics.forEach((x) => group.append(option(x.id, x.labels[state.lang])));
    return group;
  }));
  if ([...topic.options].some((o) => o.value === keepTopic)) topic.value = keepTopic;
  if (isMapTopic(topic.value) && state.selectedTopic !== topic.value) topic.selectedIndex = 0;
  updateTopicButtons();
  renderWaterLayers();
}

function updateTopicButtons() {
  for (const button of document.querySelectorAll("#layer-forces .force-topic")) {
    const row = button.closest(".force-row");
    button.setAttribute("aria-pressed", String(row.dataset.force === $("#force").value &&
      (!state.selectedTopic || button.dataset.topic === state.selectedTopic)));
  }
  $("#go").hidden = params.get("demo") !== "1" || isMapTopic(state.selectedTopic);  // D5: the demo keeps it.
  renderTopicBar();
}

const waterLayers = Object.fromEntries(["storms", "smoke", "flood", "coastal", "rip", "heat", "wildfire"]
  .map((id) => [id, new WaterLayer()]));
const waterFeed = {
  status: "loading", snapshot: null, notices: [], pending: false, refreshAt: 0, timer: null, renderedList: null, generation: 0,
};
const inWater = () => $("#force").value === "water";
const inFire = () => $("#force").value === "fire";
const inAir = () => $("#force").value === "air";
// The NWS notice feed serves the outline layers of Air, Water and Fire.
const inWarnings = () => !isMapTopic(state.selectedTopic) && (inAir() || inWater() || inFire());
// Each map layer belongs to one element and is shown by its chips; choosing the whole element shows all its layers.
const LAYERS = {
  storms: { force: "air", topics: ["storms"] },
  smoke: { force: "air", topics: ["smoke"] },
  flood: { force: "water", topics: ["rain_flooding"] },
  coastal: { force: "water", topics: ["coastal_flooding"] },
  rip: { force: "water", topics: ["rip_currents"] },
  heat: { force: "fire", topics: ["heat"] },
  wildfire: { force: "fire", topics: ["wildfire"] },
  street: { force: "land", topics: ["street_flooding", "road_closures"] },
  beach: { force: "water", topics: ["beach_water_quality"] },
  boil: { force: "water", topics: ["boil_water"] },
  noaa: { force: "water", topics: [NOAA_TOPIC.id] },
  firms: { force: "fire", topics: [FIRMS_TOPIC.id] },
  usgs: { force: "water", topics: [USGS_TOPIC.id] },
  power: { force: "land", topics: ["power_outages"] }, // Text only: a row, never a map layer.
};
// Every layer shows with its whole element, or with its own chip.
const layerSelected = (id) => $("#force").value === LAYERS[id].force &&
  (!state.selectedTopic || LAYERS[id].topics.includes(state.selectedTopic));
// A chip's name, and a row's name: the names of its chips, in chip order. One name per layer.
const chipName = (item) => {
  const label = item.labels[state.lang];
  return label.charAt(0).toLocaleUpperCase(state.lang) + label.slice(1);
};
function layerName(id) {
  const topics = state.config.topics.filter((item) => LAYERS[id].topics.includes(item.id));
  return topics.map(chipName).join(" · ");
}
const offText = () => UI[state.lang].layerOff;
const inLand = () => $("#force").value === "land";
// Street reports load only while the switch is on in Land, separately from
// the NWS notices, FEMA zones and the brief. They never start a search.
const streetFeed = { visible: false, status: "off", data: null, failed: false, pending: false, generation: 0, closures: null,
  refreshAt: 0, timer: null, stopExpiry: () => {} };

function setLayersOpen(open, restoreFocus = false) {
  const toggle = $("#map-layers-toggle");
  $(".map-layers-control").classList.toggle("details-open", open);
  toggle.setAttribute("aria-expanded", String(open));
  $("#map-layers-panel").hidden = !open;
  if (open) {
    $("#map-layers-preview").hidden = true;
    fitChipRows();
  }
  if (restoreFocus) toggle.focus();
}

let previewPinned = false;

function setPreviewOpen(open) {
  $("#map-layers-preview").hidden = !open;
  $("#map-layers-toggle").setAttribute("aria-expanded", String(open || !$("#map-layers-panel").hidden));
  if (!open) previewPinned = false;
}

function hideFemaZones() {
  const checkbox = $("#fema-enabled");
  if (checkbox.checked) {
    checkbox.checked = false;
    checkbox.dispatchEvent(new Event("change"));
  }
}

function initLayerControl() {
  const control = $(".map-layers-control");
  const preview = $("#map-layers-preview");
  control.addEventListener("pointerenter", (event) => {
    if (event.pointerType === "mouse" && $("#map-layers-panel").hidden) setPreviewOpen(true);
  });
  control.addEventListener("pointerleave", () => {
    if (!previewPinned && !preview.contains(document.activeElement)) setPreviewOpen(false);
  });
  control.addEventListener("focusout", (event) => {
    if (!previewPinned && !control.contains(event.relatedTarget) && !control.matches(":hover")) setPreviewOpen(false);
  });
  $("#map-layers-more").addEventListener("click", () => {
    hideFemaZones();
    previewPinned = false;
    setLayersOpen(true);
    $("#map-layers-close").focus();
  });
  preview.addEventListener("click", (event) => {
    const id = event.target.closest("[data-preview]")?.dataset.preview;
    if (!id || state.busy) return;
    hideFemaZones();
    state.selectedTopic = null;
    $("#force").value = id;
    $("#force").dispatchEvent(new Event("change"));
    void loadElementBoard();
  });
  $("#map-layers-toggle").addEventListener("click", () => {
    hideFemaZones();
    if (!$("#map-layers-panel").hidden) setLayersOpen(false);
    if (previewPinned) setPreviewOpen(false);
    else {
      previewPinned = true;
      setPreviewOpen(true);
    }
  });
  $("#map-layers-close").addEventListener("click", () => setLayersOpen(false, true));
  document.addEventListener("pointerdown", (event) => {
    if (!control.contains(event.target)) {
      if (!$("#map-layers-panel").hidden) setLayersOpen(false);
      setPreviewOpen(false);
    }
  });
}

// Accept a county snapshot independently of the brief and board. A failed
// refresh passes null. The switches themselves never request data.
export function updateWaterLayer(id, snapshot) {
  waterLayers[id].receive(snapshot);
  renderWaterLayers();
}

function updateLayerPreview() {
  for (const button of document.querySelectorAll("[data-preview]")) {
    button.setAttribute("aria-pressed", String(button.dataset.preview === $("#force").value));
  }
  const selected = $("#force").value;
  const topics = state.config.topics.filter((item) => item.forces.includes(selected) &&
    (!state.selectedTopic || item.id === state.selectedTopic));
  const names = topics.map((item) => item.labels[state.lang]).join(" · ");
  $("#selected-topics").hidden = !selected;
  text($("#selected-topics"), selected ? `${forceName(selected)} · ${names}` : "");
}

function renderWaterLayers() {
  $("#air-layers").hidden = !inAir();
  $("#water-layers").hidden = !inWater();
  $("#fire-layers").hidden = !inFire();
  $("#water-notices").hidden = !inWarnings();
  $("#land-layers").hidden = !inLand();
  text($("#map-layers-county"), "Miami-Dade · Broward");
  for (const id of Object.keys(LAYERS)) text($(`#${id}-label`), layerName(id));
  fitChipRows();
  const power = layerSelected("power");
  $('[data-layer="power"]').classList.toggle("layer-on", power);
  text($("#power-status"), power ? UI[state.lang].powerText : offText());
  for (const [id, layer] of Object.entries(waterLayers)) {
    // Always reconcile the map, including when leaving the element.
    layer.visible = layerSelected(id);
    $(`[data-layer="${id}"]`).classList.toggle("layer-on", layer.visible);
    MAP.overlays[id]?.(layer, layer.visible);
    text($(`#${id}-status`), layerDescription(layer, state.lang));
  }
  renderWarningList(); // The notice list shows only the chosen element's notices.
  // Leaving the street layer clears its reports, so choosing it again loads them fresh.
  const street = layerSelected("street");
  if (streetFeed.visible && !street) resetStreetReports();
  streetFeed.visible = street;
  renderStreetReports();
  renderBeachSites();
  renderNoaaWater();
  renderUsgsWater();
  renderFirms();
  renderBoilPlaces();
}

const firmsFeed = { data: null, pending: false, refreshAt: 0, timer: null };

function renderFirms() {
  const visible = layerSelected("firms");
  $('[data-layer="firms"]').classList.toggle("layer-on", visible);
  clearTimeout(firmsFeed.timer);
  MAP.overlays.firms?.(firmsFeed.data, { visible, lang: state.lang });
  text($("#firms-status"), visible ? firmsStatus(firmsFeed.data, state.lang) : offText());
  if (!visible || !state.linkChecked || !state.validLink || firmsFeed.pending) return;
  if (Date.now() >= firmsFeed.refreshAt) void loadFirms();
  else firmsFeed.timer = setTimeout(renderFirms, Math.min(60000, Math.max(1000, firmsFeed.refreshAt - Date.now())));
}

async function loadFirms() {
  firmsFeed.pending = true;
  const results = await countyRequests("firms", (data) => Array.isArray(data?.detections));
  firmsFeed.data = { detections: Object.values(results).filter(Boolean).flatMap((data) => data.detections), counties: results };
  firmsFeed.pending = false;
  const dates = Object.values(results).map((data) => Date.parse(data?.nextCheckAt)).filter(Number.isFinite);
  firmsFeed.refreshAt = Math.max(Date.now() + 1000, dates.length ? Math.min(...dates) : Date.now() + 60000);
  renderFirms();
}

const usgsFeed = { data: null, pending: false, refreshAt: 0, timer: null };

function renderUsgsWater() {
  const visible = layerSelected("usgs");
  $('[data-layer="usgs"]').classList.toggle("layer-on", visible);
  clearTimeout(usgsFeed.timer);
  MAP.overlays.usgs?.(usgsFeed.data, { visible, lang: state.lang });
  text($("#usgs-status"), visible ? usgsStatus(usgsFeed.data, state.lang) : offText());
  if (!visible || !state.linkChecked || !state.validLink || usgsFeed.pending) return;
  if (Date.now() >= usgsFeed.refreshAt) void loadUsgsWater();
  else usgsFeed.timer = setTimeout(renderUsgsWater, Math.min(60000, Math.max(1000, usgsFeed.refreshAt - Date.now())));
}

async function loadUsgsWater() {
  usgsFeed.pending = true;
  const results = await countyRequests("usgs-water", (data) => Array.isArray(data?.stations));
  const stations = Object.values(results).filter(Boolean).flatMap((data) => data.stations.map((station) => ({
    ...station, retrievedAt: data.retrievedAt, refreshFailed: data.refreshFailed, coverageLimited: data.coverageLimited,
  })));
  usgsFeed.data = { stations, counties: results };
  usgsFeed.pending = false;
  const dates = Object.values(results).map((data) => Date.parse(data?.nextCheckAt)).filter(Number.isFinite);
  usgsFeed.refreshAt = Math.max(Date.now() + 1000, dates.length ? Math.min(...dates) : Date.now() + 60000);
  renderUsgsWater();
}

const noaaFeed = { data: null, pending: false, refreshAt: 0, timer: null,
  tides: null, tidesPending: false, tidesRefreshAt: 0 };

function renderNoaaWater() {
  const visible = layerSelected("noaa");
  clearTimeout(noaaFeed.timer);
  $('[data-layer="noaa"]').classList.toggle("layer-on", visible);
  const data = noaaFeed.data && { ...noaaFeed.data, stations: noaaFeed.data.stations.map((station) => ({
    ...station, predictions: noaaFeed.tides === null ? undefined : noaaFeed.tides[station.county],
  })) };
  MAP.overlays.noaa?.(data, { visible, lang: state.lang });
  text($("#noaa-status"), visible ? noaaStatus(data, state.lang) : offText());
  if (!visible || !state.linkChecked || !state.validLink) return;
  if (!noaaFeed.pending && Date.now() >= noaaFeed.refreshAt) void loadNoaaWater();
  if (!noaaFeed.tidesPending && Date.now() >= noaaFeed.tidesRefreshAt) void loadNoaaTides();
  const due = Math.min(noaaFeed.pending ? Infinity : noaaFeed.refreshAt, noaaFeed.tidesPending ? Infinity : noaaFeed.tidesRefreshAt);
  noaaFeed.timer = setTimeout(renderNoaaWater, Math.max(1000, Math.min(60000, due - Date.now())));
}

async function loadNoaaTides() {
  noaaFeed.tidesPending = true;
  const results = await countyRequests("noaa-tides", (data) => Array.isArray(data?.events));
  noaaFeed.tides = results;
  noaaFeed.tidesPending = false;
  const failed = Object.values(results).some((data) => !data || data.status === "unavailable" || data.refreshFailed);
  noaaFeed.tidesRefreshAt = Date.now() + (failed ? 60000 : 3600000);
  renderNoaaWater();
}

async function loadNoaaWater() {
  noaaFeed.pending = true;
  const results = await countyRequests("noaa-water", (data) => Array.isArray(data?.stations));
  noaaFeed.data = { stations: Object.values(results).filter(Boolean).flatMap((data) => data.stations), counties: results };
  noaaFeed.pending = false;
  const failed = Object.values(results).some((data) => !data || data.status === "unavailable" ||
    data.stations.some((station) => station.refreshFailed));
  noaaFeed.refreshAt = Date.now() + (failed ? 1 : 6) * 60000;
  renderNoaaWater();
}

// Boil water has no map feed: pins come from the places the results' findings name.
function renderBoilPlaces() {
  const shown = layerSelected("boil");
  $('[data-layer="boil"]').classList.toggle("layer-on", shown);
  MAP.overlays.boil?.(state.boilPlaces, { visible: shown, lang: state.lang });
  text($("#boil-status"), shown ? boilStatus(state.boilPlaces, state.lang, state.boilFailed) : offText());
}

// Beach sampling sites load the first time the layer shows, then at most every six hours.
// They carry no results: each pin links to the site's results page.
const beachFeed = { data: null, status: "off", pending: false, refreshAt: 0 };

function renderBeachSites() {
  const shown = layerSelected("beach");
  $('[data-layer="beach"]').classList.toggle("layer-on", shown);
  MAP.overlays.beach?.(beachFeed.data, { visible: shown, lang: state.lang });
  text($("#beach-status"), shown ? beachStatus(beachFeed, state.lang) : offText());
  if (shown && state.linkChecked && state.validLink && !beachFeed.pending && Date.now() >= beachFeed.refreshAt) void loadBeachSites();
}

async function loadBeachSites() {
  beachFeed.pending = true;
  if (!beachFeed.data) {
    beachFeed.status = "loading";
    renderBeachSites();
  }
  const data = combineBeachSites(await countyRequests("beach-sites", (body) => Array.isArray(body?.sites)));
  beachFeed.pending = false;
  if (data) Object.assign(beachFeed, { data, status: "ok", refreshAt: Date.now() + 6 * 3600000 });
  else Object.assign(beachFeed, { status: beachFeed.data ? "ok" : "unavailable", refreshAt: Date.now() + 60000 });
  renderBeachSites();
}

function renderStreetReports() {
  updateLayerPreview();
  const shown = inLand() && streetFeed.visible;
  $('[data-layer="street"]').classList.toggle("layer-on", streetFeed.visible);
  $("#street-reports").hidden = !shown;
  // Popups are built when opened, so they read the latest closures without redrawing markers.
  const data = streetFeed.data;
  MAP.overlays.street?.(data, { visible: shown, lang: state.lang });
  const status = streetStatus({ ...streetFeed, data }, state.lang, "Miami-Dade · Broward");
  text($("#street-status"), status.summary);
  text($("#street-feed-status"), status.summary);
  $("#street-reports").dataset.state = status.state;
  $("#street-notes").replaceChildren(...status.notes.map((note) => {
    const item = document.createElement("li");
    text(item, note);
    return item;
  }));
  if (shown) renderStreetList(document, $("#street-report-list"), data, state.lang, Date.now(), closuresFor);
}

// The closure answer for one report: null while loading. A county whose check failed
// reads as unavailable, never as still loading. Reports without a county (on the county
// line, or with no point) get both counties' links and the less certain status.
function closuresFor(report) {
  const all = streetFeed.closures;
  if (!all) return null;
  const pick = (county) => all[county] ?? { status: "unavailable", links: [] };
  if (report.county) return pick(report.county);
  const answers = Object.keys(all).map(pick);
  const links = [...new Map(answers.flatMap((answer) => answer.links).map((link) => [link.url, link])).values()];
  const status = ["unavailable", "stale"].find((value) => answers.some((answer) => answer.status === value))
    ?? answers[0]?.status ?? "unavailable";
  return { status, links, statusByReport: {} };
}

function scheduleStreetReports() {
  clearTimeout(streetFeed.timer);
  streetFeed.stopExpiry();
  if (!inLand() || !streetFeed.visible) return;
  streetFeed.stopExpiry = watchExpiry(streetFeed.data, renderStreetReports);
  if (!streetFeed.pending) {
    streetFeed.timer = setTimeout(refreshStreetReports, Math.max(0, streetFeed.refreshAt - Date.now()));
  }
}

async function refreshStreetReports() {
  if (!state.validLink || !inLand() || !streetFeed.visible || streetFeed.pending) return;
  streetFeed.pending = true;
  const generation = streetFeed.generation;
  if (!streetFeed.data) streetFeed.status = "loading";
  renderStreetReports();
  // Closures load alongside but apart: their failure never changes the reports.
  const closures = countyRequests("road-closures",
    (body) => Array.isArray(body?.links) && ["links-only", "ok", "stale", "unavailable"].includes(body.status));
  const results = await countyRequests("storm-reports",
    (body) => body.status !== "unavailable" && Array.isArray(body.reports) && Array.isArray(body.unassigned));
  const data = combineStreetReports(results);
  // A slow closure source never holds back the reports.
  void closures.then((answer) => {
    if (generation !== streetFeed.generation) return;
    streetFeed.closures = answer;
    renderStreetReports();
  });
  if (generation !== streetFeed.generation) return;
  streetFeed.pending = false;
  if (data) {
    Object.assign(streetFeed, { data, status: "ok", failed: false });
  } else if (Date.now() - Date.parse(streetFeed.data?.retrievedAt) < 1800000) {
    streetFeed.failed = true; // Keep the last good reports for 30 minutes, as the server does, marked out of date.
  } else {
    Object.assign(streetFeed, { data: null, status: "unavailable", failed: false });
  }
  const wait = Number(data?.refreshAfterMs);
  streetFeed.refreshAt = Date.now() + (data && wait > 0 ? Math.max(wait, 60000) : 30000);
  renderStreetReports();
  scheduleStreetReports();
}

function resetStreetReports() {
  clearTimeout(streetFeed.timer);
  streetFeed.stopExpiry();
  Object.assign(streetFeed, { status: "off", data: null, failed: false, pending: false, refreshAt: 0, closures: null,
    generation: streetFeed.generation + 1, stopExpiry: () => {} });
}

function warningDetails(notice, textOnly = false) {
  const t = UI[state.lang];
  const container = document.createElement("div");
  const title = document.createElement("strong");
  text(title, notice.event);
  container.append(title);
  const detail = (content) => {
    const p = document.createElement("p");
    p.className = "water-notice-detail";
    text(p, content);
    container.append(p);
  };
  detail(notice.area || t.waterArea);
  detail(`${t.waterEnds} · ${miamiTime(notice.endsAt, state.lang)}`);
  if (notice.expiresAt !== notice.endsAt) detail(`${t.waterExpires} · ${miamiTime(notice.expiresAt, state.lang)}`);
  if (textOnly) detail(t.waterTextOnly);
  if (/^https:\/\/api\.weather\.gov\/alerts\/[A-Za-z0-9:._%-]+$/.test(notice.url)) {
    const link = document.createElement("a");
    link.href = notice.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    text(link, t.waterSource);
    container.append(link);
  }
  return container;
}

function renderWarningList() {
  const force = $("#force").value;
  const notices = waterFeed.notices.filter((notice) => LAYERS[notice.layer]?.force === force);
  const status = { loading: "waterLoading", unavailable: "waterUnavailable", stale: "waterStale", partial: "waterPartial",
    ok: notices.length ? "waterOk" : "waterEmpty" };
  text($("#water-help"), UI[state.lang][{ air: "airHelp", fire: "fireHelp" }[force] ?? "waterHelp"]);
  text($("#water-feed-status"), UI[state.lang][status[waterFeed.status]].replace("{county}", "Miami-Dade · Broward"));
  $("#water-refresh").disabled = waterFeed.pending;
  const list = JSON.stringify([state.lang, notices]);
  if (waterFeed.renderedList === list) return;
  waterFeed.renderedList = list;
  $("#water-notice-list").replaceChildren(...notices.map((notice) => {
    const row = document.createElement("li");
    row.append(warningDetails(notice, !notice.hasGeometry));
    return row;
  }));
}

function applyWarningSnapshot(snapshot) {
  const now = Date.now();
  waterFeed.status = snapshot.status;
  waterFeed.notices = snapshot.notices.filter((notice) => Date.parse(notice.expiresAt) > now);
  const ids = new Set(waterFeed.notices.map((notice) => notice.id));
  for (const [id, layer] of Object.entries(waterLayers)) {
    const data = snapshot.layers[id];
    if (["ok", "partial"].includes(snapshot.status) && data?.updatedAt) {
      layer.receive({ ...data, features: data.features.filter((feature) => ids.has(feature.id)) });
    } else {
      layer.fail(data?.updatedAt ?? null);
    }
  }
  renderWaterLayers();
  renderWarningList();
}

function scheduleWarnings() {
  clearTimeout(waterFeed.timer);
  if (!inWarnings()) return;
  const expiry = Math.min(...waterFeed.notices.map((notice) => Date.parse(notice.expiresAt)));
  const due = Math.min(expiry, waterFeed.pending ? Infinity : waterFeed.refreshAt);
  if (Number.isFinite(due)) waterFeed.timer = setTimeout(syncWaterFeed, Math.max(0, due - Date.now()));
}

function syncWaterFeed() {
  if (!state.validLink) return;
  if (inWarnings() && waterFeed.notices.some((notice) => Date.parse(notice.expiresAt) <= Date.now())) {
    applyWarningSnapshot(waterFeed.snapshot);
  }
  if (inWarnings() && !waterFeed.pending && Date.now() >= waterFeed.refreshAt) void refreshWarnings();
  scheduleWarnings();
  if (inLand() && streetFeed.visible && Date.now() >= streetFeed.refreshAt) void refreshStreetReports();
  else scheduleStreetReports();
}

async function refreshWarnings() {
  if (!state.validLink || !inWarnings() || waterFeed.pending) return;
  waterFeed.pending = true;
  const generation = waterFeed.generation;
  if (!waterFeed.snapshot) {
    for (const layer of Object.values(waterLayers)) layer.startLoading();
    renderWaterLayers();
  }
  renderWarningList();
  const results = await countyRequests("flood-warnings",
    (body) => ["ok", "stale", "unavailable"].includes(body.status) && Array.isArray(body.notices) && body.layers);
  const snapshot = combineWarnings(results);
  if (generation !== waterFeed.generation) return;
  waterFeed.pending = false;
  waterFeed.refreshAt = Date.now() + (snapshot.status === "ok" ? 60000 : 30000);
  waterFeed.snapshot = snapshot;
  applyWarningSnapshot(snapshot);
  scheduleWarnings();
}

function selectionChanged(move = false) {
  const wasInvalid = !state.validLink;
  state.validLink = true;
  if (wasInvalid) MAP.fema?.update(); // A corrected selection may now show the flood zones.
  if (wasInvalid) renderWaterLayers();
  const force = $("#force").value;
  $("#progress").hidden = true;
  filterResult();
  refreshMap({ move });
  if (params.get("demo") === "1") return;
  // A shared filter should never re-run a paid search when the page is refreshed.
  const query = new URLSearchParams({ county: state.county, area: $("#area").value, topic: $("#topic").value, lang: state.lang });
  if (force) query.set("force", force);
  if (state.selectedTopic) query.set("board_topic", state.selectedTopic);
  history.replaceState(null, "", `?${query}`);
}

// ---------------------------------------------------------------- map (Leaflet + OpenStreetMap tiles)

// Same status fills as brief.py STATUS_STYLE and the --status-* tokens in style.css; the tooltip says the status in words too.
const STATUS_COLOR = { matched: "#1b66c9", no_match: "#fbb315", unavailable: "#c62f30", disabled: "#8a8a8a" };
const MAP = { view: null, markers: {}, status: {}, overlays: {}, fema: null };

function chooseArea(id, county = state.county) {
  // A marker in the other county switches county, which cancels a search in progress (A13).
  if (state.busy && county === state.county) return;
  if (county !== state.county) selectCounty(county);
  $("#area").value = id;
  selectionChanged(true);
  remember(STORE, state.county, id);
  renderLanding();
}

function selectCounty(county) {
  if (!Object.hasOwn(state.config.counties, county) || (county === state.county && state.validLink)) return;
  if (state.search) {
    state.search.abort();
    state.search = null;
    Object.values(timers).forEach(clearInterval);
    setBusy(false);
  }
  state.county = county;
  state.result = null;
  state.boilPlaces = null;
  state.boilFailed = false;
  $("#area").value = "";
  $("#result").replaceChildren();
  MAP.status = {};
  renderAreaMarkers();
  renderWaterLayers();
  renderWarningList();
  selectionChanged(true);
  syncWaterFeed();
}

function initMap() {
  if (!window.L) return; // Without Leaflet the menus still do everything.
  const view = L.map("map", { scrollWheelZoom: false, zoomSnap: 0.5 });
  view.fitBounds(Object.values(state.config.counties).flatMap((county) => county.bounds), { padding: [24, 24] });
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    referrerPolicy: "strict-origin-when-cross-origin", // OSM's tile policy asks for a referrer.
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" rel="noopener noreferrer" target="_blank">OpenStreetMap</a>',
  }).addTo(view);
  view.createPane("water");
  for (const id of Object.keys(waterLayers)) {
    MAP.overlays[id] = createWaterOverlay(L, view, id, (notice) => warningDetails(notice));
  }
  MAP.overlays.boil = createBoilOverlay(L, view, (place) => boilDetails(document, place, state.lang));
  MAP.overlays.beach = createBeachOverlay(L, view, (site) => beachDetails(document, site, state.lang));
  MAP.overlays.noaa = createNoaaOverlay(L, view, (station) => noaaDetails(document, station, state.lang));
  MAP.overlays.firms = createFirmsOverlay(L, view, (row, onZoom) => firmsDetails(document, row, state.lang, onZoom),
    () => { setLayersOpen(false); setPreviewOpen(false); });
  MAP.overlays.usgs = createUsgsOverlay(L, view, (station) => usgsDetails(document, station, state.lang));
  MAP.overlays.street = createStreetOverlay(L, view, (report) => reportDetails(document, report, state.lang, closuresFor(report)));
  MAP.view = view;
  // Remember what opened a popup, so Escape from inside it returns focus there.
  view.on("popupopen", () => { MAP.popupSource = document.activeElement; });
  MAP.fema = femaMap(L, view, {
    status: $("#fema-status"), panel: $("#fema-panel"), checkbox: $("#fema-enabled"),
    legend: $("#fema-legend"),
    inWater, counties: () => Object.keys(state.config.counties), language: () => state.lang,
    // Nothing loads before the link is checked; an invalid link retrieves nothing automatically (A13).
    allowed: () => state.linkChecked && state.validLink,
  });
  renderAreaMarkers();
  renderWaterLayers();
  refreshMap({ move: true, animate: false });
}

function renderAreaMarkers() {
  for (const marker of Object.values(MAP.markers)) marker.remove();
  MAP.markers = {};
  if (!MAP.view) return;
  for (const [county, data] of Object.entries(state.config.counties)) for (const area of data.areas) {
    const marker = L.circleMarker([area.lat, area.lon]).addTo(MAP.view);
    marker.on("click", () => chooseArea(area.id, county));
    const target = marker.getElement();
    if (target) {
      target.setAttribute("tabindex", "0");
      target.setAttribute("role", "button");
      target.setAttribute("aria-label", area.name);
      target.addEventListener("keydown", (event) => {
        if (!["Enter", " "].includes(event.key)) return;
        event.preventDefault();
        event.stopPropagation();
        chooseArea(area.id, county);
      });
    }
    MAP.markers[`${county}:${area.id}`] = marker;
  }
}

function tooltip(area, status) {
  const el = document.createElement("span"); // textContent: names never become HTML.
  el.textContent = status
    ? `${area.name} · ${state.config.labels[state.lang][status].split(":")[0]}`
    : area.name;
  return el;
}

function refreshMap({ move = false, animate = true } = {}) {
  const selected = $("#area").value, force = $("#force").value;
  const area = countyView().areas.find((item) => item.id === selected);
  text($("#map-scope"), area ? `${area.name} · ${countyView().name}` : UI[state.lang].bothCounties);
  text($("#map-hint"), UI[state.lang][area ? "map_hint" : "countySearchHint"]);
  $("#reset-area").hidden = !area;
  if (!MAP.view) return;
  for (const [county, data] of Object.entries(state.config.counties)) for (const area of data.areas) {
    const results = county === state.county ? MAP.status[area.id] : null;
    const status = state.selectedTopic ? results?.topics?.[state.selectedTopic] : results?.[force];
    const marker = MAP.markers[`${county}:${area.id}`], isSel = county === state.county && area.id === selected;
    marker.setStyle({
      radius: isSel ? 11 : status ? 8 : 6,
      color: "#ffffff", // A white ring reads on light and dark tiles.
      weight: isSel ? 3.5 : 1.5,
      fillColor: STATUS_COLOR[status === "sources_found" ? "matched" : status] || (isSel ? "#191919" : "#8a8a8a"),
      fillOpacity: status || isSel ? 0.95 : 0.7,
    });
    if (isSel) marker.bringToFront();
    marker.unbindTooltip().bindTooltip(tooltip(area, status), { permanent: isSel, direction: "top", offset: [0, -8] });
  }
  if (!move) return;
  if (!animate) {
    if (area) MAP.view.setView([area.lat, area.lon], 12, { animate: false });
  } else if (area) {
    MAP.view.flyTo([area.lat, area.lon], 12, { duration: 0.8 });
  } else {
    MAP.view.flyToBounds(Object.values(state.config.counties).flatMap((county) => county.bounds), { padding: [24, 24], duration: 0.8 });
  }
}

function markResult(area, data) {
  if (!area) return; // Whole county: no single dot.
  // Remember the last result per element so switching filters never borrows an unrelated status.
  const briefs = data.briefs || { [data.topic]: data };
  const statuses = MAP.status[area] ??= {};
  statuses.records ??= {};
  Object.assign(statuses.records, briefs);
  statuses.topics ??= {};
  for (const [topic, brief] of Object.entries(briefs)) statuses.topics[topic] = boardState([brief]);
  for (const force of ["", ...state.config.forces]) {
    const topics = state.config.topics.filter((item) => !force || item.forces.includes(force));
    const states = topics.map((item) => statuses.records[item.id]);
    if (states.length && states.every(Boolean)) statuses[force] = boardState(states);
  }
  refreshMap();
}

function boardState(briefs) {
  if (briefs.some((b) => b.findings.length)) return "matched";
  if (briefs.some((b) => b.search_state === "matched")) return "sources_found";
  return briefs.every((b) => b.search_state === "unavailable") ? "unavailable" : "no_match";
}

// ---------------------------------------------------------------- progress

const timers = {};

function resetProgress(kind) {
  const box = $("#progress");
  box.hidden = false;
  box.classList.toggle("is-board", kind === "board");
  box.querySelector(".steps").hidden = kind === "board";
  box.querySelector('[data-step="synthesis"]').hidden = !state.config.keys.anthropic;
  box.querySelector(".board-progress").hidden = kind !== "board";
  $("#empty").hidden = true;
  state.result = null;
  state.boilPlaces = null;
  state.boilFailed = false;
  foldProgress(false);
  $("#progress-toggle").hidden = true;
  showPlaceholder();
  box.querySelectorAll(".steps li").forEach((li) => { li.className = ""; text(li.querySelector(".time"), ""); });
  box.querySelector(".hosts").replaceChildren();
  box.querySelector(".bar span").style.width = "0%";
  text(box.querySelector(".count"), "");
  Object.values(timers).forEach(clearInterval);
}

function startStep(name) {
  const items = [...document.querySelectorAll("#progress .steps li")];
  items.forEach((li) => {
    if (li.dataset.step === name) {
      li.className = "active";
      clearInterval(timers[name]);
      const started = performance.now(), time = li.querySelector(".time");
      timers[name] = setInterval(() => text(time, `${((performance.now() - started) / 1000).toFixed(1)} s`), 100);
    } else if (li.className === "active") {
      li.className = "done";
      clearInterval(timers[li.dataset.step]);
    }
  });
}

function showHosts(hosts) {
  const box = $("#progress .hosts");
  box.replaceChildren(...hosts.map((h, i) => {
    const chip = document.createElement("span");
    chip.className = "host";
    chip.style.animationDelay = `${i * 60}ms`;
    chip.textContent = h;
    return chip;
  }));
}

function finishSteps(data) {
  // Steps that never started were served from the cache (or not needed, e.g. Claude when nothing matched).
  const summarized = data.generated_by !== "template" && data.findings.length > 0;
  for (const [name, used] of [["search", data.search_state !== "disabled"], ["synthesis", summarized]]) {
    const li = document.querySelector(`#progress li[data-step="${name}"]`);
    if (li.className) continue;
    li.className = used ? "done" : "skipped";
    if (used) text(li.querySelector(".time"), UI[state.lang].cached);
  }
  startStep("done");
  const done = document.querySelector('#progress li[data-step="done"]');
  done.className = "done";
  clearInterval(timers.done);
  text(done.querySelector(".time"), "");
  // The answer comes first: the steps fold into "How we searched" once the brief is ready.
  text($("#progress-toggle"), UI[state.lang].howSearched);
  $("#progress-toggle").hidden = false;
  foldProgress(true);
}

function foldProgress(folded) {
  $("#progress").classList.toggle("folded", folded);
  $("#progress-toggle").setAttribute("aria-expanded", String(!folded));
}

// Grey lines where the answer will be, so nothing below jumps when it arrives (step 5).
function showPlaceholder() {
  const result = $("#result");
  const lines = [70, 95, 85, 60].map((width) => {
    const line = document.createElement("div");
    line.className = "placeholder-line";
    line.style.width = `${width}%`;
    return line;
  });
  const box = document.createElement("div");
  box.className = "placeholder";
  box.setAttribute("aria-hidden", "true");
  box.append(...lines);
  result.replaceChildren(box);
  result.hidden = false;
  result.classList.add("show");
}

// ---------------------------------------------------------------- Topic bar (redesign step 5)
// Names the element above its board, with its topics as one line of chips. Each chip presses the
// same Layers control, so it narrows the board already loaded and starts no new search.
// The answer starts at the top of the screen, right under the sticky bars.
function showTopic() {
  if (!$("#topic-bar").hidden) $("#topic-bar").scrollIntoView({ block: "start" });
}

function renderTopicBar() {
  const bar = $("#topic-bar");
  const force = $("#force").value;
  bar.hidden = !force || params.get("demo") === "1" || !state.validLink;
  if (bar.hidden) return;
  const area = countyView().areas.find((item) => item.id === $("#area").value);
  const name = state.config.labels[state.lang][force];
  text($("#topic-title"), `${area?.name ?? UI[state.lang].bothCounties} · ${name}`);
  const row = document.querySelector(`#layer-forces .force-row[data-force="${force}"]`);
  const all = document.createElement("button");
  all.type = "button";
  all.dataset.topic = "";
  all.textContent = UI[state.lang].allOf.replace("{element}", name);
  all.setAttribute("aria-pressed", String(!state.selectedTopic));
  const chips = [...(row?.querySelectorAll(".force-topic") ?? [])].map((source) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.dataset.topic = source.dataset.topic;
    chip.textContent = source.textContent;
    chip.setAttribute("aria-pressed", String(state.selectedTopic === source.dataset.topic));
    return chip;
  });
  const focused = document.activeElement?.closest?.("#topic-chips button")?.dataset.topic;
  $("#topic-chips").setAttribute("aria-label", name);
  $("#topic-chips").replaceChildren(all, ...chips);
  if (focused !== undefined) $("#topic-chips").querySelector(`button[data-topic="${focused}"]`)?.focus({ preventScroll: true });
}

// ---------------------------------------------------------------- requests

function request(path, query, handlers, signal) {
  return new Promise((resolve, reject) => {
    const source = new EventSource(`${path}?${new URLSearchParams(query)}`);
    signal.addEventListener("abort", () => { source.close(); resolve(null); }, { once: true });
    for (const [kind, fn] of Object.entries(handlers)) {
      source.addEventListener(kind, (e) => fn(JSON.parse(e.data)), { signal });
    }
    source.addEventListener("result", (e) => { source.close(); resolve(JSON.parse(e.data)); }, { signal });
    source.addEventListener("error", (e) => {
      source.close();
      reject(new Error(e.data ? JSON.parse(e.data).message : "Connection lost."));
    }, { signal });
  });
}

function render({ html, data }) {
  const result = $("#result");
  state.result = { county: state.county, area: $("#area").value, data };
  state.boilPlaces = mergeBoilPlaces([data]);
  state.boilFailed = false;
  renderBoilPlaces();
  result.classList.remove("show");
  result.innerHTML = html; // Server-rendered and escaped by brief.py (_h).
  filterResult();
  void result.offsetWidth; // Restart the fade-in.
  result.classList.add("show");
  markResult(state.result.area, data);
}

function renderCountyBriefs(results) {
  const result = $("#result");
  const first = results.find((entry) => entry.value)?.value;
  state.result = { county: state.county, area: "", data: first.data, countyResults: results };
  state.boilPlaces = mergeBoilPlaces(results.filter((entry) => entry.value).map((entry) => entry.value.data));
  state.boilFailed = false;
  renderBoilPlaces();
  result.classList.remove("show");
  result.replaceChildren();
  for (const entry of results) {
    const section = document.createElement("section");
    const heading = document.createElement("h2");
    heading.textContent = state.config.counties[entry.county].name;
    section.append(heading);
    if (entry.value) {
      const content = document.createElement("div");
      content.innerHTML = entry.value.html;
      for (const topic of content.querySelectorAll("section.topic")) topic.dataset.topicId = topic.id;
      for (const card of content.querySelectorAll(".card")) {
        const link = card.querySelector("h3 a");
        if (link) card.dataset.topicId = link.hash.slice(1);
      }
      for (const node of content.querySelectorAll("[id]")) node.id = `${entry.county}-${node.id}`;
      for (const link of content.querySelectorAll('a[href^="#"]')) {
        link.setAttribute("href", `#${entry.county}-${link.getAttribute("href").slice(1)}`);
      }
      section.append(content);
    } else {
      const message = document.createElement("p");
      message.className = "error";
      message.textContent = `${UI[state.lang].error}: ${entry.error}`;
      section.append(message);
    }
    result.append(section);
  }
  filterResult();
  void result.offsetWidth;
  result.classList.add("show");
}

function filterResult() {
  const result = $("#result"), last = state.result, force = $("#force").value;
  if (isMapTopic(state.selectedTopic)) {
    result.hidden = true;
    $("#empty").hidden = true;
    return;
  }
  const topics = new Set(state.selectedTopic ? [state.selectedTopic] : [...$("#topic").options].map((o) => o.value).filter((id) => !isMapTopic(id)));
  // A full board can be narrowed locally. Don't present a partial board as a complete one.
  const show = last && last.area === $("#area").value && last.data.language === state.lang &&
    (last.data.briefs ? [...topics].every((id) => last.data.briefs[id]) : last.data.topic === $("#topic").value);
  result.hidden = !show;
  $("#empty").hidden = Boolean(show);
  if (!show || !last.data.briefs) return;

  result.querySelectorAll(".grid").forEach((grid) => {
    // One chosen topic shows its full section directly, not a summary card on top of it (step 5).
    grid.hidden = Boolean(state.selectedTopic);
    // The board's own "Generated" line repeats the one in the topic's section.
    const header = grid.previousElementSibling;
    if (header?.matches("p.meta")) header.hidden = Boolean(state.selectedTopic);
    grid.classList.toggle("filtered", Boolean(force));
    grid.querySelectorAll(".force").forEach((col) => {
      col.querySelector("h2").hidden = Boolean(force) && col.dataset.force !== force;
    });
    grid.querySelectorAll(".card").forEach((card) => {
      card.hidden = !topics.has(card.dataset.topicId || card.querySelector("h3 a").hash.slice(1));
    });
  });
  result.querySelectorAll("section.topic").forEach((section) => {
    section.hidden = !topics.has(section.dataset.topicId || section.id);
  });
  result.querySelectorAll(".empty-topics").forEach((details) => {
    const count = details.querySelectorAll("section.topic:not([hidden])").length;
    details.hidden = count === 0;
    text(details.querySelector("summary"), `${state.config.labels[state.lang].empty_topics} (${count})`);
  });
}

function fail(err) {
  Object.values(timers).forEach(clearInterval);
  state.boilFailed = true;
  renderBoilPlaces();
  $("#progress").hidden = true;
  const box = document.createElement("div");
  box.className = "error";
  box.textContent = `${UI[state.lang].error}: ${err.message}`;
  $("#result").hidden = false;
  $("#result").replaceChildren(box);
  $("#result").classList.add("show");
}

async function runSearch(kind, query, handlers) {
  if (!state.validLink) return;
  state.search?.abort();
  const search = new AbortController();
  state.search = search;
  setBusy(true);
  resetProgress(kind);
  if (kind === "brief") startStep("search");
  try {
    if (!query.area && params.get("demo") !== "1") {
      const counties = Object.keys(state.config.counties);
      const settled = await Promise.allSettled(counties.map((county) =>
        request(`/api/${kind}`, { ...query, county }, handlers, search.signal)));
      if (search.signal.aborted) return;
      const results = settled.map((answer, index) => ({ county: counties[index],
        value: answer.status === "fulfilled" ? answer.value : null,
        error: answer.status === "rejected" ? answer.reason.message : "" }));
      const first = results.find((entry) => entry.value)?.value;
      if (!first) throw new Error(results.map((entry) => `${state.config.counties[entry.county].name}: ${entry.error}`).join(" · "));
      if (kind === "brief") finishSteps(first.data);
      else $("#progress").hidden = true;
      renderCountyBriefs(results);
      answerReady();
      return first;
    }
    const res = await request(`/api/${kind}`, query, handlers, search.signal);
    if (search.signal.aborted) return;
    if (kind === "brief") finishSteps(res.data);
    else $("#progress").hidden = true;
    render(res);
    answerReady();
    return res;
  } catch (err) {
    if (!search.signal.aborted) {
      fail(err);
      answerReady(err.message);
    }
  } finally {
    if (state.search === search) {
      state.search = null;
      setBusy(false);
    }
  }
}

function runBrief({ fresh = false } = {}) {
  if (isMapTopic(state.selectedTopic)) return;
  const query = { county: state.county, topic: $("#topic").value, area: $("#area").value, lang: state.lang };
  if (fresh) query.fresh = "1";
  return runSearch("brief", query, {
    step: (s) => { startStep(s.step); if (s.hosts.length) showHosts(s.hosts); },
  });
}

function runBoard() {
  if (!$("#force").value || isMapTopic(state.selectedTopic)) return;
  // Always the whole element: a chosen topic only narrows the result locally.
  const query = { county: state.county, area: $("#area").value, lang: state.lang, force: $("#force").value };
  return runSearch("board", query, {
    topic: (p) => {
      $("#progress .bar span").style.width = `${(100 * p.done) / p.total}%`;
      text($("#progress .count"), `${p.done}/${p.total}`);
    },
  });
}

// One search per element: its board holds every topic, and topic chips narrow it locally.
function boardCovers(force) {
  const last = state.result;
  const ids = state.config.topics.filter((item) => !item.mapOnly && item.forces.includes(force)).map((item) => item.id);
  return Boolean(last?.data?.briefs) && last.county === state.county && last.area === $("#area").value &&
    last.data.language === state.lang && ids.every((id) => last.data.briefs[id]) &&
    (!last.countyResults || last.countyResults.every((entry) => entry.value && ids.every((id) => entry.value.data.briefs[id])));
}

function loadElementBoard() {
  const force = $("#force").value;
  if (!force || boardCovers(force)) return;
  return runBoard();
}

function setBusy(busy) {
  state.busy = busy;
  document.querySelectorAll(".controls button:not([data-county]), .controls select, #reset-area, #force, .langs button").forEach((el) => { el.disabled = busy; });
}

// ---------------------------------------------------------------- demo (?demo=1)

const speed = Math.max(0.3, Number(params.get("speed")) || 1);
let skip = null;

function wait(seconds) {
  // → resolves the current wait early.
  return new Promise((resolve) => {
    const id = setTimeout(done, seconds * 1000 * speed);
    function done() { clearTimeout(id); skip = null; resolve(); }
    skip = done;
  });
}

async function scene(id, seconds) {
  const el = $(id);
  el.hidden = false;
  requestAnimationFrame(() => el.classList.add("show"));
  await wait(seconds);
  el.classList.remove("show");
  await new Promise((r) => setTimeout(r, 600));
  el.hidden = true;
}

async function pick(select, value) {
  select.classList.add("pulse");
  select.value = value;
  select.dispatchEvent(new Event("change"));
  await wait(0.7);
  select.classList.remove("pulse");
}

function scrollTo(el) {
  if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
}

async function demo() {
  document.body.classList.add("demo");
  // The board is fetched in the background so it is ready when the story gets there.
  let boardResult = null;
  const boardReady = new Promise((resolve) => {
    // Fired after the brief starts, so the live brief keeps the progress panel.
    setTimeout(() => {
      fetchBoardQuietly().then((result) => { boardResult = result; resolve(); }, () => resolve());
    }, 0);
  });

  // The problem scene shows at once; the clock starts on Space (time to go full screen and start recording).
  const problem = $("#scene-problem");
  problem.hidden = false;
  requestAnimationFrame(() => problem.classList.add("show"));
  if (params.get("autostart") !== "1") {
    await new Promise((resolve) => document.addEventListener("keydown", function go(e) {
      if (e.key === " ") { e.preventDefault(); document.removeEventListener("keydown", go); resolve(); }
    }));
  }
  await scene("#scene-problem", 10);                        // 0:00 Problem

  $("#force").value = "";
  state.lang = "es"; applyLanguage();                        // 0:10 "Let me ask… in Spanish."
  chooseArea("doral");
  await wait(0.7);
  await pick($("#topic"), "road_closures");
  $("#go").classList.add("press");
  await wait(0.4);
  $("#go").classList.remove("press");

  await runBrief({ fresh: true });                           // 0:13 Tavily → Claude, live
  await wait(1.5);
  scrollTo($("#result"));
  await wait(3);
  scrollTo($("#timeline"));                                  // Dates on the timeline
  await wait(6);

  await boardReady;                                          // ~0:43 "unknown" topics on the board
  window.scrollTo({ top: 0, behavior: "smooth" });
  if (boardResult) {
    $("#progress").hidden = true;
    render(boardResult);
  }
  await wait(7);

  await scene("#scene-close", 3600);                        // ~0:50 Close (stays)
}

function fetchBoardQuietly() {
  // Plain EventSource without touching the progress panel or the shared stream.
  return new Promise((resolve, reject) => {
    const query = new URLSearchParams({ area: "doral", lang: "es", force: "land" });
    const source = new EventSource(`/api/board?${query}`);
    source.addEventListener("result", (e) => { source.close(); resolve(JSON.parse(e.data)); });
    source.addEventListener("error", () => { source.close(); reject(new Error("board")); });
  });
}

document.addEventListener("keydown", (e) => {
  if (e.key === "ArrowRight" && skip) skip();
  if (e.key !== "Escape") return;
  // Leaflet closes popups on Escape only when the map container itself has focus,
  // not a focused pin, zone or area marker. Close it here and keep focus where it was.
  const inMap = $("#map").contains(document.activeElement) || document.activeElement?.closest?.(".leaflet-popup");
  if (inMap && document.querySelector("#map .leaflet-popup")) {
    e.preventDefault();
    const back = document.activeElement?.closest?.(".leaflet-popup") ? MAP.popupSource : document.activeElement;
    MAP.view.closePopup();
    back?.focus?.();
  } else if (!$("#map-layers-panel").hidden) {
    e.preventDefault();
    setLayersOpen(false, true);
  } else if (!$("#map-layers-preview").hidden) {
    e.preventDefault();
    setPreviewOpen(false);
    $("#map-layers-toggle").focus();
  } else if (params.get("demo") === "1") {
    location.search = "";
  }
});

// ---------------------------------------------------------------- landing: Start and Your area (redesign step 4)
// Free official feeds only (decision D1): NWS notices and NWS street reports. Paid searches run only from
// the "Search agencies and news" button, through the same element tile as Layers.

const STORE = (() => { try { return window.localStorage; } catch { return null; } })();
const LANDING = { places: [], start: null, startAt: 0, startPending: false, feeds: {}, pending: {} };
const FRESH_MS = 60000;
const validWarnings = (body) => ["ok", "stale", "unavailable"].includes(body?.status) && Array.isArray(body.notices);
const validStreets = (body) => ["ok", "stale", "unavailable"].includes(body?.status) && Array.isArray(body.reports);

function landingOff() { return params.get("demo") === "1" || !state.linkChecked || !state.validLink; }

function renderLanding() {
  if (!state.config) return;
  const area = $("#area").value;
  $("#start-view").hidden = landingOff() || Boolean(area);
  $("#area-view").hidden = landingOff() || !area;
  if (landingOff()) return;
  if (area) renderArea(area);
  else renderStart();
}

function symbol(name) {
  const sym = document.createElement("span");
  sym.className = `sym ${name}`;
  sym.setAttribute("aria-hidden", "true");
  sym.textContent = SYMBOLS[name];
  return sym;
}

function paragraph(value, className = "") {
  const p = document.createElement("p");
  if (className) p.className = className;
  p.textContent = value;
  return p;
}

function renderStart() {
  const t = SUMMARY_TEXT[state.lang];
  text($("#start-title"), t.pickTitle);
  const search = $("#place-search");
  search.placeholder = t.pickSearch;
  search.setAttribute("aria-label", t.pickSearch);
  const box = $("#official-alerts");
  if (Date.now() - LANDING.startAt > FRESH_MS) void loadStart();
  if (!LANDING.start) {
    box.replaceChildren(paragraph(t.loading, "meta"));
  } else {
    const names = Object.fromEntries(Object.entries(state.config.counties).map(([id, view]) => [id, shortCounty(view.name)]));
    const rows = officialAlerts(LANDING.start, names, state.lang);
    const top = rows.some((row) => row.state === "reported") ? "reported" : rows.some((row) => row.state === "failed") ? "failed" : "none";
    const title = paragraph("");
    title.append(symbol(top), Object.assign(document.createElement("b"), { textContent: t.officialTitle }));
    box.replaceChildren(title, ...rows.map((row) => paragraph(row.text, row.state === "reported" ? "" : "meta")),
      paragraph(`NWS · ${t.notProof}`, "meta"));
  }
  const places = filterPlaces(LANDING.places, search.value);
  const list = $("#place-list");
  const count = search.value.trim() ? (places.length ? t.placesFound.replace("{n}", places.length) : t.pickNone.replace("{q}", search.value.trim())) : "";
  if ($("#place-count").textContent !== count) text($("#place-count"), count);
  if (!places.length) {
    list.replaceChildren(Object.assign(document.createElement("li"), { className: "none",
      textContent: t.pickNone.replace("{q}", search.value.trim()) }));
    return;
  }
  const items = [];
  let county = null;
  for (const place of places) {
    if (place.county !== county) {
      county = place.county;
      items.push(Object.assign(document.createElement("li"), { className: "group", textContent: place.countyName }));
    }
    const li = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.area = place.id;
    button.dataset.county = place.county;
    button.textContent = place.name;
    li.append(button);
    items.push(li);
  }
  list.replaceChildren(...items);
}

async function loadStart() {
  if (LANDING.startPending) return;
  LANDING.startPending = true;
  const results = await countyRequests("flood-warnings", validWarnings);
  LANDING.startPending = false;
  LANDING.start = results;
  LANDING.startAt = Date.now();
  renderLanding();
}

async function loadAreaFeeds(county) {
  if (LANDING.pending[county]) return;
  LANDING.pending[county] = true;
  const read = async (path, valid) => {
    try {
      const response = await fetch(`/api/${path}?county=${county}`);
      const body = await response.json();
      return response.ok && valid(body) ? body : null;
    } catch {
      return null;
    }
  };
  // Each feed fills its own lines when it arrives: slow street reports must not hold back storm alerts.
  const feeds = LANDING.feeds[county] ??= {};
  const show = (name) => (body) => {
    feeds[name] = body;
    feeds[`${name}At`] = Date.now();
    renderLanding();
  };
  await Promise.all([read("flood-warnings", validWarnings).then(show("warnings")),
    read("storm-reports", validStreets).then(show("streets")),
    // Readings from both counties: a place near the county line may be closest to the other side's.
    read("tide-gauges", (body) => Array.isArray(body?.gauges)).then(show("tides")),
    countyRequests("firms", (body) => Array.isArray(body?.detections)).then((results) =>
      Object.values(results).filter(Boolean).flatMap((body) => body.detections)).then(show("detections"))]);
  LANDING.pending[county] = false;
  feeds.at = Date.now();
  renderLanding();
}

function renderArea(id) {
  const t = SUMMARY_TEXT[state.lang];
  const place = countyView().areas.find((item) => item.id === id);
  text($("#area-name"), `${place?.name ?? id} · ${countyView().name.replace(/ County$/, "")}`);
  text($("#change-area"), t.change);
  const view = $("#area-view");
  const feeds = LANDING.feeds[state.county] ?? {};
  if (!feeds.at || Date.now() - feeds.at > FRESH_MS) void loadAreaFeeds(state.county);
  if (feeds.at) view.dataset.loaded = state.county;
  else delete view.dataset.loaded;
  const lines = elementLines({ warnings: feeds.warnings, streets: feeds.streets, place, tides: feeds.tides,
    detections: feeds.detections, countyName: shortCounty(countyView().name),
    lang: state.lang, checkedAt: feeds.warningsAt, streetsCheckedAt: feeds.streetsAt });
  // Update each line in place: a feed arriving must not replace a button under a tap, or move keyboard focus.
  const list = $("#element-lines");
  for (const line of lines) {
    const li = list.querySelector(`li[data-force="${line.force}"]`) ?? list.appendChild(elementLine(line.force));
    li.dataset.state = line.state;
    const name = state.config.labels[state.lang][line.force];
    const button = li.querySelector("button");
    text(button, t.search);
    button.setAttribute("aria-label", t.searchFull.replace("{element}", name));
    li.querySelector(".sym").replaceWith(symbol(line.state));
    text(li.querySelector("b"), name);
    // The state is said in words by the line itself; screen readers also hear it named.
    text(li.querySelector(".sr-only"), line.state === "loading" ? "" : t[line.state]);
    text(li.querySelector("p"), line.text);
    text(li.querySelector("p.meta"), line.detail);
  }
}

function elementLine(force) {
  const li = document.createElement("li");
  li.className = "element-line";
  li.dataset.force = force;
  const head = document.createElement("div");
  head.className = "head";
  const button = document.createElement("button");
  button.type = "button";
  button.className = "secondary search-element";
  button.dataset.force = force;
  head.append(symbol("loading"), document.createElement("b"),
    Object.assign(document.createElement("span"), { className: "sr-only" }), button);
  li.append(head, paragraph(""), paragraph("", "meta"));
  return li;
}

function initLanding() {
  LANDING.places = placeList(state.config);
  $("#place-search").addEventListener("input", renderStart);
  $("#place-search").addEventListener("keydown", (event) => {
    if (event.key !== "Enter" || !event.target.value.trim()) return;
    event.preventDefault();
    $("#place-list button[data-area]")?.click();
  });
  $("#place-list").addEventListener("click", (event) => {
    const button = event.target.closest("button[data-area]");
    if (!button) return;
    chooseArea(button.dataset.area, button.dataset.county);
    if ($("#area").value === button.dataset.area) $("#area-name").focus();
  });
  $("#change-area").addEventListener("click", () => {
    chooseArea("");
    $("#place-search").value = "";
    renderStart();
    $("#place-search").focus();
  });
  // A line's search is the element's board, the same paid search as its tile in Layers.
  $("#element-lines").addEventListener("click", (event) => {
    const button = event.target.closest("button[data-force]");
    if (!button) return;
    state.focusAnswer = true;
    document.querySelector(`#layer-forces .force-row[data-force="${button.dataset.force}"] .force-tile`)?.click();
    showTopic();
    if (!state.search) answerReady();  // Served from the page already: no search ran.
  });
}

// Keyboard and screen-reader users land on the answer's heading and hear one short line (step 7).
function answerReady(error) {
  const title = $("#topic-title");
  text($("#search-status"), error ? `${UI[state.lang].error}: ${error}` : UI[state.lang].ready.replace("{title}", title.textContent));
  if (!state.focusAnswer) return;
  state.focusAnswer = false;
  if (!$("#topic-bar").hidden) title.focus({ preventScroll: true });
}

// ---------------------------------------------------------------- start

async function start() {
  state.config = await (await fetch("/api/config")).json();
  state.config.topics.push(...MAP_TOPICS);
  const boardTopic = params.get("board_topic");
  if (state.config.topics.some((item) => item.id === boardTopic && item.forces.includes(params.get("force")))) {
    state.selectedTopic = boardTopic;
  }
  if (params.get("demo") !== "1" && Object.hasOwn(state.config.counties, params.get("county"))) {
    state.county = params.get("county");
  }
  const area = params.get("area");
  $("#area").value = countyView().areas.some((item) => item.id === area) ? area : "";
  applyLanguage();
  $("#force").disabled = false;
  document.querySelectorAll(".langs button").forEach((b) => b.addEventListener("click", () => {
    state.lang = b.dataset.lang;
    MAP.view?.closePopup();
    applyLanguage();
    selectionChanged();
  }));
  initMap();
  initLayerControl();
  $("#force").addEventListener("change", () => {
    fillTopics(); selectionChanged(); syncWaterFeed(); MAP.fema?.update();
  });
  $("#water-refresh").addEventListener("click", refreshWarnings);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) syncWaterFeed();
  });
  $("#reset-area").addEventListener("click", () => chooseArea(""));
  $("#topic").addEventListener("change", () => {
    if (state.selectedTopic) state.selectedTopic = $("#topic").value;
    updateTopicButtons();
    renderWaterLayers();
    selectionChanged();
    syncWaterFeed(); // A chip can start or stop the street reports.
  });
  $("#go").addEventListener("click", () => runBrief());
  // Shareable links: ?area=doral&topic=road_closures&lang=es&run=brief (or run=board).
  state.validLink = params.get("demo") === "1" || (
    (!params.has("force") || params.get("force") === $("#force").value) &&
    (!params.has("board_topic") || params.get("board_topic") === state.selectedTopic) &&
    (!params.has("county") || params.get("county") === state.county) &&
    (!params.has("area") || params.get("area") === $("#area").value) &&
    (!params.has("lang") || Object.hasOwn(UI, params.get("lang"))) &&
    (params.get("run") !== "brief" || !params.has("topic") || params.get("topic") === $("#topic").value)
  );
  state.linkChecked = true;
  if (!state.validLink) {
    fail(new Error(UI[state.lang].invalidLink));
    return;
  }
  initLanding();
  $("#progress-toggle").addEventListener("click", () => foldProgress(!$("#progress").classList.contains("folded")));
  $("#topic-chips").addEventListener("click", (event) => {
    const chip = event.target.closest("button[data-topic]");
    if (!chip) return;
    const row = document.querySelector(`#layer-forces .force-row[data-force="${$("#force").value}"]`);
    (chip.dataset.topic ? row?.querySelector(`.force-topic[data-topic="${chip.dataset.topic}"]`) : row?.querySelector(".force-tile"))?.click();
    showTopic();
  });
  const plainVisit = [...params.keys()].every((key) => key === "lang");
  const remembered = plainVisit && params.get("demo") !== "1" ? readRemembered(STORE, state.config) : null;
  if (remembered) chooseArea(remembered.id, remembered.county);
  renderLanding();
  filterResult(); // Shared direct-data links also hide the searched-brief prompt.
  MAP.fema?.update(); // Show the known high-risk flood zones by default.
  renderWaterLayers();
  syncWaterFeed();
  if (params.get("demo") === "1") demo();
  else if (params.get("run") === "brief") runBrief();
  else if (params.get("run") === "board") runBoard();
}

start();
