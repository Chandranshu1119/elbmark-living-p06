# Tracking setup

- GTM container: `GTM-WXMGRHCV` (web), GA4 measurement ID `G-M9T0BLXBNY`
- `elbmark-gtm-container.json`: importable container (Google tag is set up in the GTM UI; this file adds two GA4 event tags (shop events, generate_lead), custom-event triggers and dataLayer variables. Import with Merge, not Overwrite)
- Events pushed by the shop: view_item_list, select_item, view_item, add_to_cart, remove_from_cart, view_cart, begin_checkout, add_shipping_info, add_payment_info, payment_failed, purchase, generate_lead, search, view_promotion, select_promotion
- Custom parameters: customer_type, quote_id, lead_source, search_term, page_type, payment_type, error_reason
- Consent Mode v2: analytics_storage defaults to denied until the visitor accepts the banner

## Test mode
In the browser console on the live site run `localStorage.setItem("elbmark_debug","1")`. It turns on GA4 DebugView and records every outgoing GA4 request in `sessionStorage.__cap`. Remove with `localStorage.removeItem("elbmark_debug")`.
