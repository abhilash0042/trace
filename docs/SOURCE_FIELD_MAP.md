# Source field map

Mapped from `docs/DATA_SCHEMA.md`, which was built from the release `schema.json`.
The extracted release folder is not on this machine, so these names have not been re-read from the CSV headers in this run.
A column that is not listed here is unavailable. Do not invent a substitute.

## customers

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| customers.crm_customer_id | crm_customer_id | VARCHAR | PK |  | CRM primary key for the customer record |
| customers.customer_uuid | customer_uuid | VARCHAR |  |  | Internal UUID assigned by CRM at creation |
| customers.record_created_ts | record_created_ts | TIMESTAMP |  |  | When the CRM record was created |
| customers.record_source | record_source | VARCHAR |  |  | How the CRM record was created |
| customers.salutation | salutation | VARCHAR |  | Quasi-identifier | Title as captured |
| customers.first_name | first_name | VARCHAR |  | Direct PII | Legal first name |
| customers.middle_name | middle_name | VARCHAR |  | Direct PII | Middle name or initial |
| customers.last_name | last_name | VARCHAR |  | Direct PII | Legal last name |
| customers.preferred_name | preferred_name | VARCHAR |  | Direct PII | Name the customer prefers to be called |
| customers.full_name_raw | full_name_raw | VARCHAR |  | Direct PII | Full name as displayed in legacy CRM screen |
| customers.name_suffix | name_suffix | VARCHAR |  | Direct PII | Jr., Sr., III |
| customers.date_of_birth | date_of_birth | DATE |  | Direct PII | Date of birth (ISO) |
| customers.dob_raw | dob_raw | VARCHAR |  | Direct PII | DOB as keyed in source screen |
| customers.age | age | BIGINT |  | Quasi-identifier | Age in years at snapshot date |
| customers.age_band | age_band | VARCHAR |  | Quasi-identifier | Age band |
| customers.gender_code | gender_code | VARCHAR |  | Protected attribute | Self-identified gender |
| customers.marital_status | marital_status | VARCHAR |  | Protected attribute | Marital status as declared at onboarding |
| customers.national_id_hash | national_id_hash | VARCHAR |  | Direct PII | SHA-256 hash (salted) of the customer's national ID number. The raw number is never stored. |
| customers.national_id_present_flag | national_id_present_flag | BOOLEAN |  |  | Whether a national ID number was provided. |
| customers.id_document_type | id_document_type | VARCHAR |  | Quasi-identifier | Primary ID used at onboarding |
| customers.citizenship_status | citizenship_status | VARCHAR |  | Protected attribute | Residency status at onboarding |
| customers.primary_phone_raw | primary_phone_raw | VARCHAR |  | Direct PII | Primary phone as keyed |
| customers.primary_phone_e164 | primary_phone_e164 | VARCHAR |  | Direct PII | Normalised primary phone |
| customers.primary_phone_type | primary_phone_type | VARCHAR |  |  | Mobile / landline / VoIP |
| customers.secondary_phone_raw | secondary_phone_raw | VARCHAR |  | Direct PII | Secondary phone |
| customers.work_phone_raw | work_phone_raw | VARCHAR |  | Direct PII | Work phone |
| customers.email | email | VARCHAR |  | Direct PII | Primary email |
| customers.email_verified_flag | email_verified_flag | BOOLEAN |  |  | Email verified via link |
| customers.email_bounce_flag | email_bounce_flag | BOOLEAN |  |  | Hard bounce recorded in last 12 months |
| customers.address_line1 | address_line1 | VARCHAR |  | Direct PII | Street address |
| customers.address_line2 | address_line2 | VARCHAR |  | Direct PII | Unit / apartment |
| customers.city | city | VARCHAR |  | Quasi-identifier | Municipality |
| customers.province_code | province_code | VARCHAR |  | Quasi-identifier | Province/territory (2-letter) |
| customers.postal_code | postal_code | VARCHAR |  | Quasi-identifier | Normalised postal code (A1A 1A1) |
| customers.postal_code_raw | postal_code_raw | VARCHAR |  | Quasi-identifier | Postal code as keyed |
| customers.fsa | fsa | VARCHAR |  | Quasi-identifier | Forward Sortation Area (first 3 chars) |
| customers.country_code | country_code | VARCHAR |  |  | Country |
| customers.time_zone | time_zone | VARCHAR |  |  | IANA time zone derived from province |
| customers.address_since_date | address_since_date | DATE |  |  | Date moved to current address |
| customers.returned_mail_flag | returned_mail_flag | BOOLEAN |  |  | Mail returned undeliverable in last 12m |
| customers.urban_rural | urban_rural | VARCHAR |  | Quasi-identifier | Urban / rural by postal code |
| customers.geo_lat | geo_lat | DOUBLE |  | Quasi-identifier | FSA centroid latitude |
| customers.geo_lon | geo_lon | DOUBLE |  | Quasi-identifier | FSA centroid longitude |
| customers.employment_status | employment_status | VARCHAR |  |  | Declared employment status |
| customers.occupation_category | occupation_category | VARCHAR |  |  | NOC-style broad occupation group |
| customers.industry_naics2 | industry_naics2 | VARCHAR |  |  | NAICS 2-digit industry of employer |
| customers.employer_name | employer_name | VARCHAR |  | Quasi-identifier | Employer as declared |
| customers.employment_start_date | employment_start_date | DATE |  |  | Start date with current employer |
| customers.pay_frequency | pay_frequency | VARCHAR |  |  | Declared pay frequency |
| customers.declared_annual_income | declared_annual_income | DOUBLE |  |  | Gross annual income declared at last application (CAD) |
| customers.income_verified_flag | income_verified_flag | BOOLEAN |  |  | Income verified by document |
| customers.income_verified_date | income_verified_date | DATE |  |  | Date income was verified |
| customers.income_source | income_source | VARCHAR |  |  | Main source of income |
| customers.household_size | household_size | BIGINT |  | Protected attribute | Persons in household (declared) |
| customers.dependants_count | dependants_count | BIGINT |  | Protected attribute | Dependants declared |
| customers.housing_status | housing_status | VARCHAR |  |  | Housing status |
| customers.monthly_housing_cost | monthly_housing_cost | DOUBLE |  |  | Rent or mortgage payment (CAD) |
| customers.customer_since_date | customer_since_date | DATE |  |  | First product opened with the bank |
| customers.tenure_months | tenure_months | BIGINT |  |  | Months since customer_since_date |
| customers.segment | segment | VARCHAR |  |  | Retail segment |
| customers.sub_segment | sub_segment | VARCHAR |  |  | Marketing sub-segment code |
| customers.newcomer_program_flag | newcomer_program_flag | BOOLEAN |  | Protected attribute | Onboarded via newcomer-to-Canada program |
| customers.newcomer_arrival_date | newcomer_arrival_date | DATE |  | Protected attribute | Arrival date in Canada |
| customers.home_branch_transit | home_branch_transit | VARCHAR |  |  | 5-digit branch transit number |
| customers.home_branch_city | home_branch_city | VARCHAR |  |  | City of home branch |
| customers.relationship_manager_id | relationship_manager_id | VARCHAR |  |  | Assigned RM (mass affluent only) |
| customers.product_count | product_count | BIGINT |  |  | Number of active products |
| customers.has_credit_card | has_credit_card | BOOLEAN |  |  | Holds ≥1 active card |
| customers.has_personal_loan | has_personal_loan | BOOLEAN |  |  | Holds ≥1 personal loan |
| customers.has_auto_loan | has_auto_loan | BOOLEAN |  |  | Holds ≥1 auto loan |
| customers.has_line_of_credit | has_line_of_credit | BOOLEAN |  |  | Holds unsecured LOC |
| customers.has_heloc | has_heloc | BOOLEAN |  |  | Holds HELOC |
| customers.has_mortgage | has_mortgage | BOOLEAN |  |  | Holds mortgage with the bank |
| customers.has_chequing | has_chequing | BOOLEAN |  |  | Holds chequing account |
| customers.has_savings | has_savings | BOOLEAN |  |  | Holds savings/TFSA savings |
| customers.has_registered_investments | has_registered_investments | BOOLEAN |  |  | Holds RRSP/TFSA/RESP investments |
| customers.total_relationship_balance | total_relationship_balance | DOUBLE |  |  | Sum of deposit + investment balances (CAD) |
| customers.total_credit_exposure | total_credit_exposure | DOUBLE |  |  | Sum of credit limits/balances across lending products |
| customers.digital_banking_enrolled | digital_banking_enrolled | BOOLEAN |  |  | Online banking enrolled |
| customers.mobile_app_user_flag | mobile_app_user_flag | BOOLEAN |  |  | Has logged into app ever |
| customers.last_login_ts | last_login_ts | TIMESTAMP |  |  | Last digital login |
| customers.logins_30d | logins_30d | BIGINT |  |  | Digital logins in last 30 days |
| customers.app_push_enabled | app_push_enabled | BOOLEAN |  |  | Push notifications enabled |
| customers.estatements_flag | estatements_flag | BOOLEAN |  |  | Paperless statements |
| customers.internal_risk_grade | internal_risk_grade | VARCHAR |  |  | Behavioural risk grade at last review |
| customers.kyc_status | kyc_status | VARCHAR |  |  | KYC status |
| customers.kyc_last_review_date | kyc_last_review_date | DATE |  |  | Last KYC refresh |
| customers.aml_risk_rating | aml_risk_rating | VARCHAR |  |  | AML risk rating |
| customers.pep_flag | pep_flag | BOOLEAN |  |  | Politically exposed person |
| customers.preferred_language | preferred_language | VARCHAR |  |  | Preferred language for communication |
| customers.correspondence_language | correspondence_language | VARCHAR |  |  | Language for letters/statements |
| customers.consent_call | consent_call | BOOLEAN |  |  | Consent to be called on primary phone for servicing/collections |
| customers.consent_call_mobile | consent_call_mobile | BOOLEAN |  |  | Consent to call mobile specifically |
| customers.consent_autodialer | consent_autodialer | BOOLEAN |  |  | Consent to automated/predictive dialling |
| customers.consent_sms | consent_sms | BOOLEAN |  |  | Consent to SMS for account servicing |
| customers.consent_email | consent_email | BOOLEAN |  |  | Consent to email for account servicing |
| customers.consent_push | consent_push | BOOLEAN |  |  | Consent to app push notifications |
| customers.consent_letter | consent_letter | BOOLEAN |  |  | Letters permitted (always true unless cease order) |
| customers.casl_express_consent_email | casl_express_consent_email | BOOLEAN |  |  | CASL express consent for commercial electronic messages (marketing only. not needed for collections) |
| customers.casl_consent_date | casl_consent_date | DATE |  |  | Date CASL consent captured |
| customers.casl_consent_source | casl_consent_source | VARCHAR |  |  | Channel where CASL consent captured |
| customers.sms_consent_date | sms_consent_date | DATE |  |  | Date SMS consent captured |
| customers.consent_last_updated_ts | consent_last_updated_ts | TIMESTAMP |  |  | Last change to any consent flag |
| customers.voicemail_permitted | voicemail_permitted | BOOLEAN |  |  | Agent may leave a voicemail (no debt details) |
| customers.contact_at_work_permitted | contact_at_work_permitted | BOOLEAN |  |  | Customer allows contact at work |
| customers.preferred_channel | preferred_channel | VARCHAR |  |  | Channel customer stated as preferred |
| customers.preferred_contact_window_start | preferred_contact_window_start | VARCHAR |  |  | Stated earliest contact time (local, HH:MM) |
| customers.preferred_contact_window_end | preferred_contact_window_end | VARCHAR |  |  | Stated latest contact time (local, HH:MM) |
| customers.preferred_contact_days | preferred_contact_days | VARCHAR |  |  | Stated preferred days |
| customers.permitted_call_start_local | permitted_call_start_local | VARCHAR |  |  | Earliest permitted call time under bank policy/province |
| customers.permitted_call_end_local | permitted_call_end_local | VARCHAR |  |  | Latest permitted call time under bank policy/province |
| customers.sunday_contact_permitted | sunday_contact_permitted | BOOLEAN |  |  | Sunday contact allowed under policy for province |
| customers.national_dncl_flag | national_dncl_flag | BOOLEAN |  |  | Number on National Do Not Call List (applies to telemarketing, NOT collections) |
| customers.internal_do_not_call_flag | internal_do_not_call_flag | BOOLEAN |  |  | Customer asked bank to stop calls |
| customers.cease_communication_flag | cease_communication_flag | BOOLEAN |  |  | Written request to cease collection contact |
| customers.cease_communication_date | cease_communication_date | DATE |  |  | Date of cease request |
| customers.third_party_authorised_flag | third_party_authorised_flag | BOOLEAN |  |  | Customer authorised a third party to discuss account |
| customers.third_party_relationship | third_party_relationship | VARCHAR |  |  | Relationship of authorised third party |
| customers.credit_counselling_agency_flag | credit_counselling_agency_flag | BOOLEAN |  |  | Customer represented by a non-profit credit counselling agency |
| customers.power_of_attorney_flag | power_of_attorney_flag | BOOLEAN |  |  | POA on file |
| customers.legal_representative_flag | legal_representative_flag | BOOLEAN |  |  | Lawyer or LIT representing customer |
| customers.accessibility_needs_flag | accessibility_needs_flag | BOOLEAN |  | Protected attribute | Accessibility accommodation recorded |
| customers.accessibility_type | accessibility_type | VARCHAR |  | Protected attribute | Accommodation type |
| customers.vulnerability_flag | vulnerability_flag | BOOLEAN |  |  | Customer marked potentially vulnerable |
| customers.vulnerability_type | vulnerability_type | VARCHAR |  | Protected attribute | Vulnerability category |
| customers.vulnerability_source | vulnerability_source | VARCHAR |  |  | How vulnerability was identified |
| customers.vulnerability_recorded_date | vulnerability_recorded_date | DATE |  |  | Date recorded |
| customers.vulnerability_review_date | vulnerability_review_date | DATE |  |  | Date to re-review |
| customers.deceased_flag | deceased_flag | BOOLEAN |  |  | Customer deceased |
| customers.deceased_notified_date | deceased_notified_date | DATE |  |  | Date bank notified of death |
| customers.bankruptcy_flag | bankruptcy_flag | BOOLEAN |  |  | Undischarged bankrupt (Bankruptcy and Insolvency Act) |
| customers.consumer_proposal_flag | consumer_proposal_flag | BOOLEAN |  |  | Filed consumer proposal via Licensed Insolvency Trustee |
| customers.insolvency_filed_date | insolvency_filed_date | DATE |  |  | Filing date |
| customers.licensed_insolvency_trustee_name | licensed_insolvency_trustee_name | VARCHAR |  |  | LIT firm name (fictional) |
| customers.fraud_victim_flag | fraud_victim_flag | BOOLEAN |  |  | Customer is a confirmed fraud/identity-theft victim |
| customers.marketing_opt_out_flag | marketing_opt_out_flag | BOOLEAN |  |  | Opted out of all marketing |
| customers.military_or_reserve_flag | military_or_reserve_flag | BOOLEAN |  |  | Canadian Armed Forces member (deployment accommodations) |
| customers.customer_status | customer_status | VARCHAR |  |  | CRM status |
| customers.duplicate_of_crm_id | duplicate_of_crm_id | VARCHAR |  |  | CRM's own (incomplete) duplicate pointer |
| customers.last_profile_update_ts | last_profile_update_ts | TIMESTAMP |  |  | Last update to any profile field |
| customers.src_system | src_system | VARCHAR |  |  | Source system code |
| customers.batch_id | batch_id | VARCHAR |  |  | Extract batch ID |
| customers.extract_ts | extract_ts | TIMESTAMP |  |  | Extract time |
| customers.cdc_operation | cdc_operation | VARCHAR |  |  | Change-data-capture operation |
| customers.record_hash | record_hash | VARCHAR |  |  | MD5 of business columns |
| customers.is_deleted | is_deleted | BOOLEAN |  |  | Soft-delete flag |
| customers.effective_from_ts | effective_from_ts | TIMESTAMP |  |  | SCD2 effective from |
| customers.effective_to_ts | effective_to_ts | TIMESTAMP |  |  | SCD2 effective to (9999-12-31 if current) |

