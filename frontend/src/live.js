/** Live desk. The Python server owns the card. This file only displays it and posts changes. */

const paths = {
  grid: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  users:
    "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M20 21v-2a4 4 0 0 0-3-3.87",
  chart: "M4 3v17h17 M8 15l4-5 4 2 5-7",
  arrow: "M5 12h14 M13 6l6 6-6 6",
  chevron: "m9 5 7 7-7 7",
  search: "M21 21l-5-5 M10 18a8 8 0 1 0 0-16 8 8 0 0 0 0 16",
  check: "m5 12 4 4L19 6",
  shield: "M12 3 3 7v5c0 5 9 9 9 9s9-4 9-9V7z M8 12l3 3 5-6",
  clock: "M12 8v5l3 2 M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20",
  phone: "M5 3h4l2 5-3 2c1 3 3 5 6 6l2-3 5 2v4c-9 3-20-8-16-16z",
  file: "M14 2H5v20h14V7z M14 2v6h5 M8 12h8 M8 16h6",
  close: "m6 6 12 12 M6 18 18 6",
  spark: "m12 3 3 6 6 3-6 3-3 6-3-6-6-3 6-3z",
  info: "M12 11v6 M12 7v1 M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20",
};
const icon = (name, size = 18) =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[name] || paths.file}"/></svg>`;
const esc = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const $ = (s) => document.querySelector(s);
const money = (n) => {
  if (n === null || n === undefined || n === "") return "—";
  const num = Number(n);
  if (Number.isNaN(num)) return esc(n);
  return new Intl.NumberFormat("en-CA", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num);
};

let page = "ask";
let selected = "";
let filter = "All cases";
let search = "";
let tab = "";
let queuePage = 0;
let opening = false;
let openToken = 0;
const opened = new Map();
const rowOpen = new Set();
const PAGE_SIZE = 8;
let decision = null;
let files = [];
let asked = null;
let asking = false;
let bound = false;
let overrideLine = "reach";
let overrideValue = "";
let overrideReason = "";
let reviewNote = "";
let reviewOpen = false;
let askOpen = false;
let showSql = false;
let showRows = false;
let cardOpen = "";
let railOpen = true;

const bookQuestions = [
  "How many open cases are there, by bucket?",
  "How often did an outbound call reach the right party?",
  "How overdue are the open cases on average, by queue?",
  "Which customers in Quebec are 60 or more days past due and have a broken promise?",
  "How many times can we call an account in a week?",
  "How much was paid against promises?",
];

const statusLabel = {
  composed: "Needs review",
  accepted: "Accepted",
  replaced: "Replaced",
  ready: "Ready",
};
const statusTone = {
  composed: "amber",
  accepted: "green",
  replaced: "blue",
  ready: "neutral",
  hold: "rose",
};

function field(label) {
  const row = (decision?.situation || []).find((item) => item.label === label);
  return row ? row.value : "";
}

function fileById(id) {
  return files.find((item) => item.golden_id === id);
}

function labelFor(item) {
  return item.case_id || item.golden_id;
}

function toneFor(item) {
  if (item.action_kind === "hold") return "rose";
  return statusTone[item.status] || "neutral";
}

function textFor(item) {
  if (item.action_kind === "hold") return "On hold";
  return statusLabel[item.status] || item.status || "Ready";
}

export async function startLive() {
  const slot = document.querySelector("#app");
  if (!slot) return false;
  slot.innerHTML = `<main id="main" tabindex="-1"><p class="muted">Opening the published book…</p></main>`;
  try {
    const response = await fetch("/api/decision");
    if (!response.ok) return false;
    const payload = await response.json();
    if (!payload || !payload.golden_id) return false;
    decision = payload;
    opened.set(payload.golden_id, payload);
    selected = payload.golden_id;
    const hash = location.hash.replace(/^#/, "");
    if (hash === "work" || hash === "outcomes" || hash === "queue" || hash === "ask") page = hash;
    if (hash === "customer") page = "customer";
  } catch {
    return false;
  }
  if (!bound) {
    document.addEventListener("click", onClick);
    document.addEventListener("input", onInput);
    document.addEventListener("change", onField);
    document.querySelector("#drawer").addEventListener("click", (event) => {
      const drawer = event.currentTarget;
      if (event.target !== drawer) return;
      const box = drawer.getBoundingClientRect();
      if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom)
        closeDialog();
    });
    bound = true;
  }
  if (page === "customer" || page === "ask") render();
  await loadWork();
  render();
  return true;
}

async function loadWork() {
  try {
    const response = await fetch("/api/work");
    if (!response.ok) throw new Error("work");
    const payload = await response.json();
    files = payload.files || [];
  } catch {
    files = [];
  }
  if (!files.length && decision?.golden_id) {
    files = [
      {
        golden_id: decision.golden_id,
        case_id: field("Case"),
        province: field("Province"),
        past_due_cad: field("Past due"),
        customer_dpd: field("Days late, this case"),
        attempts_7d: field("Calls already made"),
        breaks: field("Broken promises"),
        status: decision.status || "composed",
        title: decision.title || "",
        do: decision.do || "",
        reach: decision.reach || "",
        you: decision.you || "",
      },
    ];
  }
}

async function fetchDecision(id) {
  const response = await fetch("/api/decision?golden_id=" + encodeURIComponent(id));
  const payload = await response.json();
  if (!response.ok || payload.error) throw new Error(payload.error || "That file did not open.");
  return payload;
}

