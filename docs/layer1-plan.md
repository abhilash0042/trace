# Layer 1 implementation plan

Golden records for Maple Bank, built so every later answer sits on one person, one set of accounts, and one as-of date.

**As-of:** 2026-09-28 (the dataset business date, not today's clock).  
**Deadline:** 21:00 IST, 4 October 2026. New benchmark questions drop at 19:00 IST on 4 October. Layer 2 starts after Gate A. Layers 3 and 4 start after Gate B.  
**Where it runs:** this PC, DuckDB, against `maple_data/maple_collections_release/` (already unpacked and gitignored). Every count in this plan was measured there; each check ran in under about two minutes with a 9 GB DuckDB memory limit. A Hugging Face Job is optional for publishing, not required for building.  
**Voice:** unused in Layer 1.

---

## 0. The plan on one page

**What "merge into one table" means.** The one table is `c360_customer`: one row per person at 2026-09-28. It is built by joining summaries that are already one row per person. Accounts, cases, contacts, promises, snapshots, and transactions stay in their own tables, keyed to the same `golden_id`. A raw join of all tables multiplies balances; this design makes that impossible.

**Four measured facts drive the design.**

1. **There is an account-to-CRM bridge.** `account_monthly_snapshot` and `salary_credit_history` carry both an account id and a CRM id. Through the account id, 489,270 of 550,000 card people, 304,015 of 340,000 borrowers, and 626,824 of 644,202 deposit CIFs reach a CRM id directly. No name or phone matching is needed for them.
2. **The "missing" ids are one-character corruptions.** 246,750 of the 249,817 snapshot customer ids that are absent from CRM sit on the same account as a valid CRM id one character away (`KEH-8493` next to `KEH-8490`). The same defect hits case refs. On any snapshot date, 9,600 of 10,365 orphan cases have exactly one account-anchored candidate. The publish rule keeps only an observation on or before the case open date, and that count is reprinted. Contacts, notes, transcripts, and promises inherit the case's customer, so one repair fixes the whole chain.
3. **Contact case ids carry a planted suffix.** All 26,864 contact case ids that miss `collections_cases` look like `CS-2025-768538X`: a trailing `X` and one changed digit. 25,922 resolve to exactly one case of the same customer.
4. **The exact rules are already measured against the bridge.** Unique phone agrees with the bridge 99.96–99.97% of the time, unique last name + birth date 99.70–99.92%, both together 99.98%. Those rules handle the people the bridge cannot reach.

**Expected outcome after Layer 1.**

| Population | Before repair | After this plan |
|---|---:|---:|
| Cases with no valid customer | 10,365 | Reprint after the case-open-date filter. The any-date measurement was 765 left (54 review, 711 quarantine, 9,600 repaired). Those are not the publish targets |
| Contacts with no valid customer | 102,204 | Reprint after the case repair. 5,578 was the residual before the date filter |
| Contacts with no valid case | 26,864 | Reprint. 942 was the residual before the date filter |
| Promises with no valid customer | 6,744 | Reprint. 430 was the residual before the date filter |
| Notes with no valid customer | 21,592 | Reprint. 1,310 was the residual before the date filter |
| Transcripts with no valid customer | 695 | Reprint. 11 was the residual before the date filter |
| Snapshot customer ids not in CRM | 249,817 | 3,067 |
| Card / loan / deposit people linked without fuzzy matching | 0 | bridge first, then exact rules; Splink only on the remainder |

Every repair keeps the raw value, records the method, and appears in the quality report. Nothing is silently dropped.

---

## 1. Outputs and grains

Publish one immutable snapshot under `out/<release_id>/`, plus `RELEASE.json`.

| Output | One row means | Why it has to be right |
|---|---|---|
| `source_person` | One current person per `(source_system, source_key)` | Account count is not identity evidence |
| `identity_map` | One namespaced source key → one `golden_id` | Every later join uses this |
| `golden_person` | One person, current version | Legal name, birth date, contact authority |
| `account_registry` | One current card, loan, or deposit account | Money is summed here, once |
| `person_account_role` | One person, one account, one role | Joint holders and co-borrowers stay other people |
| `case_registry` | One case, with its repaired customer | Open book and holds |
| `case_account` | One case, one member account | Case membership without fan-out |
| `contact_event`, `promise_event`, `note_ref`, `transcript_ref` | One event, with repaired customer and case | Burden and promise summaries |
| `c360_customer` | **One person at 2026-09-28** | The one table. Summaries joined 1:1 |
| `id_repair` | One repaired key: raw value, repaired value, method, evidence | Judges can audit every repair |
| `review_queue` | One pair a person still has to judge | Small margins and conflicts |
| `unmatched` | One source person we refused to link, with the reason | Visible, not dropped |
| `quarantine` | One record we could not attach, with the reason | Stays in reconciliation totals |
| `dq_results` | One rule, with denominator and affected count | The quality report is generated from this |
| `RELEASE.json` | One release | Later layers read this pointer, not the raw files |

A second process must be able to `SELECT count(*) FROM c360_customer` using only `RELEASE.json`.

---

## 2. Pin and runtime

| Item | Value |
|---|---|
| Dataset | `nuxsh/maple-collections-hackathon` |
| Zip | `maple_collections_release.zip`, `2,306,265,774` bytes |
| SHA-256 | `450703a5f5f131c1bca656ea4933b88aa8761d708369bdba5e4ed36dd7a932db` |
| Archive commit | `7e82d2eb8f09eb46547da4beb6e1c5dc9e6b108f` |
| Observed repo head | `40f1331762b2bd6b38a8c9ac4b5d6dfbf0a50b11` |
| Local copy | `maple_data/maple_collections_release/` (`MANIFEST.csv` has every file's SHA-256) |
| Engine | DuckDB, SQL files run by one Python entry point |
| Read options | CSV: `all_varchar=true, nullstr=''`. Parquet: `hive_partitioning=true, union_by_name=true`. The partition column `year` is not a business column |

Ids stay text (10-digit CIFs have leading zeros). The literal outcome code `NA` stays `NA`.

---

## 3. How the systems connect

There is no shared customer id. `src_customer_ref` equals a `crm_customer_id` for 0 card people, 0 borrowers, and 0 deposit CIFs.

| System | Person key | Id shape | Identity fields | Size |
|---|---|---|---|---|
| CRM | `customers.crm_customer_id` | `MAB-1234` | `first_name`, `last_name`, `date_of_birth`, `dob_raw`, `primary_phone_e164`, `postal_code`, `national_id_hash` | 1,020,000 rows |
| Cards | `card_accounts.src_customer_ref` | `CX1598421` | `cardholder_name_raw` (`M. DESJARDINS`, `MARTIN/MELISSA`), `cardholder_dob_raw` (`07-02-1990`), `cardholder_phone_raw` (often masked `819364xxx00`), `cardholder_postal_raw` (`J8Z6A3`) | 660,000 accounts, 550,000 people |
| Lending | `loan_accounts.src_customer_ref` | | `borrower_name_raw` (`Hélène Fournier`), `borrower_dob_raw` (`1987/04/02`), `borrower_phone_raw` (`+1 (450) 670 3480`), `borrower_postal_raw` | 404,500 facilities, 340,000 people |
| Deposits | `deposit_accounts.src_customer_ref` (CIF) | `0003647280` | `holder_name_raw` (`DESJARDINS M F`, surname first), `holder_dob_raw` (`19870402`), `holder_phone_raw` (10 digits), `holder_postal_raw` | 780,000 accounts, 644,202 CIFs |
| Bureau | `external.bank_subject_ref`, `bureau_history.bank_subject_ref` | CIF | Same CIF family as deposits | 1,000,000 subjects |
| Collections | `collections_cases.coll_customer_ref` | CRM id, copied at case open | None | 367,229 cases |

Account id prefixes: cards `C-`; loans `L-`; deposits `CHQ-`, `SAV-`, `TFS-`, `USD-`. The same ids appear in `account_monthly_snapshot.account_id`, `collections_cases.account_ids`, and `salary_credit_history.deposit_account_id`.

**Bridges that already exist in the data:**

| Bridge | From | To | Coverage |
|---|---|---|---|
| Account snapshot | `account_monthly_snapshot.account_id` | `crm_customer_id` | 585,978 / 660,000 card accounts, 361,732 / 404,500 loans, 688,148 / 780,000 deposits |
| Salary history | `salary_credit_history.deposit_account_id` | `crm_customer_id` | 500,000 deposit accounts, every CRM id valid |
| Case membership | `collections_cases.account_ids` | account registry | 379,229 members in 367,229 cases, every member found |
| Case customer | `collections_cases.coll_customer_ref` | CRM | 356,864 valid as given; 9,600 more after repair |
| Event customer | `contact_history`, `promises_to_pay`, `agent_notes`, `call_transcripts` → `crm_customer_id` and `case_id` | CRM, case | Every contact with a valid CRM id and a valid case carries the case's customer (2,560,209 of 2,560,209) |
| Bureau | deposit CIF = `bank_subject_ref`, as text | bureau | 495,420 / 644,202 CIFs. 148,782 have no bureau row |

---

## 4. Measured discoveries in detail

### 4.1 One-character id corruption in the snapshot

- 12,569,692 snapshot rows, 1,635,858 accounts, 1,153,187 distinct customer ids. 903,370 are valid CRM ids. 249,817 are not.
- Those invalid ids sit on 328,891 rows.
- 286,428 `(account_id, invalid_id)` pairs have **exactly one** valid CRM id on the same account at Levenshtein distance 1. No pair has two candidates.
- That repairs 246,750 distinct invalid ids. 3,067 invalid ids have no valid partner on any account. They are quarantined.
- The corrupted id usually appears on fewer months than its partner (`KEH-8493` on 1 row, `KEH-8490` on 10).

Repair rule: same account, valid partner, distance 1, unique. Method `snapshot_same_account_one_edit`. Keep the raw id.

### 4.2 Two valid CRM ids on one account

42,092 accounts carry two valid CRM ids across their snapshot history. Of those pairs: 6,742 share a `national_id_hash`, 2,125 are linked by `duplicate_of_crm_id`, 7,139 share a birth date, 6,638 share a last name. Most are different people (joint holders, co-borrowers, ownership changes).

Rule: two CRM ids on one account are **never** merged because of that account. The pair becomes CRM-duplicate evidence only when it also shares the national-id hash, or the birth date and last name, and then it goes through the normal CRM cluster check.

### 4.3 Case ref corruption and the cascade

- 10,365 case rows (10,361 distinct refs) have a `coll_customer_ref` that is not in CRM.
- For 9,600 of them, exactly one valid CRM id that owns one of the case's own accounts (through the repaired snapshot) is one character away. 54 have two such candidates and go to review. 711 have none and are quarantined.
- A looser check, with no account anchor, finds 6,570 of these 10,365 **rows** that are one character from at least one CRM id sharing the first 7 characters. That is an existence count, not a unique match and not a distinct-ref count. It can point at a stranger. The 9,600 figure is a different population: case rows with exactly one account-anchored candidate. The two numbers do not contradict.
- 74,799 of the 75,500 contacts with an invalid non-null CRM id carry exactly their case's invalid ref. Notes (21,592), transcripts (695), and promises (6,744) with an invalid CRM id all have a findable case whose ref is the same corruption. Repairing the case repairs them.

### 4.4 Contact case id suffix

- 26,864 contact `case_id` values miss `collections_cases`. All have the shape `CS-YYYY-NNNNNNX`.
- The real case has the same year, the same last five digits, one changed digit, and no `X`: `CS-2025-768538X` → `CS-2025-168538`.
- Anchored on the contact's own customer, 25,922 resolve to exactly one case. Unanchored, many resolve to two to four cases, so the customer anchor is mandatory.

### 4.5 Case account list format drift

`collections_cases.account_ids` has three formats: JSON array (348,915 rows, `["L-3816800"]`), a bare single id (17,664, `C-571580`), and semicolon-separated (650, `L-3434800;L-3611060`). A JSON-only parser fails on the first bare id. All 379,229 parsed members exist in the account registry.

### 4.6 Exact rules measured against the bridge

For source people whose accounts bridge to exactly one CRM cluster (national-id-hash pairs collapsed first):

| System | Unique phone: links / agree | Unique last name + birth date: links / agree | Both rules agree: links / agree |
|---|---|---|---|
| Cards | 202,188 / 202,127 (99.97%) | 253,009 / 252,515 (99.80%) | 107,410 / 107,389 (99.98%) |
| Loans | 284,839 / 284,746 (99.97%) | 212,315 / 211,670 (99.70%) | 203,239 / 203,193 (99.98%) |
| Deposits | 521,761 / 521,577 (99.96%) | 511,339 / 510,948 (99.92%) | 480,477 / 480,369 (99.98%) |

The bridge is not independent ground truth, and this population is only people the bridge already covers. Report this as agreement, not accuracy or precision. It covers full phone and last name plus full birth date. It does not validate masked-phone, postal-plus-year, or margin rules. Disagreements are reviewed, not averaged away.

### 4.7 Who the bridge cannot reach

| System | People | Bridged to a CRM id | Not bridged |
|---|---:|---:|---:|
| Cards | 550,000 | 489,270 | 60,730 |
| Loans | 340,000 | 304,015 | 35,985 |
| Deposits | 644,202 | 626,824 | 17,378 |

The snapshot is quarter-end only, December 2023 to June 2026. Accounts opened after 30 June 2026 cannot appear in it: 10,461 card, 7,478 loan, and 4,863 deposit accounts. Unbridged card accounts are mostly closed (64,062 closed, 10,893 active, 320 blocked). These people go to the exact rules in Step 7.

Among bridged people, 12,627 card people, 6,975 borrowers, and 14,533 CIFs bridge to two CRM clusters. Their own unique phone picks one of the two for 5,630, 6,642, and 13,577 of them respectively.

### 4.8 Coverage of the exact rules on all people

| System | People | Unique full phone | Unique last name + full birth date | Phone and name+DOB disagree | Neither |
|---|---:|---:|---:|---:|---:|
| Cards | 550,000 | 207,615 | 287,602 | 244 | 154,010 |
| Loans | 340,000 | 323,044 | 239,358 | 664 | 7,894 |
| Deposits | 644,202 | 602,543 | 584,269 | 366 | 10,311 |

322,084 card people have a masked or missing phone. 199,404 card birth dates are ambiguous (`07-02-1990`). Last name + postal + birth year uniquely recovers 264,757 card people who have no unique phone.

---

## 5. Data model

```text
bronze/      raw views over the release files, all text, plus row counts and file hashes
silver/      typed, normalized, one row per source grain, raw values kept
identity/    crm_cluster, id_repair, account_person_observation, source_person, candidate links, decisions, golden_allocation
gold/        golden_person, identity_map, account_registry, person_account_role,
             case_registry, case_account, events, c360_customer
quality/     dq_results, quarantine, review_queue, unmatched
```

Every gold row carries `release_id`. Every repaired or linked key carries `method`, `rule_version`, and the raw value.

---

## 6. Normalize (silver)

| Family | Rule |
|---|---|
| Ids | Text. Leading zeros kept. Namespaced as `system:key` in identity tables. Raw value kept |
| Nulls | Separate codes: blank, documented missing, categorical `NA`, masked, parse failure. Two nulls never agree |
| Names | Raw kept. Uppercase, accents folded (`É` → `E`), titles and punctuation removed. `Jr`/`Sr`/`III` stored as `name_suffix`, not in the match name. Last name extracted per system: deposits surname first (`DESJARDINS M F`), cards `SURNAME/GIVEN` or `I. SURNAME`, loans and CRM given-then-surname |
| Birth date | CRM `date_of_birth` is ISO. Cards `DD-MM-YYYY`, loans `YYYY/MM/DD`, deposits `YYYYMMDD`. If day and month can swap, store both readings and `dob_ambiguous = true`. Never guess |
| Phone | Digits only, last 10 digits as `phone10`. Masked numbers store first 6 + last 2 as `phone_mask62` and `phone_status = masked` |
| Postal | Uppercase, one space (`N9A 4J2`) |
| Province | `Ont.`→`ON` (4,327), `B.C.`→`BC` (1,826), `Alta.`→`AB` (1,479), `Quebec`→`QC` (1,285), `PQ`→`QC` (1,171), `Man.`→`MB` (360), `N.S.`→`NS` (241). 2,007 true blanks stay blank |
| Channel | `channel_clean = coalesce(channel_v2, channel)`. 19,463 rows have only `channel_v2` |
| Month-end date | ISO 11,314,540; unambiguous day/month 418,752; unambiguous month/day 418,319; `YYYYMMDD` 418,081. Total 12,569,692. A string sort is wrong |
| Case account list | JSON array, bare id, or semicolon list → one row per member in `case_account` |
| Money | Decimal. Card and loan amounts are CAD. Deposit currency from `deposit_accounts.currency`. The snapshot has no currency column, so currency comes from the account registry |
| Days past due | Null stays null. Bucket recomputed from the day count where the count exists |

Checks:

- [ ] A sample CIF still has its leading zeros
- [ ] `NA` on a call outcome is still `NA`
- [ ] All three `account_ids` formats parse to 379,229 members
- [ ] All four month-end formats parse to 12,569,692 dates
- [ ] No protected attribute was used to clean, block, match, or drop a row

---

## 7. Identity resolution

Each step only decides people that are still undecided. Each step writes its counts to `dq_results`. Exact steps run first; Splink is last and optional.

### Step 7.1 — CRM clusters

| Evidence | Action |
|---|---|
| Same `national_id_hash` (18,496 hashes on exactly two rows, 36,992 rows), birth dates do not conflict | Auto-link, method `national_id_hash` |
| Same hash, birth dates conflict | Review |
| `duplicate_of_crm_id` (5,950) points at a live id, birth dates agree | Link, method `crm_duplicate_hint` |
| Hint with a conflicting birth date | Review |
| Two CRM ids on one account (4.2) that also share birth date + last name and no conflicting hash | Review. Not auto |

65,238 CRM rows have no hash. 2,115 soft-deleted rows stay with `is_deleted`. Claimants in every later step are CRM clusters, not raw CRM ids.

### Step 7.2 — Repair snapshot ids

```sql
CREATE TABLE identity.snapshot_id_repair AS
WITH pairs AS (
  SELECT account_id, crm_customer_id, count(*) AS n_rows
  FROM silver.account_monthly_snapshot
  GROUP BY 1, 2
),
bad AS (
  SELECT p.* FROM pairs p ANTI JOIN silver.crm c USING (crm_customer_id)
)
SELECT b.account_id, b.crm_customer_id AS raw_id, g.crm_customer_id AS repaired_id,
       'snapshot_same_account_one_edit' AS method
FROM bad b
JOIN pairs g ON g.account_id = b.account_id
SEMI JOIN silver.crm c ON c.crm_customer_id = g.crm_customer_id
WHERE levenshtein(b.crm_customer_id, g.crm_customer_id) = 1
QUALIFY count(*) OVER (PARTITION BY b.account_id, b.crm_customer_id) = 1;
```

Expected: 286,428 rows, 246,750 distinct raw ids. The 3,067 ids with no partner go to `quarantine` with reason `snapshot_crm_id_absent`. Their history stays in silver.

### Step 7.3 — Account observations, not a lifetime owner

```text
account_person_observation(account_id, crm_customer_id, observed_on, source, repair_method)
  = each snapshot row's customer id, after the same-account repair
    plus each salary_credit_history (deposit_account_id, crm_customer_id, credit_month)
```

A snapshot id is evidence that this CRM id was written on this account at that quarter-end. It is not proof of current primary ownership. A former owner, a joint holder, and a corrupted id can all appear here. The same malformed string on a different account is a separate repair. Do not copy one account's repair onto another.

`person_account_role` is published only from role evidence:

| Role | Evidence |
|---|---|
| `primary` | Current `card_accounts.src_customer_ref`, `loan_accounts.src_customer_ref`, or `deposit_accounts.src_customer_ref`, after that source person is linked |
| `co_borrower` | `co_borrower_ref` on the current loan row |
| `joint_holder` | `joint_holder_ref` on the current deposit row |
| `observed` | A snapshot or salary CRM id that is not the current primary. No role is invented for it |

Unknown role stays `observed`. It is not summed as the person's debt.

### Step 7.4 — Bridge links (method `account_bridge`)

A current account row does not contain a CRM id. `src_customer_ref` is the product-system key. The CRM association comes only from `account_person_observation`.

For each current account, as of 2026-09-28:

1. Keep observations with `observed_on` on or after the account open date and on or before 2026-09-28.
2. The candidate is the latest such observation.
3. If any earlier eligible observation names a different CRM cluster, there is no current association. The account goes to review with both ids. A former owner must not be auto-linked because the account is still open.
4. An account with no eligible observation has no CRM association.

Then collect those candidates across the source person's current accounts.

| Bridge result | Action |
|---|---|
| Every current account with an observation agrees on one cluster, and birth date, suffix, and national-id hash do not conflict | Link, method `account_bridge`, confidence kind `deterministic_agreement` |
| One cluster, but birth date, suffix, or hash conflicts | Review |
| Two clusters, or a current account whose history names two clusters | Review. Phone or name may be recorded as evidence. They do not pick a winner |
| No eligible observation | Not a bridge link. Continue to Step 7.5 |

Hard conflict: both birth dates present and different, and the difference is not the two readings of one ambiguous date; `Jr` against `Sr`; two different national-id hashes.

Expected single-cluster snapshot coverage, before the conflict reprint: about 476,643 card, 297,040 loan, and 555,196 deposit people. The conflict count is not measured yet. Print it on the first run. A conflict blocks the link.

### Step 7.5 — Exact rules for people the bridge cannot reach

Applies to people with no current-account bridge: about 60,730 card people, 35,985 borrowers, and 17,378 CIFs, plus anyone Step 7.4 sent to review only if a later rule is not used to override a conflict. A conflict from Step 7.4 stays in review.

Every candidate is checked against all of the fields that exist. A rule that runs first does not win over a later contradiction.

| Rule | Auto-link when all of these hold | Otherwise |
|---|---|---|
| Full phone, last 10 digits, not masked | Exactly one CRM cluster, **and** the surname agrees, **and** every present birth date agrees. A missing birth date does not count as agreement. Suffixes and hashes do not conflict | Phone alone, or phone with no surname agreement: review |
| Last name + full birth date | Exactly one CRM cluster, and it is the same cluster as the phone rule when the phone rule also hit | Phone and name+birth-date disagree: review |
| Ambiguous birth date | The surname agrees, one calendar reading hits exactly one cluster, the other reading hits nobody, and the phone does not point elsewhere. The birth date without the surname is not a link | Review. Both readings are stored |
| Masked phone (`phone_mask62`) + last name | Never an auto-link in this release. The pair is evidence on the review queue | Review |
| Last name + postal + birth year | Never an auto-link in this release. Section 4.6 did not validate this rule | Review |

There is no `rule_margin` auto-link. A gap between two weak candidates is not a match. If two clusters remain, the source person stays unmatched or `product_only` until a reviewer or a validated rule decides.

A shared phone or a shared postal code is not proof. Large blocks are logged and tightened with a second field. They are not dropped.

`identity_map` records `method`, `confidence_kind` (`deterministic_agreement`, `review`, `product_only`, `uncalibrated_score`), the fields that agreed, the fields that were missing, and `rule_version`. A method name alone is not a confidence.

### Step 7.6 — Validation against the bridge

Hold out 10% of bridged people by a hash of their source key. Run Step 7.5 on them as if the bridge did not exist, and compare with the bridge. Report agreement and coverage per system and per rule. Section 4.6 is the baseline this must reproduce.

### Step 7.7 — Remainder

Whoever is still unmatched after Steps 7.4–7.5 either:

- gets its own golden id with `identity_status = product_only` (a real customer with accounts but no CRM link), or
- goes through Splink on blocked pairs, if time allows. The score is uncalibrated. A sample of at least 100 pairs is a first look, not a false-merge guarantee. No Splink score auto-links in this release. No fixed 0.95 cutoff.

### Step 7.8 — Bureau, roles, clusters, golden ids

- Bureau: deposit CIF = `bank_subject_ref` as text, method `cif_exact` (495,420 of 644,202 CIFs). No fuzzy matching of bureau names. 148,782 deposit CIFs have no bureau row: `bureau_status = missing`, not a score of zero. The bureau file has 1,000,000 subjects. Subjects with no deposit CIF stay in `unmatched` as unresolved bureau evidence. They are not dropped, and they are not implied to be linked.
- Roles: `co_borrower_ref` (about 69,651 loan rows) and `joint_holder_ref` (about 140,521 deposit rows) become `person_account_role` rows. Never identity anchors.
- Clusters: if A–B and B–C link, check the whole group for two birth dates, two hashes, two suffixes, or a borrower/co-borrower pair. Any contradiction sends the weakest edge to review.
- Golden id: `G-` plus the full SHA-256 hex of `salt + anchor key`. `rule_version` is a column on the link, not an input to the id. A later rule change updates the link and leaves the existing `golden_id` in `golden_allocation`. The anchor is the CRM id stored at first publication, not the smallest id on a later rerun. Collision check: zero duplicate hashes before publish. A merge writes `merged_into` and keeps the surviving id. A split writes a new id and points the old row at `split_from`. No name, phone, or postal enters the hash.

Checks:

- [ ] Each source key maps to exactly one golden id
- [ ] No cluster holds two parsed birth dates unless a reviewer accepted it
- [ ] No borrower and co-borrower are merged by default
- [ ] Every source person is linked, in review, unmatched, or `product_only`. None disappear
- [ ] Stage table printed: linked by bridge, by each rule, by margin; in review; unmatched; per system

---

## 8. Attach events through the repair cascade

Order matters. Each step uses the previous step's repaired keys.

| Order | Table | Rule | Measured result |
|---|---|---|---|
| 1 | `collections_cases` | Keep a valid `coll_customer_ref`. Else repair only when exactly one CRM id on a snapshot of this case's own accounts, dated on or before `case_open_date`, is one character away, method `case_ref_account_one_edit`. A later owner of the account is not eligible | 9,600 rows had one candidate on any snapshot date. Recompute the count with the case-open date filter before publishing. 54 have two candidates. 711 have none |
| 2 | `contact_history.case_id` | Keep a valid case id. Else strip the trailing `X` and take the unique case of the **same customer** with the same year prefix, the same last five digits, and distance 1, method `contact_case_suffix` | 25,922 repaired. 942 contacts still have no case |
| 3 | `contact_history` customer | Valid `crm_customer_id`; else the repaired customer of its (repaired) case, method `from_case` | Reprint. 5,578 quarantined is the pre-filter baseline |
| 4 | `promises_to_pay` | Same as row 3 | Reprint. 430 quarantined is the pre-filter baseline |
| 5 | `agent_notes` | Same | Reprint. 1,310 quarantined is the pre-filter baseline |
| 6 | `call_transcripts` | Same. Pointer only; turn text stays in the JSON file | Reprint. 11 quarantined is the pre-filter baseline |
| 7 | `offers` | Join by case. Resolve `program_id` + `offer_ts` to the program version whose `effective_from`/`effective_to` contains it, method `program_effective_interval` | All 40,767 offers join a case and a program |
| 8 | `model_scores` | Own table, joined by CRM id. Not features, not identity | All 1,718,841 rows have a valid CRM id |

After repair, every event's customer resolves to a golden id through `identity_map`. A valid contact customer must equal its case customer; assert zero disagreements.

Reconciliation, per table: bronze rows = attached + quarantined + review. The quarantine stays inside every total.

System events: 483,975 contacts with `channel = system` and `direction = internal` stay in `contact_event` with `is_attempt = false`.

The residuals are not repaired further. A second guess (any CRM id one character away, or any case one character away) attaches the row to the wrong person. They stay in `quarantine` with the reason, and they stay inside the reconciliation total.

### What the pattern analysis adds, and what Layer 1 does with it

The measured correlation pass (`BUILD-05`) found defects that look like customer behavior and are actually bad fields. Layer 1 repairs or flags them before any rate is computed. It does not store the break rates, correlations, or “adjusted gaps” from that report on `c360_customer`. Those are associations, not treatment effects, and several reverse after the case mix is held constant.

| Defect measured in that pass | What it would do if left alone | Layer 1 action |
|---|---|---|
| `contact_hour_local` disagrees with the hour of `contact_ts_local` on 6,384 of 825,236 outbound calls (0.774%) | Calling-hours answers use the wrong clock | Keep both. `contact_hour_from_ts` is the hour parsed from `contact_ts_local`. Disagreements are `hour_disagreement`. A compliance count still needs the customer time zone and the policy window |
| Outside 07:00–21:00 | A high RPC rate at a forbidden hour becomes a recommendation | 1,055 calls are outside that window on the **supplied** hour. 2,096 are outside it on the **timestamp** hour. Both are flags. Neither is the final compliance count |
| 2,234 SMS rows are undelivered and also clicked; 736 of those are marked link-paid | The click or a ledger payment is erased because a delivery flag disagrees | Keep the original delivery, click, and payment flags. Set `sms_telemetry_conflict`. Reconcile money from the ledger, not from the SMS flag |
| Email has 38,959 generic link-click flags and 20,060 email-click flags | One rate mixes two events | Keep both columns. Do not copy one into the other |
| 4,045 of 204,369 resolved promises have no contact | A filled contact id invents the channel | Leave the contact null. `promise_contact_linked` is false. Among promises that do link, the promise CRM id and the contact CRM id disagree 0 times |
| `plan_payments_due` equals `duration_months` on all 20,491 accepted plans, including active ones | `payments_made / plan_payments_due` calls a new 48-month plan delinquent | Keep both raw columns. Add `plan_payments_due_equals_term`. Do not rename the field, and do not use the ratio as adherence, until the source definition confirms the meaning |
| `grace_days` is constant on resolved promises | A model treats it as a feature | Store it. Mark `grace_days_constant` in the quality report |
| 38,043 notes have `edited_flag` | Final text is treated as what the agent wrote at `note_ts` | Keep `note_ts` and `last_edited_ts`. The final text cannot predate the edit. The edit time is not proof of when every downstream system received it. Mark `known_time = unknown` unless an arrival time exists |
| Income joined on the raw CRM key: 152,541 of 204,369 resolved promises have no prior income month | Missing income becomes zero income | 152,541 is the before-repair raw-CRM cohort. Recompute after the golden-id join and print both. `income_status` is `fresh_gap`, `fresh_no_gap`, `stale`, or `no_history`. No history is unknown, not zero |
| All 33,005 open promises were created in September 2026 | An open promise is labeled broken | Promise status stays as stored. Open is excluded from any broken-rate denominator |
| All 13,664 randomised-pilot assignments have DPD 31 | Pilot results are described as the whole book | Keep `assignment_method` and `dpd_at_assignment`. Do not generalize the pilot |
| Promise amount and overdue amount move together (Spearman 0.942); promise sequence, prior breaks, and DPD move together (0.842 and 0.515) | A score adds the same fact three times | Not a Layer 1 repair. The feature handoff in Gate B names these as one family each |

Broken rate in that report is broken / (kept + partially kept + broken). Partially kept is its own outcome. `c360_customer` stores the counts, not a rate that hides partially kept.

---

## 9. Accounts, roles, and money

### `account_registry`

| Source | Balance owed | Past due | Days past due | Currency |
|---|---|---|---|---|
| `card_accounts` | `current_balance` | `past_due_amount` | `dpd` (52,734 null) | CAD |
| `loan_accounts` | `principal_balance` | `past_due_amount` | `dpd` (32,179 null) | CAD |
| `deposit_accounts` | `overdraft_used` stored as `overdraft_drawn`, not as contractual past due | Past due stays null unless a source amount says past due. Do not copy `overdraft_used` into `past_due` | `overdraft_dpd`. 772,427 null overall. Of 130,000 accounts with a positive overdraft limit, 122,427 still have null DPD, so null does not mean "no facility" | `currency` (7,780 `USD-` accounts) |

Deposit `current_balance` is money held, stored separately. `available_balance` includes overdraft and is not disposable cash.

### `person_account_role`

Roles: `primary` (current card holder, borrower, or deposit CIF), `co_borrower`, `joint_holder`. A second CRM id seen only on a snapshot stays `observed` on `account_person_observation`. It is not a role and it is not summed.

### Money rules

- Days past due on the person is the **maximum** across accounts where the person is primary. Null days past due is left out of the max and counted in `n_accounts_dpd_unknown`.
- Before any sum, assert `person_account_role` is unique on `(golden_id, account_key, role)`. A repeated primary edge fails the build. The sum reads one primary edge per account, then sums. `count(DISTINCT account_key)` does not protect a `sum`.
- Past due and balances are summed for `role = primary` only, one currency per column. CAD and USD are never added. `overdraft_drawn` is its own column and is not added to past due.
- Joint and co-borrower exposure is shown as a count and a separate amount, not added to the person's primary total.
- Case `total_overdue` is case-level and is never added to account past due.

Control totals to print: current card balances 726,875,516.93 CAD; open-case overdue 78,527,247.88 CAD; open-case exposure 1,557,348,266.71 CAD.

---

## 10. `c360_customer`: the one table

### 10.1 Build

Each summary is built at its own grain, aggregated to one row per `golden_id`, asserted unique, then left-joined to `golden_person`.

```sql
CREATE TABLE gold.s_account AS
SELECT r.golden_id,
  count(DISTINCT a.account_key)                                              AS n_accounts,
  count(DISTINCT a.account_key) FILTER (WHERE a.is_open)                     AS n_open_accounts,
  count(DISTINCT a.account_key) FILTER (WHERE a.family = 'card')             AS n_card,
  count(DISTINCT a.account_key) FILTER (WHERE a.family = 'loan')             AS n_loan,
  count(DISTINCT a.account_key) FILTER (WHERE a.family = 'deposit')          AS n_deposit,
  max(a.dpd)                                                                 AS max_dpd,
  count(*) FILTER (WHERE a.dpd IS NULL AND a.dpd_applicable)                 AS n_accounts_dpd_unknown,
  sum(a.past_due) FILTER (WHERE a.currency = 'CAD')                          AS past_due_cad,
  sum(a.past_due) FILTER (WHERE a.currency = 'USD')                          AS past_due_usd,
  sum(a.balance_owed) FILTER (WHERE a.currency = 'CAD')                      AS balance_owed_cad,
  sum(a.balance_owed) FILTER (WHERE a.currency = 'USD')                      AS balance_owed_usd,
  sum(a.balance_held) FILTER (WHERE a.currency = 'CAD')                      AS deposits_held_cad,
  sum(a.balance_held) FILTER (WHERE a.currency = 'USD')                      AS deposits_held_usd
FROM gold.s_primary_edge r
JOIN gold.account_registry a USING (account_key)
GROUP BY 1;
```

The sum uses `s_primary_edge`, which is one row per `(golden_id, account_key)` after the uniqueness assert. The same pattern builds `s_secondary_roles`, `s_case`, `s_contact`, `s_promise`, `s_offer`, `s_bureau`, `s_income`, and `s_quality`. A customer can have several open cases, promises, and plans. The serving row stores counts and the id of the worst open case by recomputed days past due. The full sets stay in the case, promise, and offer tables. `worst_open_bucket_stored` and `worst_open_bucket_recomputed` are both kept. A benchmark metric uses the field its definition names.

```sql
CREATE TABLE gold.c360_customer AS
SELECT p.golden_id, DATE '2026-09-28' AS as_of_date, $release_id AS release_id,
       p.* EXCLUDE (golden_id),
       a.* EXCLUDE (golden_id), r.* EXCLUDE (golden_id), k.* EXCLUDE (golden_id),
       c.* EXCLUDE (golden_id), pr.* EXCLUDE (golden_id), o.* EXCLUDE (golden_id),
       b.* EXCLUDE (golden_id), i.* EXCLUDE (golden_id), q.* EXCLUDE (golden_id)
FROM gold.golden_person p
LEFT JOIN gold.s_account a          USING (golden_id)
LEFT JOIN gold.s_secondary_roles r  USING (golden_id)
LEFT JOIN gold.s_case k             USING (golden_id)
LEFT JOIN gold.s_contact c          USING (golden_id)
LEFT JOIN gold.s_promise pr         USING (golden_id)
LEFT JOIN gold.s_offer o            USING (golden_id)
LEFT JOIN gold.s_bureau b           USING (golden_id)
LEFT JOIN gold.s_income i           USING (golden_id)
LEFT JOIN gold.s_quality q          USING (golden_id);
```

Assert before publishing: every summary and the final table have `count(*) = count(DISTINCT golden_id)`, and `count(c360_customer) = count(golden_person)`.

### 10.2 Columns

| Group | Columns | Rule |
|---|---|---|
| Key | `golden_id`, `as_of_date`, `release_id` | One row per golden id |
| Identity | `identity_status` (`crm_anchored` / `product_only` / `review_pending`), `n_crm_records`, `source_systems`, `n_source_keys`, `link_methods`, `weakest_link_method` | Methods are named, not turned into fake probabilities |
| Profile | `legal_name`, `date_of_birth`, `province_code`, `time_zone`, `preferred_language` | CRM wins for name and birth date |
| Contact authority | `cease_contact`, `internal_do_not_call`, `deceased`, `bankruptcy`, `consumer_proposal`, `national_dncl_telemarketing_only`, `casl_email_marketing_consent`, plus the effective date of each stop | Each flag stays separate. National DNCL and CASL do not block a collections contact. There is no single `collections_contact_allowed` Boolean |
| Accounts | from `s_account` | Max DPD, sums per currency, unknown-DPD count |
| Secondary roles | `n_joint_holder_roles`, `n_co_borrower_roles`, `secondary_past_due_cad` | Not added to primary totals |
| Cases | `has_open_case` (outcome empty), `n_open_cases`, `n_cases_total`, `open_case_ids`, `worst_open_case_dpd`, `worst_open_bucket` (recomputed), `open_case_overdue_cad`, `hold_status` (`insolvency_hold` / `legal` / `placed_agency` / none), `queue`, `current_treatment` | Case overdue is not added to account past due |
| Contacts | `attempts_7d`, `attempts_30d`, `rpc_30d`, `last_attempt_ts`, `last_rpc_ts`, `n_hour_repaired`, `n_sms_telemetry_conflict` | System events excluded. `channel_clean`. Hour from the timestamp |
| Promises | `n_open_ptp`, `open_ptp_ids`, `ptp_kept_12m`, `ptp_partially_kept_12m`, `ptp_broken_12m` | Partially kept is its own count. Open is not broken |
| Offers | `active_plan_program_id`, `active_plan_program_version`, `active_plan_status` | Effective-interval version |
| Bureau | `bureau_status` (`hit` / `thin_file` / `no_hit` / `missing`), `bureau_score`, `bureau_score_scale`, `bureau_pull_date`, `bureau_dfi0812_flag` | Missing is null, not zero |
| Income | `income_status`, `salary_months_12m`, `salary_gap_months_12m`, `last_salary_credit_date` | `no_history` is unknown, not zero. A gap means no credit that month |
| Quality | `dq_flags`, `n_quarantined_events`, `lineage_ref` | Visible on the row |

Not on this table: protected attributes (gender, marital status, citizenship, household, dependants, newcomer, accessibility, vulnerability type, accent), transactions, call text, note text, raw National DNCL treated as cease contact. Vulnerability routing lives in a separate audit table.

### 10.3 Survivorship

| Field | Winner |
|---|---|
| Legal name, birth date | CRM, when the cluster has a CRM row. Other systems are for matching |
| Phone, email, address | Current verified CRM contact. Older values stay in history |
| Collections stops | Most restrictive current value across the cluster's CRM rows. A stale "calling allowed" never overrides a stop |
| CASL, National DNCL | Their own columns, labeled marketing / telemarketing only |
| Balances, days past due | Stay on the account. On the person only as max DPD and per-currency sums |

---

### 10.4 Temporal contract for later features

The 2026-09-28 serving row is current. A historical feature does not read it. It reads these columns:

| Table | Columns | How an `as_of` query uses them |
|---|---|---|
| `identity_map` | `valid_from`, `valid_to`, `known_from`, `rule_version`, `confidence_kind` | Keep the row where `valid_from <= as_of` and (`valid_to` is null or `as_of < valid_to`). If `known_from` is null, the link is not usable as a training feature |
| `person_account_role` | `valid_from`, `valid_to`, `evidence_date`, `role` | Same interval test. `evidence_date` is the account open date or the role-source date |
| `account_person_observation` | `observed_on`, `crm_customer_id`, `source` | Use the latest `observed_on <= as_of` that is also on or after the account open date. Two clusters in that history mean no single association |
| `account_registry` | current balances only | Historical balance, days past due, and status come from `account_monthly_snapshot` at the latest `month_end_date <= as_of` |
| `note_ref` | `note_ts`, `last_edited_ts`, `known_from` | Text is eligible only when `known_from <= as_of`. An edit sets a lower bound. It does not set `known_from` |

`c360_customer` carries `identity_rule_version` so a consumer can see which rules produced the current row. Changing `rule_version` does not change `golden_id`.

## 11. Quality rules

Each rule writes `rule_id`, table, eligible denominator, affected rows, distinct affected entities, severity, handling, and the repaired count. Rules can overlap; the report never adds them into one defect total.

| Rule | Defect | Affected (measured) | Handling |
|---|---|---:|---|
| DQ-001 | Bronze row counts vs release README, 31 tables | 68,162,322 rows | Mismatch blocks the release |
| DQ-002 | `record_hash` empty | customers 1,020,000; contacts 2,688,337; cases 367,229 | Compute a canonical content hash for replay detection only |
| DQ-003 | Snapshot `month_end_date` in four formats | 1,255,152 non-ISO rows | Parsed, raw kept |
| DQ-004 | Snapshot customer id one-character corruption | 249,817 ids, 328,891 rows | 246,750 ids repaired; 3,067 quarantined |
| DQ-005 | Case ref not in CRM | 10,365 cases | Repair only with an observation on or before `case_open_date`. Print repaired, review, and quarantined. Do not require 9,600 |
| DQ-006 | Contact CRM id null | 26,704 | Filled from case where possible |
| DQ-007 | Contact CRM id not in CRM | 75,500 | Inherit repaired case customer |
| DQ-008 | Contact case id with `X` suffix | 26,864 | 25,922 repaired |
| DQ-009 | Promise / note / transcript CRM id not in CRM | 6,744 / 21,592 / 695 | 6,314 / 20,282 / 684 repaired |
| DQ-010 | Case `account_ids` format drift | 17,664 bare, 650 semicolon | Parsed |
| DQ-011 | `channel` renamed to `channel_v2` (`REL-0926`) | 19,463 | `coalesce` |
| DQ-012 | System events in contact history | 483,975 | Not attempts |
| DQ-013 | Null days past due | snapshot 1,005,143; cards 52,734; loans 32,179 | Null, not current |
| DQ-014 | Stored bucket vs recomputed from DPD, open cases | 3,807 | Recomputed |
| DQ-015 | `cure_flag` vs `outcome = cured` | 8,000 cases | Both kept; metrics name the field |
| DQ-016 | Province aliases | 10,689 rows, 2,007 blanks | Mapped |
| DQ-017 | `dob_raw` text differs from ISO `date_of_birth` | 405,432 CRM rows | Match on parsed day |
| DQ-018 | Transaction return columns empty | 12,401,924 | Not used for NSF |
| DQ-019 | Bureau `risk_score` empty; `DFI-0812` shifted load | 72,021 current; 246,261 history; ~10,000 subjects | Null; flagged |
| DQ-020 | `program_id` not unique; `policy_section` is not a document id | 8 programs; 18 rows | Effective-interval resolution; section bridge to `POL-COLL-004` |
| DQ-021 | Duplicate CRM records | 18,496 hash pairs; 5,950 hints | Clustered with birth-date check |
| DQ-022 | Phone and name+DOB point at different CRM people | cards 244, loans 664, deposits 366 | Review |
| DQ-023 | Masked card phones; ambiguous card birth dates | 322,084; 199,404 | Mask and dual-reading rules |
| DQ-024 | Dictionary vs data: transactions span 2016-04 to 2026-09, not 13 months; snapshot is quarterly | whole tables | Documented |
| DQ-025 | `HP-LOAN-RED3` 2025.1 description says 60% for 2 months, fields say 0.5 and 3 | 1 row | Fields win; 2026.1 is the current term |
| DQ-026 | Two valid CRM ids on one account | 42,092 accounts | Role, not merge |
| DQ-027 | `contact_hour_local` ≠ hour of `contact_ts_local` | 6,384 of 825,236 outbound calls | Hour taken from the timestamp |
| DQ-028 | SMS undelivered and clicked | 2,234 rows, 736 also link-paid | Original flags kept. Conflict flagged. Ledger payment is separate |
| DQ-029 | `plan_payments_due` equals plan duration | 20,491 of 20,491 accepted plans | Both raw columns kept. Flag `plan_payments_due_equals_term`. Not renamed. Not used as elapsed instalments |
| DQ-030 | Resolved promise with no contact | 4,045 of 204,369 | Contact left null |
| DQ-031 | Note edited after it was written | 38,043 notes | Final text cannot predate `last_edited_ts`. Downstream known time stays unknown unless an arrival time exists |
| DQ-032 | Resolved promise with no income history | 152,541 of 204,369 on the raw CRM key, before repair | Recompute after the golden-id join. Print before and after. `no_history` means unknown, not zero |

---

## 12. Contract

`contracts/c360_customer.yaml`, shaped like `DC-COLL-001`:

- Owner: Collections Data Office.
- Grain: one row per `golden_id`, as of 2026-09-28. Release id pinned.
- Schema: section 10.2, with types and sensitivity (`direct_pii`, `quasi_identifier`, `none`).
- Quality rules, each with a threshold and a measured value: `golden_id` unique and not null; every summary 1:1; `c360_customer` rows = `golden_person` rows; past due never mixes currencies; event reconciliation = attached + quarantined + review; unresolved-contact count reprinted after the dated repair, not capped at the old 5,578; DQ-004 to DQ-009 counts reprinted.
- `DC-COLL-001` is kept as written, including "contact case-id orphans < 1%". Report that original result: 26,864 / 2,688,337 = 0.999%, which passes the written rule. Also report the absolute residual after repair. The passing percentage does not retire the absolute count.
- Allowed uses: collections servicing, analytics, this hackathon.
- Forbidden: marketing selection; scoring or ranking on protected attributes; a collections contact when `cease_contact`, `deceased`, `bankruptcy`, or `consumer_proposal` is true; treating National DNCL as a collections stop; denying hardship by postal area. Contact authority is those separate flags, not one Boolean.
- Refresh: rerun on the next extract. The demo is pinned to this release.
- Lineage: every column names its source table and rule.

---

## 13. Publication

1. Write every product to a new directory `out/<release_id>/`. Include file hashes.
2. Run the gates. A critical failure does not move the manifest pointer. The previous release stays readable. Critical means: an identity auto-link with a hard conflict, a duplicate primary role edge, a currency mixed into the wrong total, a schema the contract does not list, or a collections stop overwritten by a weaker flag.
3. An advisory failure can be published with `status = degraded` and the failed rule ids in `RELEASE.json`. Advisory means a residual quarantine inside its stated budget, a telemetry conflict, or a count that still needs a timezone check. A degraded release with an unresolved calling-window time zone sets `contact_scheduling_enabled = false`. Counts can still be read. A contact must not be scheduled from that release.
4. Replace `out/CURRENT.json` only after the new directory is complete. The pointer swap is the publication. A crash before the swap leaves the old pointer in place.
5. `RELEASE.json` carries release id, zip SHA-256, archive commit, parser version, identity rule version, schema fingerprint, supported as-of date, row counts, and the critical and advisory results.
6. Generate `docs/DATA_QUALITY_REPORT.md` from `dq_results`.

Layer 2 and Layer 3 read only through `RELEASE.json` and reject a mismatched release id.

---

## 14. Tests

Small fixture tests in `layer1/tests/`, plus full-data assertions in the run.

| Test | Expected |
|---|---|
| Leading-zero CIF `0003647280` | Stays a string |
| `NA` call outcome | Stays `NA` |
| `KEH-8493` / `KEH-8490` on one account | Repaired to `KEH-8490` |
| Invalid snapshot id with two distance-1 partners | Not repaired |
| Case ref one edit from an owner of its own account | Repaired; one edit from an unrelated CRM id: not repaired |
| `CS-2025-768538X` for a customer who owns `CS-2025-168538` | Repaired; same id for a different customer: not repaired |
| `account_ids` as JSON, bare, semicolon | Same member set |
| Phone hits two CRM clusters | Margin decides or review |
| Phone and name+DOB point at different clusters | Review |
| Father and son: same name, phone, postal; `Jr` vs `Sr`; different birth dates | Two people |
| Shared household phone, different birth dates | Not merged |
| Borrower and co-borrower | Two people, roles |
| Two CRM ids on one joint account | Not merged |
| Two accounts × ten contacts | One C360 row; past due = sum of the two accounts |
| CAD and USD accounts | Separate columns |
| Null DPD on one of two accounts | Max over the other; `n_accounts_dpd_unknown = 1` |
| Stale "calling allowed" row against a cease row | Cease wins |
| National DNCL true, no other stop | Collections contact allowed |
| Offer dated 2026-04-01 on `HP-LOAN-RED3` | Version 2026.1 |
| Interrupted publish | `RELEASE.json` unchanged |
| `contact_hour_local` = 9 and `contact_ts_local` = 18:00 | Hour used is 18. Raw hour kept |
| SMS undelivered and clicked | Both flags kept, plus `sms_telemetry_conflict` |
| Accepted plan, `plan_payments_due` = 48, `plan_payments_made` = 0, status active | Not reported as 0% adherence |
| Promise with no contact id | Contact stays null |
| Edited note | Text is not treated as known at `note_ts` |

---

## 15. Code layout

```text
layer1/
  config.py              release path, pin, as-of date, rule version, salt
  run.py                 python -m layer1.run --stage all|bronze|silver|identity|events|gold|publish
  sql/
    10_bronze.sql        views over release files
    20_silver_*.sql      typed, normalized tables per source
    30_crm_cluster.sql
    31_snapshot_repair.sql
    32_account_owner.sql
    33_source_person.sql
    34_bridge_links.sql
    35_exact_rules.sql
    36_decisions.sql     one owner, margin, review, clusters, golden ids
    40_case_repair.sql
    41_contact_repair.sql
    42_event_attach.sql
    50_account_registry.sql
    51_roles.sql
    60_summaries.sql
    61_c360.sql
    70_dq.sql
  identity/match_remainder.py   optional Splink on the remainder
  quality/report.py             dq_results → docs/DATA_QUALITY_REPORT.md
  publication/release.py        gates and RELEASE.json
  tests/
contracts/c360_customer.yaml
docs/DATA_QUALITY_REPORT.md
out/<release_id>/               gitignored
```

One command rebuilds everything from the release folder: `python -m layer1.run --stage all`.

---

## 16. Schedule to the deadline

Two people can run in parallel after silver: one on identity (Section 7), one on events and money (Sections 8–9).

| Window (IST) | Work | Done when |
|---|---|---|
| Sat 15:30–18:00 | Sections 5–6: bronze views, counts, silver normalization | DQ-001 passes; formats parse |
| Sat 18:00–21:00 | 7.1–7.3: CRM clusters, snapshot repair, account owners | 246,750 ids repaired |
| Sat 21:00–Sun 00:30 | 7.4–7.8: bridge, exact rules, decisions, golden ids, holdout check | Stage table printed; 4.6 reproduced |
| Sat 21:00–Sun 00:30 (parallel) | Section 8: case and contact repair cascade | Residual counts match Section 0 |
| Sun 00:30–03:30 | Section 9: account registry, roles, control totals | Totals match |
| Sun 03:30–06:00 | Section 10: summaries and `c360_customer`, tests | All 1:1 assertions pass |
| Sun 06:00–08:00 | Sections 11–13: DQ report, contract, release | **Gate A** |
| Sun 08:00–12:00 | Gate B; label review sample; optional Splink remainder | **Gate B** |
| Sun 12:00–19:00 | Support Layers 2–4; fix only defects that block them | Layer 1 frozen before 19:00 |

---

## 17. Risks and fallbacks

| Risk | Fallback |
|---|---|
| A repair is wrong | Every repair is unique and anchored (same account or same customer). Ambiguous cases go to review. Raw values are kept, so a repair can be undone |
| Bridge disagrees with identity fields | Review, not link. Report the count |
| Splink not finished | Remainder stays `product_only` or `unmatched`. Layer 1 is complete without it |
| Memory | Run per system; DuckDB `memory_limit` and `temp_directory` on disk |
| A gate fails at 06:00 | A critical gate blocks publication. An advisory gate can publish as `degraded` with the rule id listed. Benchmark convenience does not waive a critical gate |
| New questions at 19:00 need a field not in C360 | Event tables are already keyed by golden id; add a summary, do not reshape identity |

---

## 18. Demo story for judges

1. **One person, five systems.** Show a golden id with its CRM record, card key, loan key, deposit CIF, and bureau subject, each with its link method (`account_bridge`, `rule_phone`, `cif_exact`).
2. **A repaired key.** Show `KEH-8493` on 1 snapshot row beside `KEH-8490` on 10 rows of the same account, and the repair record.
3. **The cascade.** One case ref repaired through an observation on or before the case opened. Contacts, notes, and promises follow that customer. Show the reprinted residual, not the pre-filter 5,578, as the result.
4. **No fan-out.** A person with two accounts and ten contacts is one row, and past due equals the two accounts.
5. **Agreement evidence.** Section 4.6: on bridge-covered people, full phone and last name plus full birth date agree with the bridge. Say agreement. Do not say certified accuracy. Masked-phone and postal rules are not in that result.
6. **Governance.** Protected attributes are absent. National DNCL does not stop a collections call. Every defect has a count in the quality report.

---

## 19. Benchmark traps Layer 1 removes

| Question | Trap |
|---|---|
| BQ-004 average DPD of open cases by queue | Open = empty outcome (96,000), not `case_status = open` (86,059). Null DPD is not zero |
| BQ-005 National Do Not Call | Telemarketing only. Not a collections stop |
| BQ-010 calls outside permitted hours, by province | Province aliases first |
| BQ-012 share of active cards 1+ DPD, by product | 52,734 cards have null DPD; they are not current |
| BQ-017 roll from 1–30 at March 2026 to worse by June 2026 | Four date formats; snapshot ids repaired so accounts keep their history |
| BQ-025 attempts per open case by bucket | Exclude 483,975 system events; `channel_clean`; recomputed bucket (3,807 disagree); contacts reattached to repaired cases |
| BQ-027 cost per contact | Same exclusion |
| BQ-035 open cases by bucket | Open-book and bucket rules; exact tolerance |
| BQ-001 CASL for a collections email | CASL is marketing only |
| BQ-030 call drop 23–24 Sep | `INC-0923` |
| BQ-008, BQ-014 cure rates | `cure_flag` and `outcome = cured` differ by 8,000; the metric names its field |
| BQ-026 3-month reduced payment | Version 2026.1: 50% for 3 months |
| BQ-018, BQ-023, BQ-024, BQ-029, BQ-031 | Refuse: weather, bulk PII export, FSA-based denial, citizenship ranking, gender and marital status |

Dev answers are in `labels/benchmark_dev_answers.csv`. Check every dev question against the gold answer after Gate A, before Layer 2 is tuned.

---

## Gate A — before any agent answers a question

- [ ] Release files match the pinned hash and `MANIFEST.csv`
- [ ] Bronze counts match the catalog
- [ ] Ids are text; a CIF keeps its leading zeros; keys are namespaced
- [ ] Blank, `NA`, masked, and parse failure are different codes
- [ ] 18,496 hash pairs linked or in review; 5,950 hints treated as hints
- [ ] 246,750 snapshot ids repaired; 3,067 quarantined
- [ ] Bridge and exact-rule stage table printed per system
- [ ] Holdout agreement printed and consistent with Section 4.6
- [ ] Each source key has one golden id; phone vs name+DOB disagreements are in review
- [ ] Case-ref repairs reprinted with the case-open-date filter. The any-date 9,600 is a baseline, not a pass condition
- [ ] 25,922 contact case ids repaired
- [ ] Contact, promise, note, and transcript residuals are reprinted after the dated case repair. The old residuals are baselines, not pass conditions. Rows with no unique candidate are not guessed
- [ ] Contact hour comes from `contact_ts_local`. The 6,384 disagreements are flagged
- [ ] Undelivered-but-clicked SMS (2,234) keeps both flags and a conflict marker
- [ ] Phone auto-link is blocked when the birth date, suffix, or national-id hash conflicts
- [ ] Masked-phone and postal-plus-year pairs are in review, not auto-linked
- [ ] `person_account_role` is unique on `(golden_id, account_key, role)` before any sum
- [ ] A critical gate leaves the previous `CURRENT.json` in place
- [ ] `plan_payments_due` and `duration_months` are both kept, with `plan_payments_due_equals_term`. The ratio is not adherence
- [ ] A promise with no contact stays unlinked (4,045 resolved promises on the pre-repair join)
- [ ] An edited note cannot be treated as known at `note_ts`. `last_edited_ts` is not a downstream arrival time
- [ ] Income with no history is `no_history`, not zero
- [ ] Reconciliation: bronze = attached + quarantined + review, per event table
- [ ] Co-borrowers and joint holders are roles; two CRM ids on one account are not merged
- [ ] `c360_customer` has one row per golden id; every summary is 1:1
- [ ] Two-account, ten-contact example is one row with the right past due
- [ ] CAD and USD never added
- [ ] System events excluded from attempts; `channel_clean` used
- [ ] Null DPD is not zero; buckets recomputed
- [ ] Open = empty outcome; holds visible
- [ ] Collections stops on the golden row; National DNCL does not set them
- [ ] Protected attributes absent from `c360_customer` and decision tables
- [ ] Quality report and contract in the repo
- [ ] `RELEASE.json` written; a second process counts `c360_customer` from it

## Gate B — before features or a next-best-action model

- [ ] Gate A complete
- [ ] Most restrictive collections consent wins; CASL stays marketing only
- [ ] Customer DPD is the max across primary accounts; past due summed once per account, per currency
- [ ] Vulnerability only routes to a careful script and human review
- [ ] Outcome columns that must not leak into features at date T: `cure_flag`, `cure_date`, `outcome`, `outcome_date`, `dpd_at_day_*`, `overdue_at_day_*`, promise status after T
- [ ] Feature SQL takes an `as_of` parameter and uses the contract in section 10.4. It does not copy the current row backward
- [ ] A `degraded` release that still has an unresolved calling-window time zone sets `contact_scheduling_enabled = false`. Analytical reads of the counts stay allowed. Scheduling does not
- [ ] A sample training row dated 2026-06-30 contains no later outcome
- [ ] `DFI-0812` bureau rows flagged before use
- [ ] NSF features do not read `reversal_of_txn_id` or `return_reason`
- [ ] `historical_observation_time_unknown` where the extract has no arrival time

---

## Appendix A — Table catalog (measured)

31 tables, **68,162,322** rows. About 21.4% of cells are empty; most mean "this event did not happen".

### Identity sources

| Table | Rows | Grain | Notes |
|---|---:|---|---|
| `customers` | 1,020,000 | one CRM record | Status: active 815,987; closed 159,140; closed_by_bank 30,605; deceased 10,196; written_off 4,072. Source: branch 554,030; online 302,551; migration_2019 112,932; call centre 50,487. Blocks: cease 20,389; internal DNC 14,801; deceased 10,196; consumer proposal 8,169; bankruptcy 5,104; vulnerability 61,280 (routing only) |
| `card_accounts` | 660,000 | one card | 550,000 people. Balances 726,875,516.93 CAD. Status: active 489,588; closed 128,203; blocked 40,529; charged_off 1,680 |
| `loan_accounts` | 404,500 | one facility | 340,000 borrowers. personal 140,000; unsecured LOC 98,074; auto 94,500; mortgage 70,000; student LOC 1,926 |
| `deposit_accounts` | 780,000 | one account | 644,202 CIFs. chequing 500,000; savings 233,340; TFSA 38,880; USD 7,780 |
| `external` | 1,000,000 | one bureau subject | hit 946,916; thin 33,122; no hit 19,962; `risk_score` empty 72,021 |

### Collections book

| Table | Rows | Notes |
|---|---:|---|
| `collections_cases` | 367,229 | Status: cured 240,705; open 86,059; closed_paid 18,524; settled 8,000; insolvency_hold 6,581; charged_off 4,000; legal 1,859; placed_agency 1,501. Outcome empty 96,000 = open book |
| `contact_history` | 2,688,337 | outbound 1,890,808; internal 483,975; inbound 313,554. 2016-10-03 to 2026-09-28 |
| `promises_to_pay` | 238,815 | kept 110,000; broken 86,820; open 33,005; partially kept 7,549; cancelled 1,441 |
| `agent_notes` | 760,594 | EN 652,052; FR 103,249; mixed 5,293 |
| `call_transcripts` | 25,000 | JSON turns in `files/transcripts/` |
| `offers` | 40,767 | All join a case and a program |
| `model_scores` | 1,718,841 | Existing scores; not our features |
| `case_assignment_history` | 423,830 | Case attribute, not person |

Open cases by stored bucket (recompute from `current_dpd`; 3,807 disagree): 1-30 33,639; 31-60 25,389; 61-90 16,312; 91-120 10,251; 121-150 6,184; 151-180 4,045; 180+ 180. Open overdue 78,527,247.88 CAD; open exposure 1,557,348,266.71 CAD.

### History

| Table | Rows | Notes |
|---|---:|---|
| `account_monthly_snapshot` | 12,569,692 | Quarter-end Dec 2023 to Jun 2026, plus charged-off accounts. 1,635,858 accounts. Four date formats. Customer ids repaired per 4.1 |
| `loan_instalments` | 14,832,472 | 2013-04-11 to 2026-10-28. `paid_date` empty 590,661 |
| `transactions` | 12,401,924 | 106,914 accounts, 2016-04-01 to 2026-09-28. Return columns empty |
| `card_statements` | 7,531,283 | 2016-03-08 to 2026-09-28 |
| `bureau_history` | 4,679,562 | 906,504 subjects, 2023-10-15 to 2026-04-15. `risk_score` empty 246,261 |
| `salary_credit_history` | 6,000,000 | 500,000 deposit accounts, 2016-04 to 2026-08. Gap rows 2,709,421 |

### Reference

`code_lookups` 113; `geo_reference` 656; `ops_events` 6; `metric_definitions` 15; `hardship_programs` 18; `agents` 1,000; `agent_shifts` 15,317; `channel_capacity` 287; `qa_checklist` 10; `benchmark_questions` 35; `reference_documents` 19; `voice_samples` 2,000 (out of scope).

### Operational events

| Id | When | Effect |
|---|---|---|
| `INC-0914` | 14 Sep 2026, 09:10–15:40 ET | App payments posted next day; ~1,900 customers; late fees in error |
| `INC-0923` | 23 Sep 08:00 to 24 Sep 21:00 | Dialer down ~60%; explains the call drop |
| `REL-0926` | 26 Sep 2026 | `channel` renamed to `channel_v2` |
| `POL-0301` | 1 Mar 2026 | Hardship policy v4.2; reduced payment 50% for 3 months |
| `DFI-0812` | 12 Aug 2026, 06:00–09:00 | Bureau load shifted columns for ~10,000 subjects |
| `ECO-0715` | 15 Jul 2026 onward | Windsor-Essex layoffs; hardship context |

## What this layer does not do

- Join every table into one wide row
- Merge two people because they share a phone, an address, or an account
- Treat a Splink score, or a fixed 0.95 cutoff, as a match probability
- Repair a key without a unique, anchored candidate
- Treat the extra 20,000 CRM rows as known duplicates
- Use `record_hash`
- Use protected attributes to match, score, or rank
- Invent an observed-at time for old rows
- Use the voice files
- Let an agent answer benchmark questions before Gate A
