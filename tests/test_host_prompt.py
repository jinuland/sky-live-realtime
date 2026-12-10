import unittest
from host_prompt import build_host_prompt
class PromptTests(unittest.TestCase):
 def test_creature_is_not_prompted_as_person(self):
  s=build_host_prompt({'id':'cat','name':'모찌냥','kind':'creature'},'안녕','Shows earbuds',True,False,False)
  self.assertIn('NON-HUMAN',s);self.assertIn('paws',s);self.assertNotIn('sole presenter is the person',s);self.assertIn('rests beside',s)
 def test_shrouded_guardian_preserves_concealed_head(self):
  p=build_host_prompt({'kind':'creature','morphology':'shrouded'},'바삭하군요.','Holds the snack.',True,False)
  self.assertIn('head stays entirely concealed',p);self.assertNotIn('ears and tail',p);self.assertNotIn('exact face, hair',p)
 def test_drop_is_only_explicit_product_action(self):
  host={'name':'호스트','kind':'human'}
  self.assertIn('gently drops',build_host_prompt(host,'대사','action',True,False,True))
  self.assertNotIn('gently drops',build_host_prompt(host,'대사','action',True,False,False))
 def test_korean_only_inside_dialogue(self):
  import re
  line='아이패드로 그림 그려보라냥.'
  host={'name':'모찌','kind':'creature','description':'나레이션하지 않는다. 자기소개 반복하지 않고.','visualDescription':'잘못 들어온 한국어 시각 지시','voiceDelivery':'자기소개 반복하지 않고'}
  prompt=build_host_prompt(host,line,'She holds the tablet.',True,False)
  outside=re.sub(r'<d>.*?</d>','',prompt,flags=re.S)
  self.assertFalse(re.search('[가-힣]',outside));self.assertNotIn('나레이션하지',prompt);self.assertEqual(prompt.count('<d>'),1);self.assertIn('(S1)',prompt);self.assertIn('retention_analysis:',prompt)
 def test_requested_location_replaces_default_studio(self):
  prompt=build_host_prompt({'kind':'creature'},'한 입, 한 모금이냥.','Bite the snack, swallow, sip whiskey, then repeat.',True,False,scene='A warm cocktail bar with a wooden counter and bottles behind it.',performance_mode=True)
  self.assertIn('A warm cocktail bar',prompt);self.assertNotIn('cozy indoor creator studio',prompt);self.assertIn('sip whiskey',prompt);self.assertLess(prompt.index('<d>'),prompt.index('Bite the snack'))
 def test_meta_dialogue_rejected(self):
  from speech_guard import valid_spoken_text
  self.assertFalse(valid_spoken_text('나레이션하지 않는다.'))
  self.assertFalse(valid_spoken_text('자기소개를 반복하지 않고 상품 설명해요.'))
  self.assertTrue(valid_spoken_text('태블릿으로 그림을 그려보라냥.'))
if __name__=='__main__':unittest.main()