async function beginOpen(id) {
  if (!id) return;
  const known = opened.get(id) || (decision && decision.golden_id === id ? decision : null);
  selected = id;
  page = "customer";
  asked = null;
  history.replaceState(null, "", "#customer");
  if (known && known.title) {
    openToken += 1;
    opening = false;
    decision = known;
    render();
    window.scrollTo(0, 0);
    return;
  }
  const token = ++openToken;
  opening = true;
  render();
  window.scrollTo(0, 0);
  try {
    const payload = await fetchDecision(id);
    if (token !== openToken) return;
    decision = payload;
    opened.set(payload.golden_id || id, payload);
    selected = payload.golden_id || id;
  } catch (error) {
    if (token !== openToken) return;
    page = "queue";
    history.replaceState(null, "", "#queue");
    toast(error.message);
  } finally {
    if (token !== openToken) return;
    opening = false;
    render();
    window.scrollTo(0, 0);
  }
}

async function reload() {
  const response = await fetch("/api/decision");
  const payload = await response.json();
  if (!response.ok || payload.error) throw new Error(payload.error || "The card could not be read.");
  decision = payload;
  if (payload.golden_id) opened.set(payload.golden_id, payload);
  selected = payload.golden_id || selected;
  const row = files.find((item) => item.golden_id === selected);
  if (row) row.status = payload.status || row.status;
}

async function post(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || "The desk could not save that.");
  return payload;
}

function pill(text, tone = "neutral") {
  return `<span class="pill ${tone}"><i></i>${esc(text)}</span>`;
}
function button(text, action, cls = "secondary", extra = "") {
  return `<button class="${cls}" data-action="${action}" ${extra}>${text}</button>`;
}
function heading(eyebrow, title, description, right = "") {
  return `<div class="page-heading"><div><div class="eyebrow">${eyebrow}</div><h1>${title}</h1><p>${description}</p></div>${right}</div>`;
}

function linesOf(card) {
  if (!card) return [];
  if (Array.isArray(card.why)) return card.why.filter(Boolean);
  return [card.why, card.card_why, card.rules].filter(Boolean);
}

function sheetTable(caption, headers, body) {
  if (!body) return "";
  return `<div class="sheet-wrap"><table class="sheet"><caption class="sr-only">${esc(caption)}</caption><thead><tr>${headers
    .map((header) => `<th>${esc(header)}</th>`)
    .join("")}</tr></thead><tbody>${body}</tbody></table></div>`;
}

function valueCell(row) {
  const value = row.value || row.strong || "—";
  const note = row.note || row.p || "";
  return `<td>${esc(value)}${note ? `<small>${esc(note)}</small>` : ""}</td>`;
}

function splitTables(left, right) {
  if (!left) return right || "";
  if (!right) return left;
  return `<div class="sheet-split">${left}${right}</div>`;
}

function pairedFacts(caption, rows) {
  const items = (rows || []).filter((row) => row && (row.label || row.span || row.value || row.strong || row.note || row.p));
  if (!items.length) return "";
  const bulky = (row) => `${row.value || row.strong || ""} ${row.note || row.p || ""}`.length > 140;
  const shorts = items.filter((row) => !bulky(row));
  const longs = items.filter((row) => bulky(row));
  const half = (list) => {
    if (!list.length) return "";
    const body = list
      .map((row) => `<tr><th scope="row">${esc(row.label || row.span || "")}</th>${valueCell(row)}</tr>`)
      .join("");
    return sheetTable(caption, ["Field", "Value"], body);
  };
  const mid = Math.ceil(shorts.length / 2);
  const wide = longs.map((row) => half([row])).join("");
  return `${splitTables(half(shorts.slice(0, mid)), half(shorts.slice(mid)))}${wide ? `<div class="sheet-stack">${wide}</div>` : ""}`;
}

function wordTable(words) {
  const items = words || [];
  if (!items.length) return "";
  const table = (list) =>
    sheetTable(
      "Words",
      ["Word", "Meaning"],
      list.map((word) => `<tr><th scope="row">${esc(word.term)}</th><td>${esc(word.means)}</td></tr>`).join(""),
    );
  const mid = Math.ceil(items.length / 2);
  return splitTables(table(items.slice(0, mid)), table(items.slice(mid)));
}

function sourceTable(lines) {
  const items = (lines || []).filter(Boolean);
  if (!items.length) return "";
  const table = (list) => sheetTable("Sources", ["Source"], list.map((line) => `<tr><td>${esc(line)}</td></tr>`).join(""));
  const mid = Math.ceil(items.length / 2);
  return splitTables(table(items.slice(0, mid)), table(items.slice(mid)));
}

function facts(rows) {
  return pairedFacts("Facts", rows);
}

function block(title, about, body) {
  if (!body) return "";
  return `<section class="block"><h3>${title}</h3><p class="about">${about}</p>${body}</section>`;
}

