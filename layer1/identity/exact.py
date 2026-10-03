"""Exact phone and name rules for people the bridge cannot reach.

Bridge conflicts stay in review. Masked phones and postal-plus-year never auto-link.
New Golden IDs are only for product_only and review_pending people.
"""

from __future__ import annotations

import csv
from pathlib import Path

import duckdb

from layer1.config import IDENTITY_RULE_VERSION
from layer1.identity.allocation import golden_id

_FOLD = """
CREATE OR REPLACE MACRO fold_name(raw) AS (
  nullif(trim(regexp_replace(regexp_replace(
    replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(
      upper(trim(coalesce(raw, ''))),
      'É', 'E'), 'È', 'E'), 'Ê', 'E'), 'Ë', 'E'),
      'À', 'A'), 'Â', 'A'), 'Ô', 'O'), 'Ù', 'U'),
      'Ç', 'C'), 'Î', 'I'), 'Ï', 'I'), 'Ü', 'U'
    ), '[^A-Z0-9 /]', ' ', 'g'), '\\s+', ' ', 'g')), '')
)
"""

_PHONE = """
CREATE OR REPLACE MACRO digits_only(raw) AS regexp_replace(coalesce(raw, ''), '[^0-9]', '', 'g');
CREATE OR REPLACE MACRO phone10(raw) AS (
  CASE
    WHEN raw IS NULL OR trim(raw) = '' OR position('X' IN upper(raw)) > 0 THEN NULL
    WHEN length(digits_only(raw)) = 11 AND left(digits_only(raw), 1) = '1' THEN substring(digits_only(raw), 2, 10)
    WHEN length(digits_only(raw)) = 10 THEN digits_only(raw)
    ELSE NULL
  END
);
CREATE OR REPLACE MACRO phone_mask62(raw) AS (
  CASE
    WHEN raw IS NULL OR position('X' IN upper(raw)) = 0 THEN NULL
    WHEN length(digits_only(raw)) >= 8 THEN left(digits_only(raw), 6) || right(digits_only(raw), 2)
    ELSE NULL
  END
)
"""


def apply_exact_rules(con: duckdb.DuckDBPyConnection, salt: str) -> dict:
    con.execute("SET preserve_insertion_order=false")
    con.execute(_FOLD)
    con.execute(_PHONE)
    print("current-book: exact indexes", flush=True)
    _crm_indexes(con)
    print("current-book: exact evidence", flush=True)
    _product_evidence(con)
    print("current-book: exact decisions", flush=True)
    _features(con)
    _write_decisions(con)
    _allocate(con, salt)
    _attach_accounts(con)
    _holdout(con)
    counts = {
        row[0]: int(row[1])
        for row in con.execute(
            "SELECT outcome, count(*) FROM identity.exact_decision GROUP BY 1"
        ).fetchall()
    }
    methods = {
        row[0]: int(row[1])
        for row in con.execute(
            """
            SELECT coalesce(method, outcome), count(*)
            FROM identity.exact_decision
            GROUP BY 1
            """
        ).fetchall()
    }
    print("current-book: exact counts", counts, flush=True)
    return {"outcomes": counts, "methods": methods, "holdout": _holdout_summary(con)}


