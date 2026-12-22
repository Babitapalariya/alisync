"""Validate Shopify App Bridge ID tokens without granting AliSync account access."""
import re
from urllib.parse import urlencode

import jwt
from fastapi import APIRouter, Header, HTTPException, Depends
from sqlalchemy.orm import Session

from .config import get_settings
from .database import get_db
from .models import Shop, User
from .schemas import ShopRequest
from .security import account_user
from .shopify_exchange import exchange_token, is_fresh
from .shopify_permissions import granted_scopes, missing_scopes

router = APIRouter(tags=["Shopify embedded session"])


def installation_url(domain: str) -> str:
    domain = domain.strip().lower().removeprefix("https://").rstrip("/")
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.myshopify\.com", domain):
        raise HTTPException(400, "Enter your store's myshopify.com domain")
    settings = get_settings()
    if not settings.SHOPIFY_CLIENT_ID or not settings.SHOPIFY_CLIENT_SECRET:
        raise HTTPException(503, "Shopify installation is not configured. Contact AliSync support.")
    return "https://admin.shopify.com/store/" + domain.split(".")[0] + "/oauth/install?" + urlencode({"client_id": settings.SHOPIFY_CLIENT_ID})


@router.post("/app/auth/shopify-install")
@router.post("/api/auth/shopify-install")
def start_installation(payload: ShopRequest, user: User = Depends(account_user)):
    # This only starts Shopify's approval flow. A signed session and successful
    # token exchange are required before creating or changing a store link.
    return {"install_url": installation_url(payload.shop_domain)}


def verify_shopify_session(token: str) -> dict:
    settings = get_settings()
    if not settings.SHOPIFY_CLIENT_ID or not settings.SHOPIFY_CLIENT_SECRET:
        raise HTTPException(503, "Shopify session verification is not configured")
    try:
        claims = jwt.decode(
            token, settings.SHOPIFY_CLIENT_SECRET, algorithms=["HS256"],
            audience=settings.SHOPIFY_CLIENT_ID,
            options={"require": ["exp", "nbf", "iat", "iss", "dest", "aud", "sub"]},
        )
        dest = claims["dest"]
        if not isinstance(dest, str) or not re.fullmatch(r"https://[a-z0-9][a-z0-9-]*\.myshopify\.com", dest):
            raise ValueError("Invalid destination")
        if claims["iss"] != dest + "/admin" or not claims["sub"]:
            raise ValueError("Invalid issuer or subject")
        return {"shop_domain": dest.removeprefix("https://"), "shopify_user_id": claims["sub"]}
    except (jwt.PyJWTError, ValueError, TypeError) as exc:
        raise HTTPException(401, "Invalid or expired Shopify session") from exc


@router.get("/app/auth/shopify-session")
@router.get("/api/auth/shopify-session")
def shopify_session(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Shopify session token required")
    return verify_shopify_session(authorization[7:])


@router.post("/api/auth/shopify-connect")
@router.post("/app/auth/shopify-connect")
def connect_shopify(shopify_token: str = Header(alias="X-Shopify-Session-Token"),
                    user: User = Depends(account_user), db: Session = Depends(get_db), force: bool = False):
    # Require both account ownership and a valid Shopify session. Never accept
    # a caller-supplied shop domain, client ID, or client secret.
    session = verify_shopify_session(shopify_token)
    domain = session["shop_domain"]
    try:
        db.query(User).filter(User.id == user.id).with_for_update().one()
        shop = db.query(Shop).filter(Shop.user_id == user.id, Shop.shop_domain == domain).with_for_update().first()
        if shop and shop.shopify_client_id and shop.shopify_client_id != get_settings().SHOPIFY_CLIENT_ID and not force:
            raise HTTPException(409, "This store is connected using another app. Its existing connection has been preserved.")
        if not shop:
            shop = Shop(user_id=user.id, shop_domain=domain)
            db.add(shop)
            db.flush()
        if not force and shop.shopify_auth_method == "token_exchange" and shop.is_active and shop.access_token and is_fresh(shop.access_token_expires_at) and not missing_scopes(shop.scopes):
            pass
        else:
            exchange_token(shop, shopify_token)
        shop.is_active = True
        shop.uninstalled_at = None
        # Save rotated tokens before the verification request: a transient failure
        # must not discard a newly issued refresh token.
        db.commit()
        shop.scopes = shop.scope = granted_scopes(shop)
        missing = missing_scopes(shop.scopes)
        db.commit()
        if missing:
            return {"connected": False, "approval_required": True,
                    "missing_scopes": missing, "install_url": installation_url(domain),
                    "message": "Approve AliSync permissions in Shopify, then reopen the app. If approval remains unavailable, contact AliSync support."}
        return {"connected": True, "shop_id": shop.id, "shop_domain": shop.shop_domain}
    except Exception:
        db.rollback()
        raise
