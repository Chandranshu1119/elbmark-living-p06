-- Rules and assumptions the dataset follows. Read these before interpreting any metric.
select rule_id, domain, rule_type, rule_text, basis
from {{ ref('stg_scenario_rules') }}
