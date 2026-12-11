-- Valid usage only, priced at the contract rate.
select u.account_id, u.usage_date, u.credits_consumed,
       u.credits_consumed * c.price_per_credit_usd as usage_usd, c.contract_id
from {{ ref('stg_daily_usage') }} u
join {{ ref('stg_contracts') }} c
  on c.account_id = u.account_id and u.usage_date between c.start_date and c.end_date
where u.is_valid