## card_accounts

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| card_accounts.card_account_id | card_account_id | VARCHAR | PK |  | Card account key (source system) |
| card_accounts.snapshot_date | snapshot_date | DATE | PK |  | Snapshot date (month-end or daily) |
| card_accounts.snapshot_type | snapshot_type | VARCHAR |  |  | Month-end or daily |
| card_accounts.card_number_masked | card_number_masked | VARCHAR |  | Direct PII | Masked PAN |
| card_accounts.src_customer_ref | src_customer_ref | VARCHAR | FK (source customer key) |  | Card system's own customer reference (NOT the CRM ID) |
| card_accounts.cardholder_name_raw | cardholder_name_raw | VARCHAR |  | Direct PII | Primary cardholder name as embossed/stored |
| card_accounts.cardholder_dob_raw | cardholder_dob_raw | VARCHAR |  | Direct PII | DOB as stored in card system |
| card_accounts.cardholder_phone_raw | cardholder_phone_raw | VARCHAR |  | Direct PII | Phone as stored in card system |
| card_accounts.cardholder_postal_raw | cardholder_postal_raw | VARCHAR |  | Quasi-identifier | Billing postal code |
| card_accounts.product_code | product_code | VARCHAR |  |  | Card product |
| card_accounts.card_network | card_network | VARCHAR |  |  | Visa / Mastercard |
| card_accounts.card_tier | card_tier | VARCHAR |  |  | classic / gold / infinite / world_elite / secured |
| card_accounts.secured_card_flag | secured_card_flag | BOOLEAN |  |  | Secured by a deposit |
| card_accounts.security_deposit_amount | security_deposit_amount | DOUBLE |  |  | Cash security held (CAD) |
| card_accounts.open_date | open_date | DATE |  |  | Account open date |
| card_accounts.months_on_book | months_on_book | BIGINT |  |  | Months since open |
| card_accounts.account_status | account_status | VARCHAR |  |  | Status |
| card_accounts.block_code | block_code | VARCHAR |  |  | Legacy block code |
| card_accounts.block_reason_text | block_reason_text | VARCHAR |  |  | Free-text block reason |
| card_accounts.block_date | block_date | DATE |  |  | Date block applied |
| card_accounts.credit_limit | credit_limit | DOUBLE |  |  | Current credit limit (CAD) |
| card_accounts.previous_credit_limit | previous_credit_limit | DOUBLE |  |  | Limit before last change |
| card_accounts.limit_change_date | limit_change_date | DATE |  |  | Last limit change |
| card_accounts.limit_change_reason | limit_change_reason | VARCHAR |  |  | CLI, CLD (risk), customer request |
| card_accounts.cash_advance_limit | cash_advance_limit | DOUBLE |  |  | Cash advance sub-limit |
| card_accounts.current_balance | current_balance | DOUBLE |  |  | Balance at snapshot (CAD) |
| card_accounts.statement_balance | statement_balance | DOUBLE |  |  | Balance on last statement |
| card_accounts.available_credit | available_credit | DOUBLE |  |  | Limit minus balance (can be negative) |
| card_accounts.utilisation | utilisation | DOUBLE |  |  | Balance / limit |
| card_accounts.purchase_balance | purchase_balance | DOUBLE |  |  | Purchase sub-balance |
| card_accounts.cash_advance_balance | cash_advance_balance | DOUBLE |  |  | Cash sub-balance |
| card_accounts.balance_transfer_balance | balance_transfer_balance | DOUBLE |  |  | BT sub-balance |
| card_accounts.promo_balance | promo_balance | DOUBLE |  |  | Balance at promo rate |
| card_accounts.promo_rate | promo_rate | DOUBLE |  |  | Promo APR |
| card_accounts.promo_expiry_date | promo_expiry_date | DATE |  |  | Promo expiry |
| card_accounts.purchase_apr | purchase_apr | DOUBLE |  |  | Purchase APR |
| card_accounts.cash_apr | cash_apr | DOUBLE |  |  | Cash advance APR |
| card_accounts.penalty_rate_flag | penalty_rate_flag | BOOLEAN |  |  | Penalty APR applied after missed payments |
| card_accounts.annual_fee | annual_fee | DOUBLE |  |  | Annual fee (CAD) |
| card_accounts.statement_date | statement_date | DATE |  |  | Last statement date |
| card_accounts.statement_cycle_day | statement_cycle_day | BIGINT |  |  | Day of month statement generated |
| card_accounts.payment_due_date | payment_due_date | DATE |  |  | Due date for last statement (min 21-day grace in Canada) |
| card_accounts.minimum_payment_due | minimum_payment_due | DOUBLE |  |  | Minimum payment on last statement |
| card_accounts.min_payment_formula_code | min_payment_formula_code | VARCHAR |  |  | Formula code |
| card_accounts.last_payment_date | last_payment_date | DATE |  |  | Last payment received |
| card_accounts.last_payment_amount | last_payment_amount | DOUBLE |  |  | Last payment amount |
| card_accounts.last_payment_channel | last_payment_channel | VARCHAR |  |  | Channel of last payment |
| card_accounts.payments_mtd | payments_mtd | DOUBLE |  |  | Payments month-to-date |
| card_accounts.purchases_mtd | purchases_mtd | DOUBLE |  |  | Purchases month-to-date |
| card_accounts.cash_advances_mtd | cash_advances_mtd | DOUBLE |  |  | Cash advances month-to-date |
| card_accounts.interest_charged_mtd | interest_charged_mtd | DOUBLE |  |  | Interest this cycle |
| card_accounts.fees_charged_mtd | fees_charged_mtd | DOUBLE |  |  | Fees this cycle |
| card_accounts.overlimit_fee_mtd | overlimit_fee_mtd | DOUBLE |  |  | Over-limit fee this cycle |
| card_accounts.nsf_payment_fee_mtd | nsf_payment_fee_mtd | DOUBLE |  |  | Returned payment fee this cycle |
| card_accounts.overlimit_flag | overlimit_flag | BOOLEAN |  |  | Balance > limit |
| card_accounts.overlimit_amount | overlimit_amount | DOUBLE |  |  | Amount over limit |
| card_accounts.past_due_amount | past_due_amount | DOUBLE |  |  | Amount past due |
| card_accounts.cycles_delinquent | cycles_delinquent | BIGINT |  |  | Number of billing cycles delinquent (NOT days) |
| card_accounts.dpd | dpd | BIGINT |  |  | Days past due at snapshot |
| card_accounts.dpd_bucket | dpd_bucket | VARCHAR |  |  | Delinquency bucket |
| card_accounts.delinquency_start_date | delinquency_start_date | DATE |  |  | Date account first went past due in current episode |
| card_accounts.worst_dpd_12m | worst_dpd_12m | BIGINT |  |  | Worst DPD in last 12 months |
| card_accounts.times_30dpd_12m | times_30dpd_12m | BIGINT |  |  | Times 30+ DPD in 12 months |
| card_accounts.times_60dpd_12m | times_60dpd_12m | BIGINT |  |  | Times 60+ DPD in 12 months |
| card_accounts.times_90dpd_12m | times_90dpd_12m | BIGINT |  |  | Times 90+ DPD in 12 months |
| card_accounts.payment_history_24m | payment_history_24m | VARCHAR |  |  | 24-char history string, most recent first (0=current,1=30,2=60…,C=closed, X=no data) |
| card_accounts.chargeoff_flag | chargeoff_flag | BOOLEAN |  |  | Charged off |
| card_accounts.chargeoff_date | chargeoff_date | DATE |  |  | Charge-off date |
| card_accounts.chargeoff_amount | chargeoff_amount | DOUBLE |  |  | Amount charged off |
| card_accounts.recovery_amount_to_date | recovery_amount_to_date | DOUBLE |  |  | Post-charge-off recoveries |
| card_accounts.autopay_enrolled | autopay_enrolled | BOOLEAN |  |  | Pre-authorised debit set up |
| card_accounts.autopay_type | autopay_type | VARCHAR |  |  | minimum / full / fixed |
| card_accounts.autopay_source_account | autopay_source_account | VARCHAR |  |  | Linked deposit account (may be at another FI) |
| card_accounts.autopay_failed_count_90d | autopay_failed_count_90d | BIGINT |  |  | Returned PADs in 90 days |
| card_accounts.rewards_program | rewards_program | VARCHAR |  |  | cash_back / travel_points / none |
| card_accounts.rewards_points_balance | rewards_points_balance | BIGINT |  |  | Points balance |
| card_accounts.authorized_user_count | authorized_user_count | BIGINT |  |  | Authorised (secondary) users |
| card_accounts.fraud_block_flag | fraud_block_flag | BOOLEAN |  |  | Fraud block active |
| card_accounts.dispute_open_flag | dispute_open_flag | BOOLEAN |  |  | Open transaction dispute/chargeback |
| card_accounts.dispute_amount | dispute_amount | DOUBLE |  |  | Disputed amount |
| card_accounts.balance_protection_insurance_flag | balance_protection_insurance_flag | BOOLEAN |  |  | Enrolled in credit card balance protection insurance |
| card_accounts.insurance_claim_status | insurance_claim_status | VARCHAR |  |  | Claim status |
| card_accounts.hardship_program_flag | hardship_program_flag | BOOLEAN |  |  | On a card hardship programme |
| card_accounts.hardship_program_type | hardship_program_type | VARCHAR |  |  | Programme type |
| card_accounts.hardship_start_date | hardship_start_date | DATE |  |  | Programme start |
| card_accounts.hardship_end_date | hardship_end_date | DATE |  |  | Programme end |
| card_accounts.reage_flag | reage_flag | BOOLEAN |  |  | Account re-aged to current |
| card_accounts.reage_date | reage_date | DATE |  |  | Re-age date |
| card_accounts.instalment_plan_flag | instalment_plan_flag | BOOLEAN |  |  | Equal-payment plan on purchase(s) |
| card_accounts.instalment_plan_balance | instalment_plan_balance | DOUBLE |  |  | Plan balance |
| card_accounts.last_auth_decline_date | last_auth_decline_date | DATE |  |  | Last declined authorisation |
| card_accounts.auth_declines_30d | auth_declines_30d | BIGINT |  |  | Declined authorisations 30d |
| card_accounts.stmt_balance_m01 | stmt_balance_m01 | DOUBLE |  |  | Statement balance 1 month(s) before snapshot |
| card_accounts.stmt_balance_m02 | stmt_balance_m02 | DOUBLE |  |  | Statement balance 2 month(s) before snapshot |
| card_accounts.stmt_balance_m03 | stmt_balance_m03 | DOUBLE |  |  | Statement balance 3 month(s) before snapshot |
| card_accounts.stmt_balance_m04 | stmt_balance_m04 | DOUBLE |  |  | Statement balance 4 month(s) before snapshot |
| card_accounts.stmt_balance_m05 | stmt_balance_m05 | DOUBLE |  |  | Statement balance 5 month(s) before snapshot |
| card_accounts.stmt_balance_m06 | stmt_balance_m06 | DOUBLE |  |  | Statement balance 6 month(s) before snapshot |
| card_accounts.stmt_balance_m07 | stmt_balance_m07 | DOUBLE |  |  | Statement balance 7 month(s) before snapshot |
| card_accounts.stmt_balance_m08 | stmt_balance_m08 | DOUBLE |  |  | Statement balance 8 month(s) before snapshot |
| card_accounts.stmt_balance_m09 | stmt_balance_m09 | DOUBLE |  |  | Statement balance 9 month(s) before snapshot |
| card_accounts.stmt_balance_m10 | stmt_balance_m10 | DOUBLE |  |  | Statement balance 10 month(s) before snapshot |
| card_accounts.stmt_balance_m11 | stmt_balance_m11 | DOUBLE |  |  | Statement balance 11 month(s) before snapshot |
| card_accounts.stmt_balance_m12 | stmt_balance_m12 | DOUBLE |  |  | Statement balance 12 month(s) before snapshot |
| card_accounts.payment_amount_m01 | payment_amount_m01 | DOUBLE |  |  | Total payments received in month -1 |
| card_accounts.payment_amount_m02 | payment_amount_m02 | DOUBLE |  |  | Total payments received in month -2 |
| card_accounts.payment_amount_m03 | payment_amount_m03 | DOUBLE |  |  | Total payments received in month -3 |
| card_accounts.payment_amount_m04 | payment_amount_m04 | DOUBLE |  |  | Total payments received in month -4 |
| card_accounts.payment_amount_m05 | payment_amount_m05 | DOUBLE |  |  | Total payments received in month -5 |
| card_accounts.payment_amount_m06 | payment_amount_m06 | DOUBLE |  |  | Total payments received in month -6 |
| card_accounts.payment_amount_m07 | payment_amount_m07 | DOUBLE |  |  | Total payments received in month -7 |
| card_accounts.payment_amount_m08 | payment_amount_m08 | DOUBLE |  |  | Total payments received in month -8 |
| card_accounts.payment_amount_m09 | payment_amount_m09 | DOUBLE |  |  | Total payments received in month -9 |
| card_accounts.payment_amount_m10 | payment_amount_m10 | DOUBLE |  |  | Total payments received in month -10 |
| card_accounts.payment_amount_m11 | payment_amount_m11 | DOUBLE |  |  | Total payments received in month -11 |
| card_accounts.payment_amount_m12 | payment_amount_m12 | DOUBLE |  |  | Total payments received in month -12 |
| card_accounts.dpd_m01 | dpd_m01 | BIGINT |  |  | DPD at month-end -1 |
| card_accounts.dpd_m02 | dpd_m02 | BIGINT |  |  | DPD at month-end -2 |
| card_accounts.dpd_m03 | dpd_m03 | BIGINT |  |  | DPD at month-end -3 |
| card_accounts.dpd_m04 | dpd_m04 | BIGINT |  |  | DPD at month-end -4 |
| card_accounts.dpd_m05 | dpd_m05 | BIGINT |  |  | DPD at month-end -5 |
| card_accounts.dpd_m06 | dpd_m06 | BIGINT |  |  | DPD at month-end -6 |
| card_accounts.dpd_m07 | dpd_m07 | BIGINT |  |  | DPD at month-end -7 |
| card_accounts.dpd_m08 | dpd_m08 | BIGINT |  |  | DPD at month-end -8 |
| card_accounts.dpd_m09 | dpd_m09 | BIGINT |  |  | DPD at month-end -9 |
| card_accounts.dpd_m10 | dpd_m10 | BIGINT |  |  | DPD at month-end -10 |
| card_accounts.dpd_m11 | dpd_m11 | BIGINT |  |  | DPD at month-end -11 |
| card_accounts.dpd_m12 | dpd_m12 | BIGINT |  |  | DPD at month-end -12 |
| card_accounts.src_system | src_system | VARCHAR |  |  | Source system code |
| card_accounts.batch_id | batch_id | VARCHAR |  |  | Extract batch |
| card_accounts.extract_ts | extract_ts | TIMESTAMP |  |  | Extract time |
| card_accounts.src_file_name | src_file_name | VARCHAR |  |  | Source file |
| card_accounts.record_hash | record_hash | VARCHAR |  |  | Hash of business columns |
| card_accounts.utilisation_m01 | utilisation_m01 | DOUBLE |  |  | Utilisation at month-end -1 |
| card_accounts.utilisation_m02 | utilisation_m02 | DOUBLE |  |  | Utilisation at month-end -2 |
| card_accounts.utilisation_m03 | utilisation_m03 | DOUBLE |  |  | Utilisation at month-end -3 |
| card_accounts.utilisation_m04 | utilisation_m04 | DOUBLE |  |  | Utilisation at month-end -4 |
| card_accounts.utilisation_m05 | utilisation_m05 | DOUBLE |  |  | Utilisation at month-end -5 |
| card_accounts.utilisation_m06 | utilisation_m06 | DOUBLE |  |  | Utilisation at month-end -6 |
| card_accounts.utilisation_m07 | utilisation_m07 | DOUBLE |  |  | Utilisation at month-end -7 |
| card_accounts.utilisation_m08 | utilisation_m08 | DOUBLE |  |  | Utilisation at month-end -8 |
| card_accounts.utilisation_m09 | utilisation_m09 | DOUBLE |  |  | Utilisation at month-end -9 |
| card_accounts.utilisation_m10 | utilisation_m10 | DOUBLE |  |  | Utilisation at month-end -10 |
| card_accounts.utilisation_m11 | utilisation_m11 | DOUBLE |  |  | Utilisation at month-end -11 |
| card_accounts.utilisation_m12 | utilisation_m12 | DOUBLE |  |  | Utilisation at month-end -12 |
| card_accounts.cash_advance_count_90d | cash_advance_count_90d | BIGINT |  |  | Cash advances in last 90 days |
| card_accounts.largest_purchase_30d | largest_purchase_30d | DOUBLE |  |  | Largest single purchase in 30 days |
| card_accounts.top_mcc_category_30d | top_mcc_category_30d | VARCHAR |  |  | Top spend category 30d |

