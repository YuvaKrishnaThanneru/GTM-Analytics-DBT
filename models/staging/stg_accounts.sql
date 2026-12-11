select account_id, account_name, segment, region, industry, cast(created_at as date) as created_at, owner_rep_id
from {{ source('raw', 'accounts') }}