function plate(card) {
  const branches = (Array.isArray(card.branches) ? card.branches : []).map((branch) => ({
    span: branch.if || "If this happens",
    strong: branch.title || "",
    p: [branch.do, branch.reach, branch.you].filter(Boolean).join(" "),
  }));
  const why = linesOf(card)
    .map((line) => `<p class="read">${esc(line)}</p>`)
    .join("");
  const pin = [card.policy, card.release_id, card.feature_set_version, card.book_date].filter(Boolean).join(" · ");
  const lines = `<dl class="receipt">${[
    ["Do this", card.do],
    ["Reach them", card.reach || "No contact on this card."],
    ["You", card.you || "No collector on this card."],
  ]
    .map(([label, value]) => `<div><dt>${label}</dt><dd>${esc(value || "—")}</dd></div>`)
    .join("")}</dl>`;
  return `<p class="sentence">${esc(card.title || "No sentence yet")}</p>${block(
    "The next step",
    "What to do, how to reach them, and who does it.",
    lines,
  )}${block(
    "If this happens",
    "The next card for each thing you might hear. It is not a second task.",
    facts(branches),
  )}${block(
    "Why this card",
    "The facts that chose the sentence, then the policy.",
    why + (pin ? `<p class="read muted">${esc(pin)}</p>` : ""),
  )}${block(
    "This file",
    "Amounts, promises, language, and the case, read from the published book.",
    facts(card.situation),
  )}${block(
    "The desk",
    "The collector on shift for this hour. A hold has nobody.",
    facts(card.desk),
  )}`;
}

function render() {
  const count = String(files.length).padStart(2, "0");
  $("#app").innerHTML = `<aside class="sidebar${railOpen ? "" : " closed"}"><div class="brand-row"><a class="brand" href="#" data-action="nav" data-page="ask"><span class="brandmark">t<span>·</span></span><span class="brand-copy"><span class="brand-name">trace<span class="brand-dot">®</span></span><span class="tagline">One next step</span></span></a><button type="button" class="rail-toggle" data-action="rail" aria-expanded="${railOpen}" aria-label="${railOpen ? "Close the menu" : "Open the menu"}">${icon("chevron", 16)}</button></div><div class="workspace-label">MAPLE BANK <span>↗</span></div><div class="nav-label">WORKSPACE</div><nav aria-label="Main navigation">${[
    ["ask", "search", "Ask the book"],
    ["queue", "grid", "Collection queue"],
    ["work", "users", "My work"],
    ["outcomes", "chart", "Outcome monitor"],
  ]
    .map(
      ([id, i, title]) =>
        `<button class="nav-item ${page === id || (page === "customer" && id === "queue") ? "active" : ""}" data-action="nav" data-page="${id}" aria-label="${title}">${icon(i)}<span>${title}</span>${id === "queue" ? `<b>${count}</b>` : ""}</button>`,
    )
    .join("")}</nav><div class="sidebar-bottom"><div class="sandbox-card"><span class="live-dot"></span> Published book<p>The stored card is the next step.</p><small>Accept does not place a dialer row</small></div></div></aside><div class="shell"><header class="topbar"><div class="breadcrumb">Workspace <span>/</span> <b>${{ queue: "Collection queue", customer: "Customer workspace", work: "My work", outcomes: "Outcome monitor", ask: "Ask the book" }[page]}</b></div><div class="top-actions"><span class="snapshot">${icon("clock", 14)} Book date · 28 Sep 2026</span></div></header><main id="main" tabindex="-1">${page === "queue" ? queue() : page === "customer" ? workspace() : page === "work" ? work() : page === "ask" ? askPage() : outcomes()}</main><footer><span><i class="live-dot"></i> Stored card • not on the dialer</span><span>TRACE / COLLECTIONS INTELLIGENCE</span></footer></div>`;
}

function phrase(value) {
  if (value === null || value === undefined || String(value).trim() === "") return "";
  return String(value).replaceAll("_", " ");
}
function languageName(value) {
  const names = { en: "English", fr: "French", EN: "English", FR: "French" };
  return names[value] || phrase(value);
}
function channelName(value) {
  const names = { email: "email", sms: "text", phone: "phone", call: "phone" };
  return names[String(value || "").toLowerCase()] || phrase(value);
}
function situationFacts(item) {
  const rows = [];
  const add = (label, value) => {
    if (value === undefined || value === null || String(value).trim() === "") return;
    rows.push({ label, value: String(value) });
  };
  if (item.breaks !== undefined) add("Promises", `${item.breaks} broken`);
  if (item.attempts_7d !== undefined) add("Calls", `${item.attempts_7d} of ${item.attempt_cap ?? "—"}`);
  add("Language", languageName(item.language));
  add("Time zone", item.time_zone || "");
  add("Asked for", channelName(item.preferred_channel));
  add("Queue", phrase(item.queue));
  add("Treatment", phrase(item.treatment));
  if (item.active_plans !== undefined && item.active_plans !== null) add("Plans", String(item.active_plans));
  return rows;
}

function analysis(item) {
  const extra = situationFacts(item);
  const open = rowOpen.has(item.golden_id);
  const more = extra.length
    ? `<button type="button" class="text-toggle" data-action="row-more" data-id="${esc(item.golden_id)}">${open ? "Hide details" : "Show details"}</button>${open ? `<div class="mini-facts">${extra.map((row) => `<div><span>${esc(row.label)}</span><b>${esc(row.value)}</b></div>`).join("")}</div>` : ""}`
    : "";
  return `<strong class="normal">${esc(item.title || "Card not opened yet")}</strong>${more}`;
}

