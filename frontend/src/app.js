import {
  customers,
  actions,
  agents,
  channels,
  allowedActions,
  allowedChannels,
  createPlan,
  changePlan,
  transition,
} from "./model.js";
import { startLive } from "./live.js";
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
  mail: "M3 5h18v14H3z m0 0 9 8 9-8",
  spark: "m12 3 3 6 6 3-6 3-3 6-3-6-6-3 6-3z",
  file: "M14 2H5v20h14V7z M14 2v6h5 M8 12h8 M8 16h6",
  close: "m6 6 12 12 M6 18 18 6",
  download: "M12 3v12 m-5-5 5 5 5-5 M4 17v4h16v-4",
  reset: "M3 10a9 9 0 1 1 1 8 M3 3v7h7",
  info: "M12 11v6 M12 7v1 M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20",
};
const icon = (name, size = 18) =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[name] || paths.file}"/></svg>`;
const esc = (s) =>
  String(s).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const money = (n) =>
  new Intl.NumberFormat("en-CA", {
    style: "currency",
    currency: "CAD",
    maximumFractionDigits: 0,
  }).format(n);
let page = "queue",
  selected = customers[0].id,
  filter = "All cases",
  search = "",
  tab = "plan",
  plans = Object.fromEntries(customers.map((c) => [c.id, createPlan(c)]));
const $ = (s) => document.querySelector(s),
  customer = () => customers.find((c) => c.id === selected),
  plan = () => plans[selected];
