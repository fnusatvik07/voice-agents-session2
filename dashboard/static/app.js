// Acme call dashboard. Everything that runs in the browser lives in this one file.
//
// How it works, top to bottom:
//   1. helpers          small formatting functions
//   2. state            what the page remembers
//   3. theme and tabs   light/dark, which tab is open
//   4. loading data     the server's JSON endpoints + the Refresh button
//   5. live events      WebSocket -> update the calls -> redraw
//   6. building blocks  HTML for tool cards, key/value rows, the call timeline
//   7. the tabs         one render function each (7f is the live Conveyor tab)
//   8. start-up

"use strict";

// ---------------------------------------------------------------- 1. helpers
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pad = (n) => String(n).padStart(2, "0");
const clock = (d) => `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
const hhmm = (ms) => { const d = new Date(ms); return `${pad(d.getHours())}:${pad(d.getMinutes())}`; };
const seconds = (n) => (n == null ? "–" : n.toFixed(1) + " s");
const millis = (ms) => (ms == null ? "" : ms >= 1000 ? (ms / 1000).toFixed(1) + " s" : Math.round(ms) + " ms");
const avg = (xs) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null);
const shortId = (id) => String(id).replace(/^.*?([0-9a-f]{6})[0-9a-f-]*$/i, "$1");

/** Reply-delay colour: under 1.5 s green, under 3 s amber, else red. */
const delayClass = (s) => (s < 1.5 ? "good" : s < 3 ? "mid" : "bad");

/** "14:05" for today, "Dec 12 · 14:05" for earlier days. */
function whenLabel(ms) {
  if (!ms) return "unknown time";
  const d = new Date(ms), today = new Date();
  if (d.toDateString() === today.toDateString()) return "Today " + hhmm(ms);
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric" }) + " · " + hhmm(ms);
}

const store = {   // localStorage can be blocked: every access is wrapped so the page works without it
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(key, value); } catch { /* fine */ } },
};

// ---------------------------------------------------------------- 2. state
const calls = new Map();        // call_id -> call record (same shape as the server's)
const mood = new Map();         // call_id -> {kind, text, since}: what the agent is doing right now
let tables = { orders: [], returns: [], products: [], customers: [] };
let health = null;              // last /api/health answer
let socketOpen = false;
let eventsSeen = 0;             // events since the page opened (for the badge)
let unseen = 0;                 // live-call events that arrived while another tab was open
let activeTab = "live";
let selectedCall = null;        // call open in the Calls tab
let toolFilter = "";            // tool name chosen in Agent decisions ("" = all)
let dbTab = (location.hash.match(/db=(\w+)/) || [])[1] || store.get("dbTab") || "orders";   // #db=products opens that sub-tab
const fresh = { orders: new Map(), returns: new Map() };   // id -> time first seen, for the green "NEW" rows
let knownIds = null;            // set of ids already seen, so the first load highlights nothing
const FRESH_MS = 90_000;

// ---------------------------------------------------------------- 3. theme and tabs
function setTheme(name) {
  document.documentElement.dataset.theme = name;
  $("theme").textContent = name === "light" ? "☾" : "☀";
  store.set("theme", name);
}
setTheme((location.hash.match(/theme=(light|dark)/) || [])[1] || store.get("theme") || "light");   // #theme=dark is handy for screenshots
$("theme").onclick = () => setTheme(document.documentElement.dataset.theme === "light" ? "dark" : "light");

const TABS = ["live", "conveyor", "calls", "decisions", "database", "try", "system"];

function showTab(name, remember = true) {
  if (!TABS.includes(name)) name = "live";
  activeTab = name;
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("on", b.dataset.tab === name));
  document.querySelectorAll(".pane").forEach((p) => (p.hidden = p.id !== "pane-" + name));
  if (remember) { store.set("tab", name); history.replaceState(null, "", "#tab=" + name); }
  if (name === "live") unseen = 0;
  renderAll();
  if (name === "database") loadTables();
  if (name === "system") loadHealth();
}
document.querySelectorAll(".tab").forEach((b) => (b.onclick = () => showTab(b.dataset.tab)));

/** The tab to open first: #tab=name in the URL, else the one remembered, else Live call. */
function firstTab() {
  const fromUrl = (location.hash.match(/tab=(\w+)/) || [])[1];
  return fromUrl || store.get("tab") || "live";
}

// ---------------------------------------------------------------- 4. loading data
const getJSON = (url) => fetch(url, { cache: "no-store" }).then((r) => r.json());

/** Fill in fields older records may lack, so every render function can rely on them. */
function normalise(c) {
  return { latency_log: [], interruption_log: [], node_log: [], tools: [], transcript: [], latencies: [], interruptions: 0, ...c };
}

async function loadState() {
  const data = await getJSON("/api/state");
  calls.clear();
  [...data.past, ...data.live].forEach((c) => calls.set(c.call_id, normalise(c)));
  for (const c of data.live) if (!c.ended && !mood.has(c.call_id)) setMood(c.call_id, "listen", "Listening to the caller");
  renderAll();
}

/** "+12295682932" -> "+1 (229) 568-2932", easier to read off a projector. */
function prettyPhone(n) {
  const m = /^\+1(\d{3})(\d{3})(\d{4})$/.exec(n || "");
  return m ? `+1 (${m[1]}) ${m[2]}-${m[3]}` : n;
}

async function loadInfo() {
  const info = await getJSON("/api/info");
  $("phone").textContent = info.phone_number || "(set TWILIO_PHONE_NUMBER)";
  $("try-phone").textContent = prettyPhone(info.phone_number) || "(set TWILIO_PHONE_NUMBER)";
}

async function loadTables() {
  tables = await getJSON("/api/tables");
  markFresh();
  renderDatabase();
}

/** Remember which orders / returns appeared since the last load, so they glow green for a while. */
function markFresh() {
  const ids = { orders: tables.orders.map((r) => r.number), returns: tables.returns.map((r) => r.id) };
  if (knownIds) {
    for (const kind of ["orders", "returns"]) {
      for (const id of ids[kind]) if (!knownIds[kind].has(id)) fresh[kind].set(id, Date.now());
    }
  }
  knownIds = { orders: new Set(ids.orders), returns: new Set(ids.returns) };
}

async function loadHealth() {
  try { health = await getJSON("/api/health"); }
  catch { health = { checked_at: Date.now() / 1000, checks: [{ id: "dashboard", label: "Dashboard server", status: "bad", detail: "the dashboard server did not answer" }] }; }
  renderSystem();
  renderTabBadges();
}

/** Refresh button: re-fetch everything and re-check every connection. */
async function refreshAll() {
  const btn = $("refresh");
  btn.disabled = true; btn.classList.add("spin");
  const minimum = new Promise((r) => setTimeout(r, 600));   // so the spinner is visible even when it is fast
  await Promise.allSettled([loadState(), loadTables(), loadHealth(), loadInfo(), minimum]);
  $("updated").textContent = "updated " + clock(new Date());
  btn.disabled = false; btn.classList.remove("spin");
}
$("refresh").onclick = refreshAll;

// ---------------------------------------------------------------- 5. live events
/** Keep a call record up to date: the same bookkeeping the server does in apply(). */
function applyEvent(ev) {
  let call = calls.get(ev.call_id);
  if (!call) { call = normalise({ call_id: ev.call_id, started: ev.ts, ended: null, summary: "", outcome: "", node: "", caller: null, channel: "" }); calls.set(ev.call_id, call); }
  const ts = ev.ts;
  switch (ev.type) {
    case "call_started": Object.assign(call, { started: ts, channel: ev.channel || "", caller: ev.caller || null }); break;
    case "call_ended": call.ended = ts; break;
    case "user_text": call.transcript.push({ who: "caller", text: ev.text, ts }); break;
    case "bot_text": call.transcript.push({ who: "agent", text: ev.text, ts }); break;
    case "tool_call": call.tools.push({ name: ev.name, args: ev.args, result: ev.result, duration_ms: ev.duration_ms, ts }); break;
    case "node": call.node = ev.name; call.node_log.push({ name: ev.name, ts }); break;
    case "latency": call.latencies.push(ev.seconds); call.latency_log.push({ seconds: ev.seconds, ts }); break;
    case "interruption": call.interruptions++; call.interruption_log.push(ts); break;
    case "summary": call.summary = ev.summary; call.outcome = ev.outcome; break;
  }
  return call;
}

/** Set what the "now" banner says. `then` returns to another state after a delay (we only see events AFTER they happen). */
function setMood(id, kind, text, then) {
  const m = { kind, text, since: Date.now() };
  mood.set(id, m);
  if (then) setTimeout(() => { if (mood.get(id) === m) { mood.set(id, { ...then, since: Date.now() }); renderLive(); } }, then.after);
}

/** Turn an event into a banner state. Tool calls and replies are reported when they FINISH, hence the short timers. */
function updateMood(ev) {
  const id = ev.call_id;
  if (ev.type === "call_started") setMood(id, "listen", "Listening to the caller");
  else if (ev.type === "user_text") setMood(id, "think", "Thinking about what the caller said");
  else if (ev.type === "tool_call") setMood(id, "tool", `Using a tool: ${ev.name}`, { kind: "think", text: "Thinking about the result", after: 2500 });
  else if (ev.type === "latency") setMood(id, "speak", "Speaking");
  else if (ev.type === "bot_text") setMood(id, "speak", "Speaking", { kind: "listen", text: "Listening to the caller", after: Math.min(9000, 1200 + ev.text.length * 55) });
  else if (ev.type === "call_ended") setMood(id, "ended", "Call ended");
}

function onEvent(ev) {
  if (ev.type === "frames") { conveyorIngest(ev); return; }   // frame hops only feed the Conveyor tab: no call record
  eventsSeen++;
  applyEvent(ev);
  updateMood(ev);
  if (activeTab !== "live") unseen++;
  if (ev.type === "tool_call") setTimeout(loadTables, 500);   // a tool may have changed the database
  if (ev.type === "call_ended" || ev.type === "summary") loadState();
  renderAll();
}

function connect() {
  const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`);
  ws.onopen = () => { socketOpen = true; loadState(); renderAll(); if (activeTab === "system") loadHealth(); };
  ws.onmessage = (m) => onEvent(JSON.parse(m.data));
  ws.onclose = () => { socketOpen = false; renderAll(); setTimeout(connect, 2000); };
  ws.onerror = () => ws.close();
}

