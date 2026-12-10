import unittest,json,os
from unittest.mock import patch
from host_prompt import build_host_prompt
from languages import language_code
import test_api
class LanguageTests(unittest.TestCase):
 def test_native_language_tag(self):
  for lang,text,label in [('ko','안녕하세요.','Korean'),('en','Hello there.','English'),('ja','こんにちは。','Japanese')]:
   p=build_host_prompt({'kind':'human','voiceDelivery':'A warm male voice with clear Korean pronunciation.'},text,'Shows the product.',True,False,language=lang)
   self.assertIn('<d>['+label+'] '+text+'</d>',p)
   if lang!='ko':self.assertNotIn('clear Korean pronunciation',p)
 def test_unsupported_language(self):
  with self.assertRaises(ValueError):language_code('xx')
 def test_api_language_change_starts_new_epoch(self):
  t=test_api.Tests();t.setUp()
  with patch.dict(os.environ,{'PUBLIC_CONTROLLER':'1','ALWAYS_ON':'1'}):
   def call(lang):return test_api.api.handler({'body':json.dumps({'action':'start','hostId':'demo-alt','productId':'ipad','language':lang}),'headers':{},'requestContext':{'http':{'method':'POST'}}},None)
   self.assertEqual(call('ko')['statusCode'],200);e=t.s.data['live-studio/control.json']['epoch'];self.assertEqual(call('ja')['statusCode'],200);self.assertNotEqual(e,t.s.data['live-studio/control.json']['epoch']);self.assertEqual(t.s.data['live-studio/control.json']['language'],'ja');self.assertEqual(call('xx')['statusCode'],400)
if __name__=='__main__':unittest.main()
