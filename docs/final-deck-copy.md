# Final deck copy, five-minute demo, and judge answers

Paste this into the ten-slide deck. It describes the working prototype, not the original system-design proposal.

Central line:

> Trace gives an agent one actionable instruction, backed by customer evidence and policy. When circumstances change, it rebuilds the instruction, contact choice and assignment together.

Do not say “joint portfolio optimization.” Say **connected decisioning**.

## Before the slides go up

Two claims are not safe yet.

1. Do not say “protected attributes are excluded from decisioning.” `vulnerability_flag` is read in `layer4/load.py` (`_needs_certification`). It can change who is allowed to take the file. The type is not printed on the card. That is not the same as keeping the flag out of the decision. Say: “The card does not print a vulnerability type. A vulnerability flag can still change agent eligibility, and we are treating that as an open defect.”
2. Do not say the contract and the demo are the same release. The demo and the card consumers read `layer1-asof-2026-09-28-r2`. `contracts/layer1-golden-contract.json` still says `preview-current-book-v4`. Say that the live desk is pinned to the September 28 release, and the submitted contract file still needs to be reconciled to that pin.

Also leave contact-model AUC off the slide until the scorer has been run and the written comparison is in the submission. The code compares an XGBoost right-party model with an hour-of-day table. The output file is not in the branch.

Do not use this question in the demo: “How many people in Quebec have broken a promise?” On the live desk it counted every Quebec customer (219,555), not broken promises.

## Slide 1 — TRACE

Keep the title, the team names, and the existing expansion.

Under the expansion:

> A collections workbench for evidence-backed resolution
> Next Best Action, Channel Optimization and Agent Routing

Footer:

> Working prototype on the Maple Bank dataset
> Business snapshot: 28 September 2026

Keep the slide minimal. No architecture words.

## Slide 2 — SOLUTION OVERVIEW

Replace the right-hand build-plan column with **WORKING PROTOTYPE**.

> **Published customer book**
> Customer and case context from the golden release.
>
> **Ask the book**
> Plain-English answers with executed SQL or policy sources.
>
> **One decision card**
> What to do, how to reach the customer and who handles it.
>
> **Review and rebuild**
> Accept the card, record an override reason or replace it after a disclosure.

**BUSINESS VALUE**

> Reduce avoidable outbound calls.
> Offer eligible support before requesting full payment.
> Give agents customer context and a clear next step.
> Measure repayment outcomes after they mature.

These are objectives. The prototype has not shown a higher cure rate or a lower roll rate from deploying Trace.

**AI BY DESIGN**

> Evidence-based identity rules and data-quality checks.
> Plain-English routing to registered SQL and policy sources.
> Predictive contact timing within a policy-controlled decision flow.

**SCALE + TRUST**

Keep release traceability and human review.

Label AWS, production role-based access, and operational scaling as **planned deployment**.

## Slide 3 — ARCHITECTURE

Replace the diagram. Use these boxes, in order:

1. Raw tables, transcripts and policies
2. Published golden C360 and identity map
3. Registered SQL and policy answers — Layer 2
4. Shared feature definitions and text evidence — Layer 3
5. Policy gates and programme eligibility
6. Contact-hour prediction and channel fallback
7. Qualified agent selection
8. Stored decision card
9. Human acceptance, override or disclosure
10. Rebuilt card and simulated execution record

Draw Layer 2 reading both the published book and the stored card.

Right-hand text:

> **Release consistency**
> Customer reads and decision features use a pinned golden release.
>
> **Shared features**
> Published features and live card computation use the same definitions.
>
> **Decision authority**
> Rules control eligibility and contact restrictions. The LLM supports interpretation and briefing.
>
> **Connected decisions**
> A changed action or contact choice recomputes the downstream assignment.

Bottom:

> Compose card → Human review → Accept or override → Rebuild after new evidence

> Execution is simulated. Contact scheduling remains disabled.

Call this connected decisioning.

## Slide 4 — LAYER 1

Subtitle:

> Golden customer records with explicit identity evidence

Identity column:

> Namespaced source IDs
> Deterministic links with corroborating evidence
> Conflicting links enter review
> Match method and evidence remain traceable

Do not call a rule confidence a calibrated match probability.

Products column:

> `golden_person` and `identity_map`
> `account_registry` and `person_account_role`
> `case_registry` and customer C360
> Promise, contact and programme context

