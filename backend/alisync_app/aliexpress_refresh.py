"""Renew the current user's AliExpress token without committing caller changes."""
from datetime import datetime, timedelta, timezone
import re
import logging
import sys
from fastapi import HTTPException
from sqlalchemy.orm import Session
from iop.base import IopClient, IopRequest
from .config import get_settings
from .models import AliExpressToken
from .aliexpress_oauth import app_credentials


def refresh_diagnostics(token):
    """Non-secret expiry and scheduler details for the authenticated account."""
    operations = sys.modules.get('alisync_app.operations')
    scheduler = getattr(operations, 'scheduler', None)
    job = scheduler.get_job('aliexpress_token_refresh') if scheduler else None
    expiry = None
    if token and token.updated_at is not None and token.expires_in is not None:
        updated = token.updated_at
        if updated.tzinfo is None:
            updated = updated.replace(tzinfo=timezone.utc)
        expiry = updated + timedelta(seconds=token.expires_in)
    return {
        'server_time_utc': datetime.now(timezone.utc).isoformat(),
        'access_token_expires_at': expiry.isoformat() if expiry else None,
        'refresh_due_at': (expiry-timedelta(minutes=5)).isoformat() if expiry else None,
        'refresh_token_saved': bool(token and token.refresh_token),
        'scheduler_running': bool(scheduler and scheduler.running),
        'job_registered': bool(job),
        'next_check_at': str(getattr(job, 'next_run_time', None)) if job else None,
        'scheduler_scope': 'current_backend_process',
    }


def refresh_tokens_background():
    """Renew due tokens without requiring an open browser."""
    from .database import SessionLocal

    with SessionLocal() as db:
        candidates = db.query(AliExpressToken.user_id, AliExpressToken.updated_at,
                              AliExpressToken.expires_in).all()
    for candidate in candidates:
        if not needs_refresh(candidate):
            continue
        try:
            with SessionLocal() as db:
                # Renewal rechecks expiry under the existing row lock.
                renew_token(db, candidate.user_id)
        except HTTPException as exc:
            detail = exc.detail if isinstance(exc.detail, dict) else {}
            # Only log allowlisted codes, never raw provider messages or tokens.
            reason = str(detail.get('reason', 'request_failed'))
            provider = str(detail.get('provider_code') or 'none')
            reason = reason if re.fullmatch(r'[A-Za-z0-9_.-]{1,80}', reason) else 'unknown'
            provider = provider if re.fullmatch(r'[A-Za-z0-9_.-]{1,80}', provider) else 'unknown'
            logging.getLogger(__name__).warning(
                'AliExpress background renewal failed user=%s status=%s reason=%s provider=%s',
                candidate.user_id, exc.status_code, reason, provider)
        except Exception:
            # Never log credentials or raw provider responses; continue other users.
            logging.getLogger(__name__).warning(
                'AliExpress background renewal failed for user %s', candidate.user_id)


def access_token_expired(token):
    """Unknown expiry is not evidence of a usable saved authorization."""
    if not token or token.updated_at is None or token.expires_in is None:
        return True
    updated = token.updated_at
    if updated.tzinfo is None:
        updated = updated.replace(tzinfo=timezone.utc)
    return updated + timedelta(seconds=token.expires_in) <= datetime.now(timezone.utc)


def needs_refresh(token):
    if token.updated_at is None or token.expires_in is None:
        return False
    updated = token.updated_at
    if updated.tzinfo is None:
        updated = updated.replace(tzinfo=timezone.utc)
    return updated + timedelta(seconds=token.expires_in) <= datetime.now(timezone.utc) + timedelta(minutes=5)


def reconnect_error(reason="refresh_rejected", provider_code=None):
    messages = {
        "token_missing": "No AliExpress authorization is saved.",
        "credentials_missing": "AliExpress app credentials are missing.",
        "refresh_token_missing": "This AliExpress authorization has no saved refresh token.",
        "app_mismatch": "The saved token belongs to a different AliExpress App Key.",
        "identity_missing": "AliExpress refresh did not return the account identity needed to verify the connection.",
        "account_mismatch": "AliExpress refresh returned a different account; the saved connection was not changed.",
        "invalid_expiry": "AliExpress refresh returned an invalid token lifetime.",
        "refresh_rejected": "AliExpress did not return a renewed access token.",
    }
    message = messages[reason]
    if provider_code:
        message += f" Provider code: {provider_code}."
    return HTTPException(409, {"code": "aliexpress_reconnect_required", "reason": reason,
        "provider_code": provider_code,
        "message": message + " Use Connect AliExpress to authorize your original buyer account again."})


def renew_token(db, user_id, force=False):
    with Session(bind=db.get_bind(), expire_on_commit=False) as renewal:
        with renewal.begin():
            token = renewal.query(AliExpressToken).filter_by(user_id=user_id).with_for_update().first()
            if not token:
                raise reconnect_error("token_missing")
            if not force and not needs_refresh(token):
                return
            app_key, app_secret, _ = app_credentials()
            if not token.refresh_token:
                raise reconnect_error("refresh_token_missing")
            if token.oauth_app_key != app_key:
                raise reconnect_error("app_mismatch")
            try:
                client = IopClient(get_settings().ALIEXPRESS_API_URL, app_key, app_secret)
                request = IopRequest('/auth/token/refresh', 'POST')
                request.add_api_param('refresh_token', token.refresh_token)
                data = client.execute(request).body
            except Exception:
                raise HTTPException(502, "AliExpress token refresh is temporarily unavailable. Try again shortly.") from None
            if not isinstance(data, dict) or not data.get('access_token'):
                # Never return the raw OAuth body, which can contain secrets.
                code = str(data.get('code') or data.get('error_code') or '') if isinstance(data, dict) else ''
                code = code if re.fullmatch(r'[A-Za-z0-9_.-]{1,80}', code) else None
                raise reconnect_error(provider_code=code)
            if token.account_id and not data.get('user_id'):
                raise reconnect_error("identity_missing")
            if token.account_id and str(data.get('user_id') or '') != str(token.account_id):
                raise reconnect_error("account_mismatch")
            try:
                expires = int(data['expires_in'])
                if expires <= 0:
                    raise ValueError()
            except (KeyError, TypeError, ValueError):
                raise reconnect_error("invalid_expiry")
            token.access_token = data['access_token']
            token.refresh_token = data.get('refresh_token') or token.refresh_token
            token.expires_in = expires
            token.updated_at = datetime.now(timezone.utc)
