-- 'Earned' funding is positive and has no return item; 'Reversed' funding is negative and tied to a return item.
select funding_id, event_type, amount_cents, return_item_id
from {{ ref('stg_supplier_funding') }}
where (event_type = 'Earned' and (amount_cents <= 0 or return_item_id is not null))
   or (event_type = 'Reversed' and (amount_cents >= 0 or return_item_id is null))
