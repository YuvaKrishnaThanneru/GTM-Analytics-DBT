{{ config(severity='warn') }}
-- Days where a region's usage is far outside its normal range (pipeline gaps or spikes).
select region, usage_date, credits, baseline, z_score from {{ ref('mart_usage_monitor') }} where is_anomaly
