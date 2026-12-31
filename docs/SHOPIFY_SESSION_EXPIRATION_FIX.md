# Embedded Shopify session expiration

## Finding

The existing frontend already called App Bridge `shopify.idToken()` for each ordinary API request; it did not cache the token or reuse the launch URL's `id_token`. However, startup verification and Shopify connect/reconnect used direct fetches without the ordinary request's session-rejection retry. The frontend also accepted tokens near expiry without allowing App Bridge time to renew them. These are code-level gaps; no authenticated production session was available to prove which condition caused the reported production symptom.

Shopify documents a one-minute ID-token lifetime and notes that App Bridge can return a cached token with less than a minute remaining: https://shopify.dev/docs/apps/build/authentication-authorization/id-tokens

## Change

- Obtain an ID token on every embedded API request, including startup and reconnect; do not persist it.
- If its expiry is within five seconds, ask App Bridge again after a short wait, bounded by the existing ten-second timeout. Browser expiry parsing is only a scheduling hint, never authentication. Backend signature, audience, issuer, destination and timestamp validation remain unchanged.
- Share a single request handler and retry once only on the exact pre-endpoint Shopify-session 401. Refresh the token for that retry. Preserve AliSync authorization and store headers, and clone Request bodies for replay.
- Do not retry arbitrary authentication errors, permission failures, network failures or supplier errors. Do not replay raw streaming bodies.
- Standalone website requests continue using AliSync account authorization without App Bridge.

## Verification

Passed frontend scripts: `test_shopify_session_refresh.cjs`, `test_auth_fetch.cjs`, `test_embedded_login.cjs`, `test_shopify_permissions.cjs`, `test_import_recovery.cjs`, `test_orders.cjs`, `test_aliexpress_connect.cjs`. The new regression covers next-minute polling after an import, near-expiry renewal, persistent expired tokens, concurrent requests, startup Authorization headers, request-body replay, bounded rejection retries and standalone behavior.

Passed 17 isolated backend tests in `test_shopify_session` and `test_shopify_exchange`, including rejection of expired/invalid tokens and store-account binding.

## Production acceptance after deployment

Open AliSync in Shopify Admin, import one product, leave it open for at least two minutes, then refresh connection status and use a protected product action. Switch away from the tab for over a minute, return, and repeat. Test reconnect and a fresh app launch. Confirm the imported product remains single and that routine token renewal does not trigger the error banner.

If the failure persists, inspect sanitized response status/error and server UTC clock synchronization, App Bridge loading, deployed client-ID/secret configuration and deployed frontend version. Never share bearer tokens, launch URL query strings, API secrets or customer data. Production acceptance has not been run, and this change has not been deployed.
