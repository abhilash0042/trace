# Data quality report

Release `layer1-asof-2026-09-28-r2`. Business date 2026-09-28.

Gate A is the publication check. Gate B (historical features) and contact scheduling are off.

## Measured rules

| Rule | Severity | Affected | Handling |
|---|---|---|---|
| DQ-001 | critical | 68162322 | Pinned catalog matched at bronze. This publish did not rescan all 31 tables. |
| DQ-004 | advisory | 0 | Conflicting balances at one account-date are quarantined. Repairs stay in id_repair. |
| DQ-005 | advisory | 2818 | One-edit repairs are in id_repair. Two or more candidates are in review. Cases with no candidate stay quarantined. |
| DQ-008 | advisory | 19359 | Trailing-X repairs that match one owned case are in id_repair. |
| DQ-012 | advisory | 313554 | Inbound contacts are not attempts. System and internal rows are not attempts. A blank direction stays null. |
| DQ-013 | advisory | 207340 | Null days past due stay null. |
| DQ-019 | advisory | 246261 | Empty or out-of-range scores stay null. The source has no DFI-0812 column, so that flag stays null. |
| DQ-032 | advisory | 541604 | no_history means unknown. It is not stored as zero salary. |
| RECON-CONTACT | critical | 19359 | Attached contacts plus review plus quarantined contacts equal the source file. |
| RECON-PROMISE | critical | 1667 | Attached promises plus review plus quarantined promises equal the source file. |
| MONEY-CARD | critical | None | Card balance CAD 726875516.93. |
| MONEY-OVERDUE | critical | None | Linked open overdue 78520843.19; unlinked open overdue 6404.69. |
| DQ-027 | advisory | 20779 | n_hour_repaired is this count rolled to the customer. Link-paid SMS is not a payment. |
| DQ-028 | advisory | 12871 | SMS delivery and link-paid stay separate. Link-paid is telemetry, not a ledger payment. |
| OFFER | advisory | 11857 | An active plan needs one program version covering the offer time. Zero or several versions are in review. Zero on the customer row means none were found. |
| EVENT-DISPOSITION | advisory | 0 | A contact, promise, note, or transcript whose customer and case are different Golden IDs is in review. It is not attached to the case id. |
| OPEN-BOOK | advisory | 96000 | Open book is an empty outcome. case_status = open is a different count. |
| DFI-0812 | advisory | 0 | The bureau file has no DFI-0812 column. bureau_dfi0812_flag stays null. |
| NOT-MEASURED | advisory | None | DQ-002, DQ-003, DQ-006, DQ-007, DQ-009, DQ-010, DQ-011, DQ-014, DQ-015, DQ-016, DQ-017, DQ-018, DQ-020 through DQ-026, and DQ-029 through DQ-031 were not measured in this release. |

## Income

People with no salary history are `no_history`. The month counts on those rows are empty, not zero.

```
{
  "stale": 96917,
  "fresh_no_gap": 209683,
  "no_history": 541604,
  "fresh_gap": 193400
}
```

## History products

```
{
  "account_state": 12569692,
  "state_conflicts": 0,
  "transactions": 12401924,
  "statements": 7531283,
  "instalments": 14832472,
  "bureau_state": 4679562,
  "salary_months": 6000000,
  "observations": 18569692,
  "quarantine": 32179
}
```
