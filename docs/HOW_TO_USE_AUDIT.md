# How to Use audit and implementation report

Source review: 31 December 2026. Scope: current frontend pages/actions, route inventory, product/variant mapping, inventory and price routines, entitlements, scheduler, order supplier adapter, OAuth/session/renewal and notifications. No production mutations, app release, submission, buyer purchase or payment were performed.

## Delivered

- Replaced old guide content with the requested 21 sections in `frontend/how-to-use.html`; generated into the shared `index.html` for standalone and embedded deployments.
- Added complete import and order walkthroughs, SKU/location inventory illustration, stock-state distinctions, scheduler intervals, pricing/locks, plan access, multi-store ownership, CSV limitations and 14 cause/action/recovery troubleshooting entries.
- Added fourteen locally captured screenshots from current markup/renderers. Each is visibly labelled as fictional example data. Coverage includes orders, inventory, importing, sign-in, Shopify/AliExpress connection, store selection, awaiting stock, old-product mapping and notifications/preferences. No customer details, tokens or credentials were used.
- Source capture script: `frontend/capture_guide.py`; provenance: `frontend/guide-images/current/manifest.json`. These are UI captures, not proof of live functionality.
- Kept search, collapsible sections, section links, image enlargement and checklist. Added no-results feedback and active-section accessibility state; removed repeated navigation filtering and stale custom-app instructions.
- Replaced unused legacy JSON tutorial prose with a section index; HTML remains authoritative. Seven inspected existing screenshots illustrate plans, imported products, variant editing/mapping, markup, locks and supplier remapping. Captions identify these reference captures; obsolete developer-key connection screens are excluded.
- Restored the original YouTube walkthrough at the owner's request, above the guide sections. It opens in a new tab and notes that the video may differ from the current app. Playback and current workflow accuracy could not be independently verified.
- Created separate private reviewer preparation/submission instructions, containing no credentials.

## Implementation evidence

| Area | Source checked | Result reflected in guide |
|---|---|---|
| Shopify login | `shopify_session.py`, `shopify_exchange.py`, frontend session wrapper | Signed session expiry/audience/destination/issuer checks; refresh/reopen guidance, no security bypass |
| Buyer OAuth | `aliexpress_oauth.py`, `auth.py`, `aliexpress_refresh.py`, callback routes | User-bound state/token, app-key and buyer identity checks, same-store return, renew/reconnect |
| Plans | `subscriptions.py`, `billing.py`, plan rendering | Free 25/first 5, Growth chosen 5, Pro; store scope and billing verification |
| Import | `doFetch`, `importOne`, `checkImportResult`, `operations.py`, `build_supplier_options` | Numeric ID input, duplicate/uncertain recovery, option safety checks |
| Pricing | markup route, price adjustment functions, variant editor | Supplier-based rule, locked variant distinction, manual mode |
| Inventory | `update_shopify_product_inventory_with_skus`, location helpers, inventory panel | Explicit SKU verification, stock unknown vs zero, current location behavior and known caveats |
| Scheduling | `operations.py:start_scheduler` | Product jobs hourly; queue 30 minutes; order 10 minutes; webhook 1 minute; token maintenance 1 minute/30 seconds |
| Orders | `orders.py`, `order_supplier.py`, `orders.js` | Manual purchase path, quotes/expiry, link prerequisites, separate payments, confirmed item fulfillment |
| Report | `orders.py:profit_report`, `downloadOrderReport` | Up to 5,000 store items, currencies separate, estimates, no list filter propagation |
| Notifications | preferences/routes, `_notify_product_changes` | Read status separate from remediation, pause/restock preferences |

## Underlying application findings — not silently fixed by tutorial edits

