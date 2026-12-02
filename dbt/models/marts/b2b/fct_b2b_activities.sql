-- One row per B2B sales automation activity with its compliance checks. Payload JSON is kept for drill-down.
select
  activity_id, account_id, contact_id, opportunity_id, activity_type, status,
  status = 'Blocked' as is_blocked,
  occurred_at, occurred_at_local, occurred_date,
  execution_id, consent_checked, suppression_checked, human_approval, source, payload_json
from {{ ref('stg_b2b_activities') }}
