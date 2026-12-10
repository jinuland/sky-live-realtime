"""Anonymous controller actions and the existing private-mode boundary."""
import json, os, unittest
from unittest.mock import patch
import test_api

class PublicControllerTests(unittest.TestCase):
 def setUp(self):
  test_api.Tests.setUp(self)
  self.s.data['live-studio/prompt-config.json']={'mode':'fast'}
  setting=patch.dict(os.environ,{'PUBLIC_CONTROLLER':'1','ALWAYS_ON':'1'})
  setting.start();self.addCleanup(setting.stop)
 def request(self,data,method='POST'):
  return test_api.api.handler({'headers':{},'body':json.dumps(data),'requestContext':{'http':{'method':method,'sourceIp':'anonymous'}}},None)
 def test_anonymous_can_select_host_and_product_start_heartbeat_and_stop(self):
  r=self.request({'action':'start','productId':'ipad','hostId':'demo-alt'})
  self.assertEqual(r['statusCode'],200)
  control=self.s.data['live-studio/control.json']
  self.assertTrue(control['enabled']);self.assertEqual(control['host']['id'],'demo-alt')
  self.assertEqual(self.request({'action':'heartbeat','playedSeq':7})['statusCode'],200)
  self.assertEqual(self.s.data['live-studio/control.json']['playedSeq'],7)
  self.assertEqual(self.request({'action':'stop'})['statusCode'],200)
  self.assertFalse(self.s.data['live-studio/control.json']['enabled'])
 def test_anonymous_can_change_video_mode(self):
  self.assertEqual(self.request({'action':'mode','mode':'clear'})['statusCode'],200)
  self.assertEqual(self.s.data['live-studio/prompt-config.json']['width'],448)
 def test_anonymous_can_add_product(self):
  result=self.request({'action':'add','name':'Test product','facts':'Verified facts','purchaseUrl':'https://example.com/product'})
  self.assertEqual(result['statusCode'],200)
  self.assertEqual(len(self.s.data['live-studio/catalog.json']['products']),2)
 def test_anonymous_amazon_preview_uses_existing_importer(self):
  with patch('amazon_import.fetch_product',return_value={'name':'Test product'}) as importer:
   result=self.request({'action':'amazon-preview','url':'https://www.amazon.com/dp/B012345678'})
  self.assertEqual(result['statusCode'],200);importer.assert_called_once()
 def test_state_reports_public_controller_without_exposing_keys(self):
  result=self.request({},method='GET');data=json.loads(result['body'])
  self.assertTrue(data['publicController']);self.assertNotIn('OPERATOR_HASH',result['body'])
 def test_invalid_inputs_still_fail_before_state_changes(self):
  self.assertEqual(self.request({'action':'start','productId':'missing'})['statusCode'],400)
  self.assertEqual(self.request({'action':'mode','mode':'invalid'})['statusCode'],400)
  self.assertEqual(self.request({'action':'add','name':'Test','purchaseUrl':'javascript:alert(1)'})['statusCode'],400)
  self.assertFalse(self.s.data['live-studio/control.json']['enabled'])
 def test_public_mode_can_be_disabled(self):
  with patch.dict(os.environ,{'PUBLIC_CONTROLLER':'0'}):
   self.assertEqual(self.request({'action':'start','productId':'ipad'})['statusCode'],401)

if __name__=='__main__':unittest.main()
