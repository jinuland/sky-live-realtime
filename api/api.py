"""Live studio API. Public controller mode is explicitly enabled by deployment."""
import base64,hashlib,hmac,json,os,time,uuid,datetime,re
import boto3
from botocore.exceptions import ClientError
from languages import language_code
S=boto3.client('s3');B=os.environ['STATE_BUCKET'];PREFIX='live-studio/';ORIGIN=os.environ.get('PUBLIC_ORIGIN','')
VIDEO_PRESETS = {
 'fast-256': ('fast', 256, 448),
 'fast-288': ('fast', 288, 512),
 'fast': ('fast', 320, 576),
 'fast-384': ('fast', 384, 672),
 'clear': ('clear', 448, 768),
}

def read(key,default=None):
 try:
  r=S.get_object(Bucket=B,Key=PREFIX+key);return json.loads(r['Body'].read()),r['ETag']
 except ClientError as e:
  if e.response['Error']['Code'] in ['NoSuchKey','404']:return default,None
  raise
def write(key,d,**kw):return S.put_object(Bucket=B,Key=PREFIX+key,Body=json.dumps(d,ensure_ascii=False).encode(),ContentType='application/json',**kw)
def response(code,d):return {'statusCode':code,'headers':{'Content-Type':'application/json','Cache-Control':'no-store'},'body':json.dumps(d,ensure_ascii=False)}
def reviewed_opening(control, host, product):
 opening = product.get('reviewedOpening')
 if not (control.get('enabled') and control.get('epoch') and isinstance(opening, dict)
         and opening.get('hostId') == host.get('id')
         and opening.get('language') == control.get('language', 'ko')):
  return None
 return {**opening, 'epoch': control['epoch'], 'productId': product['id'],
         'hostKind': host.get('kind', 'human'), 'seq': 0, 'speech': '',
         'reviewedOpening': True}

def host_intro(control, host, product, manifest):
 if (not control.get('enabled') or not control.get('epoch')
     or time.time()-control.get('startedAt',0)>90 or control.get('startTrigger') not in ('host','start')):
  return None
 language=control.get('language','ko')
 host_id=host.get('id')
 opening=manifest.get(host_id,{}).get(language,{})
 if (opening.get('hostId')!=host_id or opening.get('language')!=language
     or not opening.get('key','').startswith(f'live-studio/host-intros/{host_id}/')):
  return None
 return {**opening,'epoch':control['epoch'],'productId':product['id'],
         'hostKind':host.get('kind','human'),'hostIntro':True,'seq':0}

def transition_tail(control, state):
 source=control.get('hostTransition') or {}
 if not control.get('enabled') or not source.get('epoch'):
  return None
 def matches(clip):
  return (clip.get('promptSchema')=='h3-reference-v3'
          and all(clip.get(k)==source.get(k) for k in ('epoch','hostId','productId','language')))
 tail=state.get('transitionTail') or {}
 if tail.get('forEpoch')==control.get('epoch') and matches(tail):
  return tail
 if state.get('epoch')==source['epoch']:
  return next(({**clip,'forEpoch':control['epoch']} for clip in reversed(state.get('clips',[])) if matches(clip)),None)
 return None

