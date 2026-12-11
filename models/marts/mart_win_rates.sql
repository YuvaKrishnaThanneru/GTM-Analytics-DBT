select region, segment, opportunity_type,
       count(*) filter (where is_closed) as closed_opportunities,
       avg(case when is_won then 1.0 else 0.0 end) filter (where is_closed) as win_rate,
       median(days_in_pipeline) filter (where is_won) as median_days_to_win,
       sum(amount_usd) filter (where is_won) as won_usd
from {{ ref('fct_opportunities') }}
group by all
