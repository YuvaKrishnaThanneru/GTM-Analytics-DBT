select u.account_id, a.region, a.segment, u.usage_date, u.credits_consumed, u.usage_usd, u.contract_id
from {{ ref('int_daily_usage_clean') }} u
join {{ ref('dim_accounts') }} a using (account_id)
