# Combining next best action, contact, and routing

One work item per open case. Next best action, the contact, and the agent are three slots in that item. A new fact rebuilds from the earliest slot it touches, and every later slot is written again. The collector sees one new sentence.

**As-of:** 2026-09-28.  
**Reads:** the published Layer 1 release only. A mismatched release id is rejected.  
**Scheduling:** while `contact_scheduling_enabled` is false, the item may be shown and must not be placed on a dialer.

---

## 1. The item

```text
action    what the collector does next
contact   channel, endpoint, local hour, attempt n of the cap
route     this agent, a named queue, or nobody
branches  the next item for each outcome that changes the work
```

The plate shows them as one sentence and four lines.

> **Offer the 3-month plan, then call the primary phone at 18:00. This file is yours.**

| Line | Slot |
|---|---|
| Do this | `action` |
| Reach them | `contact` |
| You | `route` |
| If this happens | `branches` |

`why` and `rules` sit under the lines. They explain the item. They are not a second item.

Accept stores the whole item. Override changes one slot, requires a reason, and rebuilds every slot after it. An override with no reason stores nothing.

---

## 2. The combination rule

Fill in this order. A later slot cannot undo an earlier one.

1. **Gate.** Cease-contact, deceased, bankruptcy, or consumer proposal. `action` is hold. `contact` is empty. `route` is the insolvency queue, or nobody. `branches` is empty. National DNCL and marketing consent do not take this path.
2. **Action.** The legal next step, first match:
   - Eligible hardship offer. Late payroll on the customer row is enough evidence for `HP-LOAN-RED3`. A missing note does not block the offer.
   - One collections contact, when calls remain under the cap.
   - Wait, when broken promises are three or more and the programme has already refused. The sentence is **Wait. Do not call. No agent today.**
   - Hold, when a cited payment incident is the reason.
3. **Contact.** Channel and hour for that action. A call uses the evening hour that September outbound right-party contact ranks first. Recompute that table with the Layer 2 outbound-call rules before the card names the hour. 18:00 at 62.1% is the check. The cap is the number quoted from `POL-COLL-001` §5.2, read as 3. On this as-of date, `attempts_7d` (`[2026-09-22, 2026-09-29)`) is that count. System and inbound rows are not attempts. At the cap, the contact stops being a call and becomes email when email is allowed.
4. **Route.** An agent on shift at that hour, with the language, the capacity, and the certification the action needs. A vulnerability flag is a certification requirement. It does not change the action, and the type is not printed. A hold, a wait, or an email has no collector. Nobody matching means a named queue. An hour with no shift reverts to the last staffed legal hour, and the card says the requested hour is unstaffed.
5. **Branches.** The next full item for each outcome below. Each branch has already been through steps 1–4.

| Outcome | Rebuild from | What the next item does |
|---|---|---|
| No answer, attempts remain | Contact | Same action. Next allowed hour. Same agent if that shift still covers it. |
| No answer at the cap | Contact | Action stays a reminder. Channel becomes email. Route clears. |
| Hours cut, or another hardship | Action | Stay on the offer. Transfer only if this agent cannot offer the programme. |
| Proposal, bankruptcy, or cease | Gate | Hold. Empty contact. Insolvency queue. No other channel. |
| Customer asks for another channel | Contact | Finish the current sentence. New channel. Same action. No new promise. |
| Wrong person, or a refused call | Contact | No further attempt today. Next batch picks the next legal channel. |
| Agent off shift, or missing the certification | Route | Action and contact stay. Queue, or the next agent who can deliver them. |
| Collector moves the hour to one nobody works | Contact | Hour reverts to the last staffed legal hour. |

That table is the whole combination. Contact switching is a rebuild from the contact slot. A new action rebuilds contact and route. A new stop rebuilds all three.

---

## 3. How the system behaves

Each file is in one of four states.

| State | What is true | What the collector sees |
|---|---|---|
| Empty | No legal item, or the stored item failed the gate | Nothing to dial. A hold, if a stop is already true. |
| Composed | Steps 1–5 have written an item. It has not been accepted. | The sentence. Accept and Override. |
| Accepted | The four lines, the release id, and the policy version are stored. | The same sentence. The reach line is the one they work. |
| Replaced | A fact hit the table in section 2. A new item is composed. | The new sentence, before the next line about payment. |

| Moment | From | To | Behavior |
|---|---|---|---|
| Morning batch | Empty or Accepted | Composed | One item per workable file. Files already at the cap are composed as email or wait, not as calls. |
| File opened | Composed or Accepted | same | Show the stored item when it still passes the gate. A stop or a posted payment that arrived overnight sends it to Replaced first. |
| Accept | Composed | Accepted | One stored item. Accept again does not create a second dispatch row. |
| Override with a reason | Composed or Accepted | Composed | Rebuild from the slot they changed, through the slots after it. |
| Override with no reason | any | same | No write. |
| Disclosure on the call | Accepted | Replaced | Rebuild from the earliest slot that fact touches. The plate swaps immediately. |
| Outcome logged | Accepted | Replaced or Empty | The matching branch becomes the next Composed item. |
| Dialer capacity drops | Composed | Composed | Action stays. The list shrinks to live capacity. Each remaining file keeps a full item. |
| Scheduling flag is false | Composed | Composed | The sentence is marked not for the dialer. Accept stores the item and does not create a dialer row. |

