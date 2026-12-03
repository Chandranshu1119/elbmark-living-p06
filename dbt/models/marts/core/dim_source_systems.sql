-- Source systems the synthetic extract imitates (lineage reference for analysts).
select source_system_id, source_system_name, scope_description, origin
from {{ ref('stg_source_systems') }}
