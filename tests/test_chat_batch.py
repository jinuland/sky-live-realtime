import unittest,time,json,os
from unittest.mock import patch
from chat_selection import select_recent_questions
import test_api
class ChatBatchTests(unittest.TestCase):
 def test_choose_one_request_and_attribute_actual_name(self):
  now=time.time();p=[{'id':'a','text':'안녕','nickname':'가람','createdAt':now-2},{'id':'b','text':'수세미 뒷면 보여주세요','nickname':'민수','createdAt':now-1},{'id':'c','text':'ㅋㅋ','nickname':'누리','createdAt':now}]
  r=select_recent_questions(p,now,product={'name':'양면 수세미'});self.assertEqual(r['id'],'b');self.assertEqual(r['nickname'],'민수');self.assertEqual(r['questionIds'],['b']);self.assertEqual(r['batchSize'],3)
 def test_exact_answered_request_is_deprioritized(self):
  now=time.time();p=[{'id':'a','text':'뒤집어 보여주세요','createdAt':now-1},{'id':'b','text':'구성은 어떻게 되나요?','createdAt':now}]
  r=select_recent_questions(p,now,recent_answers=[{'question':'뒤집어 보여주세요'}]);self.assertEqual(r['id'],'b')
 def test_api_preserves_safe_display_name(self):
  t=test_api.Tests();t.setUp()
  with patch.dict(os.environ,{'ALWAYS_ON':'1'}):
   r=test_api.api.handler({'body':json.dumps({'action':'chat','text':'보여주세요','nickname':'민수<script>'}),'headers':{},'requestContext':{'http':{'method':'POST','sourceIp':'chat-test'}}},None)
  self.assertEqual(r['statusCode'],200);m=json.loads(r['body'])['message'];self.assertEqual(m['nickname'],'민수script');self.assertNotIn('<',m['nickname'])
 def test_state_includes_only_public_chat_fields(self):
  t=test_api.Tests();t.setUp();t.s.data['live-studio/prompt-config.json']={};t.s.data['live-studio/control.json']['messages']=[{'id':'one','text':'보여주세요','nickname':'민수','createdAt':1,'internal':'not-public'}]
  r=test_api.api.handler({'requestContext':{'http':{'method':'GET'}}},None);d=json.loads(r['body']);self.assertEqual(d['chatMessages'][0]['nickname'],'민수');self.assertNotIn('internal',d['chatMessages'][0])
if __name__=='__main__':unittest.main()