Remove “Image-backed profile / Link KYC documents.”

Strip:

> **WHY THESE RULES MATTER**
> Unknown DPD stays unknown.
> CAD and USD remain separate.
> Open promises remain open.
> Account and case amounts do not double-count.

Speaker note: this branch contains the contract and the consumers of Layer 1. Confirm the teammate’s executable pipeline and run instructions are in the submitted repository before calling Layer 1 a working pipeline on stage.

## Slide 5 — LAYER 2

One screenshot of Ask the book. Use a question that shows the answer and the SQL. Verified on the live desk:

> Which hour gets the best right-party contact?

It returns executed SQL and 16 hourly rows. Hour 18 is the strongest September evening hour in that table (62.1% right-party, 17,712 attempts). Do not print that rate on the decision card.

Four bullets:

> **Questions over the published book**
> Registered metrics and customer reads use explicit populations and time windows.
>
> **Evidence beside every answer**
> Show the executed SQL, returned rows or policy source.
>
> **Controlled interpretation**
> Route supported questions to known query definitions. Refuse unsupported requests.
>
> **Decision-card consistency**
> Questions about the open decision quote its stored card.

Leave these off this slide: behavioral peer trajectories, personalized comparison uncertainty, general decision rehearsal, and production scoped-access enforcement.

The pattern drawer is aggregate research, not a matched peer cohort for the open customer.

## Slide 6 — LAYER 3 (new)

Title:

> LAYER 3 — SHARED FEATURES AND TEXT EVIDENCE

Copy:

> One feature definition serves published features and live decisions.
> Features include current delinquency, contact attempts, right-party contact history and prior resolved promise breaks.
> Each value carries known, unknown or not-applicable coverage.
> Text extraction retains the speaker, source and supporting span.

Small example, from the published definitions and the open case:

| | |
|---|---|
| Structured | `promise_break_count_prior = 1`, coverage known, as of 28 September 2026 |
| Text | Speaker, source id, and character span kept. Protected-topic spans are dropped. |

Bottom:

> Current customer reconstruction and temporally evaluated contact-model features have different data requirements.

The published feature observation is labeled `current_reconstruction`. Do not claim full historical knowledge-time reconstruction.

Speaker note, only if asked: voice files were profiled (2,000 files, 47.38 hours). Voice emotion or personality does not drive the card.

## Slide 7 — LAYER 4

Title:

> LAYER 4 — CONNECTED DECISIONING

Large screenshot of one real card. Annotate:

| Card line | Use case |
|---|---|
| **Do this** | Next Best Action |
| **Reach them** | Channel and contact timing |
| **You** | Agent or queue routing |
| **If this happens** | Next card after an outcome or disclosure |

Use case CS-2026-918993 if that file is still the call card:

> Call about the broken promise at 18:00. This file is yours.
> Do this: the last promise broke. Ask for a date and an amount.
> Reach them: primary phone, 18:00 local, attempt 2 of 3. Not for the dialer.
> You: the collector on this shift stays on the file.

Right side:

> **Policy gates first**
> Stop conditions produce a hold with no outbound contact.
>
> **Eligible action**
> Programme rules, existing commitments and case evidence determine the next step.
>
> **Customer-specific timing**
> Contact-history features rank supported hours when the model artifact is available.
>
> **Qualified assignment**
> Shift, language, certification, capacity and continuity constrain agent selection.
>
> **Human control**
> Accept the complete card or provide an override reason.
>
> **Immediate replacement**
> A new disclosure rebuilds the card from the affected decision stage.

Remove: a newly trained promise-break model, portfolio-aware allocation, a joint portfolio optimizer, OR-Tools, automated retraining, a production transactional outbox, and real-time resource reservations.

The branch can train and score an XGBoost contact model. That is separate from the bank’s supplied risk bands and from the rule that chooses the action.

## Slide 8 — DATA CONTRACT

Table:

| Field | Meaning |
|---|---|
| `golden_id` | Customer identity key |
| `as_of_date` | Business snapshot date |
| `release_id` | Published release |
| `past_due_cad` / `past_due_usd` | Separate currency amounts |
| `max_dpd_primary_open` | Nullable current delinquency |
| `identity_status` | Identity coverage state |
| `lineage_ref` | Source-evidence reference |

Quality rules:

> Unique keys at each published product’s grain.
> Ambiguous identity links enter review.
> Missing values preserve their meaning.
> Monetary aggregates respect currency and account relationships.
> Consumers reject an incompatible release.