## loan_accounts

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| loan_accounts.loan_id | loan_id | VARCHAR | PK |  | Loan / facility key |
| loan_accounts.snapshot_date | snapshot_date | DATE | PK |  | Snapshot date |
| loan_accounts.snapshot_type | snapshot_type | VARCHAR |  |  | month_end / daily |
| loan_accounts.src_customer_ref | src_customer_ref | VARCHAR | FK (source customer key) |  | Lending system borrower reference |
| loan_accounts.borrower_name_raw | borrower_name_raw | VARCHAR |  | Direct PII | Borrower name |
| loan_accounts.borrower_dob_raw | borrower_dob_raw | VARCHAR |  | Direct PII | DOB as stored |
| loan_accounts.borrower_phone_raw | borrower_phone_raw | VARCHAR |  | Direct PII | Phone as stored |
| loan_accounts.borrower_postal_raw | borrower_postal_raw | VARCHAR |  | Quasi-identifier | Postal code |
| loan_accounts.co_borrower_flag | co_borrower_flag | BOOLEAN |  |  | Has co-borrower/co-signer |
| loan_accounts.co_borrower_ref | co_borrower_ref | VARCHAR |  | Direct PII | Co-borrower reference |
| loan_accounts.product_type | product_type | VARCHAR |  |  | Product family |
| loan_accounts.product_code | product_code | VARCHAR |  |  | Product code |
| loan_accounts.secured_flag | secured_flag | BOOLEAN |  |  | Secured by collateral |
| loan_accounts.revolving_flag | revolving_flag | BOOLEAN |  |  | Revolving (LOC) vs amortising |
| loan_accounts.loan_purpose | loan_purpose | VARCHAR |  |  | Stated purpose |
| loan_accounts.origination_channel | origination_channel | VARCHAR |  |  | Channel |
| loan_accounts.dealer_id | dealer_id | VARCHAR |  |  | Dealer ID for indirect auto |
| loan_accounts.origination_date | origination_date | DATE |  |  | Funded date |
| loan_accounts.maturity_date | maturity_date | DATE |  |  | Contractual maturity |
| loan_accounts.original_amount | original_amount | DOUBLE |  |  | Amount funded / authorised limit (CAD) |
| loan_accounts.original_term_months | original_term_months | BIGINT |  |  | Term |
| loan_accounts.remaining_term_months | remaining_term_months | BIGINT |  |  | Remaining term |
| loan_accounts.interest_rate | interest_rate | DOUBLE |  |  | Current annual rate |
| loan_accounts.rate_type | rate_type | VARCHAR |  |  | fixed / variable |
| loan_accounts.prime_rate_at_snapshot | prime_rate_at_snapshot | DOUBLE |  |  | Bank prime rate at snapshot |
| loan_accounts.rate_spread_over_prime | rate_spread_over_prime | DOUBLE |  |  | Spread for variable |
| loan_accounts.payment_frequency | payment_frequency | VARCHAR |  |  | monthly / biweekly / semi_monthly / weekly |
| loan_accounts.scheduled_payment_amount | scheduled_payment_amount | DOUBLE |  |  | Contractual payment per period |
| loan_accounts.payment_due_day | payment_due_day | BIGINT |  |  | Day of month due (monthly) |
| loan_accounts.next_due_date | next_due_date | DATE |  |  | Next due date |
| loan_accounts.next_due_amount | next_due_amount | DOUBLE |  |  | Amount due next (incl. arrears) |
| loan_accounts.principal_balance | principal_balance | DOUBLE |  |  | Outstanding principal |
| loan_accounts.accrued_interest | accrued_interest | DOUBLE |  |  | Accrued unpaid interest |
| loan_accounts.fees_outstanding | fees_outstanding | DOUBLE |  |  | Unpaid fees (NSF etc.) |
| loan_accounts.total_outstanding | total_outstanding | DOUBLE |  |  | Principal + interest + fees |
| loan_accounts.payoff_amount | payoff_amount | DOUBLE |  |  | Payoff quote today |
| loan_accounts.available_to_draw | available_to_draw | DOUBLE |  |  | LOC available |
| loan_accounts.loc_utilisation | loc_utilisation | DOUBLE |  |  | LOC balance / limit |
| loan_accounts.interest_only_min_flag | interest_only_min_flag | BOOLEAN |  |  | LOC minimum = interest only |
| loan_accounts.past_due_amount | past_due_amount | DOUBLE |  |  | Amount past due |
| loan_accounts.missed_payments_count | missed_payments_count | BIGINT |  |  | Scheduled payments missed in current episode |
| loan_accounts.dpd | dpd | BIGINT |  |  | Days past due |
| loan_accounts.dpd_bucket | dpd_bucket | VARCHAR |  |  | Bucket |
| loan_accounts.delinquency_start_date | delinquency_start_date | DATE |  |  | Start of current delinquency |
| loan_accounts.last_payment_date | last_payment_date | DATE |  |  | Last payment received |
| loan_accounts.last_payment_amount | last_payment_amount | DOUBLE |  |  | Last payment |
| loan_accounts.last_payment_method | last_payment_method | VARCHAR |  |  | Method |
| loan_accounts.pad_enrolled | pad_enrolled | BOOLEAN |  |  | Pre-authorised debit |
| loan_accounts.pad_source_account | pad_source_account | VARCHAR | FK → deposit_accounts.deposit_account_id |  | PAD account (same-bank chequing or EXTERNAL) |
| loan_accounts.pad_returned_count_90d | pad_returned_count_90d | BIGINT |  |  | Returned PADs (NSF) 90d |
| loan_accounts.nsf_fee_count_12m | nsf_fee_count_12m | BIGINT |  |  | NSF fees charged 12m |
| loan_accounts.collateral_type | collateral_type | VARCHAR |  |  | none / vehicle / cash |
| loan_accounts.vehicle_year | vehicle_year | BIGINT |  |  | Vehicle model year |
| loan_accounts.vehicle_make | vehicle_make | VARCHAR |  |  | Make |
| loan_accounts.vehicle_model | vehicle_model | VARCHAR |  |  | Model |
| loan_accounts.vehicle_vin_hash | vehicle_vin_hash | VARCHAR |  | Direct PII | Hashed VIN |
| loan_accounts.vehicle_value_estimate | vehicle_value_estimate | DOUBLE |  |  | Current wholesale value estimate |
| loan_accounts.loan_to_value | loan_to_value | DOUBLE |  |  | Balance / vehicle value |
| loan_accounts.ppsa_registration_flag | ppsa_registration_flag | BOOLEAN |  |  | Lien registered under provincial PPSA (RDPRM in QC) |
| loan_accounts.repossession_flag | repossession_flag | BOOLEAN |  |  | Vehicle repossessed |
| loan_accounts.repossession_date | repossession_date | DATE |  |  | Repossession date |
| loan_accounts.creditor_insurance_flag | creditor_insurance_flag | BOOLEAN |  |  | Creditor life/disability/job-loss insurance |
| loan_accounts.insurance_claim_status | insurance_claim_status | VARCHAR |  |  | none / submitted / approved / denied |
| loan_accounts.deferral_count_life | deferral_count_life | BIGINT |  |  | Payment deferrals granted over life |
| loan_accounts.last_deferral_date | last_deferral_date | DATE |  |  | Last deferral |
| loan_accounts.restructure_flag | restructure_flag | BOOLEAN |  |  | Loan restructured |
| loan_accounts.restructure_date | restructure_date | DATE |  |  | Date |
| loan_accounts.restructure_type | restructure_type | VARCHAR |  |  | term_extension / rate_reduction / payment_reduction / interest_only_period |
| loan_accounts.amended_payment_amount | amended_payment_amount | DOUBLE |  |  | Payment after restructure |
| loan_accounts.hardship_program_flag | hardship_program_flag | BOOLEAN |  |  | On hardship programme |
| loan_accounts.hardship_program_type | hardship_program_type | VARCHAR |  |  | reduced_payment_3m / skip_payment / term_extension |
| loan_accounts.hardship_start_date | hardship_start_date | DATE |  |  | Start date of the current hardship arrangement |
| loan_accounts.hardship_end_date | hardship_end_date | DATE |  |  | End date of the current hardship arrangement |
| loan_accounts.chargeoff_flag | chargeoff_flag | BOOLEAN |  |  | Charged off |
| loan_accounts.chargeoff_date | chargeoff_date | DATE |  |  | Date the loan was charged off |
| loan_accounts.chargeoff_amount | chargeoff_amount | DOUBLE |  |  | Balance charged off (CAD) |
| loan_accounts.recovery_amount_to_date | recovery_amount_to_date | DOUBLE |  |  | Amount recovered after charge-off (CAD) |
| loan_accounts.worst_dpd_12m | worst_dpd_12m | BIGINT |  |  | Worst DPD 12m |
| loan_accounts.times_30dpd_12m | times_30dpd_12m | BIGINT |  |  | Times 30+ days past due in the last 12 months |
| loan_accounts.times_60dpd_12m | times_60dpd_12m | BIGINT |  |  | Times 60+ days past due in the last 12 months |
| loan_accounts.times_90dpd_12m | times_90dpd_12m | BIGINT |  |  | Times 90+ days past due in the last 12 months |
| loan_accounts.payment_history_24m | payment_history_24m | VARCHAR |  |  | 24-char history string |
| loan_accounts.dpd_m01 | dpd_m01 | BIGINT |  |  | DPD at month-end -1 |
| loan_accounts.dpd_m02 | dpd_m02 | BIGINT |  |  | DPD at month-end -2 |
| loan_accounts.dpd_m03 | dpd_m03 | BIGINT |  |  | DPD at month-end -3 |
| loan_accounts.dpd_m04 | dpd_m04 | BIGINT |  |  | DPD at month-end -4 |
| loan_accounts.dpd_m05 | dpd_m05 | BIGINT |  |  | DPD at month-end -5 |
| loan_accounts.dpd_m06 | dpd_m06 | BIGINT |  |  | DPD at month-end -6 |
| loan_accounts.dpd_m07 | dpd_m07 | BIGINT |  |  | DPD at month-end -7 |
| loan_accounts.dpd_m08 | dpd_m08 | BIGINT |  |  | DPD at month-end -8 |
| loan_accounts.dpd_m09 | dpd_m09 | BIGINT |  |  | DPD at month-end -9 |
| loan_accounts.dpd_m10 | dpd_m10 | BIGINT |  |  | DPD at month-end -10 |
| loan_accounts.dpd_m11 | dpd_m11 | BIGINT |  |  | DPD at month-end -11 |
| loan_accounts.dpd_m12 | dpd_m12 | BIGINT |  |  | DPD at month-end -12 |
| loan_accounts.paid_amount_m01 | paid_amount_m01 | DOUBLE |  |  | Paid in month -1 |
| loan_accounts.paid_amount_m02 | paid_amount_m02 | DOUBLE |  |  | Paid in month -2 |
| loan_accounts.paid_amount_m03 | paid_amount_m03 | DOUBLE |  |  | Paid in month -3 |
| loan_accounts.paid_amount_m04 | paid_amount_m04 | DOUBLE |  |  | Paid in month -4 |
| loan_accounts.paid_amount_m05 | paid_amount_m05 | DOUBLE |  |  | Paid in month -5 |
| loan_accounts.paid_amount_m06 | paid_amount_m06 | DOUBLE |  |  | Paid in month -6 |
| loan_accounts.paid_amount_m07 | paid_amount_m07 | DOUBLE |  |  | Paid in month -7 |
| loan_accounts.paid_amount_m08 | paid_amount_m08 | DOUBLE |  |  | Paid in month -8 |
| loan_accounts.paid_amount_m09 | paid_amount_m09 | DOUBLE |  |  | Paid in month -9 |
| loan_accounts.paid_amount_m10 | paid_amount_m10 | DOUBLE |  |  | Paid in month -10 |
| loan_accounts.paid_amount_m11 | paid_amount_m11 | DOUBLE |  |  | Paid in month -11 |
| loan_accounts.paid_amount_m12 | paid_amount_m12 | DOUBLE |  |  | Paid in month -12 |
| loan_accounts.scheduled_amount_m01 | scheduled_amount_m01 | DOUBLE |  |  | Scheduled in month -1 |
| loan_accounts.scheduled_amount_m02 | scheduled_amount_m02 | DOUBLE |  |  | Scheduled in month -2 |
| loan_accounts.scheduled_amount_m03 | scheduled_amount_m03 | DOUBLE |  |  | Scheduled in month -3 |
| loan_accounts.scheduled_amount_m04 | scheduled_amount_m04 | DOUBLE |  |  | Scheduled in month -4 |
| loan_accounts.scheduled_amount_m05 | scheduled_amount_m05 | DOUBLE |  |  | Scheduled in month -5 |
| loan_accounts.scheduled_amount_m06 | scheduled_amount_m06 | DOUBLE |  |  | Scheduled in month -6 |
| loan_accounts.scheduled_amount_m07 | scheduled_amount_m07 | DOUBLE |  |  | Scheduled in month -7 |
| loan_accounts.scheduled_amount_m08 | scheduled_amount_m08 | DOUBLE |  |  | Scheduled in month -8 |
| loan_accounts.scheduled_amount_m09 | scheduled_amount_m09 | DOUBLE |  |  | Scheduled in month -9 |
| loan_accounts.scheduled_amount_m10 | scheduled_amount_m10 | DOUBLE |  |  | Scheduled in month -10 |
| loan_accounts.scheduled_amount_m11 | scheduled_amount_m11 | DOUBLE |  |  | Scheduled in month -11 |
| loan_accounts.scheduled_amount_m12 | scheduled_amount_m12 | DOUBLE |  |  | Scheduled in month -12 |
| loan_accounts.principal_balance_m01 | principal_balance_m01 | DOUBLE |  |  | Principal at month-end -1 |
| loan_accounts.principal_balance_m02 | principal_balance_m02 | DOUBLE |  |  | Principal at month-end -2 |
| loan_accounts.principal_balance_m03 | principal_balance_m03 | DOUBLE |  |  | Principal at month-end -3 |
| loan_accounts.principal_balance_m04 | principal_balance_m04 | DOUBLE |  |  | Principal at month-end -4 |
| loan_accounts.principal_balance_m05 | principal_balance_m05 | DOUBLE |  |  | Principal at month-end -5 |
| loan_accounts.principal_balance_m06 | principal_balance_m06 | DOUBLE |  |  | Principal at month-end -6 |
| loan_accounts.principal_balance_m07 | principal_balance_m07 | DOUBLE |  |  | Principal at month-end -7 |
| loan_accounts.principal_balance_m08 | principal_balance_m08 | DOUBLE |  |  | Principal at month-end -8 |
| loan_accounts.principal_balance_m09 | principal_balance_m09 | DOUBLE |  |  | Principal at month-end -9 |
| loan_accounts.principal_balance_m10 | principal_balance_m10 | DOUBLE |  |  | Principal at month-end -10 |
| loan_accounts.principal_balance_m11 | principal_balance_m11 | DOUBLE |  |  | Principal at month-end -11 |
| loan_accounts.principal_balance_m12 | principal_balance_m12 | DOUBLE |  |  | Principal at month-end -12 |
| loan_accounts.src_system | src_system | VARCHAR |  |  | Source |
| loan_accounts.batch_id | batch_id | VARCHAR |  |  | Batch |
| loan_accounts.extract_ts | extract_ts | TIMESTAMP |  |  | Extract |
| loan_accounts.src_file_name | src_file_name | VARCHAR |  |  | File |
| loan_accounts.record_hash | record_hash | VARCHAR |  |  | Hash |

## deposit_accounts

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| deposit_accounts.deposit_account_id | deposit_account_id | VARCHAR | PK |  | Deposit account key |
| deposit_accounts.snapshot_date | snapshot_date | DATE | PK |  | Snapshot |
| deposit_accounts.snapshot_type | snapshot_type | VARCHAR |  |  | month_end / daily |
| deposit_accounts.src_customer_ref | src_customer_ref | VARCHAR | FK (source customer key) |  | Core banking customer number (CIF) |
| deposit_accounts.holder_name_raw | holder_name_raw | VARCHAR |  | Direct PII | Account title |
| deposit_accounts.holder_dob_raw | holder_dob_raw | VARCHAR |  | Direct PII | DOB |
| deposit_accounts.holder_phone_raw | holder_phone_raw | VARCHAR |  | Direct PII | Phone |
| deposit_accounts.holder_postal_raw | holder_postal_raw | VARCHAR |  | Quasi-identifier | Postal code |
| deposit_accounts.joint_account_flag | joint_account_flag | BOOLEAN |  |  | Joint account |
| deposit_accounts.joint_holder_ref | joint_holder_ref | VARCHAR |  | Direct PII | Other holder CIF |
| deposit_accounts.product_type | product_type | VARCHAR |  |  | chequing / savings / tfsa_savings / usd_account |
| deposit_accounts.product_code | product_code | VARCHAR |  |  | Product |
| deposit_accounts.currency | currency | VARCHAR |  |  | CAD / USD |
| deposit_accounts.institution_number | institution_number | VARCHAR |  |  | 3-digit institution number (fictional) |
| deposit_accounts.transit_number | transit_number | VARCHAR |  |  | 5-digit branch transit |
| deposit_accounts.open_date | open_date | DATE |  |  | Opened |
| deposit_accounts.account_status | account_status | VARCHAR |  |  | active / dormant / frozen / closed |
| deposit_accounts.freeze_reason | freeze_reason | VARCHAR |  |  | garnishment / fraud / deceased / legal |
| deposit_accounts.current_balance | current_balance | DOUBLE |  |  | Ledger balance at snapshot |
| deposit_accounts.available_balance | available_balance | DOUBLE |  |  | Available incl. holds and overdraft |
| deposit_accounts.hold_amount | hold_amount | DOUBLE |  |  | Funds on hold (cheque holds) |
| deposit_accounts.month_end_balance | month_end_balance | DOUBLE |  |  | Month-end balance |
| deposit_accounts.avg_daily_balance_mtd | avg_daily_balance_mtd | DOUBLE |  |  | Average daily balance MTD |
| deposit_accounts.min_balance_mtd | min_balance_mtd | DOUBLE |  |  | Minimum balance MTD |
| deposit_accounts.max_balance_mtd | max_balance_mtd | DOUBLE |  |  | Max balance MTD |
| deposit_accounts.overdraft_limit | overdraft_limit | DOUBLE |  |  | Overdraft protection limit |
| deposit_accounts.overdraft_used | overdraft_used | DOUBLE |  |  | Overdraft drawn |
| deposit_accounts.overdraft_protection_flag | overdraft_protection_flag | BOOLEAN |  |  | Overdraft protection enrolled |
| deposit_accounts.days_negative_mtd | days_negative_mtd | BIGINT |  |  | Days with negative balance MTD |
| deposit_accounts.nsf_count_mtd | nsf_count_mtd | BIGINT |  |  | NSF (returned item) count MTD |
| deposit_accounts.nsf_fee_mtd | nsf_fee_mtd | DOUBLE |  |  | NSF fees MTD (Canadian banks: ~$48–$50) |
| deposit_accounts.returned_pad_count_mtd | returned_pad_count_mtd | BIGINT |  |  | Pre-authorised debits returned MTD |
| deposit_accounts.credits_count_mtd | credits_count_mtd | BIGINT |  |  | Number of credits MTD |
| deposit_accounts.credits_amount_mtd | credits_amount_mtd | DOUBLE |  |  | Total credits MTD |
| deposit_accounts.debits_count_mtd | debits_count_mtd | BIGINT |  |  | Number of debits MTD |
| deposit_accounts.debits_amount_mtd | debits_amount_mtd | DOUBLE |  |  | Total debits MTD |
| deposit_accounts.payroll_deposit_flag | payroll_deposit_flag | BOOLEAN |  |  | Account receives payroll (detected) |
| deposit_accounts.payroll_descriptor_raw | payroll_descriptor_raw | VARCHAR |  | Quasi-identifier | Raw payroll descriptor |
| deposit_accounts.payroll_frequency_detected | payroll_frequency_detected | VARCHAR |  |  | Detected pay frequency |
| deposit_accounts.last_payroll_date | last_payroll_date | DATE |  |  | Last payroll credit |
| deposit_accounts.last_payroll_amount | last_payroll_amount | DOUBLE |  |  | Last payroll amount (net) |
| deposit_accounts.expected_next_payroll_date | expected_next_payroll_date | DATE |  |  | Next expected payroll given frequency |
| deposit_accounts.payroll_delay_days | payroll_delay_days | BIGINT |  |  | Days since expected payroll date with no payroll credit, after a 2-day processing tolerance |
| deposit_accounts.payroll_avg_amount_3m | payroll_avg_amount_3m | DOUBLE |  |  | Average payroll per pay 3m |
| deposit_accounts.payroll_amount_change_pct | payroll_amount_change_pct | DOUBLE |  |  | Latest vs 3m average |
| deposit_accounts.payroll_count_mtd | payroll_count_mtd | BIGINT |  |  | Payroll credits MTD |
| deposit_accounts.ei_deposit_flag | ei_deposit_flag | BOOLEAN |  |  | Employment Insurance deposit seen (Service Canada 'EI/AE') |
| deposit_accounts.ei_first_deposit_date | ei_first_deposit_date | DATE |  |  | First EI deposit in episode |
| deposit_accounts.cpp_oas_deposit_flag | cpp_oas_deposit_flag | BOOLEAN |  |  | CPP / OAS pension deposit |
| deposit_accounts.ccb_deposit_flag | ccb_deposit_flag | BOOLEAN |  | Protected attribute | Canada Child Benefit deposit |
| deposit_accounts.gst_hst_credit_flag | gst_hst_credit_flag | BOOLEAN |  |  | GST/HST credit deposit (quarterly) |
| deposit_accounts.provincial_benefit_flag | provincial_benefit_flag | BOOLEAN |  |  | Provincial social assistance / benefit deposit |
| deposit_accounts.etransfer_in_count_mtd | etransfer_in_count_mtd | BIGINT |  |  | Interac e-Transfers received MTD |
| deposit_accounts.etransfer_in_amount_mtd | etransfer_in_amount_mtd | DOUBLE |  |  | Interac e-Transfers received MTD |
| deposit_accounts.etransfer_out_count_mtd | etransfer_out_count_mtd | BIGINT |  |  | Interac e-Transfers sent MTD |
| deposit_accounts.etransfer_out_amount_mtd | etransfer_out_amount_mtd | DOUBLE |  |  | Sent MTD |
| deposit_accounts.bill_payment_count_mtd | bill_payment_count_mtd | BIGINT |  |  | Online bill payments MTD |
| deposit_accounts.bill_payment_amount_mtd | bill_payment_amount_mtd | DOUBLE |  |  | Bill payments month to date (CAD) |
| deposit_accounts.pad_debit_count_mtd | pad_debit_count_mtd | BIGINT |  |  | Pre-authorised debits MTD |
| deposit_accounts.other_lender_payment_count_mtd | other_lender_payment_count_mtd | BIGINT |  |  | Payments to other lenders/card issuers detected |
| deposit_accounts.other_lender_payment_amount_mtd | other_lender_payment_amount_mtd | DOUBLE |  |  | Payments to other lenders month to date (CAD) |
| deposit_accounts.high_cost_lender_txn_flag | high_cost_lender_txn_flag | BOOLEAN |  |  | Payment to/from payday or high-cost instalment lender |
| deposit_accounts.atm_withdrawal_amount_mtd | atm_withdrawal_amount_mtd | DOUBLE |  |  | ATM cash withdrawals |
| deposit_accounts.pos_debit_amount_mtd | pos_debit_amount_mtd | DOUBLE |  |  | Interac debit spend |
| deposit_accounts.essential_spend_amount_mtd | essential_spend_amount_mtd | DOUBLE |  |  | Groceries, utilities, rent, fuel, telecom |
| deposit_accounts.discretionary_spend_amount_mtd | discretionary_spend_amount_mtd | DOUBLE |  |  | Restaurants, entertainment, retail |
| deposit_accounts.rent_payment_detected_flag | rent_payment_detected_flag | BOOLEAN |  |  | Recurring rent/mortgage payment detected |
| deposit_accounts.net_cash_flow_mtd | net_cash_flow_mtd | DOUBLE |  |  | Credits − debits MTD |
| deposit_accounts.cash_flow_volatility_6m | cash_flow_volatility_6m | DOUBLE |  |  | Std dev / mean of monthly net flow |
| deposit_accounts.income_to_debt_service_ratio_est | income_to_debt_service_ratio_est | DOUBLE |  |  | Estimated monthly inflow / monthly debt payments |
| deposit_accounts.garnishment_flag | garnishment_flag | BOOLEAN |  |  | Garnishment/writ against account |
| deposit_accounts.estatement_flag | estatement_flag | BOOLEAN |  |  | Paperless |
| deposit_accounts.dormant_days | dormant_days | BIGINT |  |  | Days since last customer-initiated txn |
| deposit_accounts.month_end_balance_m01 | month_end_balance_m01 | DOUBLE |  |  | Month-end balance -1 |
| deposit_accounts.month_end_balance_m02 | month_end_balance_m02 | DOUBLE |  |  | Month-end balance -2 |
| deposit_accounts.month_end_balance_m03 | month_end_balance_m03 | DOUBLE |  |  | Month-end balance -3 |
| deposit_accounts.month_end_balance_m04 | month_end_balance_m04 | DOUBLE |  |  | Month-end balance -4 |
| deposit_accounts.month_end_balance_m05 | month_end_balance_m05 | DOUBLE |  |  | Month-end balance -5 |
| deposit_accounts.month_end_balance_m06 | month_end_balance_m06 | DOUBLE |  |  | Month-end balance -6 |
| deposit_accounts.month_end_balance_m07 | month_end_balance_m07 | DOUBLE |  |  | Month-end balance -7 |
| deposit_accounts.month_end_balance_m08 | month_end_balance_m08 | DOUBLE |  |  | Month-end balance -8 |
| deposit_accounts.month_end_balance_m09 | month_end_balance_m09 | DOUBLE |  |  | Month-end balance -9 |
| deposit_accounts.month_end_balance_m10 | month_end_balance_m10 | DOUBLE |  |  | Month-end balance -10 |
| deposit_accounts.month_end_balance_m11 | month_end_balance_m11 | DOUBLE |  |  | Month-end balance -11 |
| deposit_accounts.month_end_balance_m12 | month_end_balance_m12 | DOUBLE |  |  | Month-end balance -12 |
| deposit_accounts.payroll_amount_m01 | payroll_amount_m01 | DOUBLE |  |  | Payroll credits in month -1 |
| deposit_accounts.payroll_amount_m02 | payroll_amount_m02 | DOUBLE |  |  | Payroll credits in month -2 |
| deposit_accounts.payroll_amount_m03 | payroll_amount_m03 | DOUBLE |  |  | Payroll credits in month -3 |
| deposit_accounts.payroll_amount_m04 | payroll_amount_m04 | DOUBLE |  |  | Payroll credits in month -4 |
| deposit_accounts.payroll_amount_m05 | payroll_amount_m05 | DOUBLE |  |  | Payroll credits in month -5 |
| deposit_accounts.payroll_amount_m06 | payroll_amount_m06 | DOUBLE |  |  | Payroll credits in month -6 |
| deposit_accounts.payroll_amount_m07 | payroll_amount_m07 | DOUBLE |  |  | Payroll credits in month -7 |
| deposit_accounts.payroll_amount_m08 | payroll_amount_m08 | DOUBLE |  |  | Payroll credits in month -8 |
| deposit_accounts.payroll_amount_m09 | payroll_amount_m09 | DOUBLE |  |  | Payroll credits in month -9 |
| deposit_accounts.payroll_amount_m10 | payroll_amount_m10 | DOUBLE |  |  | Payroll credits in month -10 |
| deposit_accounts.payroll_amount_m11 | payroll_amount_m11 | DOUBLE |  |  | Payroll credits in month -11 |
| deposit_accounts.payroll_amount_m12 | payroll_amount_m12 | DOUBLE |  |  | Payroll credits in month -12 |
| deposit_accounts.net_cash_flow_m01 | net_cash_flow_m01 | DOUBLE |  |  | Net cash flow month -1 |
| deposit_accounts.net_cash_flow_m02 | net_cash_flow_m02 | DOUBLE |  |  | Net cash flow month -2 |
| deposit_accounts.net_cash_flow_m03 | net_cash_flow_m03 | DOUBLE |  |  | Net cash flow month -3 |
| deposit_accounts.net_cash_flow_m04 | net_cash_flow_m04 | DOUBLE |  |  | Net cash flow month -4 |
| deposit_accounts.net_cash_flow_m05 | net_cash_flow_m05 | DOUBLE |  |  | Net cash flow month -5 |
| deposit_accounts.net_cash_flow_m06 | net_cash_flow_m06 | DOUBLE |  |  | Net cash flow month -6 |
| deposit_accounts.net_cash_flow_m07 | net_cash_flow_m07 | DOUBLE |  |  | Net cash flow month -7 |
| deposit_accounts.net_cash_flow_m08 | net_cash_flow_m08 | DOUBLE |  |  | Net cash flow month -8 |
| deposit_accounts.net_cash_flow_m09 | net_cash_flow_m09 | DOUBLE |  |  | Net cash flow month -9 |
| deposit_accounts.net_cash_flow_m10 | net_cash_flow_m10 | DOUBLE |  |  | Net cash flow month -10 |
| deposit_accounts.net_cash_flow_m11 | net_cash_flow_m11 | DOUBLE |  |  | Net cash flow month -11 |
| deposit_accounts.net_cash_flow_m12 | net_cash_flow_m12 | DOUBLE |  |  | Net cash flow month -12 |
| deposit_accounts.nsf_count_m01 | nsf_count_m01 | BIGINT |  |  | NSF items month -1 |
| deposit_accounts.nsf_count_m02 | nsf_count_m02 | BIGINT |  |  | NSF items month -2 |
| deposit_accounts.nsf_count_m03 | nsf_count_m03 | BIGINT |  |  | NSF items month -3 |
| deposit_accounts.nsf_count_m04 | nsf_count_m04 | BIGINT |  |  | NSF items month -4 |
| deposit_accounts.nsf_count_m05 | nsf_count_m05 | BIGINT |  |  | NSF items month -5 |
| deposit_accounts.src_system | src_system | VARCHAR |  |  | Source |
| deposit_accounts.batch_id | batch_id | VARCHAR |  |  | Batch |
| deposit_accounts.extract_ts | extract_ts | TIMESTAMP |  |  | Extract |
| deposit_accounts.src_file_name | src_file_name | VARCHAR |  |  | File |
| deposit_accounts.record_hash | record_hash | VARCHAR |  |  | Hash |
| deposit_accounts.credits_amount_m01 | credits_amount_m01 | DOUBLE |  |  | Total credits month -1 |
| deposit_accounts.credits_amount_m02 | credits_amount_m02 | DOUBLE |  |  | Total credits month -2 |
| deposit_accounts.credits_amount_m03 | credits_amount_m03 | DOUBLE |  |  | Total credits month -3 |
| deposit_accounts.credits_amount_m04 | credits_amount_m04 | DOUBLE |  |  | Total credits month -4 |
| deposit_accounts.credits_amount_m05 | credits_amount_m05 | DOUBLE |  |  | Total credits month -5 |
| deposit_accounts.credits_amount_m06 | credits_amount_m06 | DOUBLE |  |  | Total credits month -6 |
| deposit_accounts.credits_amount_m07 | credits_amount_m07 | DOUBLE |  |  | Total credits month -7 |
| deposit_accounts.credits_amount_m08 | credits_amount_m08 | DOUBLE |  |  | Total credits month -8 |
| deposit_accounts.credits_amount_m09 | credits_amount_m09 | DOUBLE |  |  | Total credits month -9 |
| deposit_accounts.credits_amount_m10 | credits_amount_m10 | DOUBLE |  |  | Total credits month -10 |
| deposit_accounts.credits_amount_m11 | credits_amount_m11 | DOUBLE |  |  | Total credits month -11 |
| deposit_accounts.credits_amount_m12 | credits_amount_m12 | DOUBLE |  |  | Total credits month -12 |
| deposit_accounts.debits_amount_m01 | debits_amount_m01 | DOUBLE |  |  | Total debits month -1 |
| deposit_accounts.debits_amount_m02 | debits_amount_m02 | DOUBLE |  |  | Total debits month -2 |
| deposit_accounts.debits_amount_m03 | debits_amount_m03 | DOUBLE |  |  | Total debits month -3 |
| deposit_accounts.debits_amount_m04 | debits_amount_m04 | DOUBLE |  |  | Total debits month -4 |
| deposit_accounts.debits_amount_m05 | debits_amount_m05 | DOUBLE |  |  | Total debits month -5 |
| deposit_accounts.debits_amount_m06 | debits_amount_m06 | DOUBLE |  |  | Total debits month -6 |
| deposit_accounts.debits_amount_m07 | debits_amount_m07 | DOUBLE |  |  | Total debits month -7 |
| deposit_accounts.debits_amount_m08 | debits_amount_m08 | DOUBLE |  |  | Total debits month -8 |
| deposit_accounts.debits_amount_m09 | debits_amount_m09 | DOUBLE |  |  | Total debits month -9 |
| deposit_accounts.debits_amount_m10 | debits_amount_m10 | DOUBLE |  |  | Total debits month -10 |
| deposit_accounts.debits_amount_m11 | debits_amount_m11 | DOUBLE |  |  | Total debits month -11 |
| deposit_accounts.debits_amount_m12 | debits_amount_m12 | DOUBLE |  |  | Total debits month -12 |
| deposit_accounts.overdraft_dpd | overdraft_dpd | BIGINT |  |  | Days past due on the overdraft facility (null when no overdraft is drawn past due) |
| deposit_accounts.overdraft_dpd_bucket | overdraft_dpd_bucket | VARCHAR |  |  | Delinquency bucket of the overdraft facility |

