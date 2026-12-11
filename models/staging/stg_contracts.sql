select contract_id, account_id, cast(start_date as date) as start_date, cast(end_date as date) as end_date,
       cast(committed_usd as double) as committed_usd, cast(price_per_credit_usd as double) as price_per_credit_usd
from {{ source('raw', 'contracts') }}
