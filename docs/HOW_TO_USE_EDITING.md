# How to Use content and screenshot inventory

Edit frontend/how-to-use.json for all text, official URLs and screenshot metadata. Styles: frontend/how-to-use.css. Behavior: frontend/how-to-use.js. Run node frontend/build_how_to.cjs after changes. Deploy the generated frontend/index.html through the existing deployment process; no new runtime API or static route is required.

## Screenshots

Screenshot slots without a source are omitted from the public guide; the step instructions remain visible. Supplied screenshots are embedded as-is; no screenshots are fabricated. Put sanitized PNG/JPEG/WebP files in frontend/guide-images, then set the specified step's screenshot.src to guide-images/filename.png. Edit screenshot.alt and screenshot.caption. The build embeds images into index.html; click an image to enlarge it. Keep files small. Never include secrets, access tokens or customer information.

| Section | Step / page anchor | JSON location | Screenshot |
|---|---|---|---|
| Start here | guide-step-start-02 | sections[0].steps[1].screenshot.src | 1. Install AliSync and create your account |
| Start here | guide-step-start-03 | sections[0].steps[2].screenshot.src | 2. Sign in |
| Start here | guide-step-start-04 | sections[0].steps[3].screenshot.src | 3. Connect your accounts |
| Connect Shopify | guide-step-shopify-01 | sections[1].steps[0].screenshot.src | Save your Shopify store domain |
| Connect Shopify | guide-step-shopify-03 | sections[1].steps[3].screenshot.src | Configure an app version |
| Connect Shopify | guide-step-shopify-04 | sections[1].steps[4].screenshot.src | Choose the required permissions |
| Connect Shopify | guide-step-shopify-05 | sections[1].steps[5].screenshot.src | Release and install |
| Connect Shopify | guide-step-shopify-06 | sections[1].steps[6].screenshot.src | Copy the app credentials |
| Connect Shopify | guide-step-shopify-07 | sections[1].steps[7].screenshot.src | Save and authenticate |
| Connect Shopify | guide-step-shopify-08 | sections[1].steps[8].screenshot.src | Enable approved customer data access |
| Connect Shopify | guide-step-shopify-09 | sections[1].steps[9].screenshot.src | Test Shopify |
| Connect AliExpress | guide-step-aliexpress-01 | sections[2].steps[0].screenshot.src | Register or sign in |
| Connect AliExpress | guide-step-aliexpress-02 | sections[2].steps[1].screenshot.src | Create the appropriate application |
| Connect AliExpress | guide-step-aliexpress-03 | sections[2].steps[2].screenshot.src | Review API access |
| Connect AliExpress | guide-step-aliexpress-04 | sections[2].steps[3].screenshot.src | Find App Key and App Secret |
| Connect AliExpress | guide-step-aliexpress-05 | sections[2].steps[4].screenshot.src | Register the callback URL |
| Connect AliExpress | guide-step-aliexpress-06 | sections[2].steps[5].screenshot.src | Save and open authorization |
| Connect AliExpress | guide-step-aliexpress-07 | sections[2].steps[6].screenshot.src | Choose the intended buying account |
| Connect AliExpress | guide-step-aliexpress-08 | sections[2].steps[7].screenshot.src | Copy and paste the authorization code |
| Connect AliExpress | guide-step-aliexpress-09 | sections[2].steps[8].screenshot.src | Test a supplier product |
| Connect AliExpress | guide-step-aliexpress-10 | sections[2].steps[9].screenshot.src | Recover an expired connection |
| Choose a plan and product access | guide-step-plans-01 | sections[3].steps[0].screenshot.src | Review the current plan cards |
| Choose a plan and product access | guide-step-plans-02 | sections[3].steps[1].screenshot.src | Approve a plan or choose products |
| Fetch and import products | guide-step-import-01 | sections[4].steps[0].screenshot.src | Fetch a listing |
| Fetch and import products | guide-step-import-02 | sections[4].steps[1].screenshot.src | Review before importing |
| Fetch and import products | guide-step-import-03 | sections[4].steps[2].screenshot.src | Import one product first |
| Fetch and import products | guide-step-import-04 | sections[4].steps[3].screenshot.src | Confirm in both apps |
| Edit products and match variants | guide-step-edit-01 | sections[5].steps[0].screenshot.src | Edit the listing |
| Edit products and match variants | guide-step-edit-02 | sections[5].steps[1].screenshot.src | Match each option |
| Price sync, adjustments and locks | guide-step-pricing-01 | sections[6].steps[0].screenshot.src | Apply an adjustment |
| Price sync, adjustments and locks | guide-step-pricing-02 | sections[6].steps[1].screenshot.src | Set individual prices and locks |
| Price sync, adjustments and locks | guide-step-pricing-03 | sections[6].steps[2].screenshot.src | Sync or apply in bulk |
| Inventory and Awaiting Stock | guide-step-stock-01 | sections[7].steps[0].screenshot.src | Inspect the queue |
| Inventory and Awaiting Stock | guide-step-stock-02 | sections[7].steps[1].screenshot.src | Retry and check inventory |
| Sync Old Products | guide-step-mapping-01 | sections[8].steps[0].screenshot.src | Add the supplier mapping |
| Sync Old Products | guide-step-mapping-02 | sections[8].steps[1].screenshot.src | Match variants and sync |
| Remap suppliers and handle dead listings | guide-step-suppliers-01 | sections[9].steps[0].screenshot.src | Verify a listing warning |
| Remap suppliers and handle dead listings | guide-step-suppliers-02 | sections[9].steps[1].screenshot.src | Choose a replacement |
| Remap suppliers and handle dead listings | guide-step-suppliers-03 | sections[9].steps[2].screenshot.src | Verify the remap |
| Orders and AliExpress purchasing | guide-step-orders-01 | sections[10].steps[0].screenshot.src | Sync and find an order |
| Orders and AliExpress purchasing | guide-step-orders-02 | sections[10].steps[1].screenshot.src | Open the correct supplier listing |
| Orders and AliExpress purchasing | guide-step-orders-03 | sections[10].steps[2].screenshot.src | Copy the address field by field |
| Orders and AliExpress purchasing | guide-step-orders-04 | sections[10].steps[3].screenshot.src | Check offers and pay on AliExpress |
| Orders and AliExpress purchasing | guide-step-orders-05 | sections[10].steps[4].screenshot.src | Link and refresh the purchase |
| Orders and AliExpress purchasing | guide-step-orders-06 | sections[10].steps[5].screenshot.src | Send tracking and inspect reports |
| Notifications and daily checks | guide-step-notifications-01 | sections[11].steps[0].screenshot.src | Review recent changes |
| Notifications and daily checks | guide-step-notifications-02 | sections[11].steps[1].screenshot.src | Choose notification preferences |
| Settings and multiple stores | guide-step-settings-01 | sections[12].steps[0].screenshot.src | Switch or reconnect |
| Settings and multiple stores | guide-step-settings-02 | sections[12].steps[1].screenshot.src | Use maintenance tools carefully |

