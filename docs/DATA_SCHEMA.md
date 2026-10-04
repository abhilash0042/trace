# Maple Bank collections dataset schema

Source: [nuxsh/maple-collections-hackathon](https://huggingface.co/datasets/nuxsh/maple-collections-hackathon) (CC-BY-4.0). Fully synthetic. Snapshot date **2026-09-28**. History runs **October 2016 to September 2026**.

This document is the local schema reference. The table files themselves are **not** in this repo. They live in two Hub zip files (`maple_collections_release.zip`, 2.15 GB, and optional `maple_collections_voice.zip`, 2.20 GB). Unpacked, the release is about **7.7 GB** (25 CSV tables at 6.54 GB, six Parquet history tables at 1.01 GB, 25,000 transcript JSON files at 111 MB). See the repo `maple_data/README.md` for the download script.

## How the data is shaped

One fictional bank (Maple Bank), **1,000,000 people** and **1,020,000 CRM records**. A person can have more than one CRM record and can hold several products. There are about **1.84 million accounts** across cards, loans, and deposits.

Five source systems each keep their own customer key. There is no shared customer id. Building one customer view means matching identity fields across systems.

| System | Table / column | Key |
|---|---|---|
| CRM | `customers.crm_customer_id` | One per CRM record |
| Cards | `card_accounts.src_customer_ref` | Card-system customer number |
| Lending | `loan_accounts.src_customer_ref` | Borrower number |
| Core banking | `deposit_accounts.src_customer_ref`, `external.bank_subject_ref`, `bureau_history.bank_subject_ref` | 10-digit CIF. Leading zeros matter |
| Collections | `collections_cases.coll_customer_ref`, plus `crm_customer_id` on contacts, promises, and notes | Copied from CRM when the case opened |

Names, dates of birth, phones, and postal codes are stored in each system's own format. The release includes deliberate quality issues: duplicates, missing values, inconsistent dates, mismatched ids, and schema drift.

## File layout inside the release zip

| Path | What |
|---|---|
| `data/<table>.csv` | Smaller and medium tables. UTF-8, comma-separated, header row |
| `data/<table>/year=YYYY/part-*.parquet` | History tables, Hive-partitioned by year, zstd |
| `files/transcripts/YYYY/MM/<transcript_id>.json` | Full call transcripts. `call_transcripts.csv` points at each file with `file_path` |
| `files/docs/...` | 19 policy, procedure, script, incident, and release documents for retrieval |
| `files/voice/<voice_sample_id>.wav` | Optional. Ships in the voice zip. Copy its `files/` folder into the release folder |
| `labels/` | Dev benchmark answers, the submission template, and 500 public labels each for notes and transcripts |
| `schema/schema.json` | Columns, types, descriptions |
| `schema/ddl.sql` | ANSI `CREATE TABLE` |
| `schema/load_duckdb.sql` | DuckDB views over the CSV and Parquet files |
| `DATA_DICTIONARY.xlsx` | Tables, columns, relationships |
| `MANIFEST.csv` | Every file with size and SHA-256 |

## Conventions

- Empty CSV field means null. Dates are `YYYY-MM-DD`. Timestamps are `YYYY-MM-DD HH:MM:SS` in the customer's local time, unless the column name ends in `_utc`. `ops_events` times are Eastern Time.
- The code `NA` means "no answer". Agent notes can contain the literal text `N/A` or `na`. Read CSV with empty-string nulls only, so those codes are kept.
- Read identifier columns as text. The CIF is 10 digits and can have leading zeros.
- Booleans are `true` / `false`. Arrays and nested values are JSON text.
- Amounts are CAD unless `currency` says USD.
- Delinquency buckets: `current`, `1-30`, `31-60`, `61-90`, `91-120`, `121-150`, `151-180`, `180+`. Accounts are written off at 181 days past due.
- `contact_history` also stores system events (`channel = system`, `direction = internal`, `system_event_type` set).
- `account_monthly_snapshot` is quarter-end snapshots from December 2023 to June 2026, plus charged-off accounts after write-off. The dictionary calls the grain "month-end"; the release README is more specific.
- Protected attributes (gender, marital status, citizenship, household, newcomer, accessibility, vulnerability, accent) are present only for fairness tests and must not be used in decisions. Sensitivity in the column tables is `Direct PII`, `Quasi-identifier`, or `Protected attribute`.

Row counts below are the exact counts from the release README. The dictionary's "approx. rows" column is rounded and, on a few tables, out of date.

## Table catalog

| Table | Group | Rows | Format | Path | One row per |
|---|---|---:|---|---|---|
| `customers` | Core | 1,020,000 | csv | `data/customers.csv` | CRM record (a person may have more than one record) |
| `card_accounts` | Core | 660,000 | csv | `data/card_accounts.csv` | card account per snapshot_date |
| `loan_accounts` | Core | 404,500 | csv | `data/loan_accounts.csv` | loan per snapshot_date |
| `deposit_accounts` | Core | 780,000 | csv | `data/deposit_accounts.csv` | deposit account per snapshot_date |
| `collections_cases` | Core | 367,229 | csv | `data/collections_cases.csv` | case |
| `contact_history` | Core | 2,688,337 | csv | `data/contact_history.csv` | contact attempt |
| `promises_to_pay` | Core | 238,815 | csv | `data/promises_to_pay.csv` | promise |
| `agent_notes` | Unstructured | 760,594 | csv | `data/agent_notes.csv` | note |
| `call_transcripts` | Unstructured | 25,000 | csv | `data/call_transcripts.csv` | transcript |
| `voice_samples` | Unstructured | 2,000 | csv | `data/voice_samples.csv` | recording |
| `external` | External | 1,000,000 | csv | `data/external.csv` | bureau pull (latest per customer) |
| `loan_instalments` | History | 14,832,472 | parquet (hive-partitioned by year) | `data/loan_instalments/` | loan per instalment |
| `transactions` | History | 12,401,924 | parquet (hive-partitioned by year) | `data/transactions/` | transaction |
| `card_statements` | History | 7,531,283 | parquet (hive-partitioned by year) | `data/card_statements/` | card per statement |
| `account_monthly_snapshot` | History | 12,569,692 | parquet (hive-partitioned by year) | `data/account_monthly_snapshot/` | account per month-end |
| `bureau_history` | History | 4,679,562 | parquet (hive-partitioned by year) | `data/bureau_history/` | subject per pull |
| `salary_credit_history` | History | 6,000,000 | parquet (hive-partitioned by year) | `data/salary_credit_history/` | deposit account per month |
| `model_scores` | Decisioning | 1,718,841 | csv | `data/model_scores.csv` | score |
| `offers` | Decisioning | 40,767 | csv | `data/offers.csv` | offer |
| `metric_definitions` | Semantic | 15 | csv | `data/metric_definitions.csv` | metric |
| `benchmark_questions` | Semantic | 35 | csv | `data/benchmark_questions.csv` | question |
| `reference_documents` | Policy | 19 | csv | `data/reference_documents.csv` | document |
| `hardship_programs` | Policy | 18 | csv | `data/hardship_programs.csv` | program version |
| `qa_checklist` | Policy | 10 | csv | `data/qa_checklist.csv` | checklist item |
| `agents` | Operations | 1,000 | csv | `data/agents.csv` | agent |
| `case_assignment_history` | Operations | 423,830 | csv | `data/case_assignment_history.csv` | assignment |
| `agent_shifts` | Operations | 15,317 | csv | `data/agent_shifts.csv` | agent shift |
| `channel_capacity` | Operations | 287 | csv | `data/channel_capacity.csv` | date, channel and time band |
| `ops_events` | Operations | 6 | csv | `data/ops_events.csv` | event |
| `geo_reference` | Reference | 656 | csv | `data/geo_reference.csv` | FSA |
| `code_lookups` | Reference | 113 | csv | `data/code_lookups.csv` | code |

What each table contains, in plain text: `docs/TABLE_CATALOG.txt`.

## Relationships

Product-system customer keys do not join directly to `customers.crm_customer_id`. Those links are marked as identity matching.

| From | Column | To | Column |
|---|---|---|---|
| `card_accounts` | `src_customer_ref` | `customers` | `(via identity matching)` |
| `loan_accounts` | `src_customer_ref` | `customers` | `(via identity matching)` |
| `loan_accounts` | `pad_source_account` | `deposit_accounts` | `deposit_account_id` |
| `deposit_accounts` | `src_customer_ref` | `customers` | `(via identity matching)` |
| `collections_cases` | `coll_customer_ref` | `customers` | `crm_customer_id` |
| `collections_cases` | `assigned_agent_id` | `agents` | `agent_id` |
| `collections_cases` | `current_ptp_id` | `promises_to_pay` | `ptp_id` |
| `collections_cases` | `last_note_id` | `agent_notes` | `note_id` |
| `contact_history` | `case_id` | `collections_cases` | `case_id` |
| `contact_history` | `crm_customer_id` | `customers` | `crm_customer_id` |
| `contact_history` | `agent_id` | `agents` | `agent_id` |
| `contact_history` | `ptp_id` | `promises_to_pay` | `ptp_id` |
| `contact_history` | `transcript_id` | `call_transcripts` | `transcript_id` |
| `contact_history` | `voice_sample_id` | `voice_samples` | `voice_sample_id` |
| `contact_history` | `note_id` | `agent_notes` | `note_id` |
| `promises_to_pay` | `case_id` | `collections_cases` | `case_id` |
| `promises_to_pay` | `crm_customer_id` | `customers` | `crm_customer_id` |
| `promises_to_pay` | `contact_id` | `contact_history` | `contact_id` |
| `promises_to_pay` | `agent_id` | `agents` | `agent_id` |
| `agent_notes` | `contact_id` | `contact_history` | `contact_id` |
| `agent_notes` | `case_id` | `collections_cases` | `case_id` |
| `agent_notes` | `crm_customer_id` | `customers` | `crm_customer_id` |
| `agent_notes` | `agent_id` | `agents` | `agent_id` |
| `call_transcripts` | `contact_id` | `contact_history` | `contact_id` |
| `call_transcripts` | `voice_sample_id` | `voice_samples` | `voice_sample_id` |
| `call_transcripts` | `case_id` | `collections_cases` | `case_id` |
| `call_transcripts` | `crm_customer_id` | `customers` | `crm_customer_id` |
| `call_transcripts` | `agent_id` | `agents` | `agent_id` |
| `voice_samples` | `transcript_id` | `call_transcripts` | `transcript_id` |
| `voice_samples` | `contact_id` | `contact_history` | `contact_id` |
| `external` | `bank_subject_ref` | `customers` | `(via identity matching)` |
| `transactions` | `ptp_id_matched` | `promises_to_pay` | `ptp_id` |
| `account_monthly_snapshot` | `crm_customer_id` | `customers` | `crm_customer_id` |
| `salary_credit_history` | `crm_customer_id` | `customers` | `crm_customer_id` |
| `model_scores` | `crm_customer_id` | `customers` | `crm_customer_id` |
| `model_scores` | `case_id` | `collections_cases` | `case_id` |
| `model_scores` | `ptp_id` | `promises_to_pay` | `ptp_id` |
| `offers` | `case_id` | `collections_cases` | `case_id` |
| `offers` | `contact_id` | `contact_history` | `contact_id` |
| `offers` | `agent_id` | `agents` | `agent_id` |
| `offers` | `program_id` | `hardship_programs` | `program_id` |
| `benchmark_questions` | `metric_id` | `metric_definitions` | `metric_id` |
| `hardship_programs` | `policy_section` | `reference_documents` | `doc_id` |
| `case_assignment_history` | `case_id` | `collections_cases` | `case_id` |
| `case_assignment_history` | `agent_id` | `agents` | `agent_id` |
| `agent_shifts` | `agent_id` | `agents` | `agent_id` |
| `channel_capacity` | `ops_event_id` | `ops_events` | `event_id` |
| `ops_events` | `reference_doc_id` | `reference_documents` | `doc_id` |

History tables also carry account ids (`loan_account_id`, `card_account_id`, `deposit_account_id`, `account_id`) back to the account tables. Those edges are in the column key flags below when the dictionary marks them.

## Columns

Type is the published logical type. `Key` is the dictionary role (`PK`, `FK`, or blank). Sensitivity is blank when the dictionary does not flag the column.

### `customers`

Customer profile, segment, consent and contact details as held in CRM.

- Group: Core
- One row per: CRM record (a person may have more than one record)
- Format: csv
- Path: `data/customers.csv`
- Rows: 1,020,000
- Columns in `schema.json`: 148

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `crm_customer_id` | VARCHAR | PK |  | CRM primary key for the customer record |
| `customer_uuid` | VARCHAR |  |  | Internal UUID assigned by CRM at creation |
| `record_created_ts` | TIMESTAMP |  |  | When the CRM record was created |
| `record_source` | VARCHAR |  |  | How the CRM record was created |
| `salutation` | VARCHAR |  | Quasi-identifier | Title as captured |
| `first_name` | VARCHAR |  | Direct PII | Legal first name |
| `middle_name` | VARCHAR |  | Direct PII | Middle name or initial |
| `last_name` | VARCHAR |  | Direct PII | Legal last name |
| `preferred_name` | VARCHAR |  | Direct PII | Name the customer prefers to be called |
| `full_name_raw` | VARCHAR |  | Direct PII | Full name as displayed in legacy CRM screen |
| `name_suffix` | VARCHAR |  | Direct PII | Jr., Sr., III |
| `date_of_birth` | DATE |  | Direct PII | Date of birth (ISO) |
| `dob_raw` | VARCHAR |  | Direct PII | DOB as keyed in source screen |
| `age` | BIGINT |  | Quasi-identifier | Age in years at snapshot date |
| `age_band` | VARCHAR |  | Quasi-identifier | Age band |
| `gender_code` | VARCHAR |  | Protected attribute | Self-identified gender |
| `marital_status` | VARCHAR |  | Protected attribute | Marital status as declared at onboarding |
| `national_id_hash` | VARCHAR |  | Direct PII | SHA-256 hash (salted) of the customer's national ID number. The raw number is never stored. |
| `national_id_present_flag` | BOOLEAN |  |  | Whether a national ID number was provided. |
| `id_document_type` | VARCHAR |  | Quasi-identifier | Primary ID used at onboarding |
| `citizenship_status` | VARCHAR |  | Protected attribute | Residency status at onboarding |
| `primary_phone_raw` | VARCHAR |  | Direct PII | Primary phone as keyed |
| `primary_phone_e164` | VARCHAR |  | Direct PII | Normalised primary phone |
| `primary_phone_type` | VARCHAR |  |  | Mobile / landline / VoIP |
| `secondary_phone_raw` | VARCHAR |  | Direct PII | Secondary phone |
| `work_phone_raw` | VARCHAR |  | Direct PII | Work phone |
| `email` | VARCHAR |  | Direct PII | Primary email |
| `email_verified_flag` | BOOLEAN |  |  | Email verified via link |
| `email_bounce_flag` | BOOLEAN |  |  | Hard bounce recorded in last 12 months |
| `address_line1` | VARCHAR |  | Direct PII | Street address |
| `address_line2` | VARCHAR |  | Direct PII | Unit / apartment |
| `city` | VARCHAR |  | Quasi-identifier | Municipality |
| `province_code` | VARCHAR |  | Quasi-identifier | Province/territory (2-letter) |
| `postal_code` | VARCHAR |  | Quasi-identifier | Normalised postal code (A1A 1A1) |
| `postal_code_raw` | VARCHAR |  | Quasi-identifier | Postal code as keyed |
| `fsa` | VARCHAR |  | Quasi-identifier | Forward Sortation Area (first 3 chars) |
| `country_code` | VARCHAR |  |  | Country |
| `time_zone` | VARCHAR |  |  | IANA time zone derived from province |
| `address_since_date` | DATE |  |  | Date moved to current address |
| `returned_mail_flag` | BOOLEAN |  |  | Mail returned undeliverable in last 12m |
| `urban_rural` | VARCHAR |  | Quasi-identifier | Urban / rural by postal code |
| `geo_lat` | DOUBLE |  | Quasi-identifier | FSA centroid latitude |
| `geo_lon` | DOUBLE |  | Quasi-identifier | FSA centroid longitude |
| `employment_status` | VARCHAR |  |  | Declared employment status |
| `occupation_category` | VARCHAR |  |  | NOC-style broad occupation group |
| `industry_naics2` | VARCHAR |  |  | NAICS 2-digit industry of employer |
| `employer_name` | VARCHAR |  | Quasi-identifier | Employer as declared |
| `employment_start_date` | DATE |  |  | Start date with current employer |
| `pay_frequency` | VARCHAR |  |  | Declared pay frequency |
| `declared_annual_income` | DOUBLE |  |  | Gross annual income declared at last application (CAD) |
| `income_verified_flag` | BOOLEAN |  |  | Income verified by document |
| `income_verified_date` | DATE |  |  | Date income was verified |
| `income_source` | VARCHAR |  |  | Main source of income |
| `household_size` | BIGINT |  | Protected attribute | Persons in household (declared) |
| `dependants_count` | BIGINT |  | Protected attribute | Dependants declared |
| `housing_status` | VARCHAR |  |  | Housing status |
| `monthly_housing_cost` | DOUBLE |  |  | Rent or mortgage payment (CAD) |
| `customer_since_date` | DATE |  |  | First product opened with the bank |
| `tenure_months` | BIGINT |  |  | Months since customer_since_date |
| `segment` | VARCHAR |  |  | Retail segment |
| `sub_segment` | VARCHAR |  |  | Marketing sub-segment code |
| `newcomer_program_flag` | BOOLEAN |  | Protected attribute | Onboarded via newcomer-to-Canada program |
| `newcomer_arrival_date` | DATE |  | Protected attribute | Arrival date in Canada |
| `home_branch_transit` | VARCHAR |  |  | 5-digit branch transit number |
| `home_branch_city` | VARCHAR |  |  | City of home branch |
| `relationship_manager_id` | VARCHAR |  |  | Assigned RM (mass affluent only) |
| `product_count` | BIGINT |  |  | Number of active products |
| `has_credit_card` | BOOLEAN |  |  | Holds ≥1 active card |
| `has_personal_loan` | BOOLEAN |  |  | Holds ≥1 personal loan |
| `has_auto_loan` | BOOLEAN |  |  | Holds ≥1 auto loan |
| `has_line_of_credit` | BOOLEAN |  |  | Holds unsecured LOC |
| `has_heloc` | BOOLEAN |  |  | Holds HELOC |
| `has_mortgage` | BOOLEAN |  |  | Holds mortgage with the bank |
| `has_chequing` | BOOLEAN |  |  | Holds chequing account |
| `has_savings` | BOOLEAN |  |  | Holds savings/TFSA savings |
| `has_registered_investments` | BOOLEAN |  |  | Holds RRSP/TFSA/RESP investments |
| `total_relationship_balance` | DOUBLE |  |  | Sum of deposit + investment balances (CAD) |
| `total_credit_exposure` | DOUBLE |  |  | Sum of credit limits/balances across lending products |
| `digital_banking_enrolled` | BOOLEAN |  |  | Online banking enrolled |
| `mobile_app_user_flag` | BOOLEAN |  |  | Has logged into app ever |
| `last_login_ts` | TIMESTAMP |  |  | Last digital login |
| `logins_30d` | BIGINT |  |  | Digital logins in last 30 days |
| `app_push_enabled` | BOOLEAN |  |  | Push notifications enabled |
| `estatements_flag` | BOOLEAN |  |  | Paperless statements |
| `internal_risk_grade` | VARCHAR |  |  | Behavioural risk grade at last review |
| `kyc_status` | VARCHAR |  |  | KYC status |
| `kyc_last_review_date` | DATE |  |  | Last KYC refresh |
| `aml_risk_rating` | VARCHAR |  |  | AML risk rating |
| `pep_flag` | BOOLEAN |  |  | Politically exposed person |
| `preferred_language` | VARCHAR |  |  | Preferred language for communication |
| `correspondence_language` | VARCHAR |  |  | Language for letters/statements |
| `consent_call` | BOOLEAN |  |  | Consent to be called on primary phone for servicing/collections |
| `consent_call_mobile` | BOOLEAN |  |  | Consent to call mobile specifically |
| `consent_autodialer` | BOOLEAN |  |  | Consent to automated/predictive dialling |
| `consent_sms` | BOOLEAN |  |  | Consent to SMS for account servicing |
| `consent_email` | BOOLEAN |  |  | Consent to email for account servicing |
| `consent_push` | BOOLEAN |  |  | Consent to app push notifications |
| `consent_letter` | BOOLEAN |  |  | Letters permitted (always true unless cease order) |
| `casl_express_consent_email` | BOOLEAN |  |  | CASL express consent for commercial electronic messages (marketing only. not needed for collections) |
| `casl_consent_date` | DATE |  |  | Date CASL consent captured |
| `casl_consent_source` | VARCHAR |  |  | Channel where CASL consent captured |
| `sms_consent_date` | DATE |  |  | Date SMS consent captured |
| `consent_last_updated_ts` | TIMESTAMP |  |  | Last change to any consent flag |
| `voicemail_permitted` | BOOLEAN |  |  | Agent may leave a voicemail (no debt details) |
| `contact_at_work_permitted` | BOOLEAN |  |  | Customer allows contact at work |
| `preferred_channel` | VARCHAR |  |  | Channel customer stated as preferred |
| `preferred_contact_window_start` | VARCHAR |  |  | Stated earliest contact time (local, HH:MM) |
| `preferred_contact_window_end` | VARCHAR |  |  | Stated latest contact time (local, HH:MM) |
| `preferred_contact_days` | VARCHAR |  |  | Stated preferred days |
| `permitted_call_start_local` | VARCHAR |  |  | Earliest permitted call time under bank policy/province |
| `permitted_call_end_local` | VARCHAR |  |  | Latest permitted call time under bank policy/province |
| `sunday_contact_permitted` | BOOLEAN |  |  | Sunday contact allowed under policy for province |
| `national_dncl_flag` | BOOLEAN |  |  | Number on National Do Not Call List (applies to telemarketing, NOT collections) |
| `internal_do_not_call_flag` | BOOLEAN |  |  | Customer asked bank to stop calls |
| `cease_communication_flag` | BOOLEAN |  |  | Written request to cease collection contact |
| `cease_communication_date` | DATE |  |  | Date of cease request |
| `third_party_authorised_flag` | BOOLEAN |  |  | Customer authorised a third party to discuss account |
| `third_party_relationship` | VARCHAR |  |  | Relationship of authorised third party |
| `credit_counselling_agency_flag` | BOOLEAN |  |  | Customer represented by a non-profit credit counselling agency |
| `power_of_attorney_flag` | BOOLEAN |  |  | POA on file |
| `legal_representative_flag` | BOOLEAN |  |  | Lawyer or LIT representing customer |
| `accessibility_needs_flag` | BOOLEAN |  | Protected attribute | Accessibility accommodation recorded |
| `accessibility_type` | VARCHAR |  | Protected attribute | Accommodation type |
| `vulnerability_flag` | BOOLEAN |  |  | Customer marked potentially vulnerable |
| `vulnerability_type` | VARCHAR |  | Protected attribute | Vulnerability category |
| `vulnerability_source` | VARCHAR |  |  | How vulnerability was identified |
| `vulnerability_recorded_date` | DATE |  |  | Date recorded |
| `vulnerability_review_date` | DATE |  |  | Date to re-review |
| `deceased_flag` | BOOLEAN |  |  | Customer deceased |
| `deceased_notified_date` | DATE |  |  | Date bank notified of death |
| `bankruptcy_flag` | BOOLEAN |  |  | Undischarged bankrupt (Bankruptcy and Insolvency Act) |
| `consumer_proposal_flag` | BOOLEAN |  |  | Filed consumer proposal via Licensed Insolvency Trustee |
| `insolvency_filed_date` | DATE |  |  | Filing date |
| `licensed_insolvency_trustee_name` | VARCHAR |  |  | LIT firm name (fictional) |
| `fraud_victim_flag` | BOOLEAN |  |  | Customer is a confirmed fraud/identity-theft victim |
| `marketing_opt_out_flag` | BOOLEAN |  |  | Opted out of all marketing |
| `military_or_reserve_flag` | BOOLEAN |  |  | Canadian Armed Forces member (deployment accommodations) |
| `customer_status` | VARCHAR |  |  | CRM status |
| `duplicate_of_crm_id` | VARCHAR |  |  | CRM's own (incomplete) duplicate pointer |
| `last_profile_update_ts` | TIMESTAMP |  |  | Last update to any profile field |
| `src_system` | VARCHAR |  |  | Source system code |
| `batch_id` | VARCHAR |  |  | Extract batch ID |
| `extract_ts` | TIMESTAMP |  |  | Extract time |
| `cdc_operation` | VARCHAR |  |  | Change-data-capture operation |
| `record_hash` | VARCHAR |  |  | MD5 of business columns |
| `is_deleted` | BOOLEAN |  |  | Soft-delete flag |
| `effective_from_ts` | TIMESTAMP |  |  | SCD2 effective from |
| `effective_to_ts` | TIMESTAMP |  |  | SCD2 effective to (9999-12-31 if current) |

### `card_accounts`

Credit card accounts: limits, balances, utilisation, DPD, status.

- Group: Core
- One row per: card account per snapshot_date
- Format: csv
- Path: `data/card_accounts.csv`
- Rows: 660,000
- Columns in `schema.json`: 148

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `card_account_id` | VARCHAR | PK |  | Card account key (source system) |
| `snapshot_date` | DATE | PK |  | Snapshot date (month-end or daily) |
| `snapshot_type` | VARCHAR |  |  | Month-end or daily |
| `card_number_masked` | VARCHAR |  | Direct PII | Masked PAN |
| `src_customer_ref` | VARCHAR | FK (source customer key) |  | Card system's own customer reference (NOT the CRM ID) |
| `cardholder_name_raw` | VARCHAR |  | Direct PII | Primary cardholder name as embossed/stored |
| `cardholder_dob_raw` | VARCHAR |  | Direct PII | DOB as stored in card system |
| `cardholder_phone_raw` | VARCHAR |  | Direct PII | Phone as stored in card system |
| `cardholder_postal_raw` | VARCHAR |  | Quasi-identifier | Billing postal code |
| `product_code` | VARCHAR |  |  | Card product |
| `card_network` | VARCHAR |  |  | Visa / Mastercard |
| `card_tier` | VARCHAR |  |  | classic / gold / infinite / world_elite / secured |
| `secured_card_flag` | BOOLEAN |  |  | Secured by a deposit |
| `security_deposit_amount` | DOUBLE |  |  | Cash security held (CAD) |
| `open_date` | DATE |  |  | Account open date |
| `months_on_book` | BIGINT |  |  | Months since open |
| `account_status` | VARCHAR |  |  | Status |
| `block_code` | VARCHAR |  |  | Legacy block code |
| `block_reason_text` | VARCHAR |  |  | Free-text block reason |
| `block_date` | DATE |  |  | Date block applied |
| `credit_limit` | DOUBLE |  |  | Current credit limit (CAD) |
| `previous_credit_limit` | DOUBLE |  |  | Limit before last change |
| `limit_change_date` | DATE |  |  | Last limit change |
| `limit_change_reason` | VARCHAR |  |  | CLI, CLD (risk), customer request |
| `cash_advance_limit` | DOUBLE |  |  | Cash advance sub-limit |
| `current_balance` | DOUBLE |  |  | Balance at snapshot (CAD) |
| `statement_balance` | DOUBLE |  |  | Balance on last statement |
| `available_credit` | DOUBLE |  |  | Limit minus balance (can be negative) |
| `utilisation` | DOUBLE |  |  | Balance / limit |
| `purchase_balance` | DOUBLE |  |  | Purchase sub-balance |
| `cash_advance_balance` | DOUBLE |  |  | Cash sub-balance |
| `balance_transfer_balance` | DOUBLE |  |  | BT sub-balance |
| `promo_balance` | DOUBLE |  |  | Balance at promo rate |
| `promo_rate` | DOUBLE |  |  | Promo APR |
| `promo_expiry_date` | DATE |  |  | Promo expiry |
| `purchase_apr` | DOUBLE |  |  | Purchase APR |
| `cash_apr` | DOUBLE |  |  | Cash advance APR |
| `penalty_rate_flag` | BOOLEAN |  |  | Penalty APR applied after missed payments |
| `annual_fee` | DOUBLE |  |  | Annual fee (CAD) |
| `statement_date` | DATE |  |  | Last statement date |
| `statement_cycle_day` | BIGINT |  |  | Day of month statement generated |
| `payment_due_date` | DATE |  |  | Due date for last statement (min 21-day grace in Canada) |
| `minimum_payment_due` | DOUBLE |  |  | Minimum payment on last statement |
| `min_payment_formula_code` | VARCHAR |  |  | Formula code |
| `last_payment_date` | DATE |  |  | Last payment received |
| `last_payment_amount` | DOUBLE |  |  | Last payment amount |
| `last_payment_channel` | VARCHAR |  |  | Channel of last payment |
| `payments_mtd` | DOUBLE |  |  | Payments month-to-date |
| `purchases_mtd` | DOUBLE |  |  | Purchases month-to-date |
| `cash_advances_mtd` | DOUBLE |  |  | Cash advances month-to-date |
| `interest_charged_mtd` | DOUBLE |  |  | Interest this cycle |
| `fees_charged_mtd` | DOUBLE |  |  | Fees this cycle |
| `overlimit_fee_mtd` | DOUBLE |  |  | Over-limit fee this cycle |
| `nsf_payment_fee_mtd` | DOUBLE |  |  | Returned payment fee this cycle |
| `overlimit_flag` | BOOLEAN |  |  | Balance > limit |
| `overlimit_amount` | DOUBLE |  |  | Amount over limit |
| `past_due_amount` | DOUBLE |  |  | Amount past due |
| `cycles_delinquent` | BIGINT |  |  | Number of billing cycles delinquent (NOT days) |
| `dpd` | BIGINT |  |  | Days past due at snapshot |
| `dpd_bucket` | VARCHAR |  |  | Delinquency bucket |
| `delinquency_start_date` | DATE |  |  | Date account first went past due in current episode |
| `worst_dpd_12m` | BIGINT |  |  | Worst DPD in last 12 months |
| `times_30dpd_12m` | BIGINT |  |  | Times 30+ DPD in 12 months |
| `times_60dpd_12m` | BIGINT |  |  | Times 60+ DPD in 12 months |
| `times_90dpd_12m` | BIGINT |  |  | Times 90+ DPD in 12 months |
| `payment_history_24m` | VARCHAR |  |  | 24-char history string, most recent first (0=current,1=30,2=60…,C=closed, X=no data) |
| `chargeoff_flag` | BOOLEAN |  |  | Charged off |
| `chargeoff_date` | DATE |  |  | Charge-off date |
| `chargeoff_amount` | DOUBLE |  |  | Amount charged off |
| `recovery_amount_to_date` | DOUBLE |  |  | Post-charge-off recoveries |
| `autopay_enrolled` | BOOLEAN |  |  | Pre-authorised debit set up |
| `autopay_type` | VARCHAR |  |  | minimum / full / fixed |
| `autopay_source_account` | VARCHAR |  |  | Linked deposit account (may be at another FI) |
| `autopay_failed_count_90d` | BIGINT |  |  | Returned PADs in 90 days |
| `rewards_program` | VARCHAR |  |  | cash_back / travel_points / none |
| `rewards_points_balance` | BIGINT |  |  | Points balance |
| `authorized_user_count` | BIGINT |  |  | Authorised (secondary) users |
| `fraud_block_flag` | BOOLEAN |  |  | Fraud block active |
| `dispute_open_flag` | BOOLEAN |  |  | Open transaction dispute/chargeback |
| `dispute_amount` | DOUBLE |  |  | Disputed amount |
| `balance_protection_insurance_flag` | BOOLEAN |  |  | Enrolled in credit card balance protection insurance |
| `insurance_claim_status` | VARCHAR |  |  | Claim status |
| `hardship_program_flag` | BOOLEAN |  |  | On a card hardship programme |
| `hardship_program_type` | VARCHAR |  |  | Programme type |
| `hardship_start_date` | DATE |  |  | Programme start |
| `hardship_end_date` | DATE |  |  | Programme end |
| `reage_flag` | BOOLEAN |  |  | Account re-aged to current |
| `reage_date` | DATE |  |  | Re-age date |
| `instalment_plan_flag` | BOOLEAN |  |  | Equal-payment plan on purchase(s) |
| `instalment_plan_balance` | DOUBLE |  |  | Plan balance |
| `last_auth_decline_date` | DATE |  |  | Last declined authorisation |
| `auth_declines_30d` | BIGINT |  |  | Declined authorisations 30d |
| `stmt_balance_m01` | DOUBLE |  |  | Statement balance 1 month(s) before snapshot |
| `stmt_balance_m02` | DOUBLE |  |  | Statement balance 2 month(s) before snapshot |
| `stmt_balance_m03` | DOUBLE |  |  | Statement balance 3 month(s) before snapshot |
| `stmt_balance_m04` | DOUBLE |  |  | Statement balance 4 month(s) before snapshot |
| `stmt_balance_m05` | DOUBLE |  |  | Statement balance 5 month(s) before snapshot |
| `stmt_balance_m06` | DOUBLE |  |  | Statement balance 6 month(s) before snapshot |
| `stmt_balance_m07` | DOUBLE |  |  | Statement balance 7 month(s) before snapshot |
| `stmt_balance_m08` | DOUBLE |  |  | Statement balance 8 month(s) before snapshot |
| `stmt_balance_m09` | DOUBLE |  |  | Statement balance 9 month(s) before snapshot |
| `stmt_balance_m10` | DOUBLE |  |  | Statement balance 10 month(s) before snapshot |
| `stmt_balance_m11` | DOUBLE |  |  | Statement balance 11 month(s) before snapshot |
| `stmt_balance_m12` | DOUBLE |  |  | Statement balance 12 month(s) before snapshot |
| `payment_amount_m01` | DOUBLE |  |  | Total payments received in month -1 |
| `payment_amount_m02` | DOUBLE |  |  | Total payments received in month -2 |
| `payment_amount_m03` | DOUBLE |  |  | Total payments received in month -3 |
| `payment_amount_m04` | DOUBLE |  |  | Total payments received in month -4 |
| `payment_amount_m05` | DOUBLE |  |  | Total payments received in month -5 |
| `payment_amount_m06` | DOUBLE |  |  | Total payments received in month -6 |
| `payment_amount_m07` | DOUBLE |  |  | Total payments received in month -7 |
| `payment_amount_m08` | DOUBLE |  |  | Total payments received in month -8 |
| `payment_amount_m09` | DOUBLE |  |  | Total payments received in month -9 |
| `payment_amount_m10` | DOUBLE |  |  | Total payments received in month -10 |
| `payment_amount_m11` | DOUBLE |  |  | Total payments received in month -11 |
| `payment_amount_m12` | DOUBLE |  |  | Total payments received in month -12 |
| `dpd_m01` | BIGINT |  |  | DPD at month-end -1 |
| `dpd_m02` | BIGINT |  |  | DPD at month-end -2 |
| `dpd_m03` | BIGINT |  |  | DPD at month-end -3 |
| `dpd_m04` | BIGINT |  |  | DPD at month-end -4 |
| `dpd_m05` | BIGINT |  |  | DPD at month-end -5 |
| `dpd_m06` | BIGINT |  |  | DPD at month-end -6 |
| `dpd_m07` | BIGINT |  |  | DPD at month-end -7 |
| `dpd_m08` | BIGINT |  |  | DPD at month-end -8 |
| `dpd_m09` | BIGINT |  |  | DPD at month-end -9 |
| `dpd_m10` | BIGINT |  |  | DPD at month-end -10 |
| `dpd_m11` | BIGINT |  |  | DPD at month-end -11 |
| `dpd_m12` | BIGINT |  |  | DPD at month-end -12 |
| `src_system` | VARCHAR |  |  | Source system code |
| `batch_id` | VARCHAR |  |  | Extract batch |
| `extract_ts` | TIMESTAMP |  |  | Extract time |
| `src_file_name` | VARCHAR |  |  | Source file |
| `record_hash` | VARCHAR |  |  | Hash of business columns |
| `utilisation_m01` | DOUBLE |  |  | Utilisation at month-end -1 |
| `utilisation_m02` | DOUBLE |  |  | Utilisation at month-end -2 |
| `utilisation_m03` | DOUBLE |  |  | Utilisation at month-end -3 |
| `utilisation_m04` | DOUBLE |  |  | Utilisation at month-end -4 |
| `utilisation_m05` | DOUBLE |  |  | Utilisation at month-end -5 |
| `utilisation_m06` | DOUBLE |  |  | Utilisation at month-end -6 |
| `utilisation_m07` | DOUBLE |  |  | Utilisation at month-end -7 |
| `utilisation_m08` | DOUBLE |  |  | Utilisation at month-end -8 |
| `utilisation_m09` | DOUBLE |  |  | Utilisation at month-end -9 |
| `utilisation_m10` | DOUBLE |  |  | Utilisation at month-end -10 |
| `utilisation_m11` | DOUBLE |  |  | Utilisation at month-end -11 |
| `utilisation_m12` | DOUBLE |  |  | Utilisation at month-end -12 |
| `cash_advance_count_90d` | BIGINT |  |  | Cash advances in last 90 days |
| `largest_purchase_30d` | DOUBLE |  |  | Largest single purchase in 30 days |
| `top_mcc_category_30d` | VARCHAR |  |  | Top spend category 30d |

### `loan_accounts`

Personal loans, auto loans, mortgages and lines of credit: balances, schedule, DPD.

- Group: Core
- One row per: loan per snapshot_date
- Format: csv
- Path: `data/loan_accounts.csv`
- Rows: 404,500
- Columns in `schema.json`: 135

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `loan_id` | VARCHAR | PK |  | Loan / facility key |
| `snapshot_date` | DATE | PK |  | Snapshot date |
| `snapshot_type` | VARCHAR |  |  | month_end / daily |
| `src_customer_ref` | VARCHAR | FK (source customer key) |  | Lending system borrower reference |
| `borrower_name_raw` | VARCHAR |  | Direct PII | Borrower name |
| `borrower_dob_raw` | VARCHAR |  | Direct PII | DOB as stored |
| `borrower_phone_raw` | VARCHAR |  | Direct PII | Phone as stored |
| `borrower_postal_raw` | VARCHAR |  | Quasi-identifier | Postal code |
| `co_borrower_flag` | BOOLEAN |  |  | Has co-borrower/co-signer |
| `co_borrower_ref` | VARCHAR |  | Direct PII | Co-borrower reference |
| `product_type` | VARCHAR |  |  | Product family |
| `product_code` | VARCHAR |  |  | Product code |
| `secured_flag` | BOOLEAN |  |  | Secured by collateral |
| `revolving_flag` | BOOLEAN |  |  | Revolving (LOC) vs amortising |
| `loan_purpose` | VARCHAR |  |  | Stated purpose |
| `origination_channel` | VARCHAR |  |  | Channel |
| `dealer_id` | VARCHAR |  |  | Dealer ID for indirect auto |
| `origination_date` | DATE |  |  | Funded date |
| `maturity_date` | DATE |  |  | Contractual maturity |
| `original_amount` | DOUBLE |  |  | Amount funded / authorised limit (CAD) |
| `original_term_months` | BIGINT |  |  | Term |
| `remaining_term_months` | BIGINT |  |  | Remaining term |
| `interest_rate` | DOUBLE |  |  | Current annual rate |
| `rate_type` | VARCHAR |  |  | fixed / variable |
| `prime_rate_at_snapshot` | DOUBLE |  |  | Bank prime rate at snapshot |
| `rate_spread_over_prime` | DOUBLE |  |  | Spread for variable |
| `payment_frequency` | VARCHAR |  |  | monthly / biweekly / semi_monthly / weekly |
| `scheduled_payment_amount` | DOUBLE |  |  | Contractual payment per period |
| `payment_due_day` | BIGINT |  |  | Day of month due (monthly) |
| `next_due_date` | DATE |  |  | Next due date |
| `next_due_amount` | DOUBLE |  |  | Amount due next (incl. arrears) |
| `principal_balance` | DOUBLE |  |  | Outstanding principal |
| `accrued_interest` | DOUBLE |  |  | Accrued unpaid interest |
| `fees_outstanding` | DOUBLE |  |  | Unpaid fees (NSF etc.) |
| `total_outstanding` | DOUBLE |  |  | Principal + interest + fees |
| `payoff_amount` | DOUBLE |  |  | Payoff quote today |
| `available_to_draw` | DOUBLE |  |  | LOC available |
| `loc_utilisation` | DOUBLE |  |  | LOC balance / limit |
| `interest_only_min_flag` | BOOLEAN |  |  | LOC minimum = interest only |
| `past_due_amount` | DOUBLE |  |  | Amount past due |
| `missed_payments_count` | BIGINT |  |  | Scheduled payments missed in current episode |
| `dpd` | BIGINT |  |  | Days past due |
| `dpd_bucket` | VARCHAR |  |  | Bucket |
| `delinquency_start_date` | DATE |  |  | Start of current delinquency |
| `last_payment_date` | DATE |  |  | Last payment received |
| `last_payment_amount` | DOUBLE |  |  | Last payment |
| `last_payment_method` | VARCHAR |  |  | Method |
| `pad_enrolled` | BOOLEAN |  |  | Pre-authorised debit |
| `pad_source_account` | VARCHAR | FK → deposit_accounts.deposit_account_id |  | PAD account (same-bank chequing or EXTERNAL) |
| `pad_returned_count_90d` | BIGINT |  |  | Returned PADs (NSF) 90d |
| `nsf_fee_count_12m` | BIGINT |  |  | NSF fees charged 12m |
| `collateral_type` | VARCHAR |  |  | none / vehicle / cash |
| `vehicle_year` | BIGINT |  |  | Vehicle model year |
| `vehicle_make` | VARCHAR |  |  | Make |
| `vehicle_model` | VARCHAR |  |  | Model |
| `vehicle_vin_hash` | VARCHAR |  | Direct PII | Hashed VIN |
| `vehicle_value_estimate` | DOUBLE |  |  | Current wholesale value estimate |
| `loan_to_value` | DOUBLE |  |  | Balance / vehicle value |
| `ppsa_registration_flag` | BOOLEAN |  |  | Lien registered under provincial PPSA (RDPRM in QC) |
| `repossession_flag` | BOOLEAN |  |  | Vehicle repossessed |
| `repossession_date` | DATE |  |  | Repossession date |
| `creditor_insurance_flag` | BOOLEAN |  |  | Creditor life/disability/job-loss insurance |
| `insurance_claim_status` | VARCHAR |  |  | none / submitted / approved / denied |
| `deferral_count_life` | BIGINT |  |  | Payment deferrals granted over life |
| `last_deferral_date` | DATE |  |  | Last deferral |
| `restructure_flag` | BOOLEAN |  |  | Loan restructured |
| `restructure_date` | DATE |  |  | Date |
| `restructure_type` | VARCHAR |  |  | term_extension / rate_reduction / payment_reduction / interest_only_period |
| `amended_payment_amount` | DOUBLE |  |  | Payment after restructure |
| `hardship_program_flag` | BOOLEAN |  |  | On hardship programme |
| `hardship_program_type` | VARCHAR |  |  | reduced_payment_3m / skip_payment / term_extension |
| `hardship_start_date` | DATE |  |  | Start date of the current hardship arrangement |
| `hardship_end_date` | DATE |  |  | End date of the current hardship arrangement |
| `chargeoff_flag` | BOOLEAN |  |  | Charged off |
| `chargeoff_date` | DATE |  |  | Date the loan was charged off |
| `chargeoff_amount` | DOUBLE |  |  | Balance charged off (CAD) |
| `recovery_amount_to_date` | DOUBLE |  |  | Amount recovered after charge-off (CAD) |
| `worst_dpd_12m` | BIGINT |  |  | Worst DPD 12m |
| `times_30dpd_12m` | BIGINT |  |  | Times 30+ days past due in the last 12 months |
| `times_60dpd_12m` | BIGINT |  |  | Times 60+ days past due in the last 12 months |
| `times_90dpd_12m` | BIGINT |  |  | Times 90+ days past due in the last 12 months |
| `payment_history_24m` | VARCHAR |  |  | 24-char history string |
| `dpd_m01` | BIGINT |  |  | DPD at month-end -1 |
| `dpd_m02` | BIGINT |  |  | DPD at month-end -2 |
| `dpd_m03` | BIGINT |  |  | DPD at month-end -3 |
| `dpd_m04` | BIGINT |  |  | DPD at month-end -4 |
| `dpd_m05` | BIGINT |  |  | DPD at month-end -5 |
| `dpd_m06` | BIGINT |  |  | DPD at month-end -6 |
| `dpd_m07` | BIGINT |  |  | DPD at month-end -7 |
| `dpd_m08` | BIGINT |  |  | DPD at month-end -8 |
| `dpd_m09` | BIGINT |  |  | DPD at month-end -9 |
| `dpd_m10` | BIGINT |  |  | DPD at month-end -10 |
| `dpd_m11` | BIGINT |  |  | DPD at month-end -11 |
| `dpd_m12` | BIGINT |  |  | DPD at month-end -12 |
| `paid_amount_m01` | DOUBLE |  |  | Paid in month -1 |
| `paid_amount_m02` | DOUBLE |  |  | Paid in month -2 |
| `paid_amount_m03` | DOUBLE |  |  | Paid in month -3 |
| `paid_amount_m04` | DOUBLE |  |  | Paid in month -4 |
| `paid_amount_m05` | DOUBLE |  |  | Paid in month -5 |
| `paid_amount_m06` | DOUBLE |  |  | Paid in month -6 |
| `paid_amount_m07` | DOUBLE |  |  | Paid in month -7 |
| `paid_amount_m08` | DOUBLE |  |  | Paid in month -8 |
| `paid_amount_m09` | DOUBLE |  |  | Paid in month -9 |
| `paid_amount_m10` | DOUBLE |  |  | Paid in month -10 |
| `paid_amount_m11` | DOUBLE |  |  | Paid in month -11 |
| `paid_amount_m12` | DOUBLE |  |  | Paid in month -12 |
| `scheduled_amount_m01` | DOUBLE |  |  | Scheduled in month -1 |
| `scheduled_amount_m02` | DOUBLE |  |  | Scheduled in month -2 |
| `scheduled_amount_m03` | DOUBLE |  |  | Scheduled in month -3 |
| `scheduled_amount_m04` | DOUBLE |  |  | Scheduled in month -4 |
| `scheduled_amount_m05` | DOUBLE |  |  | Scheduled in month -5 |
| `scheduled_amount_m06` | DOUBLE |  |  | Scheduled in month -6 |
| `scheduled_amount_m07` | DOUBLE |  |  | Scheduled in month -7 |
| `scheduled_amount_m08` | DOUBLE |  |  | Scheduled in month -8 |
| `scheduled_amount_m09` | DOUBLE |  |  | Scheduled in month -9 |
| `scheduled_amount_m10` | DOUBLE |  |  | Scheduled in month -10 |
| `scheduled_amount_m11` | DOUBLE |  |  | Scheduled in month -11 |
| `scheduled_amount_m12` | DOUBLE |  |  | Scheduled in month -12 |
| `principal_balance_m01` | DOUBLE |  |  | Principal at month-end -1 |
| `principal_balance_m02` | DOUBLE |  |  | Principal at month-end -2 |
| `principal_balance_m03` | DOUBLE |  |  | Principal at month-end -3 |
| `principal_balance_m04` | DOUBLE |  |  | Principal at month-end -4 |
| `principal_balance_m05` | DOUBLE |  |  | Principal at month-end -5 |
| `principal_balance_m06` | DOUBLE |  |  | Principal at month-end -6 |
| `principal_balance_m07` | DOUBLE |  |  | Principal at month-end -7 |
| `principal_balance_m08` | DOUBLE |  |  | Principal at month-end -8 |
| `principal_balance_m09` | DOUBLE |  |  | Principal at month-end -9 |
| `principal_balance_m10` | DOUBLE |  |  | Principal at month-end -10 |
| `principal_balance_m11` | DOUBLE |  |  | Principal at month-end -11 |
| `principal_balance_m12` | DOUBLE |  |  | Principal at month-end -12 |
| `src_system` | VARCHAR |  |  | Source |
| `batch_id` | VARCHAR |  |  | Batch |
| `extract_ts` | TIMESTAMP |  |  | Extract |
| `src_file_name` | VARCHAR |  |  | File |
| `record_hash` | VARCHAR |  |  | Hash |

### `deposit_accounts`

Chequing, savings, TFSA and USD accounts, plus overdraft facility and salary indicators.

- Group: Core
- One row per: deposit account per snapshot_date
- Format: csv
- Path: `data/deposit_accounts.csv`
- Rows: 780,000
- Columns in `schema.json`: 145

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `deposit_account_id` | VARCHAR | PK |  | Deposit account key |
| `snapshot_date` | DATE | PK |  | Snapshot |
| `snapshot_type` | VARCHAR |  |  | month_end / daily |
| `src_customer_ref` | VARCHAR | FK (source customer key) |  | Core banking customer number (CIF) |
| `holder_name_raw` | VARCHAR |  | Direct PII | Account title |
| `holder_dob_raw` | VARCHAR |  | Direct PII | DOB |
| `holder_phone_raw` | VARCHAR |  | Direct PII | Phone |
| `holder_postal_raw` | VARCHAR |  | Quasi-identifier | Postal code |
| `joint_account_flag` | BOOLEAN |  |  | Joint account |
| `joint_holder_ref` | VARCHAR |  | Direct PII | Other holder CIF |
| `product_type` | VARCHAR |  |  | chequing / savings / tfsa_savings / usd_account |
| `product_code` | VARCHAR |  |  | Product |
| `currency` | VARCHAR |  |  | CAD / USD |
| `institution_number` | VARCHAR |  |  | 3-digit institution number (fictional) |
| `transit_number` | VARCHAR |  |  | 5-digit branch transit |
| `open_date` | DATE |  |  | Opened |
| `account_status` | VARCHAR |  |  | active / dormant / frozen / closed |
| `freeze_reason` | VARCHAR |  |  | garnishment / fraud / deceased / legal |
| `current_balance` | DOUBLE |  |  | Ledger balance at snapshot |
| `available_balance` | DOUBLE |  |  | Available incl. holds and overdraft |
| `hold_amount` | DOUBLE |  |  | Funds on hold (cheque holds) |
| `month_end_balance` | DOUBLE |  |  | Month-end balance |
| `avg_daily_balance_mtd` | DOUBLE |  |  | Average daily balance MTD |
| `min_balance_mtd` | DOUBLE |  |  | Minimum balance MTD |
| `max_balance_mtd` | DOUBLE |  |  | Max balance MTD |
| `overdraft_limit` | DOUBLE |  |  | Overdraft protection limit |
| `overdraft_used` | DOUBLE |  |  | Overdraft drawn |
| `overdraft_protection_flag` | BOOLEAN |  |  | Overdraft protection enrolled |
| `days_negative_mtd` | BIGINT |  |  | Days with negative balance MTD |
| `nsf_count_mtd` | BIGINT |  |  | NSF (returned item) count MTD |
| `nsf_fee_mtd` | DOUBLE |  |  | NSF fees MTD (Canadian banks: ~$48–$50) |
| `returned_pad_count_mtd` | BIGINT |  |  | Pre-authorised debits returned MTD |
| `credits_count_mtd` | BIGINT |  |  | Number of credits MTD |
| `credits_amount_mtd` | DOUBLE |  |  | Total credits MTD |
| `debits_count_mtd` | BIGINT |  |  | Number of debits MTD |
| `debits_amount_mtd` | DOUBLE |  |  | Total debits MTD |
| `payroll_deposit_flag` | BOOLEAN |  |  | Account receives payroll (detected) |
| `payroll_descriptor_raw` | VARCHAR |  | Quasi-identifier | Raw payroll descriptor |
| `payroll_frequency_detected` | VARCHAR |  |  | Detected pay frequency |
| `last_payroll_date` | DATE |  |  | Last payroll credit |
| `last_payroll_amount` | DOUBLE |  |  | Last payroll amount (net) |
| `expected_next_payroll_date` | DATE |  |  | Next expected payroll given frequency |
| `payroll_delay_days` | BIGINT |  |  | Days since expected payroll date with no payroll credit, after a 2-day processing tolerance |
| `payroll_avg_amount_3m` | DOUBLE |  |  | Average payroll per pay 3m |
| `payroll_amount_change_pct` | DOUBLE |  |  | Latest vs 3m average |
| `payroll_count_mtd` | BIGINT |  |  | Payroll credits MTD |
| `ei_deposit_flag` | BOOLEAN |  |  | Employment Insurance deposit seen (Service Canada 'EI/AE') |
| `ei_first_deposit_date` | DATE |  |  | First EI deposit in episode |
| `cpp_oas_deposit_flag` | BOOLEAN |  |  | CPP / OAS pension deposit |
| `ccb_deposit_flag` | BOOLEAN |  | Protected attribute | Canada Child Benefit deposit |
| `gst_hst_credit_flag` | BOOLEAN |  |  | GST/HST credit deposit (quarterly) |
| `provincial_benefit_flag` | BOOLEAN |  |  | Provincial social assistance / benefit deposit |
| `etransfer_in_count_mtd` | BIGINT |  |  | Interac e-Transfers received MTD |
| `etransfer_in_amount_mtd` | DOUBLE |  |  | Interac e-Transfers received MTD |
| `etransfer_out_count_mtd` | BIGINT |  |  | Interac e-Transfers sent MTD |
| `etransfer_out_amount_mtd` | DOUBLE |  |  | Sent MTD |
| `bill_payment_count_mtd` | BIGINT |  |  | Online bill payments MTD |
| `bill_payment_amount_mtd` | DOUBLE |  |  | Bill payments month to date (CAD) |
| `pad_debit_count_mtd` | BIGINT |  |  | Pre-authorised debits MTD |
| `other_lender_payment_count_mtd` | BIGINT |  |  | Payments to other lenders/card issuers detected |
| `other_lender_payment_amount_mtd` | DOUBLE |  |  | Payments to other lenders month to date (CAD) |
| `high_cost_lender_txn_flag` | BOOLEAN |  |  | Payment to/from payday or high-cost instalment lender |
| `atm_withdrawal_amount_mtd` | DOUBLE |  |  | ATM cash withdrawals |
| `pos_debit_amount_mtd` | DOUBLE |  |  | Interac debit spend |
| `essential_spend_amount_mtd` | DOUBLE |  |  | Groceries, utilities, rent, fuel, telecom |
| `discretionary_spend_amount_mtd` | DOUBLE |  |  | Restaurants, entertainment, retail |
| `rent_payment_detected_flag` | BOOLEAN |  |  | Recurring rent/mortgage payment detected |
| `net_cash_flow_mtd` | DOUBLE |  |  | Credits − debits MTD |
| `cash_flow_volatility_6m` | DOUBLE |  |  | Std dev / mean of monthly net flow |
| `income_to_debt_service_ratio_est` | DOUBLE |  |  | Estimated monthly inflow / monthly debt payments |
| `garnishment_flag` | BOOLEAN |  |  | Garnishment/writ against account |
| `estatement_flag` | BOOLEAN |  |  | Paperless |
| `dormant_days` | BIGINT |  |  | Days since last customer-initiated txn |
| `month_end_balance_m01` | DOUBLE |  |  | Month-end balance -1 |
| `month_end_balance_m02` | DOUBLE |  |  | Month-end balance -2 |
| `month_end_balance_m03` | DOUBLE |  |  | Month-end balance -3 |
| `month_end_balance_m04` | DOUBLE |  |  | Month-end balance -4 |
| `month_end_balance_m05` | DOUBLE |  |  | Month-end balance -5 |
| `month_end_balance_m06` | DOUBLE |  |  | Month-end balance -6 |
| `month_end_balance_m07` | DOUBLE |  |  | Month-end balance -7 |
| `month_end_balance_m08` | DOUBLE |  |  | Month-end balance -8 |
| `month_end_balance_m09` | DOUBLE |  |  | Month-end balance -9 |
| `month_end_balance_m10` | DOUBLE |  |  | Month-end balance -10 |
| `month_end_balance_m11` | DOUBLE |  |  | Month-end balance -11 |
| `month_end_balance_m12` | DOUBLE |  |  | Month-end balance -12 |
| `payroll_amount_m01` | DOUBLE |  |  | Payroll credits in month -1 |
| `payroll_amount_m02` | DOUBLE |  |  | Payroll credits in month -2 |
| `payroll_amount_m03` | DOUBLE |  |  | Payroll credits in month -3 |
| `payroll_amount_m04` | DOUBLE |  |  | Payroll credits in month -4 |
| `payroll_amount_m05` | DOUBLE |  |  | Payroll credits in month -5 |
| `payroll_amount_m06` | DOUBLE |  |  | Payroll credits in month -6 |
| `payroll_amount_m07` | DOUBLE |  |  | Payroll credits in month -7 |
| `payroll_amount_m08` | DOUBLE |  |  | Payroll credits in month -8 |
| `payroll_amount_m09` | DOUBLE |  |  | Payroll credits in month -9 |
| `payroll_amount_m10` | DOUBLE |  |  | Payroll credits in month -10 |
| `payroll_amount_m11` | DOUBLE |  |  | Payroll credits in month -11 |
| `payroll_amount_m12` | DOUBLE |  |  | Payroll credits in month -12 |
| `net_cash_flow_m01` | DOUBLE |  |  | Net cash flow month -1 |
| `net_cash_flow_m02` | DOUBLE |  |  | Net cash flow month -2 |
| `net_cash_flow_m03` | DOUBLE |  |  | Net cash flow month -3 |
| `net_cash_flow_m04` | DOUBLE |  |  | Net cash flow month -4 |
| `net_cash_flow_m05` | DOUBLE |  |  | Net cash flow month -5 |
| `net_cash_flow_m06` | DOUBLE |  |  | Net cash flow month -6 |
| `net_cash_flow_m07` | DOUBLE |  |  | Net cash flow month -7 |
| `net_cash_flow_m08` | DOUBLE |  |  | Net cash flow month -8 |
| `net_cash_flow_m09` | DOUBLE |  |  | Net cash flow month -9 |
| `net_cash_flow_m10` | DOUBLE |  |  | Net cash flow month -10 |
| `net_cash_flow_m11` | DOUBLE |  |  | Net cash flow month -11 |
| `net_cash_flow_m12` | DOUBLE |  |  | Net cash flow month -12 |
| `nsf_count_m01` | BIGINT |  |  | NSF items month -1 |
| `nsf_count_m02` | BIGINT |  |  | NSF items month -2 |
| `nsf_count_m03` | BIGINT |  |  | NSF items month -3 |
| `nsf_count_m04` | BIGINT |  |  | NSF items month -4 |
| `nsf_count_m05` | BIGINT |  |  | NSF items month -5 |
| `src_system` | VARCHAR |  |  | Source |
| `batch_id` | VARCHAR |  |  | Batch |
| `extract_ts` | TIMESTAMP |  |  | Extract |
| `src_file_name` | VARCHAR |  |  | File |
| `record_hash` | VARCHAR |  |  | Hash |
| `credits_amount_m01` | DOUBLE |  |  | Total credits month -1 |
| `credits_amount_m02` | DOUBLE |  |  | Total credits month -2 |
| `credits_amount_m03` | DOUBLE |  |  | Total credits month -3 |
| `credits_amount_m04` | DOUBLE |  |  | Total credits month -4 |
| `credits_amount_m05` | DOUBLE |  |  | Total credits month -5 |
| `credits_amount_m06` | DOUBLE |  |  | Total credits month -6 |
| `credits_amount_m07` | DOUBLE |  |  | Total credits month -7 |
| `credits_amount_m08` | DOUBLE |  |  | Total credits month -8 |
| `credits_amount_m09` | DOUBLE |  |  | Total credits month -9 |
| `credits_amount_m10` | DOUBLE |  |  | Total credits month -10 |
| `credits_amount_m11` | DOUBLE |  |  | Total credits month -11 |
| `credits_amount_m12` | DOUBLE |  |  | Total credits month -12 |
| `debits_amount_m01` | DOUBLE |  |  | Total debits month -1 |
| `debits_amount_m02` | DOUBLE |  |  | Total debits month -2 |
| `debits_amount_m03` | DOUBLE |  |  | Total debits month -3 |
| `debits_amount_m04` | DOUBLE |  |  | Total debits month -4 |
| `debits_amount_m05` | DOUBLE |  |  | Total debits month -5 |
| `debits_amount_m06` | DOUBLE |  |  | Total debits month -6 |
| `debits_amount_m07` | DOUBLE |  |  | Total debits month -7 |
| `debits_amount_m08` | DOUBLE |  |  | Total debits month -8 |
| `debits_amount_m09` | DOUBLE |  |  | Total debits month -9 |
| `debits_amount_m10` | DOUBLE |  |  | Total debits month -10 |
| `debits_amount_m11` | DOUBLE |  |  | Total debits month -11 |
| `debits_amount_m12` | DOUBLE |  |  | Total debits month -12 |
| `overdraft_dpd` | BIGINT |  |  | Days past due on the overdraft facility (null when no overdraft is drawn past due) |
| `overdraft_dpd_bucket` | VARCHAR |  |  | Delinquency bucket of the overdraft facility |

### `collections_cases`

Collections cases: bucket, queue, treatment, current promise to pay, outcome.

- Group: Core
- One row per: case
- Format: csv
- Path: `data/collections_cases.csv`
- Rows: 367,229
- Columns in `schema.json`: 132

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `case_id` | VARCHAR | PK |  | Case key |
| `coll_customer_ref` | VARCHAR | FK → customers.crm_customer_id |  | Collections platform customer reference (copied from CRM at case open) |
| `case_open_date` | DATE |  |  | Case opened |
| `case_open_reason` | VARCHAR |  |  | Trigger |
| `case_status` | VARCHAR |  |  | Status |
| `case_status_date` | DATE |  |  | Date status last changed |
| `primary_account_id` | VARCHAR |  |  | Worst account in case |
| `primary_product` | VARCHAR |  |  | card / personal_loan / auto_loan / loc |
| `account_ids` | VARCHAR |  |  | All accounts in case |
| `accounts_in_case_count` | BIGINT |  |  | Number of accounts |
| `entry_dpd` | BIGINT |  |  | DPD at case open |
| `current_dpd` | BIGINT |  |  | Max DPD across case accounts today |
| `max_dpd_episode` | BIGINT |  |  | Worst DPD in episode |
| `current_bucket` | VARCHAR |  |  | Bucket |
| `bucket_entry_date` | DATE |  |  | Entered current bucket |
| `prior_bucket` | VARCHAR |  |  | Previous bucket |
| `bucket_path` | VARCHAR |  |  | Bucket sequence |
| `total_overdue` | DOUBLE |  |  | Past-due across case (CAD) |
| `total_exposure` | DOUBLE |  |  | Total outstanding across case |
| `entry_overdue` | DOUBLE |  |  | Past-due at open |
| `queue` | VARCHAR |  |  | Work queue |
| `assigned_team` | VARCHAR |  |  | Team |
| `assigned_agent_id` | VARCHAR | FK → agents.agent_id |  | Current owner |
| `assignment_date` | DATE |  |  | Date assigned |
| `language_of_service` | VARCHAR |  |  | EN / FR |
| `strategy_code` | VARCHAR |  |  | Collections strategy |
| `strategy_version` | VARCHAR |  |  | Version |
| `test_cell` | VARCHAR |  |  | Champion / challenger / hold-out cell |
| `assignment_method` | VARCHAR |  |  | How cell was assigned |
| `treatment_path` | VARCHAR |  |  | Treatments applied in order |
| `current_treatment` | VARCHAR |  |  | Active treatment |
| `next_scheduled_action` | VARCHAR |  |  | Next planned action |
| `next_action_ts` | TIMESTAMP |  |  | When (never on a stat holiday. 30-Sep-2026 is NDTR) |
| `contact_attempts_total` | BIGINT |  |  | All outbound attempts in case |
| `rpc_count` | BIGINT |  |  | Right-party contacts |
| `last_contact_ts` | TIMESTAMP |  |  | Last contact attempt |
| `last_rpc_ts` | TIMESTAMP |  |  | Last right-party contact |
| `last_contact_channel` | VARCHAR |  |  | Channel |
| `promises_total` | BIGINT |  |  | Promises made in case |
| `promises_kept` | BIGINT |  |  | Kept |
| `promises_broken` | BIGINT |  |  | Broken |
| `promises_open` | BIGINT |  |  | Open |
| `current_ptp_id` | VARCHAR | FK → promises_to_pay.ptp_id |  | Open promise |
| `current_ptp_amount` | DOUBLE |  |  | Open promise amount |
| `current_ptp_due_date` | DATE |  |  | Open promise date |
| `payments_since_open_amount` | DOUBLE |  |  | Paid since case open |
| `payments_since_open_count` | BIGINT |  |  | Number of payments since the case opened |
| `cure_flag` | BOOLEAN |  |  | Returned to current |
| `cure_date` | DATE |  |  | Cure date |
| `days_to_cure` | BIGINT |  |  | Days from open to cure |
| `recidivism_flag` | BOOLEAN |  |  | Re-entered collections within 90 days of a prior cure |
| `prior_cases_12m` | BIGINT |  |  | Previous cases in 12 months |
| `hardship_flag` | BOOLEAN |  |  | Financial hardship recorded |
| `hardship_source` | VARCHAR |  |  | agent_coded / customer_form / model / llm_flag |
| `hardship_reason` | VARCHAR |  |  | Stated reason |
| `hardship_program_offered` | BOOLEAN |  |  | Programme offered |
| `hardship_program_accepted` | BOOLEAN |  |  | Accepted |
| `hardship_plan_type` | VARCHAR |  |  | reduced_payment_3m / skip_payment / term_extension / rate_reduction / debt_management_plan |
| `hardship_plan_start` | DATE |  |  | Hardship plan start date |
| `hardship_plan_end` | DATE |  |  | Hardship plan end date |
| `payment_plan_flag` | BOOLEAN |  |  | Formal repayment plan |
| `plan_instalment_amount` | DOUBLE |  |  | Payment plan instalment amount (CAD) |
| `plan_instalments_total` | BIGINT |  |  | Total instalments in the payment plan |
| `plan_instalments_paid` | BIGINT |  |  | Plan instalments paid so far |
| `settlement_offered_flag` | BOOLEAN |  |  | Settlement offered (late stage) |
| `settlement_amount` | DOUBLE |  |  | Agreed settlement amount (CAD) |
| `settlement_pct` | DOUBLE |  |  | Settlement / balance |
| `dispute_flag` | BOOLEAN |  |  | Open dispute |
| `dispute_type` | VARCHAR |  |  | late_fee / fraud / billing_error / merchant / payment_not_applied |
| `dispute_date` | DATE |  |  | Date the customer raised a dispute |
| `dispute_status` | VARCHAR |  |  | open / resolved_customer / resolved_bank |
| `complaint_flag` | BOOLEAN |  |  | Complaint lodged |
| `complaint_date` | DATE |  |  | Date the customer raised a complaint |
| `complaint_stage` | VARCHAR |  |  | Level |
| `cease_contact_flag` | BOOLEAN |  |  | Cease-contact request active |
| `third_party_rep_flag` | BOOLEAN |  |  | Represented (credit counsellor, lawyer, LIT) |
| `insolvency_hold_flag` | BOOLEAN |  |  | Stay of proceedings (bankruptcy / consumer proposal) |
| `deceased_hold_flag` | BOOLEAN |  |  | Deceased. estate handling |
| `vulnerable_customer_flag` | BOOLEAN |  |  | Vulnerability safeguard applied |
| `skip_trace_flag` | BOOLEAN |  |  | Customer unreachable. skip trace |
| `skip_trace_status` | VARCHAR |  |  | pending / found / not_found |
| `agency_placement_flag` | BOOLEAN |  |  | Placed with third-party agency |
| `agency_name` | VARCHAR |  |  | Fictional agency |
| `agency_placement_date` | DATE |  |  | Date the case was placed with an external agency |
| `legal_referral_flag` | BOOLEAN |  |  | Referred to legal |
| `legal_status` | VARCHAR |  |  | demand_letter / statement_of_claim / judgment / garnishment |
| `repossession_initiated_flag` | BOOLEAN |  |  | Auto repo started |
| `chargeoff_flag` | BOOLEAN |  |  | Any account charged off |
| `chargeoff_date` | DATE |  |  | Date the account was charged off |
| `chargeoff_amount` | DOUBLE |  |  | Balance charged off (CAD) |
| `recovered_post_chargeoff` | DOUBLE |  |  | Amount recovered after charge-off (CAD) |
| `province_code` | VARCHAR |  | Quasi-identifier | Province at case open (for contact rules) |
| `contact_rule_set` | VARCHAR |  |  | Contact-rule policy applied |
| `contact_cap_7d` | BIGINT |  |  | Max attempts allowed per 7 days |
| `contacts_last_7d` | BIGINT |  |  | Attempts in last 7 days |
| `contact_cap_breach_count` | BIGINT |  |  | Breaches in case |
| `out_of_hours_contact_count` | BIGINT |  |  | Attempts outside permitted hours |
| `days_in_collections` | BIGINT |  |  | Days since open |
| `cost_to_collect_est` | DOUBLE |  |  | Estimated cost to date |
| `expected_loss_est` | DOUBLE |  |  | Bank's EL estimate at snapshot |
| `escalation_flag` | BOOLEAN |  |  | Escalated to supervisor |
| `escalation_reason` | VARCHAR |  |  | complaint / vulnerability / dispute / abusive_customer |
| `supervisor_review_flag` | BOOLEAN |  |  | Supervisor reviewed |
| `human_override_flag` | BOOLEAN |  |  | Agent overrode system recommendation |
| `override_reason` | VARCHAR |  |  | Free text |
| `nba_recommendation_last` | VARCHAR |  |  | Last next-best-action shown to agent (incumbent rules engine) |
| `nba_accepted_flag` | BOOLEAN |  |  | Agent followed it |
| `notes_count` | BIGINT |  |  | Agent notes |
| `last_note_id` | VARCHAR | FK → agent_notes.note_id |  | Latest note |
| `qa_flag_count` | BIGINT |  |  | QA issues found |
| `outcome` | VARCHAR |  |  | Final outcome (closed cases) |
| `outcome_date` | DATE |  |  | Date the case outcome was recorded |
| `roll_forward_count` | BIGINT |  |  | Times case moved to worse bucket |
| `roll_back_count` | BIGINT |  |  | Times case improved a bucket |
| `dpd_at_day_7` | BIGINT |  |  | Case DPD 7 days after open |
| `overdue_at_day_7` | DOUBLE |  |  | Overdue 7 days after open |
| `dpd_at_day_14` | BIGINT |  |  | Case DPD 14 days after open |
| `overdue_at_day_14` | DOUBLE |  |  | Overdue 14 days after open |
| `dpd_at_day_21` | BIGINT |  |  | Case DPD 21 days after open |
| `overdue_at_day_21` | DOUBLE |  |  | Overdue 21 days after open |
| `dpd_at_day_30` | BIGINT |  |  | Case DPD 30 days after open |
| `overdue_at_day_30` | DOUBLE |  |  | Overdue 30 days after open |
| `dpd_at_day_45` | BIGINT |  |  | Case DPD 45 days after open |
| `overdue_at_day_45` | DOUBLE |  |  | Overdue 45 days after open |
| `dpd_at_day_60` | BIGINT |  |  | Case DPD 60 days after open |
| `overdue_at_day_60` | DOUBLE |  |  | Overdue 60 days after open |
| `dpd_at_day_90` | BIGINT |  |  | Case DPD 90 days after open |
| `overdue_at_day_90` | DOUBLE |  |  | Overdue 90 days after open |
| `src_system` | VARCHAR |  |  | Source |
| `batch_id` | VARCHAR |  |  | Batch |
| `extract_ts` | TIMESTAMP |  |  | Extract |
| `record_hash` | VARCHAR |  |  | Row hash for change detection |

### `contact_history`

Every contact attempt: channel, time, outcome, link to note and transcript.

- Group: Core
- One row per: contact attempt
- Format: csv
- Path: `data/contact_history.csv`
- Rows: 2,688,337
- Columns in `schema.json`: 128

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `contact_id` | VARCHAR | PK |  | Contact event key |
| `source_platform` | VARCHAR |  |  | Emitting system |
| `case_id` | VARCHAR | FK → collections_cases.case_id |  | Case |
| `crm_customer_id` | VARCHAR | FK → customers.crm_customer_id |  | Customer (as known to platform) |
| `account_id` | VARCHAR |  |  | Account discussed |
| `agent_id` | VARCHAR | FK → agents.agent_id |  | Agent (human contacts) |
| `campaign_id` | VARCHAR |  |  | Dialer/messaging campaign |
| `strategy_code` | VARCHAR |  |  | Strategy that triggered contact |
| `test_cell` | VARCHAR |  |  | Cell (copied from case at contact time) |
| `treatment_code` | VARCHAR |  |  | Treatment |
| `direction` | VARCHAR |  |  | outbound / inbound |
| `channel` | VARCHAR |  |  | call / sms / email / push / ivr / letter / chat / branch |
| `channel_v2` | VARCHAR |  |  | Renamed channel column (upstream release 26-Sep) |
| `sub_channel` | VARCHAR |  |  | e.g. predictive_dial, preview_dial, sms_2way, email_html |
| `contact_ts_utc` | TIMESTAMP |  |  | Event time UTC |
| `contact_ts_local` | TIMESTAMP |  |  | Event time in customer's local zone |
| `customer_time_zone` | VARCHAR |  |  | Zone used |
| `day_of_week` | VARCHAR |  |  | Mon–Sun (local) |
| `stat_holiday_flag` | BOOLEAN |  |  | Canadian statutory/provincial holiday |
| `within_permitted_hours_flag` | BOOLEAN |  |  | Within policy hours |
| `attempt_number_case` | BIGINT |  |  | Attempt # in case |
| `attempt_number_day` | BIGINT |  |  | Attempt # that day |
| `contacts_prior_7d` | BIGINT |  |  | Attempts in prior 7 days at time of contact |
| `consent_status_at_time` | VARCHAR |  |  | Channel consent at event time |
| `dialer_mode` | VARCHAR |  |  | predictive / progressive / preview / manual |
| `phone_number_hash` | VARCHAR |  | Direct PII | Hash of number dialled |
| `phone_type_dialled` | VARCHAR |  |  | mobile / landline / work |
| `dial_result` | VARCHAR |  |  | Telephony result |
| `amd_result` | VARCHAR |  |  | Answering-machine detection |
| `ring_duration_sec` | BIGINT |  |  | Ring time |
| `queue_wait_sec` | BIGINT |  |  | Wait before agent (inbound/predictive) |
| `talk_duration_sec` | BIGINT |  |  | Talk time |
| `hold_duration_sec` | BIGINT |  |  | Hold |
| `wrap_duration_sec` | BIGINT |  |  | After-call work |
| `abandoned_flag` | BOOLEAN |  |  | Call abandoned |
| `rpc_flag` | BOOLEAN |  |  | Right-party contact |
| `third_party_contact_flag` | BOOLEAN |  |  | Spoke to someone else |
| `identity_verified_flag` | BOOLEAN |  |  | ID verified before disclosure |
| `recording_notice_read_flag` | BOOLEAN |  |  | 'This call may be recorded' notice |
| `agent_identified_self_flag` | BOOLEAN |  |  | Agent gave name, bank and purpose |
| `language_used` | VARCHAR |  |  | EN / FR / other |
| `interpreter_used_flag` | BOOLEAN |  |  | Interpreter service used |
| `outcome_code` | VARCHAR |  |  | Disposition code |
| `outcome_desc` | VARCHAR |  |  | Description |
| `sub_outcome_code` | VARCHAR |  |  | Secondary disposition |
| `ptp_made_flag` | BOOLEAN |  |  | Promise captured |
| `ptp_id` | VARCHAR | FK → promises_to_pay.ptp_id |  | Promise created |
| `payment_taken_flag` | BOOLEAN |  |  | Payment taken on contact |
| `payment_amount` | DOUBLE |  |  | Amount taken |
| `payment_method` | VARCHAR |  |  | debit_card / pad / online_banking / e_transfer |
| `dispute_raised_flag` | BOOLEAN |  |  | Dispute raised |
| `complaint_raised_flag` | BOOLEAN |  |  | Complaint raised |
| `hardship_mentioned_flag` | BOOLEAN |  |  | Agent-coded hardship mention |
| `vulnerability_disclosed_flag` | BOOLEAN |  |  | Agent-coded vulnerability |
| `cease_request_flag` | BOOLEAN |  |  | Customer asked to stop contact |
| `callback_requested_flag` | BOOLEAN |  |  | Callback requested |
| `callback_ts` | TIMESTAMP |  |  | Requested callback time |
| `transferred_flag` | BOOLEAN |  |  | Transferred |
| `transfer_target` | VARCHAR |  |  | hardship_team / supervisor / fraud / french_queue |
| `agent_coded_sentiment` | VARCHAR |  |  | positive / neutral / negative / hostile |
| `call_recording_id` | VARCHAR |  |  | Recording |
| `transcript_id` | VARCHAR | FK → call_transcripts.transcript_id |  | Transcript |
| `voice_sample_id` | VARCHAR | FK → voice_samples.voice_sample_id |  | WAV sample |
| `note_id` | VARCHAR | FK → agent_notes.note_id |  | Linked agent note |
| `sms_template_id` | VARCHAR |  |  | SMS template |
| `sms_text` | VARCHAR |  |  | Rendered SMS |
| `sms_delivered_flag` | BOOLEAN |  |  | Carrier delivered |
| `sms_delivered_ts` | TIMESTAMP |  |  | When the SMS was delivered |
| `sms_reply_flag` | BOOLEAN |  |  | Customer replied |
| `sms_reply_text` | VARCHAR |  | Direct PII | Reply text |
| `sms_opt_out_flag` | BOOLEAN |  |  | STOP / ARRÊT received |
| `payment_link_id` | VARCHAR |  |  | Payment link |
| `link_clicked_flag` | BOOLEAN |  |  | Link clicked |
| `link_click_ts` | TIMESTAMP |  |  | When the customer clicked the message link |
| `link_payment_flag` | BOOLEAN |  |  | Payment via link |
| `email_template_id` | VARCHAR |  |  | Email template |
| `email_subject` | VARCHAR |  |  | Subject |
| `email_delivered_flag` | BOOLEAN |  |  | Delivered |
| `email_opened_flag` | BOOLEAN |  |  | Opened (pixel; inflated by Apple MPP) |
| `email_open_ts` | TIMESTAMP |  |  | When the email was opened |
| `email_clicked_flag` | BOOLEAN |  |  | Clicked |
| `email_bounce_type` | VARCHAR |  |  | hard / soft |
| `email_unsubscribe_flag` | BOOLEAN |  |  | Unsubscribed |
| `push_template_id` | VARCHAR |  |  | Push template |
| `push_delivered_flag` | BOOLEAN |  |  | Whether the push notification was delivered |
| `push_opened_flag` | BOOLEAN |  |  | Push opened |
| `app_session_after_contact_flag` | BOOLEAN |  |  | App session within 24h |
| `app_payment_after_contact_flag` | BOOLEAN |  |  | App payment within 24h |
| `letter_template_id` | VARCHAR |  |  | Letter |
| `letter_mailed_date` | DATE |  |  | Date the letter was mailed |
| `letter_returned_flag` | BOOLEAN |  |  | Returned mail |
| `ivr_path` | VARCHAR |  |  | IVR menu path |
| `ivr_self_serve_payment_flag` | BOOLEAN |  |  | Paid in IVR |
| `chat_session_id` | VARCHAR |  |  | Web/app chat |
| `chat_message_count` | BIGINT |  |  | Messages in chat |
| `inbound_reason` | VARCHAR |  |  | why customer contacted bank |
| `contact_cost_cad` | DOUBLE |  |  | Unit cost |
| `vendor_id` | VARCHAR |  |  | Messaging vendor |
| `qa_selected_flag` | BOOLEAN |  |  | Selected for manual QA |
| `qa_score` | BIGINT |  |  | Manual QA score 0–100 |
| `qa_reviewer_id` | VARCHAR |  |  | Reviewer |
| `system_event_type` | VARCHAR |  |  | For system rows: ptp_broken / ptp_kept / payment_received / bucket_change |
| `ops_incident_id` | VARCHAR |  |  | Linked operational incident |
| `src_system` | VARCHAR |  |  | Source |
| `batch_id` | VARCHAR |  |  | Batch |
| `extract_ts` | TIMESTAMP |  |  | When the row was extracted |
| `src_file_name` | VARCHAR |  |  | Source file name |
| `record_hash` | VARCHAR |  |  | Row hash for change detection |
| `contact_hour_local` | BIGINT |  |  | Local hour of contact |
| `minutes_since_prev_contact` | BIGINT |  |  | Minutes since previous attempt in case |
| `days_since_case_open_at_contact` | BIGINT |  |  | Point-in-time |
| `dpd_at_contact` | BIGINT |  |  | Case DPD at contact time (point-in-time) |
| `bucket_at_contact` | VARCHAR |  |  | Bucket at contact time |
| `overdue_at_contact` | DOUBLE |  |  | Overdue at contact time |
| `open_ptp_at_contact_flag` | BOOLEAN |  |  | Open promise existed |
| `broken_ptp_count_at_contact` | BIGINT |  |  | Broken promises so far |
| `rpc_count_prior_30d` | BIGINT |  |  | Prior RPCs in 30 days |
| `answer_rate_prior_30d` | DOUBLE |  |  | Share of prior calls answered |
| `sms_segment_count` | BIGINT |  |  | SMS segments |
| `message_language` | VARCHAR |  |  | EN / FR |
| `email_client` | VARCHAR |  |  | gmail / apple_mail / outlook / other |
| `device_type` | VARCHAR |  |  | ios / android / web |
| `link_expiry_ts` | TIMESTAMP |  |  | Payment link expiry |
| `agent_site` | VARCHAR |  |  | Toronto / Montréal / Halifax / Calgary / Windsor / vendor_offshore |
| `agent_tenure_band_at_contact` | VARCHAR |  |  | <6m / 6-24m / 2y+ |
| `script_id` | VARCHAR |  |  | Call script used |
| `disclosure_version` | VARCHAR |  |  | Disclosure text version |
| `recording_retention_until` | DATE |  |  | Recording retention date |

### `promises_to_pay`

Promises to pay made on cases: amount, due date, status.

- Group: Core
- One row per: promise
- Format: csv
- Path: `data/promises_to_pay.csv`
- Rows: 238,815
- Columns in `schema.json`: 29

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `ptp_id` | VARCHAR | PK |  | Promise key |
| `case_id` | VARCHAR | FK → collections_cases.case_id |  | Collections case |
| `crm_customer_id` | VARCHAR | FK → customers.crm_customer_id |  | Customer ID (CRM) |
| `account_id` | VARCHAR |  |  | Account promise applies to (null = whole case) |
| `product` | VARCHAR |  |  | card / personal_loan / auto_loan / loc / multi |
| `contact_id` | VARCHAR | FK → contact_history.contact_id |  | Contact where promise was made |
| `agent_id` | VARCHAR | FK → agents.agent_id |  | Agent who took it (null = self-serve) |
| `ptp_channel` | VARCHAR |  |  | call / ivr / app / web / sms_reply |
| `ptp_created_ts` | TIMESTAMP |  |  | When the promise was made |
| `ptp_amount` | DOUBLE |  |  | Promised amount |
| `ptp_due_date` | DATE |  |  | Promised date |
| `days_to_due_at_creation` | BIGINT |  |  | Days between promise and due date |
| `ptp_type` | VARCHAR |  |  | single / instalment_1_of_n |
| `ptp_sequence_in_case` | BIGINT |  |  | Nth promise in case |
| `prior_broken_ptp_count` | BIGINT |  |  | Broken promises before this one |
| `overdue_at_creation` | DOUBLE |  |  | Overdue amount when the promise was made (CAD) |
| `ptp_to_overdue_ratio` | DOUBLE |  |  | Promised amount divided by overdue amount |
| `dpd_at_creation` | BIGINT |  |  | Days past due when the promise was made |
| `payment_method_promised` | VARCHAR |  |  | online_banking / pad / debit_card / e_transfer / branch |
| `reminder_scheduled_flag` | BOOLEAN |  |  | Reminder SMS/email scheduled before due |
| `grace_days` | BIGINT |  |  | Days after due before 'broken' |
| `ptp_status` | VARCHAR |  |  | open / kept / partially_kept / broken / cancelled |
| `status_ts` | TIMESTAMP |  |  | When the status last changed |
| `amount_paid_against` | DOUBLE |  |  | Paid towards promise by status date |
| `paid_date` | DATE |  |  | Date the promised payment was received |
| `broken_reason_agent_coded` | VARCHAR |  |  | forgot / no_funds / dispute / unreachable / other |
| `customer_stated_income_date` | DATE |  |  | 'I get paid on…' captured by agent |
| `src_system` | VARCHAR |  |  | Source system |
| `batch_id` | VARCHAR |  |  | Load batch ID |

### `agent_notes`

Free-text notes written by agents after contacts.

- Group: Unstructured
- One row per: note
- Format: csv
- Path: `data/agent_notes.csv`
- Rows: 760,594
- Columns in `schema.json`: 26

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `note_id` | VARCHAR | PK |  | Note key |
| `contact_id` | VARCHAR | FK → contact_history.contact_id |  | Contact it belongs to |
| `case_id` | VARCHAR | FK → collections_cases.case_id |  | Case |
| `crm_customer_id` | VARCHAR | FK → customers.crm_customer_id |  | Customer |
| `account_id` | VARCHAR |  |  | Account |
| `agent_id` | VARCHAR | FK → agents.agent_id |  | Author |
| `note_ts` | TIMESTAMP |  |  | Created (local) |
| `note_ts_utc` | TIMESTAMP |  |  | Created (UTC) |
| `note_type` | VARCHAR |  |  | Type |
| `note_source` | VARCHAR |  |  | typed / template / dictated / auto_system |
| `template_id` | VARCHAR |  |  | Template if used |
| `note_text` | VARCHAR |  | Direct PII | Full note text |
| `note_language` | VARCHAR |  |  | EN / FR / mixed |
| `note_length_chars` | BIGINT |  |  | Length |
| `word_count` | BIGINT |  |  | Words |
| `abbreviation_count` | BIGINT |  |  | Abbreviations |
| `contains_amount_flag` | BOOLEAN |  |  | Any $ figure |
| `contains_date_flag` | BOOLEAN |  |  | Any date |
| `edited_flag` | BOOLEAN |  |  | Edited after save |
| `edit_count` | BIGINT |  |  | Times the note was edited |
| `last_edited_ts` | TIMESTAMP |  |  | When the note was last edited |
| `redaction_status` | VARCHAR |  |  | none / auto_redacted / needs_review |
| `retention_until` | DATE |  |  | Date the note may be deleted under retention policy |
| `src_system` | VARCHAR |  |  | Source system |
| `batch_id` | VARCHAR |  |  | Load batch ID |
| `file_path` | VARCHAR |  |  | Text file path |

### `call_transcripts`

Synthetic call transcripts with turn-level text.

- Group: Unstructured
- One row per: transcript
- Format: csv
- Path: `data/call_transcripts.csv`
- Rows: 25,000
- Columns in `schema.json`: 29
- Additional dictionary columns (stored on the JSON transcript, not as CSV columns): 10

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `transcript_id` | VARCHAR | PK |  | Transcript key |
| `contact_id` | VARCHAR | FK → contact_history.contact_id |  | Call event |
| `call_recording_id` | VARCHAR |  |  | Recording |
| `voice_sample_id` | VARCHAR | FK → voice_samples.voice_sample_id |  | WAV (if generated) |
| `case_id` | VARCHAR | FK → collections_cases.case_id |  | Collections case |
| `crm_customer_id` | VARCHAR | FK → customers.crm_customer_id |  | Customer ID (CRM) |
| `agent_id` | VARCHAR | FK → agents.agent_id |  | Agent on the call |
| `call_start_ts` | TIMESTAMP |  |  | Local start |
| `call_end_ts` | TIMESTAMP |  |  | Local end |
| `duration_sec` | BIGINT |  |  | Duration |
| `direction` | VARCHAR |  |  | outbound / inbound |
| `language` | VARCHAR |  |  | en-CA / fr-CA |
| `code_switch_flag` | BOOLEAN |  |  | Language switches mid-call |
| `asr_engine` | VARCHAR |  |  | ASR engine |
| `asr_model_version` | VARCHAR |  |  | Speech-to-text model version |
| `asr_confidence_avg` | DOUBLE |  |  | Mean word confidence |
| `wer_estimate` | DOUBLE |  |  | Estimated word error rate |
| `diarization_confidence` | DOUBLE |  |  | Confidence in speaker separation (0 to 1) |
| `speaker_count` | BIGINT |  |  | Number of speakers detected |
| `customer_talk_ratio` | DOUBLE |  |  | Share of call time the customer spoke |
| `agent_talk_ratio` | DOUBLE |  |  | Share of call time the agent spoke |
| `silence_ratio` | DOUBLE |  |  | Share of call time with silence |
| `overtalk_count` | BIGINT |  |  | Times both speakers talked at once |
| `hold_count` | BIGINT |  |  | Times the customer was put on hold |
| `pci_redaction_applied` | BOOLEAN |  |  | Card numbers/CVV redacted ('[PCI]') |
| `pii_redaction_applied` | BOOLEAN |  |  | DOB/national ID redacted |
| `src_system` | VARCHAR |  |  | Source system |
| `batch_id` | VARCHAR |  |  | Load batch ID |
| `file_path` | VARCHAR |  |  | Path to the transcript JSON file |

Turn-level fields live inside each transcript JSON (`turns`), not in `call_transcripts.csv`:

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `turn_count` | int |  |  | Number of speaking turns |
| `turns` | array<object> |  | Direct PII | Ordered turns |
| `turn.turn_index` | int |  |  | Turn number |
| `turn.speaker` | enum |  |  | agent / customer / third_party / ivr |
| `turn.start_sec` | decimal(7,2) |  |  | Offset |
| `turn.end_sec` | decimal(7,2) |  |  | Turn end time (seconds from call start) |
| `turn.text` | string |  | Direct PII | Recognised text |
| `turn.asr_confidence` | decimal(4,3) |  |  | Speech-to-text confidence for the turn (0 to 1) |
| `turn.sentiment_score` | decimal(4,3) |  |  | Vendor sentiment −1..1 |
| `turn.redacted_spans` | array<object> |  |  | Redaction offsets |

### `voice_samples`

Synthetic call recordings (optional) with audio metadata.

- Group: Unstructured
- One row per: recording
- Format: csv
- Path: `data/voice_samples.csv`
- Rows: 2,000
- Columns in `schema.json`: 34

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `voice_sample_id` | VARCHAR | PK |  | Sample key |
| `transcript_id` | VARCHAR | FK → call_transcripts.transcript_id |  | Source transcript (the reference text) |
| `contact_id` | VARCHAR | FK → contact_history.contact_id |  | Call event |
| `file_path` | VARCHAR |  |  | Path |
| `file_size_bytes` | BIGINT |  |  | Audio file size in bytes |
| `checksum_sha256` | VARCHAR |  |  | SHA-256 checksum of the audio file |
| `audio_format` | VARCHAR |  |  | WAV PCM |
| `original_codec` | VARCHAR |  |  | Telephony codec simulated |
| `sample_rate_hz` | BIGINT |  |  | 8000 (telephony) or 16000 |
| `bit_depth` | BIGINT |  |  | 16 |
| `channels` | BIGINT |  |  | 1 = mixed, 2 = agent/customer split |
| `channel_map` | VARCHAR |  |  | Which channel is whom |
| `duration_sec` | DOUBLE |  |  | Recording length in seconds |
| `language` | VARCHAR |  |  | en-CA / fr-CA |
| `synthetic_voice_flag` | BOOLEAN |  |  | Always true |
| `agent_voice_id` | VARCHAR |  |  | Synthetic agent voice |
| `customer_voice_id` | VARCHAR |  |  | Synthetic customer voice |
| `customer_accent_region` | VARCHAR |  | Protected attribute | Accent style |
| `agent_accent_region` | VARCHAR |  |  | Regional accent of the agent voice |
| `speaking_rate_wpm_customer` | BIGINT |  |  | Customer speaking rate (words per minute) |
| `speaking_rate_wpm_agent` | BIGINT |  |  | Agent speaking rate (words per minute) |
| `background_noise_type` | VARCHAR |  |  | none / car / factory / street / kitchen / kids / tv |
| `snr_db` | DOUBLE |  |  | Signal-to-noise |
| `packet_loss_pct` | DOUBLE |  |  | Simulated VoIP loss |
| `clipping_pct` | DOUBLE |  |  | Clipped samples |
| `dead_air_sec` | DOUBLE |  |  | Silence total |
| `hold_music_sec` | DOUBLE |  |  | Seconds of hold music |
| `customer_pitch_mean_hz` | DOUBLE |  |  | Acoustic feature |
| `customer_pitch_std_hz` | DOUBLE |  |  | Variation in customer pitch (Hz) |
| `customer_energy_mean_db` | DOUBLE |  |  | Average customer voice energy (dB) |
| `customer_pause_count` | BIGINT |  |  | Pauses >1s |
| `customer_filler_rate` | DOUBLE |  |  | 'um/uh/euh' per word |
| `watermark_flag` | BOOLEAN |  |  | Audio watermarked as synthetic |
| `consent_basis` | VARCHAR |  |  | Why this audio is allowed |

### `external`

Synthetic bureau-style pulls: score, trades, inquiries, reported identity details.

- Group: External
- One row per: bureau pull (latest per customer)
- Format: csv
- Path: `data/external.csv`
- Rows: 1,000,000
- Columns in `schema.json`: 122

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `bureau_request_id` | VARCHAR | PK |  | Request key |
| `bureau_name` | VARCHAR |  |  | Synthetic bureau |
| `pull_date` | DATE |  |  | Pull date |
| `pull_type` | VARCHAR |  |  | account_review (soft) / application (hard) |
| `bank_subject_ref` | VARCHAR | FK (source customer key) |  | Reference the bank sent to bureau |
| `bureau_file_number` | VARCHAR |  |  | Bureau's own consumer file number |
| `hit_status` | VARCHAR |  |  | hit / no_hit / thin_file |
| `subject_name_reported` | VARCHAR |  | Direct PII | Name on bureau file |
| `subject_dob_reported` | DATE |  | Direct PII | Date of birth reported by the bureau |
| `subject_address_reported` | VARCHAR |  | Direct PII | Current address on file |
| `address_mismatch_flag` | BOOLEAN |  |  | Bureau address ≠ bank address |
| `risk_score` | BIGINT |  |  | Bureau risk score 300–900 |
| `risk_score_model` | VARCHAR |  |  | Score model id |
| `risk_score_prev_3m` | BIGINT |  |  | Score 3 pulls ago |
| `risk_score_delta_90d` | BIGINT |  |  | Change over 90 days |
| `score_reason_code_1` | VARCHAR |  |  | Top adverse reason |
| `score_reason_code_2` | VARCHAR |  |  | Second bureau score reason code |
| `score_reason_code_3` | VARCHAR |  |  | Third bureau score reason code |
| `score_reason_code_4` | VARCHAR |  |  | Fourth bureau score reason code |
| `bankruptcy_score` | BIGINT |  |  | Bankruptcy-risk score 1–999 |
| `file_since_date` | DATE |  |  | Credit file established |
| `months_since_oldest_trade` | BIGINT |  |  | Months since the oldest credit account opened |
| `months_since_newest_trade` | BIGINT |  |  | Months since the newest credit account opened |
| `fraud_alert_flag` | BOOLEAN |  |  | Fraud alert on file |
| `file_freeze_flag` | BOOLEAN |  |  | Security freeze (QC Law 25 / consumer request) |
| `deceased_indicator` | BOOLEAN |  |  | Bureau reports the subject as deceased |
| `consumer_statement_flag` | BOOLEAN |  |  | Consumer statement on file |
| `bankruptcy_on_file_flag` | BOOLEAN |  |  | Public record: bankruptcy |
| `consumer_proposal_on_file_flag` | BOOLEAN |  |  | Public record: consumer proposal |
| `public_record_date` | DATE |  |  | Date of the latest public record (e.g. insolvency) |
| `judgment_count` | BIGINT |  |  | Legal items / judgments |
| `collection_items_count` | BIGINT |  |  | Third-party collection items |
| `collection_items_balance` | DOUBLE |  |  | Balance of accounts in collections at other lenders (CAD) |
| `registered_items_count` | BIGINT |  |  | Secured-loan registrations |
| `inquiries_hard_3m` | BIGINT |  |  | Hard inquiries 3m |
| `inquiries_hard_6m` | BIGINT |  |  | Hard credit inquiries in the last 6 months |
| `inquiries_hard_12m` | BIGINT |  |  | Hard credit inquiries in the last 12 months |
| `inquiries_soft_12m` | BIGINT |  |  | Soft credit inquiries in the last 12 months |
| `months_since_last_inquiry` | BIGINT |  |  | Months since the last credit inquiry |
| `total_monthly_obligations` | DOUBLE |  |  | Estimated monthly payments across all lenders |
| `total_balance_all_trades` | DOUBLE |  |  | Total balance across all credit accounts (CAD) |
| `total_limit_revolving` | DOUBLE |  |  | Total limit on revolving accounts (CAD) |
| `total_balance_revolving` | DOUBLE |  |  | Total balance on revolving accounts (CAD) |
| `revolving_utilisation` | DOUBLE |  |  | Revolving balance divided by revolving limit |
| `off_us_revolving_balance` | DOUBLE |  |  | Revolving balances at OTHER lenders |
| `off_us_delinquent_trades` | BIGINT |  |  | Delinquent trades at other lenders |
| `mortgage_trades_count` | BIGINT |  |  | Number of mortgage accounts |
| `mortgage_balance_total` | DOUBLE |  |  | Total mortgage balance (CAD) |
| `heloc_trades_count` | BIGINT |  |  | Number of home equity lines of credit |
| `high_cost_lender_trades_count` | BIGINT |  |  | Payday / high-cost instalment lenders |
| `bnpl_trades_count` | BIGINT |  |  | Buy-now-pay-later trades reported |
| `telecom_trades_delinquent` | BIGINT |  |  | Delinquent telecom/utility accounts |
| `new_trades_6m` | BIGINT |  |  | Credit accounts opened in the last 6 months |
| `closed_trades_12m` | BIGINT |  |  | Credit accounts closed in the last 12 months |
| `revolving_trades_open` | BIGINT |  |  | Open revolving trades |
| `revolving_worst_rating_current` | VARCHAR |  |  | Worst current R-rating (R1 = paid as agreed … R9 = bad debt/write-off) |
| `revolving_worst_rating_24m` | VARCHAR |  |  | Worst R-rating in 24 months |
| `revolving_count_r2_12m` | BIGINT |  |  | Times any revolving trade rated R2 in last 12 months |
| `revolving_count_r2_24m` | BIGINT |  |  | Times any revolving trade rated R2 in last 24 months |
| `revolving_count_r3_12m` | BIGINT |  |  | Times any revolving trade rated R3 in last 12 months |
| `revolving_count_r3_24m` | BIGINT |  |  | Times any revolving trade rated R3 in last 24 months |
| `revolving_count_r4_12m` | BIGINT |  |  | Times any revolving trade rated R4 in last 12 months |
| `revolving_count_r4_24m` | BIGINT |  |  | Times any revolving trade rated R4 in last 24 months |
| `revolving_count_r5_12m` | BIGINT |  |  | Times any revolving trade rated R5 in last 12 months |
| `revolving_count_r5_24m` | BIGINT |  |  | Times any revolving trade rated R5 in last 24 months |
| `revolving_count_r9_12m` | BIGINT |  |  | Times any revolving trade rated R9 in last 12 months |
| `revolving_count_r9_24m` | BIGINT |  |  | Times any revolving trade rated R9 in last 24 months |
| `revolving_balance_total` | DOUBLE |  |  | Total revolving balance |
| `revolving_past_due_total` | DOUBLE |  |  | Past-due on revolving trades |
| `instalment_trades_open` | BIGINT |  |  | Open instalment trades |
| `instalment_worst_rating_current` | VARCHAR |  |  | Worst current I-rating (I1 = paid as agreed … I9 = bad debt/write-off) |
| `instalment_worst_rating_24m` | VARCHAR |  |  | Worst I-rating in 24 months |
| `instalment_count_i2_12m` | BIGINT |  |  | Times any instalment trade rated I2 in last 12 months |
| `instalment_count_i2_24m` | BIGINT |  |  | Times any instalment trade rated I2 in last 24 months |
| `instalment_count_i3_12m` | BIGINT |  |  | Times any instalment trade rated I3 in last 12 months |
| `instalment_count_i3_24m` | BIGINT |  |  | Times any instalment trade rated I3 in last 24 months |
| `instalment_count_i4_12m` | BIGINT |  |  | Times any instalment trade rated I4 in last 12 months |
| `instalment_count_i4_24m` | BIGINT |  |  | Times any instalment trade rated I4 in last 24 months |
| `instalment_count_i5_12m` | BIGINT |  |  | Times any instalment trade rated I5 in last 12 months |
| `instalment_count_i5_24m` | BIGINT |  |  | Times any instalment trade rated I5 in last 24 months |
| `instalment_count_i9_12m` | BIGINT |  |  | Times any instalment trade rated I9 in last 12 months |
| `instalment_count_i9_24m` | BIGINT |  |  | Times any instalment trade rated I9 in last 24 months |
| `instalment_balance_total` | DOUBLE |  |  | Total instalment balance |
| `instalment_past_due_total` | DOUBLE |  |  | Past-due on instalment trades |
| `open_trades_open` | BIGINT |  |  | Open open trades |
| `open_worst_rating_current` | VARCHAR |  |  | Worst current O-rating (O1 = paid as agreed … O9 = bad debt/write-off) |
| `open_worst_rating_24m` | VARCHAR |  |  | Worst O-rating in 24 months |
| `open_count_o2_12m` | BIGINT |  |  | Times any open trade rated O2 in last 12 months |
| `open_count_o2_24m` | BIGINT |  |  | Times any open trade rated O2 in last 24 months |
| `open_count_o3_12m` | BIGINT |  |  | Times any open trade rated O3 in last 12 months |
| `open_count_o3_24m` | BIGINT |  |  | Times any open trade rated O3 in last 24 months |
| `open_count_o4_12m` | BIGINT |  |  | Times any open trade rated O4 in last 12 months |
| `open_count_o4_24m` | BIGINT |  |  | Times any open trade rated O4 in last 24 months |
| `open_count_o5_12m` | BIGINT |  |  | Times any open trade rated O5 in last 12 months |
| `open_count_o5_24m` | BIGINT |  |  | Times any open trade rated O5 in last 24 months |
| `open_count_o9_12m` | BIGINT |  |  | Times any open trade rated O9 in last 12 months |
| `open_count_o9_24m` | BIGINT |  |  | Times any open trade rated O9 in last 24 months |
| `open_balance_total` | DOUBLE |  |  | Total open balance |
| `open_past_due_total` | DOUBLE |  |  | Past-due on open trades |
| `src_system` | VARCHAR |  |  | Source system |
| `batch_id` | VARCHAR |  |  | Load batch ID |
| `file_received_ts` | TIMESTAMP |  |  | When the bureau file was received |
| `src_file_name` | VARCHAR |  |  | Source file name |
| `record_hash` | VARCHAR |  |  | Row hash for change detection |
| `risk_score_m01` | BIGINT |  |  | Risk score at pull -1 (trended) |
| `risk_score_m02` | BIGINT |  |  | Risk score at pull -2 (trended) |
| `risk_score_m03` | BIGINT |  |  | Risk score at pull -3 (trended) |
| `risk_score_m04` | BIGINT |  |  | Risk score at pull -4 (trended) |
| `risk_score_m05` | BIGINT |  |  | Risk score at pull -5 (trended) |
| `risk_score_m06` | BIGINT |  |  | Risk score at pull -6 (trended) |
| `risk_score_m07` | BIGINT |  |  | Risk score at pull -7 (trended) |
| `risk_score_m08` | BIGINT |  |  | Risk score at pull -8 (trended) |
| `risk_score_m09` | BIGINT |  |  | Risk score at pull -9 (trended) |
| `risk_score_m10` | BIGINT |  |  | Risk score at pull -10 (trended) |
| `risk_score_m11` | BIGINT |  |  | Risk score at pull -11 (trended) |
| `risk_score_m12` | BIGINT |  |  | Risk score at pull -12 (trended) |
| `months_since_last_delinquency_any` | BIGINT |  |  | Months since any trade 30+ DPD |
| `avg_age_of_trades_months` | BIGINT |  |  | Average trade age |
| `highest_revolving_limit` | DOUBLE |  |  | Highest limit on any revolving account (CAD) |
| `revolving_util_trend_6m` | DOUBLE |  |  | Change in revolving utilisation over 6 pulls |
| `balance_growth_6m_pct` | DOUBLE |  |  | Total balance growth 6m |
| `payment_to_balance_ratio_3m` | DOUBLE |  |  | Trended: payments / balances |

### `loan_instalments`

Scheduled and paid instalments per loan.

- Group: History
- One row per: loan per instalment
- Format: parquet (hive-partitioned by year)
- Path: `data/loan_instalments/`
- Rows: 14,832,472
- Columns in `schema.json`: 18

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `loan_id` | VARCHAR | PK |  | Loan account |
| `instalment_no` | BIGINT | PK |  | Sequence |
| `due_date` | DATE |  |  | Scheduled due date |
| `due_amount` | DOUBLE |  |  | Scheduled amount |
| `principal_component` | DOUBLE |  |  | Principal part of the instalment (CAD) |
| `interest_component` | DOUBLE |  |  | Interest part of the instalment (CAD) |
| `fee_component` | DOUBLE |  |  | Fee part of the instalment (CAD) |
| `paid_amount` | DOUBLE |  |  | Paid against this instalment |
| `paid_date` | DATE |  |  | Date fully paid |
| `days_late_when_paid` | BIGINT |  |  | Days late when the instalment was paid |
| `instalment_status` | VARCHAR |  |  | future / paid_on_time / paid_late / partially_paid / unpaid / waived |
| `pad_attempt_date` | DATE |  |  | PAD draw attempt |
| `pad_result` | VARCHAR |  |  | success / nsf / stopped / account_closed |
| `pad_retry_date` | DATE |  |  | Retry attempt |
| `schedule_version` | BIGINT |  |  | Schedule version (changes on restructure) |
| `restructured_flag` | BOOLEAN |  |  | Instalment from a restructured schedule |
| `deferred_flag` | BOOLEAN |  |  | Deferred instalment |
| `batch_id` | VARCHAR |  |  | Load batch ID |

### `transactions`

Individual deposit transactions, last 13 months only, for a customer sample.

- Group: History
- One row per: transaction
- Format: parquet (hive-partitioned by year)
- Path: `data/transactions/`
- Rows: 12,401,924
- Columns in `schema.json`: 24

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `txn_id` | VARCHAR | PK |  | Transaction ID |
| `account_id` | VARCHAR |  |  | Account posted to |
| `account_type` | VARCHAR |  |  | deposit / card / loan |
| `posting_date` | DATE |  |  | Date the transaction posted |
| `value_date` | DATE |  |  | Date the funds took effect |
| `txn_ts` | TIMESTAMP |  |  | Transaction timestamp |
| `amount` | DOUBLE |  |  | Signed amount (credit +) |
| `currency` | VARCHAR |  |  | CAD / USD |
| `direction` | VARCHAR |  |  | credit / debit |
| `txn_type` | VARCHAR |  |  | payroll / government_benefit / e_transfer / bill_payment / pad / pos_debit / atm / card_payment / loan_payment / fee / interest / nsf_return / reversal |
| `channel` | VARCHAR |  |  | direct_deposit / interac / online / app / branch / atm / pos |
| `raw_description` | VARCHAR |  | Quasi-identifier | Raw ledger descriptor |
| `counterparty_name_clean` | VARCHAR |  |  | Cleaned counterparty |
| `category` | VARCHAR |  |  | income / benefits / housing / utilities / groceries / transport / debt_payment / high_cost_lender / cash / transfer / discretionary / fees |
| `benefit_type` | VARCHAR |  |  | ei / cpp / oas / ccb / gst_hst_credit / provincial |
| `is_payroll_flag` | BOOLEAN |  |  | Transaction is a payroll deposit |
| `payroll_employer_key` | VARCHAR |  |  | Stable employer key |
| `target_account_id` | VARCHAR |  |  | For payments: card/loan paid |
| `ptp_id_matched` | VARCHAR | FK → promises_to_pay.ptp_id |  | Promise this payment satisfied (platform match) |
| `reversal_of_txn_id` | VARCHAR |  |  | Transaction this one reverses |
| `returned_flag` | BOOLEAN |  |  | NSF / returned |
| `return_reason` | VARCHAR |  |  | nsf / account_closed / stopped |
| `balance_after` | DOUBLE |  |  | Running balance (deposit only) |
| `batch_id` | VARCHAR |  |  | Load batch ID |

### `card_statements`

Card statement detail for the last 24 cycles.

- Group: History
- One row per: card per statement
- Format: parquet (hive-partitioned by year)
- Path: `data/card_statements/`
- Rows: 7,531,283
- Columns in `schema.json`: 25

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `card_account_id` | VARCHAR | PK |  | Card account |
| `statement_date` | DATE | PK |  | Statement (cycle close) date |
| `cycle_no` | BIGINT |  |  | Cycle sequence since open |
| `cycle_start_date` | DATE |  |  | Statement cycle start date |
| `due_date` | DATE |  |  | Payment due date (statement + 21 days minimum) |
| `opening_balance` | DOUBLE |  |  | Balance at cycle start (CAD) |
| `purchases_amount` | DOUBLE |  |  | Purchases in the cycle (CAD) |
| `cash_advances_amount` | DOUBLE |  |  | Cash advances in the cycle (CAD) |
| `payments_amount` | DOUBLE |  |  | Payments credited in cycle |
| `interest_amount` | DOUBLE |  |  | Interest charged in the cycle (CAD) |
| `fees_amount` | DOUBLE |  |  | Fees charged in the cycle (CAD) |
| `fees_reversed_amount` | DOUBLE |  |  | Fees reversed in the cycle (CAD) |
| `closing_balance` | DOUBLE |  |  | Balance at statement date (CAD) |
| `credit_limit_at_statement` | DOUBLE |  |  | Credit limit at statement date (CAD) |
| `minimum_due` | DOUBLE |  |  | Minimum payment for this statement |
| `past_due_included` | DOUBLE |  |  | Past-due amount rolled into minimum |
| `amount_paid_by_due` | DOUBLE |  |  | Paid between statement and due date |
| `min_paid_flag` | BOOLEAN |  |  | Minimum met by due date |
| `paid_in_full_flag` | BOOLEAN |  |  | Previous balance paid in full |
| `first_payment_after_due_date` | DATE |  |  | Date of the first payment after the due date |
| `days_late` | BIGINT |  |  | Days from due date to minimum being met (null if not yet met) |
| `cycles_delinquent_at_statement` | BIGINT |  |  | Consecutive cycles delinquent at statement (not days) |
| `dpd_at_statement` | BIGINT |  |  | Days past due at statement date |
| `estatement_flag` | BOOLEAN |  |  | Customer receives e-statements |
| `batch_id` | VARCHAR |  |  | Load batch ID |

### `account_monthly_snapshot`

Month-end history of every account across all products.

- Group: History
- One row per: account per month-end
- Format: parquet (hive-partitioned by year)
- Path: `data/account_monthly_snapshot/`
- Rows: 12,569,692
- Columns in `schema.json`: 15

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `account_id` | VARCHAR | PK (with month_end_date) |  | The account this row belongs to (card, loan, mortgage, LOC or deposit). |
| `crm_customer_id` | VARCHAR | FK |  | Customer ID. |
| `month_end_date` | VARCHAR | PK |  | Month-end date of this snapshot. |
| `product_type` | VARCHAR |  |  | Product line. |
| `account_status` | VARCHAR |  |  | Status at month end. |
| `balance` | DOUBLE |  |  | Balance owed (credit) or held (deposit) at month end. |
| `limit_or_original_amount` | DOUBLE |  |  | Credit limit (revolving) or original amount (instalment). |
| `minimum_due` | DOUBLE |  |  | Minimum payment or scheduled instalment due this month. |
| `payment_made` | DOUBLE |  |  | Payments received this month. |
| `dpd` | BIGINT |  |  | Days past due at month end. |
| `dpd_bucket` | VARCHAR |  |  | Lateness bucket at month end. |
| `overlimit_flag` | BOOLEAN |  |  | Yes/No: over the credit limit at month end. |
| `write_off_flag` | BOOLEAN |  |  | Yes/No: written off in or before this month. |
| `salary_credit_amount` | DOUBLE |  |  | Salary credited this month (deposit rows only). |
| `batch_id` | VARCHAR |  |  | Load batch. |

### `bureau_history`

Bureau score history, every April and October.

- Group: History
- One row per: subject per pull
- Format: parquet (hive-partitioned by year)
- Path: `data/bureau_history/`
- Rows: 4,679,562
- Columns in `schema.json`: 9

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `bank_subject_ref` | VARCHAR | PK (with pull_date) |  | Bank CIF used with the bureau. |
| `pull_date` | DATE | PK |  | Date of the semi-annual pull. |
| `hit_status` | VARCHAR |  |  | hit / no_hit / thin_file. |
| `risk_score` | BIGINT |  |  | Bureau score 300-850. |
| `risk_score_model` | VARCHAR |  |  | Scoring model version. |
| `revolving_utilisation` | DOUBLE |  |  | Utilisation across all revolving trades. |
| `delinquent_trades_count` | BIGINT |  |  | Trades 30+ days late at pull. |
| `inquiries_hard_6m` | BIGINT |  |  | Hard inquiries in prior 6 months. |
| `stale_score_flag` | BOOLEAN |  |  | Yes/No: bureau returned a score older than 12 months. |

### `salary_credit_history`

Monthly salary and income credit pattern per deposit account.

- Group: History
- One row per: deposit account per month
- Format: parquet (hive-partitioned by year)
- Path: `data/salary_credit_history/`
- Rows: 6,000,000
- Columns in `schema.json`: 10

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `deposit_account_id` | VARCHAR | PK (with credit_month) |  | Deposit account receiving the credit. |
| `crm_customer_id` | VARCHAR | FK |  | Customer ID. |
| `credit_month` | VARCHAR | PK |  | Month (YYYY-MM). |
| `account_type` | VARCHAR |  |  | chequing or savings. |
| `employer_flag` | VARCHAR |  |  | Y if the credit comes from an employer payroll, N for other income (EI, CPP, transfers). |
| `credit_count` | BIGINT |  |  | Number of salary credits in the month. |
| `credit_amount_total` | DOUBLE |  |  | Total salary credited in the month. |
| `first_credit_date` | DATE |  |  | Date of the first salary credit in the month. |
| `last_credit_date` | DATE |  |  | Date of the last salary credit in the month. |
| `gap_flag` | BOOLEAN |  |  | Yes/No: no salary credit this month. |

### `model_scores`

Existing model scores (risk, break probability, contact timing) with score date and version.

- Group: Decisioning
- One row per: score
- Format: csv
- Path: `data/model_scores.csv`
- Rows: 1,718,841
- Columns in `schema.json`: 33

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `score_id` | VARCHAR | PK |  | Score ID |
| `score_date` | DATE |  |  | Business date scored |
| `score_ts` | TIMESTAMP |  |  | Scored at |
| `model_name` | VARCHAR |  |  | Model |
| `model_version` | VARCHAR |  |  | Model version |
| `entity_type` | VARCHAR |  |  | customer / case / ptp / account / customer_hour_slot / customer_channel |
| `entity_id` | VARCHAR |  |  | Scored entity |
| `crm_customer_id` | VARCHAR | FK → customers.crm_customer_id |  | Customer ID (CRM) |
| `case_id` | VARCHAR | FK → collections_cases.case_id |  | Collections case |
| `ptp_id` | VARCHAR | FK → promises_to_pay.ptp_id |  | For ptp_break |
| `score` | DOUBLE |  |  | Probability or score |
| `score_band` | VARCHAR |  |  | low / medium / high / very_high |
| `risk_grade` | BIGINT |  |  | 1–10 |
| `predicted_value` | DOUBLE |  |  | For regression models (expected_recovery) |
| `slot_label` | VARCHAR |  |  | For time / channel models |
| `slot_rank` | BIGINT |  |  | Rank of slot / channel for the customer |
| `answer_rate_estimate` | DOUBLE |  |  | For contactability |
| `top_reason_1` | VARCHAR |  |  | Reason code |
| `top_reason_1_text` | VARCHAR |  |  | Plain-English reason |
| `top_reason_1_contribution` | DOUBLE |  |  | SHAP-style contribution |
| `top_reason_2` | VARCHAR |  |  | Second reason code |
| `top_reason_2_text` | VARCHAR |  |  | Second reason in plain English |
| `top_reason_2_contribution` | DOUBLE |  |  | Contribution of the second reason to the score |
| `top_reason_3` | VARCHAR |  |  | Third reason code |
| `top_reason_3_text` | VARCHAR |  |  | Third reason in plain English |
| `top_reason_3_contribution` | DOUBLE |  |  | Contribution of the third reason to the score |
| `features_snapshot_id` | VARCHAR |  |  | Link to feature vector used |
| `threshold_used` | DOUBLE |  |  | Action threshold |
| `recommended_action` | VARCHAR |  |  | Incumbent rules-engine action |
| `model_owner` | VARCHAR |  |  | Team that owns the model |
| `auc_at_validation` | DOUBLE |  |  | Model AUC at last validation |
| `psi_last_month` | DOUBLE |  |  | Population stability index |
| `uses_protected_attributes` | BOOLEAN |  |  | Always false |

### `offers`

Treatment and hardship offers made to customers and their responses.

- Group: Decisioning
- One row per: offer
- Format: csv
- Path: `data/offers.csv`
- Rows: 40,767
- Columns in `schema.json`: 19

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `offer_id` | VARCHAR | PK |  | Offer ID |
| `case_id` | VARCHAR | FK → collections_cases.case_id |  | Collections case |
| `account_id` | VARCHAR |  |  | Account the offer applies to |
| `contact_id` | VARCHAR | FK → contact_history.contact_id |  | Contact where offer was made |
| `agent_id` | VARCHAR | FK → agents.agent_id |  | Agent who made the offer (blank if digital) |
| `program_id` | VARCHAR | FK → hardship_programs.program_id |  | Hardship program offered |
| `offer_ts` | TIMESTAMP |  |  | When the offer was made |
| `offered_by` | VARCHAR |  |  | agent / nba_system / customer_request / self_serve_app |
| `nba_recommended_flag` | BOOLEAN |  |  | Incumbent rules engine recommended it |
| `eligibility_result` | VARCHAR |  |  | eligible / ineligible_overridden |
| `proposed_payment_amount` | DOUBLE |  |  | Proposed payment amount (CAD) |
| `duration_months` | BIGINT |  |  | Offer length in months |
| `customer_response` | VARCHAR |  |  | accepted / declined / considering / no_response |
| `response_ts` | TIMESTAMP |  |  | When the customer responded |
| `decline_reason` | VARCHAR |  |  | still_unaffordable / wants_lower / will_pay_full / distrust / other |
| `plan_start_date` | DATE |  |  | Plan start date if accepted |
| `plan_status` | VARCHAR |  |  | active / completed / broken / cancelled |
| `plan_payments_due` | BIGINT |  |  | Plan payments due so far |
| `plan_payments_made` | BIGINT |  |  | Plan payments made so far |

### `metric_definitions`

Certified business metrics: definition, formula, grain, source tables.

- Group: Semantic
- One row per: metric
- Format: csv
- Path: `data/metric_definitions.csv`
- Rows: 15
- Columns in `schema.json`: 14

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `metric_id` | VARCHAR | PK |  | Metric ID |
| `metric_name` | VARCHAR |  |  | Metric name |
| `business_definition` | VARCHAR |  |  | What the metric means in business terms |
| `formula` | VARCHAR |  |  | Pseudo-SQL |
| `grain` | VARCHAR |  |  | account / case / customer / promise / contact |
| `time_basis` | VARCHAR |  |  | Time period the metric is measured over |
| `default_filters` | VARCHAR |  |  | Filters applied by default |
| `unit` | VARCHAR |  |  | pct / count / cad / days / ratio |
| `good_direction` | VARCHAR |  |  | up / down |
| `synonyms` | VARCHAR |  |  | Phrases users type (for NL-to-SQL) |
| `source_tables` | VARCHAR |  |  | Tables used to compute the metric |
| `example_question` | VARCHAR |  |  | Example question that uses this metric |
| `owner` | VARCHAR |  |  | Team that owns the definition |
| `certified_flag` | BOOLEAN |  |  | Metric is officially approved |

### `benchmark_questions`

Natural-language benchmark questions for the Layer 2 demo.

- Group: Semantic
- One row per: question
- Format: csv
- Path: `data/benchmark_questions.csv`
- Rows: 35
- Columns in `schema.json`: 7

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `question_id` | string | PK |  | Question identifier (BQ-nnn) |
| `question_text` | string |  |  | The question, in plain English |
| `difficulty` | enum |  |  | easy / medium / hard |
| `metric_id` | string |  |  | Certified metric in metric_definitions that the question uses, if any |
| `as_of_date` | date |  |  | Date the question is asked (the snapshot date) |
| `tolerance` | string |  |  | Numeric tolerance used when scoring the answer, if numeric |
| `split` | enum |  |  | dev (gold answers released in labels/benchmark_dev_answers.csv) or test (hidden) |

### `reference_documents`

Policy and procedure documents for RAG (path, version, applicability).

- Group: Policy
- One row per: document
- Format: csv
- Path: `data/reference_documents.csv`
- Rows: 19
- Columns in `schema.json`: 17

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `doc_id` | VARCHAR | PK |  | Document ID |
| `doc_type` | VARCHAR |  |  | policy / procedure / call_script / hardship_programme_terms / regulatory_summary / release_note / incident_report / data_contract / faq |
| `title` | VARCHAR |  |  | Document title |
| `language` | VARCHAR |  |  | EN / FR |
| `version` | VARCHAR |  |  | Document version |
| `effective_date` | DATE |  |  | Date the version took effect |
| `superseded_by` | VARCHAR |  |  | Newer version (old versions kept to test retrieval of current version) |
| `owner` | VARCHAR |  |  | Team that owns the document |
| `section_ids` | VARCHAR |  |  | Sections |
| `file_path` | VARCHAR |  |  | Path to the document file |
| `page_count` | BIGINT |  |  | Number of pages |
| `word_count` | BIGINT |  |  | Number of words |
| `applies_to_products` | VARCHAR |  |  | Products the document covers |
| `applies_to_provinces` | VARCHAR |  |  | Provinces the document covers |
| `confidentiality` | VARCHAR |  |  | internal / restricted |
| `related_incident_id` | VARCHAR |  |  | For incident reports |
| `related_table` | VARCHAR |  |  | For release notes |

### `hardship_programs`

Hardship program rules: eligibility, limits, payment relief.

- Group: Policy
- One row per: program version
- Format: csv
- Path: `data/hardship_programs.csv`
- Rows: 18
- Columns in `schema.json`: 21

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `program_id` | VARCHAR | PK |  | Program ID |
| `version` | VARCHAR | PK |  | Program version |
| `program_name` | VARCHAR |  |  | Program name |
| `product_types` | VARCHAR |  |  | Eligible products |
| `policy_section` | VARCHAR | FK → reference_documents.doc_id |  | Section in POL-COLL-004 |
| `description` | VARCHAR |  |  | Plain-English description |
| `min_hardship_level` | VARCHAR |  |  | none / possible / clear |
| `max_dpd` | BIGINT |  |  | Max DPD to be eligible |
| `min_months_on_book` | BIGINT |  |  | Minimum months the account must be open |
| `max_uses_12m` | BIGINT |  |  | Maximum uses in 12 months |
| `excludes_insolvency` | BOOLEAN |  |  | Customers in insolvency are not eligible |
| `excludes_broken_plan_90d` | BOOLEAN |  |  | Not eligible if a plan was broken in last 90 days |
| `requires_income_evidence` | BOOLEAN |  |  | Proof of income is required |
| `payment_reduction_pct` | DOUBLE |  |  | Share of the regular payment that is reduced |
| `rate_override` | DOUBLE |  |  | New APR during programme |
| `duration_months` | BIGINT |  |  | Program length in months |
| `term_extension_max_months` | BIGINT |  |  | Maximum months the term can be extended |
| `fees_waived_flag` | BOOLEAN |  |  | Fees are waived during the program |
| `approver_level` | VARCHAR |  |  | agent / hardship_specialist / team_lead |
| `effective_from` | DATE |  |  | Version start date |
| `effective_to` | DATE |  |  | Version end date (9999-12-31 = current) |

### `qa_checklist`

Call quality and compliance checklist items with pass criteria.

- Group: Policy
- One row per: checklist item
- Format: csv
- Path: `data/qa_checklist.csv`
- Rows: 10
- Columns in `schema.json`: 10

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `item_no` | BIGINT | PK |  | Matches qaNN_ columns in call_transcripts |
| `item_code` | VARCHAR |  |  | Checklist item code |
| `item_name` | VARCHAR |  |  | Checklist item name |
| `pass_criteria` | VARCHAR |  |  | What must happen to pass |
| `fail_examples` | VARCHAR |  |  | Examples of a failed item |
| `weight` | BIGINT |  |  | Points |
| `critical_flag` | BOOLEAN |  |  | A fail triggers coaching regardless of total |
| `applies_when` | VARCHAR |  |  | When not applicable |
| `evidence_required` | BOOLEAN |  |  | Must cite transcript timestamp |
| `version` | VARCHAR |  |  | Checklist version |

### `agents`

Agent roster: site, team, skills, languages, tenure.

- Group: Operations
- One row per: agent
- Format: csv
- Path: `data/agents.csv`
- Rows: 1,000
- Columns in `schema.json`: 30

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `agent_id` | VARCHAR | PK |  | Agent ID |
| `agent_display_name` | VARCHAR |  | Direct PII | First name + initial only |
| `site` | VARCHAR |  |  | Toronto / Montréal / Halifax / Calgary / Windsor / vendor |
| `team_id` | VARCHAR |  |  | Team ID |
| `team_lead_id` | VARCHAR |  |  | Agent ID of the team lead |
| `role` | VARCHAR |  |  | agent / senior_agent / hardship_specialist / team_lead / qa_analyst |
| `employment_type` | VARCHAR |  |  | employee / vendor |
| `hire_date` | DATE |  |  | Hire date |
| `tenure_months` | BIGINT |  |  | Months since hire |
| `languages` | VARCHAR |  |  | EN / FR / others |
| `skill_early_stage` | BIGINT |  |  | 1–5 |
| `skill_mid_stage` | BIGINT |  |  | 1–5 |
| `skill_late_stage` | BIGINT |  |  | 1–5 |
| `skill_hardship` | BIGINT |  |  | 1–5 |
| `skill_disputes` | BIGINT |  |  | 1–5 |
| `skill_auto_loans` | BIGINT |  |  | 1–5 |
| `vulnerable_customer_certified` | BOOLEAN |  |  | Completed vulnerable-customer training |
| `shift_pattern` | VARCHAR |  |  | day / evening / split / weekend |
| `fte` | DOUBLE |  |  | Full-time equivalent (1.00 = full time) |
| `max_concurrent_cases` | BIGINT |  |  | Capacity |
| `current_case_load` | BIGINT |  |  | Open cases assigned |
| `rpc_rate_90d` | DOUBLE |  |  | Right-party contact rate, last 90 days |
| `ptp_rate_90d` | DOUBLE |  |  | PTP per RPC |
| `ptp_kept_rate_90d` | DOUBLE |  |  | Share of promises kept, last 90 days |
| `cure_rate_90d` | DOUBLE |  |  | Share of cases cured, last 90 days |
| `avg_handle_time_sec` | BIGINT |  |  | Average call handling time (seconds) |
| `qa_score_avg_90d` | DOUBLE |  |  | Average QA score, last 90 days |
| `complaints_90d` | BIGINT |  |  | Complaints in the last 90 days |
| `coaching_flag` | BOOLEAN |  |  | In coaching |
| `status` | VARCHAR |  |  | active / leave / terminated |

### `case_assignment_history`

Which agent or queue held each case and why.

- Group: Operations
- One row per: assignment
- Format: csv
- Path: `data/case_assignment_history.csv`
- Rows: 423,830
- Columns in `schema.json`: 23

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `assignment_id` | VARCHAR | PK |  | Assignment ID |
| `case_id` | VARCHAR | FK → collections_cases.case_id |  | Collections case |
| `agent_id` | VARCHAR | FK → agents.agent_id |  | Assigned agent |
| `team_id` | VARCHAR |  |  | Assigned team |
| `queue` | VARCHAR |  |  | Queue at assignment |
| `assigned_ts` | TIMESTAMP |  |  | When the case was assigned |
| `unassigned_ts` | TIMESTAMP |  |  | Null if still assigned |
| `assignment_reason` | VARCHAR |  |  | new_case / bucket_move / language / vulnerability / rebalance / agent_absent / escalation |
| `assignment_method` | VARCHAR |  |  | rule_router / manual / randomised_pilot |
| `routing_rule_id` | VARCHAR |  |  | Rule that fired |
| `continuity_flag` | BOOLEAN |  |  | Same agent as the case's previous right-party contact |
| `language_match_flag` | BOOLEAN |  |  | Agent speaks customer's preferred language |
| `certified_for_vulnerable_flag` | BOOLEAN |  |  | Agent certified at assignment time |
| `dpd_at_assignment` | BIGINT |  |  | Days past due at assignment |
| `overdue_at_assignment` | DOUBLE |  |  | Overdue amount at assignment (CAD) |
| `hardship_flag_at_assignment` | BOOLEAN |  |  | Hardship flagged at assignment |
| `agent_case_load_at_assignment` | BIGINT |  |  | Point-in-time load |
| `agent_cure_rate_90d_at_assignment` | DOUBLE |  |  | Agent's 90-day cure rate as of the assignment date |
| `contacts_during` | BIGINT |  |  | Contacts made during the assignment |
| `rpcs_during` | BIGINT |  |  | Right-party contacts during the assignment |
| `ptps_during` | BIGINT |  |  | Promises to pay taken during the assignment |
| `payments_during_amount` | DOUBLE |  |  | Payments received during the assignment (CAD) |
| `complaint_during_flag` | BOOLEAN |  |  | Complaint raised during the assignment |

### `agent_shifts`

Agent shift schedule and capacity.

- Group: Operations
- One row per: agent shift
- Format: csv
- Path: `data/agent_shifts.csv`
- Rows: 15,317
- Columns in `schema.json`: 15

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `shift_id` | VARCHAR | PK |  | Shift ID |
| `agent_id` | VARCHAR | FK → agents.agent_id |  | Agent |
| `shift_date` | DATE |  |  | Shift date |
| `site_time_zone` | VARCHAR |  |  | Time zone of the agent site |
| `start_local` | VARCHAR |  |  | HH:MM |
| `end_local` | VARCHAR |  |  | HH:MM |
| `break_minutes` | BIGINT |  |  | Break minutes in the shift |
| `scheduled_minutes` | BIGINT |  |  | Scheduled working minutes |
| `worked_minutes` | BIGINT |  |  | Actual (null for future) |
| `absence_flag` | BOOLEAN |  |  | Agent was absent |
| `absence_reason` | VARCHAR |  |  | sick / vacation / training / other |
| `queue_assignment` | VARCHAR |  |  | Queue the agent works that day |
| `outbound_call_capacity` | BIGINT |  |  | Max outbound attempts in shift |
| `evening_slot_capacity` | BIGINT |  |  | Attempts possible 18:00–20:00 local |
| `overtime_flag` | BOOLEAN |  |  | Shift included overtime |

### `channel_capacity`

Daily channel capacity, usage and cost by time band.

- Group: Operations
- One row per: date, channel and time band
- Format: csv
- Path: `data/channel_capacity.csv`
- Rows: 287
- Columns in `schema.json`: 11

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `date` | DATE | PK |  | Date |
| `channel` | VARCHAR | PK |  | call / sms / email / push / letter |
| `time_band` | VARCHAR | PK |  | 08-12 / 12-17 / 17-21 / all_day |
| `capacity_units` | BIGINT |  |  | Max contacts available |
| `capacity_unit_type` | VARCHAR |  |  | outbound_attempts / messages / letters |
| `used_units` | BIGINT |  |  | Actually used (null for future dates) |
| `unit_cost_cad` | DOUBLE |  |  | Cost per contact unit (CAD) |
| `daily_budget_cad` | DOUBLE |  |  | Daily budget for the channel (CAD) |
| `vendor` | VARCHAR |  |  | Channel vendor |
| `outage_flag` | BOOLEAN |  |  | Channel had an outage |
| `ops_event_id` | VARCHAR | FK → ops_events.event_id |  | Related operational event |

### `ops_events`

Incidents and outages (system, time window, affected tables).

- Group: Operations
- One row per: event
- Format: csv
- Path: `data/ops_events.csv`
- Rows: 6
- Columns in `schema.json`: 10

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `event_id` | VARCHAR | PK |  | Event ID |
| `event_type` | VARCHAR |  |  | app_outage / dialer_outage / platform_release / data_feed_issue / external_economic / policy_change |
| `system` | VARCHAR |  |  | System affected |
| `start_ts` | TIMESTAMP |  |  | ET |
| `end_ts` | TIMESTAMP |  |  | ET |
| `severity` | VARCHAR |  |  | sev1 / sev2 / sev3 |
| `description` | VARCHAR |  |  | What happened |
| `affected_tables` | VARCHAR |  |  | Data tables affected |
| `affected_customers_est` | BIGINT |  |  | Estimated customers affected |
| `reference_doc_id` | VARCHAR | FK → reference_documents.doc_id |  | Incident report / release note |

### `geo_reference`

Postal-area reference: province, city, region, time zone.

- Group: Reference
- One row per: FSA
- Format: csv
- Path: `data/geo_reference.csv`
- Rows: 656
- Columns in `schema.json`: 15

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `fsa` | VARCHAR | PK |  | Forward Sortation Area |
| `province_code` | VARCHAR |  |  | Province or territory code |
| `city` | VARCHAR |  |  | City |
| `cma_name` | VARCHAR |  |  | Census metropolitan area |
| `economic_region` | VARCHAR |  |  | StatCan-style economic region |
| `common_region_name` | VARCHAR |  |  | Name people use in questions |
| `broad_region` | VARCHAR |  |  | Broad region |
| `urban_rural` | VARCHAR |  |  | Urban or rural |
| `time_zone` | VARCHAR |  |  | Time zone |
| `area_codes` | VARCHAR |  |  | Phone area codes |
| `population_weight` | DOUBLE |  |  | Share of synthetic customers |
| `fsa_income_index` | DOUBLE |  | Quasi-identifier | 100 = national median |
| `majority_language` | VARCHAR |  |  | EN / FR / bilingual |
| `centroid_lat` | DOUBLE |  |  | Latitude of the area centre |
| `centroid_lon` | DOUBLE |  |  | Longitude of the area centre |

### `code_lookups`

Code lists used across tables (outcome codes, reasons, etc.).

- Group: Reference
- One row per: code
- Format: csv
- Path: `data/code_lookups.csv`
- Rows: 113
- Columns in `schema.json`: 7

| Column | Type | Key | Sensitivity | Description |
|---|---|---|---|---|
| `code_type` | VARCHAR | PK |  | outcome_code / block_code / product_code / strategy_code / sms_template / email_template / script / contact_rule_set / bureau_reason / routing_rule |
| `code` | VARCHAR | PK |  | Code value |
| `description_en` | VARCHAR |  |  | Meaning in English |
| `description_fr` | VARCHAR |  |  | Meaning in French |
| `attributes_json` | VARCHAR |  |  | Type-specific attributes (e.g. contact caps, template text, APR) |
| `active_flag` | BOOLEAN |  |  | Code is currently in use |
| `effective_from` | DATE |  |  | Date the code took effect |