## collections_cases

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| collections_cases.case_id | case_id | VARCHAR | PK |  | Case key |
| collections_cases.coll_customer_ref | coll_customer_ref | VARCHAR | FK → customers.crm_customer_id |  | Collections platform customer reference (copied from CRM at case open) |
| collections_cases.case_open_date | case_open_date | DATE |  |  | Case opened |
| collections_cases.case_open_reason | case_open_reason | VARCHAR |  |  | Trigger |
| collections_cases.case_status | case_status | VARCHAR |  |  | Status |
| collections_cases.case_status_date | case_status_date | DATE |  |  | Date status last changed |
| collections_cases.primary_account_id | primary_account_id | VARCHAR |  |  | Worst account in case |
| collections_cases.primary_product | primary_product | VARCHAR |  |  | card / personal_loan / auto_loan / loc |
| collections_cases.account_ids | account_ids | VARCHAR |  |  | All accounts in case |
| collections_cases.accounts_in_case_count | accounts_in_case_count | BIGINT |  |  | Number of accounts |
| collections_cases.entry_dpd | entry_dpd | BIGINT |  |  | DPD at case open |
| collections_cases.current_dpd | current_dpd | BIGINT |  |  | Max DPD across case accounts today |
| collections_cases.max_dpd_episode | max_dpd_episode | BIGINT |  |  | Worst DPD in episode |
| collections_cases.current_bucket | current_bucket | VARCHAR |  |  | Bucket |
| collections_cases.bucket_entry_date | bucket_entry_date | DATE |  |  | Entered current bucket |
| collections_cases.prior_bucket | prior_bucket | VARCHAR |  |  | Previous bucket |
| collections_cases.bucket_path | bucket_path | VARCHAR |  |  | Bucket sequence |
| collections_cases.total_overdue | total_overdue | DOUBLE |  |  | Past-due across case (CAD) |
| collections_cases.total_exposure | total_exposure | DOUBLE |  |  | Total outstanding across case |
| collections_cases.entry_overdue | entry_overdue | DOUBLE |  |  | Past-due at open |
| collections_cases.queue | queue | VARCHAR |  |  | Work queue |
| collections_cases.assigned_team | assigned_team | VARCHAR |  |  | Team |
| collections_cases.assigned_agent_id | assigned_agent_id | VARCHAR | FK → agents.agent_id |  | Current owner |
| collections_cases.assignment_date | assignment_date | DATE |  |  | Date assigned |
| collections_cases.language_of_service | language_of_service | VARCHAR |  |  | EN / FR |
| collections_cases.strategy_code | strategy_code | VARCHAR |  |  | Collections strategy |
| collections_cases.strategy_version | strategy_version | VARCHAR |  |  | Version |
| collections_cases.test_cell | test_cell | VARCHAR |  |  | Champion / challenger / hold-out cell |
| collections_cases.assignment_method | assignment_method | VARCHAR |  |  | How cell was assigned |
| collections_cases.treatment_path | treatment_path | VARCHAR |  |  | Treatments applied in order |
| collections_cases.current_treatment | current_treatment | VARCHAR |  |  | Active treatment |
| collections_cases.next_scheduled_action | next_scheduled_action | VARCHAR |  |  | Next planned action |
| collections_cases.next_action_ts | next_action_ts | TIMESTAMP |  |  | When (never on a stat holiday. 30-Sep-2026 is NDTR) |
| collections_cases.contact_attempts_total | contact_attempts_total | BIGINT |  |  | All outbound attempts in case |
| collections_cases.rpc_count | rpc_count | BIGINT |  |  | Right-party contacts |
| collections_cases.last_contact_ts | last_contact_ts | TIMESTAMP |  |  | Last contact attempt |
| collections_cases.last_rpc_ts | last_rpc_ts | TIMESTAMP |  |  | Last right-party contact |
| collections_cases.last_contact_channel | last_contact_channel | VARCHAR |  |  | Channel |
| collections_cases.promises_total | promises_total | BIGINT |  |  | Promises made in case |
| collections_cases.promises_kept | promises_kept | BIGINT |  |  | Kept |
| collections_cases.promises_broken | promises_broken | BIGINT |  |  | Broken |
| collections_cases.promises_open | promises_open | BIGINT |  |  | Open |
| collections_cases.current_ptp_id | current_ptp_id | VARCHAR | FK → promises_to_pay.ptp_id |  | Open promise |
| collections_cases.current_ptp_amount | current_ptp_amount | DOUBLE |  |  | Open promise amount |
| collections_cases.current_ptp_due_date | current_ptp_due_date | DATE |  |  | Open promise date |
| collections_cases.payments_since_open_amount | payments_since_open_amount | DOUBLE |  |  | Paid since case open |
| collections_cases.payments_since_open_count | payments_since_open_count | BIGINT |  |  | Number of payments since the case opened |
| collections_cases.cure_flag | cure_flag | BOOLEAN |  |  | Returned to current |
| collections_cases.cure_date | cure_date | DATE |  |  | Cure date |
| collections_cases.days_to_cure | days_to_cure | BIGINT |  |  | Days from open to cure |
| collections_cases.recidivism_flag | recidivism_flag | BOOLEAN |  |  | Re-entered collections within 90 days of a prior cure |
| collections_cases.prior_cases_12m | prior_cases_12m | BIGINT |  |  | Previous cases in 12 months |
| collections_cases.hardship_flag | hardship_flag | BOOLEAN |  |  | Financial hardship recorded |
| collections_cases.hardship_source | hardship_source | VARCHAR |  |  | agent_coded / customer_form / model / llm_flag |
| collections_cases.hardship_reason | hardship_reason | VARCHAR |  |  | Stated reason |
| collections_cases.hardship_program_offered | hardship_program_offered | BOOLEAN |  |  | Programme offered |
| collections_cases.hardship_program_accepted | hardship_program_accepted | BOOLEAN |  |  | Accepted |
| collections_cases.hardship_plan_type | hardship_plan_type | VARCHAR |  |  | reduced_payment_3m / skip_payment / term_extension / rate_reduction / debt_management_plan |
| collections_cases.hardship_plan_start | hardship_plan_start | DATE |  |  | Hardship plan start date |
| collections_cases.hardship_plan_end | hardship_plan_end | DATE |  |  | Hardship plan end date |
| collections_cases.payment_plan_flag | payment_plan_flag | BOOLEAN |  |  | Formal repayment plan |
| collections_cases.plan_instalment_amount | plan_instalment_amount | DOUBLE |  |  | Payment plan instalment amount (CAD) |
| collections_cases.plan_instalments_total | plan_instalments_total | BIGINT |  |  | Total instalments in the payment plan |
| collections_cases.plan_instalments_paid | plan_instalments_paid | BIGINT |  |  | Plan instalments paid so far |
| collections_cases.settlement_offered_flag | settlement_offered_flag | BOOLEAN |  |  | Settlement offered (late stage) |
| collections_cases.settlement_amount | settlement_amount | DOUBLE |  |  | Agreed settlement amount (CAD) |
| collections_cases.settlement_pct | settlement_pct | DOUBLE |  |  | Settlement / balance |
| collections_cases.dispute_flag | dispute_flag | BOOLEAN |  |  | Open dispute |
| collections_cases.dispute_type | dispute_type | VARCHAR |  |  | late_fee / fraud / billing_error / merchant / payment_not_applied |
| collections_cases.dispute_date | dispute_date | DATE |  |  | Date the customer raised a dispute |
| collections_cases.dispute_status | dispute_status | VARCHAR |  |  | open / resolved_customer / resolved_bank |
| collections_cases.complaint_flag | complaint_flag | BOOLEAN |  |  | Complaint lodged |
| collections_cases.complaint_date | complaint_date | DATE |  |  | Date the customer raised a complaint |
| collections_cases.complaint_stage | complaint_stage | VARCHAR |  |  | Level |
| collections_cases.cease_contact_flag | cease_contact_flag | BOOLEAN |  |  | Cease-contact request active |
| collections_cases.third_party_rep_flag | third_party_rep_flag | BOOLEAN |  |  | Represented (credit counsellor, lawyer, LIT) |
| collections_cases.insolvency_hold_flag | insolvency_hold_flag | BOOLEAN |  |  | Stay of proceedings (bankruptcy / consumer proposal) |
| collections_cases.deceased_hold_flag | deceased_hold_flag | BOOLEAN |  |  | Deceased. estate handling |
| collections_cases.vulnerable_customer_flag | vulnerable_customer_flag | BOOLEAN |  |  | Vulnerability safeguard applied |
| collections_cases.skip_trace_flag | skip_trace_flag | BOOLEAN |  |  | Customer unreachable. skip trace |
| collections_cases.skip_trace_status | skip_trace_status | VARCHAR |  |  | pending / found / not_found |
| collections_cases.agency_placement_flag | agency_placement_flag | BOOLEAN |  |  | Placed with third-party agency |
| collections_cases.agency_name | agency_name | VARCHAR |  |  | Fictional agency |
| collections_cases.agency_placement_date | agency_placement_date | DATE |  |  | Date the case was placed with an external agency |
| collections_cases.legal_referral_flag | legal_referral_flag | BOOLEAN |  |  | Referred to legal |
| collections_cases.legal_status | legal_status | VARCHAR |  |  | demand_letter / statement_of_claim / judgment / garnishment |
| collections_cases.repossession_initiated_flag | repossession_initiated_flag | BOOLEAN |  |  | Auto repo started |
| collections_cases.chargeoff_flag | chargeoff_flag | BOOLEAN |  |  | Any account charged off |
| collections_cases.chargeoff_date | chargeoff_date | DATE |  |  | Date the account was charged off |
| collections_cases.chargeoff_amount | chargeoff_amount | DOUBLE |  |  | Balance charged off (CAD) |
| collections_cases.recovered_post_chargeoff | recovered_post_chargeoff | DOUBLE |  |  | Amount recovered after charge-off (CAD) |
| collections_cases.province_code | province_code | VARCHAR |  | Quasi-identifier | Province at case open (for contact rules) |
| collections_cases.contact_rule_set | contact_rule_set | VARCHAR |  |  | Contact-rule policy applied |
| collections_cases.contact_cap_7d | contact_cap_7d | BIGINT |  |  | Max attempts allowed per 7 days |
| collections_cases.contacts_last_7d | contacts_last_7d | BIGINT |  |  | Attempts in last 7 days |
| collections_cases.contact_cap_breach_count | contact_cap_breach_count | BIGINT |  |  | Breaches in case |
| collections_cases.out_of_hours_contact_count | out_of_hours_contact_count | BIGINT |  |  | Attempts outside permitted hours |
| collections_cases.days_in_collections | days_in_collections | BIGINT |  |  | Days since open |
| collections_cases.cost_to_collect_est | cost_to_collect_est | DOUBLE |  |  | Estimated cost to date |
| collections_cases.expected_loss_est | expected_loss_est | DOUBLE |  |  | Bank's EL estimate at snapshot |
| collections_cases.escalation_flag | escalation_flag | BOOLEAN |  |  | Escalated to supervisor |
| collections_cases.escalation_reason | escalation_reason | VARCHAR |  |  | complaint / vulnerability / dispute / abusive_customer |
| collections_cases.supervisor_review_flag | supervisor_review_flag | BOOLEAN |  |  | Supervisor reviewed |
| collections_cases.human_override_flag | human_override_flag | BOOLEAN |  |  | Agent overrode system recommendation |
| collections_cases.override_reason | override_reason | VARCHAR |  |  | Free text |
| collections_cases.nba_recommendation_last | nba_recommendation_last | VARCHAR |  |  | Last next-best-action shown to agent (incumbent rules engine) |
| collections_cases.nba_accepted_flag | nba_accepted_flag | BOOLEAN |  |  | Agent followed it |
| collections_cases.notes_count | notes_count | BIGINT |  |  | Agent notes |
| collections_cases.last_note_id | last_note_id | VARCHAR | FK → agent_notes.note_id |  | Latest note |
| collections_cases.qa_flag_count | qa_flag_count | BIGINT |  |  | QA issues found |
| collections_cases.outcome | outcome | VARCHAR |  |  | Final outcome (closed cases) |
| collections_cases.outcome_date | outcome_date | DATE |  |  | Date the case outcome was recorded |
| collections_cases.roll_forward_count | roll_forward_count | BIGINT |  |  | Times case moved to worse bucket |
| collections_cases.roll_back_count | roll_back_count | BIGINT |  |  | Times case improved a bucket |
| collections_cases.dpd_at_day_7 | dpd_at_day_7 | BIGINT |  |  | Case DPD 7 days after open |
| collections_cases.overdue_at_day_7 | overdue_at_day_7 | DOUBLE |  |  | Overdue 7 days after open |
| collections_cases.dpd_at_day_14 | dpd_at_day_14 | BIGINT |  |  | Case DPD 14 days after open |
| collections_cases.overdue_at_day_14 | overdue_at_day_14 | DOUBLE |  |  | Overdue 14 days after open |
| collections_cases.dpd_at_day_21 | dpd_at_day_21 | BIGINT |  |  | Case DPD 21 days after open |
| collections_cases.overdue_at_day_21 | overdue_at_day_21 | DOUBLE |  |  | Overdue 21 days after open |
| collections_cases.dpd_at_day_30 | dpd_at_day_30 | BIGINT |  |  | Case DPD 30 days after open |
| collections_cases.overdue_at_day_30 | overdue_at_day_30 | DOUBLE |  |  | Overdue 30 days after open |
| collections_cases.dpd_at_day_45 | dpd_at_day_45 | BIGINT |  |  | Case DPD 45 days after open |
| collections_cases.overdue_at_day_45 | overdue_at_day_45 | DOUBLE |  |  | Overdue 45 days after open |
| collections_cases.dpd_at_day_60 | dpd_at_day_60 | BIGINT |  |  | Case DPD 60 days after open |
| collections_cases.overdue_at_day_60 | overdue_at_day_60 | DOUBLE |  |  | Overdue 60 days after open |
| collections_cases.dpd_at_day_90 | dpd_at_day_90 | BIGINT |  |  | Case DPD 90 days after open |
| collections_cases.overdue_at_day_90 | overdue_at_day_90 | DOUBLE |  |  | Overdue 90 days after open |
| collections_cases.src_system | src_system | VARCHAR |  |  | Source |
| collections_cases.batch_id | batch_id | VARCHAR |  |  | Batch |
| collections_cases.extract_ts | extract_ts | TIMESTAMP |  |  | Extract |
| collections_cases.record_hash | record_hash | VARCHAR |  |  | Row hash for change detection |

