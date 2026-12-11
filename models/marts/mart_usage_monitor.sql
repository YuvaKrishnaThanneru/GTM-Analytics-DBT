-- Daily credits by region with a 28-day baseline; flags days far outside the normal range.
with daily as (
    select region, usage_date, sum(credits_consumed) as credits
    from {{ ref('fct_daily_consumption') }} group by 1, 2
), filled as (
    select r.region, d.usage_date, coalesce(x.credits, 0) as credits
    from (select distinct region from daily) r
    cross join (select distinct usage_date from daily) d
    left join daily x using (region, usage_date)
), stats as (
    select *, avg(credits) over w as baseline, stddev_samp(credits) over w as sd, count(*) over w as n_prior
    from filled
    window w as (partition by region, dayofweek(usage_date) >= 5 order by usage_date rows between 28 preceding and 1 preceding)
)
select region, usage_date, credits, baseline, sd,
       (credits - baseline) / nullif(sd, 0) as z_score,
       n_prior >= 8 and abs((credits - baseline) / nullif(sd, 0)) > 4 as is_anomaly
from stats