function queue() {
  const rows = files.filter((item) => {
    const text = `${labelFor(item)} ${item.golden_id} ${item.province || ""} ${item.title || ""} ${item.language || ""} ${item.queue || ""} ${item.preferred_channel || ""}`.toLowerCase();
    const matches = text.includes(search.toLowerCase());
    if (!matches) return false;
    if (filter === "Needs review") return item.status === "composed" || item.status === "ready" || item.status === "replaced";
    if (filter === "On hold") return item.action_kind === "hold";
    return true;
  });
  const review = files.filter((item) => item.status === "composed" || item.status === "ready" || item.status === "replaced").length;
  const holds = files.filter((item) => item.action_kind === "hold").length;
  const pages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  if (queuePage > pages - 1) queuePage = pages - 1;
  const start = queuePage * PAGE_SIZE;
  const shown = rows.slice(start, start + PAGE_SIZE);
  return `${heading("A CLEARER PATH FORWARD", "Make the next step count.", "Eight files at a time. Open one to read its card.", `<div class="date-card">BOOK DATE<span>28 September</span></div>`)}<section class="metrics" aria-label="Queue metrics">${[
    ["Workable files", String(files.length).padStart(2, "0"), "Ready to open", "grid"],
    ["Awaiting review", String(review).padStart(2, "0"), "Not accepted yet", "file"],
    ["Holds", String(holds).padStart(2, "0"), "Do not call", "shield"],
    ["Accepted", String(files.filter((item) => item.status === "accepted").length).padStart(2, "0"), "Stored, not dialed", "check"],
  ]
    .map(
      ([l, n, d, i]) =>
        `<article class="metric"><div>${l}${icon(i)}</div><strong>${n}</strong><small>${d}</small></article>`,
    )
    .join("")}</section><section class="panel queue-panel"><div class="panel-heading"><div><h2>Your collection queue <span class="count">${files.length}</span></h2><p>Choose a file to read its card.</p></div><label class="search">${icon("search", 16)}<input id="search" placeholder="Search case or file" value="${esc(search)}" aria-label="Search cases"></label></div><div class="tabs" role="group" aria-label="Filter cases">${["All cases", "Needs review", "On hold"]
      .map((name) => button(name, "filter", filter === name ? "tab selected" : "tab", `data-filter="${name}" aria-pressed="${filter === name}"`))
      .join("")}</div><div class="table-scroll"><table class="live-table"><thead><tr><th>Customer / case</th><th>Current situation</th><th>Past due</th><th>Days late</th><th>Plan status</th><th><span class="sr-only">Open case</span></th></tr></thead><tbody>${
        shown
          .map((item) => {
            const name = labelFor(item);
            return `<tr data-action="open" data-id="${esc(item.golden_id)}"><td><button class="customer-link" data-action="open" data-id="${esc(item.golden_id)}"><span class="avatar ${toneFor(item)}">${esc(String(name).slice(0, 2))}</span><span><strong>${esc(name)}</strong><small title="${esc(item.golden_id)}">${esc(item.golden_id)}${item.province ? " · " + esc(item.province) : ""}</small></span></button></td><td>${analysis(item)}</td><td class="money">${money(item.past_due_cad)} <small>CAD</small></td><td><span class="dpd">${esc(item.case_dpd ?? "—")}</span> <small>case days${item.customer_dpd === null || item.customer_dpd === undefined || item.customer_dpd === "" ? "" : " · customer " + esc(item.customer_dpd)}</small></td><td>${pill(textFor(item), toneFor(item))}</td><td>${button(icon("arrow"), "open", "row-arrow", `data-id="${esc(item.golden_id)}" aria-label="Open ${esc(name)}"`)}</td></tr>`;
          })
          .join("") || '<tr><td colspan="6" class="empty">No matching files.</td></tr>'
      }</tbody></table></div><div class="table-footer"><span>${rows.length ? start + 1 : 0}–${Math.min(start + PAGE_SIZE, rows.length)} of ${rows.length}</span><span class="pager">${button("Previous", "page", "secondary", `data-dir="prev" ${queuePage === 0 ? "disabled" : ""}`)}${button("Next", "page", "secondary", `data-dir="next" ${queuePage >= pages - 1 ? "disabled" : ""}`)}</span></div></section>`;
}

function cited(source) {
  const text = String(source || "").replace(/\\u00a7/g, "§");
  try {
    const parsed = JSON.parse(text);
    if (Array.isArray(parsed)) return parsed.map((item) => String(item)).join(" · ");
  } catch {
    /* The source is already a sentence. */
  }
  return text;
}

function answerPanel(result) {
  if (!result) return "";
  const columns = result.columns || [];
  const rows = result.rows || [];
  const dump = columns.length > 0 && String(result.answer || "").startsWith(columns[0]);
  const kind = result.refused ? "Refused" : result.sql ? "SQL ran" : result.source === "Stored collector card" ? "Stored card" : result.source ? "Policy" : "Answer";
  const sql = result.sql
    ? `<button type="button" class="text-toggle" data-action="reveal" data-panel="sql">${showSql ? "Hide the SQL" : "Show the SQL"}</button>${showSql ? `<pre class="sql">${esc(result.sql)}</pre>` : ""}`
    : "";
  const table = columns.length
    ? `<button type="button" class="text-toggle" data-action="reveal" data-panel="rows">${showRows ? "Hide the rows" : `Show ${esc(result.shown ?? rows.length)} of ${esc(result.row_count ?? rows.length)} rows`}</button>${showRows ? `<div class="table-scroll"><table class="live-table"><thead><tr>${columns.map((name) => `<th>${esc(name)}</th>`).join("")}</tr></thead><tbody>${rows.map((row) => `<tr>${row.map((cell) => `<td>${esc(cell ?? "")}</td>`).join("")}</tr>`).join("") || `<tr><td colspan="${columns.length}" class="empty">The query returned no rows.</td></tr>`}</tbody></table></div>` : ""}`
    : "";
  return `<section class="panel answer-panel"><div class="panel-heading"><div><h2>Answer</h2><p>${esc(result.question || "")}</p></div>${pill(kind, result.refused ? "rose" : "green")}</div>${dump ? "" : `<p class="answer-lead">${esc(result.answer || "")}</p>`}${sql}${result.source ? `<p class="source-line">Source · ${esc(cited(result.source))}</p>` : ""}${table}</section>`;
}

