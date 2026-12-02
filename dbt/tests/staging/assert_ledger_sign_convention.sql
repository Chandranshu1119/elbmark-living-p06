-- Revenue-like components are >= 0, cost-like components are <= 0 (signs are built into the ledger).
-- SUPPLIER_FUNDING is signed both ways (earned > 0, reversed on return < 0) and is checked separately below.
select ledger_id, component, amount_cents
from {{ ref('stg_commerce_ledger') }}
where (component in ('MERCH_REVENUE', 'SHIPPING_REVENUE', 'COGS_RECOVERY') and amount_cents < 0)
   or (component in ('PRODUCT_COGS', 'PAYMENT_FEES', 'FULFILLMENT', 'MARKETING',
                     'RETURN_CREDIT_MERCH', 'RETURN_CREDIT_SHIPPING', 'RETURN_PROCESSING') and amount_cents > 0)
