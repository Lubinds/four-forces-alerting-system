// FourForces Watch web page. Talks to fourforces/app.py:
//   GET /api/config               menus (areas, topics, labels)
//   GET /api/brief?topic&area&lang   Server-Sent Events: step… → result | error
//   GET /api/board?area&lang         Server-Sent Events: topic… → result | error
// Brief and board HTML come from the server, already escaped (the same code as the static reports).
// ?demo=1 plays the 60-second video demo in this one window: Space starts, → skips ahead, Esc stops.
// ?area=…&topic=…&lang=…&run=brief|board opens a result directly.

"use strict";

const UI = {
  es: {
    area: "Zona", topic: "Tema", go: "Obtener resumen", board: "Tablero de las cuatro fuerzas",
    step_search: "busca solo en fuentes oficiales aprobadas", step_synthesis: "escribe un resumen corto con fechas y fuentes citadas",
    step_done: "Listo", topics_done: "temas listos", cached: "desde caché", county: "Todo el condado",
    hint: "Elige una zona y un tema, y pulsa «Obtener resumen».", error: "No se pudo completar",
  },
  en: {
    area: "Area", topic: "Topic", go: "Get brief", board: "Four forces board",
    step_search: "searches approved official sources only", step_synthesis: "writes a short summary with dates and cited sources",
    step_done: "Ready", topics_done: "topics done", cached: "from cache", county: "Whole county",
    hint: "Pick an area and a topic, then press “Get brief”.", error: "Could not complete",
  },
};

const $ = (sel) => document.querySelector(sel);
const params = new URLSearchParams(location.search);
const state = { lang: params.get("lang") === "en" ? "en" : "es", config: null, source: null, busy: false };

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
}

function option(value, label) {
  const o = document.createElement("option");
  o.value = value;
  o.textContent = label;
  return o;
}

function fillMenus() {
  const area = $("#area"), topic = $("#topic");
  const keepArea = area.value || "doral", keepTopic = topic.value || "road_closures";
  area.replaceChildren(option("", `${UI[state.lang].county} (${state.config.county})`),
    ...[...state.config.areas].sort((a, b) => a.name.localeCompare(b.name)).map((a) => option(a.id, a.name)));
  const labels = state.config.labels[state.lang];
  topic.replaceChildren(...state.config.forces.map((force) => {
    const group = document.createElement("optgroup");
    group.label = `${state.config.symbols[force]} ${labels[force]}`;
    state.config.topics.filter((x) => x.forces[0] === force)
      .forEach((x) => group.append(option(x.id, x.labels[state.lang])));
    return group;
  }));
  area.value = keepArea;
  topic.value = keepTopic;
}

// ---------------------------------------------------------------- progress

const timers = {};

function resetProgress(kind) {
  const box = $("#progress");
  box.hidden = false;
  box.classList.toggle("is-board", kind === "board");
  box.querySelector(".steps").hidden = kind === "board";
  box.querySelector(".board-progress").hidden = kind !== "board";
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
}

// ---------------------------------------------------------------- requests

function request(path, query, handlers) {
  // One stream at a time: a new request replaces the previous one.
  if (state.source) state.source.close();
  return new Promise((resolve, reject) => {
    const source = new EventSource(`${path}?${new URLSearchParams(query)}`);
    state.source = source;
    for (const [kind, fn] of Object.entries(handlers)) {
      source.addEventListener(kind, (e) => fn(JSON.parse(e.data)));
    }
    source.addEventListener("result", (e) => { source.close(); resolve(JSON.parse(e.data)); });
    source.addEventListener("error", (e) => {
      source.close();
      reject(new Error(e.data ? JSON.parse(e.data).message : "Connection lost."));
    });
  });
}

function render(html) {
  const result = $("#result");
  $("#empty").hidden = true;
  result.classList.remove("show");
  result.innerHTML = html; // Server-rendered and escaped by brief.py (_h).
  void result.offsetWidth; // Restart the fade-in.
  result.classList.add("show");
}

function fail(err) {
  const box = document.createElement("div");
  box.className = "error";
  box.textContent = `${UI[state.lang].error}: ${err.message}`;
  $("#result").replaceChildren(box);
}

async function runBrief({ fresh = false } = {}) {
  setBusy(true);
  resetProgress("brief");
  $("#result").replaceChildren();
  startStep("search");
  try {
    const query = { topic: $("#topic").value, area: $("#area").value, lang: state.lang };
    if (fresh) query.fresh = "1";
    const res = await request("/api/brief", query, {
      step: (s) => { startStep(s.step); if (s.hosts.length) showHosts(s.hosts); },
    });
    finishSteps(res.data);
    render(res.html);
    return res;
  } catch (err) {
    fail(err);
  } finally {
    setBusy(false);
  }
}

function boardRequest() {
  return request("/api/board", { area: $("#area").value, lang: state.lang }, {
    topic: (p) => {
      $("#progress .bar span").style.width = `${(100 * p.done) / p.total}%`;
      text($("#progress .count"), `${p.done}/${p.total}`);
    },
  });
}

async function runBoard() {
  setBusy(true);
  resetProgress("board");
  $("#result").replaceChildren();
  try {
    const res = await boardRequest();
    $("#progress").hidden = true; // The bar has done its job; the board starts right below the controls.
    render(res.html);
    return res;
  } catch (err) {
    fail(err);
  } finally {
    setBusy(false);
  }
}

function setBusy(busy) {
  state.busy = busy;
  document.querySelectorAll(".controls button, .controls select").forEach((el) => { el.disabled = busy; });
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
  let boardHtml = null;
  const boardReady = new Promise((resolve) => {
    // Fired after the brief starts, so the live brief keeps the progress panel.
    setTimeout(() => {
      fetchBoardQuietly().then((html) => { boardHtml = html; resolve(); }, () => resolve());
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

  state.lang = "es"; applyLanguage();                        // 0:10 "Let me ask… in Spanish."
  await pick($("#area"), "doral");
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
  if (boardHtml) {
    $("#progress").hidden = true;
    render(boardHtml);
  }
  await wait(7);

  await scene("#scene-close", 3600);                        // ~0:50 Close (stays)
}

function fetchBoardQuietly() {
  // Plain EventSource without touching the progress panel or the shared stream.
  return new Promise((resolve, reject) => {
    const query = new URLSearchParams({ area: "doral", lang: "es" });
    const source = new EventSource(`/api/board?${query}`);
    source.addEventListener("result", (e) => { source.close(); resolve(JSON.parse(e.data).html); });
    source.addEventListener("error", () => { source.close(); reject(new Error("board")); });
  });
}

document.addEventListener("keydown", (e) => {
  if (e.key === "ArrowRight" && skip) skip();
  if (e.key === "Escape") location.search = "";
});

// ---------------------------------------------------------------- start

async function start() {
  state.config = await (await fetch("/api/config")).json();
  applyLanguage();
  document.querySelectorAll(".langs button").forEach((b) => b.addEventListener("click", () => {
    state.lang = b.dataset.lang;
    applyLanguage();
  }));
  $("#go").addEventListener("click", () => runBrief());
  $("#board").addEventListener("click", () => runBoard());
  // Shareable links: ?area=doral&topic=road_closures&lang=es&run=brief (or run=board).
  if (params.has("area")) $("#area").value = params.get("area");
  if (params.has("topic")) $("#topic").value = params.get("topic");
  if (params.get("demo") === "1") demo();
  else if (params.get("run") === "brief") runBrief();
  else if (params.get("run") === "board") runBoard();
}

start();