// ---------------------------------------------------------------- 6. building blocks
const callStart = (c) => (c.started ? c.started * 1000 : c.started_iso ? Date.parse(c.started_iso) : 0);
const callEnd = (c) => (c.ended ? c.ended * 1000 : c.ended_iso ? Date.parse(c.ended_iso) : 0);
const isLive = (c) => !c.past && !c.ended;

const allCalls = () => [...calls.values()].sort((a, b) => callStart(b) - callStart(a));

/** The call the Live tab shows: the newest call in progress, otherwise the most recent call. */
function currentCall() {
  const list = allCalls();
  return list.find(isLive) || list[0] || null;
}

/** One value inside a key/value list: booleans get colour, lists and objects are shown compactly. */
function valueHtml(v) {
  if (v === true) return '<span class="yes">yes</span>';
  if (v === false) return '<span class="no">no</span>';
  if (v === null || v === undefined || v === "") return '<span style="color:var(--muted)">–</span>';
  if (Array.isArray(v)) return v.map((x) => `<span class="sub">${valueHtml(x)}</span>`).join("");
  if (typeof v === "object") return Object.entries(v).map(([k, x]) => `<span style="color:var(--muted)">${esc(k)}</span> ${valueHtml(x)}`).join(" &nbsp;·&nbsp; ");
  return esc(v);
}