function pill(text, tone = "neutral") {
  return `<span class="pill ${tone}"><i></i>${esc(text)}</span>`;
}
function button(text, action, cls = "secondary", extra = "") {
  return `<button class="${cls}" data-action="${action}" ${extra}>${text}</button>`;
}
function render() {
  $("#app").innerHTML =
    `<aside class="sidebar"><a class="brand" href="#" data-action="nav" data-page="queue"><span class="brandmark">t<span>·</span></span>trace<span class="brand-dot">®</span></a><div class="workspace-label">MAPLE BANK <span>↗</span></div><div class="nav-label">WORKSPACE</div><nav aria-label="Main navigation">${[
      ["queue", "grid", "Collection queue"],
      ["work", "users", "My work"],
      ["outcomes", "chart", "Outcome monitor"],
    ]
      .map(
        ([id, i, title]) =>
          `<button class="nav-item ${page === id || (page === "customer" && id === "queue") ? "active" : ""}" data-action="nav" data-page="${id}" aria-label="${title}">${icon(i)}<span>${title}</span>${id === "queue" ? "<b>04</b>" : ""}</button>`,
      )
      .join(
        "",
      )}</nav><div class="sidebar-bottom"><div class="sandbox-card"><span class="live-dot"></span> Prototype workspace<p>Every decision has a trace.</p><small>Synthetic cases · simulated actions</small></div><button class="profile" data-action="about"><span class="avatar">SK</span><span><strong>Supervisor</strong><small>Demo access</small></span>${icon("chevron", 15)}</button></div></aside><div class="shell"><header class="topbar"><div class="breadcrumb">Workspace <span>/</span> <b>${{ queue: "Collection queue", customer: "Customer workspace", work: "My work", outcomes: "Outcome monitor" }[page]}</b></div><div class="top-actions"><span class="snapshot">${icon("clock", 14)} Snapshot · 28 Sep 2026</span>${button(icon("reset", 16) + " Reset demo", "reset", "icon-button", 'aria-label="Reset demo"')}<span class="avatar small">SK</span></div></header><main id="main" tabindex="-1">${page === "queue" ? queue() : page === "customer" ? workspace() : page === "work" ? work() : outcomes()}</main><footer><span><i class="live-dot"></i> Synthetic demo • no live customer actions</span><span>TRACE / COLLECTIONS INTELLIGENCE</span></footer></div>`;
}
function heading(eyebrow, title, description, right = "") {
  return `<div class="page-heading"><div><div class="eyebrow">${eyebrow}</div><h1>${title}</h1><p>${description}</p></div>${right}</div>`;
}
function queue() {
  const rows = customers.filter(
    (c) =>
      (filter === "All cases" ||
        (filter === "On hold" && c.blocked) ||
        (filter === "Needs review" &&
          plans[c.id].status === "Draft" &&
          !c.blocked)) &&
      `${c.name} ${c.id} ${c.product} ${c.barrier}`
        .toLowerCase()
        .includes(search.toLowerCase()),
  );
  return `${heading("A CLEARER PATH FORWARD", "Make the next step count.", "Understand the situation. Find the right support. Connect with purpose.", `<div class="date-card">MONDAY<span>28 September</span></div>`)}<section class="metrics" aria-label="Queue metrics">${[
    ["Cases in this demo", "04", "Across four resolution journeys", "grid"],
    [
      "Awaiting review",
      String(
        customers.filter((c) => plans[c.id].status === "Draft" && !c.blocked)
          .length,
      ).padStart(2, "0"),
      "Ready for a considered next step",
      "file",
    ],
    [
      "Evidence holds",
      String(customers.filter((c) => c.blocked).length).padStart(2, "0"),
      "Resolve uncertainty before outreach",
      "shield",
    ],
    [
      "Specialist slots",
      "06",
      "Fixture capacity · today, 16:00–20:00",
      "users",
    ],
  ]
    .map(
      ([l, n, d, i]) =>
        `<article class="metric"><div>${l}${icon(i)}</div><strong>${n}</strong><small>${d}</small></article>`,
    )
    .join(
      "",
    )}</section><section class="insight-banner"><div class="insight-icon">${icon("spark", 24)}</div><div><div class="eyebrow">THE OPPORTUNITY</div><h2>Move from collecting payments to resolving barriers.</h2><p>Each case connects a supported action, a suitable channel, and the right handler.</p></div><span class="banner-mark">↗</span></section><section class="panel queue-panel"><div class="panel-heading"><div><h2>Your collection queue <span class="count">4</span></h2><p>Choose a case to review its complete resolution plan.</p></div><label class="search">${icon("search", 16)}<input id="search" placeholder="Search name, case or barrier" value="${esc(search)}" aria-label="Search cases"></label></div><div class="tabs" role="group" aria-label="Filter cases">${["All cases", "Needs review", "On hold"].map((f) => button(f, "filter", filter === f ? "tab selected" : "tab", `data-filter="${f}" aria-pressed="${filter === f}"`)).join("")}<span class="table-note">CAD balances • fictional cases</span></div><div class="table-scroll"><table><thead><tr><th>Customer / case</th><th>Current situation</th><th>Past due</th><th>Days past due</th><th>Plan status</th><th><span class="sr-only">Open case</span></th></tr></thead><tbody>${rows.map((c) => `<tr><td><button class="customer-link" data-action="open" data-id="${c.id}"><span class="avatar ${c.tone}">${c.initials}</span><span><strong>${c.name}</strong><small>${c.id} · ${c.product}</small></span></button></td><td><strong class="normal">${c.barrier}</strong><small>${c.tag}</small></td><td class="money">${money(c.amount)}<small>CAD</small></td><td><span class="dpd ${c.dpd > 60 ? "danger" : ""}">${c.dpd}</span><small>days</small></td><td>${pill(plans[c.id].status === "Draft" ? c.status : plans[c.id].status, c.blocked ? "rose" : plans[c.id].status === "Draft" ? "amber" : "green")}</td><td>${button(icon("arrow"), "open", "row-arrow", `data-id="${c.id}" aria-label="Review ${c.name}"`)}</td></tr>`).join("") || '<tr><td colspan="6" class="empty">No matching cases. Try a different name or filter.</td></tr>'}</tbody></table></div><div class="table-footer"><span>${rows.length} of 4 cases</span><span>All customer details on this screen are synthetic fixtures.</span></div></section>`;
}
function workspace() {
  const c = customer(),
    p = plan(),
    a = actions[p.action];
  return `<button class="back" data-action="nav" data-page="queue">← Back to queue</button><div class="customer-heading"><span class="avatar large ${c.tone}">${c.initials}</span><div><div class="eyebrow">${c.id} / SYNTHETIC CASE</div><h1>${c.name}</h1><p>${c.product} <span>·</span> America/Toronto <span>·</span> English</p></div><div class="customer-status">${pill(p.status, p.status === "Invalidated" ? "rose" : "green")}<small>Plan revision ${p.revision}</small></div></div><div class="customer-stats"><div><small>Past due · CAD</small><strong>${money(c.amount)}</strong></div><div><small>Days past due</small><strong>${c.dpd}<em> days</em></strong></div><div><small>Prior broken promises</small><strong>${c.breaks}<em> matured</em></strong></div><div><small>Recent contact attempts</small><strong>${c.attempts}<em> in 7 days</em></strong></div><div><small>Source</small><strong class="text-stat">Demo fixture</strong></div></div><div class="workspace-grid"><div class="left-column"><section class="panel situation"><div class="section-kicker">01 / UNDERSTAND</div><h2>${c.barrier}</h2><p>${a.reason}</p><blockquote>“${c.disclosure}”<cite>Illustrative disclosure • synthetic scenario</cite></blockquote><div class="evidence-row">${icon("info", 16)}${c.blocked ? "Contact authority unresolved. Outbound actions are blocked." : "Programme eligibility and terms require confirmation."}</div><div class="split-buttons">${button(icon("file", 16) + " View evidence", "evidence")}${button(icon("chart", 16) + " Compare patterns", "peers")}</div></section><section class="panel timeline-panel"><div class="panel-heading"><h2>Case timeline</h2><span class="subtle">September 2026</span></div><div class="timeline">${c.history.map(([date, title, type]) => `<div class="timeline-item"><span class="timeline-dot"></span><small>${date}</small><strong>${title}</strong><span class="source-tag">${type}</span></div>`).join("")}</div></section><div class="trust-note">${icon("shield", 20)}<p><strong>Evidence before certainty.</strong><br>Disclosures are signals to investigate. They are not verified financial facts.</p></div></div><section class="panel decision-panel"><div class="decision-header"><div><div class="section-kicker">02 / RESOLVE</div><h2>One connected plan.</h2><p>Action, channel and handler — considered together.</p></div><span class="spark-box">${icon("spark", 23)}</span></div><div class="decision-tabs" role="group" aria-label="Workspace view">${button("Resolution plan", "workspace-tab", tab === "plan" ? "tab selected" : "tab", 'data-tab="plan"')}${button(`Decision trace${p.events.length ? " · " + p.events.length : ""}`, "workspace-tab", tab === "trace" ? "tab selected" : "tab", 'data-tab="trace"')}</div>${
    tab === "trace"
      ? `<div class="trace-view"><h3>Every change leaves a record.</h3><p class="muted">Session-only demo audit trail. Revision ${p.revision}.</p>${p.events.length ? p.events.map((e, i) => `<div class="trace-entry"><span>0${i + 1}</span><p>${esc(e)}</p></div>`).join("") : '<div class="empty">No actions yet. Review and approve a plan to begin the trace.</div>'}${button("Export plan receipt", "export")}</div>`
      : p.status === "Invalidated"
        ? `<div class="invalidated"><span>${icon("shield", 36)}</span><h2>The situation changed.<br>The plan should, too.</h2><p>A full payment was simulated for this case. The previous plan is invalidated and cannot be dispatched.</p><div class="notice">Next step: reconcile the payment and confirm the account state. No new collection contact.</div>${button("Review reconciliation plan", "recompute", "primary")}</div>`
        : `<div class="plan-body"><div class="step-title"><span>1</span><div><small>NEXT BEST ACTION</small><h3>Address the underlying barrier</h3></div></div><div class="option-stack">${allowedActions(
            c,
          )
            .map(
              (key) =>
                `<button class="action-option ${p.action === key ? "chosen" : ""}" data-action="choose-action" data-key="${key}" ${p.status !== "Draft" ? "disabled" : ""} aria-pressed="${p.action === key}"><span class="radio"></span><span><strong>${actions[key].title}</strong><small>${actions[key].detail}</small></span>${p.action === key ? icon("check", 18) : ""}</button>`,
            )
            .join(
              "",
            )}</div><div class="connector"></div><div class="step-title"><span>2</span><div><small>CHANNEL OPTIMIZATION</small><h3>Reach them with purpose</h3></div></div><div class="channel-grid">${allowedChannels(
            p.action,
          )
            .map(
              (key) =>
                `<button class="channel-option ${p.channel === key ? "chosen" : ""}" data-action="choose-channel" data-key="${key}" ${p.status !== "Draft" ? "disabled" : ""} aria-pressed="${p.channel === key}">${icon(channels[key].icon, 22)}<strong>${channels[key].label}</strong><span>${channels[key].time}</span><small>${channels[key].note}</small></button>`,
            )
            .join(
              "",
            )}</div><div class="time-note">${icon("clock", 13)} Illustrative slot • customer-local time • validate before live use</div><div class="connector"></div><div class="step-title"><span>3</span><div><small>AGENT ROUTING</small><h3>${p.agent ? "Match the right expertise" : "Keep the journey simple"}</h3></div></div>${p.agent ? agentCard(p.agent) : `<div class="digital-card">${icon("check", 20)}<div><strong>No agent required for this step</strong><p>${p.channel === "none" ? "Monitor the existing commitment until its outcome matures." : "Send a simulated secure invitation. A support discussion may follow."}</p></div></div>`}<div class="plan-footnote">${icon("shield", 15)} ${p.action === "assess" ? "Assessment only. No programme terms or enrolment approved." : "Contact authority, current payment state and capacity rechecked in the demo."}</div></div><div class="decision-bottom"><div><small>COMPLETE PLAN</small><strong>${a.short}</strong></div>${p.status === "Draft" ? button("Review plan " + icon("arrow", 17), "review", "primary") : p.status === "Approved" ? button("Simulate dispatch " + icon("arrow", 17), "dispatch", "primary") : button("Open " + (p.agent ? "My work" : "outcome monitor") + " " + icon("arrow", 17), "nav", "primary", `data-page="${p.agent ? "work" : "outcomes"}"`)}</div>`
  }</section></div><div class="scenario-bar"><div>${icon("spark", 18)}<span><strong>Scenario sandbox</strong> Test what happens when new evidence arrives.</span></div>${button("Simulate verified full payment", "payment", "secondary", p.status === "Invalidated" ? "disabled" : "")}</div>`;
}
function agentCard(id) {
  const a = agents[id];
  return `<div class="agent-card"><span class="avatar agent">${a.initials}</span><div><strong>${a.name}</strong><small>${a.role}</small><p>${a.skills}</p></div><div class="capacity"><span class="green-text">${icon("check", 12)} Qualified</span><div class="meter"><i style="width:${(a.load / a.limit) * 100}%"></i></div><small>${a.load} / ${a.limit} fixture slots</small></div></div>`;
}
function work() {
  const list = Object.values(plans).filter(
    (p) =>
      p.agent && ["Dispatched", "In progress", "Monitoring"].includes(p.status),
  );
  return `${heading("THE AGENT DESK", "Good context. Better conversations.", "Accepted plans arrive with the evidence and guidance needed to help.")}<div class="notice">${icon("info", 18)} Demo role: agent. In production, roles and assignment access must come from authentication.</div><section class="work-list">${
    list.length
      ? list
          .map((p) => {
            const c = customers.find((c) => c.id === p.customerId);
            return `<article class="panel work-card"><div class="panel-heading"><div><div class="eyebrow">${c.id}</div><h2>${c.name}</h2></div>${pill(p.status, "green")}</div><h3>${actions[p.action].title}</h3><p>${actions[p.action].detail}</p>${agentCard(p.agent)}<div class="conversation-note"><small>CONVERSATION STARTER · ILLUSTRATIVE</small><p>“Let’s first make sure we understand the situation and the options available to you.”</p></div><div class="work-actions">${button("View context", "open", "secondary", `data-id="${c.id}"`)}${p.status === "Dispatched" ? button("Accept assignment", "accept", "primary", `data-id="${c.id}"`) : p.status === "In progress" ? button("Record interaction", "record", "primary", `data-id="${c.id}"`) : pill("Financial outcome pending", "amber")}</div></article>`;
          })
          .join("")
      : `<div class="panel empty-state">${icon("users", 40)}<h2>A clear desk, for now.</h2><p>Approve and simulate dispatch of a plan with an agent to see the assignment here.</p>${button("Explore the queue " + icon("arrow", 16), "nav", "primary", 'data-page="queue"')}</div>`
  }</section>`;
}
function outcomes() {
  const list = Object.values(plans).filter((p) => p.status !== "Draft");
  return `${heading("CLOSE THE LEARNING LOOP", "Track progress, honestly.", "Keep operational activity separate from a customer’s financial outcome.", button(icon("download", 16) + " Export session", "export-all"))}<section class="metrics three">${[
    [
      "Plans approved or progressed",
      list.filter((p) => p.status !== "Invalidated").length,
    ],
    [
      "Awaiting financial maturity",
      list.filter((p) =>
        ["Dispatched", "In progress", "Monitoring"].includes(p.status),
      ).length,
    ],
    [
      "Invalidated after new evidence",
      list.filter((p) => p.status === "Invalidated").length,
    ],
  ]
    .map(
      ([l, v]) =>
        `<article class="metric"><div>${l}</div><strong>${String(v).padStart(2, "0")}</strong><small>Current synthetic session</small></article>`,
    )
    .join(
      "",
    )}</section><section class="panel"><div class="panel-heading"><div><h2>Resolution tracker</h2><p>A sent message or completed call is not a recovered balance.</p></div>${pill("Session only", "green")}</div><div class="table-scroll"><table><thead><tr><th>Customer</th><th>Resolution step</th><th>Operational status</th><th>Financial outcome</th><th></th></tr></thead><tbody>${
    list
      .map((p) => {
        const c = customers.find((c) => c.id === p.customerId);
        return `<tr><td><strong>${c.name}</strong><small>${c.id}</small></td><td>${actions[p.action].short}<small>${channels[p.channel].label}</small></td><td>${pill(p.status, p.status === "Invalidated" ? "rose" : "green")}</td><td>${p.status === "Invalidated" ? "Payment simulated; reconcile" : "Pending / not yet measured"}<small>${p.outcome ? esc(p.outcome) : "No matured outcome claimed"}</small></td><td>${button(icon("arrow"), "open", "row-arrow", `data-id="${c.id}" aria-label="Open ${c.name}"`)}</td></tr>`;
      })
      .join("") ||
    '<tr><td colspan="5" class="empty">No plans reviewed yet. Start with the collection queue.</td></tr>'
  }</tbody></table></div></section><div class="trust-note">${icon("clock", 22)}<p><strong>Outcome maturity matters.</strong><br>Promise due dates, grace periods and payment posting must be resolved before labeling a promise kept or broken.</p></div>`;
}
let lastFocus = null;
function openDialog(title, body) {
  lastFocus = document.activeElement;
  const d = $("#drawer");
  d.innerHTML = `<div class="dialog-header"><div><div class="eyebrow">TRACE / DECISION WORKSPACE</div><h2 id="dialog-title">${title}</h2></div>${button(icon("close", 20), "close", "icon-button", 'aria-label="Close dialog"')}</div><div class="dialog-body">${body}</div>`;
  d.showModal();
}
function closeDialog() {
  $("#drawer").close();
  lastFocus?.focus();
}
function toast(t) {
  $("#toast").textContent = t;
  $("#toast").classList.add("visible");
  setTimeout(() => $("#toast").classList.remove("visible"), 3500);
}
function evidence() {
  const c = customer();
  openDialog(
    "The evidence behind the plan",
    `<div class="notice">Synthetic case evidence. These are illustrative values, not organizer dataset rows.</div>${c.history.map(([date, value, type]) => `<article class="evidence-item"><span class="source-tag">${type}</span><h3>${value}</h3><p>${date} 2026 · ${c.id}</p><small>Provenance: frontend/src/model.js — synthetic fixture</small></article>`).join("")}<article class="evidence-item"><h3>Still to confirm</h3><p>Current disposable income, programme eligibility, authoritative contact permissions and fresh payment state.</p></article><p class="muted">Historical association can inform a question. It does not establish the cause of this customer’s difficulty.</p>`,
  );
}
function peers() {
  openDialog(
    "Patterns worth looking closer at",
    `<div class="notice">These are measured dataset-level findings from our prior full-data analysis. They are not a matched peer cohort for this synthetic customer.</div><div class="eyebrow spaced">PROMISE CREATION CHANNEL</div><h3>Raw differences narrow after adjustment.</h3><p>Broken-promise rates for resolved promises, comparing web with call. Lower is better, but association is not treatment impact.</p><div class="chart-legend"><span><i class="legend-dot dark"></i>Web</span><span><i class="legend-dot light"></i>Call</span></div><div class="bar-chart" role="img" aria-label="Raw web broken promise rate 33.93 percent, call 43.49 percent. Adjusted web 34.99 percent, call 40.08 percent.">${[
      ["Raw rates", 33.932, 43.493],
      ["Adjusted comparison", 34.993, 40.08],
    ]
      .map(
        ([l, w, c]) =>
          `<div class="bar-group"><strong>${l}</strong><div><i style="width:${w * 1.7}%"></i><span>${w.toFixed(2)}%</span></div><div class="light"><i style="width:${c * 1.7}%"></i><span>${c.toFixed(2)}%</span></div></div>`,
      )
      .join(
        "",
      )}</div><div class="finding"><strong>−5.09 percentage points</strong><p>Adjusted web–call gap, compared with −9.56 points in raw rates.</p></div><div class="evidence-item"><h3>What was compared?</h3><p>Raw: 6,071 web and 172,161 call promises. Adjusted: 5,607 web and 138,995 call promises across 32 shared strata, standardized by product, DPD band, prior-break group and epoch; minimum 20 episodes per channel per stratum.</p><small>Promise-creation channel differs from outreach channel. Repeated episodes are not independent people; distinct-customer counts are not available in this aggregate. No causal claim or individualized recommendation.</small></div><div class="eyebrow spaced">A SECOND SIGNAL</div><h3>Previous breaks can hide stage differences.</h3><p>The raw gap for one prior broken promise versus none is +10.62 points. After adjustment, it reverses to −1.13 points. Avoid treating prior breaks alone as destiny.</p><p class="muted">Source: BUILD-05-Hidden-Patterns-and-Correlations.md, prior Colab analysis, business snapshot 28 Sep 2026. Customer-level similarity will require the backend’s pre-action matching and support counts.</p>`,
  );
}
function review() {
  const c = customer(),
    p = plan();
  openDialog(
    "Review the complete plan",
    `<div class="receipt-person"><span class="avatar ${c.tone}">${c.initials}</span><div><strong>${c.name}</strong><small>${c.id} · revision ${p.revision}</small></div>${pill("Simulation", "amber")}</div><dl class="receipt">${[
      ["Next step", actions[p.action].title],
      [
        "Delivery",
        channels[p.channel].label + " · " + channels[p.channel].time,
      ],
      ["Handler", p.agent ? agents[p.agent].name : "No agent required"],
      ["Terms", "No financial terms or enrolment authorized"],
      ["Basis", actions[p.action].reason],
    ]
      .map(([l, v]) => `<div><dt>${l}</dt><dd>${v}</dd></div>`)
      .join(
        "",
      )}</dl><div class="notice">Approval records this demo plan only. Live policy, consent, capacity and payment checks require the backend.</div><label class="confirmation"><input type="checkbox" id="review-confirm"> I have reviewed the complete plan and its missing evidence.</label><div class="dialog-actions">${button("Back to plan", "close")}${button("Approve demo plan " + icon("check", 16), "approve", "primary", 'id="approve-button" disabled')}</div>`,
  );
}
function record() {
  openDialog(
    "Record the interaction",
    `<p>Capture what happened during the interaction. Financial outcomes remain pending.</p><label class="field">Interaction outcome<select id="outcome"><option>Customer requested more information</option><option>Follow-up agreed; no payment commitment</option><option>Payment commitment proposed; needs confirmation</option><option>Unable to reach customer</option></select></label><label class="field">Agent note<textarea id="outcome-note" rows="4" maxlength="1000" placeholder="Optional context for the next colleague"></textarea></label><div class="notice">Session-only demo record. A promise’s financial outcome is measured after its due date and grace period.</div><div class="dialog-actions">${button("Cancel", "close")}${button("Save interaction", "save-outcome", "primary")}</div>`,
  );
}
function download(data, name) {
  const url = URL.createObjectURL(
    new Blob(
      [
        JSON.stringify(
          { demo: true, synthetic: true, businessAsOf: "2026-09-28", ...data },
          null,
          2,
        ),
      ],
      { type: "application/json" },
    ),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function bindFixture() {
document.addEventListener("click", (e) => {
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
      selected = el.dataset.id;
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
    if (act === "choose-action") {
      plans[selected] = changePlan(
        customer(),
        plan(),
        el.dataset.key,
        actions[el.dataset.key].channel,
      );
      render();
    }
    if (act === "choose-channel") {
      plans[selected] = changePlan(
        customer(),
        plan(),
        plan().action,
        el.dataset.key,
      );
      render();
    }
    if (act === "evidence") evidence();
    if (act === "peers") peers();
    if (act === "review") review();
    if (act === "close") closeDialog();
    if (act === "approve") {
      if (!$("#review-confirm")?.checked) return;
      plans[selected] = transition(plan(), "approve");
      closeDialog();
      render();
      toast("Complete plan approved in this demo.");
    }
    if (act === "dispatch") {
      plans[selected] = transition(plan(), "dispatch");
      render();
      toast("Simulated dispatch recorded. No real contact sent.");
    }
    if (act === "accept") {
      selected = el.dataset.id;
      plans[selected] = transition(plan(), "accept");
      render();
      toast("Demo assignment accepted.");
    }
    if (act === "record") {
      selected = el.dataset.id;
      record();
    }
    if (act === "save-outcome") {
      plans[selected] = {
        ...transition(plan(), "outcome"),
        outcome: $("#outcome").value,
        note: $("#outcome-note").value,
      };
      closeDialog();
      render();
      toast("Interaction saved. Financial outcome remains pending.");
    }
    if (act === "payment") {
      plans[selected] = transition(plan(), "payment");
      render();
      toast("New payment evidence invalidated the previous plan.");
    }
    if (act === "recompute") {
      const c = customer();
      plans[selected] = {
        ...createPlan({ ...c, action: "reconcile", paymentReview: true }),
        revision: plan().revision + 1,
        events: [
          ...plan().events,
          "Recomputed an internal payment reconciliation plan. No outbound contact.",
        ],
      };
      c.action = "reconcile";
      c.paymentReview = true;
      render();
    }
    if (act === "export") download({ plan: plan() }, `${selected}-plan.json`);
    if (act === "export-all")
      download({ plans: Object.values(plans) }, "trace-demo-session.json");
    if (act === "reset")
      openDialog(
        "Reset this demo session?",
        `<p>This clears all simulated approvals, assignments and interaction notes. Download a receipt first if you need it.</p><div class="dialog-actions">${button("Keep session", "close")}${button("Reset demo", "confirm-reset", "primary")}</div>`,
      );
    if (act === "confirm-reset") location.reload();
    if (act === "about")
      openDialog(
        "A clearer path forward.",
        `<p>Trace connects next best action, channel optimization and agent routing in one collections workspace.</p><div class="notice">All customer cases, agents and capacities are fictional UI fixtures. Only the explicitly labeled aggregate research panel uses measured findings from the earlier dataset analysis.</div><p>No backend connection, real contact, payment action or persistent personal data storage is enabled. Refreshing resets this session.</p>`,
      );
  } catch (error) {
    toast(error.message);
  }
});
document.addEventListener("input", (e) => {
  if (e.target.id === "search") {
    const pos = e.target.selectionStart;
    search = e.target.value;
    render();
    $("#search").focus();
    $("#search").setSelectionRange(pos, pos);
  }
});
document.addEventListener("change", (e) => {
  if (e.target.id === "review-confirm")
    $("#approve-button").disabled = !e.target.checked;
});
$("#drawer").addEventListener("click", (e) => {
  if (e.target === $("#drawer")) {
    const r = e.target.getBoundingClientRect();
    if (
      e.clientX < r.left ||
      e.clientX > r.right ||
      e.clientY < r.top ||
      e.clientY > r.bottom
    )
      closeDialog();
  }
});
render();
}

startLive().then((live) => {
  if (!live) bindFixture();
});
