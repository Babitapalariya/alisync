import unittest
from unittest.mock import patch

from iop.base import IopClient, IopRequest, sign


class RefreshRequestTests(unittest.TestCase):
    @patch('iop.base.requests.post')
    def test_refresh_sends_and_signs_current_app_key(self, post):
        post.return_value.json.return_value = {'code': '0', 'access_token': 'renewed'}
        for app_key in ('test-app-one', 'test-app-two'):
            with self.subTest(app_key=app_key):
                request = IopRequest('/auth/token/refresh', 'POST')
                request.add_api_param('refresh_token', 'test-refresh-token')
                result = IopClient('https://example.com/rest', app_key, 'test-secret').execute(request)
                payload = post.call_args.args[1].copy()
                self.assertEqual(payload['app_key'], app_key)
                self.assertNotIn('533788', payload)
                self.assertEqual(payload['refresh_token'], 'test-refresh-token')
                self.assertEqual(payload['method'], '/auth/token/refresh')
                signature = payload.pop('sign')
                self.assertEqual(signature, sign('test-secret', '/auth/token/refresh', payload))
                self.assertEqual(result.body['access_token'], 'renewed')


if __name__ == '__main__':
    unittest.main()