/** Tool arguments / results as readable rows instead of raw JSON. */
function kvHtml(obj) {
  if (obj === null || obj === undefined) return '<p class="none" style="padding:0">nothing</p>';
  if (typeof obj !== "object" || Array.isArray(obj)) return `<dl class="kv"><dt>value</dt><dd>${valueHtml(obj)}</dd></dl>`;
  const rows = Object.entries(obj);
  if (!rows.length) return '<p class="none" style="padding:0">no arguments</p>';
  return `<dl class="kv">${rows.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${valueHtml(v)}</dd>`).join("")}</dl>`;
}

/** A tool-call card. `extra` adds the call link used in the Agent decisions tab. */
function toolCardHtml(t, { extra = "", isNew = false } = {}) {
  return `<div class="toolcard${isNew ? " new" : ""}">
    <div class="head"><span>🔧</span><b>${esc(t.name)}</b>${extra}<span class="when">${t.ts ? clock(new Date(t.ts * 1000)) : ""}</span><span class="dur">${millis(t.duration_ms)}</span></div>
    <div class="part"><div class="lab">Arguments</div>${kvHtml(t.args)}</div>
    <div class="part"><div class="lab">Result</div>${kvHtml(t.result)}</div>
  </div>`;
}

/**
 * Everything that happened in one call, in order: bubbles, tool cards, interruptions,
 * flow steps and reply delays. Past calls (from the database) only have the transcript.
 */
function timelineItems(call) {
  const items = [];
  call.transcript.forEach((m, i) => items.push({ ts: m.ts, order: i, kind: "msg", m }));
  call.tools.forEach((t, i) => items.push({ ts: t.ts, order: i, kind: "tool", t }));
  call.interruption_log.forEach((ts, i) => items.push({ ts, order: i, kind: "intr" }));
  call.node_log.forEach((n, i) => items.push({ ts: n.ts, order: i, kind: "step", n, first: i === 0 }));
  call.latency_log.forEach((l, i) => items.push({ ts: l.ts, order: i, kind: "lat", l }));
  const hasTimes = items.some((it) => it.ts);
  if (!hasTimes) return items.filter((it) => it.kind === "msg");
  // Bot reply text is reported when the reply ENDS, but its delay when it STARTS: sort by time, stable otherwise.
  const rank = { step: 0, msg: 1, tool: 2, intr: 3, lat: 4 };
  return items.sort((a, b) => a.ts - b.ts || rank[a.kind] - rank[b.kind] || a.order - b.order);
}

function timelineHtml(call, shownBefore = Infinity) {
  const items = timelineItems(call);
  if (!items.length) return "";
  return items.map((it, i) => {
    const cls = i >= shownBefore ? " new" : "";
    if (it.kind === "msg") {
      const caller = it.m.who === "caller";
      return `<div class="msg ${caller ? "caller" : "agent"}${cls}"><div class="avatar">${caller ? "🎧" : "🤖"}</div>
        <div class="bubble"><div class="who">${caller ? "Caller" : "Agent"}</div><div class="text">${esc(it.m.text)}</div></div></div>`;
    }
    if (it.kind === "tool") return `<div class="tl-tool">${toolCardHtml(it.t, { isNew: !!cls })}</div>`;
    if (it.kind === "intr") return `<div class="marker intr${cls}">✋ Caller interrupted the agent</div>`;
    if (it.kind === "step") return `<div class="marker step${cls}">${it.first ? "Flow started at" : "Flow moved to"} <code>${esc(it.n.name)}</code></div>`;
    return `<div class="marker lat${cls}">reply delay <b class="${delayClass(it.l.seconds)}">${seconds(it.l.seconds)}</b></div>`;
  }).join("");
}

/** The outcome as a coloured tag; "live" while the call is still going. */
function outcomeTag(c) {
  if (isLive(c)) return '<span class="tag live">LIVE</span>';
  if (!c.outcome) return '<span class="tag neutral">no outcome</span>';
  return `<span class="tag ${esc(c.outcome)}">${esc(c.outcome.replace("_", " "))}</span>`;
}

function renderTabBadges() {
  const live = allCalls().some(isLive);
  const badge = $("live-badge");
  badge.hidden = !(live && activeTab !== "live");
  badge.className = "badge livebadge";
  badge.textContent = unseen ? `LIVE · ${unseen}` : "LIVE";
  $("calls-count").textContent = calls.size;
  $("dec-count").textContent = allTools().length;
  const bad = health ? health.checks.filter((c) => c.status === "bad").length : 0;
  $("sys-badge").hidden = !bad;
  $("sys-badge").textContent = bad;
}

// ---------------------------------------------------------------- 7a. Live call tab
let chatMemo = { id: null, count: 0 };   // how many timeline items were drawn last time (new ones get an animation)

function renderLive() {
  if (activeTab !== "live") return;
  const call = currentCall();
  const chat = $("chat");
  if (!call) {
    $("live-title").textContent = "Conversation"; $("live-sub").textContent = "";
    setNow("", "Waiting for a call…", "");
    chat.innerHTML = `<div class="empty"><div class="big">📞</div><b>No calls yet</b>Call ${esc($("phone").textContent)} to start one<p class="try">The conversation, the tools the AI uses and its reply times appear here live.</p></div>`;
    renderDelay(null); renderFlow(null); renderInfo(null);
    return;
  }
  const live = isLive(call);
  if (!live) {           // between calls: a clean screen, ready for the next caller (old calls live in the Calls tab)
    $("live-title").textContent = "Conversation"; $("live-sub").textContent = "";
    setNow("", "Waiting for the next call…", "");
    const said = call.transcript.length, tools = call.tools.length;
    chat.innerHTML = `<div class="empty"><div class="big">📞</div><b>Ready for the next call</b>Call ${esc($("phone").textContent)} to start one`
      + `<p class="try">Last call ${esc(whenLabel(callStart(call)))}: ${said} messages, ${tools} tool calls${call.outcome ? ", " + esc(call.outcome) : ""}. `
      + `Open it in the <a href="#tab=calls" class="tablink">Calls</a> tab.</p></div>`;
    chat.querySelector(".tablink").onclick = (e) => { e.preventDefault(); showTab("calls"); };
    chatMemo = { id: null, count: 0 };
    renderDelay(null); renderFlow(null); renderInfo(null);
    return;
  }
  $("live-title").textContent = live ? "Live conversation" : "Last call";
  $("live-sub").textContent = `${shortId(call.call_id)} · ${whenLabel(callStart(call))}`;

  const m = mood.get(call.call_id);
  if (live) setNow(m ? m.kind : "listen", m ? m.text : "Listening to the caller", "");
  else setNow("ended", "No call in progress. Showing the last call.", "");

  const items = timelineItems(call);
  const sameCall = chatMemo.id === call.call_id;
  const stick = !sameCall || chat.scrollHeight - chat.scrollTop - chat.clientHeight < 80;
  const html = timelineHtml(call, sameCall ? chatMemo.count : Infinity);
  chat.innerHTML = html || `<div class="empty"><b>${live ? "Call connected" : "Nothing said"}</b>${live ? "Waiting for someone to speak…" : `Call ${esc($("phone").textContent)} to start one`}</div>`;
  if (!live && call) chat.insertAdjacentHTML("beforeend", `<div class="empty" style="padding:24px"><span class="try">Call <b style="display:inline;font-size:inherit;color:var(--ink)">${esc($("phone").textContent)}</b> to start a new one</span></div>`);
  chatMemo = { id: call.call_id, count: items.length };
  if (stick) chat.scrollTop = chat.scrollHeight;

  renderDelay(call); renderFlow(call); renderInfo(call);
}

function setNow(kind, text) {
  $("now").className = "now " + kind;
  $("now-text").innerHTML = kind && kind !== "ended" ? text.replace(/^(\w+)/, "<b>$1</b>") : esc(text);
}

function renderDelay(call) {
  const list = call ? call.latencies : [];
  const last = list[list.length - 1];
  const num = $("delay-num");
  num.className = "delay-num " + (last == null ? "none" : delayClass(last));
  num.innerHTML = last == null ? "–" : `${last.toFixed(1)}<small>s</small>`;
  $("delay-sub").textContent = last == null ? "no reply measured yet" : last < 1.5 ? "snappy" : last < 3 ? "noticeable pause" : "too slow";
  const recent = list.slice(-14), top = Math.max(3, ...recent);
  $("delay-bars").innerHTML = recent.map((s) => `<i class="${delayClass(s)}" style="height:${Math.max(8, (s / top) * 100)}%" title="${s.toFixed(1)} s"></i>`).join("");
  $("st-avg").textContent = seconds(avg(list));
  $("st-max").textContent = list.length ? seconds(Math.max(...list)) : "–";
  $("st-int").textContent = call ? call.interruptions : 0;
}

function renderFlow(call) {
  const visited = new Set(call ? call.node_log.map((n) => n.name) : []);
  const here = call ? call.node : "";
  const pill = (name) => `<span class="fstep ${visited.has(name) ? "seen" : ""} ${here === name ? "here" : ""} ${name}">${name}</span>`;
  $("flow").innerHTML = `${pill("help")}<span class="arrow">→</span>${pill("wrap_up")}<span class="arrow">/</span>${pill("transfer")}`;
}

function renderInfo(call) {
  if (!call) { $("call-info").innerHTML = '<dt>Status</dt><dd>no call yet</dd>'; return; }
  const end = callEnd(call) || Date.now(), dur = callStart(call) ? Math.max(0, Math.round((end - callStart(call)) / 1000)) : null;
  const rows = [
    ["Status", outcomeTag(call) + (isLive(call) ? "" : " ended")],
    ["Channel", esc(call.channel || (call.past ? "phone / browser" : "–"))],
    ["Caller", esc(call.caller || (call.channel === "browser" ? "browser test" : "unknown"))],
    ["Duration", dur == null ? "–" : `${Math.floor(dur / 60)}m ${pad(dur % 60)}s`],
    ["Tools used", call.tools.length],
  ];
  $("call-info").innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("");
}

// ---------------------------------------------------------------- 7b. Calls tab
function renderCalls() {
  if (activeTab !== "calls") return;
  const list = allCalls();
  if (!selectedCall || !calls.has(selectedCall)) selectedCall = list.length ? list[0].call_id : null;
  $("call-list").innerHTML = list.length ? list.map((c) => {
    const snip = c.summary || (c.transcript[0] ? `“${c.transcript[0].text}”` : "no conversation yet");
    const dur = callStart(c) && callEnd(c) ? Math.round((callEnd(c) - callStart(c)) / 1000) : null;
    return `<div class="citem ${c.call_id === selectedCall ? "on" : ""}" data-id="${esc(c.call_id)}">
      <div class="top"><span class="when">${whenLabel(callStart(c))}</span>${outcomeTag(c)}</div>
      <div class="snip">${esc(snip)}</div>
      <div class="meta">${shortId(c.call_id)} · ${c.transcript.length} lines · ${c.tools.length} tools${dur != null ? ` · ${Math.floor(dur / 60)}m ${pad(dur % 60)}s` : ""}</div>
    </div>`;
  }).join("") : '<p class="none">No calls yet.</p>';
  document.querySelectorAll(".citem").forEach((el) => (el.onclick = () => { selectedCall = el.dataset.id; renderCalls(); }));
  renderCallDetail(calls.get(selectedCall));
}

function renderCallDetail(c) {
  const box = $("call-detail");
  if (!c) { box.innerHTML = '<div class="empty"><div class="big">🗂</div><b>Pick a call</b>Its transcript, summary and tools show up here.</div>'; return; }
  const lat = c.latencies;
  const stat = (v, label) => `<div class="stat"><b>${v}</b><span>${label}</span></div>`;
  const note = c.past && !c.tools.length ? '<p class="none">Tool calls are only recorded for calls the dashboard watched live.</p>' : "";
  box.innerHTML = `
    <div class="detail-head"><h3>${whenLabel(callStart(c))}</h3>${outcomeTag(c)}<span class="tag neutral">${esc(c.channel || "call")}</span><span class="tag neutral mono">${esc(shortId(c.call_id))}</span></div>
    ${c.summary ? `<div class="summary">${esc(c.summary)}</div>` : '<div class="summary" style="border-color:var(--line);color:var(--muted)">No summary yet' + (isLive(c) ? " (written when the call ends)." : ".") + "</div>"}
    <div class="detail-stats">
      ${stat(c.tools.length, "tool calls")}${stat(lat.length ? seconds(avg(lat)) : "–", "avg reply delay")}
      ${stat(lat.length ? seconds(Math.max(...lat)) : "–", "slowest reply")}${stat(c.interruptions, "interruptions")}${stat(c.transcript.length, "lines spoken")}
    </div>
    ${note}
    <div class="lab" style="font-size:13px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);font-weight:600;margin-bottom:12px">Transcript</div>
    ${timelineHtml(c) || '<p class="none">Nothing was said.</p>'}`;
}

// ---------------------------------------------------------------- 7c. Agent decisions tab
/** Every tool call of every call, newest first. */
function allTools() {
  const out = [];
  for (const c of calls.values()) c.tools.forEach((t) => out.push({ ...t, call: c }));
  return out.sort((a, b) => b.ts - a.ts);
}

function renderDecisions() {
  const tools = allTools();
  if (activeTab !== "decisions") return;
  const names = {};
  tools.forEach((t) => (names[t.name] = (names[t.name] || 0) + 1));
  if (toolFilter && !names[toolFilter]) toolFilter = "";
  const chip = (name, label, n) => `<button class="chip ${toolFilter === name ? "on" : ""}" data-tool="${esc(name)}">${esc(label)}<em>${n}</em></button>`;
  $("dec-filters").innerHTML = tools.length ? chip("", "all tools", tools.length) + Object.entries(names).sort().map(([n, k]) => chip(n, n, k)).join("") : "";
  document.querySelectorAll("#dec-filters .chip").forEach((el) => (el.onclick = () => { toolFilter = el.dataset.tool; renderDecisions(); }));
  const shown = tools.filter((t) => !toolFilter || t.name === toolFilter);
  $("dec-list").innerHTML = shown.length ? shown.map((t) => {
    const link = `<span class="tag listen" style="margin-left:4px">${whenLabel(callStart(t.call))} · ${shortId(t.call.call_id)}</span>`;
    return toolCardHtml(t, { extra: link });
  }).join("") : `<div class="empty" style="grid-column:1/-1"><div class="big">🧠</div><b>No decisions yet</b>Every time the AI chooses a tool during a call, it is listed here.</div>`;
}

// ---------------------------------------------------------------- 7d. Database tab
const statusChip = (s) => `<span class="status-chip ${esc(s)}">${esc(String(s || "–").replace("_", " "))}</span>`;
const money = (n) => "$" + Number(n).toFixed(2);
const isFresh = (kind, id) => { const t = fresh[kind].get(id); return t && Date.now() - t < FRESH_MS; };

const DB_VIEWS = {
  orders: { label: "Orders", cols: ["Order", "Customer", "Items", "Status", "Ships", "Arrives"],
    row: (r) => [`<td class="id">#${esc(r.number)}</td><td>${esc(r.customer)}</td><td>${esc(r.items)}</td><td>${statusChip(r.status)}</td><td>${esc(r.ship_date || "–")}</td><td>${esc(r.arrival_date || "–")}</td>`, isFresh("orders", r.number) ? "fresh" : ""] },
  returns: { label: "Returns", cols: ["ID", "Order", "Item", "Reason", "Status", "Created"],
    row: (r) => [`<td class="id">${r.id}</td><td class="id">#${esc(r.order_number)}</td><td>${esc(r.item)}</td><td>${esc(r.reason)}</td><td>${statusChip(r.status)}</td><td>${esc(String(r.created || "").replace("T", " "))}</td>`, isFresh("returns", r.id) ? "fresh" : ""] },
  products: { label: "Products", cols: ["Product", "Colour", ["Price", "num"], ["Stock", "num"]],
    row: (r) => [`<td>${esc(r.name)}</td><td>${esc(r.colour)}</td><td class="num">${money(r.price)}</td><td class="num ${r.stock === 0 ? "stock-out" : r.stock <= 5 ? "stock-low" : ""}">${r.stock === 0 ? "OUT OF STOCK" : r.stock}</td>`, r.stock === 0 ? "out" : r.stock <= 5 ? "low" : ""] },
  customers: { label: "Customers", cols: ["ID", "Name", "Phone", "Email"],
    row: (r) => [`<td class="id">${r.id}</td><td>${esc(r.name)}</td><td class="id">${esc(r.phone)}</td><td>${esc(r.email)}</td>`, ""] },
};

