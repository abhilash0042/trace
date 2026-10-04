# Layer 1 progress

🟢 done · 🔴 still to do before 9 AM

Updated: 4 October 2026, 01:28 IST

Window: 1:00 AM to 9:00 AM. The work below is about 6 hours, so there is room to rerun a check if one step is slow.

The database already has the Golden IDs and the 23 tables in the schema. This list only corrects columns that are wrong or empty, then republishes them. Account ids stay the raw ids in the schema. Golden IDs stay the same.

## File to submit at 9 AM

Submit these two together:

- `out/CURRENT.json`
- the folder `out/layer1-asof-2026-09-28-r2/`

`out/CURRENT.json` is the pointer. The Golden IDs and the rows are the parquet files in that folder. Do not send `out/layer2_preview/`. Do not send tonight’s folder `out/layer1-asof-2026-09-28/` as the finished database.

## Done

- 🟢 Bronze checked: 31 tables, 68,162,322 rows. Contracts match the 23 products.
- 🟢 Golden IDs: 1,001,072 CRM people, salt unchanged. Phone and name rules added 71,795 links, 25,640 review, 14,892 product-only. Bridge conflicts were not overridden.
- 🟢 Bureau, cases, contacts, promises, notes, transcripts, and the six history files are already written. Card balances 726,875,516.93 CAD. Income status is filled. No-history month counts are empty.
- 🟢 The earlier pointer’s rows remain in `out/layer1-asof-2026-09-28/`. That folder is the previous release.

## Do before 9 AM · about 6 hours

- 🟢 Attempts. Inbound and system rows are not attempts. The source has no blank direction, so no attempt flag was left empty. 1,877,799 attempt rows. `attempts_7d`, `attempts_30d`, and `last_attempt_ts` were recomputed.
- 🟢 Right-party contact. `rpc_30d` and `last_rpc_ts` use the outcome-code list (`counts_as_rpc`). 396,704 right-party rows.
- 🟢 Contact hour and SMS. 20,779 hour disagreements and 12,871 SMS conflicts, matching the contact rows. A link-paid SMS is not a payment.
- 🟢 Event customer versus case customer. The rule is in place. In this data the two Golden IDs never disagreed, so no contact was moved. Offer rows that could not take one program version are in `review_queue`, and `n_review_events` counts those a person can own.
- 🟢 Notes and transcripts. A row is attached or quarantined, not both. Notes: 755,368 attached, 5,226 quarantined. Transcripts: 24,958 attached, 42 quarantined. No quarantined note or transcript still had a known person, so `n_quarantined_events` is 0.
- 🟢 Unlinked cases. 24 cases with two candidates are in `review_queue`. Cases with no candidate stay in `quarantine`.
- 🟢 Offers. 11,857 active plans on 11,811 people, from the one program version that contains the offer time. 8,067 offers with zero or several versions are in review. A customer with zero plans was checked and has none.
- 🟢 Pointers on the customer row. `lineage_ref` is `identity_map:` plus the Golden ID. `contact_constraint_ref` names the stop flags on that row. National DNCL stays its own flag. `bureau_dfi0812_flag` is empty on every row.
- 🟢 Quality rows. The release records attempts, offers, event disposition, card balance, open overdue, income, and open book as an empty outcome. It says which plan rules were not measured. `bureau_dfi0812_flag` is empty because the bureau file has no such column.
- 🟢 Published `out/layer1-asof-2026-09-28-r2/` and pointed `out/CURRENT.json` at it. Same 1,001,072 CRM Golden IDs. 1,041,604 customer rows, 134 columns. All 23 products opened from that pointer.

## Left out of the 9 AM file

These are not required for the schema the next team joins on. They are not in the 6 hours.

- New tables that are not in `contracts/products.yaml`: source person, allocation file, model scores, case-assignment history, and the reference registries.
- Renaming account ids to `CARDS:` / `LENDING:` / `DEPOSITS:` prefixes.
- Copying note text and transcript files into the release. The pointers stay ids. The text stays out of the customer row.
- Splink, Gate B historical features, and contact scheduling. Those flags stay off.
- The long fixture list, the extra command-line stages, and scoring every benchmark label.

# Layer 3 and Layer 4

As of 2026-09-28. Reads `layer1-asof-2026-09-28-r2`. The card is the product. Phase 9 stays unbuilt on purpose.

The live plate is one sentence: call the primary phone at 18:00. Dossier and Signal show that same sentence. The hour was recomputed: 18:00, 62.1% right-party, 17,712 September outbound calls. That rate is not printed on the card.

## Phase 1. Freeze the card

- 🟢 `contracts/decision_card.yaml`
- 🟢 `contracts/feature_registry.yaml`
- 🟢 Stored pin: release id, as-of, feature-set version, identity rule version, policy version, `test_cell`
- 🟢 A card with a missing feature-set version is refused
- 🟢 Visible text refuses a score, a protected attribute, a vulnerability type, and `test_cell`
- 🟢 A hold card with a phone number on Reach them is refused
- 🟢 A digital action names a queue or nobody, not a collector

## Phase 2. One feature function