def _crm_indexes(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.crm_phone AS
        SELECT DISTINCT m.cluster_id, phone10(phone) AS phone
        FROM identity.crm_member m
        JOIN customers c ON c.crm_customer_id = m.crm_customer_id
        CROSS JOIN UNNEST([
          c.primary_phone_raw, c.secondary_phone_raw, c.work_phone_raw, c.primary_phone_e164
        ]) AS phones(phone)
        WHERE phone10(phone) IS NOT NULL
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.phone_owner AS
        SELECT phone,
               count(DISTINCT cluster_id) AS n_clusters,
               min(cluster_id) AS cluster_id
        FROM identity.crm_phone
        GROUP BY phone
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.cluster_surname AS
        SELECT DISTINCT m.cluster_id, fold_name(c.last_name) AS surname
        FROM identity.crm_member m
        JOIN silver.customers c ON c.crm_customer_id = m.crm_customer_id
        WHERE fold_name(c.last_name) IS NOT NULL
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.cluster_dob AS
        SELECT cluster_id, min(date_of_birth) AS dob
        FROM (
          SELECT m.cluster_id, c.date_of_birth
          FROM identity.crm_member m
          JOIN silver.customers c ON c.crm_customer_id = m.crm_customer_id
          WHERE c.date_of_birth IS NOT NULL
        )
        GROUP BY cluster_id
        HAVING count(DISTINCT date_of_birth) = 1
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.namedob_owner AS
        SELECT s.surname, d.dob,
               count(DISTINCT s.cluster_id) AS n_clusters,
               min(s.cluster_id) AS cluster_id
        FROM identity.cluster_surname s
        JOIN identity.cluster_dob d ON d.cluster_id = s.cluster_id
        GROUP BY s.surname, d.dob
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.cluster_suffix AS
        SELECT m.cluster_id,
               bool_or(regexp_replace(upper(coalesce(c.name_suffix, '')), '[^A-Z]', '', 'g') = 'JR') AS has_jr,
               bool_or(regexp_replace(upper(coalesce(c.name_suffix, '')), '[^A-Z]', '', 'g') = 'SR') AS has_sr
        FROM identity.crm_member m
        JOIN silver.customers c ON c.crm_customer_id = m.crm_customer_id
        GROUP BY m.cluster_id
        """
    )


def _product_evidence(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.exact_cohort AS
        SELECT source_system, src_customer_ref, cluster_id, 'no_bridge' AS cohort
        FROM identity.person_decision
        WHERE decision = 'no_bridge'
        UNION ALL
        SELECT source_system, src_customer_ref, cluster_id, 'holdout'
        FROM identity.person_decision
        WHERE decision = 'safe_bridge'
          AND (abs(hash(sha256(source_system || '|' || src_customer_ref))) % 10) = 0
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.exact_account AS
        SELECT q.cohort, q.source_system, q.src_customer_ref, q.cluster_id AS bridge_cluster,
               b.raw_name, b.raw_phone, b.raw_postal, b.raw_dob
        FROM identity.exact_cohort q
        JOIN silver.account owned
          ON owned.source_system = q.source_system AND owned.src_customer_ref = q.src_customer_ref
        JOIN (
          SELECT 'CARDS' AS source_system, src_customer_ref, card_account_id AS account_key,
                 cardholder_name_raw AS raw_name, cardholder_phone_raw AS raw_phone,
                 cardholder_postal_raw AS raw_postal, cardholder_dob_raw AS raw_dob
          FROM card_accounts
          UNION ALL
          SELECT 'LENDING', src_customer_ref, loan_id,
                 borrower_name_raw, borrower_phone_raw, borrower_postal_raw, borrower_dob_raw
          FROM loan_accounts
          UNION ALL
          SELECT 'DEPOSITS', src_customer_ref, deposit_account_id,
                 holder_name_raw, holder_phone_raw, holder_postal_raw, holder_dob_raw
          FROM deposit_accounts
        ) b
          ON b.source_system = owned.source_system AND b.account_key = owned.account_key
        """
    )