function askPage() {
  const prompt = bookQuestions[0];
  return `${heading("LAYER 2", "Ask the book.", "The answer comes first. The SQL and the rows open underneath.")}<section class="panel ask-box"><div class="ask-top"><label class="field">Question<textarea id="ask-q" rows="2" placeholder="${esc(prompt)}" aria-label="Question">${esc(asked?.question || "")}</textarea></label>${button(asking ? "Running…" : "Run question", "ask", "primary", asking ? "disabled" : "")}</div><details class="examples"><summary>Common questions</summary><div class="ask-chips">${bookQuestions.map((question) => `<button type="button" class="chip" data-action="ask-example" data-q="${esc(question)}">${esc(question)}</button>`).join("")}</div></details>${asking ? `<p class="ask-status">Running the question on the published book.</p>` : ""}</section>${asking ? "" : answerPanel(asked)}`;
}

function nextStep(card) {
  const lines = [
    ["Do this", card.do],
    ["Reach them", card.reach || "No contact on this card."],
    ["You", card.you || "No collector on this card."],
  ];
  return `<p class="sentence">${esc(card.title || "No sentence yet")}</p><div class="dash-grid">${lines
    .map(([label, value]) => `<article><span>${esc(label)}</span><strong>${esc(value || "—")}</strong></article>`)
    .join("")}</div>`;
}

function profileHead(item, fromCard) {
  const name = (fromCard && field("Case")) || item.case_id || "This file";
  const status = fromCard ? decision.status : item.status;
  const tone = toneFor({ ...item, status, action_kind: item.action_kind });
  const place = [
    fromCard ? field("Province") || item.province : item.province,
    fromCard ? field("Language") || languageName(item.language) : languageName(item.language),
    fromCard ? field("Time zone") || item.time_zone : item.time_zone,
  ]
    .filter(Boolean)
    .join(" · ");
  const past = fromCard && field("Past due")
    ? field("Past due")
    : item.past_due_cad === undefined || item.past_due_cad === null || item.past_due_cad === ""
      ? "—"
      : `${money(item.past_due_cad)} CAD`;
  const late = fromCard && field("Days late, this case") ? field("Days late, this case") : item.case_dpd ?? "—";
  const breaks = fromCard && field("Broken promises") ? field("Broken promises") : item.breaks ?? "—";
  const calls = fromCard && field("Calls already made")
    ? field("Calls already made")
    : item.attempts_7d === undefined
      ? "—"
      : `${item.attempts_7d} of ${item.attempt_cap ?? "—"}`;
  return `<button class="back" data-action="nav" data-page="queue">← Back to queue</button><div class="customer-heading"><span class="avatar large ${tone}">${esc(String(name).slice(0, 2))}</span><div><div class="eyebrow">${esc(item.golden_id || decision?.golden_id || selected)}</div><h1>${esc(name)}</h1><p>${esc(place)}</p></div><div class="customer-status">${pill(textFor({ status, action_kind: item.action_kind }), tone)}</div></div><div class="customer-stats"><div><small>Past due</small><strong>${esc(past)}</strong></div><div><small>Days late</small><strong>${esc(late)}</strong></div><div><small>Broken promises</small><strong>${esc(breaks)}</strong></div><div><small>Calls made</small><strong>${esc(calls)}</strong></div></div>`;
}

function fold(id, title, about, body) {
  if (!body) return "";
  const open = tab === id;
  return `<section class="fold ${open ? "open" : ""}"><button type="button" class="fold-head" data-action="fold" data-tab="${id}" aria-expanded="${open}"><span><strong>${esc(title)}</strong><small>${esc(about)}</small></span><span class="fold-mark" aria-hidden="true">${open ? "−" : "+"}</span></button>${open ? `<div class="fold-body">${body}</div>` : ""}</section>`;
}

function branchTable(branches) {
  if (!branches.length) return `<p class="read">This sentence is the whole card. Nothing follows it.</p>`;
  const body = branches
    .map((branch) => {
      const then = [branch.do, branch.reach, branch.you].filter(Boolean).join(" · ");
      return `<tr><th scope="row">${esc(branch.if || "If this happens")}</th><td>${esc(branch.title || "")}</td><td>${esc(then || "—")}</td></tr>`;
    })
    .join("");
  return sheetTable("If this happens", ["If this happens", "Next sentence", "What changes"], body);
}

function whyTable(lines, pin) {
  if (!lines.length && !pin) return "";
  const body = lines.map((line) => `<tr><td>${esc(line)}</td></tr>`).join("");
  return `${body ? sheetTable("Why this card", ["What decided the sentence"], body) : ""}${pin ? `<p class="pin">${esc(pin)}</p>` : ""}`;
}

function deskBody(card) {
  const words = Array.isArray(card.words) ? card.words : [];
  const sources = Array.isArray(card.sources) ? card.sources : [];
  const roster = pairedFacts("On this shift", card.desk);
  const glossary = wordTable(words);
  const from = sourceTable(sources);
  return `${roster ? `<h3>On this shift</h3>${roster}` : ""}${glossary ? `<h3>Words</h3>${glossary}` : ""}${from ? `<h3>Where this came from</h3>${from}` : ""}`;
}