Two rooms opened on the same file read the same stored item. Layer 2 may quote it. Layer 2 does not accept, override, or replace it.

---

## 4. Ryan Mitchell, through the states

Illustrative file. Payroll 9 days late. Two promises broken in 90 days. One outbound call already used in the cap window. No stop flags. Two breaks is not the wait rule.

**Composed, morning**

| Line | Text |
|---|---|
| Instruction | Offer the 3-month plan, then call the primary phone at 18:00. This file is yours. |
| Do this | Acknowledge the late payroll. Offer 50% for 3 months before asking for the full amount. |
| Reach them | Primary phone · 18:00 local · attempt 2 of 3. |
| You | Evening shift. You can offer the plan. Stay. |
| If no answer | Same offer. Next evening hour. Same agent if still on that shift. |
| If a proposal was filed | Hold. Leave the file. Insolvency queue. |
| Why | Late payroll. Two recent breaks. 18:00 is the measured top hour. |
| Policy | `POL-COLL-004` v4.2 · `HP-LOAN-RED3` 2026.1 |

**Accepted.** He dials at 18:00. The phone rings out. Rebuild from contact.

**Replaced**

> **Same plan. Call the primary phone at the next evening hour. Still yours.**

Attempt 3 of 3. Do this has not changed.

On that call Ryan says a consumer proposal was filed. Rebuild from the gate.

**Replaced**

> **Hold. Do not call, email, or text. Insolvency queue owns the file.**

Contact is empty. You is no longer this collector.

A different file with three or more broken promises, and no eligible programme, is composed as **Wait. Do not call. No agent today.** Its one branch is an inbound call: open the plan, and do not start a dial sequence.

---

## 5. How the item improves

Every replace stores the previous item, the slot that was rebuilt, and the reason: rule, disclosure, outcome, or override. `test_cell` is stored on accept and is not printed. It cannot be overridden.

Once a week, count rebuilds by slot. Edit the rule for the slot that moves most often. Do that before any ranker.

| What keeps happening | Slot to edit | What stays |
|---|---|---|
| Collectors move the hour | Contact. The measured hour order. | The calling-hours rule and the cap |
| Collectors change offer to a full-payment chase | Action. Check it against the break table: 40.1%, 50.7%, 59.8%, 69.3% after 0, 1, 2, and 3+ prior breaks. | The gate |
| You is a queue on most calls | Route. Roster and shift cover. | Who may take a certified file |
| The cap branch fires all week | Contact. Channel after the last call. | The cap itself |
| A disclosure arrives after the payment ask | The plate swaps late. Fix the moment of replace. | The hold sentence |

A ranker may later choose among actions the gate and section 2 already allow, and only inside a stored test cell. It cannot write a phone number onto a hold, add a fourth call, or print a score.

---

## 6. Build order

| Step | Change | Behavior that proves it |
|---|---|---|
| 1 | Add `do`, `reach`, `you`, and `branches` to `TRACE.decision`. Every decision plate reads them. | Two rooms show the same four lines for the fixture. |
| 2 | Compose from the gate forward. | A proposal flag is a hold with an empty reach line. Attempt 3 of 3 is not a fourth call. |
| 3 | Action, then contact, then route. | Two breaks and late payroll compose the offer and the call. Three breaks and no eligible programme compose the wait. A vulnerability flag changes You only. |
| 4 | The outcome table in section 2. A disclosure control runs the replace. | “Proposal filed” swaps the sentence before any payment line. “No answer” keeps the action and moves the hour. |
| 5 | Accept and override. | A second accept does not create a second row. A blank reason leaves the item. An unstaffed 09:00 keeps 18:00 and says so. |
| 6 | Store the slot and the reason on every replace. | A week of fixture events can be counted by slot. |

---

## 7. Done when

1. A file has one sentence, one reach line, one assignment, and the if-list.
2. A no-answer rebuilds contact and route and leaves the action.
3. A proposal rebuilds all three into a hold with an empty reach line.
4. Three or more breaks, with the programme refused, compose a wait with no agent.
5. Vulnerability changes You and leaves Do this.
6. Override does nothing without a reason. An unstaffed hour reverts.
7. Two rooms show the same item. The item cites the policy id and version.
8. The card shows no score, no protected attribute, and no experiment arm.

---

## 8. What this plan does not do

- It does not schedule a contact while `contact_scheduling_enabled` is false.
- It does not treat National DNCL as a collections stop.
- It does not show three recommendations and ask the collector to pick.
- It does not let a later slot restore a call the gate or the cap removed.
- It does not train on overrides. The weekly count edits the slot’s rule first.
