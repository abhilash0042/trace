# Aggregate patterns shown in the prototype

These figures come from the team's prior complete-data analysis in Colab, summarized in `BUILD-05-Hidden-Patterns-and-Correlations.md`. The frontend contains aggregate statistics only, not customer records. Dataset: `nuxsh/maple-collections-hackathon`, revision `40f1331762b2bd6b38a8c9ac4b5d6dfbf0a50b11`, business snapshot 2026-09-28.

## Promise creation channel

Population: resolved promises (kept, partially kept, broken), excluding open and cancelled records from the outcome denominator.

| Comparison | Web episodes | Call episodes | Web broken % | Call broken % |
|---|---:|---:|---:|---:|
| Raw channel rates | 6,071 | 172,161 | 33.932 | 43.493 |
| Standardized shared support | 5,607 | 138,995 | 34.993 | 40.080 |

Adjustment: product × DPD band × prior-break group × policy/time epoch, 32 shared strata with at least 20 episodes per channel per stratum. The adjusted web-minus-call difference is −5.086 percentage points; displayed rates are rounded. These populations differ, so the reduction in the displayed gap is illustrative of composition effects, not a causal decomposition.

Promise-creation channel is not the outreach channel. Customers choose channels; residual selection and negotiated terms remain. Repeated promises are not independent customers. Distinct-person counts and uncertainty intervals were not retained in the displayed aggregates; no confidence intervals or customer-specific effects are invented.

## Prior broken promises

One prior break versus none: raw broken-promise rate difference +10.6185 points. Standardization by product, DPD band, epoch and channel (89 shared strata, 28,516 one-prior episodes and 155,151 zero-prior episodes) produces 40.589% versus 41.722%, a −1.133-point difference. This is a descriptive composition reversal, not proof that a prior broken promise improves repayment.

## Planned customer-level comparison

This frontend does not claim these global groups are matched peers of its synthetic cases. Real peer matching should use pre-action features, account/product/stage and time context, report episodes and distinct people, show coverage, avoid matching on the treatment under comparison, and disclose sparse support. Quarterly account snapshots must not be rendered as invented daily trajectories.
