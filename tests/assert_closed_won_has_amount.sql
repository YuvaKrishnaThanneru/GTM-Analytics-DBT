{{ config(severity='warn') }}
-- A won deal without an amount breaks bookings and quota attainment.
select opportunity_id, account_id, close_date from {{ ref('fct_opportunities') }}
where is_won and amount_usd is null
