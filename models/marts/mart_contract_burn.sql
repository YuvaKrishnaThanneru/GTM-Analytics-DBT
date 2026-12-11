-- How fast each active contract is being used, and when it runs out at the last 30 days' pace.
with c as (
    select * from {{ ref('stg_contracts') }} where date '2026-11-30' between start_date and end_date
), used as (
    select contract_id, sum(usage_usd) as consumed_usd,
           sum(usage_usd) filter (where usage_date > date '2026-10-31') / 30 as daily_usd_last_30
    from {{ ref('fct_daily_consumption') }} group by 1
)
select c.contract_id, c.account_id, a.region, a.segment, c.start_date, c.end_date, c.committed_usd,
       coalesce(u.consumed_usd, 0) as consumed_usd,
       coalesce(u.consumed_usd, 0) / c.committed_usd as pct_consumed,
       date_diff('day', c.start_date, date '2026-11-30') / date_diff('day', c.start_date, c.end_date) as pct_of_term_elapsed,
       case when coalesce(u.daily_usd_last_30, 0) > 0
            then date '2026-11-30' + cast((c.committed_usd - coalesce(u.consumed_usd, 0)) / u.daily_usd_last_30 as integer) end as projected_run_out_date,
       case when coalesce(u.daily_usd_last_30, 0) = 0 then 'No recent usage'
            when date '2026-11-30' + cast((c.committed_usd - coalesce(u.consumed_usd, 0)) / u.daily_usd_last_30 as integer) < c.end_date - 30 then 'Likely to run out early (expansion)'
            when coalesce(u.consumed_usd, 0) + u.daily_usd_last_30 * date_diff('day', date '2026-11-30', c.end_date) < 0.8 * c.committed_usd then 'Under-using (renewal risk)'
            else 'On pace' end as burn_status
from c join {{ ref('dim_accounts') }} a using (account_id)
left join used u using (contract_id)
