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
