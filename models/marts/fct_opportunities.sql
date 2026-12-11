with durations as (
    select opportunity_id, sum(days_in_stage) as days_in_pipeline from {{ ref('int_opportunity_stage_durations') }} group by 1
)
select o.opportunity_id, o.account_id, o.owner_rep_id, a.region, a.segment, o.opportunity_type, o.stage, o.amount_usd,
       o.created_date, o.close_date,
       o.stage in ('Closed Won', 'Closed Lost') as is_closed,
       o.stage = 'Closed Won' as is_won,
       date_trunc('quarter', o.close_date) as close_quarter,
       d.days_in_pipeline
from {{ ref('stg_opportunities') }} o
join {{ ref('dim_accounts') }} a using (account_id)
left join durations d using (opportunity_id)
