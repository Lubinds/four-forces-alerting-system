// Area-first landing (redesign step 4, decisions D1–D3 in docs/redesign/2-structure.md).
// "Your area" is built from free official feeds only: NWS notices (/api/flood-warnings) for Air, Water
// and Fire, NWS street-flood reports (/api/storm-reports) for Land. Paid searches stay one tap away.
// Pure functions here; app.js fetches and draws.

// The NWS notice layers behind each element's line (combineWarnings' layer ids).
export const NOTICE_LAYERS = { air: ["storms", "smoke"], water: ["flood", "coastal", "rip"], fire: ["heat", "wildfire"] };

// The states of a line: a symbol and words, never color alone (step 2, "Reading order").
export const SYMBOLS = { reported: "●", none: "◐", failed: "✕", unchecked: "○", loading: "…" };

export const SUMMARY_TEXT = {
  en: {
    pickTitle: "Where are you?", pickSearch: "Search 66 places, e.g. Doral", pickNone: "No place matches “{q}”.",
    officialTitle: "Active official alerts", change: "Change", search: "Search sources", searchFull: "Search agencies and news: {element}",
    summaryTitle: "Your area", checkLive: "Check live",
    loading: "Checking official feeds…",
    reported: "Reported", none: "Nothing active", failed: "Check failed", unchecked: "Not checked",
    nwsNone: "No active NWS alerts", nwsFailed: "Could not reach NWS: status unknown",
    nwsStale: "NWS refresh failed: these alerts may have changed",
    notProof: "not proof of safety", until: "until {time}", more: "+{n} more", checked: "{time}",
    streetsSome: "{n} NWS street-flood report(s) in {county}", streetsNone: "No NWS street-flood reports",
    streetsFailed: "Could not reach NWS street reports", landGap: "Closures and power: no automatic feed",
    allCounties: "Miami-Dade and Broward", noneActive: "{county}: none active",
    placesFound: "{n} place(s). Enter opens the first.",
  },
  es: {
    pickTitle: "¿Dónde estás?", pickSearch: "Busca entre 66 lugares, p. ej. Doral", pickNone: "Ningún lugar coincide con «{q}».",
    officialTitle: "Alertas oficiales vigentes", change: "Cambiar", search: "Buscar fuentes", searchFull: "Buscar en agencias y noticias: {element}",
    summaryTitle: "Tu zona", checkLive: "Consulta en vivo",
    loading: "Consultando fuentes oficiales…",
    reported: "Reportado", none: "Nada vigente", failed: "Falló la consulta", unchecked: "Sin consultar",
    nwsNone: "Sin alertas vigentes del NWS", nwsFailed: "No se pudo consultar el NWS: estado desconocido",
    nwsStale: "Falló la actualización del NWS: estas alertas pueden haber cambiado",
    notProof: "no prueba que no haya riesgo", until: "hasta {time}", more: "+{n} más", checked: "{time}",
    streetsSome: "{n} reporte(s) del NWS de calles inundadas en {county}", streetsNone: "Sin reportes del NWS de calles inundadas",
    streetsFailed: "No se pudieron consultar los reportes de calles del NWS", landGap: "Cierres y apagones: sin fuente automática",
    allCounties: "Miami-Dade y Broward", noneActive: "{county}: ninguna vigente",
    placesFound: "{n} lugar(es). Intro abre el primero.",
  },
};

const fill = (template, values) => template.replace(/\{(\w+)\}/g, (_, key) => String(values[key] ?? ""));

// Warning before watch before advisory before statement; then the soonest end.
const RANK = [/warning/i, /watch/i, /advisory/i];
const rank = (notice) => {
  const index = RANK.findIndex((pattern) => pattern.test(notice.event || ""));
  return index === -1 ? RANK.length : index;
};
export const byConcern = (a, b) => rank(a) - rank(b) || Date.parse(a.endsAt) - Date.parse(b.endsAt);

export function shortTime(timestamp, lang, withDay = true) {
  return new Date(timestamp).toLocaleString(lang === "es" ? "es-US" : "en-US", {
    timeZone: "America/New_York", ...(withDay ? { weekday: "short" } : {}), hour: "numeric", minute: "2-digit",
  });
}

/** "Miami-Dade County" → "Miami-Dade": the short name reads the same in English and Spanish (step 6). */
export const shortCounty = (name) => name.replace(/ County$/, "");

/** Every selectable place, Miami-Dade first, each with its county: the list behind "Where are you?". */
export function placeList(config) {
  return Object.entries(config.counties).flatMap(([county, view]) =>
    [...view.areas].sort((a, b) => a.name.localeCompare(b.name)).map((area) =>
      ({ id: area.id, name: area.name, county, countyName: shortCounty(view.name) })));
}