## Structure

- Start here (4 steps)
- Connect Shopify (10 steps)
- Connect AliExpress (10 steps)
- Choose a plan and product access (2 steps)
- Fetch and import products (4 steps)
- Edit products and match variants (2 steps)
- Price sync, adjustments and locks (3 steps)
- Inventory and Awaiting Stock (2 steps)
- Sync Old Products (2 steps)
- Remap suppliers and handle dead listings (3 steps)
- Orders and AliExpress purchasing (6 steps)
- Notifications and daily checks (2 steps)
- Settings and multiple stores (2 steps)
- Setup checklist
- Credential glossary
- Shopify permissions
- Troubleshooting & FAQ
- Examples & official links

## Official URLs

- shopify_admin: https://admin.shopify.com/
- shopify_dev: https://dev.shopify.com/
- shopify_create: https://shopify.dev/docs/apps/build/dev-dashboard/create-apps-using-dev-dashboard
- shopify_auth: https://shopify.dev/docs/apps/build/authentication-authorization/client-credentials-grant
- shopify_scopes: https://shopify.dev/docs/apps/build/authentication-authorization/manage-access-scopes
- shopify_data: https://shopify.dev/docs/apps/launch/protected-customer-data
- shopify_credentials: https://shopify.dev/docs/apps/build/authentication-authorization/manage-credentials
- shopify_flows: https://shopify.dev/docs/apps/build/authentication-authorization
- ali_portal: https://openservice.aliexpress.com/

