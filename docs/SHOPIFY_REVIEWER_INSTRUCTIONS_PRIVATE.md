# Private Shopify review preparation — AliSync

Prepared 31 December 2026. Internal draft for the operator; not part of the public tutorial, frontend, or screenshots. Do not publish this document as a web asset. No credentials are stored here. Do not deploy or resubmit until the owner reviews these changes.

## Review context and current gate

Owner-designated review target (1 January 2027): AliSync login `ugneinfous@gmail.com`, store `testing-store1-6msk51j1.myshopify.com`, app `https://admin.shopify.com/store/testing-store1-6msk51j1/apps/alisync-1`. These identifiers do not establish that the production account is isolated, verified or pre-authorized. Confirm it contains only appropriate review data before sharing access. No server account changes have been performed.

The reported external authorization HTTP 403 is an observed blocker, not evidence of the reviewer's original root cause. Capture the time, hostname, response status and sanitized provider request ID; exclude OAuth query parameters and cookies. Resolve provider access/app eligibility with AliExpress before promising successful reconnect.

The supplied review history identifies requirement **4.5.5**, reference **142908**, with an AliExpress reconnect blocker. This update documents the actual UI; it does not establish that Shopify's issue is resolved. A fresh production reviewer session has not been tested in this work session. The app is **not yet certified ready for resubmission**.

Provide the following privately through Shopify's reviewer access fields, not in this repository:

- Assigned development store and app URL.
- A dedicated, verified AliSync reviewer email/password, with full access on that exact store. Do not use an ordinary customer's login. The existing grants for user IDs 1/2 are not proof that a dedicated reviewer has access.
- A dedicated test AliExpress buyer pre-authorized by the operator, with a valid saved refresh authorization. Reviewers must not supply personal AliExpress credentials or OTP. Test routine renewal from a fresh reviewer session. The operator handles provider reauthorization if refresh authorization is no longer valid; resolve any resulting review interruption before resubmission. Never bypass provider security challenges.
- A currently verified supplier product ID and exact SKU, destination/warehouse, stocked Shopify inventory location, and the expected test quantity.
- A specific Shopify test order with fictional recipient information, plus an existing valid supplier test order only if available and inspectable without purchase/payment. Do not invent a supplier order ID.

If the buyer provider requires an account-owner challenge or prohibits the proposed credential sharing, arrange an approved review access path with the provider/Shopify before resubmission. Do not claim the requirement is met with a mock API response.

## Operator preflight (record evidence privately)

1. Confirm server deployment and the active Shopify app version use the intended production host. Remove the assigned store's stale local preview. Verify backend startup, migrations, scheduler and HTTPS.
2. Confirm configured Shopify app credentials correspond to the released application and required scopes are approved. Check the app's protected customer data access. Never paste secrets or full signed iframe URLs in review notes.
3. Confirm AliExpress server App Key, matching secret and callback agree with the same AliExpress app. Current production routing previously verified `/api/aliexpress/callback`; recheck on this deployment. A successful local/ngrok login is not a production check.
4. Confirm buyer identity and token app-key binding. Test reconnect from inside Shopify and from the website, then refresh connection status. The embedded callback should return to the originating store. Confirm another user's token is never selected.
5. Exercise an expired Shopify session: reopen the app and verify a new session is obtained. Do not reuse query-string ID tokens. Inspect sanitized server errors if the approval button loops.
6. Verify AliExpress renewal using the provider's supported lifecycle on the dedicated account; verify identity and expiry after renewal. Revoked authorization must show reconnect guidance. Never modify a customer's token to manufacture expiry.
7. Give the reviewer full feature access for the exact test store using the existing operator grant, confirm Plans shows Pro, and ensure grant duration covers review. Do not disable billing globally or write a fake paid subscription.
8. Keep supplier order creation disabled and automatic fulfillment disabled for a no-purchase walkthrough. Any test fulfillment may send a Shopify customer email; only use a fictional test order and explicit approval.

