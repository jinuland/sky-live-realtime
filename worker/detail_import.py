"""Bounded public HTTPS detail-page collection. No browser cookies or private addresses."""
import socket,ssl,http.client,ipaddress,urllib.parse,json,re,html
from html.parser import HTMLParser
class CollectionBlocked(ValueError):pass
def public_addresses(host):
 addresses=list(dict.fromkeys(x[4][0]for x in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)))
 if not addresses or any(not ipaddress.ip_address(x).is_global for x in addresses):raise CollectionBlocked('공개 HTTPS 상품 주소만 사용할 수 있습니다.')
 return addresses
class PinnedHTTPS(http.client.HTTPSConnection):
 def __init__(self,host,ip):super().__init__(host,443,timeout=7,context=ssl.create_default_context());self.ip=ip
 def connect(self):self.sock=self._context.wrap_socket(socket.create_connection((self.ip,443),self.timeout),server_hostname=self.host)
def fetch_public(url,limit=4000000,redirects=3):
 for _ in range(redirects+1):
  p=urllib.parse.urlsplit(url)
  if p.scheme!='https' or not p.hostname or p.username or p.password or p.port not in (None,443):raise CollectionBlocked('공개 HTTPS 상품 주소만 사용할 수 있습니다.')
  ip=public_addresses(p.hostname)[0];conn=PinnedHTTPS(p.hostname,ip)
  try:
   conn.request('GET',urllib.parse.urlunsplit(('', '',p.path or'/',p.query,'')),headers={'User-Agent':'Mozilla/5.0 (compatible; SkyLiveProductCollector/1.0)','Accept':'text/html,image/*','Accept-Language':'ko,en;q=0.8'});r=conn.getresponse()
   if r.status in [301,302,303,307,308]:url=urllib.parse.urljoin(url,r.getheader('Location',''));continue
   if r.status!=200:raise CollectionBlocked('상세페이지 수집이 차단됐습니다 (HTTP '+str(r.status)+'). 상세사진을 직접 추가해 주세요.')
   if int(r.getheader('Content-Length','0')or 0)>limit:raise CollectionBlocked('상품 자료가 너무 큽니다.')
   data=r.read(limit+1)
   if len(data)>limit:raise CollectionBlocked('상품 자료가 너무 큽니다.')
   return data,r.getheader('Content-Type',''),url
  finally:conn.close()
 raise CollectionBlocked('상세페이지 이동이 너무 많습니다.')
class PageImages(HTMLParser):
 def __init__(self):super().__init__();self.jsons=[];self.in_json=False;self.buf=[];self.primary=[];self.detail=[];self.stack=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs);inside=bool(self.stack and self.stack[-1])or'vendor-item'in a.get('class','').split();
  if tag not in ['img','meta','br','hr','input','link','source']:self.stack.append(inside)
  if tag=='script'and a.get('type')=='application/ld+json':self.in_json=True;self.buf=[]
  if tag=='meta'and a.get('property')=='og:image':self.primary.append(a.get('content',''))
  if tag=='img':
   url=a.get('data-old-hires')or a.get('data-src')or a.get('src','')
   if a.get('id')in ['landingImage','imgBlkFront']or a.get('alt')=='Product image':self.primary.insert(0,url)
   elif inside:self.detail.append(url)
 def handle_endtag(self,tag):
  if tag=='script'and self.in_json:self.jsons.append(''.join(self.buf));self.in_json=False
  if self.stack:self.stack.pop()
 def handle_data(self,text):
  if self.in_json:self.buf.append(text)
def extract_gallery(raw,base):
 p=PageImages();p.feed(raw);gallery=[]
 def visit(x):
  if isinstance(x,list):
   for a in x:visit(a)
  elif isinstance(x,dict):
   typ=x.get('@type',[]);typ=[typ]if isinstance(typ,str)else typ
   if 'Product'in typ:
    imgs=x.get('image',[]);imgs=[imgs]if isinstance(imgs,(str,dict))else imgs
    for im in imgs:
     url=im if isinstance(im,str)else im.get('url')or im.get('contentUrl')
     if url:gallery.append(url)
   if '@graph'in x:visit(x['@graph'])
 for block in p.jsons:
  try:visit(json.loads(block))
  except(ValueError,TypeError):pass
 # Amazon's selected color initial gallery, not other variants or recommendation images.
 match=re.search(r'[\'"]initial[\'"]\s*:\s*(\[.*?\])\s*[,}]',raw,re.S)
 if match:
  try:
   for row in json.loads(match.group(1)):
    url=row.get('hiRes')or row.get('large')
    if url:gallery.append(url)
  except(ValueError,TypeError,AttributeError):pass
 out=[]
 for url in p.primary[:1]+gallery+p.detail:
  url=urllib.parse.urljoin(base,html.unescape(url))
  if url.startswith('https://')and url not in [x['url']for x in out]:out.append({'url':url,'role':'primary'if not out else'detail'})
 return out[:12]
def collect_gallery(url):
 data,typ,final=fetch_public(url)
 if 'html'not in typ:raise CollectionBlocked('상품 상세 HTML 페이지가 필요합니다.')
 rows=extract_gallery(data.decode('utf8','replace'),final)
 if len(rows)<2:raise CollectionBlocked('서로 다른 상세사진을 두 장 이상 찾지 못했습니다. 완제품·사용 사진을 추가해 주세요.')
 return rows,final
