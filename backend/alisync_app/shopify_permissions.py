"""Required Admin API permissions, kept in sync with the released app config."""
import re
import requests
from fastapi import HTTPException

REQUIRED_SCOPES = frozenset({
    "read_products", "write_products", "read_inventory", "write_inventory",
    "read_orders", "read_customers", "write_orders",
    "read_merchant_managed_fulfillment_orders", "write_merchant_managed_fulfillment_orders",
})


def missing_scopes(scopes):
    granted = set(re.split(r"[\s,]+", scopes or ""))
    granted.update("read_" + value[6:] for value in list(granted) if value.startswith("write_"))
    return sorted(REQUIRED_SCOPES - granted)


def granted_scopes(shop):
    try:
        response = requests.get(
            f"https://{shop.shop_domain}/admin/oauth/access_scopes.json",
            headers={"X-Shopify-Access-Token": shop.access_token},
            timeout=15, allow_redirects=False,
        )
    except requests.RequestException:
        raise HTTPException(502, "Could not verify Shopify permissions. Please retry.") from None
    if response.status_code != 200:
        raise HTTPException(502, "Shopify permissions could not be verified. Reconnect Shopify or retry.")
    try:
        rows = response.json()["access_scopes"]
        if not isinstance(rows, list) or any(not isinstance(row, dict) or not isinstance(row.get("handle"), str) for row in rows):
            raise ValueError()
        return ",".join(sorted({row["handle"] for row in rows}))
    except (ValueError, KeyError, TypeError):
        raise HTTPException(502, "Shopify returned an invalid permissions response. Please retry.") from None