## Verification limits

Reviewed 19 November 2026 against the current frontend/backend and official Shopify documentation. AliExpress developer portal account-specific menus, app categories, approval forms and API-package availability must be verified in the operator's approved account. The guide marks these explicitly instead of inventing labels. The deployed callback URL must be confirmed against the operator's proxy and registered application; localhost and live callbacks differ. No live credentials, app installation, token issuance, purchase or payment was performed for this documentation change.

Shopify manual Client ID/Secret setup is for an app and store in the same organization; other merchants use the installed-app authorization flow. Protected customer data and older-order access require applicable approvals. AliExpress web offers are not guaranteed through the API; current Orders instructions use the product link and separate address copying.

## Sequential screenshot panels

- Click Settings: sections[1].steps[1].panels[0].screenshot.src — guide-images/click_on_setting.png
- Click Apps: sections[1].steps[1].panels[1].screenshot.src — guide-images/click_on_app.png
- Click Develop apps: sections[1].steps[1].panels[2].screenshot.src — guide-images/click_devlop_app.png
- Open Apps in Dev Dashboard: sections[1].steps[2].panels[0].screenshot.src — guide-images/click_on_apps.png
- Click Create app: sections[1].steps[2].panels[1].screenshot.src — guide-images/click_on_create_app.png
- Name your app: sections[1].steps[2].panels[2].screenshot.src — guide-images/create_an_app.png

## Additional screenshots

- guide-step-aliexpress-02: sections[2].steps[1].additionalScreenshots[0].src ? guide-images/aliespress_create_app_2.png
- guide-step-aliexpress-02: sections[2].steps[1].additionalScreenshots[1].src ? guide-images/aliespress_create_app_3.png
- guide-step-aliexpress-02: sections[2].steps[1].additionalScreenshots[2].src ? guide-images/aliespress_create_app_4.png
- guide-step-aliexpress-02: sections[2].steps[1].additionalScreenshots[3].src ? guide-images/aliespress_create_app_5.png
- guide-step-aliexpress-02: sections[2].steps[1].additionalScreenshots[4].src ? guide-images/aliespress_create_app_6.png
- guide-step-import-04: sections[4].steps[3].additionalScreenshots[0].src ? guide-images/view_in_shopify2.png
- guide-step-pricing-02: sections[6].steps[1].additionalScreenshots[0].src ? guide-images/varient_price_lock.png
- guide-step-orders-03: sections[10].steps[2].additionalScreenshots[0].src ? guide-images/order2.png

## Optional screenshots not yet supplied

These are optional: empty screenshot boxes are hidden in the public guide.

| Section | Step | Where to capture |
|---|---|---|
| Connect Shopify | Enable approved customer data access | Shopify app configuration → protected customer data |
| Connect Shopify | Test Shopify | AliSync |
| Connect AliExpress | Review API access | AliExpress app → API permissions (verify portal label) |
| Connect AliExpress | Find App Key and App Secret | AliExpress application credentials — verify portal label |
| Connect AliExpress | Register the callback URL | AliSync → Authenticate AliExpress and AliExpress app settings |
| Connect AliExpress | Choose the intended buying account | AliExpress authorization page |
| Connect AliExpress | Test a supplier product | AliSync → Fetch & Import |
| Edit products and match variants | Match each option | AliSync |
| Price sync, adjustments and locks | Sync or apply in bulk | AliSync |
| Inventory and Awaiting Stock | Inspect the queue | AliSync |
| Inventory and Awaiting Stock | Retry and check inventory | AliSync |
| Remap suppliers and handle dead listings | Verify a listing warning | AliSync |
| Remap suppliers and handle dead listings | Verify the remap | AliSync |
| Orders and AliExpress purchasing | Check offers and pay on AliExpress | AliSync |
| Orders and AliExpress purchasing | Send tracking and inspect reports | AliSync |
| Notifications and daily checks | Review recent changes | AliSync |
| Notifications and daily checks | Choose notification preferences | AliSync |
| Settings and multiple stores | Use maintenance tools carefully | AliSync |
