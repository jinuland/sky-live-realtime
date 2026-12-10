"""Pick one useful, non-duplicate request from a bounded recent public-chat batch."""
import re
def _normalized(text):return re.sub(r'\s+',' ',str(text).strip()).casefold()
def select_recent_questions(pending,now,limit=10,max_age=120,product=None,recent_answers=None):
 recent=sorted((m for m in pending if 0<=now-m.get('createdAt',0)<=max_age),key=lambda m:m['createdAt'])[-limit:]
 if not recent:return None
 prior={_normalized(x.get('question',''))for x in recent_answers or []}
 terms=[w.casefold()for w in re.findall(r'[가-힣A-Za-z0-9]{2,}',(product or {}).get('name',''))]
 def score(m):
  t=_normalized(m.get('text',''));value=0
  if t in prior:value-=100
  if any(x in t for x in ['보여','해줘','해주세요','닦아','써봐','뒤집','show','try','見せ','使って']):value+=3
  if any(x in t for x in ['가격','옵션','구성','크기','얼마','사용','price','size','how','価格','サイズ','使い']):value+=2
  if any(x in t for x in terms):value+=2
  if '?'in t or '？'in t:value+=1
  return value
 selected=max(enumerate(recent),key=lambda x:(score(x[1]),x[0]))[1]
 if score(selected)<0:return None
 return {'id':selected['id'],'text':selected['text'],'nickname':selected.get('nickname')or'시청자','questionIds':[selected['id']],'consumedIds':[m['id']for m in pending],'batchSize':len(recent),'selectionReason':'One relevant recent request; direct product demos and questions preferred, exact repeats deprioritized.'}
