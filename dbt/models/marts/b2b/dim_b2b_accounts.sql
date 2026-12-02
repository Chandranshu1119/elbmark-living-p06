-- One row per B2B account with contact coverage and pipeline totals (EUR). Contact names/emails are not exposed.
with contacts as (
  select account_id, count(*) as contacts, countif(consent) as consented_contacts,
         countif(suppressed) as suppressed_contacts, countif(verified) as verified_contacts
  from {{ ref('stg_b2b_contacts') }} group by 1
),
pipe as (
  select account_id, count(*) as opportunities, countif(is_won) as won_opportunities,
         sum(order_net_revenue_cents) as won_net_revenue_cents
  from {{ ref('int_b2b_pipeline') }} group by 1
)
select
  a.account_id, a.account_name, a.status as account_status, a.sector, a.region, a.created_on,
  coalesce(c.contacts, 0) as contacts, coalesce(c.consented_contacts, 0) as consented_contacts,
  coalesce(c.suppressed_contacts, 0) as suppressed_contacts, coalesce(c.verified_contacts, 0) as verified_contacts,
  coalesce(p.opportunities, 0) as opportunities, coalesce(p.won_opportunities, 0) as won_opportunities,
  {{ cents_to_eur('coalesce(p.won_net_revenue_cents, 0)') }} as won_net_revenue_eur
from {{ ref('stg_b2b_accounts') }} a
left join contacts c using (account_id)
left join pipe p using (account_id)