function dashBody(card) {
  const branches = Array.isArray(card.branches) ? card.branches : [];
  const whyLines = linesOf(card);
  const pin = [card.policy, card.release_id, card.feature_set_version, card.book_date].filter(Boolean).join(" · ");
  const nextBody = branchTable(branches);
  const why = whyTable(whyLines, pin);
  const file = pairedFacts("This file", card.situation);
  const desk = deskBody(card);
  return `<div class="folds">${[
    fold("next", "If this happens", branches.length ? `${branches.length} ${branches.length === 1 ? "thing" : "things"} you might hear.` : "Nothing follows this sentence.", nextBody),
    fold("file", "This file", "Amounts, promises, language, channel, and the case.", file || `<p class="read">No file facts on this card.</p>`),
    fold("why", "Why this card", "The facts that chose this sentence, then the policy.", why || `<p class="read">No reason lines on this card.</p>`),
    fold("desk", "The desk", "Who is on shift, what the words mean, and where the lines came from.", desk || `<p class="read">No desk lines on this card.</p>`),
  ].join("")}</div>`;
}

function fileAsk() {
  const examples = [
    ["This card", "What is our next best action on this file?"],
    ["The rule", "What is the maximum number of outbound calls allowed in seven days?"],
    ["The book", "How often did an outbound call reach the right party?"],
  ];
  const body = `<div class="ask-top"><label class="field">Question<textarea id="ask-q" rows="2" placeholder="Type a question" aria-label="Question">${esc(asked?.question || "")}</textarea></label><span class="ask-actions">${button(asking ? "Running…" : "Run question", "ask", "primary", asking ? "disabled" : "")}${button("Open Ask the book", "nav", "secondary", 'data-page="ask"')}</span></div><div class="ask-chips">${examples.map(([label, question]) => `<button type="button" class="chip" data-action="ask-example" data-q="${esc(question)}"><b>${label}</b> ${esc(question)}</button>`).join("")}</div>${asking ? `<p class="ask-status">Running the question.</p>` : ""}`;
  return `<section class="panel file-ask"><button type="button" class="fold-head" data-action="reveal" data-panel="ask" aria-expanded="${askOpen}"><span><strong>Ask about this file</strong><small>The card, the rule, or the book.</small></span><span class="fold-mark" aria-hidden="true">${askOpen ? "−" : "+"}</span></button>${askOpen ? `<div class="fold-body">${body}</div>` : ""}</section>${askOpen && !asking ? answerPanel(asked) : ""}`;
}

function reviewPanel(canAccept) {
  const hourMode = overrideLine !== "do";
  const kept = canAccept
    ? button("Accept this card", "accept", "primary")
    : pill(textFor({ status: decision.status }), toneFor({ status: decision.status }));
  const change = `<div class="review-change"><strong>Change one line</strong><p class="about">An empty reason leaves the card as it is.</p><label class="field">What to change<select id="override-line"><option value="reach" ${hourMode ? "selected" : ""}>The hour they are called</option><option value="do" ${hourMode ? "" : "selected"}>Hold the file</option></select></label><label class="field">${hourMode ? "New hour" : "Confirmation"}<input id="override-value" value="${esc(overrideValue)}" placeholder="${hourMode ? "19:00" : "hold"}" aria-label="${hourMode ? "New hour" : "Type hold"}"></label><p class="about">${hourMode ? "Use 17:00, 18:00, 19:00, or 20:00. The collector on that shift is chosen again." : "Type the word hold. The call, the email, and the SMS stop, and the file leaves the collector."}</p><label class="field">Reason<textarea id="override-reason" rows="2" placeholder="${hourMode ? "The customer asked for a later hour" : "The customer asked us to stop"}">${esc(overrideReason)}</textarea></label><div class="dialog-actions">${button("Apply the change", "override", "secondary")}</div>${reviewNote ? `<p class="review-note">${esc(reviewNote)}</p>` : ""}</div>`;
  return `<section class="panel review-panel"><div class="review-accept"><div><strong>Keep this card</strong><p>Accept stores it. Nothing is dialed.</p></div><div class="review-actions">${kept}${button(reviewOpen ? "Hide the change" : "Change one line", "reveal", "secondary", 'data-panel="review"')}</div></div>${reviewOpen ? change : ""}</section>`;
}

function openingPage(item) {
  return `${profileHead(item, false)}<div class="case-stack"><section class="panel"><p class="sentence">Opening this file…</p><p class="about">The card is being read from the published book.</p></section></div>`;
}

function workspace() {
  const item = fileById(selected) || {};
  if (opening || !decision) return openingPage(item);
  const canAccept = decision.status === "composed" || decision.status === "replaced";
  return `${profileHead(item, true)}<div class="case-stack"><section class="panel case-hero">${nextStep(decision)}</section>${dashBody(decision)}${reviewPanel(canAccept)}${fileAsk()}</div>`;
}


function fullCard(item) {
  if (decision && item.golden_id === decision.golden_id) return { ...item, ...decision, status: decision.status || item.status };
  return item;
}

function cardBrief(card, id) {
  const open = cardOpen === id;
  const lines = open ? nextStep(card).replace(`<p class="sentence">${esc(card.title || "No sentence yet")}</p>`, "") : "";
  return `<p class="sentence">${esc(card.title || "No sentence yet")}</p>${lines}<button type="button" class="text-toggle" data-action="card-more" data-id="${esc(id)}">${open ? "Hide the lines" : "Show what to do"}</button>`;
}