## Text to adapt for the private review submission

Replace bracketed fields with verified values. Place passwords only in Shopify's private access fields, not in this text or public screenshots.

> Open [assigned Shopify app URL] in a fresh Shopify session and sign in with the dedicated AliSync credentials supplied privately. The email is already verified and the assigned store has full feature access.
>
> On Dashboard, verify the selected store and pre-authorized dedicated buyer identity. Routine access does not require your personal AliExpress account, phone or OTP. When renewal is needed, open Reconnect AliExpress and choose Renew saved connection. A successful renewal stays inside AliSync. If renewal is rejected, stop and contact the operator; do not supply personal credentials or complete an external challenge. The operator must restore the dedicated buyer authorization before testing resumes.
>
> Open Fetch & Import, enter [currently verified numeric product ID], choose Fetch Products, review the preview and import once. In Imported Products, open View in Shopify and verify [expected SKU/options], price, inventory location and publishing status. The examples in the public guide are historical and may no longer be available.
>
> Open the product editor and Supplier variant mapping. Verify [exact supplier SKU] maps to [Shopify variant]. Record the inventory at [location], run the manual inventory sync, and check the saved quantity in Shopify. Do not judge stock from a product total or a matching title alone.
>
> Open Orders, sync Shopify orders and open [test order]. Use the filters, Ship to Copy controls and supplier verification with [warehouse/destination]. Review shipping options and estimated profit. Stop before any Create supplier order, checkout, payment or real shipment notification.
>
> For later-stage order inspection, use [pre-existing valid supplier test order, if provided]. Do not create or pay for an order. If no such order is available, linking/payment/tracking acceptance remains unverified and is disclosed here. The guide's screenshots show fictional examples and are not live API results.
>
> Download the estimated-profit CSV. It is store-wide (up to 5,000 items), not restricted by the list filters, and is not net profit. Report sanitized errors and the step where testing stopped.

## Required evidence before submitting

### Renewal and sandbox limits

Background renewal checks run every minute, starting five minutes before access-token expiry, and supplier requests also attempt due renewal. These paths require a valid saved refresh authorization and a running backend. A permanently revoked/expired refresh token cannot be made valid by retrying. Operator pre-authorization and ongoing expiry monitoring are required; this is not a guarantee of permanent access.

No official AliExpress sandbox access has been confirmed. A Shopify development store is not an AliExpress order sandbox. The current no-purchase walkthrough covers read-only supplier checks and existing order inspection; it does not verify money-free supplier creation/payment. Mock unit tests and fictional screenshots are not provider sandbox evidence. Identify a provider-approved test environment and its permitted order/payment behavior before adding a full supplier-order sandbox walkthrough. Until then disclose the gap to Shopify and do not claim full review readiness.

Run this read-only check in the deployed backend directory, using the application's Python environment:

```sh
python reviewer_preflight.py --email ugneinfous@gmail.com --shop testing-store1-6msk51j1.myshopify.com
```

It prints booleans and expiry timestamps, never tokens/passwords. It does not renew authorization, modify accounts or test the web worker's scheduler. A passing result is only a local configuration check; complete the live evidence below. Keep `ALIEXPRESS_ORDER_CREATE_ENABLED=false` and `ORDER_AUTO_FULFILL=false` in the dedicated no-purchase test deployment. These flags do not stop someone buying manually on AliExpress.

Record timestamp, deployed revision, store, exact IDs and sanitized outcome for: fresh sign-in; permissions; reconnect and return location; token renewal; product fetch/import; no duplicate on repeat; explicit variant mapping; positive/zero/missing stock cases; location write; order sync; freight quote; existing-order verification; tracking/fulfillment if safely testable; export. Keep customer data, secrets, sessions and full OAuth URLs out of logs/screenshots. Owner review and approval remain required before any deployment or resubmission.
