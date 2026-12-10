import hashlib,pathlib,tempfile,unittest
from product_references import cached_asset
from host_prompt import build_host_prompt
class Fake:
 def __init__(self):self.data=b'old';self.downloads=0
 def head_object(self,**kw):return {'ETag':hashlib.md5(self.data).hexdigest()}
 def download_file(self,b,k,p):self.downloads+=1;pathlib.Path(p).write_bytes(self.data)
class ReferencesTests(unittest.TestCase):
 def test_same_key_replacement_invalidates_cache(self):
  with tempfile.TemporaryDirectory()as d:
   c=Fake();a=cached_asset(c,'b','same.png',d);c.data=b'new';b=cached_asset(c,'b','same.png',d)
   self.assertNotEqual(a,b);self.assertEqual(pathlib.Path(b).read_bytes(),b'new')
 def test_wrong_digest_fails_closed(self):
  with tempfile.TemporaryDirectory()as d:
   with self.assertRaises(ValueError):cached_asset(Fake(),'b','p.png',d,'0'*64)
 def test_corrupted_cached_file_is_redownloaded(self):
  with tempfile.TemporaryDirectory()as d:
   c=Fake();sha=hashlib.sha256(c.data).hexdigest();a=cached_asset(c,'b','p.png',d,sha);pathlib.Path(a).write_bytes(b'bad');cached_asset(c,'b','p.png',d,sha);self.assertEqual(c.downloads,2)
 def test_multiple_pictures_are_same_product(self):
  p=build_host_prompt({},'굴려보겠습니다.','Roll the assembled tool.',True,False,product_reference_roles=['assembled product geometry','usage and fabric contact'],product_appearance='White handle connected to the silver frame and roller.')
  self.assertIn('<Picture 3>',p);self.assertIn('SAME object',p);self.assertIn('identity comes exclusively from <Picture 1>',p);self.assertIn('White handle',p)
