# Layer 3 and Layer 4 implementation plan

One instruction for the collector. The sentence names the action, the channel and local time, and who does it. Under it sit four lines: Do this, Reach them, You, and If this happens. Next best action, channel choice, and agent routing are those slots. They are not three screens, and the collector is not asked to pick among three recommendations.

Feature engineering fills the facts under the sentence. It does not add a second instruction.

**As-of:** 2026-09-28. Today's clock does not move the customer snapshot.  
**Release Layer 3 and Layer 4 read:** `out/CURRENT.json` → `out/layer1-asof-2026-09-28-r2/`.  
**Raw files they may still read:** `maple_data/maple_collections_release/`.  
**Engine for this build:** DuckDB and Python on this PC. The same feature function is called for a saved vector and for the live recommendation.  
**Dispatch:** simulated. No SMS, call, enrolment, balance change, or payment leaves the machine.  
**Dialer:** while `contact_scheduling_enabled` is false, the card may be shown and must not be placed on a dialer.

The workbench picture has six rooms. This plan builds the decision plate those rooms already share.

| Room on the picture | What this plan builds |
|---|---|
| Next best action | The sentence and the Do this line |
| Channel optimisation | The Reach them line on that same sentence |
| Agent routing | The You line on that same sentence |
| Agent assist | Later. It reads this sentence. It does not write another one |
| Post-call summary | Later. It reads transcript evidence. It is not a decision feature |
| QA automation | Later. QA scores stay out of the sentence |

---

## The instruction

Every open case the collector is about to touch has one sentence:

> **[Action] · [channel] at [local time] · [who]**

Under the sentence, four lines. No scores. No second recommendation.

| Line | What the collector uses it for | Slot |
|---|---|---|
| Do this | The next sentence and the offer, if there is one | Action |
| Reach them | Channel, number or address, local hour, attempt n of the policy cap | Contact |
| You | Stay, transfer, or leave it. Skill required, in plain words | Route |
| If this happens | Two or three branches already filled | Switch |

Accept commits the whole item. Override replaces one line, requires a reason, and the other lines are rewritten so they still agree. An override with no reason stores nothing and leaves the card as it was.

The plates in Dossier, Signal, Ledger, Atlas, and Reach already read `TRACE.decision` (`title`, `why`, `rules`, `reasons`, `policy`). This build adds `do`, `reach`, `you`, and `branches` to that same object. Two rooms opened on the same file show the same sentence.

Ryan Mitchell in the collector note is an illustrative file. The live demo uses a `golden_id` that exists in `c360_customer`.

### Fill order

A later step cannot undo an earlier one.

1. **Gate.** Cease-contact, deceased, bankruptcy, or consumer proposal. The sentence becomes a hold. Reach them is blank. You is the insolvency queue, or nobody. If this happens is empty, because there is no softer channel. National DNCL and marketing consent do not create this hold.
2. **Action.** The legal next step: offer a plan, one collections contact, wait, or hold. A vulnerability flag does not change this choice. It changes who may deliver it, and the vulnerability type is not printed on the card.
3. **Contact.** Channel and local hour for that action. The reach line counts attempts with `attempts_7d`. System and inbound rows are not attempts. The cap is the number written in `POL-COLL-001` §5.2. The collector note reads that cap as 3 in any rolling 7 days. The build quotes the section, and the quoted number is the cap. At attempt cap, the reach line stops calling and names the next legal channel, which is email when email is allowed.
4. **Route.** An agent who is on shift at that hour, speaks the language, has capacity, and holds the certification the action needs. A hold, a wait, or an email has no collector. If nobody matches, the case waits on a named queue. It is not given to a random agent. A proposed 09:00 stays 18:00 when no morning shift can take the file, and the card says the hour is unstaffed.
5. **Branches.** For the committed action, precompute the next instruction for the outcomes that can happen on this contact. Show only the branches that change what the collector does.

| If the collector hears or sees | Next instruction |
|---|---|
| No answer, and attempts remain | Same plan. Next allowed hour. Same agent if they are still on shift |
| No answer, and this was the last attempt in the cap | Stop calling. Send the reminder by email when email is allowed. Take the file off the dial list |
| Hours cut, or another hardship | Stay on the offer. Record it. Do not ask for the full payment first. Transfer only if this agent cannot offer the programme |
| Consumer proposal, bankruptcy, or cease | Stop. Hold the file. Insolvency queue. No email, no SMS, no other number |
| Customer asks for another channel | Finish this sentence, then switch the reach line. Do not open a new promise |
| Wrong person, or a refused call | Do not argue. Spend no further attempt today. The next batch picks the next legal channel |

