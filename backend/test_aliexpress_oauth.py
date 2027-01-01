"""In-memory buyer isolation tests. All AliExpress requests are mocked."""
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from alisync_app.database import Base
from alisync_app.models import User, Shop, AliExpressToken, AliExpressOAuthState
from alisync_app import aliexpress_oauth as oauth
from alisync_app.auth import get_latest_token
from alisync_app.aliexpress_refresh import renew_token
from alisync_app import order_supplier


class BuyerOAuthTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        self.settings = SimpleNamespace(ALIEXPRESS_APP_KEY='shared-app',
            ALIEXPRESS_APP_SECRET='test-only-secret',
            ALIEXPRESS_REDIRECT_URI='https://test.invalid/app/aliexpress/callback',
            ALIEXPRESS_API_URL='https://api-sg.aliexpress.com/rest')
        self.enterContext(patch.object(oauth, 'get_settings', return_value=self.settings))
        self.client = self.enterContext(patch.object(oauth, 'IopClient'))
        self.users = [User(id=i, email=f'user{i}@test.invalid', password_hash='test') for i in (1, 2)]
        self.db.add_all(self.users)
        self.db.add_all([Shop(id=i, user_id=i, shop_domain=f'shop{i}.myshopify.com') for i in (1, 2)])
        self.db.commit()

    def start(self, user=1):
        url = oauth.begin_authorization(self.db, self.users[user-1])['auth_url']
        args = parse_qs(urlsplit(url).query)
        self.assertEqual(args['client_id'], ['shared-app'])
        self.assertNotIn(self.settings.ALIEXPRESS_APP_SECRET, url)
        return args['state'][0]

    def test_expired_connection_status_recovers_after_renewal_without_oauth(self):
        from alisync_app.routes import connection_status
        token = AliExpressToken(user_id=1, account_id='buyer-1', oauth_app_key='shared-app',
            access_token='old-test-token', refresh_token='test-refresh', expires_in=3600,
            updated_at=datetime.now(timezone.utc).replace(tzinfo=None)-timedelta(hours=2))
        self.db.add(token); self.db.commit()
        status = connection_status(db=self.db, user=self.users[0])['aliexpress']
        self.assertFalse(status['connected'])
        self.assertTrue(status['identity_verified'])
        self.assertTrue(status['access_token_expired'])
        self.assertTrue(status['refresh_due'])
        self.assertNotIn('test-refresh', str(status))
        with patch('alisync_app.aliexpress_refresh.IopClient') as client:
            client.return_value.execute.return_value.body = {'access_token':'new-test-token',
                'refresh_token':'rotated-test-refresh', 'expires_in':3600, 'user_id':'buyer-1'}
            renew_token(self.db, 1)
        self.db.expire_all()
        status = connection_status(db=self.db, user=self.users[0])['aliexpress']
        self.assertTrue(status['connected'])
        self.assertFalse(status['access_token_expired'])
        self.assertFalse(connection_status(db=self.db, user=self.users[1])['aliexpress']['connected'])

    def test_reviewer_preflight_is_read_only_and_does_not_certify_live_access(self):
        from reviewer_preflight import inspect
        user = self.users[0]
        user.password_hash = 'private-password-hash'
        self.db.commit()
        with patch('reviewer_preflight.get_settings', return_value=SimpleNamespace(
                ALIEXPRESS_ORDER_CREATE_ENABLED=False, ORDER_AUTO_FULFILL=False)), \
                patch('reviewer_preflight.plan_name', return_value='free'):
            result = inspect(self.db, user.email, 'shop1.myshopify.com')
        self.assertFalse(result['local_checks_pass'])
        self.assertFalse(result['live_review_verified'])
        self.assertTrue(result['checks']['requested_store_linked'] is False)
        self.assertNotIn('private-password-hash', str(result))
        self.assertFalse(self.db.dirty)
        self.assertFalse(self.db.new)

    def test_embedded_return_is_bound_to_owned_store(self):
        self.settings.SHOPIFY_APP_HANDLE = 'alisync-1'
        self.db.add(Shop(id=3, user_id=1, shop_domain='second-store.myshopify.com'))
        self.db.commit()
        for shop_id, domain in [(1, 'shop1'), (3, 'second-store')]:
            url = oauth.begin_authorization(self.db, self.users[0], shop_id, True)['auth_url']
            state = parse_qs(urlsplit(url).query)['state'][0]
            self.client.return_value.execute.return_value.body = {
                'user_id': 'buyer-1', 'access_token': 'token-1', 'expires_in': 3600}
            _, target = oauth.finish_authorization(self.db, state, 'code', with_return_url=True)
            self.assertEqual(target, f'https://admin.shopify.com/store/{domain}/apps/alisync-1')
        with self.assertRaises(HTTPException) as error:
            oauth.begin_authorization(self.db, self.users[0], 2, True)
        self.assertEqual(error.exception.status_code, 403)

    def test_standalone_return_keeps_frontend_fallback(self):
        self.client.return_value.execute.return_value.body = {
            'user_id': 'buyer-1', 'access_token': 'token-1', 'expires_in': 3600}
        _, target = oauth.finish_authorization(self.db, self.start(), 'code', with_return_url=True)
        self.assertIsNone(target)

    def connect(self, user=1, identity=None, refresh='refresh-fixture'):
        self.client.return_value.execute.return_value.body = {
            'user_id': identity or f'buyer-{user}', 'access_token': f'token-{user}',
            'refresh_token': refresh, 'expires_in': 3600}
        return oauth.finish_authorization(self.db, self.start(user), 'code-fixture')

    def test_two_buyers_order_requests_use_only_their_own_tokens(self):
        self.connect(1); self.connect(2)
        with patch.object(order_supplier, '_call', return_value={'test_method_response': {'result': {}}}) as call:
            for user in (1, 2):
                self.db.info.update(user_id=user, shop_id=user)
                order_supplier.call(self.db, 'test.method', {}, order_supplier.connection(self.db))
                self.assertEqual(call.call_args.args[2:5],
                                 (f'token-{user}', 'shared-app', 'test-only-secret'))
        self.db.info.update(user_id=1, shop_id=2)
        with self.assertRaises(HTTPException) as error:
            get_latest_token(self.db)
        self.assertEqual(error.exception.status_code, 403)

    def test_no_fallback_to_another_users_token(self):
        self.connect(1)
        self.db.info.update(user_id=2, shop_id=2)
        with self.assertRaises(HTTPException) as error:
            get_latest_token(self.db)
        self.assertEqual(error.exception.status_code, 409)

    def test_callback_state_is_random_hashed_single_use_and_user_bound(self):
        state = self.start(2)
        self.assertNotEqual(state, self.db.query(AliExpressOAuthState).one().state_hash)
        self.client.return_value.execute.return_value.body = {
            'user_id': 'buyer-2', 'access_token': 'token-2', 'expires_in': 3600}
        oauth.finish_authorization(self.db, state, 'code')
        self.assertEqual(self.db.query(AliExpressToken).one().user_id, 2)
        self.client.reset_mock()
        with self.assertRaises(HTTPException):
            oauth.finish_authorization(self.db, state, 'code')
        self.client.assert_not_called()

    def test_expired_state_denial_and_configuration_change_do_not_exchange(self):
        state = self.start()
        self.db.query(AliExpressOAuthState).one().expires_at = datetime.now(timezone.utc).replace(tzinfo=None)-timedelta(seconds=1)
        self.db.commit()
        with self.assertRaises(HTTPException):
            oauth.finish_authorization(self.db, state, 'code')
        state = self.start()
        with self.assertRaises(HTTPException):
            oauth.finish_authorization(self.db, state, '', denied=True)
        state = self.start()
        self.settings.ALIEXPRESS_APP_KEY = 'changed'
        with self.assertRaises(HTTPException):
            oauth.finish_authorization(self.db, state, 'code')
        self.client.assert_not_called()

    def test_switching_buyer_does_not_overwrite_original(self):
        self.connect()
        with self.assertRaises(HTTPException) as error:
            self.connect(identity='wrong-buyer')
        self.assertEqual(error.exception.status_code, 409)
        self.db.rollback()
        self.assertEqual(self.db.query(AliExpressToken).one().account_id, 'buyer-1')

    def test_reconnect_does_not_reuse_old_refresh_token(self):
        self.connect()
        self.connect(refresh=None)
        self.assertIsNone(self.db.query(AliExpressToken).one().refresh_token)

    def test_raw_provider_errors_never_expose_tokens(self):
        for response in [{'access_token': 'sensitive'}, {'message': 'sensitive'}, None]:
            state = self.start()
            self.client.return_value.execute.return_value.body = response
            with self.assertRaises(HTTPException) as error:
                oauth.finish_authorization(self.db, state, 'code')
            self.assertNotIn('sensitive', str(error.exception.detail))
        state = self.start()
        self.client.side_effect = RuntimeError('sensitive')
        with self.assertRaises(HTTPException) as error:
            oauth.finish_authorization(self.db, state, 'code')
        self.assertNotIn('sensitive', str(error.exception.detail))

    def test_shared_app_refresh_changes_only_selected_user(self):
        self.connect(1); self.connect(2)
        with patch('alisync_app.aliexpress_refresh.IopClient') as client:
            client.return_value.execute.return_value.body = {
                'user_id':'buyer-2', 'access_token':'renewed-2',
                'refresh_token':'new-refresh-2', 'expires_in':3600}
            renew_token(self.db, 2, force=True)
            self.assertEqual(client.call_args.args[1:], ('shared-app', 'test-only-secret'))
        self.db.expire_all()
        self.assertEqual(self.db.query(AliExpressToken).filter_by(user_id=1).one().access_token, 'token-1')
        self.assertEqual(self.db.query(AliExpressToken).filter_by(user_id=2).one().access_token, 'renewed-2')

    def test_old_app_token_requires_reauthorization_before_api_use(self):
        self.connect()
        self.settings.ALIEXPRESS_APP_KEY = 'new-app'
        self.db.info.update(user_id=1, shop_id=1)
        with self.assertRaises(HTTPException):
            get_latest_token(self.db)

    def test_missing_configuration_and_invalid_callback_fail_closed(self):
        self.settings.ALIEXPRESS_APP_SECRET = ''
        with self.assertRaises(HTTPException):
            self.start()
        self.settings.ALIEXPRESS_APP_SECRET = 'fixture'
        self.settings.ALIEXPRESS_REDIRECT_URI = 'http://localhost.attacker.invalid/app/callback'
        with self.assertRaises(HTTPException):
            self.start()

    def test_production_proxy_callback_is_preserved_in_authorization(self):
        self.settings.ALIEXPRESS_REDIRECT_URI = 'https://alisync.retradviews.com/api/aliexpress/callback'
        url = oauth.begin_authorization(self.db, self.users[0])['auth_url']
        self.assertEqual(parse_qs(urlsplit(url).query)['redirect_uri'],
                         [self.settings.ALIEXPRESS_REDIRECT_URI])

    def test_backend_callback_route_and_old_manual_endpoints(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from alisync_app.routes import router
        from alisync_app.database import get_db
        from alisync_app.security import current_user
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_db] = lambda: self.db
        app.dependency_overrides[current_user] = lambda: self.users[0]
        with TestClient(app) as client:
            login = client.get('/app/login')
            self.assertEqual(login.status_code, 200)
            state = parse_qs(urlsplit(login.json()['auth_url']).query)['state'][0]
            self.client.return_value.execute.return_value.body = {
                'user_id': 'buyer-1', 'access_token': 'private-fixture', 'expires_in': 3600}
            result = client.get('/app/aliexpress/callback', params={'state': state, 'code': 'code'}, follow_redirects=False)
            self.assertEqual(result.status_code, 307)
            self.assertIn('aliexpress=connected', result.headers['location'])
            self.assertEqual(result.headers['cache-control'], 'no-store')
            self.assertNotIn('private-fixture', str(result.headers))
            replay = client.get('/app/callback', params={'state': state, 'code': 'code'})
            self.assertEqual(replay.status_code, 400)
            manual = client.post('/app/aliexpress/exchange-code', json={'code': 'manual-code'})
            self.assertEqual(manual.status_code, 410)


if __name__ == '__main__':
    unittest.main()