function work() {
  const accepted = files.filter((item) => item.status === "accepted").map(fullCard);
  const current = decision?.title ? fullCard(fileById(decision.golden_id) || { golden_id: decision.golden_id, status: decision.status }) : null;
  const showCurrent = current && !accepted.some((item) => item.golden_id === current.golden_id);
  return `${heading("THE AGENT DESK", "The card you work.", "Accept stores the item. It is not on the dialer. A logged outcome writes the next sentence.")}<section class="work-list">${
    accepted
      .map(
        (item) =>
          `<article class="panel work-card"><div class="panel-heading"><div><div class="eyebrow id-line" title="${esc(item.golden_id)}">${esc(item.golden_id)}</div><h2>${esc(labelFor(item))}</h2></div>${pill(textFor(item), toneFor(item))}</div>${cardBrief(item, item.golden_id)}<div class="work-actions">${button("View context", "open", "secondary", `data-id="${esc(item.golden_id)}"`)}${button("Record interaction", "record", "primary", `data-id="${esc(item.golden_id)}"`)}</div></article>`,
      )
      .join("")
  }${
    showCurrent
      ? `<article class="panel work-card"><div class="panel-heading"><div><div class="eyebrow id-line" title="${esc(current.golden_id)}">${esc(current.golden_id)}</div><h2>${esc(field("Case") || "The open file")}</h2></div>${pill(textFor(current), toneFor(current))}</div>${cardBrief(current, current.golden_id)}<div class="work-actions">${button("View context", "open", "secondary", `data-id="${esc(current.golden_id)}"`)}${current.status === "accepted" ? "" : button("Record interaction", "record", "primary", `data-id="${esc(current.golden_id)}"`)}</div></article>`
      : ""
  }${
    !accepted.length && !showCurrent
      ? `<div class="panel empty-state">${icon("users", 40)}<h2>Nothing accepted yet.</h2><p>Open a file and accept the card. That stores it and does not dial.</p>${button("Explore the queue " + icon("arrow", 16), "nav", "primary", 'data-page="queue"')}</div>`
      : ""
  }</section>`;
}

function outcomes() {
  const list = files.filter((item) => item.status === "accepted" || item.status === "replaced").map(fullCard);
  return `${heading("CLOSE THE LEARNING LOOP", "The next sentence.", "A logged outcome replaces the card. It is not a matured payment.")}${
    list.length
      ? `<section class="work-list">${list
          .map(
            (item) =>
              `<article class="panel work-card"><div class="panel-heading"><div><div class="eyebrow id-line" title="${esc(item.golden_id)}">${esc(item.golden_id)}</div><h2>${esc(labelFor(fileById(item.golden_id) || item))}</h2></div>${pill(textFor(item), toneFor(item))}</div>${cardBrief(item, "outcome-" + item.golden_id)}<p class="muted">Pending. A call is not a recovered balance.</p><div class="work-actions">${button("Open the file " + icon("arrow", 16), "open", "secondary", `data-id="${esc(item.golden_id)}"`)}</div></article>`,
          )
          .join("")}</section>`
      : `<section class="panel"><div class="empty-state">${icon("chart", 40)}<h2>No sentence has been stored yet.</h2><p>Accept a card, or record what you heard, and the next item appears here.</p></div></section>`
  }`;
}

function openDialog(title, body) {
  const drawer = $("#drawer");
  drawer.innerHTML = `<div class="dialog-header"><div><div class="eyebrow">TRACE / DECISION WORKSPACE</div><h2 id="dialog-title">${title}</h2></div>${button(icon("close", 20), "close", "icon-button", 'aria-label="Close dialog"')}</div><div class="dialog-body">${body}</div>`;
  drawer.showModal();
}
function closeDialog() {
  const drawer = $("#drawer");
  if (drawer?.open) drawer.close();
}
function toast(text) {
  const node = $("#toast");
  node.textContent = text;
  node.classList.add("visible");
  setTimeout(() => node.classList.remove("visible"), 3500);
}
function evidence() {
  const rows = decision.situation || [];
  openDialog(
    "The evidence behind the card",
    rows
      .map(
        (row) =>
          `<article class="evidence-item"><span class="source-tag">${esc(row.label)}</span><h3>${esc(row.value)}</h3><p>${esc(row.note || "")}</p></article>`,
      )
      .join("") + `<p class="muted">${(decision.sources || []).map((line) => esc(line)).join(" ")}</p>`,
  );
}
function peers() {
  openDialog(
    "Patterns worth looking closer at",
    `<div class="notice">These are measured dataset-level findings. They are not this file's reach rate, and that rate is not printed on the card.</div><div class="eyebrow spaced">PROMISE CREATION CHANNEL</div><h3>Raw differences narrow after adjustment.</h3><p>Broken-promise rates for resolved promises, comparing web with call. Association is not treatment impact.</p><div class="chart-legend"><span><i class="legend-dot dark"></i>Web</span><span><i class="legend-dot light"></i>Call</span></div><div class="bar-chart" role="img" aria-label="Raw web broken promise rate 33.93 percent, call 43.49 percent. Adjusted web 34.99 percent, call 40.08 percent.">${[
      ["Raw rates", 33.932, 43.493],
      ["Adjusted comparison", 34.993, 40.08],
    ]
      .map(
        ([l, w, c]) =>
          `<div class="bar-group"><strong>${l}</strong><div><i style="width:${w * 1.7}%"></i><span>${w.toFixed(2)}%</span></div><div class="light"><i style="width:${c * 1.7}%"></i><span>${c.toFixed(2)}%</span></div></div>`,
      )
      .join("")}</div><div class="finding"><strong>−5.09 percentage points</strong><p>Adjusted web–call gap, compared with −9.56 points in raw rates.</p></div><p class="muted">Source notes are in frontend/RESEARCH-NOTES.md. Business snapshot 28 Sep 2026.</p>`,
  );
}
function recordDialog() {
  openDialog(
    "Record what you heard",
    `<p>The server rebuilds the card from this phrase. A payment is not marked collected.</p><label class="field">Heard<select id="heard"><option>No answer</option><option>Consumer proposal</option><option>Bankruptcy</option><option>Cease</option></select></label><div class="dialog-actions">${button("Cancel", "close")}${button("Save outcome", "save-outcome", "primary")}</div>`,
  );
}