The hour on a call is the evening hour that September outbound right-party contact ranks first. The collector note gives 18:00 at 62.1%, against about 27% at 09:00–10:00. Before the card prints 18:00, recompute that table from `contact_history` with the same outbound-call and right-party rules Layer 2 already uses. The measured top hour is the one the card names. The note's 62.1% is the check, not a number pasted into the UI.

The rules champion is the card the collector sees. A later ranker may run only inside a stored `test_cell`, and only among actions the gate and this order already allow. `test_cell` is stored on accept and is not printed. The ranker cannot outvote the gate. Missing score, a degraded release, or a disagreement with policy keeps the rules champion.

---

## 0. Rules that already hold

These come from the published Layer 1 release and the Layer 2 connection. Later steps keep them.

| Rule | What the code does |
|---|---|
| One person | Join on `golden_id`. A raw CRM id, card ref, loan ref, or CIF goes through `identity_map` first |
| Money | `past_due_cad` and `past_due_usd` stay in separate columns. Deposits held are not past due |
| Days past due | Use `max_dpd_primary_open` for the open book. A null DPD stays null |
| Open case | Empty `outcome`. `case_status = open` is a different count |
| Attempts | `attempts_7d` is the window `[2026-09-22, 2026-09-29)`. System and inbound rows are not attempts |
| Stops | `cease_contact`, deceased, bankruptcy, and consumer proposal each block a contact. A null stop is not permission. National DNCL does not block a collections contact |
| Time zone | `time_zone_status = unknown` means a local calling window cannot be certified. `contact_scheduling_enabled` stays false |
| History | `historical_features_enabled` is false. A current vector may be built. It is labeled current reconstruction, not a leakage-safe training row |
| Unlinked cases | 2,842 cases and 6,404.69 CAD overdue stay out of the customer total. Say so on the receipt |
| Text | `note_ref` and `transcript_ref` are pointers. The words stay in the source note and transcript files |
| Voice | Profile only. Accent, emotion, and protected traits do not enter the decision |
| Protected fields | Gender, marital status, citizenship, household, dependants, newcomer, accessibility, and vulnerability type stay out of features, peers, and routing |

---

## Phase 1. Freeze the card

**Goal.** Write the collector card and the feature registry before any score exists.

### Steps

1. Add `contracts/decision_card.yaml` with the fields the plates already have, plus the four lines:

| Field | Collector-facing text |
|---|---|
| `title` | The instruction sentence |
| `do` | Script step |
| `reach` | Channel, endpoint, local hour, attempt n of the cap |
| `you` | Stay, transfer, or the queue |
| `branches` | The if-list |
| `why` | Facts already true. This is not a second instruction |
| `rules` | The gate that already passed |
| `policy` | Document id and version the offer came from |

2. A hold card has an empty `reach`. A digital action has an empty collector on `you` and names the queue or nobody.
3. Add `contracts/feature_registry.yaml`. One row per feature: name, version, grain, source table, type, window, missing rule, sensitivity, and allowed use (`decision`, `explanation`, `evaluation_only`).
4. Pin the stored item, which the collector does not see in full: `release_id = layer1-asof-2026-09-28-r2`, `business_as_of = 2026-09-28`, `feature_set_version`, `identity_rule_version`, `policy_version`, and `test_cell` when a cell exists.
5. Refuse a card whose feature-set version is missing from the registry, or whose visible text contains a score, a protected attribute, a vulnerability type, or `test_cell`.

**Done when.** A fixture card validates, a card that prints gender or a vulnerability type fails, and a hold card with a phone number on `reach` fails.

---

## Phase 2. One feature function

**Goal.** Structured features come from one Python function. The saved parquet and the live recommendation both call it.

```text
compute_features(golden_id, as_of, knowledge_cutoff, source_snapshot_id, definition_version)
```

`as_of` for this release is `2026-09-28`. `knowledge_cutoff` is the same instant until a fact has its own arrival time. `source_snapshot_id` is the Layer 1 release id.

### Steps

1. Create `layer3/definitions.py` with that function and no second copy of the formulas.
2. Read person facts from `gold.c360_customer` through `layer2.connect.connect()`. Read events from the gold products when they have `golden_id`. Read bronze only for a column the gold product does not carry, and name that column in the registry.
3. Implement the first decision features. Each one copies a meaning Layer 1 or Layer 2 already uses.