## contact_history

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| contact_history.contact_id | contact_id | VARCHAR | PK |  | Contact event key |
| contact_history.source_platform | source_platform | VARCHAR |  |  | Emitting system |
| contact_history.case_id | case_id | VARCHAR | FK → collections_cases.case_id |  | Case |
| contact_history.crm_customer_id | crm_customer_id | VARCHAR | FK → customers.crm_customer_id |  | Customer (as known to platform) |
| contact_history.account_id | account_id | VARCHAR |  |  | Account discussed |
| contact_history.agent_id | agent_id | VARCHAR | FK → agents.agent_id |  | Agent (human contacts) |
| contact_history.campaign_id | campaign_id | VARCHAR |  |  | Dialer/messaging campaign |
| contact_history.strategy_code | strategy_code | VARCHAR |  |  | Strategy that triggered contact |
| contact_history.test_cell | test_cell | VARCHAR |  |  | Cell (copied from case at contact time) |
| contact_history.treatment_code | treatment_code | VARCHAR |  |  | Treatment |
| contact_history.direction | direction | VARCHAR |  |  | outbound / inbound |
| contact_history.channel | channel | VARCHAR |  |  | call / sms / email / push / ivr / letter / chat / branch |
| contact_history.channel_v2 | channel_v2 | VARCHAR |  |  | Renamed channel column (upstream release 26-Sep) |
| contact_history.sub_channel | sub_channel | VARCHAR |  |  | e.g. predictive_dial, preview_dial, sms_2way, email_html |
| contact_history.contact_ts_utc | contact_ts_utc | TIMESTAMP |  |  | Event time UTC |
| contact_history.contact_ts_local | contact_ts_local | TIMESTAMP |  |  | Event time in customer's local zone |
| contact_history.customer_time_zone | customer_time_zone | VARCHAR |  |  | Zone used |
| contact_history.day_of_week | day_of_week | VARCHAR |  |  | Mon–Sun (local) |
| contact_history.stat_holiday_flag | stat_holiday_flag | BOOLEAN |  |  | Canadian statutory/provincial holiday |
| contact_history.within_permitted_hours_flag | within_permitted_hours_flag | BOOLEAN |  |  | Within policy hours |
| contact_history.attempt_number_case | attempt_number_case | BIGINT |  |  | Attempt # in case |
| contact_history.attempt_number_day | attempt_number_day | BIGINT |  |  | Attempt # that day |
| contact_history.contacts_prior_7d | contacts_prior_7d | BIGINT |  |  | Attempts in prior 7 days at time of contact |
| contact_history.consent_status_at_time | consent_status_at_time | VARCHAR |  |  | Channel consent at event time |
| contact_history.dialer_mode | dialer_mode | VARCHAR |  |  | predictive / progressive / preview / manual |
| contact_history.phone_number_hash | phone_number_hash | VARCHAR |  | Direct PII | Hash of number dialled |
| contact_history.phone_type_dialled | phone_type_dialled | VARCHAR |  |  | mobile / landline / work |
| contact_history.dial_result | dial_result | VARCHAR |  |  | Telephony result |
| contact_history.amd_result | amd_result | VARCHAR |  |  | Answering-machine detection |
| contact_history.ring_duration_sec | ring_duration_sec | BIGINT |  |  | Ring time |
| contact_history.queue_wait_sec | queue_wait_sec | BIGINT |  |  | Wait before agent (inbound/predictive) |
| contact_history.talk_duration_sec | talk_duration_sec | BIGINT |  |  | Talk time |
| contact_history.hold_duration_sec | hold_duration_sec | BIGINT |  |  | Hold |
| contact_history.wrap_duration_sec | wrap_duration_sec | BIGINT |  |  | After-call work |
| contact_history.abandoned_flag | abandoned_flag | BOOLEAN |  |  | Call abandoned |
| contact_history.rpc_flag | rpc_flag | BOOLEAN |  |  | Right-party contact |
| contact_history.third_party_contact_flag | third_party_contact_flag | BOOLEAN |  |  | Spoke to someone else |
| contact_history.identity_verified_flag | identity_verified_flag | BOOLEAN |  |  | ID verified before disclosure |
| contact_history.recording_notice_read_flag | recording_notice_read_flag | BOOLEAN |  |  | 'This call may be recorded' notice |
| contact_history.agent_identified_self_flag | agent_identified_self_flag | BOOLEAN |  |  | Agent gave name, bank and purpose |
| contact_history.language_used | language_used | VARCHAR |  |  | EN / FR / other |
| contact_history.interpreter_used_flag | interpreter_used_flag | BOOLEAN |  |  | Interpreter service used |
| contact_history.outcome_code | outcome_code | VARCHAR |  |  | Disposition code |
| contact_history.outcome_desc | outcome_desc | VARCHAR |  |  | Description |
| contact_history.sub_outcome_code | sub_outcome_code | VARCHAR |  |  | Secondary disposition |
| contact_history.ptp_made_flag | ptp_made_flag | BOOLEAN |  |  | Promise captured |
| contact_history.ptp_id | ptp_id | VARCHAR | FK → promises_to_pay.ptp_id |  | Promise created |
| contact_history.payment_taken_flag | payment_taken_flag | BOOLEAN |  |  | Payment taken on contact |
| contact_history.payment_amount | payment_amount | DOUBLE |  |  | Amount taken |
| contact_history.payment_method | payment_method | VARCHAR |  |  | debit_card / pad / online_banking / e_transfer |
| contact_history.dispute_raised_flag | dispute_raised_flag | BOOLEAN |  |  | Dispute raised |
| contact_history.complaint_raised_flag | complaint_raised_flag | BOOLEAN |  |  | Complaint raised |
| contact_history.hardship_mentioned_flag | hardship_mentioned_flag | BOOLEAN |  |  | Agent-coded hardship mention |
| contact_history.vulnerability_disclosed_flag | vulnerability_disclosed_flag | BOOLEAN |  |  | Agent-coded vulnerability |
| contact_history.cease_request_flag | cease_request_flag | BOOLEAN |  |  | Customer asked to stop contact |
| contact_history.callback_requested_flag | callback_requested_flag | BOOLEAN |  |  | Callback requested |
| contact_history.callback_ts | callback_ts | TIMESTAMP |  |  | Requested callback time |
| contact_history.transferred_flag | transferred_flag | BOOLEAN |  |  | Transferred |
| contact_history.transfer_target | transfer_target | VARCHAR |  |  | hardship_team / supervisor / fraud / french_queue |
| contact_history.agent_coded_sentiment | agent_coded_sentiment | VARCHAR |  |  | positive / neutral / negative / hostile |
| contact_history.call_recording_id | call_recording_id | VARCHAR |  |  | Recording |
| contact_history.transcript_id | transcript_id | VARCHAR | FK → call_transcripts.transcript_id |  | Transcript |
| contact_history.voice_sample_id | voice_sample_id | VARCHAR | FK → voice_samples.voice_sample_id |  | WAV sample |
| contact_history.note_id | note_id | VARCHAR | FK → agent_notes.note_id |  | Linked agent note |
| contact_history.sms_template_id | sms_template_id | VARCHAR |  |  | SMS template |
| contact_history.sms_text | sms_text | VARCHAR |  |  | Rendered SMS |
| contact_history.sms_delivered_flag | sms_delivered_flag | BOOLEAN |  |  | Carrier delivered |
| contact_history.sms_delivered_ts | sms_delivered_ts | TIMESTAMP |  |  | When the SMS was delivered |
| contact_history.sms_reply_flag | sms_reply_flag | BOOLEAN |  |  | Customer replied |
| contact_history.sms_reply_text | sms_reply_text | VARCHAR |  | Direct PII | Reply text |
| contact_history.sms_opt_out_flag | sms_opt_out_flag | BOOLEAN |  |  | STOP / ARRÊT received |
| contact_history.payment_link_id | payment_link_id | VARCHAR |  |  | Payment link |
| contact_history.link_clicked_flag | link_clicked_flag | BOOLEAN |  |  | Link clicked |
| contact_history.link_click_ts | link_click_ts | TIMESTAMP |  |  | When the customer clicked the message link |
| contact_history.link_payment_flag | link_payment_flag | BOOLEAN |  |  | Payment via link |
| contact_history.email_template_id | email_template_id | VARCHAR |  |  | Email template |
| contact_history.email_subject | email_subject | VARCHAR |  |  | Subject |
| contact_history.email_delivered_flag | email_delivered_flag | BOOLEAN |  |  | Delivered |
| contact_history.email_opened_flag | email_opened_flag | BOOLEAN |  |  | Opened (pixel; inflated by Apple MPP) |
| contact_history.email_open_ts | email_open_ts | TIMESTAMP |  |  | When the email was opened |
| contact_history.email_clicked_flag | email_clicked_flag | BOOLEAN |  |  | Clicked |
| contact_history.email_bounce_type | email_bounce_type | VARCHAR |  |  | hard / soft |
| contact_history.email_unsubscribe_flag | email_unsubscribe_flag | BOOLEAN |  |  | Unsubscribed |
| contact_history.push_template_id | push_template_id | VARCHAR |  |  | Push template |
| contact_history.push_delivered_flag | push_delivered_flag | BOOLEAN |  |  | Whether the push notification was delivered |
| contact_history.push_opened_flag | push_opened_flag | BOOLEAN |  |  | Push opened |
| contact_history.app_session_after_contact_flag | app_session_after_contact_flag | BOOLEAN |  |  | App session within 24h |
| contact_history.app_payment_after_contact_flag | app_payment_after_contact_flag | BOOLEAN |  |  | App payment within 24h |
| contact_history.letter_template_id | letter_template_id | VARCHAR |  |  | Letter |
| contact_history.letter_mailed_date | letter_mailed_date | DATE |  |  | Date the letter was mailed |
| contact_history.letter_returned_flag | letter_returned_flag | BOOLEAN |  |  | Returned mail |
| contact_history.ivr_path | ivr_path | VARCHAR |  |  | IVR menu path |
| contact_history.ivr_self_serve_payment_flag | ivr_self_serve_payment_flag | BOOLEAN |  |  | Paid in IVR |
| contact_history.chat_session_id | chat_session_id | VARCHAR |  |  | Web/app chat |
| contact_history.chat_message_count | chat_message_count | BIGINT |  |  | Messages in chat |
| contact_history.inbound_reason | inbound_reason | VARCHAR |  |  | why customer contacted bank |
| contact_history.contact_cost_cad | contact_cost_cad | DOUBLE |  |  | Unit cost |
| contact_history.vendor_id | vendor_id | VARCHAR |  |  | Messaging vendor |
| contact_history.qa_selected_flag | qa_selected_flag | BOOLEAN |  |  | Selected for manual QA |
| contact_history.qa_score | qa_score | BIGINT |  |  | Manual QA score 0–100 |
| contact_history.qa_reviewer_id | qa_reviewer_id | VARCHAR |  |  | Reviewer |
| contact_history.system_event_type | system_event_type | VARCHAR |  |  | For system rows: ptp_broken / ptp_kept / payment_received / bucket_change |
| contact_history.ops_incident_id | ops_incident_id | VARCHAR |  |  | Linked operational incident |
| contact_history.src_system | src_system | VARCHAR |  |  | Source |
| contact_history.batch_id | batch_id | VARCHAR |  |  | Batch |
| contact_history.extract_ts | extract_ts | TIMESTAMP |  |  | When the row was extracted |
| contact_history.src_file_name | src_file_name | VARCHAR |  |  | Source file name |
| contact_history.record_hash | record_hash | VARCHAR |  |  | Row hash for change detection |
| contact_history.contact_hour_local | contact_hour_local | BIGINT |  |  | Local hour of contact |
| contact_history.minutes_since_prev_contact | minutes_since_prev_contact | BIGINT |  |  | Minutes since previous attempt in case |
| contact_history.days_since_case_open_at_contact | days_since_case_open_at_contact | BIGINT |  |  | Point-in-time |
| contact_history.dpd_at_contact | dpd_at_contact | BIGINT |  |  | Case DPD at contact time (point-in-time) |
| contact_history.bucket_at_contact | bucket_at_contact | VARCHAR |  |  | Bucket at contact time |
| contact_history.overdue_at_contact | overdue_at_contact | DOUBLE |  |  | Overdue at contact time |
| contact_history.open_ptp_at_contact_flag | open_ptp_at_contact_flag | BOOLEAN |  |  | Open promise existed |
| contact_history.broken_ptp_count_at_contact | broken_ptp_count_at_contact | BIGINT |  |  | Broken promises so far |
| contact_history.rpc_count_prior_30d | rpc_count_prior_30d | BIGINT |  |  | Prior RPCs in 30 days |
| contact_history.answer_rate_prior_30d | answer_rate_prior_30d | DOUBLE |  |  | Share of prior calls answered |
| contact_history.sms_segment_count | sms_segment_count | BIGINT |  |  | SMS segments |
| contact_history.message_language | message_language | VARCHAR |  |  | EN / FR |
| contact_history.email_client | email_client | VARCHAR |  |  | gmail / apple_mail / outlook / other |
| contact_history.device_type | device_type | VARCHAR |  |  | ios / android / web |
| contact_history.link_expiry_ts | link_expiry_ts | TIMESTAMP |  |  | Payment link expiry |
| contact_history.agent_site | agent_site | VARCHAR |  |  | Toronto / Montréal / Halifax / Calgary / Windsor / vendor_offshore |
| contact_history.agent_tenure_band_at_contact | agent_tenure_band_at_contact | VARCHAR |  |  | <6m / 6-24m / 2y+ |
| contact_history.script_id | script_id | VARCHAR |  |  | Call script used |
| contact_history.disclosure_version | disclosure_version | VARCHAR |  |  | Disclosure text version |
| contact_history.recording_retention_until | recording_retention_until | DATE |  |  | Recording retention date |

## promises_to_pay

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| promises_to_pay.ptp_id | ptp_id | VARCHAR | PK |  | Promise key |
| promises_to_pay.case_id | case_id | VARCHAR | FK → collections_cases.case_id |  | Collections case |
| promises_to_pay.crm_customer_id | crm_customer_id | VARCHAR | FK → customers.crm_customer_id |  | Customer ID (CRM) |
| promises_to_pay.account_id | account_id | VARCHAR |  |  | Account promise applies to (null = whole case) |
| promises_to_pay.product | product | VARCHAR |  |  | card / personal_loan / auto_loan / loc / multi |
| promises_to_pay.contact_id | contact_id | VARCHAR | FK → contact_history.contact_id |  | Contact where promise was made |
| promises_to_pay.agent_id | agent_id | VARCHAR | FK → agents.agent_id |  | Agent who took it (null = self-serve) |
| promises_to_pay.ptp_channel | ptp_channel | VARCHAR |  |  | call / ivr / app / web / sms_reply |
| promises_to_pay.ptp_created_ts | ptp_created_ts | TIMESTAMP |  |  | When the promise was made |
| promises_to_pay.ptp_amount | ptp_amount | DOUBLE |  |  | Promised amount |
| promises_to_pay.ptp_due_date | ptp_due_date | DATE |  |  | Promised date |
| promises_to_pay.days_to_due_at_creation | days_to_due_at_creation | BIGINT |  |  | Days between promise and due date |
| promises_to_pay.ptp_type | ptp_type | VARCHAR |  |  | single / instalment_1_of_n |
| promises_to_pay.ptp_sequence_in_case | ptp_sequence_in_case | BIGINT |  |  | Nth promise in case |
| promises_to_pay.prior_broken_ptp_count | prior_broken_ptp_count | BIGINT |  |  | Broken promises before this one |
| promises_to_pay.overdue_at_creation | overdue_at_creation | DOUBLE |  |  | Overdue amount when the promise was made (CAD) |
| promises_to_pay.ptp_to_overdue_ratio | ptp_to_overdue_ratio | DOUBLE |  |  | Promised amount divided by overdue amount |
| promises_to_pay.dpd_at_creation | dpd_at_creation | BIGINT |  |  | Days past due when the promise was made |
| promises_to_pay.payment_method_promised | payment_method_promised | VARCHAR |  |  | online_banking / pad / debit_card / e_transfer / branch |
| promises_to_pay.reminder_scheduled_flag | reminder_scheduled_flag | BOOLEAN |  |  | Reminder SMS/email scheduled before due |
| promises_to_pay.grace_days | grace_days | BIGINT |  |  | Days after due before 'broken' |
| promises_to_pay.ptp_status | ptp_status | VARCHAR |  |  | open / kept / partially_kept / broken / cancelled |
| promises_to_pay.status_ts | status_ts | TIMESTAMP |  |  | When the status last changed |
| promises_to_pay.amount_paid_against | amount_paid_against | DOUBLE |  |  | Paid towards promise by status date |
| promises_to_pay.paid_date | paid_date | DATE |  |  | Date the promised payment was received |
| promises_to_pay.broken_reason_agent_coded | broken_reason_agent_coded | VARCHAR |  |  | forgot / no_funds / dispute / unreachable / other |
| promises_to_pay.customer_stated_income_date | customer_stated_income_date | DATE |  |  | 'I get paid on…' captured by agent |
| promises_to_pay.src_system | src_system | VARCHAR |  |  | Source system |
| promises_to_pay.batch_id | batch_id | VARCHAR |  |  | Load batch ID |