def _features(con: duckdb.DuckDBPyConnection) -> None:
    print("current-book: exact names", flush=True)
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.exact_folded AS
        SELECT
          cohort, source_system, src_customer_ref, bridge_cluster,
          phone10(raw_phone) AS phone,
          phone_mask62(raw_phone) AS mask,
          fold_name(raw_name) AS folded,
          fold_name(split_part(raw_name, '/', 1)) AS slash_left,
          position('/' IN coalesce(raw_name, '')) > 0 AS has_slash,
          dob_date(raw_dob) AS dob,
          dob_ambiguous(raw_dob) AS dob_ambiguous,
          {_reading('raw_dob', 1)} AS read1,
          {_reading('raw_dob', 2)} AS read2,
          nullif(regexp_replace(upper(coalesce(raw_postal, '')), '[^A-Z0-9]', '', 'g'), '') AS postal,
          coalesce(
            year(dob_date(raw_dob)),
            try_cast(regexp_extract(trim(coalesce(raw_dob, '')), '([0-9]{{4}})$', 1) AS INTEGER)
          ) AS birth_year,
          nullif(trim(raw_name), '') AS raw_name
        FROM identity.exact_account
        """
    )
    print("current-book: exact surnames", flush=True)
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.exact_core AS
        SELECT
          cohort, source_system, src_customer_ref, bridge_cluster, phone, mask, dob, dob_ambiguous,
          read1, read2, postal, raw_name, birth_year,
          regexp_extract(folded, ' (JR|SR|III|II)$', 1) AS suffix,
          regexp_replace(regexp_replace(coalesce(folded, ''), '^(MR|MRS|MS|MISS|DR|MME|MLLE) ', ''), ' (JR|SR|III|II)$', '') AS core,
          has_slash, slash_left
        FROM identity.exact_folded
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.exact_parsed AS
        SELECT
          cohort, source_system, src_customer_ref, bridge_cluster, phone, mask, dob, dob_ambiguous,
          read1, read2, suffix, postal, raw_name, birth_year,
          CASE source_system
            WHEN 'CARDS' THEN
              CASE
                WHEN has_slash AND slash_left IS NOT NULL AND length(slash_left) >= 2 AND position(' ' IN slash_left) = 0
                  THEN slash_left
                WHEN regexp_full_match(core, '^[A-Z] [A-Z]{2,}$') THEN split_part(core, ' ', 2)
                ELSE NULL
              END
            WHEN 'DEPOSITS' THEN
              CASE WHEN length(split_part(core, ' ', 1)) >= 2 THEN split_part(core, ' ', 1) ELSE NULL END
            ELSE
              CASE
                WHEN core IS NULL OR position(' ' IN core) = 0 THEN NULL
                WHEN list_extract(str_split(core, ' '), -2) IN ('VAN', 'DE', 'DA', 'DI', 'LE', 'LA', 'DU', 'ST', 'STE') THEN NULL
                WHEN length(list_extract(str_split(core, ' '), -1)) >= 2 THEN list_extract(str_split(core, ' '), -1)
                ELSE NULL
              END
          END AS surname
        FROM identity.exact_core
        """
    )
    con.execute("ALTER TABLE identity.exact_parsed ADD COLUMN surname_uncertain BOOLEAN")
    con.execute(
        """
        UPDATE identity.exact_parsed
        SET surname_uncertain = raw_name IS NOT NULL AND surname IS NULL
        """
    )
    print("current-book: exact people", flush=True)
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.exact_person AS
        SELECT
          cohort, source_system, src_customer_ref, any_value(bridge_cluster) AS bridge_cluster,
          count(DISTINCT phone) FILTER (WHERE phone IS NOT NULL) AS n_phones,
          min(phone) FILTER (WHERE phone IS NOT NULL) AS phone,
          count(DISTINCT surname) FILTER (WHERE surname IS NOT NULL) AS n_surnames,
          min(surname) FILTER (WHERE surname IS NOT NULL) AS surname,
          bool_or(surname_uncertain) AS surname_uncertain,
          count(DISTINCT dob) FILTER (WHERE dob IS NOT NULL AND NOT dob_ambiguous) AS n_dobs,
          min(dob) FILTER (WHERE dob IS NOT NULL AND NOT dob_ambiguous) AS dob,
          bool_or(dob_ambiguous) AS any_ambiguous,
          count(DISTINCT read1) FILTER (WHERE dob_ambiguous AND read1 IS NOT NULL) AS n_read1,
          min(read1) FILTER (WHERE dob_ambiguous) AS read1,
          count(DISTINCT read2) FILTER (WHERE dob_ambiguous AND read2 IS NOT NULL) AS n_read2,
          min(read2) FILTER (WHERE dob_ambiguous) AS read2,
          bool_or(suffix = 'JR') AS has_jr,
          bool_or(suffix = 'SR') AS has_sr,
          count(DISTINCT mask) FILTER (WHERE mask IS NOT NULL) > 0 AS has_mask,
          count(*) FILTER (WHERE postal IS NOT NULL AND length(postal) = 6 AND birth_year IS NOT NULL) > 0 AS has_postal_year,
          min(raw_name) AS legal_name,
          count(DISTINCT raw_name) FILTER (WHERE raw_name IS NOT NULL) AS n_raw_names
        FROM identity.exact_parsed
        GROUP BY cohort, source_system, src_customer_ref
        """
    )


def _reading(raw: str, which: int) -> str:
    month = "try_cast(regexp_extract(replace(trim(coalesce({raw}, '')), '-', '/'), '^([0-9]{{1,2}})/', 1) AS INTEGER)".format(raw=raw)
    day = "try_cast(regexp_extract(replace(trim(coalesce({raw}, '')), '-', '/'), '^[0-9]{{1,2}}/([0-9]{{1,2}})/', 1) AS INTEGER)".format(raw=raw)
    year = "try_cast(regexp_extract(replace(trim(coalesce({raw}, '')), '-', '/'), '([0-9]{{4}})$', 1) AS INTEGER)".format(raw=raw)
    first, second = (month, day) if which == 1 else (day, month)
    return (
        f"CASE WHEN dob_ambiguous({raw}) THEN "
        f"try_strptime(printf('%04d-%02d-%02d', {year}, {first}, {second}), '%Y-%m-%d')::DATE "
        f"ELSE NULL END"
    )


def _staged_matches(con: duckdb.DuckDBPyConnection) -> None:
    print("current-book: exact phone match", flush=True)
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.exact_f1 AS
        SELECT p.*,
               CASE WHEN p.n_phones = 1 THEN ph.n_clusters END AS phone_n,
               CASE WHEN p.n_phones = 1 AND ph.n_clusters = 1 THEN ph.cluster_id END AS phone_cluster
        FROM identity.exact_person p
        LEFT JOIN identity.phone_owner ph ON ph.phone = p.phone
        """
    )
    print("current-book: exact name match", flush=True)
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.exact_f2 AS
        SELECT f.*,
               ps.surname IS NOT NULL AS phone_surname_agree,
               pd.dob AS phone_cluster_dob,
               ((f.has_jr AND coalesce(px.has_sr, FALSE)) OR (f.has_sr AND coalesce(px.has_jr, FALSE))) AS phone_suffix_conflict
        FROM identity.exact_f1 f
        LEFT JOIN identity.cluster_surname ps
          ON ps.cluster_id = f.phone_cluster AND ps.surname = f.surname
        LEFT JOIN identity.cluster_dob pd ON pd.cluster_id = f.phone_cluster
        LEFT JOIN identity.cluster_suffix px ON px.cluster_id = f.phone_cluster
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.exact_f3 AS
        SELECT f.*,
               CASE
                 WHEN f.n_surnames = 1 AND NOT f.surname_uncertain AND f.n_dobs = 1 AND NOT f.any_ambiguous
                   THEN nd.n_clusters
               END AS namedob_n,
               CASE
                 WHEN f.n_surnames = 1 AND NOT f.surname_uncertain AND f.n_dobs = 1 AND NOT f.any_ambiguous
                  AND nd.n_clusters = 1
                   THEN nd.cluster_id
               END AS namedob_cluster
        FROM identity.exact_f2 f
        LEFT JOIN identity.namedob_owner nd
          ON nd.surname = f.surname AND nd.dob = f.dob
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.exact_f4 AS
        SELECT f.*,
               ((f.has_jr AND coalesce(nx.has_sr, FALSE)) OR (f.has_sr AND coalesce(nx.has_jr, FALSE))) AS namedob_suffix_conflict,
               np.phone IS NOT NULL AS phone_on_namedob
        FROM identity.exact_f3 f
        LEFT JOIN identity.cluster_suffix nx ON nx.cluster_id = f.namedob_cluster
        LEFT JOIN identity.crm_phone np
          ON np.cluster_id = f.namedob_cluster AND np.phone = f.phone
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.exact_f5 AS
        SELECT f.*,
               CASE
                 WHEN f.any_ambiguous AND f.n_surnames = 1 AND NOT f.surname_uncertain AND f.n_read1 = 1
                   THEN r1.n_clusters
               END AS read1_n,
               CASE
                 WHEN f.any_ambiguous AND f.n_surnames = 1 AND NOT f.surname_uncertain AND f.n_read1 = 1
                  AND r1.n_clusters = 1
                   THEN r1.cluster_id
               END AS read1_cluster,
               CASE
                 WHEN f.any_ambiguous AND f.n_surnames = 1 AND NOT f.surname_uncertain AND f.n_read2 = 1
                   THEN r2.n_clusters
               END AS read2_n,
               CASE
                 WHEN f.any_ambiguous AND f.n_surnames = 1 AND NOT f.surname_uncertain AND f.n_read2 = 1
                  AND r2.n_clusters = 1
                   THEN r2.cluster_id
               END AS read2_cluster
        FROM identity.exact_f4 f
        LEFT JOIN identity.namedob_owner r1
          ON r1.surname = f.surname AND r1.dob = f.read1
        LEFT JOIN identity.namedob_owner r2
          ON r2.surname = f.surname AND r2.dob = f.read2
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.exact_features AS
        SELECT f.*,
               (f.n_phones > 1 OR f.n_surnames > 1 OR f.n_dobs > 1
                 OR (f.any_ambiguous AND f.n_dobs > 0)
                 OR f.n_read1 > 1 OR f.n_read2 > 1) AS profile_conflict,
               (f.n_surnames = 1 AND NOT f.surname_uncertain) AS surname_ok,
               r1s.surname IS NOT NULL AS read1_surname_agree,
               ((f.has_jr AND coalesce(r1x.has_sr, FALSE)) OR (f.has_sr AND coalesce(r1x.has_jr, FALSE))) AS read1_suffix_conflict,
               r1p.phone IS NOT NULL AS phone_on_read1,
               r2s.surname IS NOT NULL AS read2_surname_agree,
               ((f.has_jr AND coalesce(r2x.has_sr, FALSE)) OR (f.has_sr AND coalesce(r2x.has_jr, FALSE))) AS read2_suffix_conflict,
               r2p.phone IS NOT NULL AS phone_on_read2
        FROM identity.exact_f5 f
        LEFT JOIN identity.cluster_surname r1s
          ON r1s.cluster_id = f.read1_cluster AND r1s.surname = f.surname
        LEFT JOIN identity.cluster_suffix r1x ON r1x.cluster_id = f.read1_cluster
        LEFT JOIN identity.crm_phone r1p
          ON r1p.cluster_id = f.read1_cluster AND r1p.phone = f.phone
        LEFT JOIN identity.cluster_surname r2s
          ON r2s.cluster_id = f.read2_cluster AND r2s.surname = f.surname
        LEFT JOIN identity.cluster_suffix r2x ON r2x.cluster_id = f.read2_cluster
        LEFT JOIN identity.crm_phone r2p
          ON r2p.cluster_id = f.read2_cluster AND r2p.phone = f.phone
        """
    )


def _write_decisions(con: duckdb.DuckDBPyConnection) -> None:
    print("current-book: exact matches", flush=True)
    _staged_matches(con)
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.exact_decision AS
        SELECT
          source_system,
          src_customer_ref,
          CASE
            WHEN profile_conflict THEN 'review_pending'
            WHEN n_phones = 1 AND phone_n = 1 AND surname_ok AND phone_surname_agree
             AND n_dobs = 1 AND NOT any_ambiguous AND dob = phone_cluster_dob
             AND NOT phone_suffix_conflict
             AND (namedob_n IS NULL OR namedob_n <> 1 OR namedob_cluster = phone_cluster)
              THEN 'auto'
            WHEN any_ambiguous AND surname_ok AND NOT profile_conflict
             AND read1_n = 1 AND coalesce(read2_n, 0) = 0 AND read1_surname_agree
             AND NOT read1_suffix_conflict
             AND (n_phones = 0 OR phone_on_read1)
             AND NOT (n_phones = 1 AND phone_n = 1 AND phone_cluster <> read1_cluster)
              THEN 'auto'
            WHEN any_ambiguous AND surname_ok AND NOT profile_conflict
             AND read2_n = 1 AND coalesce(read1_n, 0) = 0 AND read2_surname_agree
             AND NOT read2_suffix_conflict
             AND (n_phones = 0 OR phone_on_read2)
             AND NOT (n_phones = 1 AND phone_n = 1 AND phone_cluster <> read2_cluster)
              THEN 'auto'
            WHEN surname_ok AND n_dobs = 1 AND NOT any_ambiguous AND namedob_n = 1
             AND NOT namedob_suffix_conflict
             AND (n_phones = 0 OR phone_on_namedob)
             AND NOT (n_phones = 1 AND phone_n = 1 AND phone_cluster IS DISTINCT FROM namedob_cluster)
              THEN 'auto'
            WHEN n_phones = 1 AND phone_n >= 1 THEN 'review_pending'
            WHEN namedob_n >= 1 OR read1_n >= 1 OR read2_n >= 1 THEN 'review_pending'
            WHEN surname_ok AND has_mask THEN 'review_pending'
            WHEN surname_ok AND has_postal_year THEN 'review_pending'
            ELSE 'product_only'
          END AS outcome,
          CASE
            WHEN profile_conflict THEN NULL
            WHEN n_phones = 1 AND phone_n = 1 AND surname_ok AND phone_surname_agree
             AND n_dobs = 1 AND NOT any_ambiguous AND dob = phone_cluster_dob
             AND NOT phone_suffix_conflict
             AND (namedob_n IS NULL OR namedob_n <> 1 OR namedob_cluster = phone_cluster)
              THEN 'rule_phone'
            WHEN any_ambiguous AND surname_ok AND NOT profile_conflict
             AND (
               (read1_n = 1 AND coalesce(read2_n, 0) = 0 AND read1_surname_agree AND NOT read1_suffix_conflict
                AND (n_phones = 0 OR phone_on_read1)
                AND NOT (n_phones = 1 AND phone_n = 1 AND phone_cluster <> read1_cluster))
               OR
               (read2_n = 1 AND coalesce(read1_n, 0) = 0 AND read2_surname_agree AND NOT read2_suffix_conflict
                AND (n_phones = 0 OR phone_on_read2)
                AND NOT (n_phones = 1 AND phone_n = 1 AND phone_cluster <> read2_cluster))
             )
              THEN 'rule_name_dob'
            WHEN surname_ok AND n_dobs = 1 AND NOT any_ambiguous AND namedob_n = 1
             AND NOT namedob_suffix_conflict
             AND (n_phones = 0 OR phone_on_namedob)
             AND NOT (n_phones = 1 AND phone_n = 1 AND phone_cluster IS DISTINCT FROM namedob_cluster)
              THEN 'rule_name_dob'
            ELSE NULL
          END AS method,
          CASE
            WHEN profile_conflict THEN NULL
            WHEN n_phones = 1 AND phone_n = 1 AND surname_ok AND phone_surname_agree
             AND n_dobs = 1 AND NOT any_ambiguous AND dob = phone_cluster_dob
             AND NOT phone_suffix_conflict
             AND (namedob_n IS NULL OR namedob_n <> 1 OR namedob_cluster = phone_cluster)
              THEN phone_cluster
            WHEN any_ambiguous AND surname_ok AND NOT profile_conflict
             AND read1_n = 1 AND coalesce(read2_n, 0) = 0 AND read1_surname_agree
             AND NOT read1_suffix_conflict AND (n_phones = 0 OR phone_on_read1)
             AND NOT (n_phones = 1 AND phone_n = 1 AND phone_cluster <> read1_cluster)
              THEN read1_cluster
            WHEN any_ambiguous AND surname_ok AND NOT profile_conflict
             AND read2_n = 1 AND coalesce(read1_n, 0) = 0 AND read2_surname_agree
             AND NOT read2_suffix_conflict AND (n_phones = 0 OR phone_on_read2)
             AND NOT (n_phones = 1 AND phone_n = 1 AND phone_cluster <> read2_cluster)
              THEN read2_cluster
            WHEN surname_ok AND n_dobs = 1 AND NOT any_ambiguous AND namedob_n = 1
             AND NOT namedob_suffix_conflict AND (n_phones = 0 OR phone_on_namedob)
             AND NOT (n_phones = 1 AND phone_n = 1 AND phone_cluster IS DISTINCT FROM namedob_cluster)
              THEN namedob_cluster
            ELSE NULL
          END AS cluster_id,
          CASE
            WHEN profile_conflict THEN 'source_profile_conflict'
            WHEN n_phones = 1 AND phone_n = 1 AND surname_ok AND phone_surname_agree
             AND NOT (n_dobs = 1 AND NOT any_ambiguous AND dob = phone_cluster_dob AND NOT phone_suffix_conflict)
              THEN 'phone_review'
            WHEN n_phones = 1 AND phone_n > 1 THEN 'shared_phone'
            WHEN namedob_n > 1 OR (read1_n > 1) OR (read2_n > 1) THEN 'multiple_candidates'
            WHEN namedob_n = 1 OR read1_n = 1 OR read2_n = 1 THEN 'name_dob_review'
            WHEN surname_ok AND has_mask THEN 'masked_phone'
            WHEN surname_ok AND has_postal_year THEN 'postal_year'
            ELSE NULL
          END AS reason,
          CASE
            WHEN n_phones = 1 AND phone_n = 1 AND surname_ok AND phone_surname_agree
             AND n_dobs = 1 AND NOT any_ambiguous AND dob = phone_cluster_dob
              THEN 'phone|surname|dob'
            WHEN surname_ok AND n_dobs = 1 AND NOT any_ambiguous THEN 'surname|dob'
            WHEN surname_ok AND any_ambiguous THEN 'surname|dob_reading'
            WHEN surname_ok AND has_mask THEN 'masked_phone|surname'
            WHEN surname_ok AND has_postal_year THEN 'surname|postal|birth_year'
            ELSE NULL
          END AS fields_agreed,
          CASE
            WHEN n_dobs = 0 AND NOT any_ambiguous THEN 'dob'
            WHEN NOT surname_ok THEN 'surname'
            ELSE NULL
          END AS fields_missing,
          CASE WHEN n_raw_names = 1 THEN legal_name ELSE NULL END AS legal_name,
          CASE WHEN n_dobs = 1 AND NOT any_ambiguous THEN dob ELSE NULL END AS date_of_birth
        FROM identity.exact_features
        WHERE cohort = 'no_bridge'
        """
    )
    con.execute("UPDATE identity.exact_decision SET reason = NULL WHERE outcome = 'auto'")
    con.execute("UPDATE identity.exact_decision SET fields_agreed = NULL WHERE outcome = 'product_only'")


