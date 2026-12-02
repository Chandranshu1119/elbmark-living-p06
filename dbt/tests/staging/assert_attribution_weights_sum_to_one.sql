select order_id, model, sum(weight) as total_weight
from {{ ref('stg_marketing_attribution') }}
group by 1, 2
having abs(sum(weight) - 1) > 0.001
