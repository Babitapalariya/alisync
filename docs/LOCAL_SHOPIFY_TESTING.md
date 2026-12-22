# Local Shopify testing

1. Start `backend/run.cmd` (port 8002) and `frontend/run.cmd` (port 3002).
2. From the project root run `dev\run-shopify.cmd`.
3. Keep all three processes running. Use the preview URL printed by Shopify CLI
   to open AliSync on `alisync-testing.myshopify.com`.
4. Sign in with your existing AliSync account. The embedded session connects
   automatically and reports any missing permissions. Do not erase database tables.

`shopify.app.local.toml` uses the existing AliSync app identity but only for the
selected store's development preview. Do not run app deploy with this config.
The CLI provides HTTPS; dev/proxy.cjs forwards /app and /api to port 8002 and
other paths to port 3002. Local process ports are not themselves Shopify URLs.
The backend must have matching Shopify app credentials in its server environment.

The proxy uses the existing backend and its configured database; this does not
create a separate testing database. Use only your authorized dev-store data.
Supplier purchasing and paid billing should remain disabled or in appropriate
test mode during tests. No checkout or billing action is part of starting preview.
Google/AliExpress callback configuration remains separate from Shopify testing.
Protected customer data access still needs configuration in the Dev Dashboard.

When finished, stop CLI and run:
`shopify.cmd app dev clean --config local --store alisync-testing.myshopify.com`
This removes the store's preview so it can use the released server version again.
