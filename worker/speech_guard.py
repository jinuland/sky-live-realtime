"""Reject production directions mistakenly returned as spoken dialogue."""
import re
META_SPEECH=re.compile(r'나레이션|내레이션|무대\s*지시|대사\s*규칙|운영\s*지침|공백\s*포함|자기소개.{0,12}반복|반복하지\s*않|\d+\s*자\s*(?:이내|이하)|<|>')
def valid_spoken_text(text):
 return isinstance(text,str) and not META_SPEECH.search(text)
