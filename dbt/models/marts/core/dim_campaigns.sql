-- One row per campaign with its channel (EUR budget).
select
  c.campaign_id, c.campaign_name, c.utm_campaign, c.objective,
  c.starts_on, c.ends_on, {{ cents_to_eur('c.budget_cents') }} as budget_eur,
  c.channel_id, ch.channel_name, ch.channel_class, ch.assumed_conversion as channel_assumed_conversion
from {{ ref('stg_campaigns') }} c
join {{ ref('stg_channels') }} ch using (channel_id)
