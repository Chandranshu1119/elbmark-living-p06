# Tracking setup

- GTM container: `GTM-WXMGRHCV` (web), GA4 measurement ID `G-M9T0BLXBNY`
- `elbmark-gtm-container.json`: importable container (Google tag is set up in the GTM UI; this file adds the GA4 event tag, custom-event trigger and dataLayer variables)
- Events pushed by the shop: view_item_list, select_item, view_item, add_to_cart, remove_from_cart, view_cart, begin_checkout, add_shipping_info, add_payment_info, payment_failed, purchase, generate_lead, search, view_promotion, select_promotion
- Custom parameters: customer_type, quote_id, lead_source, search_term, page_type, payment_type, error_reason
- Consent Mode v2: analytics_storage defaults to denied until the visitor accepts the banner
