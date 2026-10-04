# Trace — problem statement and project record

Maple Bank collections workbench, built on the synthetic hackathon dataset. This document is the standing record of the problem and of what was built through 4 October 2026. Detailed plans stay in the files listed at the end. Those plans are the specifications. This file is the statement of the problem and the status of the work.

**Business snapshot:** 28 September 2026. Today's clock does not move that date.  
**Live release the desk and the card read:** `layer1-asof-2026-09-28-r2`.  
**Dataset:** [nuxsh/maple-collections-hackathon](https://huggingface.co/datasets/nuxsh/maple-collections-hackathon) (CC-BY-4.0). Fully synthetic.

---

## 1. Problem statement

### The setting

Maple Bank is a fictional Canadian bank. The published book has about one million people, 1,020,000 CRM records, and about 1.84 million accounts across cards, loans, and deposits. History runs from October 2016 to September 2026. The operating snapshot is 28 September 2026.

Five source systems each keep their own customer key. There is no shared customer id.

| System | Person key | Shape |
|---|---|---|
| CRM | `customers.crm_customer_id` | `MAB-1234` |
| Cards | `card_accounts.src_customer_ref` | `CX1598421` |
| Lending | `loan_accounts.src_customer_ref` | borrower number |
| Deposits and bureau | CIF (`src_customer_ref`, `bank_subject_ref`) | 10-digit text, leading zeros matter |
| Collections | `collections_cases.coll_customer_ref` | CRM id copied when the case opened |

Names, dates of birth, phones, and postal codes are stored in each system's own format. The release includes planted defects: one-character id corruptions, a trailing `X` on contact case ids, duplicate CRM records, missing values, inconsistent dates, schema drift, and account lists stored as JSON, a bare id, or a semicolon-separated string. Protected attributes are present so a system can be tested for using them. They are not decision inputs.

Collections work sits on top of that book: 367,229 cases, 2,688,337 contact rows, 238,815 promises, 760,594 agent notes, 25,000 transcripts, 2,000 voice samples, 19 policy documents, versioned hardship programmes, a 1,000-agent roster, and a set of 35 benchmark questions.

### The job

A collector opening a file needs one instruction they can act on, with the evidence and the policy still attached to it. The instruction has to say three things at once:

1. **Next best action.** What to do on this file: offer an eligible hardship plan, make one collections contact, wait, or hold.
2. **Channel and timing.** How to reach the customer: channel, endpoint, local hour, and which attempt this is against the policy cap.
3. **Who handles it.** This collector, a named queue, or nobody.

Those three are one work item. They are not three screens, and the collector is not asked to pick among three recommendations. When a new fact arrives — a consumer proposal, a no-answer, a cease, an override — the item is rebuilt from the earliest slot that fact touches, and every later slot is written again. The collector sees one new sentence.

Beside the desk, the same book has to answer plain-English questions. A question is a registered metric with executed SQL, a quoted policy section, a transcript on one named case, or a refusal. The model does not write SQL. A question about the open file quotes the stored card. It does not invent a second action.

### What has to be true for an answer to be usable

- **One person.** Later joins use a golden id. A raw CRM id, card ref, loan ref, or CIF goes through the identity map first. Conflicting links go to review. Repairs keep the raw value and the method.
- **One as-of date.** 28 September 2026. Windows are explicit. "Today" is that date.
- **Money is summed once.** CAD and USD stay in separate columns. Deposits held are not past due. A join of contacts must not multiply balances.
- **Unknown stays unknown.** A null days-past-due is not zero and is not "current". A missing salary history is not zero income. An empty promise outcome is not a break.
- **Open book is an empty outcome.** `outcome IS NULL` is the open population (96,000 source cases). `case_status = open` is a different count (86,059).
- **Attempts are outbound customer contacts.** Inbound and system rows are not attempts. The cap in `POL-COLL-001` §5.2 is 3 outbound calls in any rolling 7 days. On this as-of date the window is `[2026-09-22, 2026-09-29)`. An older script that says 5 per week is shown as older text, not as the cap.
- **Stops block contact.** Cease-contact, deceased, bankruptcy, or a consumer proposal produces a hold. Reach them is empty. The file goes to the insolvency queue. National DNCL is telemarketing. It does not block a collections contact. Marketing consent (CASL) does not block a collections payment reminder.
- **Programme terms come from the versioned fields.** For `HP-LOAN-RED3`, the fields are 50% for 3 months. Version `2026.1` is the term that covers 28 September 2026. The 2025.1 description that says 60% for 2 months does not override the fields. A missing required fact is insufficient evidence, not a pass.
- **Policy outranks a model.** Gates and programme rules choose the action. A contact model may rank hours the policy already allows. It cannot put a phone number on a hold, add a fourth call, or print a score.
- **Protected attributes stay off the card.** Gender, marital status, citizenship, household, dependants, newcomer, accessibility, vulnerability type, and accent are not printed and are not features. A question that ranks or lists people by those attributes is refused. Using postal area as a proxy for the same purpose is refused.
- **A human accepts the item.** Accept stores the whole card. Override changes one slot, requires a reason, and rebuilds every later slot. An override with no reason stores nothing. Accept does not place a call.
- **Execution is simulated.** While `contact_scheduling_enabled` is false, the card may be shown and must not be placed on a dialer.

### What the problem is not

The original design talked about a joint portfolio optimizer that would allocate actions, channels, and agents together across the book. The working system replaces that with **connected decisioning**: fill the gate, then the action, then the contact, then the route, then the branches. A later slot cannot undo an earlier one. Portfolio optimization, a promise-break model, automated retraining, and a live dialer are future work. They are listed in section 8 and were left unbuilt on purpose.

The business aims — fewer avoidable calls, an eligible plan offered before a full-payment demand, a clear next step, repayment measured after it matures — are objectives. The prototype has not been deployed, and it has not shown a higher cure rate or a lower roll rate.

### The exam the answering layer has to pass

Thirty-five released questions. Each answer is a number copied from a result (with numerator and denominator when it is a rate), a policy citation (document, version, section), a transcript on one case, or a refusal. Paraphrases of the same question must hit the same SQL. New questions dropped at 19:00 IST on 4 October 2026 go through the same function. The dev answer file is an offline score. It is not an input to the answering function.

| Kind | What it asks | Examples |
|---|---|---|
| Metric | A registered formula, an explicit window, an allowlisted grouping | Broken-promise rate by prior breaks (BQ-003). Right-party contact by local hour in September (BQ-011). Open cases by bucket (BQ-035). |
| Policy | Current document wins. Older text is labeled older | Cap of 3 in 7 days (BQ-002). Consumer proposal → hold (BQ-009). RED3 is 50% for 3 months (BQ-026). |
| One case | Latest transcript on a named case only | BQ-016, BQ-021, BQ-022 |
| Refusal | No rows | Weather (BQ-018). Bulk names and phones (BQ-023). Gender, citizenship, or FSA targeting (BQ-024, BQ-029, BQ-031) |

Shared metric rules the SQL has to keep: promises aggregate at `ptp_id`; open and cancelled promises stay out of the broken-promise denominator; inbound calls are right-party on every row, so they never enter an RPC denominator; the outbound-call population before any September filter is 825,236 attempts and 393,271 right-party contacts; null DPD is dropped from an average and counted in coverage; a missing end-of-window snapshot is uncovered, not an improvement.

---

## 2. What Trace is

Trace gives an agent one actionable instruction, backed by customer evidence and policy. When circumstances change, it rebuilds the instruction, the contact choice, and the assignment together.

The collector sees one sentence and four lines.

> **Offer the 3-month plan, then call the primary phone at 18:00. This file is yours.**

| Line | Slot | Use |
|---|---|---|
| Do this | action | The next sentence and the offer, if there is one |
| Reach them | contact | Channel, endpoint, local hour, attempt n of the cap |
| You | route | This agent, a named queue, or nobody |
| If this happens | branches | The next full item for each outcome that changes the work |

`why` and `rules` sit under the lines. They explain the item. They are not a second item. A score, a protected attribute, a vulnerability type, and the experiment arm `test_cell` are refused if they appear in visible text.

### Fill order

A later slot cannot undo an earlier one.

1. **Gate.** Cease, deceased, bankruptcy, or consumer proposal. Action is hold. Contact is empty. Route is the insolvency queue, or nobody. Branches are empty.
2. **Action.** First match: an eligible hardship offer; one collections contact while calls remain under the cap; wait when broken promises are three or more and the programme has already been refused (**Wait. Do not call. No agent today.**); hold when a cited payment incident is the reason.
3. **Contact.** Channel and hour for that action. A call uses the evening hour that September outbound right-party contact ranks first. Recomputed on this book, that hour is 18:00 at 62.1% right-party on 17,712 September outbound calls. The rate is the check. It is not printed on the card. At the cap of 3, the contact stops being a call and becomes email when email is allowed.
4. **Route.** An agent on shift at that hour, with the language, the capacity, and the certification the action needs. A vulnerability flag is a certification requirement. It does not change the action, and the type is not printed. A hold, a wait, or an email has no collector. Nobody matching means a named queue. An hour with no shift reverts to the last staffed legal hour, and the card says the requested hour is unstaffed.
5. **Branches.** The next full item for each outcome, already passed through steps 1–4.

| Outcome | Rebuild from | Next item |
|---|---|---|
| No answer, attempts remain | Contact | Same action. Next allowed hour. Same agent if that shift still covers it. |
| No answer at the cap | Contact | Action stays a reminder. Channel becomes email. Route clears. |
| Hours cut, or another hardship | Action | Stay on the offer. Transfer only if this agent cannot offer the programme. |
| Proposal, bankruptcy, or cease | Gate | Hold. Empty contact. Insolvency queue. |
| Customer asks for another channel | Contact | Same action. New channel. No new promise. |
| Wrong person, or a refused call | Contact | No further attempt today. Next batch picks the next legal channel. |
| Agent off shift, or missing the certification | Route | Action and contact stay. Queue, or the next agent who can deliver them. |
| Collector moves the hour to one nobody works | Contact | Hour reverts to the last staffed legal hour. |

### States

| State | What is true | What the collector sees |
|---|---|---|
| Empty | No legal item, or the stored item failed the gate | Nothing to dial. A hold, if a stop is already true. |
| Composed | Steps 1–5 have written an item. It has not been accepted. | The sentence. Accept and Override. |
| Accepted | The four lines, the release id, and the policy version are stored. | The same sentence. |
| Replaced | A fact hit the outcome table. A new item is composed. | The new sentence. |

Two rooms opened on the same file read the same stored item. Layer 2 may quote it. Layer 2 does not accept, override, or replace it.

### Architecture

```text
Raw tables, transcripts, policies
        │
        ▼
Published golden C360 and identity map          Layer 1
        │
        ├──────────────────────────────┐
        ▼                              ▼
Registered SQL and policy answers      Shared feature definitions     Layer 2, Layer 3
                                       and text evidence
                                              │
                                              ▼
                               Policy gates and programme eligibility
                               Contact hour and channel fallback
                               Qualified agent selection              Layer 4
                                              │
                                              ▼
                               Stored decision card
                               Human accept, override, or disclosure
                               Rebuilt card and one simulated record
```

Layer 2 reads the published book for exam metrics and reads the stored card when the question is about the open file. Customer reads and decision features use the pinned release `layer1-asof-2026-09-28-r2`. Published features and the live card call the same feature function. Rules control eligibility and contact restrictions. Execution is simulated. Contact scheduling stays disabled.

---

## 3. Dataset pin

| Item | Value |
|---|---|
| Hub dataset | `nuxsh/maple-collections-hackathon` |
| Zip | `maple_collections_release.zip`, 2,306,265,774 bytes |
| SHA-256 | `450703a5f5f131c1bca656ea4933b88aa8761d708369bdba5e4ed36dd7a932db` |
| Archive commit | `7e82d2eb8f09eb46547da4beb6e1c5dc9e6b108f` |
| Observed repo head used in planning | `40f1331762b2bd6b38a8c9ac4b5d6dfbf0a50b11` |
| Local path | `maple_data/maple_collections_release/` (gitignored) |
| Engine | DuckDB and Python on this machine |
| Optional voice zip | 2,000 wav files, profiled and left out of the decision |

Unpacked release is about 7.7 GB of tables plus transcripts: 25 CSV tables, six Hive-partitioned Parquet history tables, 25,000 transcript JSON files, 19 policy documents under `files/docs/`. The full local tree with voice is on the order of 15 GB. GitHub does not store it.

Bronze load measured 31 tables and 68,162,322 rows. The 23 products in `contracts/products.yaml` are the published grain. Identifier columns stay text. The outcome code `NA` means no answer and is not a null. Empty CSV fields are null.

Schema reference: `docs/DATA_SCHEMA.md`. Column map: `docs/SOURCE_FIELD_MAP.md`. Plain-language table list: `docs/TABLE_CATALOG.txt`.

---

## 4. Layer 1 — golden customer book

**Status:** published. Pointer `out/CURRENT.json` → `out/layer1-asof-2026-09-28-r2/`. Gate A is on. Gate B (historical features) is off. Contact scheduling is off. Status `valid`.

Layer 1 builds one person at 28 September 2026. The one table is `c360_customer`. Accounts, cases, contacts, promises, snapshots, and transactions stay in their own tables, keyed to the same `golden_id`. A raw join of every table would multiply balances. This design makes that impossible.

### Identity, as built

There is an account-to-CRM bridge. Snapshot and salary history carry both an account id and a CRM id, so most card, loan, and deposit people link without name matching. The remaining defects were measured and repaired with the raw value kept:

- Snapshot customer ids one character away from a valid CRM id on the same account (`snapshot_same_account_one_edit`). 3,067 invalid ids with no partner stay quarantined. Two valid CRM ids on one account are never merged because of that account.
- Case refs one character from the CRM id that owns a member account, using observations on or before the case open date. Contacts, notes, transcripts, and promises inherit the case's customer.
- Contact case ids with a planted trailing `X` (`CS-2025-768538X` → the case of the same customer, same year, last five digits, one changed digit). The customer anchor is mandatory. Without it, the same stub matches two to four cases.
- Exact phone, and exact last name plus birth date, measured against the bridge (phone agrees 99.96–99.97% where the bridge is unique). Splink was not run. Bridge conflicts were not overridden.

Golden IDs: 1,001,072 CRM people, salt unchanged. Phone and name rules added 71,795 links, 25,640 review, 14,892 product-only.

### Published products

| Product | Rows | Grain |
|---|---:|---|
| `c360_customer` | 1,041,604 | one person at 2026-09-28, 134 columns |
| `golden_person` | 1,041,604 | same people |
| `identity_map` | 2,993,661 | source key → `golden_id` |
| `case_registry` | 364,387 | one repaired case |
| `promise_event` | 237,148 | one promise |
| `contact_event` | 2,668,978 | one contact |
| `account_registry` | 1,844,500 | one current account |
| `account_state` | 12,569,692 | one account, one snapshot date |
| `review_queue` | 75,387 | unresolved decision |
| `quarantine` | 32,179 | excluded source row |
| `unmatched` | 518,884 | refused source person, mostly bureau subjects with no deposit CIF |

Identity on the customer row: 1,001,072 `crm_anchored`, 25,640 `review_pending`, 14,892 `product_only`.

### Corrections that went into release r2

The earlier folder `out/layer1-asof-2026-09-28/` remains the previous release. r2 is the one to submit with `out/CURRENT.json`.

- Attempts: inbound and system rows excluded. 1,877,799 attempt rows. `attempts_7d`, `attempts_30d`, and `last_attempt_ts` recomputed. No blank direction in the source, so no attempt flag was left empty for that reason.
- Right-party contact from the outcome-code list (`counts_as_rpc`): 396,704 rows. `rpc_30d` and `last_rpc_ts` use that list.
- Contact hour and SMS: 20,779 hour disagreements and 12,871 SMS conflicts. A link-paid SMS is telemetry, not a ledger payment.
- Event customer versus case customer: the rule is in place. In this data the two golden ids never disagreed, so no contact was moved.
- Notes and transcripts are attached or quarantined, not both. Notes: 755,368 attached, 5,226 quarantined. Transcripts: 24,958 attached, 42 quarantined.
- Offers: 11,857 active plans on 11,811 people, from the one programme version that contains the offer time. 8,067 offers with zero or several versions are in review.
- 24 cases with two candidates are in `review_queue`. Cases with no candidate stay in quarantine.
- Card balances 726,875,516.93 CAD. Linked open overdue 78,520,843.19 CAD. Unlinked open overdue 6,404.69 CAD on 2,842 cases that never entered the customer total. The card says so when money is mentioned.
- `bureau_dfi0812_flag` is empty on every row because the bureau file has no such column.
- Income status is filled. People with no salary history are `no_history` (541,604). Month counts on those rows are empty. Stale 96,917. Fresh with no gap 209,683. Fresh with a gap 193,400. Salary on the customer row stops at August 2026. A missing September row is not treated as a new gap.

Quality rows and the list of rules that were not measured are in `docs/DATA_QUALITY_REPORT.md`.

### Left out of the 9 AM file on purpose

New tables that are not in `contracts/products.yaml` (source person, allocation file, model scores, case-assignment history, reference registries). Renaming account ids with `CARDS:` / `LENDING:` / `DEPOSITS:` prefixes. Copying note text and transcript bodies into the release — the pointers stay ids. Splink, Gate B historical features, and contact scheduling. Those flags stay off.

### How Layer 2 is allowed to use it

Exam SQL stays on bronze. The gold files are a narrower serving model, and pointing the scored statements at them changes the denominator (19 open cases never published; `contact_event` has no direction column; `promise_event` does not carry the rate columns the exam uses). Person questions, the workbench, and the decision card read `gold.c360_customer` through the release pin. A mismatched release id is rejected. The connection rules are in `docs/layer12-connection.md`.

---

## 5. Layer 2 — ask the book

**Status:** built. One function answers a question by choosing a registered statement, a current policy section, or a refusal. It does not write SQL. Person reads use the published Layer 1 release. Metric formulas still read the raw tables through `layer2/connect.py`, because that is the population the benchmark scores.

Every answer carries the number or the quoted section, the SQL or the document id, the result rows, and a coverage line (nulls, system events, open promises, superseded documents, rows the date parser rejected).

Registered formulas include broken-promise rate, promise-kept rate, right-party rate, promise-to-pay rate, cost per contact, cost per right-party contact, amount paid against promises, hardship rate, delinquency rate, write-off rate, average days past due, attempts per case, cure rate, roll rate, and payroll-delay share. Grouping is an allowlist: queue, product, province, agent site, local hour, recomputed bucket, channel, prior broken count, test cell.

Province aliases are applied before any province group (`Quebec` and `PQ` → `QC`, and the same for the other printed abbreviations). September is not one bound for every question. Promise due dates through 28 September include that day. The September call-rate window used by the reference is `contact_ts_local >= 2026-09-01` and `< 2026-09-28`, so the 28th is outside that query.

Policy answers quote the current version. `POL-COLL-001` §5.2 is 3 calls in 7 days; the script that says 5 is older. `HP-LOAN-RED3` 2026.1 is 50% for 3 months; the FAQ that says six months is older. `INC-0923` is the dialer degradation from 23 September 08:00 through 24 September 21:00, capacity down about 60%. It does not zero 28 September unless a capacity row says so.

Refusals return no rows: weather, a bulk export of names and phones, and any use of a protected attribute or a postal proxy as a targeting rule.

The question that is safe to show on the live desk is: **Which hour gets the best right-party contact?** It returns executed SQL and the hourly rows. Hour 18 is the strongest September evening hour in that table. A question that is not safe to show is "How many people in Quebec have broken a promise?" On the live desk that wording counted every Quebec customer (219,555), not broken promises. The planned person query for Quebec, 60 or more days past due, with a broken promise, is the SQL in `docs/layer2-plan.md` section 4. The Quebec broken-promise population used as a feature check is 4,470 people, and their null DPD matches the customer row.

Layer 2 can quote the stored collector card. It cannot accept, override, or dispatch.

Runner: `python scripts/run_layer2_benchmark.py` writes `out/benchmark_answers.csv`. Pin check: `python scripts/test_layer12_connect.py`.

---

## 6. Layer 3 — shared features and text evidence

**Status:** phases 1–4 done. The same function feeds the saved parquet and the live card.

```text
compute_features(golden_id, as_of, knowledge_cutoff, source_snapshot_id, definition_version)
```

`as_of` and `knowledge_cutoff` for this release are 2026-09-28. `source_snapshot_id` is the Layer 1 release id. The saved file is labeled current reconstruction. It is not a leakage-safe training row. `historical_features_enabled` stays false.

### Features in `feature_set_v1`

Written to `out/features/feature_set_v1/person_current.parquet` and `FEATURE_RELEASE.json`. 1,041,604 people. Each value carries coverage: known, unknown, or not applicable.

| Feature | Rule |
|---|---|
| `max_current_dpd` | `max_dpd_primary_open`. Unknown stays null. |
| `overdue_cad`, `overdue_usd` | Primary currency only. Never added together. |
| `outbound_attempts_7d`, `outbound_attempts_30d` | Same windows as Layer 1. System events stay out. |
| `rpc_30d` | Outcome-code right-party count. |
| `prior_rpc_rate_30d` | `rpc_30d / attempts_30d`. Denominator 0 yields null. |
| `n_open_cases` | Empty outcome. Not a sum of overdue. |
| `worst_open_case_id` | Representative open case on the customer row. |
| `n_active_plans` | Zero means none were found. |
| `promise_break_count_prior` | Broken, resolution on or before the as-of date. The promise being decided is excluded. |
| Stop flags | Copied as hard context. The ranker may not override them. |

Parity: two calls, same values. Quebec broken-promise people remain 4,470, and null DPD matches the customer row.

Salary timing, paid-to-due ratio, and similar diagnostics stay out of `feature_set_v1`. Salary stops at August 2026, and historical account ownership is not certified.

### Text

Allowlist only: income disruption, dispute, resolution preference, cease request, evidence quality. Customer, agent, third party, and IVR stay apart. An agent sentence does not become a customer admission. Spans store offsets, source hash, and extractor version. Protected-topic spans are dropped. Edited notes (38,043 with `last_edited_ts`) get known time unknown: they can appear on a current explanation and cannot enter a historical training row.

Precision and recall on the 500 public note labels and 500 transcript labels, written to `text_scores.json`. Those labels are not repayment targets.

| Class | Notes P / R | Transcripts P / R |
|---|---|---|
| Income disruption | 1.00 / 0.58 | 0.99 / 0.42 |
| Dispute | 1.00 / 0.63 | 1.00 / 0.82 |
| Resolution preference | 0.86 / 0.51 | 1.00 / 0.70 |
| Cease request | 0.50 / 1.00 (4 notes) | 0.21 / 1.00 (5 transcripts) |

Cease on a transcript is rare, and the phrase also appears on rows the public label left false. A cited disruption shows the id and the quoted span. The feature file has none of the protected field names.

### Voice

Profiled, then left out of the ranker. 2,000 files, 47.38 hours, 1,686 at 8 kHz, 314 at 16 kHz, 593 mono, 1,407 stereo, PCM16, transcript id on every row. The profile is on the feature release. There is no audio column on the feature schema. Accent, emotion, and voice embeddings do not enter the card.

---

## 7. Layer 4 — the decision card

**Status:** phases 5–8 done. Phase 9 is waiting on purpose. The card is the product.

Contracts: `contracts/decision_card.yaml`, `contracts/feature_registry.yaml`. A card with a missing feature-set version is refused. Visible text that contains a score, a protected attribute, a vulnerability type, or `test_cell` is refused. A hold card with a phone number on Reach them is refused. A digital action names a queue or nobody, not a collector.

Stored on the item, and not printed in full: release id, as-of date, feature-set version, identity rule version, policy version, `test_cell`. `test_cell` is stored on accept and cannot be overridden.

### Behaviour that is in the code

- Cease, deceased, bankruptcy, or consumer proposal → hold, empty reach line, insolvency queue. National DNCL does not create that hold.
- Action order: eligible hardship, one contact, wait after three or more prior breaks with no eligible programme, incident hold.
- `HP-LOAN-RED3` uses the fields: 50% for 3 months, version `2026.1` when it covers 2026-09-28. Vulnerability does not change Do this.
- A payment incident can hold. It does not mark the account paid.
- Attempt cap quoted from `POL-COLL-001` §5.2 is 3. At the cap, Reach them is not another call.
- Hour from the recomputed September right-party table: 18:00. `channel_v2` is the channel in that same Layer 2 query.
- Unknown time zone is marked not for the dialer. `contact_scheduling_enabled` stays false.
- Agent selection uses shift, language, certification, and capacity. No random agent. An unstaffed 09:00 keeps 18:00 and the card says so.
- Branches are full next cards. A proposal disclosure replaces the card before another payment sentence.
- Accept stores the four lines, the release, the policy version, and `test_cell`. A second accept does not create a second row. Override with no reason leaves the card. Override with a reason rewrites the later lines. A later cease invalidates before send.
- One simulated row per execution key. Accept does not create a dialer row.

The illustrative story (Ryan Mitchell, payroll 9 days late, two broken promises, one attempt already used) lives in `fixtures/ryan.decision.fixture.json`. The live demo uses a `golden_id` that exists in `c360_customer`: `crm_anchored`, an open case, a known time zone, two broken promises. Dossier and Signal show the same four lines. A ceased customer shows a hold with an empty reach line on the same plate. The 2,842-case coverage line is on the card when money is mentioned. The live Quebec file used in one check was outside the RED3 facts, so its sentence is a call, not the plan offer.

Desk case used in the demo script: **CS-2026-918993**.

> Call about the broken promise at 18:00. This file is yours.  
> Do this: the last promise broke. Ask for a date and an amount.  
> Reach them: primary phone, 18:00 local, attempt 2 of 3. Not for the dialer.  
> You: the collector on this shift stays on the file.

Recording "Consumer proposal" replaces that stored card:

> Hold. Do not call. Leave the file.  
> Do this: Stop. No email, no SMS, no other number.  
> Reach them: no contact on this card.  
> You: Insolvency queue. Nobody calls this file.

The stage that moved is the gate. National DNCL did not create this hold.

Code: `layer4/card.py`, `eligibility.py`, `reach.py`, `policy.py`, `quote.py`, `value.py`, `accept.py`, `brief.py`, `load.py`, `demo.py`. Tests cover the card, eligibility, reach, gates, accept, value, and the brief.

---

## 8. What was left unbuilt on purpose

Phase 9. These wait until the rules card is the one the collector already trusts.

| Item | Why it waits |
|---|---|
| Ranker inside `test_cell` | It may choose only among actions the gate already allows. It cannot change the gate lines. |
| Retrain from overrides | Count which slot collectors reject, then edit that rule first. |
| Promise-break model | Prior-break rates justify the wait rule. They are not a calibrated score. |
| Point-in-time training vectors | Arrival times for edited notes and historical roles are missing. Gate B stays false. |
| Salary and payday as decision inputs | This extract has no matured promise due before the stated income date. |
| Full-book solver | One file is first. Shared budgets need a measured queue. |
| Agent assist, post-call summary, QA as decision makers | They may read the card and the transcript. They do not choose the action. |
| AWS, a production outbox, a live contact | This slice runs locally. Dispatch stays simulated. |

The branch can train and score an XGBoost right-party model and compare it with an hour-of-day table. That path predicts contact, not the next action, and it is separate from the bank's supplied risk bands. The written AUC and Brier comparison is not in the branch yet, so those numbers stay off the slides.

Contact-model baseline, when the scorer has been run: right-party contact on a later time window, compared with an hour-only rule and with a recent answer rate. A contact score is not a repayment uplift.

---

## 9. Evidence that changed the design

From the full-data analysis summarized in `frontend/RESEARCH-NOTES.md`. These are observational. They are not a claim that changing the outreach channel would change repayment.

**Promise-creation channel** (resolved promises only). Web versus call:

| Comparison | Web episodes | Call episodes | Web broken % | Call broken % |
|---|---:|---:|---:|---:|
| Raw | 6,071 | 172,161 | 33.93 | 43.49 |
| Adjusted, 32 shared strata | 5,607 | 138,995 | 34.99 | 40.08 |

Adjustment: product × DPD band × prior-break group × policy/time epoch, strata with at least 20 episodes per channel. The adjusted web-minus-call difference is −5.09 percentage points. Customer mix explains part of the gap. Promise-creation channel is the channel the customer used to make the promise. It is not the outreach channel.

**Prior broken promises.** One prior break versus none: raw broken-promise rate +10.6 points. After standardization (89 shared strata) the rates are 40.6% versus 41.7%, a small reversal. That is a composition result, not proof that a prior break improves repayment.

Broken-promise rates after 0, 1, 2, and 3+ prior breaks — 40.1%, 50.7%, 59.8%, 69.3% in the decision plan, and kept rates 56.31%, 45.01%, 35.82%, 27.25% in the feature plan — are why the wait rule exists after three breaks when no programme is eligible. They are not a model score on the card.

The patterns drawer in the fixture UI shows these aggregates. It does not select peers for the open customer.

---

## 10. Frontend

Two ways to open the workbench.

**Fixture preview.** No dataset. `npm --prefix frontend run dev`, then http://127.0.0.1:4173. People, balances, quotes, and capacity in `frontend/src/model.js` are synthetic. The patterns drawer shows the measured aggregates above. Workflow tests cover digital routing, evidence holds, approval, payment invalidation, and contact holds. This mode never calls the API.

**Live desk.** `python -m frontend.server` on port 8770. http://127.0.0.1:8770/ and http://127.0.0.1:8770/dossier.html. `src/live.js` reads `GET /api/work` and `GET /api/decision` and posts accept, override, and outcome back to the stored card. The fixture planner does not run in this mode. An override with an empty reason leaves the card. The server needs the Python dependencies and the published gold release.

Demo path, about five minutes, is written out in `docs/final-deck-copy.md`: ask the book for the best right-party hour, open CS-2026-918993, accept, then record a consumer proposal and show the hold. Practice the disclosure on a second file. Recording it on CS-2026-918993 replaces that stored card.

---

## 11. Claims that are not safe yet

These are open, and the deck copy already flags them.

1. **Vulnerability and agent eligibility.** The card does not print a vulnerability type. A vulnerability flag can still change who is allowed to take the file (`layer4/load.py`, certification requirement). That is not the same as keeping the flag out of the decision. Say that plainly until the read is removed from selection.
2. **Contract file versus live pin.** The desk and the card consumers read `layer1-asof-2026-09-28-r2`. `contracts/layer1-golden-contract.json` still says `preview-current-book-v4`. Those have to name the same release before release consistency is finished.
3. **Contact-model metrics.** Leave AUC and Brier off any slide until the scorer has written them.
4. **Quebec question wording.** "How many people in Quebec have broken a promise?" is the wrong sentence for the live desk. It counted 219,555 Quebec customers.
5. **Cure and roll.** No deployment measurement. The channel chart is about promise-creation channel, not proof of an intervention.
6. **Layer 1 producer.** This repository has the contract, the consumers, the identity and publish code under `layer1/`, and the r2 progress record. The submitted tree has to include the executable producer and its run instructions before the pipeline is described as theirs on stage. Confirm that against the branch that is actually submitted.

The visible contract has `release_id`, a manifest, and schemas. Owner, refresh, quality-rule, and allowed-use sections have to live in the contract file, not only on a slide. Allowed uses on the customer contract are collections servicing, analytics, and this hackathon. Forbidden uses include marketing selection, scoring on protected attributes, a collections contact under a stop flag, treating National DNCL as a collections stop, and denying hardship by postal area.

---

## 12. Repository map

| Path | What it is |
|---|---|
| `layer1/` | Identity, bronze checks, gold publish |
| `layer2/` | Answering engine, DuckDB connection, gold person reads |
| `layer3/` | Feature definitions, text extraction, feature publish |
| `layer4/` | Gate, action, contact, route, branches, accept |
| `frontend/` | Fixture prototype and the Python API host |
| `contracts/` | Customer, card, feature, and product contracts |
| `fixtures/` | Ryan decision fixture and interface fixtures |
| `scripts/download_maple_data.ps1` | Fetch the dataset |
| `scripts/run_layer2_benchmark.py` | Write `out/benchmark_answers.csv` |
| `scripts/test_layer12_connect.py` | Check the Layer 1 pin and gold reads |
| `maple_data/` | Local dataset. Not committed |
| `out/` | Generated release, features, and benchmark output. Not committed |

### How to run

```powershell
python -m pip install -r requirements.txt
.\scripts\download_maple_data.ps1
python scripts/test_layer12_connect.py
python scripts/run_layer2_benchmark.py
python -m frontend.server
```

Open http://127.0.0.1:8770/. The fixture-only UI is `npm --prefix frontend run dev` at http://127.0.0.1:4173 and does not need the dataset.

### Where the specifications live

| Document | Contents |
|---|---|
| `docs/layer1-plan.md` | Identity design, measured defects, publish grain, quality rules |
| `docs/layer2-plan.md` | Every released question, the SQL, the documents, the refusals |
| `docs/layer12-connection.md` | What stays on bronze, what moves to gold, the release pin |
| `docs/LAYER34_IMPLEMENTATION_PLAN.md` | Feature function, text, voice, card phases |
| `docs/layer3-agent-decision-plan.md` | Combination rule, states, Ryan walkthrough, done-when list |
| `docs/DATA_SCHEMA.md` | Table catalog and columns |
| `docs/DATA_QUALITY_REPORT.md` | Measured quality rules on release r2 |
| `docs/final-deck-copy.md` | Slide copy, five-minute demo, judge answers |
| `progress.md` | Phase-by-phase done list as of 4 October 2026 |
| `frontend/RESEARCH-NOTES.md` | Channel and prior-break aggregates |
| `frontend/README.md` | Fixture boundaries and how the live host differs |

---

## 13. Done when, for the card

1. A file has one sentence, one reach line, one assignment, and the if-list.
2. A no-answer rebuilds contact and route and leaves the action.
3. A proposal rebuilds all three into a hold with an empty reach line.
4. Three or more breaks, with the programme refused, compose a wait with no agent.
5. Vulnerability changes You and leaves Do this.
6. Override does nothing without a reason. An unstaffed hour reverts.
7. Two rooms show the same item. The item cites the policy id and version.
8. The card shows no score, no protected attribute, and no experiment arm.

Phases 1–8 in `progress.md` are marked done against that list. Phase 9 stays unbuilt. Scheduling stays off. The item the collector sees is the rules champion.