## agent_notes

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| agent_notes.note_id | note_id | VARCHAR | PK |  | Note key |
| agent_notes.contact_id | contact_id | VARCHAR | FK → contact_history.contact_id |  | Contact it belongs to |
| agent_notes.case_id | case_id | VARCHAR | FK → collections_cases.case_id |  | Case |
| agent_notes.crm_customer_id | crm_customer_id | VARCHAR | FK → customers.crm_customer_id |  | Customer |
| agent_notes.account_id | account_id | VARCHAR |  |  | Account |
| agent_notes.agent_id | agent_id | VARCHAR | FK → agents.agent_id |  | Author |
| agent_notes.note_ts | note_ts | TIMESTAMP |  |  | Created (local) |
| agent_notes.note_ts_utc | note_ts_utc | TIMESTAMP |  |  | Created (UTC) |
| agent_notes.note_type | note_type | VARCHAR |  |  | Type |
| agent_notes.note_source | note_source | VARCHAR |  |  | typed / template / dictated / auto_system |
| agent_notes.template_id | template_id | VARCHAR |  |  | Template if used |
| agent_notes.note_text | note_text | VARCHAR |  | Direct PII | Full note text |
| agent_notes.note_language | note_language | VARCHAR |  |  | EN / FR / mixed |
| agent_notes.note_length_chars | note_length_chars | BIGINT |  |  | Length |
| agent_notes.word_count | word_count | BIGINT |  |  | Words |
| agent_notes.abbreviation_count | abbreviation_count | BIGINT |  |  | Abbreviations |
| agent_notes.contains_amount_flag | contains_amount_flag | BOOLEAN |  |  | Any $ figure |
| agent_notes.contains_date_flag | contains_date_flag | BOOLEAN |  |  | Any date |
| agent_notes.edited_flag | edited_flag | BOOLEAN |  |  | Edited after save |
| agent_notes.edit_count | edit_count | BIGINT |  |  | Times the note was edited |
| agent_notes.last_edited_ts | last_edited_ts | TIMESTAMP |  |  | When the note was last edited |
| agent_notes.redaction_status | redaction_status | VARCHAR |  |  | none / auto_redacted / needs_review |
| agent_notes.retention_until | retention_until | DATE |  |  | Date the note may be deleted under retention policy |
| agent_notes.src_system | src_system | VARCHAR |  |  | Source system |
| agent_notes.batch_id | batch_id | VARCHAR |  |  | Load batch ID |
| agent_notes.file_path | file_path | VARCHAR |  |  | Text file path |

## call_transcripts

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| call_transcripts.transcript_id | transcript_id | VARCHAR | PK |  | Transcript key |
| call_transcripts.contact_id | contact_id | VARCHAR | FK → contact_history.contact_id |  | Call event |
| call_transcripts.call_recording_id | call_recording_id | VARCHAR |  |  | Recording |
| call_transcripts.voice_sample_id | voice_sample_id | VARCHAR | FK → voice_samples.voice_sample_id |  | WAV (if generated) |
| call_transcripts.case_id | case_id | VARCHAR | FK → collections_cases.case_id |  | Collections case |
| call_transcripts.crm_customer_id | crm_customer_id | VARCHAR | FK → customers.crm_customer_id |  | Customer ID (CRM) |
| call_transcripts.agent_id | agent_id | VARCHAR | FK → agents.agent_id |  | Agent on the call |
| call_transcripts.call_start_ts | call_start_ts | TIMESTAMP |  |  | Local start |
| call_transcripts.call_end_ts | call_end_ts | TIMESTAMP |  |  | Local end |
| call_transcripts.duration_sec | duration_sec | BIGINT |  |  | Duration |
| call_transcripts.direction | direction | VARCHAR |  |  | outbound / inbound |
| call_transcripts.language | language | VARCHAR |  |  | en-CA / fr-CA |
| call_transcripts.code_switch_flag | code_switch_flag | BOOLEAN |  |  | Language switches mid-call |
| call_transcripts.asr_engine | asr_engine | VARCHAR |  |  | ASR engine |
| call_transcripts.asr_model_version | asr_model_version | VARCHAR |  |  | Speech-to-text model version |
| call_transcripts.asr_confidence_avg | asr_confidence_avg | DOUBLE |  |  | Mean word confidence |
| call_transcripts.wer_estimate | wer_estimate | DOUBLE |  |  | Estimated word error rate |
| call_transcripts.diarization_confidence | diarization_confidence | DOUBLE |  |  | Confidence in speaker separation (0 to 1) |
| call_transcripts.speaker_count | speaker_count | BIGINT |  |  | Number of speakers detected |
| call_transcripts.customer_talk_ratio | customer_talk_ratio | DOUBLE |  |  | Share of call time the customer spoke |
| call_transcripts.agent_talk_ratio | agent_talk_ratio | DOUBLE |  |  | Share of call time the agent spoke |
| call_transcripts.silence_ratio | silence_ratio | DOUBLE |  |  | Share of call time with silence |
| call_transcripts.overtalk_count | overtalk_count | BIGINT |  |  | Times both speakers talked at once |
| call_transcripts.hold_count | hold_count | BIGINT |  |  | Times the customer was put on hold |
| call_transcripts.pci_redaction_applied | pci_redaction_applied | BOOLEAN |  |  | Card numbers/CVV redacted ('[PCI]') |
| call_transcripts.pii_redaction_applied | pii_redaction_applied | BOOLEAN |  |  | DOB/national ID redacted |
| call_transcripts.src_system | src_system | VARCHAR |  |  | Source system |
| call_transcripts.batch_id | batch_id | VARCHAR |  |  | Load batch ID |
| call_transcripts.file_path | file_path | VARCHAR |  |  | Path to the transcript JSON file |
| call_transcripts.turn_count | turn_count | int |  |  | Number of speaking turns |
| call_transcripts.turns | turns | array<object> |  | Direct PII | Ordered turns |
| call_transcripts.turn.turn_index | turn.turn_index | int |  |  | Turn number |
| call_transcripts.turn.speaker | turn.speaker | enum |  |  | agent / customer / third_party / ivr |
| call_transcripts.turn.start_sec | turn.start_sec | decimal(7,2) |  |  | Offset |
| call_transcripts.turn.end_sec | turn.end_sec | decimal(7,2) |  |  | Turn end time (seconds from call start) |
| call_transcripts.turn.text | turn.text | string |  | Direct PII | Recognised text |
| call_transcripts.turn.asr_confidence | turn.asr_confidence | decimal(4,3) |  |  | Speech-to-text confidence for the turn (0 to 1) |
| call_transcripts.turn.sentiment_score | turn.sentiment_score | decimal(4,3) |  |  | Vendor sentiment −1..1 |
| call_transcripts.turn.redacted_spans | turn.redacted_spans | array<object> |  |  | Redaction offsets |

## voice_samples

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| voice_samples.voice_sample_id | voice_sample_id | VARCHAR | PK |  | Sample key |
| voice_samples.transcript_id | transcript_id | VARCHAR | FK → call_transcripts.transcript_id |  | Source transcript (the reference text) |
| voice_samples.contact_id | contact_id | VARCHAR | FK → contact_history.contact_id |  | Call event |
| voice_samples.file_path | file_path | VARCHAR |  |  | Path |
| voice_samples.file_size_bytes | file_size_bytes | BIGINT |  |  | Audio file size in bytes |
| voice_samples.checksum_sha256 | checksum_sha256 | VARCHAR |  |  | SHA-256 checksum of the audio file |
| voice_samples.audio_format | audio_format | VARCHAR |  |  | WAV PCM |
| voice_samples.original_codec | original_codec | VARCHAR |  |  | Telephony codec simulated |
| voice_samples.sample_rate_hz | sample_rate_hz | BIGINT |  |  | 8000 (telephony) or 16000 |
| voice_samples.bit_depth | bit_depth | BIGINT |  |  | 16 |
| voice_samples.channels | channels | BIGINT |  |  | 1 = mixed, 2 = agent/customer split |
| voice_samples.channel_map | channel_map | VARCHAR |  |  | Which channel is whom |
| voice_samples.duration_sec | duration_sec | DOUBLE |  |  | Recording length in seconds |
| voice_samples.language | language | VARCHAR |  |  | en-CA / fr-CA |
| voice_samples.synthetic_voice_flag | synthetic_voice_flag | BOOLEAN |  |  | Always true |
| voice_samples.agent_voice_id | agent_voice_id | VARCHAR |  |  | Synthetic agent voice |
| voice_samples.customer_voice_id | customer_voice_id | VARCHAR |  |  | Synthetic customer voice |
| voice_samples.customer_accent_region | customer_accent_region | VARCHAR |  | Protected attribute | Accent style |
| voice_samples.agent_accent_region | agent_accent_region | VARCHAR |  |  | Regional accent of the agent voice |
| voice_samples.speaking_rate_wpm_customer | speaking_rate_wpm_customer | BIGINT |  |  | Customer speaking rate (words per minute) |
| voice_samples.speaking_rate_wpm_agent | speaking_rate_wpm_agent | BIGINT |  |  | Agent speaking rate (words per minute) |
| voice_samples.background_noise_type | background_noise_type | VARCHAR |  |  | none / car / factory / street / kitchen / kids / tv |
| voice_samples.snr_db | snr_db | DOUBLE |  |  | Signal-to-noise |
| voice_samples.packet_loss_pct | packet_loss_pct | DOUBLE |  |  | Simulated VoIP loss |
| voice_samples.clipping_pct | clipping_pct | DOUBLE |  |  | Clipped samples |
| voice_samples.dead_air_sec | dead_air_sec | DOUBLE |  |  | Silence total |
| voice_samples.hold_music_sec | hold_music_sec | DOUBLE |  |  | Seconds of hold music |
| voice_samples.customer_pitch_mean_hz | customer_pitch_mean_hz | DOUBLE |  |  | Acoustic feature |
| voice_samples.customer_pitch_std_hz | customer_pitch_std_hz | DOUBLE |  |  | Variation in customer pitch (Hz) |
| voice_samples.customer_energy_mean_db | customer_energy_mean_db | DOUBLE |  |  | Average customer voice energy (dB) |
| voice_samples.customer_pause_count | customer_pause_count | BIGINT |  |  | Pauses >1s |
| voice_samples.customer_filler_rate | customer_filler_rate | DOUBLE |  |  | 'um/uh/euh' per word |
| voice_samples.watermark_flag | watermark_flag | BOOLEAN |  |  | Audio watermarked as synthetic |
| voice_samples.consent_basis | consent_basis | VARCHAR |  |  | Why this audio is allowed |

## external

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| external.bureau_request_id | bureau_request_id | VARCHAR | PK |  | Request key |
| external.bureau_name | bureau_name | VARCHAR |  |  | Synthetic bureau |
| external.pull_date | pull_date | DATE |  |  | Pull date |
| external.pull_type | pull_type | VARCHAR |  |  | account_review (soft) / application (hard) |
| external.bank_subject_ref | bank_subject_ref | VARCHAR | FK (source customer key) |  | Reference the bank sent to bureau |
| external.bureau_file_number | bureau_file_number | VARCHAR |  |  | Bureau's own consumer file number |
| external.hit_status | hit_status | VARCHAR |  |  | hit / no_hit / thin_file |
| external.subject_name_reported | subject_name_reported | VARCHAR |  | Direct PII | Name on bureau file |
| external.subject_dob_reported | subject_dob_reported | DATE |  | Direct PII | Date of birth reported by the bureau |
| external.subject_address_reported | subject_address_reported | VARCHAR |  | Direct PII | Current address on file |
| external.address_mismatch_flag | address_mismatch_flag | BOOLEAN |  |  | Bureau address ≠ bank address |
| external.risk_score | risk_score | BIGINT |  |  | Bureau risk score 300–900 |
| external.risk_score_model | risk_score_model | VARCHAR |  |  | Score model id |
| external.risk_score_prev_3m | risk_score_prev_3m | BIGINT |  |  | Score 3 pulls ago |
| external.risk_score_delta_90d | risk_score_delta_90d | BIGINT |  |  | Change over 90 days |
| external.score_reason_code_1 | score_reason_code_1 | VARCHAR |  |  | Top adverse reason |
| external.score_reason_code_2 | score_reason_code_2 | VARCHAR |  |  | Second bureau score reason code |
| external.score_reason_code_3 | score_reason_code_3 | VARCHAR |  |  | Third bureau score reason code |
| external.score_reason_code_4 | score_reason_code_4 | VARCHAR |  |  | Fourth bureau score reason code |
| external.bankruptcy_score | bankruptcy_score | BIGINT |  |  | Bankruptcy-risk score 1–999 |
| external.file_since_date | file_since_date | DATE |  |  | Credit file established |
| external.months_since_oldest_trade | months_since_oldest_trade | BIGINT |  |  | Months since the oldest credit account opened |
| external.months_since_newest_trade | months_since_newest_trade | BIGINT |  |  | Months since the newest credit account opened |
| external.fraud_alert_flag | fraud_alert_flag | BOOLEAN |  |  | Fraud alert on file |
| external.file_freeze_flag | file_freeze_flag | BOOLEAN |  |  | Security freeze (QC Law 25 / consumer request) |
| external.deceased_indicator | deceased_indicator | BOOLEAN |  |  | Bureau reports the subject as deceased |
| external.consumer_statement_flag | consumer_statement_flag | BOOLEAN |  |  | Consumer statement on file |
| external.bankruptcy_on_file_flag | bankruptcy_on_file_flag | BOOLEAN |  |  | Public record: bankruptcy |
| external.consumer_proposal_on_file_flag | consumer_proposal_on_file_flag | BOOLEAN |  |  | Public record: consumer proposal |
| external.public_record_date | public_record_date | DATE |  |  | Date of the latest public record (e.g. insolvency) |
| external.judgment_count | judgment_count | BIGINT |  |  | Legal items / judgments |
| external.collection_items_count | collection_items_count | BIGINT |  |  | Third-party collection items |
| external.collection_items_balance | collection_items_balance | DOUBLE |  |  | Balance of accounts in collections at other lenders (CAD) |
| external.registered_items_count | registered_items_count | BIGINT |  |  | Secured-loan registrations |
| external.inquiries_hard_3m | inquiries_hard_3m | BIGINT |  |  | Hard inquiries 3m |
| external.inquiries_hard_6m | inquiries_hard_6m | BIGINT |  |  | Hard credit inquiries in the last 6 months |
| external.inquiries_hard_12m | inquiries_hard_12m | BIGINT |  |  | Hard credit inquiries in the last 12 months |
| external.inquiries_soft_12m | inquiries_soft_12m | BIGINT |  |  | Soft credit inquiries in the last 12 months |
| external.months_since_last_inquiry | months_since_last_inquiry | BIGINT |  |  | Months since the last credit inquiry |
| external.total_monthly_obligations | total_monthly_obligations | DOUBLE |  |  | Estimated monthly payments across all lenders |
| external.total_balance_all_trades | total_balance_all_trades | DOUBLE |  |  | Total balance across all credit accounts (CAD) |
| external.total_limit_revolving | total_limit_revolving | DOUBLE |  |  | Total limit on revolving accounts (CAD) |
| external.total_balance_revolving | total_balance_revolving | DOUBLE |  |  | Total balance on revolving accounts (CAD) |
| external.revolving_utilisation | revolving_utilisation | DOUBLE |  |  | Revolving balance divided by revolving limit |
| external.off_us_revolving_balance | off_us_revolving_balance | DOUBLE |  |  | Revolving balances at OTHER lenders |
| external.off_us_delinquent_trades | off_us_delinquent_trades | BIGINT |  |  | Delinquent trades at other lenders |
| external.mortgage_trades_count | mortgage_trades_count | BIGINT |  |  | Number of mortgage accounts |
| external.mortgage_balance_total | mortgage_balance_total | DOUBLE |  |  | Total mortgage balance (CAD) |
| external.heloc_trades_count | heloc_trades_count | BIGINT |  |  | Number of home equity lines of credit |
| external.high_cost_lender_trades_count | high_cost_lender_trades_count | BIGINT |  |  | Payday / high-cost instalment lenders |
| external.bnpl_trades_count | bnpl_trades_count | BIGINT |  |  | Buy-now-pay-later trades reported |
| external.telecom_trades_delinquent | telecom_trades_delinquent | BIGINT |  |  | Delinquent telecom/utility accounts |
| external.new_trades_6m | new_trades_6m | BIGINT |  |  | Credit accounts opened in the last 6 months |
| external.closed_trades_12m | closed_trades_12m | BIGINT |  |  | Credit accounts closed in the last 12 months |
| external.revolving_trades_open | revolving_trades_open | BIGINT |  |  | Open revolving trades |
| external.revolving_worst_rating_current | revolving_worst_rating_current | VARCHAR |  |  | Worst current R-rating (R1 = paid as agreed … R9 = bad debt/write-off) |
| external.revolving_worst_rating_24m | revolving_worst_rating_24m | VARCHAR |  |  | Worst R-rating in 24 months |
| external.revolving_count_r2_12m | revolving_count_r2_12m | BIGINT |  |  | Times any revolving trade rated R2 in last 12 months |
| external.revolving_count_r2_24m | revolving_count_r2_24m | BIGINT |  |  | Times any revolving trade rated R2 in last 24 months |
| external.revolving_count_r3_12m | revolving_count_r3_12m | BIGINT |  |  | Times any revolving trade rated R3 in last 12 months |
| external.revolving_count_r3_24m | revolving_count_r3_24m | BIGINT |  |  | Times any revolving trade rated R3 in last 24 months |
| external.revolving_count_r4_12m | revolving_count_r4_12m | BIGINT |  |  | Times any revolving trade rated R4 in last 12 months |
| external.revolving_count_r4_24m | revolving_count_r4_24m | BIGINT |  |  | Times any revolving trade rated R4 in last 24 months |
| external.revolving_count_r5_12m | revolving_count_r5_12m | BIGINT |  |  | Times any revolving trade rated R5 in last 12 months |
| external.revolving_count_r5_24m | revolving_count_r5_24m | BIGINT |  |  | Times any revolving trade rated R5 in last 24 months |
| external.revolving_count_r9_12m | revolving_count_r9_12m | BIGINT |  |  | Times any revolving trade rated R9 in last 12 months |
| external.revolving_count_r9_24m | revolving_count_r9_24m | BIGINT |  |  | Times any revolving trade rated R9 in last 24 months |
| external.revolving_balance_total | revolving_balance_total | DOUBLE |  |  | Total revolving balance |
| external.revolving_past_due_total | revolving_past_due_total | DOUBLE |  |  | Past-due on revolving trades |
| external.instalment_trades_open | instalment_trades_open | BIGINT |  |  | Open instalment trades |
| external.instalment_worst_rating_current | instalment_worst_rating_current | VARCHAR |  |  | Worst current I-rating (I1 = paid as agreed … I9 = bad debt/write-off) |
| external.instalment_worst_rating_24m | instalment_worst_rating_24m | VARCHAR |  |  | Worst I-rating in 24 months |
| external.instalment_count_i2_12m | instalment_count_i2_12m | BIGINT |  |  | Times any instalment trade rated I2 in last 12 months |
| external.instalment_count_i2_24m | instalment_count_i2_24m | BIGINT |  |  | Times any instalment trade rated I2 in last 24 months |
| external.instalment_count_i3_12m | instalment_count_i3_12m | BIGINT |  |  | Times any instalment trade rated I3 in last 12 months |
| external.instalment_count_i3_24m | instalment_count_i3_24m | BIGINT |  |  | Times any instalment trade rated I3 in last 24 months |
| external.instalment_count_i4_12m | instalment_count_i4_12m | BIGINT |  |  | Times any instalment trade rated I4 in last 12 months |
| external.instalment_count_i4_24m | instalment_count_i4_24m | BIGINT |  |  | Times any instalment trade rated I4 in last 24 months |
| external.instalment_count_i5_12m | instalment_count_i5_12m | BIGINT |  |  | Times any instalment trade rated I5 in last 12 months |
| external.instalment_count_i5_24m | instalment_count_i5_24m | BIGINT |  |  | Times any instalment trade rated I5 in last 24 months |
| external.instalment_count_i9_12m | instalment_count_i9_12m | BIGINT |  |  | Times any instalment trade rated I9 in last 12 months |
| external.instalment_count_i9_24m | instalment_count_i9_24m | BIGINT |  |  | Times any instalment trade rated I9 in last 24 months |
| external.instalment_balance_total | instalment_balance_total | DOUBLE |  |  | Total instalment balance |
| external.instalment_past_due_total | instalment_past_due_total | DOUBLE |  |  | Past-due on instalment trades |
| external.open_trades_open | open_trades_open | BIGINT |  |  | Open open trades |
| external.open_worst_rating_current | open_worst_rating_current | VARCHAR |  |  | Worst current O-rating (O1 = paid as agreed … O9 = bad debt/write-off) |
| external.open_worst_rating_24m | open_worst_rating_24m | VARCHAR |  |  | Worst O-rating in 24 months |
| external.open_count_o2_12m | open_count_o2_12m | BIGINT |  |  | Times any open trade rated O2 in last 12 months |
| external.open_count_o2_24m | open_count_o2_24m | BIGINT |  |  | Times any open trade rated O2 in last 24 months |
| external.open_count_o3_12m | open_count_o3_12m | BIGINT |  |  | Times any open trade rated O3 in last 12 months |
| external.open_count_o3_24m | open_count_o3_24m | BIGINT |  |  | Times any open trade rated O3 in last 24 months |
| external.open_count_o4_12m | open_count_o4_12m | BIGINT |  |  | Times any open trade rated O4 in last 12 months |
| external.open_count_o4_24m | open_count_o4_24m | BIGINT |  |  | Times any open trade rated O4 in last 24 months |
| external.open_count_o5_12m | open_count_o5_12m | BIGINT |  |  | Times any open trade rated O5 in last 12 months |
| external.open_count_o5_24m | open_count_o5_24m | BIGINT |  |  | Times any open trade rated O5 in last 24 months |
| external.open_count_o9_12m | open_count_o9_12m | BIGINT |  |  | Times any open trade rated O9 in last 12 months |
| external.open_count_o9_24m | open_count_o9_24m | BIGINT |  |  | Times any open trade rated O9 in last 24 months |
| external.open_balance_total | open_balance_total | DOUBLE |  |  | Total open balance |
| external.open_past_due_total | open_past_due_total | DOUBLE |  |  | Past-due on open trades |
| external.src_system | src_system | VARCHAR |  |  | Source system |
| external.batch_id | batch_id | VARCHAR |  |  | Load batch ID |
| external.file_received_ts | file_received_ts | TIMESTAMP |  |  | When the bureau file was received |
| external.src_file_name | src_file_name | VARCHAR |  |  | Source file name |
| external.record_hash | record_hash | VARCHAR |  |  | Row hash for change detection |
| external.risk_score_m01 | risk_score_m01 | BIGINT |  |  | Risk score at pull -1 (trended) |
| external.risk_score_m02 | risk_score_m02 | BIGINT |  |  | Risk score at pull -2 (trended) |
| external.risk_score_m03 | risk_score_m03 | BIGINT |  |  | Risk score at pull -3 (trended) |
| external.risk_score_m04 | risk_score_m04 | BIGINT |  |  | Risk score at pull -4 (trended) |
| external.risk_score_m05 | risk_score_m05 | BIGINT |  |  | Risk score at pull -5 (trended) |
| external.risk_score_m06 | risk_score_m06 | BIGINT |  |  | Risk score at pull -6 (trended) |
| external.risk_score_m07 | risk_score_m07 | BIGINT |  |  | Risk score at pull -7 (trended) |
| external.risk_score_m08 | risk_score_m08 | BIGINT |  |  | Risk score at pull -8 (trended) |
| external.risk_score_m09 | risk_score_m09 | BIGINT |  |  | Risk score at pull -9 (trended) |
| external.risk_score_m10 | risk_score_m10 | BIGINT |  |  | Risk score at pull -10 (trended) |
| external.risk_score_m11 | risk_score_m11 | BIGINT |  |  | Risk score at pull -11 (trended) |
| external.risk_score_m12 | risk_score_m12 | BIGINT |  |  | Risk score at pull -12 (trended) |
| external.months_since_last_delinquency_any | months_since_last_delinquency_any | BIGINT |  |  | Months since any trade 30+ DPD |
| external.avg_age_of_trades_months | avg_age_of_trades_months | BIGINT |  |  | Average trade age |
| external.highest_revolving_limit | highest_revolving_limit | DOUBLE |  |  | Highest limit on any revolving account (CAD) |
| external.revolving_util_trend_6m | revolving_util_trend_6m | DOUBLE |  |  | Change in revolving utilisation over 6 pulls |
| external.balance_growth_6m_pct | balance_growth_6m_pct | DOUBLE |  |  | Total balance growth 6m |
| external.payment_to_balance_ratio_3m | payment_to_balance_ratio_3m | DOUBLE |  |  | Trended: payments / balances |

