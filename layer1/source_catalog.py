"""Expected release catalog. Counts are regression checks, not repaired targets."""

from __future__ import annotations

# table, relative path, kind, expected rows
CATALOG: list[tuple[str, str, str, int]] = [
    ("customers", "data/customers.csv", "csv", 1_020_000),
    ("card_accounts", "data/card_accounts.csv", "csv", 660_000),
    ("loan_accounts", "data/loan_accounts.csv", "csv", 404_500),
    ("deposit_accounts", "data/deposit_accounts.csv", "csv", 780_000),
    ("collections_cases", "data/collections_cases.csv", "csv", 367_229),
    ("contact_history", "data/contact_history.csv", "csv", 2_688_337),
    ("promises_to_pay", "data/promises_to_pay.csv", "csv", 238_815),
    ("agent_notes", "data/agent_notes.csv", "csv", 760_594),
    ("call_transcripts", "data/call_transcripts.csv", "csv", 25_000),
    ("voice_samples", "data/voice_samples.csv", "csv", 2_000),
    ("external", "data/external.csv", "csv", 1_000_000),
    ("loan_instalments", "data/loan_instalments", "parquet", 14_832_472),
    ("transactions", "data/transactions", "parquet", 12_401_924),
    ("card_statements", "data/card_statements", "parquet", 7_531_283),
    ("account_monthly_snapshot", "data/account_monthly_snapshot", "parquet", 12_569_692),
    ("bureau_history", "data/bureau_history", "parquet", 4_679_562),
    ("salary_credit_history", "data/salary_credit_history", "parquet", 6_000_000),
    ("model_scores", "data/model_scores.csv", "csv", 1_718_841),
    ("offers", "data/offers.csv", "csv", 40_767),
    ("metric_definitions", "data/metric_definitions.csv", "csv", 15),
    ("benchmark_questions", "data/benchmark_questions.csv", "csv", 35),
    ("reference_documents", "data/reference_documents.csv", "csv", 19),
    ("hardship_programs", "data/hardship_programs.csv", "csv", 18),
    ("qa_checklist", "data/qa_checklist.csv", "csv", 10),
    ("agents", "data/agents.csv", "csv", 1_000),
    ("case_assignment_history", "data/case_assignment_history.csv", "csv", 423_830),
    ("agent_shifts", "data/agent_shifts.csv", "csv", 15_317),
    ("channel_capacity", "data/channel_capacity.csv", "csv", 287),
    ("ops_events", "data/ops_events.csv", "csv", 6),
    ("geo_reference", "data/geo_reference.csv", "csv", 656),
    ("code_lookups", "data/code_lookups.csv", "csv", 113),
]

EXPECTED_TOTAL_ROWS = 68_162_322