function renderDatabase() {
  if (activeTab !== "database") return;
  $("db-tabs").innerHTML = Object.entries(DB_VIEWS).map(([k, v]) =>
    `<button class="subtab ${k === dbTab ? "on" : ""}" data-db="${k}">${v.label}<em>${(tables[k] || []).length}</em></button>`).join("");
  document.querySelectorAll(".subtab").forEach((el) => (el.onclick = () => { dbTab = el.dataset.db; store.set("dbTab", dbTab); renderDatabase(); }));
  const view = DB_VIEWS[dbTab], rows = tables[dbTab] || [];
  const head = view.cols.map((c) => (Array.isArray(c) ? `<th class="${c[1]}">${c[0]}</th>` : `<th>${c}</th>`)).join("");
  $("db-table").innerHTML = rows.length
    ? `<table><thead><tr>${head}</tr></thead><tbody>${rows.map((r) => { const [cells, cls] = view.row(r); return `<tr class="${cls}">${cells}</tr>`; }).join("")}</tbody></table>`
    : '<p class="none">Nothing here yet.</p>';
}

// ---------------------------------------------------------------- 7e. System tab
function renderSystem() {
  if (activeTab !== "system" || !health) return;
  const when = clock(new Date(health.checked_at * 1000));
  const checks = health.checks.map((c) => {
    // The page knows its own WebSocket state better than the server does.
    if (c.id === "dashboard" && !socketOpen) return { ...c, status: "warn", detail: "this page's live WebSocket is reconnecting…" };
    if (c.id === "dashboard") return { ...c, detail: `WebSocket open: live events stream to this page (${eventsSeen} received since you opened it)` };
    return c;
  });
  const bad = checks.filter((c) => c.status === "bad").length, warn = checks.filter((c) => c.status === "warn").length;
  const sum = $("sys-sum");
  sum.className = "sys-sum " + (bad ? "bad" : warn ? "warn" : "ok");
  sum.textContent = bad ? `${bad} problem${bad > 1 ? "s" : ""}` : warn ? `${warn} to check` : `All ${checks.length} checks OK`;
  $("sys-list").innerHTML = checks.map((c) => `<div class="sys-row ${c.status}"><span class="dot"></span><span class="lab">${esc(c.label)}</span><span class="det">${esc(c.detail)}</span><span class="chk">checked ${when}</span></div>`).join("");
}

