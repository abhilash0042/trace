# Data quality report

Release `layer1-asof-2026-09-28-r2`. Business date 28 September 2026. Source archive SHA-256 `450703a5f5f131c1bca656ea4933b88aa8761d708369bdba5e4ed36dd7a932db`.

Bronze matched the pinned catalog: 31 tables, 68,162,322 rows. The published book is 1,041,604 people, one row each. Gate A passed. Gate B and contact scheduling stay off.

Rules overlap. The counts below are not added into one defect total.

## How a defect is handled

A repair keeps the raw value and the method in `id_repair`. A row that still has no single owner goes to `quarantine` and stays inside the reconciliation total. Two candidates go to `review_queue`. Null stays null. CAD and USD stay in separate columns. Two people on one account stay two people.

## Issues, counts, and handling

| Issue | Records affected | What we did |
|---|---:|---|
| Snapshot customer id one character off CRM (`KEH-8493` beside `KEH-8490`) | 249,817 ids on 328,891 rows | Repaired 246,750 ids that had exactly one valid partner on the same account. 3,067 ids with no partner are quarantined. |
| Case customer ref not in CRM | 10,365 cases | Repair only from an owner of that case's own accounts, observed on or before the case open date. The published release left 2,818 quarantined and 24 in review (2,842 unlinked). Their overdue, 6,404.69 CAD, is not in the customer total. Linked open overdue is 78,520,843.19 CAD. |
| Contact CRM id null | 26,704 | Filled from the repaired case where that case has one customer. |
| Contact CRM id not in CRM | 75,500 | Inherited the case customer. 74,799 of these are the same corruption as the case. A nearby stranger is not used. |
| Contact case id with a trailing `X` | 26,864 of 2,688,337 (0.999%) | DC-COLL-001's "orphans under 1%" line passes. The count is still repaired: 25,922 unique cases of the same customer. The customer anchor is required. Without it the same stub hits two to four cases. 19,359 contacts remain quarantined for every unresolved reason combined. |
| Promise, note, and transcript CRM id not in CRM | 6,744 / 21,592 / 695 | Inherited the repaired case customer. Published residuals: 1,667 promises, 5,226 notes, 42 transcripts quarantined. |
| Case `account_ids` in three formats | 17,664 bare ids, 650 semicolon lists, 348,915 JSON arrays | Parsed all three. All 379,229 members exist in the account registry. |
| `channel` renamed to `channel_v2` | 19,463 rows | `coalesce`. |
| System and inbound rows sitting in contact history | 483,975 system/internal; 313,554 inbound | Not attempts. 1,877,799 attempt rows. Blank direction did not occur. |
| Null days past due | Snapshot 1,005,143; cards 52,734; loans 32,179. Published account registry: 207,340 where DPD applies | Left null. Null is not current and not zero. |
| Stored delinquency bucket disagrees with DPD | 3,807 open cases | Both values kept. Metrics name the field they use. |
| `cure_flag` disagrees with `outcome = cured` | 8,000 cases | Both kept. Open book is an empty outcome: 96,000 source cases. `case_status = open` is 86,059 and is not the open book. |
| Province aliases and blank province | 10,689 aliases, 2,007 blanks | Aliases mapped. Blanks stay unknown. |
| `dob_raw` text differs from the ISO birth date | 405,432 CRM rows | Matched on the parsed day. |
| Transaction return columns empty | 12,401,924 | Not used as NSF. |
| Bureau score empty; no DFI-0812 column | 72,021 current scores empty; 246,261 history scores empty | Score stays null. `bureau_dfi0812_flag` is null on all 1,041,604 people. |
| Program id is not unique; section text is not a document id | 8 programs, 18 rows | The version whose dates contain the offer time wins. `HP-LOAN-RED3` 2025.1 prose says 60% for 2 months; the fields say 0.5 and 3. The fields win. 2026.1 covers this as-of date. |
| Duplicate CRM records | 18,496 national-id pairs; 5,950 duplicate hints | Same hash and no birth-date conflict links. A conflict goes to review. |
| Phone and name-plus-birth-date point at different people | Cards 244, loans 664, deposits 366 | Review. Neither rule wins. |
| Masked card phones; ambiguous card birth dates | 322,084 masked phones; 199,404 ambiguous dates | A masked phone is never an auto-link. |
| Dictionary says 13 months and monthly snapshots | Transactions run 2016-04 to 2026-09. Snapshots are quarter-end | Documented. Not treated as a monthly history. |
| Two valid CRM ids on one account | 42,092 accounts | Role, not a merge. Joint holders and co-borrowers stay other people. |
| Contact hour disagrees with the timestamp | 6,384 of 825,236 outbound calls in the source audit. Published contact rows: 20,779 | Hour taken from the timestamp. Counted on the person as `n_hour_repaired`. |
| SMS undelivered and also clicked or link-paid | Source audit 2,234 rows, 736 also link-paid. Published rollup 12,871 | Flags kept. Link-paid is telemetry, not a ledger payment. |
| `plan_payments_due` equals the plan term | 20,491 of 20,491 accepted plans | Not used as elapsed instalments. |
| Resolved promise with no contact | 4,045 of 204,369 | Contact left null. |
| Note edited after it was written | 38,043 notes | Known time stays unknown unless an arrival time exists. |
| No salary history | 541,604 people on the published row. 152,541 of 204,369 resolved promises had none on the raw CRM key before repair | `no_history` means unknown. Month counts stay empty, not zero. A missing September 2026 row is not a gap. |
| Offers with no single program version | 8,067 offers in review. 11,857 active plans on 11,811 people | Zero or several versions are not guessed. Zero on the customer row means none were found. |
| Empty `record_hash` | Customers 1,020,000; contacts 2,688,337; cases 367,229 | A content hash is for replay only. |

## Reconciliation

| Source | Attached | Quarantined | Review |
|---|---:|---:|---:|
| Contacts, 2,688,337 | 2,668,978 | 19,359 | 0 |
| Promises, 238,815 | 237,148 | 1,667 | 0 |
| Notes, 760,594 | 755,368 | 5,226 | 0 |
| Transcripts, 25,000 | 24,958 | 42 | 0 |
| Cases, 367,229 | 364,387 in `case_registry` | 2,818 | 24 |

Quarantine file: 32,179 rows. That is the 3,067 snapshot ids, 19,359 contacts, 2,818 cases, 1,667 promises, 5,226 notes, and 42 transcripts. Review queue: 75,387 rows.

Identity on the customer row: 1,001,072 `crm_anchored`, 25,640 `review_pending`, 14,892 `product_only`. Card balance used as a publication gate: 726,875,516.93 CAD.

Income on the customer row: `no_history` 541,604, `stale` 96,917, `fresh_no_gap` 209,683, `fresh_gap` 193,400.

## What this release does not certify

Historical feature families are not certified. Contact scheduling is off. Snapshot rows are quarter-end states. Salary on the customer row stops at August 2026. Offer versions, model scores, and case-assignment history are not products in the 23-table contract. The bureau file has no DFI-0812 column.
