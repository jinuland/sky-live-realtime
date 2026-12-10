import unittest,json,time,sys
sys.path.insert(0,'realtime')
from test_api import Tests
from chat_selection import select_recent_questions
class PublicChatTests(Tests):
 def test_repeat_selection_keeps_epoch_and_pending_chat(self):
  first=json.loads(self.request({'action':'start','productId':'ipad','hostId':'demo-host'})['body'])['epoch']
  self.request({'action':'chat','text':'배터리요?'})
  second=json.loads(self.request({'action':'start','productId':'ipad','hostId':'demo-host'})['body'])['epoch']
  self.assertEqual(first,second)
  self.assertEqual(len(self.s.data['live-studio/control.json']['messages']),1)
 def test_public_state_reports_authoritative_host_before_renderer_catches_up(self):
  self.request({'action':'start','productId':'ipad','hostId':'demo-alt'})
  self.s.data['live-studio/prompt-config.json']={}
  self.s.data['live-studio/runtime.json']['epoch']='stale-renderer'
  d=json.loads(self.request({},token='',method='GET')['body'])
  self.assertEqual(d['broadcast']['hostId'],'demo-alt')
  self.assertNotEqual(d['broadcast']['epoch'],d['epoch'])
 def test_anonymous_chat_and_public_history(self):
  r=self.request({'action':'chat','text':'선물용으로 어때요?'},token='')
  self.assertEqual(r['statusCode'],200)
  self.assertEqual(json.loads(r['body'])['message']['text'],'선물용으로 어때요?')
  history=self.request({},token='',method='GET',path='/chat')
  self.assertEqual(len(json.loads(history['body'])['messages']),1)
  self.assertNotIn('chatRates',history['body'])
 def test_anonymous_cannot_change_broadcast(self):
  for action in ['start','stop','heartbeat','mode','add','amazon-preview']:
   self.assertEqual(self.request({'action':action},token='')['statusCode'],401)
 def test_rate_limit_is_per_source(self):
  def event(ip):return {'body':json.dumps({'action':'chat','text':'질문'}),'headers':{},'requestContext':{'http':{'method':'POST','sourceIp':ip}}}
  self.assertEqual(__import__('test_api').api.handler(event('1.1.1.1'),None)['statusCode'],200)
  self.assertEqual(__import__('test_api').api.handler(event('2.2.2.2'),None)['statusCode'],200)
  self.assertEqual(__import__('test_api').api.handler(event('1.1.1.1'),None)['statusCode'],429)
 def test_one_request_from_recent_batch(self):
  now=time.time();pending=[{'id':str(i),'createdAt':now-10+i,'text':str(i)}for i in range(5)]
  pending.insert(0,{'id':'old','createdAt':now-500,'text':'old'})
  batch=select_recent_questions(pending,now)
  self.assertEqual(batch['questionIds'],['4'])
  self.assertEqual(batch['consumedIds'],['old','0','1','2','3','4'])
  self.assertIsNone(select_recent_questions([pending[0]],now))
if __name__=='__main__':unittest.main()