// ---------------------------------------------------------------- 7f. Conveyor tab: the real frames, station by station
// The agent sends batches of hops {frame, kind, src, dst, dir, text, t} (and audio counts {count}) about 7 times a second.
// Each hop becomes a chip that slides from one station to the next; every hop also becomes a row in the frame log.
const STATIONS = [
  ["ear", "Ear", "input"], ["listener", "Listener", "STT"], ["turn", "Turn judge", "user_agg"], ["thinker", "Thinker", "LLM"],
  ["speaker", "Speaker", "TTS"], ["mouth", "Mouth", "output"], ["notebook", "Notebook", "assistant_agg"],
];
const STATION_LABEL = Object.fromEntries(STATIONS.map(([id, label]) => [id, label]));
const MAX_CHIPS = 40;            // more than this at once and the browser stutters: extras are logged but not drawn
const MAX_LOG_ROWS = 200;
const SLIDE_MS = 800;
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const cv = { call: null, rows: [], chips: 0, lane: { down: 0, up: 0 }, paused: false, held: [], kind: "all", audio: false,
             rates: new Map(), lastT: 0, total: 0, redrawQueued: false };

/** "Transcription" from "TranscriptionFrame": chips are small, so the word "Frame" goes. */
const shortFrame = (name) => name.replace(/Frame$/, "").replace(/^Interruption$/, "Interruption");