| Feature | Source | Rule |
|---|---|---|
| `max_current_dpd` | `c360_customer.max_dpd_primary_open` | Maximum known open DPD. Unknown stays null |
| `overdue_cad` | `c360_customer.past_due_cad` | Primary CAD only |
| `overdue_usd` | `c360_customer.past_due_usd` | Primary USD only. Never added to CAD |
| `outbound_attempts_7d` | `c360_customer.attempts_7d` | Same window as Layer 1. System events stay out |
| `outbound_attempts_30d` | `c360_customer.attempts_30d` | Same window as Layer 1 |
| `rpc_30d` | `c360_customer.rpc_30d` | Outcome-code right-party count |
| `prior_rpc_rate_30d` | `rpc_30d / attempts_30d` | Denominator 0 yields null, plus a support count |
| `n_open_cases` | `case_registry` where outcome is empty | Count, not a sum of overdue |
| `worst_open_case_id` | Representative open case already on the customer row | The receipt names this case |
| `n_active_plans` | `c360_customer.n_active_plans` | Zero means none were found |
| `promise_break_count_prior` | `promise_event` with status `broken` and resolution on or before as-of | The promise being decided is excluded |
| `cease_contact` and the other stop flags | Customer row | Copied onto the vector as hard context, not as model inputs the ranker may override |

4. Add coverage fields beside each value: `known`, `unknown`, or `not_applicable`. A missing salary history is `unknown`, not zero.
5. Write `out/features/feature_set_v1/person_current.parquet`, one row per `golden_id`, plus `FEATURE_RELEASE.json` naming the Layer 1 manifest hash.
6. Add a parity test: call `compute_features` twice for the same id and require equal values, nulls, and source versions.

**Done when.** The Quebec count from Layer 2 still returns 4,470, and the feature file for those people has a null `max_current_dpd` only where the customer row is null.

**Left for a later feature version.** `paid_due_ratio_90d`, `salary_timing_variability`, `salary_change_3m`, and `due_income_timing_gap`. Salary on the customer row stops at August 2026. Historical account ownership is not certified. Those features can be computed as diagnostics with `historical_features_enabled = false`. They stay out of `feature_set_v1`.

---

## Phase 3. Text evidence on the same vector

**Goal.** Notes and transcript turns add typed evidence the recommendation can cite. A free-text summary is not a feature.

### Steps

1. Join `note_ref` and `transcript_ref` to the source `file_path` or note text. Keep the id, the `golden_id`, the speaker, and the timestamp.
2. Build an extractor that emits only this allowlist:

| Evidence type | What counts | What it cannot do |
|---|---|---|
| `income_disruption` | Customer says hours were cut, a pay was missed, or income dropped, with a quoted span | It does not prove the hardship programme |
| `dispute` | Customer describes a fee, payment posting, or admin dispute, with a quoted span | It does not prove the dispute is valid |
| `resolution_preference` | Customer asks for a channel, a date, or a payment shape | It is not lasting consent |
| `cease_request` | Customer asks for contact to stop | It raises the cease flag for review |
| `evidence_quality` | Language, speaker, and whether the span was found | It is not a personality score |

3. Keep customer, agent, third party, and IVR turns apart. An agent sentence does not become a customer admission.
4. Store start and end offsets, the source file hash, and `extractor_version`.
5. Drop any span about gender, marital status, citizenship, household, accessibility, accent, or vulnerability type. Financial hardship wording stays. The vulnerability flag on the source row stays out of the feature file.
6. Edited notes (`last_edited_ts` present, 38,043 notes) get `known_time = unknown`. They can appear on a current explanation. They cannot enter a historical training row.
7. Score the extractor on the 500 note labels and 500 transcript labels with precision and recall per class. Those labels are not repayment targets. Rare cease labels stay in the per-class table.

**Done when.** A receipt that cites `income_disruption` shows the note or turn id and the quoted span, and a search of the feature file finds none of the protected field names.

---

## Phase 4. Voice as reliability, not as a score

**Goal.** Show that the recordings were inspected, then leave them out of the ranker.

### Steps

1. Read `voice_samples` headers only: count, sample rate, channels, duration, and whether a transcript id exists.
2. Record the measured profile in `FEATURE_RELEASE.json`: 2,000 files, 47.38 hours, 1,686 at 8 kHz, 314 at 16 kHz, 593 mono, 1,407 stereo, PCM16.
3. Where a transcript already exists, the recommendation cites the transcript. Re-transcription waits until a measured gap says the transcript cannot support an amount or a date.
4. Do not add accent, emotion, or a voice embedding to `feature_set_v1`.

