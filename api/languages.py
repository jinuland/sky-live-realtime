"""Broadcast language contract shared by the API, planner and native prompt."""
LANGUAGES={'ko':'Korean','en':'English','ja':'Japanese'}
SPEECH_LIMITS={'ko':110,'en':220,'ja':120}
def language_code(value):
 if value not in LANGUAGES:raise ValueError('지원 방송 언어: 한국어, English, 日本語')
 return value