/** Station centres as a fraction of the belt width (seven equal columns). */
const stationX = (id) => (STATIONS.findIndex((s) => s[0] === id) + 0.5) / STATIONS.length;

function buildBelt() {
  $("cv-stations").innerHTML = STATIONS.map(([id, label, sub]) => `<div class="cv-station" id="cv-st-${id}"><b>${label}</b><span>${sub}</span></div>`).join("");
  $("cv-lanes").innerHTML = `<div class="cv-lane down"><i>downstream →</i></div><div class="cv-lane up"><i>← upstream</i></div>`;
  $("cv-filters").innerHTML = ["all", "system", "data", "control"].map((k) => `<button class="chip" data-kind="${k}">${k}</button>`).join("")
    + `<button class="chip" id="cv-audio">Show audio</button><button class="chip" id="cv-pause">Pause</button><button class="chip" id="cv-clear">Clear</button>`;
  document.querySelectorAll("#cv-filters [data-kind]").forEach((el) => (el.onclick = () => { cv.kind = el.dataset.kind; drawFilters(); drawLog(); }));
  $("cv-audio").onclick = () => { cv.audio = !cv.audio; drawFilters(); drawLog(); };
  $("cv-pause").onclick = togglePause;
  $("cv-clear").onclick = clearConveyor;
  drawFilters();
}

