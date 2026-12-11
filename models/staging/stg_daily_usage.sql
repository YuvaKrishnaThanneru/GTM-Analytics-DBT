select account_id, cast(usage_date as date) as usage_date, cast(credits_consumed as double) as credits_consumed,
       credits_consumed >= 0 as is_valid
from {{ source('raw', 'daily_usage') }}
