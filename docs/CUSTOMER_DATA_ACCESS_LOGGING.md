# Customer-data access audit: first implementation step

Restart the backend after deploying these files. Existing startup metadata creation
adds app_customer_data_access_logs without resetting any existing tables.
No customer-data cleanup or retention deletion is enabled by this change.

Logged application actions: order-list reads, individual order-detail reads,
order-report reads, privacy-request list reads, privacy-export downloads and
shipping-address edits. Logs contain account ID, verified Shopify staff ID when
present, store ID, action, internal resource IDs and timestamp. They do not contain
names, addresses, phone numbers, search text, passwords or authorization tokens.
Failed ownership checks do not create successful access entries. Audited reads
fail closed if their audit record cannot be committed. An entry records authorized
response preparation, not proof that a browser received the response.

Review this table using a restricted operator database account. No public audit
endpoint is exposed. Application routes do not allow users to update/delete logs;
database administrators can still modify records. Shop-redaction deletes associated
logs along with the store. A retention policy and regular review process remain
operator decisions and must be documented before claiming complete compliance.

This covers the listed merchant-facing routes, not every background/supplier task,
database administrator read, backup download or infrastructure access. Configure
server/database audit facilities and operational monitoring separately. This change
alone is not sufficient to answer every Shopify data-protection question Yes.

Privacy links in the app now point to /privacy-policy.html, the static route verified
on the public host. Deploy both index.html and privacy-policy.html to the server.
Automatic Shopify connection and permission approval remain unchanged. Merchant
credentials are not requested; the existing AliSync app uses server-side credentials.