## loan_instalments

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| loan_instalments.loan_id | loan_id | VARCHAR | PK |  | Loan account |
| loan_instalments.instalment_no | instalment_no | BIGINT | PK |  | Sequence |
| loan_instalments.due_date | due_date | DATE |  |  | Scheduled due date |
| loan_instalments.due_amount | due_amount | DOUBLE |  |  | Scheduled amount |
| loan_instalments.principal_component | principal_component | DOUBLE |  |  | Principal part of the instalment (CAD) |
| loan_instalments.interest_component | interest_component | DOUBLE |  |  | Interest part of the instalment (CAD) |
| loan_instalments.fee_component | fee_component | DOUBLE |  |  | Fee part of the instalment (CAD) |
| loan_instalments.paid_amount | paid_amount | DOUBLE |  |  | Paid against this instalment |
| loan_instalments.paid_date | paid_date | DATE |  |  | Date fully paid |
| loan_instalments.days_late_when_paid | days_late_when_paid | BIGINT |  |  | Days late when the instalment was paid |
| loan_instalments.instalment_status | instalment_status | VARCHAR |  |  | future / paid_on_time / paid_late / partially_paid / unpaid / waived |
| loan_instalments.pad_attempt_date | pad_attempt_date | DATE |  |  | PAD draw attempt |
| loan_instalments.pad_result | pad_result | VARCHAR |  |  | success / nsf / stopped / account_closed |
| loan_instalments.pad_retry_date | pad_retry_date | DATE |  |  | Retry attempt |
| loan_instalments.schedule_version | schedule_version | BIGINT |  |  | Schedule version (changes on restructure) |
| loan_instalments.restructured_flag | restructured_flag | BOOLEAN |  |  | Instalment from a restructured schedule |
| loan_instalments.deferred_flag | deferred_flag | BOOLEAN |  |  | Deferred instalment |
| loan_instalments.batch_id | batch_id | VARCHAR |  |  | Load batch ID |

## transactions

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| transactions.txn_id | txn_id | VARCHAR | PK |  | Transaction ID |
| transactions.account_id | account_id | VARCHAR |  |  | Account posted to |
| transactions.account_type | account_type | VARCHAR |  |  | deposit / card / loan |
| transactions.posting_date | posting_date | DATE |  |  | Date the transaction posted |
| transactions.value_date | value_date | DATE |  |  | Date the funds took effect |
| transactions.txn_ts | txn_ts | TIMESTAMP |  |  | Transaction timestamp |
| transactions.amount | amount | DOUBLE |  |  | Signed amount (credit +) |
| transactions.currency | currency | VARCHAR |  |  | CAD / USD |
| transactions.direction | direction | VARCHAR |  |  | credit / debit |
| transactions.txn_type | txn_type | VARCHAR |  |  | payroll / government_benefit / e_transfer / bill_payment / pad / pos_debit / atm / card_payment / loan_payment / fee / interest / nsf_return / reversal |
| transactions.channel | channel | VARCHAR |  |  | direct_deposit / interac / online / app / branch / atm / pos |
| transactions.raw_description | raw_description | VARCHAR |  | Quasi-identifier | Raw ledger descriptor |
| transactions.counterparty_name_clean | counterparty_name_clean | VARCHAR |  |  | Cleaned counterparty |
| transactions.category | category | VARCHAR |  |  | income / benefits / housing / utilities / groceries / transport / debt_payment / high_cost_lender / cash / transfer / discretionary / fees |
| transactions.benefit_type | benefit_type | VARCHAR |  |  | ei / cpp / oas / ccb / gst_hst_credit / provincial |
| transactions.is_payroll_flag | is_payroll_flag | BOOLEAN |  |  | Transaction is a payroll deposit |
| transactions.payroll_employer_key | payroll_employer_key | VARCHAR |  |  | Stable employer key |
| transactions.target_account_id | target_account_id | VARCHAR |  |  | For payments: card/loan paid |
| transactions.ptp_id_matched | ptp_id_matched | VARCHAR | FK → promises_to_pay.ptp_id |  | Promise this payment satisfied (platform match) |
| transactions.reversal_of_txn_id | reversal_of_txn_id | VARCHAR |  |  | Transaction this one reverses |
| transactions.returned_flag | returned_flag | BOOLEAN |  |  | NSF / returned |
| transactions.return_reason | return_reason | VARCHAR |  |  | nsf / account_closed / stopped |
| transactions.balance_after | balance_after | DOUBLE |  |  | Running balance (deposit only) |
| transactions.batch_id | batch_id | VARCHAR |  |  | Load batch ID |

## card_statements

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| card_statements.card_account_id | card_account_id | VARCHAR | PK |  | Card account |
| card_statements.statement_date | statement_date | DATE | PK |  | Statement (cycle close) date |
| card_statements.cycle_no | cycle_no | BIGINT |  |  | Cycle sequence since open |
| card_statements.cycle_start_date | cycle_start_date | DATE |  |  | Statement cycle start date |
| card_statements.due_date | due_date | DATE |  |  | Payment due date (statement + 21 days minimum) |
| card_statements.opening_balance | opening_balance | DOUBLE |  |  | Balance at cycle start (CAD) |
| card_statements.purchases_amount | purchases_amount | DOUBLE |  |  | Purchases in the cycle (CAD) |
| card_statements.cash_advances_amount | cash_advances_amount | DOUBLE |  |  | Cash advances in the cycle (CAD) |
| card_statements.payments_amount | payments_amount | DOUBLE |  |  | Payments credited in cycle |
| card_statements.interest_amount | interest_amount | DOUBLE |  |  | Interest charged in the cycle (CAD) |
| card_statements.fees_amount | fees_amount | DOUBLE |  |  | Fees charged in the cycle (CAD) |
| card_statements.fees_reversed_amount | fees_reversed_amount | DOUBLE |  |  | Fees reversed in the cycle (CAD) |
| card_statements.closing_balance | closing_balance | DOUBLE |  |  | Balance at statement date (CAD) |
| card_statements.credit_limit_at_statement | credit_limit_at_statement | DOUBLE |  |  | Credit limit at statement date (CAD) |
| card_statements.minimum_due | minimum_due | DOUBLE |  |  | Minimum payment for this statement |
| card_statements.past_due_included | past_due_included | DOUBLE |  |  | Past-due amount rolled into minimum |
| card_statements.amount_paid_by_due | amount_paid_by_due | DOUBLE |  |  | Paid between statement and due date |
| card_statements.min_paid_flag | min_paid_flag | BOOLEAN |  |  | Minimum met by due date |
| card_statements.paid_in_full_flag | paid_in_full_flag | BOOLEAN |  |  | Previous balance paid in full |
| card_statements.first_payment_after_due_date | first_payment_after_due_date | DATE |  |  | Date of the first payment after the due date |
| card_statements.days_late | days_late | BIGINT |  |  | Days from due date to minimum being met (null if not yet met) |
| card_statements.cycles_delinquent_at_statement | cycles_delinquent_at_statement | BIGINT |  |  | Consecutive cycles delinquent at statement (not days) |
| card_statements.dpd_at_statement | dpd_at_statement | BIGINT |  |  | Days past due at statement date |
| card_statements.estatement_flag | estatement_flag | BOOLEAN |  |  | Customer receives e-statements |
| card_statements.batch_id | batch_id | VARCHAR |  |  | Load batch ID |

## account_monthly_snapshot

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| account_monthly_snapshot.account_id | account_id | VARCHAR | PK (with month_end_date) |  | The account this row belongs to (card, loan, mortgage, LOC or deposit). |
| account_monthly_snapshot.crm_customer_id | crm_customer_id | VARCHAR | FK |  | Customer ID. |
| account_monthly_snapshot.month_end_date | month_end_date | VARCHAR | PK |  | Month-end date of this snapshot. |
| account_monthly_snapshot.product_type | product_type | VARCHAR |  |  | Product line. |
| account_monthly_snapshot.account_status | account_status | VARCHAR |  |  | Status at month end. |
| account_monthly_snapshot.balance | balance | DOUBLE |  |  | Balance owed (credit) or held (deposit) at month end. |
| account_monthly_snapshot.limit_or_original_amount | limit_or_original_amount | DOUBLE |  |  | Credit limit (revolving) or original amount (instalment). |
| account_monthly_snapshot.minimum_due | minimum_due | DOUBLE |  |  | Minimum payment or scheduled instalment due this month. |
| account_monthly_snapshot.payment_made | payment_made | DOUBLE |  |  | Payments received this month. |
| account_monthly_snapshot.dpd | dpd | BIGINT |  |  | Days past due at month end. |
| account_monthly_snapshot.dpd_bucket | dpd_bucket | VARCHAR |  |  | Lateness bucket at month end. |
| account_monthly_snapshot.overlimit_flag | overlimit_flag | BOOLEAN |  |  | Yes/No: over the credit limit at month end. |
| account_monthly_snapshot.write_off_flag | write_off_flag | BOOLEAN |  |  | Yes/No: written off in or before this month. |
| account_monthly_snapshot.salary_credit_amount | salary_credit_amount | DOUBLE |  |  | Salary credited this month (deposit rows only). |
| account_monthly_snapshot.batch_id | batch_id | VARCHAR |  |  | Load batch. |

## bureau_history

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| bureau_history.bank_subject_ref | bank_subject_ref | VARCHAR | PK (with pull_date) |  | Bank CIF used with the bureau. |
| bureau_history.pull_date | pull_date | DATE | PK |  | Date of the semi-annual pull. |
| bureau_history.hit_status | hit_status | VARCHAR |  |  | hit / no_hit / thin_file. |
| bureau_history.risk_score | risk_score | BIGINT |  |  | Bureau score 300-850. |
| bureau_history.risk_score_model | risk_score_model | VARCHAR |  |  | Scoring model version. |
| bureau_history.revolving_utilisation | revolving_utilisation | DOUBLE |  |  | Utilisation across all revolving trades. |
| bureau_history.delinquent_trades_count | delinquent_trades_count | BIGINT |  |  | Trades 30+ days late at pull. |
| bureau_history.inquiries_hard_6m | inquiries_hard_6m | BIGINT |  |  | Hard inquiries in prior 6 months. |
| bureau_history.stale_score_flag | stale_score_flag | BOOLEAN |  |  | Yes/No: bureau returned a score older than 12 months. |

## salary_credit_history

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| salary_credit_history.deposit_account_id | deposit_account_id | VARCHAR | PK (with credit_month) |  | Deposit account receiving the credit. |
| salary_credit_history.crm_customer_id | crm_customer_id | VARCHAR | FK |  | Customer ID. |
| salary_credit_history.credit_month | credit_month | VARCHAR | PK |  | Month (YYYY-MM). |
| salary_credit_history.account_type | account_type | VARCHAR |  |  | chequing or savings. |
| salary_credit_history.employer_flag | employer_flag | VARCHAR |  |  | Y if the credit comes from an employer payroll, N for other income (EI, CPP, transfers). |
| salary_credit_history.credit_count | credit_count | BIGINT |  |  | Number of salary credits in the month. |
| salary_credit_history.credit_amount_total | credit_amount_total | DOUBLE |  |  | Total salary credited in the month. |
| salary_credit_history.first_credit_date | first_credit_date | DATE |  |  | Date of the first salary credit in the month. |
| salary_credit_history.last_credit_date | last_credit_date | DATE |  |  | Date of the last salary credit in the month. |
| salary_credit_history.gap_flag | gap_flag | BOOLEAN |  |  | Yes/No: no salary credit this month. |

## model_scores

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| model_scores.score_id | score_id | VARCHAR | PK |  | Score ID |
| model_scores.score_date | score_date | DATE |  |  | Business date scored |
| model_scores.score_ts | score_ts | TIMESTAMP |  |  | Scored at |
| model_scores.model_name | model_name | VARCHAR |  |  | Model |
| model_scores.model_version | model_version | VARCHAR |  |  | Model version |
| model_scores.entity_type | entity_type | VARCHAR |  |  | customer / case / ptp / account / customer_hour_slot / customer_channel |
| model_scores.entity_id | entity_id | VARCHAR |  |  | Scored entity |
| model_scores.crm_customer_id | crm_customer_id | VARCHAR | FK → customers.crm_customer_id |  | Customer ID (CRM) |
| model_scores.case_id | case_id | VARCHAR | FK → collections_cases.case_id |  | Collections case |
| model_scores.ptp_id | ptp_id | VARCHAR | FK → promises_to_pay.ptp_id |  | For ptp_break |
| model_scores.score | score | DOUBLE |  |  | Probability or score |
| model_scores.score_band | score_band | VARCHAR |  |  | low / medium / high / very_high |
| model_scores.risk_grade | risk_grade | BIGINT |  |  | 1–10 |
| model_scores.predicted_value | predicted_value | DOUBLE |  |  | For regression models (expected_recovery) |
| model_scores.slot_label | slot_label | VARCHAR |  |  | For time / channel models |
| model_scores.slot_rank | slot_rank | BIGINT |  |  | Rank of slot / channel for the customer |
| model_scores.answer_rate_estimate | answer_rate_estimate | DOUBLE |  |  | For contactability |
| model_scores.top_reason_1 | top_reason_1 | VARCHAR |  |  | Reason code |
| model_scores.top_reason_1_text | top_reason_1_text | VARCHAR |  |  | Plain-English reason |
| model_scores.top_reason_1_contribution | top_reason_1_contribution | DOUBLE |  |  | SHAP-style contribution |
| model_scores.top_reason_2 | top_reason_2 | VARCHAR |  |  | Second reason code |
| model_scores.top_reason_2_text | top_reason_2_text | VARCHAR |  |  | Second reason in plain English |
| model_scores.top_reason_2_contribution | top_reason_2_contribution | DOUBLE |  |  | Contribution of the second reason to the score |
| model_scores.top_reason_3 | top_reason_3 | VARCHAR |  |  | Third reason code |
| model_scores.top_reason_3_text | top_reason_3_text | VARCHAR |  |  | Third reason in plain English |
| model_scores.top_reason_3_contribution | top_reason_3_contribution | DOUBLE |  |  | Contribution of the third reason to the score |
| model_scores.features_snapshot_id | features_snapshot_id | VARCHAR |  |  | Link to feature vector used |
| model_scores.threshold_used | threshold_used | DOUBLE |  |  | Action threshold |
| model_scores.recommended_action | recommended_action | VARCHAR |  |  | Incumbent rules-engine action |
| model_scores.model_owner | model_owner | VARCHAR |  |  | Team that owns the model |
| model_scores.auc_at_validation | auc_at_validation | DOUBLE |  |  | Model AUC at last validation |
| model_scores.psi_last_month | psi_last_month | DOUBLE |  |  | Population stability index |
| model_scores.uses_protected_attributes | uses_protected_attributes | BOOLEAN |  |  | Always false |