function drawFilters() {
  document.querySelectorAll("#cv-filters [data-kind]").forEach((el) => el.classList.toggle("on", el.dataset.kind === cv.kind));
  $("cv-audio").classList.toggle("on", cv.audio);
  $("cv-pause").classList.toggle("on", cv.paused);
  $("cv-pause").textContent = cv.paused ? "Resume" : "Pause";
}

function togglePause() {
  cv.paused = !cv.paused;
  if (!cv.paused) { cv.held.forEach(addRow); cv.held = []; }   // what happened while frozen joins the log (no chips: they would be stale)
  drawFilters(); drawLog();
}

function clearConveyor() {
  cv.rows = []; cv.held = []; cv.total = 0;
  $("cv-lanes").querySelectorAll(".cv-chip, .cv-rate").forEach((el) => el.remove());
  cv.chips = 0; cv.rates.clear();
  drawLog();
}

/** A batch arrived from the agent. */
function conveyorIngest(ev) {
  if (cv.call !== ev.call_id) { cv.call = ev.call_id; clearConveyor(); }   // a new call starts with a clean belt
  const items = ev.items || [], base = items.find((i) => i.t != null)?.t ?? 0;
  items.forEach((item) => {
    if (item.t != null) cv.lastT = item.t;
    const row = { ...item, t: item.t ?? cv.lastT };
    if (cv.paused) { if (cv.held.length < 1000) cv.held.push(row); return; }
    addRow(row);
    if (item.count != null) return countAudio(item);
    if (activeTab === "conveyor") setTimeout(() => spawnChip(row), Math.min(350, (item.t - base) || 0));   // keep the hops' real spacing
  });
  drawLog();
}

// -- the belt
function spawnChip(hop) {
  const lanes = $("cv-lanes"), width = lanes.clientWidth;
  glow(hop.src, hop.kind); setTimeout(() => glow(hop.dst, hop.kind), reduceMotion ? 0 : SLIDE_MS);
  if (hop.frame === "InterruptionFrame") sweep();
  if (cv.chips >= MAX_CHIPS) return;
  const dir = hop.dir === "up" ? "up" : "down";
  const row = cv.lane[dir]++ % 3;                          // three rows per lane so chips sent together do not overlap
  const chip = document.createElement("div");
  chip.className = `cv-chip ${hop.kind} ${dir}`;
  chip.style.top = `${(dir === "down" ? 4 : 110) + row * 30}px`;
  chip.textContent = chipLabel(hop);
  const from = stationX(hop.src) * width, to = stationX(hop.dst) * width;
  chip.style.transform = `translateX(${reduceMotion ? to : from}px)`;
  lanes.appendChild(chip); cv.chips++;
  if (!reduceMotion) requestAnimationFrame(() => requestAnimationFrame(() => {
    chip.style.transitionDuration = `${SLIDE_MS}ms`; chip.style.transform = `translateX(${to}px)`;
  }));
  setTimeout(() => { chip.classList.add("gone"); setTimeout(() => { chip.remove(); cv.chips--; }, 400); }, reduceMotion ? 1200 : SLIDE_MS + 350);
}

