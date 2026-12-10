import unittest,socket
from unittest.mock import patch
from detail_import import extract_gallery,public_addresses,fetch_public,CollectionBlocked
class DetailTests(unittest.TestCase):
 def test_jsonld_product_only_not_ad_images(self):
  raw='<img src="https://ad.test/banner.jpg"><script type="application/ld+json">{"@type":"Product","image":["https://cdn.test/front.jpg","https://cdn.test/side.jpg"]}</script>'
  self.assertEqual([x['url']for x in extract_gallery(raw,'https://shop.test/p')],['https://cdn.test/front.jpg','https://cdn.test/side.jpg'])
 def test_amazon_selected_variant_only(self):
  raw='''<img id="landingImage" data-old-hires="https://cdn.test/main.jpg"><script>var x={'initial':[{"hiRes":"https://cdn.test/side.jpg"}], 'blue':[{"hiRes":"https://cdn.test/wrong.jpg"}]}</script>'''
  self.assertEqual([x['url']for x in extract_gallery(raw,'https://amazon.com/dp/ABC')],['https://cdn.test/main.jpg','https://cdn.test/side.jpg'])
 def test_relative_images_and_dedup(self):
  raw='<meta property="og:image" content="/front.jpg"><script type="application/ld+json">{"@graph":[{"@type":"Product","image":["/front.jpg","/side.jpg"]}]}</script>'
  self.assertEqual(len(extract_gallery(raw,'https://shop.test/p')),2)
 def test_coupang_detail_scope_excludes_outside_recommendation(self):
  raw='<div class="vendor-item"><div><img src="https://cdn.test/detail.jpg"></div></div><img src="https://cdn.test/ad.jpg">'
  self.assertEqual([x['url']for x in extract_gallery(raw,'https://coupang.com/p')],['https://cdn.test/detail.jpg'])
 def test_private_dns_is_blocked(self):
  for address in ['127.0.0.1','10.0.0.1','169.254.169.254','::1','fc00::1']:
   with patch('socket.getaddrinfo',return_value=[(0,0,0,'',(address,443))]):
    with self.assertRaises(CollectionBlocked):public_addresses('shop.test')
 def test_mixed_public_private_dns_blocked(self):
  with patch('socket.getaddrinfo',return_value=[(0,0,0,'',('1.1.1.1',443)),(0,0,0,'',('127.0.0.1',443))]):
   with self.assertRaises(CollectionBlocked):public_addresses('shop.test')
 def test_disallowed_urls_never_connect(self):
  for url in ['http://example.com','https://user:pass@example.com','https://example.com:8443']:
   with patch('detail_import.public_addresses')as dns:
    with self.assertRaises(CollectionBlocked):fetch_public(url)
    dns.assert_not_called()
 def test_redirect_rechecks_private_target(self):
  class Response:
   status=302
   def getheader(self,*args):return 'https://127.0.0.1/'
  with patch('detail_import.public_addresses',side_effect=[['1.1.1.1'],CollectionBlocked('private')]),patch('detail_import.PinnedHTTPS')as conn:
   conn.return_value.getresponse.return_value=Response()
   with self.assertRaises(CollectionBlocked):fetch_public('https://shop.test/p')
 def test_blocked_fetch_is_explicit(self):
  class Response:
   status=403
  with patch('detail_import.public_addresses',return_value=['1.1.1.1']),patch('detail_import.PinnedHTTPS')as conn:
   conn.return_value.getresponse.return_value=Response()
   with self.assertRaisesRegex(CollectionBlocked,'403'):fetch_public('https://shop.test/p')
