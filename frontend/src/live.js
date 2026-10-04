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
    style: "currency",
    currency: "CAD",
    maximumFractionDigits: 0,
  }).format(num);
};

let page = "queue";
let selected = "";
let filter = "All cases";
let search = "";
let tab = "plan";
let decision = null;
let files = [];
let askText = "";
let bound = false;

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
    selected = payload.golden_id;
    await loadWork();
  } catch {
    return false;
  }
  if (!bound) {
    document.addEventListener("click", onClick);
    document.addEventListener("input", onInput);
    document.querySelector("#drawer").addEventListener("click", (event) => {
      const drawer = event.currentTarget;
      if (event.target !== drawer) return;
      const box = drawer.getBoundingClientRect();
      if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom)
        closeDialog();
    });
    bound = true;
  }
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

async function openFile(id) {
  selected = id;
  const response = await fetch("/api/decision?golden_id=" + encodeURIComponent(id));
  const payload = await response.json();
  if (!response.ok || payload.error) throw new Error(payload.error || "That file did not open.");
  decision = payload;
  selected = payload.golden_id || id;
  await loadWork();
}

async function reload() {
  const response = await fetch("/api/decision");
  const payload = await response.json();
  if (!response.ok || payload.error) throw new Error(payload.error || "The card could not be read.");
  decision = payload;
  selected = payload.golden_id || selected;
  await loadWork();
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

function render() {
  const count = String(files.length).padStart(2, "0");
  $("#app").innerHTML = `<aside class="sidebar"><a class="brand" href="#" data-action="nav" data-page="queue"><span class="brandmark">t<span>·</span></span>trace<span class="brand-dot">®</span></a><div class="workspace-label">MAPLE BANK <span>↗</span></div><div class="nav-label">WORKSPACE</div><nav aria-label="Main navigation">${[
    ["queue", "grid", "Collection queue"],
    ["work", "users", "My work"],
    ["outcomes", "chart", "Outcome monitor"],
  ]
    .map(
      ([id, i, title]) =>
        `<button class="nav-item ${page === id || (page === "customer" && id === "queue") ? "active" : ""}" data-action="nav" data-page="${id}" aria-label="${title}">${icon(i)}<span>${title}</span>${id === "queue" ? `<b>${count}</b>` : ""}</button>`,
    )
    .join("")}</nav><div class="sidebar-bottom"><div class="sandbox-card"><span class="live-dot"></span> Published book<p>The stored card is the next step.</p><small>Accept does not place a dialer row</small></div></div></aside><div class="shell"><header class="topbar"><div class="breadcrumb">Workspace <span>/</span> <b>${{ queue: "Collection queue", customer: "Customer workspace", work: "My work", outcomes: "Outcome monitor" }[page]}</b></div><div class="top-actions"><span class="snapshot">${icon("clock", 14)} Book date · 28 Sep 2026</span></div></header><main id="main" tabindex="-1">${page === "queue" ? queue() : page === "customer" ? workspace() : page === "work" ? work() : outcomes()}</main><footer><span><i class="live-dot"></i> Stored card • not on the dialer</span><span>TRACE / COLLECTIONS INTELLIGENCE</span></footer></div>`;
}

function queue() {
  const rows = files.filter((item) => {
    const text = `${labelFor(item)} ${item.golden_id} ${item.province || ""} ${item.title || ""}`.toLowerCase();
    const matches = text.includes(search.toLowerCase());
    if (!matches) return false;
    if (filter === "Needs review") return item.status === "composed" || item.status === "ready" || item.status === "replaced";
    if (filter === "On hold") return item.action_kind === "hold";
    return true;
  });
  const review = files.filter((item) => item.status === "composed" || item.status === "ready" || item.status === "replaced").length;
  const holds = files.filter((item) => item.action_kind === "hold").length;
  return `${heading("A CLEARER PATH FORWARD", "Make the next step count.", "Each row is a workable file. Opening it loads the stored card.", `<div class="date-card">BOOK DATE<span>28 September</span></div>`)}<section class="metrics" aria-label="Queue metrics">${[
    ["Workable files", String(files.length).padStart(2, "0"), "Quebec files inside the break and attempt rules", "grid"],
    ["Awaiting review", String(review).padStart(2, "0"), "Composed, replaced, or not opened yet", "file"],
    ["Holds", String(holds).padStart(2, "0"), "Stored action is a hold", "shield"],
    ["Accepted", String(files.filter((item) => item.status === "accepted").length).padStart(2, "0"), "Stored. Not sent to the dialer", "check"],
  ]
    .map(
      ([l, n, d, i]) =>
        `<article class="metric"><div>${l}${icon(i)}</div><strong>${n}</strong><small>${d}</small></article>`,
    )
    .join("")}</section><section class="panel queue-panel"><div class="panel-heading"><div><h2>Your collection queue <span class="count">${files.length}</span></h2><p>Choose a file to read its card.</p></div><label class="search">${icon("search", 16)}<input id="search" placeholder="Search case or file" value="${esc(search)}" aria-label="Search cases"></label></div><div class="tabs" role="group" aria-label="Filter cases">${["All cases", "Needs review", "On hold"]
      .map((name) => button(name, "filter", filter === name ? "tab selected" : "tab", `data-filter="${name}" aria-pressed="${filter === name}"`))
      .join("")}</div><div class="table-scroll"><table><thead><tr><th>Customer / case</th><th>Current situation</th><th>Past due</th><th>Days past due</th><th>Plan status</th><th><span class="sr-only">Open case</span></th></tr></thead><tbody>${
        rows
          .map((item) => {
            const name = labelFor(item);
            return `<tr><td><button class="customer-link" data-action="open" data-id="${esc(item.golden_id)}"><span class="avatar ${toneFor(item)}">${esc(String(name).slice(0, 2))}</span><span><strong>${esc(name)}</strong><small>${esc(item.golden_id)}${item.province ? " · " + esc(item.province) : ""}</small></span></button></td><td><strong class="normal">${esc(item.title || "Not opened yet")}</strong><small>${esc(item.breaks ?? "—")} broken promises · ${esc(item.attempts_7d ?? "—")} of ${esc(item.attempt_cap ?? "—")} calls</small></td><td class="money">${money(item.past_due_cad)}<small>CAD</small></td><td><span class="dpd">${esc(item.customer_dpd ?? "—")}</span><small>days</small></td><td>${pill(textFor(item), toneFor(item))}</td><td>${button(icon("arrow"), "open", "row-arrow", `data-id="${esc(item.golden_id)}" aria-label="Open ${esc(name)}"`)}</td></tr>`;
          })
          .join("") || '<tr><td colspan="6" class="empty">No matching files.</td></tr>'
      }</tbody></table></div><div class="table-footer"><span>${rows.length} of ${files.length} files</span><span>Names stay off this screen unless the book already has one.</span></div></section>`;
}

function workspace() {
  const item = fileById(selected) || {};
  const branches = Array.isArray(decision.branches) ? decision.branches : [];
  const why = Array.isArray(decision.why) ? decision.why : [];
  const desk = Array.isArray(decision.desk) ? decision.desk : [];
  const canAccept = decision.status === "composed" || decision.status === "replaced";
  return `<button class="back" data-action="nav" data-page="queue">← Back to queue</button><div class="customer-heading"><span class="avatar large ${toneFor({ ...item, status: decision.status, action_kind: item.action_kind })}">${esc(String(labelFor(item) || selected).slice(0, 2))}</span><div><div class="eyebrow">${esc(decision.golden_id)} / PUBLISHED BOOK</div><h1>${esc(labelFor(item) || decision.golden_id)}</h1><p>${esc(field("Province") || item.province || "")} <span>·</span> ${esc(field("Language") || "")} <span>·</span> ${esc(field("Time zone") || "")}</p></div><div class="customer-status">${pill(textFor({ status: decision.status, action_kind: item.action_kind }), toneFor({ status: decision.status, action_kind: item.action_kind }))}</div></div><div class="customer-stats"><div><small>Past due</small><strong>${esc(field("Past due") || money(item.past_due_cad))}</strong></div><div><small>Days late, this case</small><strong>${esc(field("Days late, this case") || item.customer_dpd || "—")}</strong></div><div><small>Broken promises</small><strong>${esc(field("Broken promises") || item.breaks || "—")}</strong></div><div><small>Calls already made</small><strong class="text-stat">${esc(field("Calls already made") || "—")}</strong></div></div><div class="workspace-grid"><div class="left-column"><section class="panel situation"><div class="section-kicker">01 / THE SENTENCE</div><h2>${esc(decision.title || "")}</h2><p>${esc(decision.do || "")}</p><div class="evidence-row">${icon("info", 16)} ${esc(decision.reach || "No contact on this card.")}</div><div class="split-buttons">${button(icon("file", 16) + " View evidence", "evidence")}${button(icon("chart", 16) + " Compare patterns", "peers")}</div></section><section class="panel"><div class="panel-heading"><h2>Ask the book</h2></div><label class="field">Question<input id="ask-q" placeholder="What should I do next?" aria-label="Question"></label><div class="dialog-actions">${button("Ask", "ask", "primary")}</div>${askText ? `<p>${esc(askText)}</p>` : ""}</section></div><section class="panel decision-panel"><div class="decision-header"><div><div class="section-kicker">02 / THE STORED CARD</div><h2>One item for this file.</h2><p>The server wrote the action, the reach line, and the route.</p></div></div><div class="decision-tabs" role="group">${button("Resolution plan", "workspace-tab", tab === "plan" ? "tab selected" : "tab", 'data-tab="plan"')}${button("Decision trace", "workspace-tab", tab === "trace" ? "tab selected" : "tab", 'data-tab="trace"')}</div>${
    tab === "trace"
      ? `<div class="trace-view"><h3>Where the lines came from.</h3>${why.map((line) => `<div class="trace-entry"><p>${esc(line)}</p></div>`).join("")}${decision.card_why ? `<div class="trace-entry"><p>${esc(decision.card_why)}</p></div>` : ""}${decision.rules ? `<div class="trace-entry"><p>${esc(decision.rules)}</p></div>` : ""}<p class="muted">${esc(decision.policy || "")}</p>${(decision.situation || []).map((row) => `<div class="trace-entry"><span>${esc(row.label)}</span><p>${esc(row.value)}</p><small>${esc(row.note || "")}</small></div>`).join("")}</div>`
      : `<div class="plan-body"><dl class="receipt">${[
          ["Do this", decision.do],
          ["Reach them", decision.reach],
          ["You", decision.you],
        ]
          .map(([l, v]) => `<div><dt>${l}</dt><dd>${esc(v || "—")}</dd></div>`)
          .join("")}</dl>${
          branches.length
            ? `<div class="timeline">${branches
                .map(
                  (branch) =>
                    `<div class="timeline-item"><span class="timeline-dot"></span><small>If this happens</small><strong>${esc(branch.if || "")}</strong><span class="source-tag">${esc(branch.title || "")}</span></div>`,
                )
                .join("")}</div>`
            : ""
        }${desk.length ? `<div class="agent-card"><div><strong>${esc(desk[0].value || "No collector")}</strong><small>${esc(desk[0].label || "")}</small><p>${esc(desk[0].note || "")}</p></div></div>` : ""}<div class="plan-footnote">${icon("shield", 15)} A change needs a reason. An empty reason leaves this card as it is.</div><label class="field">Line<select id="override-line"><option value="reach">Reach — hour</option><option value="do">Do — hold</option></select></label><label class="field">Value<input id="override-value" placeholder="19:00 or hold" aria-label="Override value"></label><label class="field">Reason<textarea id="override-reason" rows="3" placeholder="Why this change"></textarea></label><div class="dialog-actions">${button("Apply override", "override", "secondary")}${canAccept ? button("Accept", "accept", "primary") : pill(textFor({ status: decision.status }), toneFor({ status: decision.status }))}</div></div>`
  }</section></div>`;
}

function work() {
  const list = files.filter((item) => item.status === "accepted");
  return `${heading("THE AGENT DESK", "The accepted card.", "Accept stored the item. It is not on the dialer.")}<section class="work-list">${
    list.length
      ? list
          .map(
            (item) =>
              `<article class="panel work-card"><div class="panel-heading"><div><div class="eyebrow">${esc(item.golden_id)}</div><h2>${esc(labelFor(item))}</h2></div>${pill("Accepted", "green")}</div><h3>${esc(item.title || "Stored card")}</h3><p>${esc(item.do || "")}</p><p>${esc(item.reach || "")}</p><p>${esc(item.you || "")}</p><div class="work-actions">${button("View context", "open", "secondary", `data-id="${esc(item.golden_id)}"`)}${button("Record interaction", "record", "primary", `data-id="${esc(item.golden_id)}"`)}</div></article>`,
          )
          .join("")
      : `<div class="panel empty-state">${icon("users", 40)}<h2>Nothing accepted yet.</h2><p>Open a file and accept the card. That stores it and does not dial.</p>${button("Explore the queue " + icon("arrow", 16), "nav", "primary", 'data-page="queue"')}</div>`
  }</section>`;
}

function outcomes() {
  const list = files.filter((item) => item.status === "accepted" || item.status === "replaced");
  return `${heading("CLOSE THE LEARNING LOOP", "The next sentence.", "A logged outcome replaces the card. It is not a matured payment.")}<section class="panel"><div class="table-scroll"><table><thead><tr><th>Case</th><th>Sentence</th><th>Status</th><th>Financial outcome</th><th></th></tr></thead><tbody>${
    list
      .map(
        (item) =>
          `<tr><td><strong>${esc(labelFor(item))}</strong><small>${esc(item.golden_id)}</small></td><td>${esc(item.title || "Open the file")}</td><td>${pill(textFor(item), toneFor(item))}</td><td>Pending / not yet measured</td><td>${button(icon("arrow"), "open", "row-arrow", `data-id="${esc(item.golden_id)}" aria-label="Open ${esc(labelFor(item))}"`)}</td></tr>`,
      )
      .join("") || '<tr><td colspan="5" class="empty">No accepted or replaced cards yet.</td></tr>'
  }</tbody></table></div></section>`;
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
  const act = el.dataset.action;
  e.preventDefault();
  try {
    if (act === "nav") {
      page = el.dataset.page;
      render();
      window.scrollTo(0, 0);
    }
    if (act === "open") {
      await openFile(el.dataset.id);
      page = "customer";
      tab = "plan";
      render();
      window.scrollTo(0, 0);
    }
    if (act === "filter") {
      filter = el.dataset.filter;
      render();
    }
    if (act === "workspace-tab") {
      tab = el.dataset.tab;
      render();
    }
    if (act === "evidence") evidence();
    if (act === "peers") peers();
    if (act === "close") closeDialog();
    if (act === "ask") {
      const result = await post("/api/ask", { question: $("#ask-q")?.value || "" });
      askText = result.answer || result.error || "";
      render();
    }
    if (act === "override") {
      const result = await post("/api/decision/override", {
        line: $("#override-line")?.value || "reach",
        value: $("#override-value")?.value || "",
        reason: $("#override-reason")?.value || "",
      });
      await reload();
      toast(result.message || decision.title);
      render();
    }
    if (act === "accept") {
      const result = await post("/api/decision/accept", {});
      await reload();
      toast(result.message || "Accepted. This card is not on the dialer.");
      render();
    }
    if (act === "record") {
      if (decision.golden_id !== el.dataset.id) await openFile(el.dataset.id);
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

function onInput(e) {
  if (e.target.id !== "search") return;
  const pos = e.target.selectionStart;
  search = e.target.value;
  render();
  const box = $("#search");
  if (!box) return;
  box.focus();
  box.setSelectionRange(pos, pos);
}
