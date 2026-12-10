import os,json,hashlib,time,importlib.util,unittest
from unittest.mock import patch
os.environ.update(STATE_BUCKET='test',OPERATOR_HASH=hashlib.sha256(b'test-operator').hexdigest())
with patch('boto3.client'):
 spec=importlib.util.spec_from_file_location('studio_api','api/api.py');api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)
class FakeS3:
 def __init__(self):self.data={'live-studio/hosts.json':{'hosts':[{'id':'demo-host','name':'AI 호스트','portraitKey':'private/portrait','voiceKey':'private/voice','portraitUrl':'/portrait.png'},{'id':'demo-alt','name':'다른 데모 호스트'}]},'live-studio/control.json':{'enabled':False,'messages':[],'epoch':'old','lastLeaseRefresh':time.time()},'live-studio/catalog.json':{'products':[{'id':'ipad','name':'iPad','facts':['A16']}]},'live-studio/runtime.json':{'updatedAt':time.time(),'clips':[]}}
 def get_object(self,**k):
  import io
  return {'Body':io.BytesIO(json.dumps(self.data[k['Key']]).encode()),'ETag':'version1'}
 def put_object(self,**k):self.data[k['Key']]=json.loads(k['Body']);return {}
 def generate_presigned_url(self,_operation,Params,ExpiresIn):return 'https://media.example/'+Params['Key']