def handler(e,ctx):
 method=e.get('requestContext',{}).get('http',{}).get('method','GET')
 if method=='OPTIONS':return response(204,{})
 path=e.get('rawPath','/').rstrip('/')
 if method=='GET':
  if path=='/hosts':
   data=read('hosts.json',{'hosts':[]})[0];return response(200,{'hosts':[{k:v for k,v in h.items()if k not in ['portraitKey','voiceKey']}for h in data['hosts']]})
  if path=='/catalog':
   cat=read('catalog.json',{'products':[]})[0]
   for product in cat['products']:
    if product['id'].startswith('custom-') and product.get('imageKey'):product['imageUrl']=S.generate_presigned_url('get_object',Params={'Bucket':B,'Key':product['imageKey']},ExpiresIn=900)
   return response(200,cat)
  if path=='/chat':
   control=read('control.json',{})[0];return response(200,{'epoch':control.get('epoch'),'messages':[{k:m.get(k) for k in ['id','text','nickname','createdAt']} for m in control.get('messages',[])[-30:]]})
  state=read('runtime.json',{})[0];state['serverNow']=time.time();state['alwaysOn']=os.environ.get('ALWAYS_ON')=='1';state['publicController']=os.environ.get('PUBLIC_CONTROLLER')=='1'
  config=read('prompt-config.json',{})[0]
  state['mode']=config.get('mode','fast')
  state['videoPreset']=config.get('videoPreset',state['mode'])
  control=read('control.json',{})[0]
  state['chatMessages']=[{k:m.get(k)for k in ['id','text','nickname','createdAt']}for m in control.get('messages',[])[-30:]]
  host=control.get('host') or {};product=control.get('product') or {}
  state['broadcast']={'language':control.get('language','ko'),'enabled':bool(control.get('enabled')),'epoch':control.get('epoch'),'hostId':host.get('id'),'hostName':host.get('name'),'product':{k:v for k,v in product.items() if k not in ['imageKey']}}
  if time.time()-state.get('updatedAt',0)>25:state['online']=False
  state['clips']=[clip for clip in state.get('clips',[])if clip.get('promptSchema')=='h3-reference-v3']
  state['transitionTail']=transition_tail(control,state)
  if state['transitionTail']:
   state['transitionTail']['url']=S.generate_presigned_url('get_object',Params={'Bucket':B,'Key':state['transitionTail']['key']},ExpiresIn=900)
  opening=reviewed_opening(control,host,product)
  intro=None
  if control.get('enabled') and time.time()-control.get('startedAt',0)<=90 and control.get('startTrigger') in ('host','start'):
   intro=host_intro(control,host,product,read('host-intros.json',{})[0])
  if opening:state['clips'].insert(0,opening)
  if intro:state['clips'].insert(0,intro)
  for clip in state.get('clips',[]):
   clip['url']=S.generate_presigned_url('get_object',Params={'Bucket':B,'Key':clip['key']},ExpiresIn=900)
  return response(200,state)
 try:
  raw=e.get('body','{}');raw=base64.b64decode(raw).decode() if e.get('isBase64Encoded') else raw
  if len(raw)>2400000:raise ValueError('요청이 너무 큽니다.')
  body=json.loads(raw);action=body.get('action');now=time.time()
  token=e.get('headers',{}).get('authorization','').removeprefix('Bearer ')
  if action!='chat' and os.environ.get('PUBLIC_CONTROLLER')!='1' and not hmac.compare_digest(hashlib.sha256(token.encode()).hexdigest(),os.environ['OPERATOR_HASH']):return response(401,{'error':'운영 화면에서 운영자 연결이 필요합니다.'})
  for _ in range(6):
   d,etag=read('control.json',{'enabled':False,'messages':[],'playedSeq':0,'epoch':'initial'})
   if action=='heartbeat':
    if body.get('epoch') and body['epoch']!=d.get('epoch'):return response(200,{'epoch':d.get('epoch')})
    keys=body.get('playedClipKeys')
    if keys is not None:
     if not isinstance(keys,list)or len(keys)>64 or any(not isinstance(k,str)or not re.fullmatch(r'live-studio/clips/[0-9]+\.mp4',k)for k in keys):raise ValueError('Invalid playback acknowledgement')
     d['playedClipKeys']=keys
    d.update(lastSeen=now,playedSeq=max(d.get('playedSeq',0),int(body.get('playedSeq',0))))
   elif action=='start':
    language=language_code(body.get('language',d.get('language','ko')))
    products=read('catalog.json',{'products':[]})[0]['products'];product=next((p for p in products if p['id']==body.get('productId')),None)
    if not product:raise ValueError('상품을 선택하세요.')
    if product.get('referenceJob',{}).get('status')in ['queued','collecting','needs-images']:raise ValueError(product.get('referenceJob',{}).get('error')or'상세사진을 수집·확인 중입니다. 준비 후 선택해 주세요.')
    hosts=read('hosts.json',{'hosts':[]})[0]['hosts'];host=next((h for h in hosts if h['id']==body.get('hostId',d.get('host',{}).get('id','demo-host'))),None)
    if hosts and not host:raise ValueError('호스트를 선택하세요.')
    if d.get('enabled') and d.get('language','ko')==language and d.get('product',{}).get('id')==product['id'] and d.get('host',{}).get('id')==(host or {}).get('id'):
     d['lastSeen']=now
    else:
     trigger=body.get('trigger')
     previous_host=d.get('host',{}).get('id')
     source={'epoch':d.get('epoch'),'hostId':previous_host,'productId':d.get('product',{}).get('id'),'language':d.get('language','ko')}
     if d.get('enabled') and previous_host and previous_host!=(host or {}).get('id') and trigger=='host':
      d['hostTransition']=source
     else:d.pop('hostTransition',None)
     d.update(enabled=True,lastSeen=now,language=language,product=product,host=host or {},epoch=uuid.uuid4().hex,playedSeq=0,messages=[],dropProduct=trigger=='product',startTrigger=trigger,startedAt=now)
     for key in ('performanceInstruction','performanceRequest','scene','playedClipKeys'):d.pop(key,None)
   elif action=='stop':d['enabled']=False
   elif action=='chat':
    txt=str(body.get('text','')).strip()
    if not txt or len(txt)>300:raise ValueError('채팅은 1~300자로 입력하세요.')
    source=e.get('requestContext',{}).get('http',{}).get('sourceIp','unknown')
    sender=hashlib.sha256(source.encode()).hexdigest()[:24]
    rates={k:v for k,v in d.get('chatRates',{}).items() if now-v<60}
    if now-rates.get(sender,0)<3:return response(429,{'error':'3초 뒤 다시 보내주세요.'})
    if len([m for m in d.get('messages',[])if now-m.get('createdAt',0)<10])>=20:return response(429,{'error':'채팅이 많아요. 잠시 후 보내주세요.'})
    rates[sender]=now;d['chatRates']=dict(list(rates.items())[-100:])
    nickname=re.sub(r'[^\w\sぁ-んァ-ン一-龥가-힣.-]','',str(body.get('nickname','')))[:20].strip()or'시청자'
    msg={'id':uuid.uuid4().hex,'text':txt,'nickname':nickname,'createdAt':now};d['messages']=(d.get('messages',[])+[msg])[-30:];d['lastChat']=now;d['lastSeen']=now
   elif action=='mode':
    preset=body.get('mode')
    if not isinstance(preset,str) or preset not in VIDEO_PRESETS:raise ValueError('지원하지 않는 영상 모드입니다.')
    mode,width,height=VIDEO_PRESETS[preset]
    cfg,revision=read('prompt-config.json',{})
    cfg.update(mode=mode,width=width,height=height,videoPreset=preset)
    try:write('prompt-config.json',cfg,**({'IfMatch':revision} if revision else {'IfNoneMatch':'*'}))
    except ClientError as ex:
     if ex.response['Error']['Code'] in ['PreconditionFailed','412','ConditionalRequestConflict']:continue
     raise
    return response(200,{'mode':mode,'videoPreset':preset,'width':width,'height':height})
   elif action=='amazon-preview':
    from amazon_import import fetch_product
    return response(200,{'product':fetch_product(str(body.get('url','')))})
   elif action in ['add','reference-retry']:
    name=str(body.get('name','')).strip();facts=str(body.get('facts','')).strip();url=str(body.get('purchaseUrl','')).strip()
    if action=='add'and(not name or len(name)>120 or len(facts)>2000 or (url and not url.startswith('https://'))):raise ValueError('상품명·설명·HTTPS 링크를 확인하세요.')
    cat,catetag=read('catalog.json',{'products':[]})
    if action=='add'and sum(p.get('referenceJob',{}).get('status')in ['queued','collecting']for p in cat['products'])>=3:return response(429,{'error':'詳細写真の確認待ちが多いため、しばらくしてから追加してください。'if body.get('language')=='ja'else'Three products are being checked. Please try again shortly.'if body.get('language')=='en'else'상세사진 확인 대기 상품이 많습니다. 잠시 후 추가해 주세요.'})
    if action=='add':product={'id':'custom-'+uuid.uuid4().hex[:12],'name':name,'facts':[facts],'checks':['구매 전 판매 페이지의 사양과 가격을 확인하세요.'],'purchaseUrl':url,'imageUrl':'','imageKey':''}
    else:
     product=next((p for p in cat['products']if p['id']==body.get('productId')and p['id'].startswith('custom-')),None)
     if not product:raise ValueError('추가한 상품만 상세사진을 다시 요청할 수 있습니다.')
     if product.get('referenceJob',{}).get('status')in ['queued','collecting']:return response(409,{'error':'상세사진을 확인 중입니다. 끝난 뒤 다시 보완해 주세요.'})
     if url:
      if not url.startswith('https://')or len(url)>3000:raise ValueError('구매 링크는 HTTPS 주소를 사용해 주세요.')
      product['purchaseUrl']=url;product.pop('linkStatus',None)
    images=body.get('imagesBase64') or ([body['imageBase64']]if body.get('imageBase64')else[])
    if not isinstance(images,list)or len(images)>3:raise ValueError('상품 사진은 최대 3장입니다.')
    supplied=[]
    for encoded in images:
     data=base64.b64decode(encoded,validate=True)
     if len(data)>500000 or not data.startswith(b'\xff\xd8\xff'):raise ValueError('상품 사진은 장당 500KB 이하 JPEG가 필요합니다.')
     sha=hashlib.sha256(data).hexdigest();key=PREFIX+'assets/product-sources/'+sha+'.jpg';S.put_object(Bucket=B,Key=key,Body=data,ContentType='image/jpeg');supplied.append({'key':key,'sha256':sha,'source':'user-upload','role':'primary'if not supplied else'detail'})
    if supplied:product['imageKey']=supplied[0]['key']
    detail=str(body.get('detailUrl')or product.get('detailUrl')or product.get('purchaseUrl')or'').strip()
    if detail and (not detail.startswith('https://')or len(detail)>3000):raise ValueError('상세페이지는 HTTPS 주소를 사용해 주세요.')
    product.update(detailUrl=detail,uploadedSources=supplied or product.get('uploadedSources',[]),referenceStatus='collecting',referenceJob={'status':'queued','at':now})
    if action=='add':cat['products'].append(product)
    try:write('catalog.json',cat,**({'IfMatch':catetag}if catetag else {'IfNoneMatch':'*'}))
    except ClientError as ex:
     if ex.response['Error']['Code']in ['PreconditionFailed','412','ConditionalRequestConflict']:continue
     raise
    if product.get('imageKey'):product['imageUrl']=S.generate_presigned_url('get_object',Params={'Bucket':B,'Key':product['imageKey']},ExpiresIn=900)
    return response(200,{'product':product})
   else:raise ValueError('지원하지 않는 동작입니다.')
   try:write('control.json',d,**({'IfMatch':etag}if etag else {'IfNoneMatch':'*'}));return response(200,{'ok':True,'epoch':d.get('epoch'),**({'message':msg}if action=='chat' else {})})
   except ClientError as ex:
    if ex.response['Error']['Code'] not in ['PreconditionFailed','412','ConditionalRequestConflict']:raise
  return response(409,{'error':'요청이 겹쳤습니다. 다시 시도해 주세요.'})
 except (ValueError,TypeError,json.JSONDecodeError) as ex:return response(400,{'error':str(ex)})