def _allocate(con: duckdb.DuckDBPyConnection, salt: str) -> None:
    rows = con.execute(
        """
        SELECT source_system, src_customer_ref
        FROM identity.exact_decision
        WHERE outcome IN ('product_only', 'review_pending')
        ORDER BY 1, 2
        """
    ).fetchall()
    golden_file = Path("work/tmp/exact_golden.csv")
    golden_file.parent.mkdir(parents=True, exist_ok=True)
    with golden_file.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        for source_system, src_customer_ref in rows:
            anchor = f"{source_system}:{src_customer_ref}"
            writer.writerow([source_system, src_customer_ref, golden_id(salt, anchor)])
    path = str(golden_file).replace("\\", "/").replace("'", "''")
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.provisional_id (
          source_system VARCHAR, src_customer_ref VARCHAR, golden_id VARCHAR
        )
        """
    )
    if rows:
        con.execute(f"COPY identity.provisional_id FROM '{path}' (HEADER false)")
    golden_file.unlink(missing_ok=True)
    con.execute(
        f"""
        CREATE OR REPLACE TABLE identity.provisional AS
        SELECT p.golden_id, d.source_system, d.src_customer_ref, d.outcome AS identity_status,
               CASE WHEN d.outcome = 'product_only' THEN 'product_only' ELSE 'review' END AS confidence_kind,
               coalesce(d.method, d.outcome) AS method,
               d.legal_name, d.date_of_birth, d.reason, d.fields_agreed, d.fields_missing,
               '{IDENTITY_RULE_VERSION}' AS rule_version
        FROM identity.exact_decision d
        JOIN identity.provisional_id p
          ON p.source_system = d.source_system AND p.src_customer_ref = d.src_customer_ref
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.exact_decision AS
        SELECT d.* EXCLUDE (cluster_id),
               d.cluster_id,
               coalesce(g.golden_id, p.golden_id) AS golden_id,
               CASE
                 WHEN d.outcome = 'auto' THEN 'deterministic_agreement'
                 WHEN d.outcome = 'product_only' THEN 'product_only'
                 ELSE 'review'
               END AS confidence_kind
        FROM identity.exact_decision d
        LEFT JOIN identity.golden g ON g.cluster_id = d.cluster_id AND d.outcome = 'auto'
        LEFT JOIN identity.provisional p
          ON p.source_system = d.source_system AND p.src_customer_ref = d.src_customer_ref
        """
    )


def _attach_accounts(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        INSERT INTO identity.primary_edge
        SELECT d.golden_id, a.account_key, 'primary'
        FROM identity.exact_decision d
        JOIN silver.account a
          ON a.source_system = d.source_system AND a.src_customer_ref = d.src_customer_ref
        WHERE d.golden_id IS NOT NULL
        """
    )
    duplicates = con.execute(
        """
        SELECT count(*) FROM (
          SELECT golden_id, account_key FROM identity.primary_edge
          GROUP BY 1, 2 HAVING count(*) > 1
        )
        """
    ).fetchone()[0]
    if duplicates:
        raise RuntimeError(f"{duplicates} duplicate primary edges after exact rules")
    con.execute(
        """
        INSERT INTO identity.secondary_edge
        SELECT d.golden_id, a.account_key, 'co_borrower'
        FROM silver.account a
        JOIN identity.exact_decision d
          ON d.source_system = 'LENDING' AND d.src_customer_ref = a.co_borrower_ref
        WHERE a.family = 'loan'
          AND d.golden_id IS NOT NULL
          AND a.co_borrower_ref <> a.src_customer_ref
        UNION ALL
        SELECT d.golden_id, a.account_key, 'joint_holder'
        FROM silver.account a
        JOIN identity.exact_decision d
          ON d.source_system = 'DEPOSITS' AND d.src_customer_ref = a.joint_holder_ref
        WHERE a.family = 'deposit'
          AND d.golden_id IS NOT NULL
          AND a.joint_holder_ref <> a.src_customer_ref
        """
    )


