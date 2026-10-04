// All people, balances, histories and capacities below are synthetic UI fixtures.
// They are not extracted customer records or model outputs.
export const customers = [
  {
    id: "DEMO-1042",
    name: "Alex Morgan",
    initials: "AM",
    product: "Credit card",
    amount: 2480,
    dpd: 42,
    barrier: "Income timing mismatch",
    tag: "Assistance assessment",
    breaks: 2,
    attempts: 2,
    preference: "Phone",
    status: "Needs review",
    tone: "amber",
    action: "assess",
    disclosure:
      "My payroll date has moved. I need to understand what options I have.",
    history: [
      ["Sep 26", "Customer described a payroll delay", "Customer disclosure"],
      ["Sep 20", "Second promise closed as broken", "Source record"],
      ["Sep 12", "Promise created for CAD 620", "Source record"],
    ],
    income: [2200, 2250, 2180, 2300, 2210, 1150],
  },
  {
    id: "DEMO-1086",
    name: "Jordan Lee",
    initials: "JL",
    product: "Personal loan",
    amount: 1160,
    dpd: 24,
    barrier: "Payment posting dispute",
    tag: "Reconciliation",
    breaks: 0,
    attempts: 1,
    preference: "Email",
    status: "Needs review",
    tone: "blue",
    action: "reconcile",
    disclosure: "I made the payment last week, but my balance has not changed.",
    history: [
      ["Sep 27", "Payment posting dispute reported", "Customer disclosure"],
      ["Sep 25", "Transfer reference supplied", "Needs confirmation"],
      ["Sep 18", "First outbound attempt recorded", "Source record"],
    ],
    income: [3100, 3150, 3090, 3200, 3180, 3100],
  },
  {
    id: "DEMO-1123",
    name: "Sam Rivera",
    initials: "SR",
    product: "Auto loan",
    amount: 780,
    dpd: 18,
    barrier: "Active payment commitment",
    tag: "Commitment monitoring",
    breaks: 0,
    attempts: 1,
    preference: "SMS",
    status: "Needs review",
    tone: "green",
    action: "wait",
    disclosure: "I can make the agreed payment on September 30.",
    history: [
      ["Sep 26", "Promise due Sep 30 remains open", "Source record"],
      ["Sep 24", "Payment date agreed", "Customer disclosure"],
      ["Sep 17", "Payment received: CAD 390", "Source record"],
    ],
    income: [2700, 2650, 2750, 2700, 2680, 2700],
  },
  {
    id: "DEMO-1198",
    name: "Taylor Chen",
    initials: "TC",
    product: "Line of credit",
    amount: 3640,
    dpd: 67,
    barrier: "Income evidence missing",
    tag: "Evidence review",
    breaks: 3,
    attempts: 3,
    preference: "Email",
    status: "On hold",
    tone: "rose",
    action: "hold",
    blocked: true,
    disclosure: "Current income and contact authority need confirmation.",
    history: [
      ["Sep 28", "Contact authority unresolved", "Needs confirmation"],
      ["Sep 22", "Income document requested", "Source record"],
      ["Sep 19", "Third promise closed as broken", "Source record"],
    ],
    income: [null, null, null, null, null, null],
  },
];
export const actions = {
  assess: {
    title: "Assess temporary payment support",
    short: "Payment support assessment",
    detail:
      "Confirm current income and programme eligibility before proposing terms.",
    channel: "call",
    agent: "maya",
    approval: "Supervisor review",
    reason:
      "A reported payroll delay and two broken promises suggest checking affordability before another payment request.",
  },
  arrange: {
    title: "Discuss a feasible payment date",
    short: "Payment-date discussion",
    detail:
      "Confirm expected funds and negotiate a date the customer can sustain.",
    channel: "call",
    agent: "leo",
    approval: "Supervisor review",
    reason:
      "A confirmed funds date can guide a realistic commitment. The amount and date still need customer agreement.",
  },
  reconcile: {
    title: "Investigate the payment posting",
    short: "Payment reconciliation",
    detail:
      "Verify the payment reference and ledger before any new collection request.",
    channel: "internal",
    agent: "nina",
    approval: "Supervisor review",
    reason:
      "Resolve the reported payment discrepancy before proposing repayment.",
  },
  wait: {
    title: "Respect the existing commitment",
    short: "Monitor commitment",
    detail:
      "Wait for the agreed due date and posting grace period before reassessment.",
    channel: "none",
    agent: null,
    approval: "Supervisor review",
    reason:
      "An open commitment is not a broken promise. Avoid unnecessary contact while the outcome is pending.",
  },
  hold: {
    title: "Hold for evidence review",
    short: "Evidence review",
    detail:
      "Resolve missing contact authority and financial evidence before outreach.",
    channel: "internal",
    agent: "nina",
    approval: "Supervisor review",
    reason:
      "Critical evidence is missing. An internal review can proceed while outbound contact remains blocked.",
  },
};
export const agents = {
  maya: {
    name: "Maya Patel",
    initials: "MP",
    role: "Financial assistance",
    skills: "Support assessment · Card servicing",
    load: 6,
    limit: 8,
  },
  leo: {
    name: "Leo Martin",
    initials: "LM",
    role: "Collections servicing",
    skills: "Payment arrangements · Card servicing",
    load: 8,
    limit: 10,
  },
  nina: {
    name: "Nina Brooks",
    initials: "NB",
    role: "Account resolution",
    skills: "Payment investigation · Evidence review",
    load: 4,
    limit: 6,
  },
};
export const channels = {
  call: {
    label: "Phone call",
    time: "18:00–18:30",
    note: "Customer preference · discussion required",
    icon: "phone",
  },
  email: {
    label: "Secure email",
    time: "17:00–17:30",
    note: "Invite a support discussion; no programme enrolment",
    icon: "mail",
  },
  internal: {
    label: "Internal review",
    time: "Next available slot",
    note: "No outbound customer contact",
    icon: "shield",
  },
  none: {
    label: "No new contact",
    time: "Reassess after due date",
    note: "Existing commitment respected",
    icon: "clock",
  },
};
export function allowedActions(c) {
  return c.paymentReview
    ? ["reconcile", "hold"]
    : c.blocked
      ? ["hold"]
      : c.action === "reconcile"
        ? ["reconcile", "hold"]
        : c.action === "wait"
          ? ["wait", "arrange"]
          : ["assess", "arrange", "hold"];
}
export function allowedChannels(action) {
  return ["assess", "arrange"].includes(action)
    ? ["call", "email"]
    : [actions[action].channel];
}
export function createPlan(
  c,
  action = c.action,
  channel = actions[action].channel,
) {
  if (
    !allowedActions(c).includes(action) ||
    !allowedChannels(action).includes(channel)
  )
    throw new Error("Ineligible plan combination");
  return {
    customerId: c.id,
    action,
    channel,
    agent:
      channel === "email" || channel === "none" ? null : actions[action].agent,
    status: "Draft",
    revision: 1,
    events: [],
    outcome: null,
  };
}
export function changePlan(c, p, action, channel) {
  if (p.status !== "Draft" && p.status !== "Invalidated")
    throw new Error("Only draft plans can change");
  return {
    ...createPlan(c, action, channel),
    revision: p.revision + 1,
    events: [
      ...p.events,
      `Plan changed to ${actions[action].short} via ${channels[channel].label}. Entire combination recomputed.`,
    ],
  };
}
export function transition(p, event) {
  const rules = {
    approve: ["Draft", "Approved"],
    dispatch: ["Approved", "Dispatched"],
    accept: ["Dispatched", "In progress"],
    outcome: ["In progress", "Monitoring"],
  };
  if (event === "payment")
    return {
      ...p,
      status: "Invalidated",
      revision: p.revision + 1,
      events: [
        ...p.events,
        "Verified full payment simulated. Previous plan invalidated; reserved capacity released.",
      ],
    };
  const rule = rules[event];
  if (!rule || p.status !== rule[0])
    throw new Error("Invalid workflow transition");
  return {
    ...p,
    status: rule[1],
    events: [
      ...p.events,
      {
        approve: "Complete plan approved. Demo checks passed.",
        dispatch: "Simulated dispatch recorded. No real contact sent.",
        accept: "Assignment accepted.",
        outcome: "Interaction recorded; financial outcome pending maturity.",
      }[event],
    ],
  };
}
