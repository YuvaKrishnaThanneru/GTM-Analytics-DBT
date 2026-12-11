-- Next quarter's open pipeline vs. one quarter of quota, by region. Coverage of 3x is a common planning bar.
with quota as (
    select region, sum(annual_quota_usd) / 4 as quarterly_quota_usd from {{ ref('stg_reps') }} group by 1
), pipe as (
    select region, sum(amount_usd) as open_pipeline_usd, count(*) as open_opportunities
    from {{ ref('fct_opportunities') }}
    where not is_closed and close_quarter = date '2027-01-01'
    group by 1
)
select q.region, q.quarterly_quota_usd, coalesce(p.open_pipeline_usd, 0) as open_pipeline_usd, coalesce(p.open_opportunities, 0) as open_opportunities,
       coalesce(p.open_pipeline_usd, 0) / q.quarterly_quota_usd as coverage_ratio
from quota q left join pipe p using (region)
