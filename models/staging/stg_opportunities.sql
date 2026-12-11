-- One row per opportunity: the CRM sync occasionally writes the same opportunity twice.
with ranked as (
    select *, row_number() over (partition by opportunity_id order by _loaded_at desc) as rn
    from {{ source('raw', 'opportunities') }}
)
select opportunity_id, account_id, owner_rep_id, opportunity_type, stage,
       cast(amount_usd as double) as amount_usd,
       cast(created_date as date) as created_date, cast(close_date as date) as close_date
from ranked where rn = 1
