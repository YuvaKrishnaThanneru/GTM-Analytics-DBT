# GTM analytics readout

*Simulated data for a consumption-priced data platform: 600 accounts, 40 reps, 2,400 opportunities, 761 contracts and 100K+ days of product usage. It shows the modeling and monitoring, not real company results.*

## Pipeline coverage for next quarter
| Region | Quarterly quota | Open pipeline | Coverage |
|---|---|---|---|
| APJ | $3.0M | $6.5M | 2.2x |
| EMEA | $4.5M | $11.3M | 2.5x |
| NA | $7.5M | $13.7M | 1.8x |

## Win rates (closed opportunities)
| Region | Closed | Win rate |
|---|---|---|
| APJ | 344 | 36% |
| EMEA | 477 | 40% |
| NA | 955 | 48% |

## Contract burn at today's pace
| Status | Contracts | Committed spend |
|---|---|---|
| Likely to run out early (expansion) | 344 | $52.7M |
| On pace | 123 | $21.9M |
| Under-using (renewal risk) | 124 | $19.2M |

## Data quality: what the tests caught on this run
20 tests passed and 4 raised warnings, each pointing at a real problem in the source data:

| Test | Rows flagged |
|---|---|
| `source_unique_raw_opportunities_opportunity_id` | 12 |
| `non_negative_stg_daily_usage_credits_consumed` | 9 |
| `assert_closed_won_has_amount` | 6 |
| `assert_no_usage_anomalies` | 3 |

Warnings don't stop the build: staging removes the duplicates and the invalid usage rows, and the failing rows are stored in the audit schema for the source owners.
