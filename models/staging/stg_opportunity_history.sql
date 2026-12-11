select opportunity_id, stage, cast(changed_at as timestamp) as changed_at
from {{ source('raw', 'opportunity_history') }}