class Tests(unittest.TestCase):
 def setUp(self):self.s=FakeS3();api.S=self.s
 def request(self,data,token='test-operator',method='POST',path='/'):
  return api.handler({'rawPath':path,'headers':{'authorization':'Bearer '+token},'body':json.dumps(data),'requestContext':{'http':{'method':method}}},None)
 def test_unauthorized_cannot_start(self):
  self.assertEqual(self.request({'action':'start','productId':'ipad'},'wrong')['statusCode'],401);self.assertFalse(self.s.data['live-studio/control.json']['enabled'])
 def test_invalid_product_cannot_start(self):
  self.assertEqual(self.request({'action':'start','productId':'other'})['statusCode'],400);self.assertFalse(self.s.data['live-studio/control.json']['enabled'])
 def test_start_changes_epoch_clears_old_chat(self):
  self.s.data['live-studio/control.json']['messages']=[{'text':'stale'}];r=self.request({'action':'start','productId':'ipad'});self.assertEqual(r['statusCode'],200);d=self.s.data['live-studio/control.json'];self.assertTrue(d['enabled']);self.assertNotEqual(d['epoch'],'old');self.assertEqual(d['messages'],[])
 def test_host_switch_uses_selected_host(self):
  r=self.request({'action':'start','productId':'ipad','hostId':'demo-alt'});self.assertEqual(r['statusCode'],200);self.assertEqual(self.s.data['live-studio/control.json']['host']['id'],'demo-alt')
 def test_always_on_does_not_refresh_shutdown_schedule(self):
  self.s.data['live-studio/control.json']['lastLeaseRefresh']=0
  with patch.dict(os.environ,{'ALWAYS_ON':'1'}),patch('boto3.client') as client:
   self.assertEqual(self.request({'action':'start','productId':'ipad'})['statusCode'],200);client.assert_not_called()
 def test_invalid_host_rejected(self):self.assertEqual(self.request({'action':'start','productId':'ipad','hostId':'missing'})['statusCode'],400)
 def test_public_hosts_hide_private_keys(self):
  r=self.request({},'',method='GET',path='/hosts');self.assertNotIn('portraitKey',r['body']);self.assertNotIn('voiceKey',r['body'])
 def test_oversized_chat_rejected(self):self.assertEqual(self.request({'action':'chat','text':'가'*301})['statusCode'],400)
 def test_chat_saved_once_rate_limited(self):
  self.assertEqual(self.request({'action':'chat','text':'무슨 칩인가요?'})['statusCode'],200);self.assertEqual(self.request({'action':'chat','text':'반복'})['statusCode'],429);self.assertEqual(len(self.s.data['live-studio/control.json']['messages']),1)
 def test_custom_product_rejects_non_jpeg_payload(self):
  r=self.request({'action':'add','name':'상품','facts':'확인된 설명','purchaseUrl':'https://example.com','imageBase64':'bm90LWEtanBlZw=='})
  self.assertEqual(r['statusCode'],400);self.assertEqual(len(self.s.data['live-studio/catalog.json']['products']),1)
 def test_custom_product_rejects_unsafe_purchase_link(self):
  r=self.request({'action':'add','name':'상품','facts':'설명','purchaseUrl':'javascript:alert(1)'})
  self.assertEqual(r['statusCode'],400)
 def test_public_catalog_and_no_duplicate_cors(self):
  r=self.request({},'',method='GET',path='/catalog');self.assertEqual(r['statusCode'],200);self.assertNotIn('Access-Control-Allow-Origin',r['headers'])
 def test_pending_references_cannot_be_broadcast(self):
  self.s.data['live-studio/catalog.json']['products'][0]['referenceJob']={'status':'collecting'}
  self.assertEqual(self.request({'action':'start','productId':'ipad'})['statusCode'],400)
  self.assertFalse(self.s.data['live-studio/control.json']['enabled'])
 def test_blocked_references_cannot_be_broadcast(self):
  self.s.data['live-studio/catalog.json']['products'][0]['referenceJob']={'status':'needs-images','error':'HTTP 403'}
  r=self.request({'action':'start','productId':'ipad'});self.assertEqual(r['statusCode'],400);self.assertIn('403',r['body'])
 def test_added_product_queues_automatic_collection(self):
  r=self.request({'action':'add','name':'Dish soap','facts':'700ml','purchaseUrl':'https://shop.test/p'})
  self.assertEqual(r['statusCode'],200);p=json.loads(r['body'])['product'];self.assertEqual(p['referenceJob']['status'],'queued');self.assertEqual(p['detailUrl'],'https://shop.test/p');self.assertNotIn('affiliateConfirmed',p)
 def test_too_many_uploaded_photos_rejected(self):
  self.assertEqual(self.request({'action':'add','name':'Test','facts':'facts','imagesBase64':['a']*4})['statusCode'],400)
 def test_reference_retry_preserves_purchase_url(self):
  self.s.data['live-studio/catalog.json']['products'].append({'id':'custom-test','name':'Test','purchaseUrl':'https://shop.test/original'})
  r=self.request({'action':'reference-retry','productId':'custom-test','detailUrl':'https://shop.test/detail'})
  p=json.loads(r['body'])['product'];self.assertEqual(p['purchaseUrl'],'https://shop.test/original');self.assertEqual(p['detailUrl'],'https://shop.test/detail')
 def test_reference_retry_cannot_race_inflight_collection(self):
  self.s.data['live-studio/catalog.json']['products'].append({'id':'custom-test','name':'Test','purchaseUrl':'https://shop.test/original','referenceJob':{'status':'collecting'}})
  r=self.request({'action':'reference-retry','productId':'custom-test','detailUrl':'https://shop.test/new'})
  self.assertEqual(r['statusCode'],409);self.assertEqual(self.s.data['live-studio/catalog.json']['products'][-1]['referenceJob']['status'],'collecting')
 def test_catalog_conflict_retries_without_duplicate_product(self):
  from botocore.exceptions import ClientError
  original=self.s.put_object;conflicted=False
  def put(**kw):
   nonlocal conflicted
   if kw['Key']=='live-studio/catalog.json'and not conflicted:
    conflicted=True;raise ClientError({'Error':{'Code':'PreconditionFailed'}},'PutObject')
   return original(**kw)
  self.s.put_object=put;r=self.request({'action':'add','name':'Test','facts':'facts','purchaseUrl':'https://shop.test/p'})
  self.assertEqual(r['statusCode'],200);self.assertEqual(len(self.s.data['live-studio/catalog.json']['products']),2)
 def test_reviewed_opening_available_before_worker_switches_epoch(self):
  key='live-studio/clips/42.mp4'
  self.s.data['live-studio/runtime.json']['epoch']='old-worker'
  self.s.data['live-studio/prompt-config.json']={}
  control=self.s.data['live-studio/control.json']
  control.update(enabled=True,epoch='new-control',language='ko',host={'id':'beethoven','kind':'human'},
                 product={'id':'shokz','reviewedOpening':{'key':key,'hostId':'beethoven','language':'ko',
                            'portraitSHA256':'portrait-sha','duration':37.79}})
  state=json.loads(self.request({},'',method='GET')['body'])
  opening,=state['clips']
  self.assertEqual((opening['epoch'],opening['seq'],opening['productId']),('new-control',0,'shokz'))
  self.assertEqual(opening['url'],'https://media.example/'+key)
  self.assertEqual(self.request({'action':'heartbeat','playedClipKeys':[key],'playedSeq':0})['statusCode'],200)
  control=self.s.data['live-studio/control.json']
  control['language']='en'
  self.assertEqual(json.loads(self.request({},'',method='GET')['body'])['clips'],[])
  control.update(language='ko',host={'id':'newton'})
  self.assertEqual(json.loads(self.request({},'',method='GET')['body'])['clips'],[])
 def test_resolution_preset_preserves_mode_and_worker_dimensions(self):
  self.s.data['live-studio/prompt-config.json']={'model':'existing'}
  for preset,mode,width,height in [('fast-256','fast',256,448),('fast-384','fast',384,672),('clear','clear',448,768)]:
   response=self.request({'action':'mode','mode':preset})
   self.assertEqual(response['statusCode'],200)
   config=self.s.data['live-studio/prompt-config.json']
   self.assertEqual(config,{'model':'existing','mode':mode,'videoPreset':preset,'width':width,'height':height})
   state=json.loads(self.request({},'',method='GET')['body'])
   self.assertEqual((state['mode'],state['videoPreset']),(mode,preset))
  self.assertEqual(self.request({'action':'mode','mode':'fast-9999'})['statusCode'],400)
 def test_host_switch_intro_and_tail_stay_scoped_to_the_new_epoch(self):
  self.s.data['live-studio/prompt-config.json']={}
  self.request({'action':'start','productId':'ipad','hostId':'demo-host'})
  prior=self.s.data['live-studio/control.json']['epoch']
  self.s.data['live-studio/host-intros.json']={'demo-alt':{'ko':{
   'hostId':'demo-alt','language':'ko','key':'live-studio/host-intros/demo-alt/ko.mp4'}}}
  self.request({'action':'start','trigger':'host','productId':'ipad','hostId':'demo-alt'})
  current=self.s.data['live-studio/control.json']['epoch']
  tail={'epoch':prior,'forEpoch':current,'hostId':'demo-host','productId':'ipad','language':'ko',
        'key':'live-studio/clips/123.mp4','promptSchema':'h3-reference-v3'}
  self.s.data['live-studio/runtime.json']['transitionTail']=tail
  state=json.loads(self.request({},method='GET')['body'])
  self.assertEqual(state['transitionTail']['epoch'],prior)
  self.assertTrue(state['clips'][0]['hostIntro'])
  self.assertEqual(state['clips'][0]['epoch'],current)
  self.request({'action':'heartbeat','epoch':prior,'playedSeq':18})
  self.assertEqual(self.s.data['live-studio/control.json']['playedSeq'],0)
  tail['productId']='dyson'
  self.assertIsNone(json.loads(self.request({},method='GET')['body'])['transitionTail'])
if __name__=='__main__':unittest.main()
