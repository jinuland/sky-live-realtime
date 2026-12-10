"""Amazon detail-page metadata only; fixed-domain HTTPS fetches, bounded responses."""
import html,json,re,urllib.request,urllib.parse
from html.parser import HTMLParser
AMAZON={'amazon.com','amazon.co.jp','amazon.co.uk','amazon.de','amazon.fr','amazon.ca','amazon.com.au','amazon.it','amazon.es','amazon.in','amazon.com.br','amazon.com.mx'}
def valid_url(url):
 p=urllib.parse.urlsplit(url);host=(p.hostname or '').lower().removeprefix('www.').removeprefix('m.')
 if p.scheme!='https' or host not in AMAZON or p.username or p.password or p.port not in (None,443):raise ValueError('Amazon HTTPS 상품 상세 주소를 넣어주세요.')
 m=re.search(r'/(?:dp|gp/product)/([A-Z0-9]{10})(?:[/?]|$)',p.path+'/',re.I)
 if not m:raise ValueError('/dp/ASIN 형식의 Amazon 상품 상세 주소가 필요합니다.')
 query=urllib.parse.parse_qs(p.query);tag=query.get('tag',[''])[0][:100];suffix='?'+urllib.parse.urlencode({'tag':tag})if tag else ''
 return 'https://www.'+host+'/dp/'+m.group(1).upper()+suffix,m.group(1).upper()
class SafeRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  canonical,_=valid_url(newurl)
  return super().redirect_request(req,fp,code,msg,headers,canonical)
class Metadata(HTMLParser):
 def __init__(self):super().__init__();self.title=[];self.in_title=False;self.product_title=False;self.depth=0;self.image='';self.metas={};self.bullets=[];self.in_bullet=False
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='meta':self.metas[a.get('property')or a.get('name','')]=a.get('content','')
  if a.get('id')=='productTitle':self.product_title=True
  if tag=='title':self.in_title=True
  if tag=='img' and (a.get('id')in ['landingImage','imgBlkFront']):
   self.image=a.get('data-old-hires')or a.get('src','')
  if tag=='li':self.in_bullet=True
 def handle_endtag(self,tag):
  if tag=='title':self.in_title=False
  if tag=='span':self.product_title=False
  if tag=='li':self.in_bullet=False
 def handle_data(self,data):
  t=html.unescape(data).strip()
  if self.product_title and t:self.title.append(t)
 def title_value(self):return ' '.join(self.title)or self.metas.get('og:title','')
def extract(raw):
 p=Metadata();p.feed(raw);title=p.title_value();image=p.image or p.metas.get('og:image','')
 if not title:raise ValueError('Amazon이 페이지 접근을 제한했거나 상품 정보를 제공하지 않았습니다. 상품 정보를 자동으로 가져오지 못했습니다. 아래 직접 입력을 이용해 주세요.')
 facts=[]
 feature=re.search(r'id=["\']feature-bullets["\'][^>]*>(.*?)</ul>',raw,re.S)
 feature_html=feature.group(1)if feature else raw
 for block in re.findall(r'<li[^>]*>\s*<span[^>]*class=["\']a-list-item["\'][^>]*>(.*?)</span>\s*</li>',feature_html,re.S):
  t=html.unescape(re.sub('<[^>]+>',' ',block));t=' '.join(t.split())
  if 15<len(t)<650 and not any(w in t.lower() for w in ['cookie','sign in','privacy','customer service','flash player','to view this video','download flash']):facts.append(t)
 return {'name':title[:120],'facts':'\n'.join(facts[:5])[:1800]or p.metas.get('description','')[:1800],'imageUrl':image}
def fetch_product(url):
 canonical,asin=valid_url(url);opener=urllib.request.build_opener(SafeRedirect());req=urllib.request.Request(canonical,headers={'User-Agent':'Mozilla/5.0','Accept-Language':'en-US,en;q=0.9'})
 try:
  with opener.open(req,timeout=8)as r:raw=r.read(2500000).decode('utf-8','replace')
  product=extract(raw);product.update(purchaseUrl=canonical,asin=asin);return product
 except ValueError:raise
 except Exception:raise ValueError('Amazon 페이지에 접근하지 못했습니다. 상품명·사진·설명을 직접 입력해 주세요.')
def fetch_image(url):
 p=urllib.parse.urlsplit(url)
 if p.scheme!='https'or p.hostname not in ['m.media-amazon.com','images-na.ssl-images-amazon.com','images-eu.ssl-images-amazon.com','images-fe.ssl-images-amazon.com']:return None
 class NoRedirect(urllib.request.HTTPRedirectHandler):
  def redirect_request(self,*args):return None
 try:
  with urllib.request.build_opener(NoRedirect()).open(url,timeout=5)as r:data=r.read(500001)
  return data if len(data)<=500000 and data.startswith(b'\xff\xd8\xff')else None
 except Exception:return None