**Done when.** The feature schema has no audio column, and the release note states the profile above.

---

## Phase 5. Gate, then the action

**Goal.** Write the Do this line. Contact and route cannot put a call back on a hold.

### Steps

1. If cease, deceased, bankruptcy, or consumer proposal is true, the title is a hold, `reach` is empty, and `you` is the insolvency queue or nobody. National DNCL does not take this path.
2. Otherwise choose one action, in this order: eligible hardship offer, one collections contact, wait after repeated broken promises, hold for a cited payment incident. The wait sentence after three prior breaks is **Wait. Do not call. No agent today.** Its one live branch is: if they call in, open the plan, and do not start a dial sequence.
3. Load `hardship_programs` as versioned rows: `program_id`, `version`, `product_types`, `min_hardship_level`, `max_dpd`, `min_months_on_book`, `max_uses_12m`, `excludes_insolvency`, `excludes_broken_plan_90d`, `requires_income_evidence`, `payment_reduction_pct`, `rate_override`, `duration_months`, `term_extension_max_months`, `approver_level`, `effective_from`, `effective_to`.
4. A programme is eligible only when the as-of date sits inside its effective interval, the product matches, DPD is within `max_dpd`, and every required flag is known. Unknown required evidence yields `insufficient_evidence`, not a pass.
5. For `HP-LOAN-RED3`, the fields win: reduction `0.5`, duration `3` months, on both `2025.1` and `2026.1`. The prose description does not override the fields. `2026.1` is the current term when its interval contains 2026-09-28. The Do this line offers that plan before asking for the full amount, and names `POL-COLL-004` with the programme version.
6. A vulnerability flag leaves Do this unchanged and is passed only as a certification requirement into the You line.
7. Incident overlap (`INC-0914`, `INC-0923`, `DFI-0812`) can justify a reviewed hold. It does not mark the account paid. Deposits held do not establish that the customer can pay.

**Done when.** A ceased customer has a hold sentence and a blank reach line, and a loan customer inside the RED3 rules sees 50 percent for 3 months with the programme version on `policy`.

---

## Phase 6. Reach them, and You

**Goal.** Fill the contact line and the assignment line for the action Phase 5 already chose.

### Steps

1. Count attempts with `attempts_7d`. When the count is at the quoted cap, Reach them is not another call.
2. For a call that is still allowed, set the hour from the recomputed September right-party table. Name the channel the customer can actually be reached on, using `call`, `sms`, `email`, `letter`, and `push`, including `channel_v2` after 26 Sep 2026.
3. Read `channel_capacity` for units, cost, and outage. `INC-0923` explains the 23–24 Sep dialer drop. It does not zero capacity on 28 Sep unless a capacity row says so.
4. If `time_zone_status` is `unknown`, print the hour as a label and mark the card `not for the dialer`. Do not claim a certified local calling window, and do not set `contact_scheduling_enabled` to true.
5. Fill You from `agents` and `agent_shifts`: language matches `preferred_language` when both are present, the shift covers the chosen hour, and the certification matches the action. A vulnerability requirement selects a certified agent or a wait. It does not change Do this, and it does not print the vulnerability type.
6. A hold, a wait, or an email leaves the collector empty. If no human matches a call, You names the queue. Future shifts, those that start after 2026-09-28, are invisible.
7. Programme eligibility stays on the one account the offer names. Attempt burden stays across the customer's products.

**Done when.** A call card has a channel, an hour, an attempt count, and either an agent or a named queue. A hold card has an empty reach line. An unknown time zone is marked not for the dialer.

---

## Phase 7. Branches, then accept

**Goal.** The if-list is already filled, and Accept or Override keeps the four lines in agreement.

### Steps

1. Precompute the six branches in the fill-order table. Each branch is a full next card: title, do, reach, you. A branch that is a hold has an empty reach line.
2. A disclosure during the call, such as a proposal just filed, replaces the card before the next sentence about payment.
3. Accept stores the four lines, the release id, the policy version, and `test_cell` when one exists. The collector keeps the same reach line.
4. Override stores the line that changed and a reason, then reruns the later fill steps only. A new hour still needs an agent on that shift. A transfer still needs the certification. A hold clears the reach line. No reason means the card does not change.
5. Opening the file again shows the stored card when it is still legal. A new cease flag or a posted payment invalidates it before any simulated send.
6. Simulated dispatch writes one row: channel, agent, timestamp, and `simulated = true`. A retry with the same execution key writes no second row. While scheduling is off, Accept does not create a dialer row.
7. Layer 2 may quote the card. Layer 2 does not approve, override, or dispatch.

