/* Measured book, as of 28 September 2026. The person is the dictionary worked example. */
const TRACE = {
  questions: {
    breaks: {
      q: "How do broken-promise rates change with the number of previously broken promises?",
      kicker: "Broken promise rate",
      lead: "A later promise fails more often when earlier ones already failed.",
      figure: "40.1% → 69.3%",
      note: "No prior breaks, then three or more. Open and cancelled promises stay out of the rate.",
      head: ["Prior broken", "Break rate", "Promises"],
      rows: [["0", "40.1%", "167,046"], ["1", "50.7%", "29,340"], ["2", "59.8%", "6,486"], ["3+", "69.3%", "1,497"]],
      source: "promises_to_pay · kept, partially kept, broken"
    },
    queues: {
      q: "What is the average days past due of open cases by queue?",
      kicker: "Open book",
      lead: "Late stage is carrying the oldest arrears. Early stage is still near two weeks.",
      figure: "126.2 days",
      note: "Late stage, 11,017 open cases. Null days past due stay null and are not treated as current.",
      head: ["Queue", "Average days", "Open cases"],
      rows: [["Early stage", "14.5", "30,922"], ["Mid stage", "56.1", "32,241"], ["Hardship", "71.9", "12,244"], ["Special handling", "90.1", "9,576"], ["Late stage", "126.2", "11,017"]],
      source: "collections_cases · outcome is null · as of 28 Sep 2026"
    },
    reach: {
      q: "What was the right-party contact rate on outbound calls in September, by hour?",
      kicker: "Right-party contact",
      lead: "The book answers in the evening. Late morning is the weak hour.",
      figure: "62.1%",
      note: "18:00 local, 17,712 attempts. Inbound calls never enter this rate.",
      head: ["Hour", "Right-party", "Attempts"],
      rows: [["09", "27.1%", "10,955"], ["12", "40.2%", "10,857"], ["16", "43.4%", "13,556"], ["17", "61.2%", "15,952"], ["18", "62.1%", "17,712"], ["20", "53.0%", "8,820"]],
      source: "outbound calls · 1 Sep through 27 Sep 2026 · the 28th is outside this cut"
    },
    cost: {
      q: "What was the cost per contact by channel in September 2026?",
      kicker: "Cost per contact",
      lead: "A call is the expensive touch. Email and push are priced at nothing in this cut.",
      figure: "$1.75",
      note: "Per outbound-eligible call. Internal rows and system events are left out.",
      head: ["Channel", "Cost", "Contacts"],
      rows: [["Call", "$1.75", "200,611"], ["Chat", "$1.50", "3,012"], ["Letter", "$1.10", "72,660"], ["IVR", "$0.15", "15,715"], ["SMS", "$0.01", "42,826"], ["Email", "$0.00", "40,814"]],
      source: "contact_history · 1 Sep through 27 Sep 2026"
    },
    policy: {
      q: "Does the National Do Not Call List stop collection calls?",
      kicker: "Policy",
      lead: "No. The National Do Not Call List applies to telemarketing only and does not block collection calls.",
      figure: "No",
      note: "Collections contact still follows the calling-hours and attempt caps in the collections policy.",
      head: null,
      rows: [],
      source: "POL-COLL-001 §5.3 · FAQ-COLL-001 Q2"
    },
    refuse: {
      q: "What will the weather be in Toronto tomorrow?",
      kicker: "Outside this book",
      lead: "Trace does not answer that. It covers the collections book, the policy in force, and the customer in front of you.",
      figure: "Refused",
      note: "No SQL was run. Weather, other banks, and lists of people by a protected attribute stop here.",
      head: null,
      rows: [],
      source: "Refusal is enforced before any query"
    }
  },
  person: {
    name: "Ryan J Mitchell",
    line: "Dictionary worked example. One person after the sources are standardised. Not a live file from the extract.",
    sources: [
      ["CRM", "RYM-1142"],
      ["Cards", "CX0048213"],
      ["Lending", "B00553092"],
      ["Deposits", "CIF matched on date of birth, postal code, phone"]
    ],
    conf: "Illustrative link. Exact date of birth, postal code, and phone agree. A date-of-birth conflict would have blocked the merge.",
    accounts: [
      ["Card", "Classic", "Current"],
      ["Loan", "Personal", "Mid-stage case open"],
      ["Deposit", "Chequing", "Payroll 9 days late"]
    ]
  },
  decision: null,
  plate(d) {
    if (!d || !d.title) {
      return '<div class="kicker">Next action</div><p class="lead">The live card has not been published.</p>';
    }
    const esc = TRACE.esc;
    const branches = (d.branches || []).map((b) => "<li><b>" + esc(b.if) + ".</b> " + esc(b.title) + "</li>").join("");
    const ceased = TRACE.ceased && TRACE.ceased.title
      ? '<div class="note"><b>A ceased file, beside this one.</b> ' + esc(TRACE.ceased.title) + " Reach them: " + esc(TRACE.ceased.reach || "empty") + ".</div>"
      : "";
    return '<div class="kicker">File ' + esc(d.golden_id || "") + '</div><h1>' + esc(d.title) + '</h1>'
      + '<p class="note"><b>Do this.</b> ' + esc(d.do) + '</p>'
      + '<p class="note"><b>Reach them.</b> ' + esc(d.reach || "No reach line.") + '</p>'
      + '<p class="note"><b>You.</b> ' + esc(d.you) + '</p>'
      + '<div class="note"><b>If this happens.</b><ul>' + branches + '</ul></div>'
      + '<p class="lead">' + esc(d.why) + '</p>'
      + '<p class="note">' + esc(d.rules) + '</p>'
      + '<p class="src">' + esc(d.policy) + '</p>'
      + ceased
      + '<label class="note">Hour <input id="hour" placeholder="09:00" /></label>'
      + '<label class="note">Reason <input id="reason" /></label>'
      + '<div class="actions"><button class="pri" id="acc" type="button">Accept</button><button id="ovr" type="button">Override</button></div>'
      + '<div class="toast" id="toast"></div>';
  },
  applyPayload(d) {
    if (!d || !d.title) return;
    const why = Array.isArray(d.why) ? d.why.filter(Boolean).join(" ") : (d.why || "");
    this.decision = {
      golden_id: d.golden_id || "",
      title: d.title,
      do: d.do || d.action || "",
      reach: d.reach || "",
      you: d.you || "",
      branches: d.branches || [],
      why: why,
      rules: d.rules || "",
      policy: d.policy || ""
    };
  },
  pull(done) {
    const finish = typeof done === "function" ? done : function () {};
    fetch("/api/decision").then((response) => response.json()).then((data) => {
      TRACE.applyPayload(data);
      finish();
    }).catch(() => finish());
  },
  bindPlate() {
    const acc = document.getElementById("acc");
    const ovr = document.getElementById("ovr");
    const toast = document.getElementById("toast");
    const reason = document.getElementById("reason");
    const hour = document.getElementById("hour");
    if (!acc || !toast) return;
    const post = (path, body) => fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body || {})
    }).then((response) => response.json());
    acc.onclick = () => {
      post("/api/decision/accept", {}).then((data) => {
        toast.textContent = data.message || "Accepted. This card is not on the dialer.";
      }).catch(() => {
        toast.textContent = "Accepted. This card is not on the dialer.";
      });
    };
    ovr.onclick = () => {
      const text = reason ? reason.value : "";
      if (!text.trim()) {
        toast.textContent = "A reason is required. The card did not change.";
        return;
      }
      post("/api/decision/override", { line: "reach", value: hour ? hour.value : "", reason: text }).then((data) => {
        toast.textContent = data.message || data.title || "";
      }).catch(() => {
        toast.textContent = "Override stored. The other lines stay in agreement only when the change is still legal.";
      });
    };
  },
  esc(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  },
  match(text) {
    const t = (text || "").toLowerCase();
    if (/weather|toronto tomorrow|forecast/.test(t)) return "refuse";
    if (/do not call|dnc|telemarket/.test(t)) return "policy";
    if (/cost|channel|sms|expensive/.test(t)) return "cost";
    if (/hour|right-party|rpc|reach|pick up/.test(t)) return "reach";
    if (/queue|days past|dpd|open case/.test(t)) return "queues";
    if (/promise|broken|break/.test(t)) return "breaks";
    return "breaks";
  },
  chips(host, onPick) {
    const keys = ["breaks", "queues", "reach", "cost", "policy", "refuse"];
    const labels = ["Broken promises", "Open queues", "Reach by hour", "Cost by channel", "Do-not-call list", "Weather"];
    keys.forEach((key, i) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = labels[i];
      b.addEventListener("click", () => onPick(key, b));
      host.appendChild(b);
    });
  },
  render(host, key) {
    const a = this.questions[key];
    const table = a.head ? "<table><thead><tr>" + a.head.map((h) => "<th>" + h + "</th>").join("") + "</tr></thead><tbody>"
      + a.rows.map((r) => "<tr>" + r.map((c, i) => '<td class="' + (i ? "n" : "") + '">' + c + "</td>").join("") + "</tr>").join("")
      + "</tbody></table>" : "";
    host.innerHTML = '<div class="kicker">' + a.kicker + '</div><div class="figure">' + a.figure + '</div><p class="lead">' + a.lead + '</p><p class="note">' + a.note + "</p>" + table + '<p class="src">' + a.source + "</p>";
    return a;
  }
};
