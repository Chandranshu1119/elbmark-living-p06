# Elbmark Living demo shop (P06)

A static site (no build step, no dependencies) with two jobs:

1. **Demo shop** (`index.html`): a multi-page storefront with no payments that pushes GA4 e-commerce events to `dataLayer`.

Elbmark Living is a fictional company. All project data is synthetic.

## Files

| Path | Purpose |
| --- | --- |
| `index.html`, `shop.html`, `product.html`, `cart.html`, `checkout.html`, `confirmation.html`, `business.html` | Shop pages |
| `privacy.html` | Imprint and privacy notice (template, fill in the brackets) |
| `assets/js/config.js` | **Edit this**: Tag Manager ID, repo link, dashboard link |
| `assets/js/consent.js` | Consent Mode v2 defaults and conditional Tag Manager loading |
| `assets/js/shop.js` | Catalogue, cart, checkout, B2B quote form, event console |
| `assets/js/site.js` | Consent banner and shared links |

## Run it locally

```bash
python -m http.server 8000
# open http://localhost:8000
```

Open the shop and click around. The event console works without any Google account.

## Publish on GitHub Pages

1. Create a public repository, for example `p06-elbmark-commerce-analytics`, and push these files to `main`.
2. Repository **Settings > Pages**: source "Deploy from a branch", branch `main`, folder `/ (root)`.
3. The site appears at `https://<user>.github.io/<repo>/`. All links are relative, so a project subpath works.
4. Put the repository URL into `assets/js/config.js` (`repoUrl`).

## Switch on tracking

### 1. Google Tag Manager

1. Create a container (type **Web**) and copy its ID (`GTM-XXXXXXX`) into `assets/js/config.js`.
2. **Variables**: create Data Layer Variables `customer_type`, `payment_type`, `page_type`, and `lead_source`.
3. **Tag 1, GA4 Configuration (or Google tag)**: Measurement ID of your GA4 stream, trigger "Initialization - All Pages".
4. **Trigger**: Custom Event, event name matches regex
   `^(view_item_list|select_item|view_item|add_to_cart|remove_from_cart|view_cart|begin_checkout|add_payment_info|purchase|generate_lead)$`
5. **Tag 2, GA4 Event**: Event Name `{{Event}}`, tick **Send Ecommerce data** (source: Data Layer), add event parameters `customer_type`, `payment_type`, `lead_source` from the variables above. Use the trigger from step 4.
6. Under **Admin > Container Settings**, enable the built-in consent overview and make sure both tags use **Built-in consent checks**: GA tags need `analytics_storage`.
7. Use **Preview** (Tag Assistant) and check each event fires, and that nothing fires until you click "Allow analytics". Publish.

### 2. GA4

1. Create a property and a **Web data stream** for your GitHub Pages URL.
2. **Admin > Data display > Custom definitions**: add event-scoped dimensions `customer_type`, `payment_type`, `lead_source`.
3. **Admin > Events**: mark `purchase` and `generate_lead` as key events.
4. **Admin > Data collection and modification > Data retention**: choose 14 months if allowed.
5. **Admin > Product links > BigQuery links**: link project `project-f7c3b2b3-28fe-443e-b14`, choose an **EU** location, enable **Daily** export (streaming is billed). Name the dataset `ga4_raw` after the first export appears (GA4 creates `analytics_<property_id>`).
6. Test with **DebugView** (Admin > DebugView) while Tag Assistant preview is on.

The export only collects from the day it is enabled. It does not backfill.

## What each event carries

Events: page_view, view_item_list, select_item, view_item, add_to_cart, remove_from_cart, view_cart, begin_checkout, add_payment_info, purchase, generate_lead. `customer_type` is `b2c` for shop events and `b2b` for `generate_lead`.

## Privacy and legal checklist (Germany)

This is a checklist, not legal advice.

- [ ] Fill the **Impressum** in `privacy.html` (name, address, email). A public site with a German owner needs it.
- [ ] Keep the consent banner: analytics stays denied until the visitor allows it, and "Decline" is as easy as "Allow".
- [ ] Do not add Google Fonts, embedded maps or videos from the CDN without a consent step. They contact third parties on load.
- [ ] Decide whether to keep the GA4 retention at 2 or 14 months and state it in the privacy notice.
- [ ] Keep the demo shop free of real personal data: no name, address, email or payment fields.
- [ ] Mention in the privacy notice any other service you add later.

## Quality checks before you share the link

- Run Lighthouse in Chrome (Accessibility, Best Practices, SEO). The site is built to score in the high 90s without changes.
- Keyboard test: Tab through the shop, open and close the dialogs with Escape.
- Tag Assistant: confirm no Google requests happen before consent when using a container.
- Replace the placeholder repository and dashboard links.

## Fonts

Archivo and Source Serif 4 are self-hosted in `assets/fonts/` under the SIL Open Font License 1.1. No request goes to Google Fonts.

## Test links for campaign traffic

GA4 reads UTM parameters on its own, so any link with them will show a source and medium. The email offer (promotion `CRM-JUL25`) is applied when the link carries `promo=CRM-JUL25`:

```
index.html?utm_source=email&utm_medium=crm&utm_campaign=crm_jul25&promo=CRM-JUL25
index.html?utm_source=google&utm_medium=cpc&utm_campaign=brand_search
index.html?utm_source=instagram&utm_medium=paid_social&utm_campaign=spring_fitness
```

## Extra events

`view_promotion`, `select_promotion`, `add_shipping_info`, `payment_failed` (choose "Card, simulate a decline" at checkout) and `generate_lead` with a `quote_id`.

## Catalogue

`assets/js/products.js` holds all 180 rows of the project's `products` table and its 6 categories (name, brand, price in cents, launch month). Prices, names and brands are unchanged from BigQuery. The product drawings in `assets/js/art.js` are generic shapes chosen by product type.

## Product images
Every product uses a generated studio-style illustration (dark backdrop, reflective tabletop) from `assets/js/art.js`. No photos are bundled.
