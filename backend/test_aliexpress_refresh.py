import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from fastapi import HTTPException
from alisync_app.aliexpress_refresh import needs_refresh, renew_token, reconnect_error


class RefreshTests(unittest.TestCase):
    def test_failure_reasons_are_distinct(self):
        for reason in ['refresh_token_missing', 'app_mismatch', 'identity_missing', 'account_mismatch']:
            error = reconnect_error(reason)
            self.assertEqual(error.detail['reason'], reason)
            self.assertEqual(error.detail['code'], 'aliexpress_reconnect_required')
        self.assertIn('Provider code: InvalidRefreshToken', reconnect_error(provider_code='InvalidRefreshToken').detail['message'])
    def test_expiry_boundary(self):
        now = datetime.now(timezone.utc)
        for age, expected in [(0, False), (3600, True), (3400, True)]:
            self.assertEqual(needs_refresh(SimpleNamespace(updated_at=now-timedelta(seconds=age),
                                                         expires_in=3600)), expected)
        self.assertFalse(needs_refresh(SimpleNamespace(updated_at=None, expires_in=None)))

    @patch('alisync_app.aliexpress_refresh.app_credentials', return_value=('app', 'secret', 'https://example.com/app/callback'))
    @patch('alisync_app.aliexpress_refresh.IopClient')
    @patch('alisync_app.aliexpress_refresh.Session')
    def test_rotation_and_account_isolation(self, session, client, decrypt):
        token = SimpleNamespace(account_id='account1', access_token='old', refresh_token='refresh',
                                oauth_app_key='app', expires_in=0,
                                updated_at=datetime.now(timezone.utc)-timedelta(days=1))
        credentials = SimpleNamespace(app_key='app', app_secret_encrypted='encrypted')
        db = MagicMock()
        renewal = session.return_value.__enter__.return_value
        renewal.query.return_value.filter_by.return_value.with_for_update.return_value.first.return_value=token
        renewal.query.return_value.filter_by.return_value.first.return_value=credentials
        client.return_value.execute.return_value.body={'access_token':'new','refresh_token':'rotated',
                                                       'expires_in':3600,'user_id':'account1'}
        renew_token(db, 10, force=True)
        self.assertEqual(token.access_token, 'new')
        self.assertEqual(token.refresh_token, 'rotated')
        db.commit.assert_not_called()
        client.reset_mock()
        renew_token(db, 10)
        client.assert_not_called()
        client.return_value.execute.return_value.body={'access_token':'wrong','expires_in':3600,'user_id':'other'}
        with self.assertRaises(HTTPException):
            renew_token(db, 10, force=True)
        self.assertEqual(token.access_token, 'new')
        token.refresh_token=None
        client.reset_mock()
        with self.assertRaises(HTTPException):
            renew_token(db, 10, force=True)
        client.assert_not_called()

    def test_saved_secret_is_optional_in_schema(self):
        from alisync_app.schemas import AliExpressCredentialRequest
        p=AliExpressCredentialRequest(app_key='12345', redirect_uri='https://example.com/callback')
        self.assertEqual(p.app_secret, '')
