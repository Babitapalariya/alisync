"""Server-owned app configuration and single-use, user-bound buyer authorization."""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode, urlsplit

from fastapi import HTTPException
from iop.base import IopClient, IopRequest

from .config import get_settings
from .models import AliExpressOAuthState, AliExpressToken, User


def app_credentials():
    settings = get_settings()
    key = settings.ALIEXPRESS_APP_KEY.strip()
    secret = settings.ALIEXPRESS_APP_SECRET.strip()
    redirect = settings.ALIEXPRESS_REDIRECT_URI.strip()
    parsed = urlsplit(redirect)
    if (not key or not secret or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment
            or parsed.path not in ("/app/aliexpress/callback", "/app/callback", "/api/aliexpress/callback")
            or not (parsed.scheme == "https" or
                    (parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1")))):
        raise HTTPException(503, "AliExpress connection is not configured by the app operator. Please contact support.")
    return key, secret, redirect


def begin_authorization(db, user):
    key, _, redirect = app_credentials()
    nonce = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    db.query(AliExpressOAuthState).filter(AliExpressOAuthState.expires_at < now).delete()
    db.add(AliExpressOAuthState(state_hash=hashlib.sha256(nonce.encode()).hexdigest(),
        user_id=user.id, app_key=key, redirect_uri=redirect,
        expires_at=now + timedelta(minutes=10)))
    db.commit()
    query = urlencode(dict(response_type="code", force_auth="true", redirect_uri=redirect,
                          client_id=key, state=nonce))
    return {"auth_url": "https://api-sg.aliexpress.com/oauth/authorize?" + query}


def finish_authorization(db, state, code, denied=False):
    if not state or len(state) > 128:
        raise HTTPException(400, "Invalid or expired AliExpress authorization. Connect again.")
    digest = hashlib.sha256(state.encode()).hexdigest()
    row = db.get(AliExpressOAuthState, digest)
    if not row or row.expires_at < datetime.now(timezone.utc).replace(tzinfo=None):
        raise HTTPException(400, "Invalid or expired AliExpress authorization. Connect again.")
    user_id, saved_key, saved_redirect = row.user_id, row.app_key, row.redirect_uri
    # Atomic deletion also prevents replay across backend workers.
    consumed = db.query(AliExpressOAuthState).filter_by(state_hash=digest).delete()
    db.commit()
    if consumed != 1:
        raise HTTPException(400, "AliExpress authorization has already been used. Connect again.")
    if denied or not code:
        raise HTTPException(400, "AliExpress authorization was not completed. Connect again when ready.")
    key, secret, redirect = app_credentials()
    if (key, redirect) != (saved_key, saved_redirect):
        raise HTTPException(409, "AliExpress configuration changed. Connect again.")
    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(401, "User account is unavailable")
    try:
        client = IopClient(get_settings().ALIEXPRESS_API_URL, key, secret)
        request = IopRequest("/auth/token/create", "POST")
        request.add_api_param("app_key", key)
        request.add_api_param("code", code.strip())
        data = client.execute(request).body
    except Exception:
        raise HTTPException(502, "AliExpress authorization could not be completed. Please connect again.") from None
    if not isinstance(data, dict) or not data.get("access_token") or not data.get("user_id"):
        raise HTTPException(502, "AliExpress did not return a verified account. Check app permissions and connect again.")
    try:
        expires = int(data["expires_in"])
        if expires <= 0:
            raise ValueError()
    except (KeyError, TypeError, ValueError):
        raise HTTPException(502, "AliExpress returned an invalid authorization lifetime.") from None
    # Serialize connection changes for a user; never select another user's token.
    db.query(User).filter_by(id=user_id).with_for_update().one()
    token = db.query(AliExpressToken).filter_by(user_id=user_id).with_for_update().first()
    identity = str(data["user_id"])
    if token and token.account_id and token.account_id != identity:
        raise HTTPException(409, "A different AliExpress account was selected. Reconnect the original purchasing account to keep your existing orders accessible.")
    if not token:
        token = AliExpressToken(user_id=user_id)
        db.add(token)
    token.account_id = identity
    token.account_label = str(data.get("user_nick") or identity)[:255]
    token.oauth_app_key = key
    token.access_token = data["access_token"]
    # Never carry a refresh token from an older authorization or another app.
    token.refresh_token = data.get("refresh_token") or None
    token.expires_in = expires
    token.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    return token
