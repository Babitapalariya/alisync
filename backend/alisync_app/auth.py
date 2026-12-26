"""AliExpress-token compatibility helpers for the operational API."""

from fastapi import HTTPException
from sqlalchemy.orm import Session

from .models import AliExpressToken, Shop


def get_latest_token(db: Session, shop_id: int | None = None) -> AliExpressToken:
    """Return only the current authenticated user's AliExpress token."""
    user_id = db.info.get("user_id")
    if not user_id and db.info.get("shop_id"):
        shop = db.query(Shop).filter(Shop.id == db.info["shop_id"]).first()
        user_id = shop.user_id if shop else None
        if user_id:
            db.info["user_id"] = user_id
    if not user_id:
        raise HTTPException(401, "Authenticated user context is required")
    selected_shop_id = shop_id or db.info.get("shop_id")
    if selected_shop_id:
        selected_shop = db.get(Shop, selected_shop_id)
        if not selected_shop or selected_shop.user_id != user_id:
            raise HTTPException(403, "AliExpress user and Shopify store context do not match")
    token = (
        db.query(AliExpressToken)
        .filter(AliExpressToken.user_id == user_id)
        .populate_existing()
        .order_by(AliExpressToken.updated_at.desc())
        .first()
    )
    if not token:
        raise HTTPException(409, "Connect an AliExpress account first")
    app_key, _, _ = get_aliexpress_credentials(db)
    if not token.account_id or token.oauth_app_key != app_key:
        raise HTTPException(409, "Reconnect your AliExpress buyer account to authorize AliSync.")
    from .aliexpress_refresh import needs_refresh, renew_token
    if needs_refresh(token):
        renew_token(db, user_id)
        db.refresh(token)
    return token


def get_aliexpress_credentials(db: Session) -> tuple[str, str, str]:
    """Application credentials are server-owned; buyer tokens remain user-owned."""
    from .aliexpress_oauth import app_credentials
    user_id = db.info.get("user_id")
    if not user_id and db.info.get("shop_id"):
        shop = db.query(Shop).filter(Shop.id == db.info["shop_id"]).first()
        user_id = shop.user_id if shop else None
    if not user_id:
        raise HTTPException(401, "Authenticated user context is required")
    return app_credentials()
