select rep_id, rep_name, region, team, cast(annual_quota_usd as double) as annual_quota_usd
from {{ source('raw', 'reps') }}
