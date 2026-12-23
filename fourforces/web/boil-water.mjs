// Approximate Boil water pins. The server adds `places` to boil-water briefs: the county's
// cities and neighborhoods named in a finding. A pin sits on that place's marker point,
// never on the affected blocks, and its popup quotes the findings that named it.

const TEXT = {
  en: {
    waiting: "Places appear after the Water results load.",
    failed: "The Water results did not load, so there are no places to pin.",
    none: "No city or neighborhood named in boil-water findings.",
    places: "{n} places named in findings · approximate",
    approximate: "Approximate location: named in a boil-water finding. Notices usually cover a few blocks; check the source in the results.",
  },
  es: {
    waiting: "Los lugares aparecen al cargar los resultados de Agua.",
    failed: "Los resultados de Agua no cargaron, así que no hay lugares para marcar.",
    none: "Ningún hallazgo de agua hervida nombra una ciudad o vecindario.",
    places: "{n} lugares nombrados en hallazgos · aproximado",
    approximate: "Ubicación aproximada: nombrada en un hallazgo de agua hervida. Los avisos suelen cubrir pocas cuadras; consulte la fuente en los resultados.",
  },
};

// The places of one brief or board answer, or null when it has no boil-water brief.
export function boilPlaces(data) {
  const brief = data?.briefs ? data.briefs.boil_water : data?.topic === "boil_water" ? data : null;
  return Array.isArray(brief?.places) ? brief.places : null;
}

// Merges answers (one per county); a place named in two answers keeps every finding once.
export function mergeBoilPlaces(answers) {
  const lists = answers.map(boilPlaces).filter(Boolean);
  if (!lists.length) return null;
  const merged = new Map();
  for (const place of lists.flat()) {
    const key = `${place.id}|${place.lat}|${place.lon}`;
    const known = merged.get(key);
    if (known) known.findings = [...new Set([...known.findings, ...place.findings])];
    else merged.set(key, { ...place, findings: [...place.findings] });
  }
  return [...merged.values()];
}

export function boilStatus(places, lang, failed = false) {
  const text = TEXT[lang] ?? TEXT.en;
  if (!places) return failed ? text.failed : text.waiting;
  return places.length ? text.places.replace("{n}", String(places.length)) : text.none;
}

export function boilDetails(doc, place, lang) {
  const text = TEXT[lang] ?? TEXT.en;
  const box = doc.createElement("div");
  box.className = "boil-place-detail";
  const name = doc.createElement("strong");
  name.textContent = place.name;
  const note = doc.createElement("p");
  note.className = "street-report-meta";
  note.textContent = text.approximate;
  box.append(name, note);
  for (const finding of place.findings) {
    const quote = doc.createElement("p");
    quote.textContent = finding;
    box.append(quote);
  }
  return box;
}

export function createBoilOverlay(leaflet, map, popup) {
  const group = leaflet.layerGroup();
  const icon = leaflet.divIcon({
    className: "boil-place-pin", html: '<span aria-hidden="true"></span>',
    iconSize: [24, 24], iconAnchor: [12, 12], popupAnchor: [0, -10],
  });
  let drawn = null;
  return (places, { visible, lang }) => {
    if (!visible || !places?.length) {
      group.remove();
      return [];
    }
    const key = `${lang}|${places.map((place) => `${place.id}:${place.findings.length}`).join(",")}`;
    if (key !== drawn) {
      group.clearLayers();
      for (const place of places) {
        leaflet.marker([place.lat, place.lon], { icon, title: place.name, alt: place.name, keyboard: true, riseOnHover: true })
          .bindPopup(() => popup(place), { autoPan: false })
          .addTo(group);
      }
      drawn = key;
    }
    if (!map.hasLayer(group)) group.addTo(map);
    return places;
  };
}