Remove “Nothing below 0.95.”

Bottom:

> Contract changes require versioning and consumer compatibility checks. Programme joins use the applicable version. Policy citations identify the document and section. Currency-specific amounts remain separate.

“Daily batch” is a production target, not a running service.

Speaker note: the visible contract has `release_id`, a manifest, and schemas. It does not yet carry explicit owner, refresh, quality-rule, and allowed-use sections. Those have to be in the contract file, not only on this slide. And the file’s release id still has to match `layer1-asof-2026-09-28-r2`.

## Slide 9 — VALIDATION (new)

Title:

> EVIDENCE THAT CHANGED OUR DESIGN

Chart, from `frontend/RESEARCH-NOTES.md`:

| Promise-creation channel comparison | Web broken % | Call broken % |
|---|---:|---:|
| Raw | 33.93 | 43.49 |
| Adjusted shared-support comparison | 34.99 | 40.08 |

Takeaway:

> Customer mix explains part of the apparent channel difference. We therefore keep observed associations separate from claims about intervention impact.

Footnote:

> Adjusted comparison: 5,607 web and 138,995 call episodes across 32 shared strata. Promise-creation channel differs from outreach channel. The comparison is observational.

Beside the chart, only results you can point at:

> Decision rules in the branch: a consumer proposal, bankruptcy, cease, or deceased flag becomes a hold with no outbound contact. An override with an empty reason leaves the card. Accept does not create a dialer row. Contact scheduling stays off.
>
> Contact timing: the target is right-party contact. The comparison is a later-time test against an hour-only rule. Put the AUC and Brier numbers here only after the scorer writes them. Do not translate that score into repayment uplift.
>
> Ask the book: supported questions return SQL, rows, or a policy citation. Gender, weather, and a phone-number export are refused.

## Slide 10 — ONE CASE

Title:

> ONE CASE, ONE TRACEABLE NEXT STEP

Three screenshots of the same real case:

1. Initial card: action, contact choice, and handler.
2. Human review: Accept, or an override that includes a reason.
3. New disclosure: Consumer proposal. The card becomes “Hold. Do not call. Leave the file.” Reach them is cleared. You becomes “Insolvency queue. Nobody calls this file.”

Closing line:

> Trace helps the agent resolve the customer’s situation while preserving the evidence behind every decision.

Add a QR or link to the submission branch and the demo video.

What changed from the design, one sentence if a judge asks:

> We replaced the proposed portfolio optimizer with a policy-controlled card composer. This let us deliver a connected workflow with explicit explanations and human overrides. Portfolio optimization remains a future extension.

## Five-minute demo

Desk: http://127.0.0.1:8770/

Rehearse the disclosure on a second file. Recording “Consumer proposal” on CS-2026-918993 replaces that stored card. If you practice on it, reopen a call-card file before the judges sit down.

Say who owned identity, questions, features, and the card. Teamwork is part of the score.

**0:00 — The job (20 seconds)**

“Trace gives the agent one instruction. The evidence and the policy stay attached to it. If the situation changes, the action, the contact choice, and the assignment are rebuilt together. This is the Maple Bank book as of 28 September 2026. Nothing is placed on a dialer.”

**0:20 — Ask the book (70 seconds)**

Open Ask the book. Type, do not click a saved chip:

> Which hour gets the best right-party contact?

Show the answer, the SQL, and the hourly rows. Say the question was not a memorized benchmark sentence. The route is a registered right-party query with an explicit September window.

Then:

> What is our next best action on this file?

Show the source “Stored collector card” and the sentence “Call about the broken promise at 18:00. This file is yours.” Say Layer 2 is reading the stored card, not inventing a new action.

If you have ten spare seconds:

> What is the maximum number of outbound calls allowed in seven days?

Answer: a maximum of 3 outbound call attempts in any rolling 7 days. Source: POL-COLL-001 §5.2.

**1:30 — The card (90 seconds)**

Open CS-2026-918993. Read the case id, Quebec, French, America/Toronto, 47.18 CAD, 58 days, 1 broken promise, 0 of 3 calls.

Point at the three lines:

- Do this — Next Best Action
- Reach them — channel and hour
- You — who handles it

Open **The next card**. One branch is “Consumer proposal, bankruptcy, or cease” → Hold. Do not call. Leave the file.

