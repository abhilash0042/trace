import test from "node:test";
import assert from "node:assert/strict";
import {
  customers,
  createPlan,
  changePlan,
  transition,
  allowedActions,
} from "../src/model.js";
test("choosing digital delivery removes human assignment and invalidates prior draft revision", () => {
  const c = customers[0],
    p = createPlan(c),
    next = changePlan(c, p, "assess", "email");
  assert.equal(next.agent, null);
  assert.equal(next.revision, 2);
  assert.equal(next.status, "Draft");
  assert.equal(next.events.length, 1);
});
test("unresolved authority prevents outbound plans", () => {
  const c = customers[3];
  assert.deepEqual(allowedActions(c), ["hold"]);
  assert.throws(() => createPlan(c, "assess", "call"));
  assert.throws(() => createPlan(c, "hold", "email"));
  assert.equal(createPlan(c).channel, "internal");
});
test("dispatch requires approval and immutable reviewed choices", () => {
  const c = customers[0],
    p = createPlan(c);
  assert.throws(() => transition(p, "dispatch"));
  const approved = transition(p, "approve");
  assert.throws(() => changePlan(c, approved, "assess", "email"));
  assert.equal(transition(approved, "dispatch").status, "Dispatched");
});
test("payment arriving after approval blocks stale dispatch", () => {
  const p = transition(
    transition(createPlan(customers[0]), "approve"),
    "payment",
  );
  assert.equal(p.status, "Invalidated");
  assert.throws(() => transition(p, "dispatch"));
  assert.match(p.events.at(-1), /capacity released/);
});
test("completed interaction does not create a matured financial outcome", () => {
  const p = ["approve", "dispatch", "accept", "outcome"].reduce(
    transition,
    createPlan(customers[0]),
  );
  assert.equal(p.status, "Monitoring");
  assert.equal(p.outcome, null);
});
test("existing commitment defaults to no contact and no agent", () => {
  const p = createPlan(customers[2]);
  assert.equal(p.channel, "none");
  assert.equal(p.agent, null);
});
test("payment reconciliation preserves outbound hold", () => {
  const c = { ...customers[3], paymentReview: true };
  const p = createPlan(c, "reconcile", "internal");
  assert.equal(c.blocked, true);
  assert.equal(p.channel, "internal");
  assert.throws(() => createPlan(c, "arrange", "call"));
});
