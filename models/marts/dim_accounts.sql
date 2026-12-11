select a.account_id, a.account_name, a.segment, a.region, a.industry, a.created_at,
       a.owner_rep_id, r.rep_name as owner_rep_name, r.team as owner_team,
       min(c.start_date) as first_contract_date,
       coalesce(sum(case when date '2026-11-30' between c.start_date and c.end_date then c.committed_usd end), 0) as active_commit_usd
from {{ ref('stg_accounts') }} a
left join {{ ref('stg_reps') }} r on r.rep_id = a.owner_rep_id
left join {{ ref('stg_contracts') }} c on c.account_id = a.account_id
group by all
