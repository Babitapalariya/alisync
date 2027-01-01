"""Read-only reviewer checks. Does not log in, renew tokens, or place orders."""
import argparse
import json
from fastapi import HTTPException
from alisync_app.database import SessionLocal
from alisync_app.models import User, Shop, AliExpressToken
from alisync_app.config import get_settings
from alisync_app.aliexpress_oauth import app_credentials
from alisync_app.aliexpress_refresh import access_token_expired, refresh_diagnostics
from alisync_app.subscriptions import plan_name
from alisync_app.shopify_permissions import missing_scopes


def inspect(db, email, domain):
    settings = get_settings()
    user = db.query(User).filter_by(email=email).first()
    shop = db.query(Shop).filter_by(user_id=user.id, shop_domain=domain).first() if user else None
    token = db.query(AliExpressToken).filter_by(user_id=user.id).first() if user else None
    try:
        key, _, _ = app_credentials()
    except HTTPException:
        key = None
    checks = {
        'account_active': bool(user and user.is_active),
        'email_already_verified': bool(user and user.email_verified),
        'password_login_configured': bool(user and user.password_hash),
        'requested_store_linked': bool(shop and shop.is_active and shop.access_token),
        'shopify_scopes_present': bool(shop and not missing_scopes(shop.scopes)),
        'full_product_access': bool(shop and plan_name(shop) == 'pro'),
        'supplier_app_configured': bool(key),
        'buyer_bound_to_current_app': bool(key and token and token.account_id and token.oauth_app_key == key),
        'supplier_access_token_unexpired': bool(token and token.access_token and not access_token_expired(token)),
        'supplier_refresh_token_saved': bool(token and token.refresh_token),
        'supplier_creation_disabled': not settings.ALIEXPRESS_ORDER_CREATE_ENABLED,
        'automatic_fulfillment_disabled': not settings.ORDER_AUTO_FULFILL,
    }
    diagnostics = refresh_diagnostics(token)
    # A separate CLI process cannot establish whether the web worker's scheduler runs.
    expiry = {name: diagnostics[name] for name in ('server_time_utc','access_token_expires_at','refresh_due_at')}
    return {'checks': checks, 'local_checks_pass': all(checks.values()), 'expiry': expiry,
        'live_review_verified': False,
        'limitations': ['Saved refresh-token presence does not establish provider validity.',
            'Verify scheduler in the running backend, live renewal and fresh reviewer sign-in separately.',
            'No verified AliExpress sandbox is configured by this check. Disabling creation does not prevent manual purchases on AliExpress.',
            'No credentials or tokens are included in this output.']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--email', required=True)
    parser.add_argument('--shop', required=True)
    args = parser.parse_args()
    try:
        with SessionLocal() as db:
            result = inspect(db, args.email.strip(), args.shop.strip().lower())
        print(json.dumps(result, indent=2))
        raise SystemExit(0 if result['local_checks_pass'] else 1)
    except Exception:
        print(json.dumps({'error': 'Preflight could not complete. Check server configuration privately; no secrets printed.'}))
        raise SystemExit(2)
