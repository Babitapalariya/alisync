import unittest
import json
from types import SimpleNamespace
from unittest.mock import patch
from alisync_app.subscriptions import pro_test_access, plan_name
class ServerProTests(unittest.TestCase):
 def test_multiple_grants_keep_user_store_pairs_isolated(self):
  grants=[{'user_id':1,'shop_domain':'one.myshopify.com','until':'2099-01-01T00:00:00Z'},
          {'user_id':4,'shop_domain':'four.myshopify.com','until':'2099-01-01T00:00:00Z'}]
  cfg=SimpleNamespace(PRO_TEST_GRANTS=json.dumps(grants))
  with patch('alisync_app.subscriptions.get_settings',return_value=cfg):
   for uid,domain,active,expected in [(1,'one.myshopify.com',True,True),(4,'four.myshopify.com',True,True),
       (1,'four.myshopify.com',True,False),(4,'one.myshopify.com',True,False),
       (2,'one.myshopify.com',True,False),(1,'one.myshopify.com',False,False)]:
    self.assertEqual(pro_test_access(SimpleNamespace(user_id=uid,shop_domain=domain,is_active=active)),expected)
   shop=SimpleNamespace(user_id=1,shop_domain='one.myshopify.com',is_active=True)
   for value in ['bad','{}','[null]',json.dumps([dict(grants[0],until='2020-01-01T00:00:00Z')]),
                 json.dumps([dict(grants[0],until='2099-01-01')])]:
    cfg.PRO_TEST_GRANTS=value
    self.assertFalse(pro_test_access(shop))
 def test_scoped_expiry(self):
  cfg=SimpleNamespace(PRO_TEST_USER_ID='4',PRO_TEST_SHOP_DOMAIN='test.myshopify.com',PRO_TEST_UNTIL='2099-01-01T00:00:00Z')
  shop=SimpleNamespace(user_id=4,shop_domain='test.myshopify.com',is_active=True)
  with patch('alisync_app.subscriptions.get_settings',return_value=cfg):
   self.assertTrue(pro_test_access(shop));self.assertEqual(plan_name(shop),'pro')
   for field,value in [('user_id',5),('shop_domain','other.myshopify.com'),('is_active',False)]:
    old=getattr(shop,field);setattr(shop,field,value);self.assertFalse(pro_test_access(shop));setattr(shop,field,old)
   for value in ['', 'bad', '2020-01-01T00:00:00Z','2099-01-01']:
    cfg.PRO_TEST_UNTIL=value;self.assertFalse(pro_test_access(shop))