const fold = (value) => value.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();

/** Places whose name contains the query, ignoring case and accents; names that start with it come first. */
export function filterPlaces(places, query) {
  const q = fold(query || "");
  if (!q) return places;
  const hits = places.filter((place) => fold(place.name).includes(q));
  return [...hits.filter((place) => fold(place.name).startsWith(q)), ...hits.filter((place) => !fold(place.name).startsWith(q))];
}

/**
 * One line per element for the chosen county.
 * warnings: the county's /api/flood-warnings answer, null if it could not be read, undefined while it loads.
 * streets: the county's /api/storm-reports answer, likewise. Each feed fills its own lines when it arrives.
 * Returns [{force, state, text, detail}], where state is reported | none | failed | unchecked | loading.
 */
export function elementLines({ warnings, streets, countyName, lang, now = Date.now(), checkedAt = now, streetsCheckedAt = checkedAt }) {
  const t = SUMMARY_TEXT[lang];
  const checked = fill(t.checked, { time: shortTime(checkedAt, lang, false) });
  const streetsChecked = fill(t.checked, { time: shortTime(streetsCheckedAt, lang, false) });
  const loading = (force) => ({ force, state: "loading", text: t.loading, detail: "NWS" });
  const okWarnings = warnings && ["ok", "stale"].includes(warnings.status);
  const lines = Object.entries(NOTICE_LAYERS).map(([force, layers]) => {
    if (warnings === undefined) return loading(force);
    if (!okWarnings) return { force, state: "failed", text: t.nwsFailed, detail: `NWS · ${checked}` };
    const active = warnings.notices
      .filter((notice) => layers.includes(notice.layer) && Date.parse(notice.expiresAt) > now)
      .sort(byConcern);
    if (!active.length) {
      return { force, state: "none", text: t.nwsNone, detail: `NWS · ${checked} · ${t.notProof}` };
    }
    const [first] = active;
    const more = active.length > 1 ? ` · ${fill(t.more, { n: active.length - 1 })}` : "";
    const stale = warnings.status === "stale" ? ` · ${t.nwsStale}` : "";
    return { force, state: "reported", text: `${first.event} · ${fill(t.until, { time: shortTime(first.endsAt, lang) })}${more}`,
      detail: `NWS · ${checked}${stale}`, url: first.url };
  });
  if (streets === undefined) return [...lines, loading("land")];
  const reports = streets && ["ok", "stale"].includes(streets.status) ? streets.reports.length : null;
  lines.push(reports === null
    ? { force: "land", state: "failed", text: t.streetsFailed, detail: t.landGap }
    : reports
      ? { force: "land", state: "reported", text: fill(t.streetsSome, { n: reports, county: countyName }), detail: `NWS · ${streetsChecked} · ${t.landGap}` }
      : { force: "land", state: "unchecked", text: t.landGap, detail: `${t.streetsNone} · ${streetsChecked}` });
  return lines;
}

/** Start view: the most concerning active NWS alert per county, before an area is chosen. */
export function officialAlerts(results, names, lang, now = Date.now()) {
  const t = SUMMARY_TEXT[lang];
  return Object.entries(results).map(([county, data]) => {
    if (!data || !["ok", "stale"].includes(data.status)) return { county, state: "failed", text: `${names[county]}: ${t.nwsFailed}` };
    const active = data.notices.filter((notice) => Date.parse(notice.expiresAt) > now).sort(byConcern);
    if (!active.length) return { county, state: "none", text: fill(t.noneActive, { county: names[county] }) };
    const more = active.length > 1 ? ` · ${fill(t.more, { n: active.length - 1 })}` : "";
    return { county, state: "reported",
      text: `${active[0].event} · ${names[county]} · ${fill(t.until, { time: shortTime(active[0].endsAt, lang) })}${more}` };
  });
}

// D3: only "county:area" is remembered, on this device.
export const AREA_KEY = "fourforces.area";
export function readRemembered(storage, config) {
  try {
    const [county, id] = (storage.getItem(AREA_KEY) || "").split(":");
    return config.counties[county]?.areas.some((area) => area.id === id) ? { county, id } : null;
  } catch {
    return null;
  }
}
export function remember(storage, county, id) {
  try {
    if (id) storage.setItem(AREA_KEY, `${county}:${id}`);
    else storage.removeItem(AREA_KEY);
  } catch { /* Private mode: nothing is kept. */ }
}