async function onClick(e) {
  const el = e.target.closest("[data-action]");
  if (!el) return;
  if (el.disabled) return;
  const act = el.dataset.action;
  e.preventDefault();
  try {
    if (act === "rail") {
      railOpen = !railOpen;
      render();
      return;
    }
    if (act === "nav") {
      openToken += 1;
      opening = false;
      page = el.dataset.page;
      history.replaceState(null, "", "#" + page);
      render();
      window.scrollTo(0, 0);
    }
    if (act === "open") {
      tab = "";
      reviewOpen = false;
      askOpen = false;
      await beginOpen(el.dataset.id);
      return;
    }
    if (act === "filter") {
      filter = el.dataset.filter;
      queuePage = 0;
      render();
    }
    if (act === "page") {
      queuePage = Math.max(0, queuePage + (el.dataset.dir === "next" ? 1 : -1));
      render();
      window.scrollTo(0, 0);
    }
    if (act === "workspace-tab" || act === "fold") {
      tab = tab === el.dataset.tab ? "" : el.dataset.tab;
      render();
    }
    if (act === "row-more") {
      const id = el.dataset.id;
      if (rowOpen.has(id)) rowOpen.delete(id);
      else rowOpen.add(id);
      render();
    }
    if (act === "card-more") {
      cardOpen = cardOpen === el.dataset.id ? "" : el.dataset.id;
      render();
    }
    if (act === "reveal") {
      const panel = el.dataset.panel;
      if (panel === "review") reviewOpen = !reviewOpen;
      if (panel === "ask") askOpen = !askOpen;
      if (panel === "sql") showSql = !showSql;
      if (panel === "rows") showRows = !showRows;
      render();
    }
    if (act === "evidence") evidence();
    if (act === "peers") peers();
    if (act === "close") closeDialog();
    if (act === "ask" || act === "ask-example") {
      const question = act === "ask-example" ? el.dataset.q || "" : $("#ask-q")?.value || "";
      asked = { question, answer: "", columns: [], rows: [] };
      showSql = false;
      showRows = false;
      asking = true;
      render();
      try {
        asked = await post("/api/ask", { question });
      } finally {
        asking = false;
        render();
        document.querySelector(".answer-panel")?.scrollIntoView({ block: "start" });
      }
      return;
    }
    if (act === "override") {
      overrideLine = $("#override-line")?.value || "reach";
      overrideValue = $("#override-value")?.value || "";
      overrideReason = $("#override-reason")?.value || "";
      const result = await post("/api/decision/override", {
        line: overrideLine,
        value: overrideValue,
        reason: overrideReason,
      });
      await reload();
      reviewNote = result.changed ? "The card was rewritten. The sentence at the top is the new instruction." : result.message || "The card stayed as it was.";
      if (result.changed) {
        overrideValue = "";
        overrideReason = "";
      }
      toast(result.message || decision.title);
      render();
      window.scrollTo(0, 0);
    }
    if (act === "accept") {
      const result = await post("/api/decision/accept", {});
      await reload();
      reviewNote = result.message || "Accepted. This card is not on the dialer.";
      toast(reviewNote);
      render();
      window.scrollTo(0, 0);
    }
    if (act === "record") {
      if (decision.golden_id !== el.dataset.id) {
        const payload = await fetchDecision(el.dataset.id);
        decision = payload;
        selected = payload.golden_id || el.dataset.id;
      }
      page = "work";
      recordDialog();
    }
    if (act === "save-outcome") {
      const heard = $("#heard")?.value || "No answer";
      const result = await post("/api/decision/outcome", { heard });
      closeDialog();
      await reload();
      page = "outcomes";
      toast(result.message || decision.title);
      render();
    }
  } catch (error) {
    toast(error.message);
  }
}

function onField(e) {
  if (e.target.id !== "override-line") return;
  overrideValue = $("#override-value")?.value || "";
  overrideReason = $("#override-reason")?.value || "";
  overrideLine = e.target.value;
  overrideValue = "";
  reviewNote = "";
  render();
}

function onInput(e) {
  if (e.target.id === "override-value") overrideValue = e.target.value;
  if (e.target.id === "override-reason") overrideReason = e.target.value;
  if (e.target.id !== "search") return;
  const pos = e.target.selectionStart;
  search = e.target.value;
  queuePage = 0;
  render();
  const box = $("#search");
  if (!box) return;
  box.focus();
  box.setSelectionRange(pos, pos);
}
