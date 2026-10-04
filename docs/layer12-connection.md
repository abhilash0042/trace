# Connect Layer 1 and Layer 2

Layer 1 is published. Layer 2 still reads the raw CSVs. This plan joins them without changing the scored answers.

**Release:** `layer1-asof-2026-09-28-r2`  
**Status:** `valid`. Gate A is on. Gate B is off. Contact scheduling is off.  
**As-of:** 2026-09-28  
**Pin:** `out/layer1-asof-2026-09-28-r2/RELEASE.json`  
**Source archive:** SHA-256 `450703a5f5f131c1bca656ea4933b88aa8761d708369bdba5e4ed36dd7a932db`

---

## 1. What each layer is

**Layer 1** is the identity and the customer row. `c360_customer` has 1,041,604 people, one row per `golden_id`. Cases, accounts, contacts, and promises hang off that id. Money is already summed once per person. CAD and USD stay apart. Null days past due stay null.

**Layer 2** is the answering function in `layer2/`. It does not write SQL from the model. A question picks a registered statement, a document, or a refusal. Those statements still read `maple_data/maple_collections_release/data/` through `layer2/connect.py`.

The two layers meet at `golden_id`. They do not meet by renaming the raw tables.

---

## 2. What the published release contains

| Product | Rows | Grain | Layer 2 uses it for |
|---|---:|---|---|
| `c360_customer` | 1,041,604 | one person at 2026-09-28 | person questions, workbench lists |
| `golden_person` | 1,041,604 | same people, name and province | profile only |
| `identity_map` | 2,993,661 | source key → `golden_id` | attaching a raw key |
| `case_registry` | 364,387 | one repaired case | case → person |
| `promise_event` | 237,148 | one promise | person and case on the promise |
| `contact_event` | 2,668,978 | one contact | person and case on the contact |
| `account_registry` | 1,844,500 | one current account | person money already rolled into `c360_customer` |
| `account_state` | 12,569,692 | one account, one snapshot date | not for exam roll rate. Gate B is off |
| `quarantine` | 32,179 | excluded source row | coverage line |
| `review_queue` | 75,387 | unresolved decision | coverage line |
| `unmatched` | 518,884 | refused source person | almost all bureau subjects with no deposit CIF |

Identity on the customer row: 1,001,072 `crm_anchored`, 25,640 `review_pending`, 14,892 `product_only`.

`RELEASE.json` limitations that Layer 2 must print, not paper over:

- Historical features are not certified.
- Contact scheduling is off.
- Snapshot rows are quarter-end states, not a monthly history.
- Salary on the customer row stops at August 2026. A missing September row is not a gap.
- `bureau_dfi0812_flag` is null. The bureau file has no DFI-0812 column.
- 2,842 cases stayed unlinked. Their overdue is not in the customer total. Linked open overdue is 78,520,843.19 CAD. Unlinked open overdue is 6,404.69 CAD.

---

## 3. Why the exam SQL cannot move onto the gold files

The benchmark scores raw populations. The gold files are a narrower serving model. Pointing the current statements at them changes the denominator.

Measured on this release:

| Exam population | Raw rule | Gold | Gap |
|---|---|---|---|
| Open book | `outcome IS NULL` = 96,000 | 95,981 empty outcomes in `case_registry` | 19 open cases never published. 2,842 cases are absent entirely (367,229 source cases − 364,387) |
| Case status open | 86,059 | 86,042 | same exclusion |
| Outbound calls | 825,236, right-party 393,271 | `contact_event` has no direction. `is_attempt` is 1,877,799. `channel_clean = call` is 1,030,505. `is_rpc` is 396,704 | not the exam population |
| Promises | due date, agent, prior breaks, amount paid | `promise_event` has status, created date, resolution date, `golden_id`, `case_id` only | kept 108,998, broken 86,230, open 33,000, partially kept 7,490, cancelled 1,430. The rate columns are gone |
| Card delinquency | product, `account_status IN ('active','blocked')`, snapshot 2026-09-28 | `account_registry` has family, open flag, DPD, balances. No product, no status, no snapshot date | cannot answer BQ-012 |
| Roll rate | `account_monthly_snapshot` month ends | `account_state` exists, Gate B `historical_features_enabled` is false | do not use it for a scored roll rate |
| Transcript | file path and call time | `transcript_ref` is an id, a person, and a case | the text still comes from the voice files |

`c360_customer` also stores attempt and promise **counts** for fixed windows (`attempts_7d` is `[2026-09-22, 2026-09-29)`, `ptp_*_12m` is `[2025-09-29, 2026-09-29)`). Those are person totals. They are not the September call-rate query and they are not a broken-promise rate by site.

---

## 4. The connection

One DuckDB connection. Two schemas. One release check.

```text
bronze.*     raw CSVs and the monthly snapshot parquet. Exam SQL stays here.
gold.*       parquet files named in RELEASE.json.
```

`layer2/connect.py` loads both. It refuses to start unless:

1. `out/CURRENT.json` points at `layer1-asof-2026-09-28-r2`.
2. `RELEASE.json` `status` is `valid` and `gate_A` is true.
3. `source.archive_sha256` matches the pin in this plan.
4. `c360_customer` row count is 1,041,604.

Bronze views keep the names the statements already use: `promises_to_pay`, `collections_cases`, `contact_history`, `card_accounts`, `loan_accounts`, `deposit_accounts`, `agents`, `call_transcripts`, `account_monthly_snapshot`.

Gold views use the product names: `c360_customer`, `case_registry`, `promise_event`, `contact_event`, `identity_map`, `account_registry`, `quarantine`, `review_queue`.

### What moves, and what stays

| Question kind | Read | Why |
|---|---|---|
| Policy, script, regulation | documents, unchanged | no table |
| Refusal | unchanged | no rows |
| Latest call on a case | bronze `call_transcripts`, then confirm `case_id` exists on `case_registry` | text is not in the gold file. An unknown case is a coverage line, not a guessed transcript |
| Metric formulas in `answer.py` and `windows.py` | bronze, same SQL | the scorer expects those populations |
| A person, their accounts, their open book, their stops | `c360_customer` only | money is already one row |
| "Customers in Quebec, 60 or more days past due, with a broken promise" | `c360_customer` + `case_registry` + bronze `promises_to_pay` | the workbench query in the Layer 2 plan joins `promises_to_pay` for status. Gold has no due date and no prior-break count. Use `case_registry.dpd`, not `current_dpd`. Sum no dollars in that join |

### The only join Layer 2 adds to an exam statement

Attach `golden_id` after the metric is computed, and only when the answer is a list of people. Never join contacts onto a balance before the balance is one row per account.

```sql
-- case → person. Drops the 2,842 unlinked cases. Say so in the coverage line.
SELECT k.golden_id, c.*
FROM collections_cases c
JOIN case_registry k ON k.case_id = c.case_id
```

```sql
-- source key → person, when the question names a CRM id, card ref, loan ref, or CIF.
SELECT m.golden_id
FROM identity_map m
WHERE m.source_system = $system
  AND m.source_key = $key
```

Do not rebuild `c360_customer` from events. If a person total is needed, read the column. If the column's window is the wrong window, run the bronze formula and put the gold count in the coverage line as a different window.

### Coverage line, every gold-aware answer

State these when they apply. Do not change the number.

- Unlinked cases: 2,842, overdue 6,404.69 CAD left out of the customer total.
- Open book on gold is 95,981, not 96,000.
- `review_pending` people: 25,640. They are on the customer table. They are not a clean identity.
- Quarantine and review stay out of the metric. Their counts come from `quarantine` and `review_queue`.
- `contact_scheduling_enabled` is false. A question that asks who to call next is insufficient evidence, not a ranked list.
- `historical_features_enabled` is false. A roll rate still uses `account_monthly_snapshot`. The coverage line says the gold history is not certified.

---

## 5. Build order

| Step | Change | Proves |
|---|---|---|
| 1 | Write `out/CURRENT.json` with `release_id` and the directory. `connect()` reads it and registers `bronze` and `gold`. | Connection fails on a wrong release id or a wrong row count |
| 2 | Leave every statement in `answer.py` and `windows.py` on bronze | The 35 benchmark rows match the current run. No formula is rewritten in this step |
| 3 | Add `gold_person(golden_id)` that returns one `c360_customer` row plus the coverage fields: identity status, unlinked-case note, scheduling flag | A person screen cannot double-count past due |
| 4 | Rewrite the workbench list in Layer 2 section 4 onto `c360_customer`, `case_registry.dpd`, and bronze `promises_to_pay.ptp_status = 'broken'` | One row per person. Quebec filter uses `province_code` |
| 5 | For a case transcript, require the case on `case_registry` before reading the file | BQ-016, BQ-021, BQ-022 still return the same transcript id |
| 6 | Re-score the dev questions | Same answer text and same denominators as before the join |

Step 2 is the guard. If a later step changes a benchmark number, that step is wrong.

---

## 6. What this plan does not do

- It does not turn Gate B on. `account_state`, `salary_month_state`, `bureau_state`, `card_statement`, and `loan_instalment_schedule` stay available for a later certified feature pass. Layer 2 does not aggregate them into a new score.
- It does not schedule a contact. Cease, deceased, bankruptcy, and consumer proposal stay flags on the person row. National DNCL stays telemarketing only.
- It does not merge `review_pending` or `unmatched` into a cleaner identity.
- It does not treat `c360_customer.attempts_7d` as the answer to the September outbound-call question.

---

## 7. Done when

1. `connect()` opens only through `out/CURRENT.json`.
2. A query that sums `c360_customer.past_due_cad` does not join `contact_event` or `promise_event`.
3. The existing benchmark file is unchanged after steps 1–5.
4. The Quebec workbench list returns distinct `golden_id` values, and a spot check shows each id has `province_code = 'QC'`, an open case with `dpd >= 60`, and a broken promise on the bronze table.
5. The coverage line for that list includes the 2,842 unlinked cases.
