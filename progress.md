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