/** Short on purpose: neighbouring stations are only ~210 px apart. */
const chipLabel = (hop) => {
  const name = shortFrame(hop.frame), text = hop.text || "";
  return (name.length > 18 ? name.slice(0, 17) + "…" : name) + (text ? ` '${text.length > 11 ? text.slice(0, 10) + "…" : text}'` : "");
};

function glow(id, kind) {
  const el = $("cv-st-" + id);
  if (!el) return;
  el.dataset.kind = kind; el.classList.remove("glow"); void el.offsetWidth; el.classList.add("glow");
}

/** The course video's moment: an interruption wipes whatever is on the belt. */
function sweep() {
  $("cv-belt").classList.remove("flash"); void $("cv-belt").offsetWidth; $("cv-belt").classList.add("flash");
  $("cv-lanes").querySelectorAll(".cv-chip").forEach((c) => c.classList.add("sweep"));
}

/** Audio is never drawn frame by frame: count it, and show "N/s" between the two stations. */
function countAudio(item) {
  const key = `${item.src}>${item.dst}`;
  const r = cv.rates.get(key) || { n: 0, shown: 0, el: null, last: 0 };
  r.n += item.count; r.last = Date.now(); cv.rates.set(key, r);
}

function updateRates() {
  cv.rates.forEach((r, key) => {
    const [src, dst] = key.split(">");
    const idle = Date.now() - r.last > 1500;
    if (!r.el && !idle) {
      r.el = document.createElement("div"); r.el.className = "cv-rate";
      r.el.style.left = `${((stationX(src) + stationX(dst)) / 2) * 100}%`;
      $("cv-lanes").appendChild(r.el);
    }
    if (r.el) {
      r.el.hidden = idle;
      r.el.textContent = `${src === "speaker" || src === "mouth" ? "🔊" : "🎙"} audio ×${r.n}/s`;
      if (r.n) { r.el.classList.remove("pulse"); void r.el.offsetWidth; r.el.classList.add("pulse"); }
    }
    r.n = 0;
  });
}

// -- the log
function addRow(row) {
  cv.total++;
  cv.rows.unshift(row);
  if (cv.rows.length > MAX_LOG_ROWS * 4) cv.rows.length = MAX_LOG_ROWS * 4;   // the filter shows at most 200 of these
}

function drawLog() {
  if (cv.redrawQueued) return;
  cv.redrawQueued = true;
  requestAnimationFrame(() => {
    cv.redrawQueued = false;
    const shown = cv.rows.filter((r) => (cv.kind === "all" || r.kind === cv.kind) && (cv.audio || r.count == null)).slice(0, MAX_LOG_ROWS);
    $("cv-log").innerHTML = shown.map(logRowHtml).join("") || `<div class="none">No frames yet.</div>`;
    $("cv-count").textContent = `${cv.total} frames${cv.paused ? " · paused" : ""}`;
    $("cv-empty").hidden = cv.total > 0;
  });
}

function logRowHtml(r) {
  const name = r.count != null ? `${esc(r.frame)} <em>×${r.count}</em>` : esc(r.frame);
  const text = r.text ? `<span class="tx">${esc(r.text)}</span>` : "";
  return `<div class="cv-row"><span class="t">+${(r.t / 1000).toFixed(2)}s</span><span class="k ${r.kind}">${r.kind}</span>`
    + `<span class="f">${name}</span><span class="r">${STATION_LABEL[r.src]} → ${STATION_LABEL[r.dst]}${r.dir === "up" ? " ↑" : ""}</span>${text}</div>`;
}

buildBelt();
setInterval(updateRates, 1000);

// ---------------------------------------------------------------- 8. start-up
function renderHeader() {
  const live = allCalls().some(isLive);
  $("status").className = "pill" + (live ? " live" : "");
  $("status").querySelector("span").textContent = live ? "LIVE" : "IDLE";
}

function renderAll() {
  renderHeader(); renderTabBadges();
  renderLive(); renderCalls(); renderDecisions(); renderDatabase();
  if (activeTab === "system") renderSystem();
}

setInterval(() => { $("clock").textContent = clock(new Date()); }, 1000);
$("clock").textContent = clock(new Date());
setInterval(() => { if (activeTab === "system") loadHealth(); }, 30_000);       // keep connections fresh while watching them
setInterval(() => { if (activeTab === "database") loadTables(); }, 8_000);       // pick up new orders and returns
setInterval(() => { if (activeTab === "live") renderLive(); }, 5_000);          // durations, banner timers

(async function start() {
  showTab(firstTab(), false);
  connect();
  await Promise.allSettled([loadInfo(), loadState(), loadTables(), loadHealth()]);
  $("updated").textContent = "updated " + clock(new Date());
  renderAll();
})();
