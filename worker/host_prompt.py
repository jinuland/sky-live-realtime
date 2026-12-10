"""H3 reference schema: English scene/delivery, Korean only inside the single dialogue tag."""
import re
PROMPT_SCHEMA='h3-reference-v3'
def _english(value, fallback):
 return value.strip() if isinstance(value,str) and value.isascii() and '<' not in value and '>' not in value else fallback

def build_host_prompt(host, speech, action, has_product, voice, drop_product=False,scene=None,performance_mode=False,product_staging=None,camera_direction=None,language='ko',product_reference_roles=None,product_appearance=None,soundscape=None):
 language_names={'ko':'Korean','en':'English','ja':'Japanese'}
 if language not in language_names:raise ValueError('Unsupported broadcast language')
 spoken_language=language_names[language]
 if '<' in speech or '>' in speech:raise ValueError('Dialogue contains markup')
 creature=host.get('kind')=='creature'
 if host.get('morphology')=='shrouded':
  identity='the shrouded supernatural figure in <Picture 1>, preserving its covered head, layered robe and towering silhouette'
  anatomy='Two cloth-covered hands remain visible. The head stays entirely concealed by the reference cloth.'
 elif creature:
  identity='the NON-HUMAN animated creature in <Picture 1>, preserving its species, face, body colors, ears, eyes, paws and tail'
  anatomy='The creature uses its own paws or forelimbs. Its face, ears and tail stay recognizable.'
 else:
  identity='the person in <Picture 1>, preserving the exact face, hair and outfit'
  anatomy='Both hands remain visible in a centered medium shot.'
 visuals=_english(host.get('visualDescription'), 'Appearance matches the portrait reference throughout the shot.')
 delivery=_english(host.get('voiceDelivery'), 'A soft friendly animated character voice with clear Korean pronunciation and a relaxed conversational pace.' if creature else 'A friendly natural voice with clear Korean pronunciation and a relaxed conversational pace.')
 delivery=delivery.replace('Korean',spoken_language)
 setting=_english(scene,'A cozy indoor creator studio.')
 action=_english(action,'The presenter demonstrates the product and looks back at the viewer.')
 definitions=f'<Subject 1> is {identity}. {visuals}'
 retention='<Subject 1> (appears in [Shot 1]): fully_preserved - identity and visible character features.'
 if has_product:
  roles=product_reference_roles or ['product']
  labels=', '.join('<Picture '+str(i+2)+'>'for i in range(len(roles)))
  definitions+='\n<Subject 2> is ONE physical product depicted in '+labels+'. These are views of the SAME object, not additional products or presenters.'
  for i,role in enumerate(roles):
   definitions+=' '+f'<Picture {i+2}> provides '+_english(role,'product geometry')+'.'
  definitions+=' '+_english(product_appearance,'Preserve the connected components visible in the product references.')
  definitions+=' Product-reference people, hands, clothing and backgrounds only illustrate scale and use; surrounding marketing annotations are reference data, not scene text; presenter identity comes exclusively from <Picture 1>.'
  retention+='\n<Subject 2> (appears in [Shot 1]): fully_preserved - product shape, colors and visible details.'
 if voice:
  definitions+='\n<Audio 1> is the voice-timbre reference for <Subject 1> (S1).'
  retention+='\n<Audio 1>: reference - vocal timbre guides the new spoken line.'
  delivery='The vocal timbre comes from <Audio 1>. '+delivery
 product='The presenter handles exactly one <Subject 2> as a three-dimensional object.'if has_product else'The presenter explains using natural gestures.'
 drop='The selected product gently drops from above into the presenter\'s hands or paws.'if has_product and drop_product else'The product rests beside the presenter and remains supported by the table or the presenter.'
 if has_product and product_staging:
  product=_english(product_staging,product);drop='The product is already present in the demonstration area.'
 camera=_english(camera_direction,'A locked tripod camera')
 room_sound=_english(soundscape,'Soft steady indoor room tone and gentle object-handling sounds. Clean foreground speech.')
 spoken_timing='The short spoken line at the start is'if performance_mode else'The spoken line, delivered at the stated pace, is'
 action_timing='After the line, the presenter closes their mouth and performs this sequence: 'if performance_mode else'The visual demonstration follows this plan, with natural speech pauses during mouth-based actions: '
 return f'''subject_definitions:
{definitions}
summary:
[reference generation{' + audio reference' if voice else ''}] <Subject 1> presents a shopping review in one continuous shot, with the portrait providing visual identity{' and <Subject 2> providing the product' if has_product else ''}.
retention_analysis:
{retention}
detailed_description:
[Shot 1] {camera} frames this setting: {setting} {anatomy} {product} {drop}
<Subject 1> (S1) looks toward the viewer and speaks with this delivery: {delivery} {spoken_timing} <d>[{spoken_language}] {speech}</d>
{action_timing}{action}
overall_soundscape:
{room_sound}
non_diegetic_music:
N/A'''