- 🟢 `compute_features(golden_id, as_of, knowledge_cutoff, source_snapshot_id, definition_version)`
- 🟢 Same formulas for the saved parquet and the live card
- 🟢 `max_current_dpd`, `overdue_cad`, `overdue_usd` stay separate, null DPD stays null
- 🟢 `outbound_attempts_7d`, `outbound_attempts_30d`, `rpc_30d`, `prior_rpc_rate_30d` (null when the denominator is 0)
- 🟢 `n_open_cases` from an empty outcome, `worst_open_case_id`, `n_active_plans`
- 🟢 `promise_break_count_prior` on or before the as-of date
- 🟢 Stop flags copied as hard context
- 🟢 Coverage beside each value: known, unknown, or not_applicable
- 🟢 `out/features/feature_set_v1/person_current.parquet` and `FEATURE_RELEASE.json` (1,041,604 people)
- 🟢 Parity: two calls, same values
- 🟢 Quebec broken-promise people still 4,470, and null DPD matches the customer row

## Phase 3. Text evidence

- 🟢 Allowlist only: income disruption, dispute, resolution preference, cease request, evidence quality
- 🟢 Customer, agent, third party, and IVR stay apart
- 🟢 Span offsets, source hash, extractor version
- 🟢 Protected-topic spans dropped
- 🟢 Edited notes get known time unknown
- 🟢 Precision and recall on the 500 note labels and 500 transcript labels, written to `text_scores.json`
- 🟢 A cited disruption shows the id and the quoted span
- 🟢 The feature file has none of the protected field names

Notes, per class: income precision 1.00 recall 0.58; dispute 1.00 and 0.63; resolution preference 0.86 and 0.51; cease 0.50 and 1.00 (4 notes). Transcripts: income 0.99 and 0.42; dispute 1.00 and 0.82; resolution preference 1.00 and 0.70; cease 0.21 and 1.00 (5 transcripts). Cease on a transcript is rare, and the phrase also appears on rows the public label left false.

## Phase 4. Voice

- 🟢 Profile from `voice_samples`: 2,000 files, 47.38 hours, 1,686 at 8 kHz, 314 at 16 kHz, 593 mono, 1,407 stereo, PCM16, transcript id on every row
- 🟢 Profile written on the feature release
- 🟢 No audio column on the feature schema

## Phase 5. Gate, then the action

- 🟢 Cease, deceased, bankruptcy, or consumer proposal becomes a hold with an empty reach line
- 🟢 National DNCL does not create that hold
- 🟢 Action order: eligible hardship, one contact, wait after repeated breaks, incident hold
- 🟢 Three prior breaks and no eligible plan: Wait. Do not call. No agent today.
- 🟢 `HP-LOAN-RED3` uses the fields: 50% for 3 months, version `2026.1` when it covers 2026-09-28. The 2025.1 description says 60% for 2 months. The fields still say 0.5 and 3.
- 🟢 Vulnerability does not change Do this
- 🟢 A payment incident can hold. It does not mark the account paid

The live Quebec file was not inside the RED3 facts, so its sentence is a call, not the plan offer.

## Phase 6. Reach them, and You

- 🟢 Attempt cap quoted from `POL-COLL-001` §5.2 is 3
- 🟢 At the cap, Reach them is not another call
- 🟢 Hour from the recomputed September right-party table: 18:00
- 🟢 `channel_v2` is the channel in that same Layer 2 query
- 🟢 `INC-0923` does not zero 28 Sep unless a capacity row says so
- 🟢 Unknown time zone is marked not for the dialer
- 🟢 `contact_scheduling_enabled` stays false
- 🟢 Agent on shift, language, certification, capacity. No random agent
- 🟢 Vulnerability changes You only, and the type is not printed
- 🟢 Hold, wait, and email have no collector. No match names a queue
- 🟢 An unstaffed 09:00 keeps 18:00

## Phase 7. Branches, then accept

- 🟢 Branches are full next cards. A hold branch has an empty reach line
- 🟢 A proposal disclosure replaces the card
- 🟢 Accept stores the four lines, the release, the policy version, and `test_cell`
- 🟢 Override with no reason leaves the card
- 🟢 Override with a reason rewrites the other lines
- 🟢 A later cease invalidates before send
- 🟢 One simulated row per execution key. Accept does not create a dialer row
- 🟢 Layer 2 can quote the card and cannot dispatch

## Phase 8. One real file

- 🟢 A `crm_anchored` golden id with an open case, a known time zone, and two broken promises
- 🟢 Ryan stays in `fixtures/ryan.decision.fixture.json`
- 🟢 Dossier and Signal show the same four lines
- 🟢 A ceased customer shows a hold with an empty reach line, on the same plate
- 🟢 Accept, then a cease flag, and simulated dispatch does not run
- 🟢 The card shows no score and no experiment arm
- 🟢 The 2,842-case coverage line is on the card because money is mentioned

Open `http://127.0.0.1:8770/dossier.html` and the desk at `http://127.0.0.1:8770/`. Both read the stored card. The hour rate is not printed.

## Phase 9. Waiting

- ⏸ Ranker inside `test_cell`
- ⏸ Retrain from overrides
- ⏸ Promise-break model
- ⏸ Point-in-time training vectors
- ⏸ Salary and payday as decision inputs
- ⏸ Full-book solver
- ⏸ Agent assist, post-call summary, QA as decision makers
- ⏸ AWS and a live contact