1. **Inventory mapping safety:** `shopify.py:update_shopify_product_inventory_with_skus` falls back from supplier SKU metafields to normalized labels, then row index. Duplicate labels or reordered/changed supplier SKUs can update the wrong variant. Recommended: require verified unique SKU identity for existing variants, return explicit unmapped results and cover reorder/duplicate/warehouse cases before enabling broad automation. Guide instructs explicit mapping and verification, not reliance on the fallback.
2. **Location allocation:** the same routine selects an active stocked location and zeroes this item's other stocked locations. This can overwrite independently held merchant inventory. Recommended: explicit per-store supplier fulfillment location and opt-in zeroing, with multi-location integration tests.
3. **Inventory failure visibility:** inventory writer returns `False` for both errors and no targets/changes. Manual routes may label this “No changes needed”; scheduled imported-product status uses the price result and does not incorporate the inventory result. Recommended: structured changed/skipped/failed outcomes with per-variant/location errors and accurate notifications.
4. **Scheduler coupling:** imported inventory runs inside price-tracking and is skipped by manual price mode; the mapped hourly path does not consistently apply `auto_inventory_sync` or the same notification/restoration controls as imported products. Recommended: independent inventory scheduling with consistent locks/access/preferences and per-job result tracking.
5. **Quote failure blocks manual linking:** `attach_supplier_order` requires saved supplier identifiers and quote buyer context. The UI invites manual purchase after freight failure, but the later attach operation can still fail. Recommended: a separate verified mapping/account snapshot for manual-order linking that does not require a successful freight quote; do not weaken ownership or quantity/identity checks.
6. **Manual-link identity check:** attachment verifies buyer, one child product and quantity; exact variant/recipient are merchant-confirmed rather than fully validated against provider details. Recommended: verify provider SKU identity where reliably available and present unresolved recipient/variant checks explicitly.
7. **Automated purchase visibility:** purchase API and review/submit functions exist, but the current `renderOrderLine` main controls do not link to `reviewOrderPurchase`. No verified complete automatic checkout should be claimed. Restore that entry point only after provider permissions, unpaid-order behavior and an authorized end-to-end acceptance test are established. No automatic card payment exists.
8. **Import input:** `parseIds` splits tokens but does not extract product IDs from full URLs. Guide explicitly instructs extracting the numeric ID. Recommended: allowlisted AliExpress URL parsing with tests for query strings, duplicate IDs and invalid hosts.
9. **Report filters:** export requests `/orders/report` without the current search/date filters. Recommended: pass and validate the same filters or label the export as store-wide. Guide documents current behavior.
10. **Authentication readiness remains operational:** earlier wrong App Key, stale tunnel and callback issues are deployment configuration risks. Local unit tests cannot prove the dedicated review buyer can authorize without an account-owner challenge. No authentication controls were disabled or credentials placed in the guide.
11. **Already-paid order footer:** `renderOrderLine` shows the generic “Pay now” fallback whenever there is a supplier order but no direct payment URL, even when payment is confirmed. Recommended: show payment instructions only for genuinely awaiting-payment items. Do not pay a confirmed order again; the guide explicitly separates supplier payment and fulfillment.

## External and live checks

The public browser tool could not access the production root, the two supplied AliExpress sample listings, or the old video on this run. Product examples are explicitly marked unverified, not advertised as available. Sample product links are structurally correct HTTPS item links; live stock, delivery and eligibility require the connected buyer API. No production Shopify/reviewer login session or approved fresh-reviewer test credentials were available to this task.

Fresh-session acceptance must still cover real Shopify/Alibaba API permissions, email verification, external challenges, renewal, real SKU stock, actual Shopify location writes and supplier-order tracking. The screenshots and fixture/browser tests do not satisfy these live checks. See `SHOPIFY_REVIEWER_INSTRUCTIONS_PRIVATE.md` for the private preflight and evidence checklist.

## Local verification

Completed checks:

- 118 backend unit tests passed across buyer OAuth/renewal/background renewal, Shopify session/exchange, product options, orders/routes, subscriptions, mapping isolation and pending stock. These use isolated fixtures, not live supplier purchases.
- Seven frontend regression scripts passed: Orders, AliExpress connection, inventory display, import recovery, price adjustments, Shopify permissions and embedded login.
- 30 browser assertions passed at each of 1440×1000, 1024×900 and 390×844 in both standalone and local iframe layouts (180 assertions). This is an iframe layout test, not an authenticated Shopify session.
- Actual local frontend handler tests passed for `/`, `/how-to-use`, `/how-to-use.html` and all six current PNG assets.
- All 21 section targets, source/bundle ID parity, no-results search, expand/collapse, checklist and image dialog checked. New UI captures and desktop/mobile guide renders were visually inspected.

Production API acceptance remains pending; these checks do not certify provider permissions, live stock or an external challenge-free reviewer login.

## Review/deployment boundary

No production deploy or Shopify resubmission is authorized by this task. Review the updated guide and the findings above first. After approval, regenerate the bundled `frontend/index.html` using `node frontend/build_how_to.cjs`. Deploy source assets as appropriate to the host; single-file deployments contain embedded guide CSS/JS/screenshots. Keep the private reviewer document out of public hosting.