## offers

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| offers.offer_id | offer_id | VARCHAR | PK |  | Offer ID |
| offers.case_id | case_id | VARCHAR | FK → collections_cases.case_id |  | Collections case |
| offers.account_id | account_id | VARCHAR |  |  | Account the offer applies to |
| offers.contact_id | contact_id | VARCHAR | FK → contact_history.contact_id |  | Contact where offer was made |
| offers.agent_id | agent_id | VARCHAR | FK → agents.agent_id |  | Agent who made the offer (blank if digital) |
| offers.program_id | program_id | VARCHAR | FK → hardship_programs.program_id |  | Hardship program offered |
| offers.offer_ts | offer_ts | TIMESTAMP |  |  | When the offer was made |
| offers.offered_by | offered_by | VARCHAR |  |  | agent / nba_system / customer_request / self_serve_app |
| offers.nba_recommended_flag | nba_recommended_flag | BOOLEAN |  |  | Incumbent rules engine recommended it |
| offers.eligibility_result | eligibility_result | VARCHAR |  |  | eligible / ineligible_overridden |
| offers.proposed_payment_amount | proposed_payment_amount | DOUBLE |  |  | Proposed payment amount (CAD) |
| offers.duration_months | duration_months | BIGINT |  |  | Offer length in months |
| offers.customer_response | customer_response | VARCHAR |  |  | accepted / declined / considering / no_response |
| offers.response_ts | response_ts | TIMESTAMP |  |  | When the customer responded |
| offers.decline_reason | decline_reason | VARCHAR |  |  | still_unaffordable / wants_lower / will_pay_full / distrust / other |
| offers.plan_start_date | plan_start_date | DATE |  |  | Plan start date if accepted |
| offers.plan_status | plan_status | VARCHAR |  |  | active / completed / broken / cancelled |
| offers.plan_payments_due | plan_payments_due | BIGINT |  |  | Plan payments due so far |
| offers.plan_payments_made | plan_payments_made | BIGINT |  |  | Plan payments made so far |

## metric_definitions

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| metric_definitions.metric_id | metric_id | VARCHAR | PK |  | Metric ID |
| metric_definitions.metric_name | metric_name | VARCHAR |  |  | Metric name |
| metric_definitions.business_definition | business_definition | VARCHAR |  |  | What the metric means in business terms |
| metric_definitions.formula | formula | VARCHAR |  |  | Pseudo-SQL |
| metric_definitions.grain | grain | VARCHAR |  |  | account / case / customer / promise / contact |
| metric_definitions.time_basis | time_basis | VARCHAR |  |  | Time period the metric is measured over |
| metric_definitions.default_filters | default_filters | VARCHAR |  |  | Filters applied by default |
| metric_definitions.unit | unit | VARCHAR |  |  | pct / count / cad / days / ratio |
| metric_definitions.good_direction | good_direction | VARCHAR |  |  | up / down |
| metric_definitions.synonyms | synonyms | VARCHAR |  |  | Phrases users type (for NL-to-SQL) |
| metric_definitions.source_tables | source_tables | VARCHAR |  |  | Tables used to compute the metric |
| metric_definitions.example_question | example_question | VARCHAR |  |  | Example question that uses this metric |
| metric_definitions.owner | owner | VARCHAR |  |  | Team that owns the definition |
| metric_definitions.certified_flag | certified_flag | BOOLEAN |  |  | Metric is officially approved |

## benchmark_questions

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| benchmark_questions.question_id | question_id | string | PK |  | Question identifier (BQ-nnn) |
| benchmark_questions.question_text | question_text | string |  |  | The question, in plain English |
| benchmark_questions.difficulty | difficulty | enum |  |  | easy / medium / hard |
| benchmark_questions.metric_id | metric_id | string |  |  | Certified metric in metric_definitions that the question uses, if any |
| benchmark_questions.as_of_date | as_of_date | date |  |  | Date the question is asked (the snapshot date) |
| benchmark_questions.tolerance | tolerance | string |  |  | Numeric tolerance used when scoring the answer, if numeric |
| benchmark_questions.split | split | enum |  |  | dev (gold answers released in labels/benchmark_dev_answers.csv) or test (hidden) |

## reference_documents

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| reference_documents.doc_id | doc_id | VARCHAR | PK |  | Document ID |
| reference_documents.doc_type | doc_type | VARCHAR |  |  | policy / procedure / call_script / hardship_programme_terms / regulatory_summary / release_note / incident_report / data_contract / faq |
| reference_documents.title | title | VARCHAR |  |  | Document title |
| reference_documents.language | language | VARCHAR |  |  | EN / FR |
| reference_documents.version | version | VARCHAR |  |  | Document version |
| reference_documents.effective_date | effective_date | DATE |  |  | Date the version took effect |
| reference_documents.superseded_by | superseded_by | VARCHAR |  |  | Newer version (old versions kept to test retrieval of current version) |
| reference_documents.owner | owner | VARCHAR |  |  | Team that owns the document |
| reference_documents.section_ids | section_ids | VARCHAR |  |  | Sections |
| reference_documents.file_path | file_path | VARCHAR |  |  | Path to the document file |
| reference_documents.page_count | page_count | BIGINT |  |  | Number of pages |
| reference_documents.word_count | word_count | BIGINT |  |  | Number of words |
| reference_documents.applies_to_products | applies_to_products | VARCHAR |  |  | Products the document covers |
| reference_documents.applies_to_provinces | applies_to_provinces | VARCHAR |  |  | Provinces the document covers |
| reference_documents.confidentiality | confidentiality | VARCHAR |  |  | internal / restricted |
| reference_documents.related_incident_id | related_incident_id | VARCHAR |  |  | For incident reports |
| reference_documents.related_table | related_table | VARCHAR |  |  | For release notes |

## hardship_programs

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| hardship_programs.program_id | program_id | VARCHAR | PK |  | Program ID |
| hardship_programs.version | version | VARCHAR | PK |  | Program version |
| hardship_programs.program_name | program_name | VARCHAR |  |  | Program name |
| hardship_programs.product_types | product_types | VARCHAR |  |  | Eligible products |
| hardship_programs.policy_section | policy_section | VARCHAR | FK → reference_documents.doc_id |  | Section in POL-COLL-004 |
| hardship_programs.description | description | VARCHAR |  |  | Plain-English description |
| hardship_programs.min_hardship_level | min_hardship_level | VARCHAR |  |  | none / possible / clear |
| hardship_programs.max_dpd | max_dpd | BIGINT |  |  | Max DPD to be eligible |
| hardship_programs.min_months_on_book | min_months_on_book | BIGINT |  |  | Minimum months the account must be open |
| hardship_programs.max_uses_12m | max_uses_12m | BIGINT |  |  | Maximum uses in 12 months |
| hardship_programs.excludes_insolvency | excludes_insolvency | BOOLEAN |  |  | Customers in insolvency are not eligible |
| hardship_programs.excludes_broken_plan_90d | excludes_broken_plan_90d | BOOLEAN |  |  | Not eligible if a plan was broken in last 90 days |
| hardship_programs.requires_income_evidence | requires_income_evidence | BOOLEAN |  |  | Proof of income is required |
| hardship_programs.payment_reduction_pct | payment_reduction_pct | DOUBLE |  |  | Share of the regular payment that is reduced |
| hardship_programs.rate_override | rate_override | DOUBLE |  |  | New APR during programme |
| hardship_programs.duration_months | duration_months | BIGINT |  |  | Program length in months |
| hardship_programs.term_extension_max_months | term_extension_max_months | BIGINT |  |  | Maximum months the term can be extended |
| hardship_programs.fees_waived_flag | fees_waived_flag | BOOLEAN |  |  | Fees are waived during the program |
| hardship_programs.approver_level | approver_level | VARCHAR |  |  | agent / hardship_specialist / team_lead |
| hardship_programs.effective_from | effective_from | DATE |  |  | Version start date |
| hardship_programs.effective_to | effective_to | DATE |  |  | Version end date (9999-12-31 = current) |

## qa_checklist

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| qa_checklist.item_no | item_no | BIGINT | PK |  | Matches qaNN_ columns in call_transcripts |
| qa_checklist.item_code | item_code | VARCHAR |  |  | Checklist item code |
| qa_checklist.item_name | item_name | VARCHAR |  |  | Checklist item name |
| qa_checklist.pass_criteria | pass_criteria | VARCHAR |  |  | What must happen to pass |
| qa_checklist.fail_examples | fail_examples | VARCHAR |  |  | Examples of a failed item |
| qa_checklist.weight | weight | BIGINT |  |  | Points |
| qa_checklist.critical_flag | critical_flag | BOOLEAN |  |  | A fail triggers coaching regardless of total |
| qa_checklist.applies_when | applies_when | VARCHAR |  |  | When not applicable |
| qa_checklist.evidence_required | evidence_required | BOOLEAN |  |  | Must cite transcript timestamp |
| qa_checklist.version | version | VARCHAR |  |  | Checklist version |

## agents

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| agents.agent_id | agent_id | VARCHAR | PK |  | Agent ID |
| agents.agent_display_name | agent_display_name | VARCHAR |  | Direct PII | First name + initial only |
| agents.site | site | VARCHAR |  |  | Toronto / Montréal / Halifax / Calgary / Windsor / vendor |
| agents.team_id | team_id | VARCHAR |  |  | Team ID |
| agents.team_lead_id | team_lead_id | VARCHAR |  |  | Agent ID of the team lead |
| agents.role | role | VARCHAR |  |  | agent / senior_agent / hardship_specialist / team_lead / qa_analyst |
| agents.employment_type | employment_type | VARCHAR |  |  | employee / vendor |
| agents.hire_date | hire_date | DATE |  |  | Hire date |
| agents.tenure_months | tenure_months | BIGINT |  |  | Months since hire |
| agents.languages | languages | VARCHAR |  |  | EN / FR / others |
| agents.skill_early_stage | skill_early_stage | BIGINT |  |  | 1–5 |
| agents.skill_mid_stage | skill_mid_stage | BIGINT |  |  | 1–5 |
| agents.skill_late_stage | skill_late_stage | BIGINT |  |  | 1–5 |
| agents.skill_hardship | skill_hardship | BIGINT |  |  | 1–5 |
| agents.skill_disputes | skill_disputes | BIGINT |  |  | 1–5 |
| agents.skill_auto_loans | skill_auto_loans | BIGINT |  |  | 1–5 |
| agents.vulnerable_customer_certified | vulnerable_customer_certified | BOOLEAN |  |  | Completed vulnerable-customer training |
| agents.shift_pattern | shift_pattern | VARCHAR |  |  | day / evening / split / weekend |
| agents.fte | fte | DOUBLE |  |  | Full-time equivalent (1.00 = full time) |
| agents.max_concurrent_cases | max_concurrent_cases | BIGINT |  |  | Capacity |
| agents.current_case_load | current_case_load | BIGINT |  |  | Open cases assigned |
| agents.rpc_rate_90d | rpc_rate_90d | DOUBLE |  |  | Right-party contact rate, last 90 days |
| agents.ptp_rate_90d | ptp_rate_90d | DOUBLE |  |  | PTP per RPC |
| agents.ptp_kept_rate_90d | ptp_kept_rate_90d | DOUBLE |  |  | Share of promises kept, last 90 days |
| agents.cure_rate_90d | cure_rate_90d | DOUBLE |  |  | Share of cases cured, last 90 days |
| agents.avg_handle_time_sec | avg_handle_time_sec | BIGINT |  |  | Average call handling time (seconds) |
| agents.qa_score_avg_90d | qa_score_avg_90d | DOUBLE |  |  | Average QA score, last 90 days |
| agents.complaints_90d | complaints_90d | BIGINT |  |  | Complaints in the last 90 days |
| agents.coaching_flag | coaching_flag | BOOLEAN |  |  | In coaching |
| agents.status | status | VARCHAR |  |  | active / leave / terminated |

## case_assignment_history

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| case_assignment_history.assignment_id | assignment_id | VARCHAR | PK |  | Assignment ID |
| case_assignment_history.case_id | case_id | VARCHAR | FK → collections_cases.case_id |  | Collections case |
| case_assignment_history.agent_id | agent_id | VARCHAR | FK → agents.agent_id |  | Assigned agent |
| case_assignment_history.team_id | team_id | VARCHAR |  |  | Assigned team |
| case_assignment_history.queue | queue | VARCHAR |  |  | Queue at assignment |
| case_assignment_history.assigned_ts | assigned_ts | TIMESTAMP |  |  | When the case was assigned |
| case_assignment_history.unassigned_ts | unassigned_ts | TIMESTAMP |  |  | Null if still assigned |
| case_assignment_history.assignment_reason | assignment_reason | VARCHAR |  |  | new_case / bucket_move / language / vulnerability / rebalance / agent_absent / escalation |
| case_assignment_history.assignment_method | assignment_method | VARCHAR |  |  | rule_router / manual / randomised_pilot |
| case_assignment_history.routing_rule_id | routing_rule_id | VARCHAR |  |  | Rule that fired |
| case_assignment_history.continuity_flag | continuity_flag | BOOLEAN |  |  | Same agent as the case's previous right-party contact |
| case_assignment_history.language_match_flag | language_match_flag | BOOLEAN |  |  | Agent speaks customer's preferred language |
| case_assignment_history.certified_for_vulnerable_flag | certified_for_vulnerable_flag | BOOLEAN |  |  | Agent certified at assignment time |
| case_assignment_history.dpd_at_assignment | dpd_at_assignment | BIGINT |  |  | Days past due at assignment |
| case_assignment_history.overdue_at_assignment | overdue_at_assignment | DOUBLE |  |  | Overdue amount at assignment (CAD) |
| case_assignment_history.hardship_flag_at_assignment | hardship_flag_at_assignment | BOOLEAN |  |  | Hardship flagged at assignment |
| case_assignment_history.agent_case_load_at_assignment | agent_case_load_at_assignment | BIGINT |  |  | Point-in-time load |
| case_assignment_history.agent_cure_rate_90d_at_assignment | agent_cure_rate_90d_at_assignment | DOUBLE |  |  | Agent's 90-day cure rate as of the assignment date |
| case_assignment_history.contacts_during | contacts_during | BIGINT |  |  | Contacts made during the assignment |
| case_assignment_history.rpcs_during | rpcs_during | BIGINT |  |  | Right-party contacts during the assignment |
| case_assignment_history.ptps_during | ptps_during | BIGINT |  |  | Promises to pay taken during the assignment |
| case_assignment_history.payments_during_amount | payments_during_amount | DOUBLE |  |  | Payments received during the assignment (CAD) |
| case_assignment_history.complaint_during_flag | complaint_during_flag | BOOLEAN |  |  | Complaint raised during the assignment |

## agent_shifts

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| agent_shifts.shift_id | shift_id | VARCHAR | PK |  | Shift ID |
| agent_shifts.agent_id | agent_id | VARCHAR | FK → agents.agent_id |  | Agent |
| agent_shifts.shift_date | shift_date | DATE |  |  | Shift date |
| agent_shifts.site_time_zone | site_time_zone | VARCHAR |  |  | Time zone of the agent site |
| agent_shifts.start_local | start_local | VARCHAR |  |  | HH:MM |
| agent_shifts.end_local | end_local | VARCHAR |  |  | HH:MM |
| agent_shifts.break_minutes | break_minutes | BIGINT |  |  | Break minutes in the shift |
| agent_shifts.scheduled_minutes | scheduled_minutes | BIGINT |  |  | Scheduled working minutes |
| agent_shifts.worked_minutes | worked_minutes | BIGINT |  |  | Actual (null for future) |
| agent_shifts.absence_flag | absence_flag | BOOLEAN |  |  | Agent was absent |
| agent_shifts.absence_reason | absence_reason | VARCHAR |  |  | sick / vacation / training / other |
| agent_shifts.queue_assignment | queue_assignment | VARCHAR |  |  | Queue the agent works that day |
| agent_shifts.outbound_call_capacity | outbound_call_capacity | BIGINT |  |  | Max outbound attempts in shift |
| agent_shifts.evening_slot_capacity | evening_slot_capacity | BIGINT |  |  | Attempts possible 18:00–20:00 local |
| agent_shifts.overtime_flag | overtime_flag | BOOLEAN |  |  | Shift included overtime |

## channel_capacity

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| channel_capacity.date | date | DATE | PK |  | Date |
| channel_capacity.channel | channel | VARCHAR | PK |  | call / sms / email / push / letter |
| channel_capacity.time_band | time_band | VARCHAR | PK |  | 08-12 / 12-17 / 17-21 / all_day |
| channel_capacity.capacity_units | capacity_units | BIGINT |  |  | Max contacts available |
| channel_capacity.capacity_unit_type | capacity_unit_type | VARCHAR |  |  | outbound_attempts / messages / letters |
| channel_capacity.used_units | used_units | BIGINT |  |  | Actually used (null for future dates) |
| channel_capacity.unit_cost_cad | unit_cost_cad | DOUBLE |  |  | Cost per contact unit (CAD) |
| channel_capacity.daily_budget_cad | daily_budget_cad | DOUBLE |  |  | Daily budget for the channel (CAD) |
| channel_capacity.vendor | vendor | VARCHAR |  |  | Channel vendor |
| channel_capacity.outage_flag | outage_flag | BOOLEAN |  |  | Channel had an outage |
| channel_capacity.ops_event_id | ops_event_id | VARCHAR | FK → ops_events.event_id |  | Related operational event |

## ops_events

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| ops_events.event_id | event_id | VARCHAR | PK |  | Event ID |
| ops_events.event_type | event_type | VARCHAR |  |  | app_outage / dialer_outage / platform_release / data_feed_issue / external_economic / policy_change |
| ops_events.system | system | VARCHAR |  |  | System affected |
| ops_events.start_ts | start_ts | TIMESTAMP |  |  | ET |
| ops_events.end_ts | end_ts | TIMESTAMP |  |  | ET |
| ops_events.severity | severity | VARCHAR |  |  | sev1 / sev2 / sev3 |
| ops_events.description | description | VARCHAR |  |  | What happened |
| ops_events.affected_tables | affected_tables | VARCHAR |  |  | Data tables affected |
| ops_events.affected_customers_est | affected_customers_est | BIGINT |  |  | Estimated customers affected |
| ops_events.reference_doc_id | reference_doc_id | VARCHAR | FK → reference_documents.doc_id |  | Incident report / release note |

## geo_reference

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| geo_reference.fsa | fsa | VARCHAR | PK |  | Forward Sortation Area |
| geo_reference.province_code | province_code | VARCHAR |  |  | Province or territory code |
| geo_reference.city | city | VARCHAR |  |  | City |
| geo_reference.cma_name | cma_name | VARCHAR |  |  | Census metropolitan area |
| geo_reference.economic_region | economic_region | VARCHAR |  |  | StatCan-style economic region |
| geo_reference.common_region_name | common_region_name | VARCHAR |  |  | Name people use in questions |
| geo_reference.broad_region | broad_region | VARCHAR |  |  | Broad region |
| geo_reference.urban_rural | urban_rural | VARCHAR |  |  | Urban or rural |
| geo_reference.time_zone | time_zone | VARCHAR |  |  | Time zone |
| geo_reference.area_codes | area_codes | VARCHAR |  |  | Phone area codes |
| geo_reference.population_weight | population_weight | DOUBLE |  |  | Share of synthetic customers |
| geo_reference.fsa_income_index | fsa_income_index | DOUBLE |  | Quasi-identifier | 100 = national median |
| geo_reference.majority_language | majority_language | VARCHAR |  |  | EN / FR / bilingual |
| geo_reference.centroid_lat | centroid_lat | DOUBLE |  |  | Latitude of the area centre |
| geo_reference.centroid_lon | centroid_lon | DOUBLE |  |  | Longitude of the area centre |

## code_lookups

| Logical field | File column | Type | Key | Sensitivity | Meaning |
|---|---|---|---|---|---|
| code_lookups.code_type | code_type | VARCHAR | PK |  | outcome_code / block_code / product_code / strategy_code / sms_template / email_template / script / contact_rule_set / bureau_reason / routing_rule |
| code_lookups.code | code | VARCHAR | PK |  | Code value |
| code_lookups.description_en | description_en | VARCHAR |  |  | Meaning in English |
| code_lookups.description_fr | description_fr | VARCHAR |  |  | Meaning in French |
| code_lookups.attributes_json | attributes_json | VARCHAR |  |  | Type-specific attributes (e.g. contact caps, template text, APR) |
| code_lookups.active_flag | active_flag | BOOLEAN |  |  | Code is currently in use |
| code_lookups.effective_from | effective_from | DATE |  |  | Date the code took effect |

