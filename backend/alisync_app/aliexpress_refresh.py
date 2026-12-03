"""Renew the current user's AliExpress token without committing caller changes."""
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from sqlalchemy.orm import Session
from iop.base import IopClient, IopRequest
from .config import get_settings
from .models import AliExpressToken, AliExpressCredential
from .security import decrypt_secret


def needs_refresh(token):
    if token.updated_at is None or token.expires_in is None:
        return False
    updated = token.updated_at
    if updated.tzinfo is None:
        updated = updated.replace(tzinfo=timezone.utc)
    return updated + timedelta(seconds=token.expires_in) <= datetime.now(timezone.utc) + timedelta(minutes=5)


def reconnect_error():
    return HTTPException(409, "AliExpress authorization expired or could not be renewed. "
                         "Click Reconnect AliExpress on the dashboard to continue.")


def renew_token(db, user_id, force=False):
    with Session(bind=db.get_bind(), expire_on_commit=False) as renewal:
        with renewal.begin():
            token = renewal.query(AliExpressToken).filter_by(user_id=user_id).with_for_update().first()
            if not token:
                raise reconnect_error()
            if not force and not needs_refresh(token):
                return
            credentials = renewal.query(AliExpressCredential).filter_by(user_id=user_id).first()
            if not credentials or not token.refresh_token:
                raise reconnect_error()
            if token.oauth_app_key and token.oauth_app_key != credentials.app_key:
                raise reconnect_error()
            try:
                client = IopClient(get_settings().ALIEXPRESS_API_URL, credentials.app_key,
                                   decrypt_secret(credentials.app_secret_encrypted))
                request = IopRequest('/auth/token/refresh', 'POST')
                request.add_api_param('refresh_token', token.refresh_token)
                data = client.execute(request).body
            except Exception:
                raise HTTPException(502, "AliExpress token refresh is temporarily unavailable. Try again shortly.") from None
            if not isinstance(data, dict) or not data.get('access_token'):
                raise reconnect_error()
            if token.account_id and str(data.get('user_id') or '') != str(token.account_id):
                raise reconnect_error()
            try:
                expires = int(data['expires_in'])
                if expires <= 0:
                    raise ValueError()
            except (KeyError, TypeError, ValueError):
                raise reconnect_error()
            token.access_token = data['access_token']
            token.refresh_token = data.get('refresh_token') or token.refresh_token
            token.expires_in = expires
            token.updated_at = datetime.now(timezone.utc)
