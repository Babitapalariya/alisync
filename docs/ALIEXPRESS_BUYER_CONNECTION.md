# Merchant-owned AliExpress buyer connections

AliSync uses one operator-managed developer app and a separate buyer authorization
for each AliSync user. Every Shopify store owned by that user shares that user's
buyer connection. There is no fallback to the operator's buyer token.

## Operator configuration

Set these in the backend environment, never frontend code or committed files:

- `ALIEXPRESS_APP_KEY`
- `ALIEXPRESS_APP_SECRET`
- `ALIEXPRESS_REDIRECT_URI`: registered backend callback ending in
  `/app/aliexpress/callback` (legacy `/app/callback` also supported).

For local testing, register a reachable HTTPS development tunnel callback with
AliExpress and set `FRONTEND_URL=http://localhost:3002`. If AliExpress permits your
localhost callback, the backend also accepts localhost/127.0.0.1 HTTP callbacks.
For the server, use its HTTPS backend callback and frontend URL. The callback
must exactly match the provider registration. Do not change production callback
settings while merchants are using the app; use a separate development app if
the provider permits only one callback.

The existing AliExpress app's eligibility for multiple buyer/dropshipping
authorizations and product/freight/order APIs MUST be verified in its console.
This code does not grant provider permissions or prove app approval. It retains
the existing API-SG authorization and token endpoints; verify these against the
approved app's instructions. Do not substitute seller authorization for buyer
authorization.

Restart the backend to create `app_aliexpress_oauth_states` through its existing
schema initialization. No database clearing is needed. Old per-user credential
rows are retained but unused. Tokens authorized for a different app require
reconnection. Manual token and code submission endpoints now return HTTP 410.

## Merchant flow

Connect AliExpress -> Continue to AliExpress -> sign in to the merchant's own
buyer account -> authorize -> automatic backend callback -> return to AliSync.
No developer app creation, keys, or copied authorization codes are required.
The original tab refreshes connection status when focused.

OAuth state is random, stored hashed, valid for ten minutes and atomically
consumed once. Tokens are saved only for its initiating user. Provider failures
do not expose raw responses. Reconnecting a different buyer is rejected to keep
existing supplier orders associated with their original account. Missing new
refresh tokens never inherit a previous authorization's refresh token.

Current storage uses the existing token columns; this change does not add
database encryption. Database/backups encryption remains a deployment task.
Two users who deliberately authorize the same buyer account will still see the
same AliExpress account externally; merchants must authorize their own accounts.

## Verification before release

1. Configure the approved app in the local backend and restart it.
2. Authorize buyer A under AliSync user A, and buyer B under user B, using separate
   browser profiles. Confirm distinct connected buyer identities.
3. Verify each user's product requests and supplier order status use their token.
4. Test denial, expiry, reconnect, and token refresh. Verify A cannot access B's
   Shopify orders. An account switch must not overwrite the original connection.
5. With provider order permissions verified and explicit purchase approval, place
   a controlled order per buyer and verify ownership in the respective account.
   Automated tests mock providers and never create or pay for real orders.
6. Repeat on the server before resubmitting Shopify review. Supply a dedicated
   working review account and complete testing instructions; provider login
   challenges must not block review. No hidden reviewer-only fake functionality.

Automatic payment is not part of this change. Order creation continues to obey
`ALIEXPRESS_ORDER_CREATE_ENABLED` and the existing quote/confirmation checks.
