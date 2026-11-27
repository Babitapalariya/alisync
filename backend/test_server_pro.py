import unittest
from types import SimpleNamespace
from unittest.mock import patch
from alisync_app.subscriptions import pro_test_access, plan_name
class ServerProTests(unittest.TestCase):
 def test_scoped_expiry(self):
  cfg=SimpleNamespace(PRO_TEST_USER_ID='4',PRO_TEST_SHOP_DOMAIN='test.myshopify.com',PRO_TEST_UNTIL='2099-01-01T00:00:00Z')
  shop=SimpleNamespace(user_id=4,shop_domain='test.myshopify.com',is_active=True)
  with patch('alisync_app.subscriptions.get_settings',return_value=cfg):
   self.assertTrue(pro_test_access(shop));self.assertEqual(plan_name(shop),'pro')
   for field,value in [('user_id',5),('shop_domain','other.myshopify.com'),('is_active',False)]:
    old=getattr(shop,field);setattr(shop,field,value);self.assertFalse(pro_test_access(shop));setattr(shop,field,old)
   for value in ['', 'bad', '2020-01-01T00:00:00Z','2099-01-01']:
    cfg.PRO_TEST_UNTIL=value;self.assertFalse(pro_test_access(shop))