def _holdout(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        CREATE OR REPLACE TABLE identity.holdout_exact AS
        SELECT
          source_system,
          bridge_cluster,
          CASE
            WHEN n_phones = 1 AND phone_n = 1 AND surname_ok AND phone_surname_agree
             AND n_dobs = 1 AND NOT any_ambiguous AND dob = phone_cluster_dob
             AND NOT phone_suffix_conflict
             AND (namedob_n IS NULL OR namedob_n <> 1 OR namedob_cluster = phone_cluster)
              THEN phone_cluster
            WHEN surname_ok AND n_dobs = 1 AND NOT any_ambiguous AND namedob_n = 1
             AND NOT namedob_suffix_conflict
             AND (n_phones = 0 OR phone_on_namedob)
             AND NOT (n_phones = 1 AND phone_n = 1 AND phone_cluster IS DISTINCT FROM namedob_cluster)
              THEN namedob_cluster
            ELSE NULL
          END AS exact_cluster
        FROM identity.exact_features
        WHERE cohort = 'holdout'
        """
    )


def _holdout_summary(con: duckdb.DuckDBPyConnection) -> list[dict]:
    rows = con.execute(
        """
        SELECT source_system,
               count(*) AS people,
               count(*) FILTER (WHERE exact_cluster IS NOT NULL) AS auto_links,
               count(*) FILTER (WHERE exact_cluster = bridge_cluster) AS agreed,
               count(*) FILTER (WHERE exact_cluster IS NOT NULL AND exact_cluster <> bridge_cluster) AS disagreed
        FROM identity.holdout_exact
        GROUP BY 1
        ORDER BY 1
        """
    ).fetchall()
    return [
        {
            "source_system": row[0],
            "people": int(row[1]),
            "auto_links": int(row[2]),
            "agreed": int(row[3]),
            "disagreed": int(row[4]),
        }
        for row in rows
    ]
