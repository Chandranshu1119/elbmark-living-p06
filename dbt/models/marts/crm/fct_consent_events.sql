-- One row per email consent event with its change versus the previous state.
select * from {{ ref('int_consent_events') }}
