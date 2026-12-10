"""Resolve bounded, verified product views; cache by source identity, never product ID."""
import hashlib,json,pathlib,subprocess

def cached_asset(client,bucket,key,root,expected_sha=None):
 root=pathlib.Path(root);root.mkdir(parents=True,exist_ok=True)
 if expected_sha and (len(expected_sha)!=64 or any(c not in '0123456789abcdef'for c in expected_sha)):raise ValueError('Invalid reference SHA256')
 version=expected_sha or client.head_object(Bucket=bucket,Key=key)['ETag'].strip('"')
 path=root/(hashlib.sha256((key+'\0'+version).encode()).hexdigest()+pathlib.Path(key).suffix)
 if not path.exists() or expected_sha and hashlib.sha256(path.read_bytes()).hexdigest()!=expected_sha:
  temp=path.with_suffix(path.suffix+'.download');client.download_file(bucket,key,str(temp))
  if expected_sha and hashlib.sha256(temp.read_bytes()).hexdigest()!=expected_sha:
   temp.unlink();raise ValueError('Product reference hash mismatch: '+key)
  temp.replace(path)
 return str(path)

def resolve_product_views(client,bucket,product,root):
 views=product.get('imageReferences')
 if views is None:views=[{'key':product['imageKey'],'role':'legacy-catalog'}]if product.get('imageKey')else[]
 if not isinstance(views,list)or len(views)>3:raise ValueError('Expected up to three reviewed product references')
 result=[]
 for view in views:
  if not isinstance(view,dict)or not view.get('key'):raise ValueError('Product reference key required')
  path=cached_asset(client,bucket,view['key'],root,view.get('sha256'))
  meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','json',path]))['streams'][0]
  if view.get('width')and (view['width'],view['height'])!=(meta['width'],meta['height']):raise ValueError('Product reference dimensions changed')
  result.append({'path':path,'key':view['key'],'role':view.get('role','product'),'sha256':hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest(),'width':meta['width'],'height':meta['height'],'source':view.get('source','legacy catalog')})
 return result
