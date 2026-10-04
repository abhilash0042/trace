-- Repair a snapshot customer id only when the same account has exactly
-- one valid CRM id at Levenshtein distance 1. This repairs a source key.
-- It does not decide that two people are the same person.
CREATE OR REPLACE TABLE identity.snapshot_id_repair AS
WITH pairs AS (
  SELECT account_id, crm_customer_id, count(*) AS n_rows,
         min(evidence_date) AS first_evidence_date,
         max(evidence_date) AS last_evidence_date
  FROM silver.account_monthly_snapshot
  GROUP BY 1, 2
),
bad AS (
  SELECT p.*
  FROM pairs p
  ANTI JOIN silver.customers c ON c.crm_customer_id = p.crm_customer_id
),
candidates AS (
  SELECT
    b.account_id,
    b.crm_customer_id AS raw_id,
    g.crm_customer_id AS repaired_id,
    b.n_rows AS raw_rows,
    g.n_rows AS partner_rows,
    g.first_evidence_date,
    g.last_evidence_date
  FROM bad b
  JOIN pairs g ON g.account_id = b.account_id
  SEMI JOIN silver.customers c ON c.crm_customer_id = g.crm_customer_id
  WHERE levenshtein(b.crm_customer_id, g.crm_customer_id) = 1
)
SELECT
  account_id,
  raw_id,
  repaired_id,
  raw_rows,
  partner_rows,
  first_evidence_date,
  last_evidence_date,
  'snapshot_same_account_one_edit' AS method
FROM candidates
QUALIFY count(*) OVER (PARTITION BY account_id, raw_id) = 1;
