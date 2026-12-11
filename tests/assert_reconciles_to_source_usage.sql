-- Source-to-target: valid usage in the raw feed equals usage in the consumption fact (for in-contract days).
with src as (
    select sum(u.credits_consumed) as credits
    from {{ ref('stg_daily_usage') }} u
    join {{ ref('stg_contracts') }} c on c.account_id = u.account_id and u.usage_date between c.start_date and c.end_date
    where u.is_valid
), tgt as (select sum(credits_consumed) as credits from {{ ref('fct_daily_consumption') }})
select src.credits, tgt.credits from src, tgt where abs(src.credits - tgt.credits) > 0.01
