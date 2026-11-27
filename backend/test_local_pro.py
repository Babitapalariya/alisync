import unittest
from types import SimpleNamespace
from unittest.mock import patch, Mock
from alisync_app import subscriptions as s, billing
class LocalProTests(unittest.TestCase):
 def test_local_user_only(self):
  cfg=SimpleNamespace(LOCAL_PRO_TEST_USER_ID='10',FRONTEND_URL='http://localhost:3002',MYSQL_URL='mysql://root@localhost/test')
  shop=SimpleNamespace(user_id=10,is_active=True,plan_name='free',subscription_status='none')
  with patch.object(s,'get_settings',return_value=cfg):
   self.assertEqual(s.plan_name(shop),'pro')
   db=Mock()
   with patch.object(billing,'graphql') as remote:
    self.assertEqual(billing.reconcile(db,shop),[])
    remote.assert_not_called();db.commit.assert_not_called()
   self.assertEqual(shop.plan_name,'free')
   for field,value in [('user_id',11),('is_active',False)]:
    old=getattr(shop,field);setattr(shop,field,value);self.assertFalse(s.local_pro_test(shop));setattr(shop,field,old)
   for field,value in [('LOCAL_PRO_TEST_USER_ID',''),('FRONTEND_URL','https://live.example'),('MYSQL_URL','mysql://root@remote.example/test')]:
    old=getattr(cfg,field);setattr(cfg,field,value);self.assertFalse(s.local_pro_test(shop));setattr(cfg,field,old)
if __name__=='__main__':unittest.main()