**Done when.** Accept twice creates one simulated row, an override with a blank reason leaves the card, choosing “proposal filed” replaces the card with a hold and an empty reach line, and a cease flag after accept produces no dispatch.

---

## Phase 8. One real file, same sentence in every room

**Goal.** Show the card on organizer data, and show the same sentence anywhere the decision plate is open.

### Steps

1. Choose a `golden_id` that is `crm_anchored`, has an open case, a known province, and at least one broken promise. The Quebec population Layer 2 already counts is a valid place to look.
2. Run features, gate, action, contact, route, and branches.
3. Print `title`, `do`, `reach`, `you`, `branches`, `why`, `rules`, and `policy`, including the 2,842-case coverage line inside `why` when money is mentioned.
4. Render that object through `TRACE.decision` so Dossier and one other plate show the same four lines.
5. Beside it, run a ceased customer and show the hold with an empty reach line.
6. Beside it, accept the live card, then set a cease flag and show that simulated dispatch did not run.
7. Keep Ryan, and any other hand-built story, in a fixture whose name contains `fixture`. That fixture cannot replace step 1.

**Done when.** The golden id is a row in `c360_customer`, every cited programme id and note id can be opened, two plates match, and the card shows no score and no experiment arm.

---

## Phase 9. What waits

Build these only after Phase 8 is true.

| Item | Why it waits |
|---|---|
| Ranker inside `test_cell` | The rules champion is the card the collector already trusts. The ranker may change the sentence only among actions the gate allows. It cannot change the gate lines |
| Retrain from overrides | Wait for a count of which line collectors reject, then change that rule first |
| Promise-break model | Prior-break kept rates (56.31%, 45.01%, 35.82%, 27.25% for 0, 1, 2, 3+ breaks) justify the wait rule. They are not yet a calibrated score. `auc_at_validation` on `model_scores` describes the incumbent file |
| Point-in-time training vectors | Arrival times for edited notes and historical roles are missing. Gate B stays false |
| Salary and payday features as decision inputs | This extract has no matured promise due before the stated income date |
| Full-book solver | One file is first. Shared budgets need a measured queue |
| Agent assist, post-call summary, QA | They display the card and the transcript. They do not choose the action |
| AWS, PostgreSQL, SQS, Bedrock | Review can live there later. This slice runs locally |
| Live contact | Dispatch remains simulated, and scheduling stays off |

---

## File layout

```text
contracts/decision_card.yaml       title, do, reach, you, branches, why, rules, policy
contracts/feature_registry.yaml
layer3/definitions.py              compute_features, one function for the saved vector and the card
layer3/text_extract.py             allowlisted spans
layer3/publish.py                  person_current.parquet and FEATURE_RELEASE.json
layer4/card.py                     gate, action, contact, route, branches
layer4/eligibility.py              hardship versions and stop flags
layer4/accept.py                   accept, override, invalidation, simulated dispatch
layer4/demo.py                     one real golden_id
frontend/templates/shared.js       TRACE.decision gains do, reach, you, branches
layer3/tests/                      parity, protected-field absence, null denominator
layer4/tests/                      hold has empty reach, cap blocks another call, override needs a reason
```

Layer 2 stays the question engine. It may quote the card. It does not approve or dispatch.

---

## Order to implement

| Order | Phase | Proves |
|---:|---|---|
| 1 | The card | A hold with a phone number on Reach them fails before any data is scored |
| 2 | Feature function | The same function feeds `why` on the card and the saved parquet |
| 3 | Text allowlist | A citation has a span, and protected text is absent |
| 4 | Voice note | Recordings are profiled and unused by the sentence |
| 5 | Gate, then action | A proposal flag cannot show a call. RED3 terms are exact |
| 6 | Reach them, and You | Attempt cap cannot show another call. Vulnerability changes You only |
| 7 | Branches, then accept | Override does nothing without a reason. A disclosure replaces the sentence |
| 8 | One real file | Two rooms show the same sentence for a published golden id |

Phase 8 is the build that can be shown. The ranker stays in Phase 9 until that card is the one the collector already trusts.