Open **Why this card** only long enough to show the broken promise, the amount, and the attempt cap. The right-party rate is not on the card title.

**3:00 — Human review (40 seconds)**

Accept. Say: “Accept stores this card. It does not create a dialer row. Scheduling is off.”

If you show an override instead, type a reason. Say: “An empty reason leaves the card unchanged. A legal hour change rebuilds the later lines, including who is on shift.”

**3:40 — The disclosure (60 seconds)**

On My work, record what you heard: **Consumer proposal**.

The rebuilt card:

> Hold. Do not call. Leave the file.
> Do this: Stop. No email, no SMS, no other number.
> Reach them: no contact on this card.
> You: Insolvency queue. Nobody calls this file.

Say which stage moved: the policy gate. The disclosure sets the consumer-proposal fact, the gate fires before any new payment sentence, and contact and routing are cleared with the action. National DNCL did not create this hold.

**4:40 — Close (20 seconds)**

“We replaced the proposed portfolio optimizer with a policy-controlled card composer, so the workflow, the explanation, and the human override are explicit. Portfolio optimization is future work. Trace helps the agent resolve the customer’s situation while preserving the evidence behind every decision.”

## Judge questions

**What changed from the system design?**

We replaced the proposed portfolio optimizer with a policy-controlled card composer. Eligibility, contact, and assignment are recomputed in order. A change upstream rebuilds what follows. Portfolio optimization is future work.

**Is this joint optimization?**

No. It is connected decisioning. Rules decide eligibility and contact restrictions. The contact model, when its artifact is present, ranks supported hours. It does not outvote the gate.

**Did you improve cure or roll rates?**

No. We have not deployed Trace and measured repayment. The business lines on the slide are objectives. The channel chart is an observational finding about promise-creation channel, not proof that changing the outreach channel would change repayment.

**Why did the web-versus-call gap shrink?**

Raw broken rates were 33.93% on the web and 43.49% on the call. After a shared-support adjustment across 32 strata, they were 34.99% and 40.08%. Customer mix explains part of the gap. Promise-creation channel is not the outreach channel. We do not claim a causal effect.

**Show me the evidence for an answer.**

Ask the book shows the SQL and the rows, or the policy section. A question about the open file quotes the stored card and does not run a new action. Gender, weather, and exporting phone numbers are refused.

**Does the model choose the next best action?**

The action is chosen by policy gates and programme rules. The XGBoost path predicts right-party contact by hour. Supplied bank risk bands are a separate input. We did not train a new promise-break model, and we do not turn a contact AUC into a savings claim.

**What is the contact-model baseline?**

Right-party contact on a later time window, compared with an hour-only rule and with a recent answer rate. We will show AUC and Brier only from the written scorer output.

**What happens when the customer discloses a consumer proposal?**

The gate replaces the card before another payment sentence. The title becomes “Hold. Do not call. Leave the file.” Outbound contact is cleared. The file goes to the insolvency queue, not to a collector. The rebuild reason is disclosure, from the gate.

**Can the agent ignore the card?**

They can accept it, or override it with a reason. No reason, no change. A transfer still has to match shift and certification. Accept does not place a dialer row.

**Are protected attributes out of the decision?**

The card does not print a vulnerability type, a score, or an experiment arm. A vulnerability flag can still change whether the assigned agent must be certified. We should not claim the attribute is excluded until that read is removed from selection.

**Which release is this?**

The live desk and the card consumers are pinned to `layer1-asof-2026-09-28-r2`, business date 28 September 2026. The golden contract file still says `preview-current-book-v4`. Those have to be the same document before we call release consistency finished.

**Is Layer 1 running in this repository?**

This branch has the contract and the consumers: identity map, C360, case registry, and the quality rules the card relies on. Unknown DPD stays unknown. CAD and USD stay separate. The executable producer and its run instructions have to be in the submitted tree before we call the pipeline ours on stage.

**Is execution real?**

No. Execution is simulated. `contact_scheduling_enabled` is false. One simulated record is the audit of the decision, not a call placed.

**What did you deliberately not build?**

A portfolio solver, automated retraining, a promise-break model, point-in-time training vectors, and a production outbox. Phase 9 in the progress notes is that list, left unbuilt on purpose.

**Who did what?**

Answer with the four names on slide 1: identity and the golden release, questions and SQL, features and the contact model, and the agent card. Do not leave one person to narrate every layer.
