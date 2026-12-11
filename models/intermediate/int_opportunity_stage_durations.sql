-- Days spent in each stage, from the CRM stage history.
select opportunity_id, stage, changed_at,
       date_diff('day', changed_at, lead(changed_at) over (partition by opportunity_id order by changed_at)) as days_in_stage
from {{ ref('stg_opportunity_history') }}
