-- Non-marketing item entries equal the ledger's order-linked rows; allocated marketing equals ledger MARKETING.
with l as (
  select sum(if(component != 'MARKETING', amount_cents, 0)) as non_mkt, sum(if(component = 'MARKETING', amount_cents, 0)) as mkt
  from {{ ref('stg_commerce_ledger') }}
),
e as (
  select sum(if(component != 'MARKETING', amount_cents, 0)) as non_mkt, sum(if(component = 'MARKETING', amount_cents, 0)) as mkt
  from {{ ref('int_item_ledger_entries') }}
)
select l.non_mkt, e.non_mkt, l.mkt, e.mkt from l, e
where l.non_mkt != e.non_mkt or l.mkt != e.mkt
