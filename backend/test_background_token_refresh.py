import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch


class BackgroundRefreshTests(unittest.TestCase):
    def test_diagnostics_without_scheduler_or_expiry(self):
        from alisync_app.aliexpress_refresh import refresh_diagnostics
        with patch.dict('sys.modules', {'alisync_app.operations': None}):
            result = refresh_diagnostics(None)
        self.assertFalse(result['scheduler_running'])
        self.assertFalse(result['job_registered'])
        self.assertIsNone(result['access_token_expires_at'])

    def test_diagnostics_reports_expiry_without_secrets(self):
        from alisync_app.aliexpress_refresh import refresh_diagnostics
        token = SimpleNamespace(updated_at=datetime(2026, 12, 5), expires_in=86400,
                                refresh_token='secret-not-for-output')
        result = refresh_diagnostics(token)
        self.assertEqual(result['access_token_expires_at'], '2026-12-06T00:00:00+00:00')
        self.assertEqual(result['refresh_due_at'], '2026-12-05T23:55:00+00:00')
        self.assertNotIn(token.refresh_token, str(result))

    @patch('alisync_app.aliexpress_refresh.renew_token')
    @patch('alisync_app.database.SessionLocal')
    def test_ali_skips_fresh_and_continues_after_failure(self, sessions, renew):
        from alisync_app.aliexpress_refresh import refresh_tokens_background
        now = datetime.now(timezone.utc)
        sessions.return_value.__enter__.return_value.query.return_value.all.return_value = [
            SimpleNamespace(user_id=1, updated_at=now, expires_in=86400),
            SimpleNamespace(user_id=2, updated_at=now-timedelta(days=2), expires_in=86400),
            SimpleNamespace(user_id=3, updated_at=now-timedelta(days=2), expires_in=86400),
        ]
        renew.side_effect = [RuntimeError('unavailable'), None]
        with self.assertLogs('alisync_app.aliexpress_refresh', level='WARNING'):
            refresh_tokens_background()
        self.assertEqual([call.args[1] for call in renew.call_args_list], [2, 3])

    @patch('alisync_app.shop_context.ensure_shopify_access_token')
    @patch('alisync_app.database.SessionLocal')
    def test_shopify_skips_uninstalled_and_continues_after_failure(self, sessions, renew):
        from alisync_app.shopify_exchange import refresh_shopify_tokens_background
        query = sessions.return_value.__enter__.return_value.query.return_value
        query.filter.return_value.all.return_value = [SimpleNamespace(id=i) for i in range(1, 5)]
        query.filter.return_value.with_for_update.return_value.first.side_effect = [
            SimpleNamespace(id=1, uninstalled_at='removed'), None,
            SimpleNamespace(id=3, uninstalled_at=None), SimpleNamespace(id=4, uninstalled_at=None),
        ]
        renew.side_effect = [RuntimeError('unavailable'), None]
        with self.assertLogs('alisync_app.shopify_exchange', level='WARNING'):
            refresh_shopify_tokens_background()
        self.assertEqual([call.args[0].id for call in renew.call_args_list], [3, 4])
